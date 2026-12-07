"""Adaptador MensajeriaConsola para el puerto ServicioMensajeria (ADR-004, CU-08)."""

import os
import sys
from collections.abc import Mapping
from threading import Lock
from typing import TYPE_CHECKING, Final, TextIO

from ....core.domain import Boleta, Comprador, Evento, Localidad, Pago, ValidacionDominioError
from ....core.ports.out import ServicioMensajeriaError

if TYPE_CHECKING:
    from ....core.ports.out import ServicioMensajeria

PROVEEDOR_MENSAJERIA_CONSOLA: Final[str] = "consola"

_VALORES_BOOL_VERDADERO: Final[frozenset[str]] = frozenset({"1", "true", "si", "sí", "yes", "on"})
_VALORES_BOOL_FALSO: Final[frozenset[str]] = frozenset({"0", "false", "no", "off", ""})


def _validar_booleano(valor: bool, nombre_parametro: str) -> bool:
    candidato: object = valor
    if not isinstance(candidato, bool):
        raise ValueError(f"El parámetro '{nombre_parametro}' debe ser un valor booleano.")
    return valor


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


class MensajeriaConsola:
    """Implementación intercambiable de `ServicioMensajeria` en salida estándar (`consola`).

    Cumple `ADR-004`, `EAC-02` y `DT-03`:
    - Formatea las entregas de boletas con código QR, reembolsos y cancelaciones en consola.
    - Soporta simular falla técnica (`MENSAJERIA_SIMULAR_FALLA`) lanzando `ServicioMensajeriaError`
      sin modificar ningún archivo de `core/`.
    - Sincroniza la escritura con `threading.Lock` ante concurrencia.
    """

    def __init__(
        self,
        *,
        simular_falla: bool = False,
        salida: TextIO | None = None,
    ) -> None:
        self._lock = Lock()
        self._simular_falla: bool = _validar_booleano(simular_falla, "simular_falla")
        self._salida: TextIO | None = salida
        self._mensajes_emitidos: list[str] = []

    @classmethod
    def desde_entorno(cls, entorno: Mapping[str, str] | None = None) -> "MensajeriaConsola":
        """Construye `MensajeriaConsola` leyendo `MENSAJERIA_SIMULAR_FALLA` desde el entorno."""
        return cls(simular_falla=_parsear_simular_falla_entorno(entorno))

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

    def listar_mensajes(self) -> list[str]:
        """Retorna una copia de los mensajes despachados en memoria por esta instancia."""
        with self._lock:
            return list(self._mensajes_emitidos)

    def enviar_boletas(
        self,
        comprador: Comprador,
        evento: Evento,
        localidad: Localidad,
        boletas: list[Boleta],
    ) -> None:
        """Registra en consola la entrega de boletas individuales con código CSPRNG y QR."""
        comprador_valido = _validar_comprador(comprador)
        evento_valido = _validar_evento(evento)
        localidad_valida = _validar_localidad(localidad)
        boletas_validas = _validar_boletas(boletas)

        lineas_boletas = [
            (
                f"  - Boleta {indice}/{len(boletas_validas)}: codigo={boleta.codigo} | "
                f"precio_cop={boleta.precio_pagado_cop} | "
                f"descuento_sia={'si' if boleta.tiene_descuento_sia else 'no'} | "
                f"pago_id={boleta.pago_id if boleta.pago_id is not None else 'NULL'} | "
                f"qr_formato={boleta.codigo_qr.formato} "
                f"(base64={len(boleta.codigo_qr.imagen_base64)} chars)"
            )
            for indice, boleta in enumerate(boletas_validas, start=1)
        ]
        bloque = "\n".join(
            [
                "[MENSAJERIA CONSOLA] [ENTREGA_BOLETAS]",
                (
                    f"  Destinatario: documento={comprador_valido.documento} | "
                    f"correo={comprador_valido.correo} | celular={comprador_valido.celular}"
                ),
                (
                    f"  Evento: {evento_valido.nombre} ({evento_valido.id}) | "
                    f"Localidad: {localidad_valida.nombre} ({localidad_valida.id})"
                ),
                f"  Cantidad: {len(boletas_validas)} boleta(s)",
                *lineas_boletas,
            ]
        )
        self._despachar_bloque(
            bloque,
            mensaje_error="Falla técnica simulada al enviar las boletas por MensajeriaConsola.",
        )

    def notificar_reembolso(
        self,
        comprador: Comprador,
        evento: Evento,
        pago: Pago,
        motivo: str,
    ) -> None:
        """Registra en consola la notificación de reembolso automático por rechazo tardío."""
        comprador_valido = _validar_comprador(comprador)
        evento_valido = _validar_evento(evento)
        pago_valido = _validar_pago(pago)
        motivo_limpio = _validar_motivo(motivo)

        bloque = "\n".join(
            [
                "[MENSAJERIA CONSOLA] [REEMBOLSO_AUTOMATICO]",
                (
                    f"  Destinatario: documento={comprador_valido.documento} | "
                    f"correo={comprador_valido.correo} | celular={comprador_valido.celular}"
                ),
                f"  Evento: {evento_valido.nombre} ({evento_valido.id})",
                (
                    f"  Pago reembolsado: proveedor={pago_valido.proveedor_pasarela} | "
                    f"referencia={pago_valido.referencia_externa} | "
                    f"monto_cop={pago_valido.monto_cop}"
                ),
                f"  Motivo: {motivo_limpio}",
            ]
        )
        self._despachar_bloque(
            bloque,
            mensaje_error=(
                "Falla técnica simulada al notificar el reembolso automático por MensajeriaConsola."
            ),
        )

    def notificar_cancelacion_evento(
        self,
        comprador: Comprador,
        evento: Evento,
        motivo: str,
        pago_reembolsado: Pago | None = None,
    ) -> None:
        """Registra en consola el aviso de cancelación del evento y su reembolso si aplica."""
        comprador_valido = _validar_comprador(comprador)
        evento_valido = _validar_evento(evento)
        motivo_limpio = _validar_motivo(motivo)
        pago_valido = _validar_pago_opcional(pago_reembolsado)

        detalle_reembolso = (
            (
                f"proveedor={pago_valido.proveedor_pasarela} | "
                f"referencia={pago_valido.referencia_externa} | "
                f"monto_cop={pago_valido.monto_cop}"
            )
            if pago_valido is not None
            else "sin_reembolso"
        )
        bloque = "\n".join(
            [
                "[MENSAJERIA CONSOLA] [CANCELACION_EVENTO]",
                (
                    f"  Destinatario: documento={comprador_valido.documento} | "
                    f"correo={comprador_valido.correo} | celular={comprador_valido.celular}"
                ),
                f"  Evento cancelado: {evento_valido.nombre} ({evento_valido.id})",
                f"  Reembolso: {detalle_reembolso}",
                f"  Motivo: {motivo_limpio}",
            ]
        )
        self._despachar_bloque(
            bloque,
            mensaje_error=(
                "Falla técnica simulada al notificar la cancelación del evento por MensajeriaConsola."
            ),
        )

    def _despachar_bloque(self, bloque: str, *, mensaje_error: str) -> None:
        with self._lock:
            if self._simular_falla:
                raise ServicioMensajeriaError(mensaje_error)
            destino = sys.stdout if self._salida is None else self._salida
            try:
                destino.write(f"{bloque}\n")
                destino.flush()
            except OSError as exc:
                raise ServicioMensajeriaError(
                    "No fue posible escribir la notificación en la salida estándar de consola."
                ) from exc
            self._mensajes_emitidos.append(bloque)


if TYPE_CHECKING:

    def _verificar_puerto(adaptador: MensajeriaConsola) -> ServicioMensajeria:
        return adaptador


__all__ = [
    "MensajeriaConsola",
    "PROVEEDOR_MENSAJERIA_CONSOLA",
]
