"""Adaptador MensajeriaArchivo para el puerto ServicioMensajeria (ADR-004, CU-08)."""

import json
import os
from collections.abc import Mapping
from pathlib import Path
from threading import Lock
from typing import TYPE_CHECKING, Final

from ....core.domain import Boleta, Comprador, Evento, Localidad, Pago, ValidacionDominioError
from ....core.ports.out import ServicioMensajeriaError

if TYPE_CHECKING:
    from ....core.ports.out import ServicioMensajeria

PROVEEDOR_MENSAJERIA_ARCHIVO: Final[str] = "archivo"
RUTA_ARCHIVO_MENSAJERIA_DEFECTO: Final[str] = "logs/mensajeria.log"

_VALORES_BOOL_VERDADERO: Final[frozenset[str]] = frozenset({"1", "true", "si", "sí", "yes", "on"})
_VALORES_BOOL_FALSO: Final[frozenset[str]] = frozenset({"0", "false", "no", "off", ""})


def _validar_booleano(valor: bool, nombre_parametro: str) -> bool:
    candidato: object = valor
    if not isinstance(candidato, bool):
        raise ValueError(f"El parámetro '{nombre_parametro}' debe ser un valor booleano.")
    return valor


def _validar_ruta_archivo(ruta_archivo: Path | str) -> Path:
    candidato: object = ruta_archivo
    if isinstance(candidato, Path):
        texto = str(candidato).strip()
        if not texto:
            raise ValueError("La ruta del archivo de mensajería no puede estar vacía.")
        return candidato.expanduser()
    if isinstance(candidato, str):
        texto = candidato.strip()
        if not texto:
            raise ValueError("La ruta del archivo de mensajería no puede estar vacía.")
        return Path(texto).expanduser()
    raise ValueError("La ruta del archivo de mensajería debe ser una cadena o instancia de Path.")


def _parsear_simular_falla_entorno(entorno: Mapping[str, str] | None = None) -> bool:
    fuente = os.environ if entorno is None else entorno
    normalizado = fuente.get("MENSAJERIA_SIMULAR_FALLA", "false").strip().lower()
    if normalizado in _VALORES_BOOL_VERDADERO:
        return True
    if normalizado in _VALORES_BOOL_FALSO:
        return False
    raise ValueError("La variable de entorno MENSAJERIA_SIMULAR_FALLA debe ser 'true' o 'false'.")


def _validar_comprador(comprador: Comprador) -> Comprador:
    candidato: object = comprador
    if not isinstance(candidato, Comprador):
        raise ValidacionDominioError("El comprador destinatario para mensajería no es válido.")
    return comprador


def _validar_evento(evento: Evento) -> Evento:
    candidato: object = evento
    if not isinstance(candidato, Evento):
        raise ValidacionDominioError("El evento asociado a la notificación no es válido.")
    return evento


def _validar_localidad(localidad: Localidad) -> Localidad:
    candidato: object = localidad
    if not isinstance(candidato, Localidad):
        raise ValidacionDominioError("La localidad asociada a la notificación no es válida.")
    return localidad


def _validar_pago(pago: Pago) -> Pago:
    candidato: object = pago
    if not isinstance(candidato, Pago):
        raise ValidacionDominioError("El pago asociado a la notificación no es válido.")
    return pago


def _validar_pago_opcional(pago: Pago | None) -> Pago | None:
    if pago is None:
        return None
    return _validar_pago(pago)


def _validar_boletas(boletas: list[Boleta]) -> list[Boleta]:
    coleccion: object = boletas
    if not isinstance(coleccion, list | tuple) or len(coleccion) == 0:
        raise ValidacionDominioError(
            "Se requiere al menos una boleta válida para despachar la entrega por mensajería."
        )
    validadas: list[Boleta] = []
    for boleta in coleccion:
        candidato: object = boleta
        if not isinstance(candidato, Boleta):
            raise ValidacionDominioError("Una de las boletas a entregar por mensajería no es válida.")
        validadas.append(boleta)
    return validadas


def _validar_motivo(motivo: str) -> str:
    candidato: object = motivo
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError("El motivo de la notificación no puede estar vacío.")
    return candidato.strip()


def _serializar_comprador(comprador: Comprador) -> dict[str, str]:
    return {
        "documento": comprador.documento,
        "correo": comprador.correo,
        "celular": comprador.celular,
    }


def _serializar_evento(evento: Evento) -> dict[str, str]:
    return {
        "id": str(evento.id),
        "nombre": evento.nombre,
        "lugar": evento.lugar,
        "fecha_hora_inicio": evento.fecha_hora_inicio.isoformat(),
    }


def _serializar_pago(pago: Pago) -> dict[str, str]:
    return {
        "id": str(pago.id),
        "reserva_id": str(pago.reserva_id),
        "proveedor_pasarela": pago.proveedor_pasarela,
        "referencia_externa": pago.referencia_externa,
        "monto_cop": str(pago.monto_cop),
        "estado": str(pago.estado),
        "actualizado_en": pago.actualizado_en.isoformat(),
    }


def _serializar_boleta(boleta: Boleta) -> dict[str, str | bool | None]:
    return {
        "id": str(boleta.id),
        "codigo": boleta.codigo,
        "evento_id": str(boleta.evento_id),
        "localidad_id": str(boleta.localidad_id),
        "reserva_id": str(boleta.reserva_id),
        "pago_id": str(boleta.pago_id) if boleta.pago_id is not None else None,
        "comprador_documento": boleta.comprador_documento,
        "precio_pagado_cop": str(boleta.precio_pagado_cop),
        "tiene_descuento_sia": boleta.tiene_descuento_sia,
        "qr_formato": boleta.codigo_qr.formato,
        "qr_contenido": boleta.codigo_qr.contenido,
        "qr_imagen_base64": boleta.codigo_qr.imagen_base64,
        "emitida_en": boleta.emitida_en.isoformat(),
    }


class MensajeriaArchivo:
    """Implementación intercambiable de `ServicioMensajeria` en archivo JSONL (`archivo`).

    Cumple `ADR-004`, `EAC-02` y `DT-03`:
    - Persiste cada entrega o notificación como una línea JSON verificable en `ruta_archivo`.
    - Soporta simular falla técnica (`MENSAJERIA_SIMULAR_FALLA`) lanzando `ServicioMensajeriaError`
      sin modificar ningún archivo de `core/`.
    - Sincroniza la escritura con `threading.Lock` y crea directorios padres automáticamente.
    """

    def __init__(
        self,
        ruta_archivo: Path | str = RUTA_ARCHIVO_MENSAJERIA_DEFECTO,
        *,
        simular_falla: bool = False,
    ) -> None:
        self._lock = Lock()
        self._ruta_archivo: Path = _validar_ruta_archivo(ruta_archivo)
        self._simular_falla: bool = _validar_booleano(simular_falla, "simular_falla")

    @classmethod
    def desde_entorno(
        cls,
        entorno: Mapping[str, str] | None = None,
        *,
        directorio_base: Path | None = None,
    ) -> "MensajeriaArchivo":
        """Construye `MensajeriaArchivo` leyendo `MENSAJERIA_ARCHIVO_RUTA` y `MENSAJERIA_SIMULAR_FALLA`."""
        fuente = os.environ if entorno is None else entorno
        ruta_cruda = fuente.get("MENSAJERIA_ARCHIVO_RUTA", RUTA_ARCHIVO_MENSAJERIA_DEFECTO).strip()
        ruta = Path(ruta_cruda or RUTA_ARCHIVO_MENSAJERIA_DEFECTO).expanduser()
        if directorio_base is not None and not ruta.is_absolute():
            ruta = (directorio_base / ruta).resolve()
        return cls(
            ruta_archivo=ruta,
            simular_falla=_parsear_simular_falla_entorno(fuente),
        )

    @property
    def ruta_archivo(self) -> Path:
        """Retorna la ruta del archivo donde se registran las notificaciones."""
        return self._ruta_archivo

    @property
    def simular_falla(self) -> bool:
        """Indica si el adaptador está configurado para simular indisponibilidad técnica."""
        with self._lock:
            return self._simular_falla

    def establecer_falla(self, activar: bool) -> None:
        """Activa o desactiva en caliente la simulación de falla técnica de mensajería."""
        estado = _validar_booleano(activar, "activar")
        with self._lock:
            self._simular_falla = estado

    def enviar_boletas(
        self,
        comprador: Comprador,
        evento: Evento,
        localidad: Localidad,
        boletas: list[Boleta],
    ) -> None:
        """Escribe en el archivo configurado la entrega de boletas individuales con código QR."""
        comprador_valido = _validar_comprador(comprador)
        evento_valido = _validar_evento(evento)
        localidad_valida = _validar_localidad(localidad)
        boletas_validas = _validar_boletas(boletas)

        registro: dict[str, object] = {
            "proveedor": PROVEEDOR_MENSAJERIA_ARCHIVO,
            "tipo": "entrega_boletas",
            "destinatario": _serializar_comprador(comprador_valido),
            "evento": _serializar_evento(evento_valido),
            "localidad": {
                "id": str(localidad_valida.id),
                "nombre": localidad_valida.nombre,
            },
            "cantidad_boletas": len(boletas_validas),
            "boletas": [_serializar_boleta(boleta) for boleta in boletas_validas],
        }
        self._escribir_registro(
            registro,
            mensaje_error="Falla técnica simulada al escribir la entrega de boletas en MensajeriaArchivo.",
        )

    def notificar_reembolso(
        self,
        comprador: Comprador,
        evento: Evento,
        pago: Pago,
        motivo: str,
    ) -> None:
        """Escribe en el archivo configurado el aviso de reembolso automático por rechazo tardío."""
        comprador_valido = _validar_comprador(comprador)
        evento_valido = _validar_evento(evento)
        pago_valido = _validar_pago(pago)
        motivo_limpio = _validar_motivo(motivo)

        registro: dict[str, object] = {
            "proveedor": PROVEEDOR_MENSAJERIA_ARCHIVO,
            "tipo": "reembolso_automatico",
            "destinatario": _serializar_comprador(comprador_valido),
            "evento": _serializar_evento(evento_valido),
            "pago": _serializar_pago(pago_valido),
            "motivo": motivo_limpio,
        }
        self._escribir_registro(
            registro,
            mensaje_error=(
                "Falla técnica simulada al registrar la notificación de reembolso en MensajeriaArchivo."
            ),
        )

    def notificar_cancelacion_evento(
        self,
        comprador: Comprador,
        evento: Evento,
        motivo: str,
        pago_reembolsado: Pago | None = None,
    ) -> None:
        """Escribe en el archivo configurado el aviso de cancelación del evento y su reembolso."""
        comprador_valido = _validar_comprador(comprador)
        evento_valido = _validar_evento(evento)
        motivo_limpio = _validar_motivo(motivo)
        pago_valido = _validar_pago_opcional(pago_reembolsado)

        registro: dict[str, object] = {
            "proveedor": PROVEEDOR_MENSAJERIA_ARCHIVO,
            "tipo": "cancelacion_evento",
            "destinatario": _serializar_comprador(comprador_valido),
            "evento": _serializar_evento(evento_valido),
            "pago_reembolsado": _serializar_pago(pago_valido) if pago_valido is not None else None,
            "motivo": motivo_limpio,
        }
        self._escribir_registro(
            registro,
            mensaje_error=(
                "Falla técnica simulada al registrar la cancelación del evento en MensajeriaArchivo."
            ),
        )

    def _escribir_registro(self, registro: dict[str, object], *, mensaje_error: str) -> None:
        linea = json.dumps(registro, ensure_ascii=False, separators=(",", ":"))
        with self._lock:
            if self._simular_falla:
                raise ServicioMensajeriaError(mensaje_error)
            try:
                self._ruta_archivo.parent.mkdir(parents=True, exist_ok=True)
                with self._ruta_archivo.open("a", encoding="utf-8") as archivo:
                    archivo.write(f"{linea}\n")
                    archivo.flush()
            except OSError as exc:
                raise ServicioMensajeriaError(
                    f"No fue posible escribir la notificación en el archivo '{self._ruta_archivo}'."
                ) from exc


if TYPE_CHECKING:

    def _verificar_puerto(adaptador: MensajeriaArchivo) -> ServicioMensajeria:
        return adaptador


__all__ = [
    "MensajeriaArchivo",
    "PROVEEDOR_MENSAJERIA_ARCHIVO",
    "RUTA_ARCHIVO_MENSAJERIA_DEFECTO",
]
