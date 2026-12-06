"""Adaptador de salida PasarelaSimuladaA (estilo WompiMock) para PasarelaPago (ADR-004, CU-06)."""

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from threading import Lock
from typing import TYPE_CHECKING, Final
from uuid import UUID

from ....core.domain import EstadoPago, PasarelaPagoError, ValidacionDominioError
from ....core.ports.out import ResultadoPago, SolicitudCobro

if TYPE_CHECKING:
    from ....core.ports.out import PasarelaPago

PROVEEDOR_PASARELA_A: Final[str] = "simulada_a"
_PREFIJO_REFERENCIA_A: Final[str] = "REF-A-"
_PASO_FALLA_TECNICA: Final[str] = "falla"

_ESTADOS_INICIALES_PERMITIDOS: Final[frozenset[EstadoPago]] = frozenset(
    {
        EstadoPago.aprobado,
        EstadoPago.rechazado,
        EstadoPago.pendiente,
    }
)
_VALORES_BOOL_VERDADERO: Final[frozenset[str]] = frozenset(
    {"1", "true", "si", "sí", "yes", "on"}
)
_VALORES_BOOL_FALSO: Final[frozenset[str]] = frozenset({"0", "false", "no", "off", ""})

type EntradaReglaSimulacion = EstadoPago | str | Sequence[EstadoPago | str]


class _EstadoTransaccionWompi(StrEnum):
    """Códigos internos propios del proveedor simulado A (independientes del dominio)."""

    APPROVED = "APPROVED"
    DECLINED = "DECLINED"
    PENDING = "PENDING"
    VOIDED_REFUNDED = "VOIDED_REFUNDED"


_DOMINIO_A_WOMPI: Final[dict[EstadoPago, _EstadoTransaccionWompi]] = {
    EstadoPago.aprobado: _EstadoTransaccionWompi.APPROVED,
    EstadoPago.rechazado: _EstadoTransaccionWompi.DECLINED,
    EstadoPago.pendiente: _EstadoTransaccionWompi.PENDING,
    EstadoPago.reembolsado: _EstadoTransaccionWompi.VOIDED_REFUNDED,
}

_WOMPI_A_DOMINIO: Final[dict[_EstadoTransaccionWompi, EstadoPago]] = {
    _EstadoTransaccionWompi.APPROVED: EstadoPago.aprobado,
    _EstadoTransaccionWompi.DECLINED: EstadoPago.rechazado,
    _EstadoTransaccionWompi.PENDING: EstadoPago.pendiente,
    _EstadoTransaccionWompi.VOIDED_REFUNDED: EstadoPago.reembolsado,
}


@dataclass
class _RegistroTransaccionWompi:
    """Representación interna de una transacción en PasarelaSimuladaA (monto en centavos)."""

    id_transaccion: str
    referencia_comercio: str
    monto_en_centavos: int
    moneda: str
    documento_pagador: str
    correo_pagador: str
    concepto: str
    estado_wompi: _EstadoTransaccionWompi


def _validar_booleano(valor: bool, nombre_parametro: str) -> bool:
    candidato: object = valor
    if not isinstance(candidato, bool):
        raise ValueError(f"El parámetro '{nombre_parametro}' debe ser un valor booleano.")
    return valor


def _parsear_booleano_entorno(valor: str, nombre_variable: str, defecto: bool = False) -> bool:
    normalizado = valor.strip().lower()
    if not normalizado:
        return defecto
    if normalizado in _VALORES_BOOL_VERDADERO:
        return True
    if normalizado in _VALORES_BOOL_FALSO:
        return False
    raise ValueError(f"La variable de entorno {nombre_variable} debe ser 'true' o 'false'.")


def _validar_texto_no_vacio(valor: str, mensaje_error: str) -> str:
    candidato: object = valor
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError(mensaje_error)
    return candidato.strip()


def _validar_monto_cop(monto_cop: Decimal) -> Decimal:
    candidato: object = monto_cop
    if not isinstance(candidato, Decimal) or not candidato.is_finite():
        raise ValidacionDominioError(
            "El monto en COP enviado a la pasarela debe ser un entero mayor que cero."
        )
    if candidato <= Decimal("0") or candidato != candidato.to_integral_value():
        raise ValidacionDominioError(
            "El monto en COP enviado a la pasarela debe ser un entero estrictamente positivo."
        )
    return candidato.quantize(Decimal("1"))


def _validar_solicitud_cobro(solicitud: SolicitudCobro) -> tuple[UUID, int, str, str, str]:
    candidato: object = solicitud
    if not isinstance(candidato, SolicitudCobro):
        raise ValidacionDominioError("La solicitud de cobro enviada a la pasarela no es válida.")
    reserva_id_obj: object = solicitud.reserva_id
    if not isinstance(reserva_id_obj, UUID):
        raise ValidacionDominioError("El identificador de reserva en el cobro debe ser un UUID.")

    monto_entero = _validar_monto_cop(solicitud.monto_cop)
    monto_centavos = int(monto_entero) * 100
    documento = _validar_texto_no_vacio(
        solicitud.comprador_documento,
        "El documento del comprador es obligatorio para iniciar el pago.",
    )
    correo = _validar_texto_no_vacio(
        solicitud.comprador_correo,
        "El correo del comprador es obligatorio para iniciar el pago.",
    )
    descripcion = _validar_texto_no_vacio(
        solicitud.descripcion,
        "La descripción del cobro es obligatoria para iniciar el pago.",
    )
    return reserva_id_obj, monto_centavos, documento, correo, descripcion


def _normalizar_estado_inicial(valor: EstadoPago | str, origen: str) -> EstadoPago:
    candidato: object = valor
    if isinstance(candidato, EstadoPago):
        if candidato in _ESTADOS_INICIALES_PERMITIDOS:
            return candidato
        raise ValueError(
            f"El estado configurado en {origen} debe ser 'aprobado', 'rechazado' o 'pendiente'."
        )
    if isinstance(candidato, str):
        texto = candidato.strip().lower()
        for estado in _ESTADOS_INICIALES_PERMITIDOS:
            if estado.value == texto:
                return estado
    raise ValueError(
        f"El estado configurado en {origen} debe ser 'aprobado', 'rechazado' o 'pendiente'."
    )


def _normalizar_paso_simulacion(valor: object, origen: str) -> EstadoPago | str:
    if isinstance(valor, EstadoPago):
        if valor in _ESTADOS_INICIALES_PERMITIDOS:
            return valor
        raise ValueError(
            f"El paso en {origen} debe ser 'aprobado', 'rechazado', 'pendiente' o 'falla'."
        )
    if isinstance(valor, str):
        texto = valor.strip().lower()
        if texto in {"falla", "error", "timeout"}:
            return _PASO_FALLA_TECNICA
        for estado in _ESTADOS_INICIALES_PERMITIDOS:
            if estado.value == texto:
                return estado
    raise ValueError(
        f"El paso en {origen} debe ser 'aprobado', 'rechazado', 'pendiente' o 'falla'."
    )


def _normalizar_secuencia_regla(
    regla: EntradaReglaSimulacion,
    origen: str,
) -> tuple[EstadoPago | str, ...]:
    candidato: object = regla
    if isinstance(candidato, EstadoPago):
        return (_normalizar_paso_simulacion(candidato, origen),)
    if isinstance(candidato, str):
        texto = candidato.strip()
        if not texto:
            raise ValueError(f"La regla de simulación en {origen} no puede estar vacía.")
        partes = [
            fragmento.strip()
            for fragmento in texto.replace("|", ">").split(">")
            if fragmento.strip()
        ]
        if not partes:
            raise ValueError(f"La regla de simulación en {origen} no contiene estados válidos.")
        return tuple(_normalizar_paso_simulacion(parte, origen) for parte in partes)
    if isinstance(candidato, Sequence):
        elementos: list[object] = list(candidato)
        if not elementos:
            raise ValueError(f"La secuencia de simulación en {origen} no puede estar vacía.")
        return tuple(_normalizar_paso_simulacion(item, origen) for item in elementos)
    raise ValueError(f"Formato de regla no válido en {origen}.")


def _parsear_secuencia_entorno(valor_crudo: str, nombre_variable: str) -> tuple[EstadoPago | str, ...]:
    limpio = valor_crudo.strip()
    if not limpio:
        return ()
    partes = [
        item.strip()
        for item in limpio.replace(",", ">").replace("|", ">").split(">")
        if item.strip()
    ]
    return tuple(_normalizar_paso_simulacion(parte, nombre_variable) for parte in partes)


def _parsear_mapa_reglas_entorno(
    valor_crudo: str,
    nombre_variable: str,
) -> dict[str, tuple[EstadoPago | str, ...]]:
    limpio = valor_crudo.strip()
    if not limpio:
        return {}
    resultado: dict[str, tuple[EstadoPago | str, ...]] = {}
    entradas = [bloque.strip() for bloque in limpio.replace(";", ",").split(",") if bloque.strip()]
    for entrada in entradas:
        separador = ":" if ":" in entrada else ("=" if "=" in entrada else "")
        if not separador:
            raise ValueError(
                f"Entrada inválida '{entrada}' en {nombre_variable}; use el formato 'clave:estado'."
            )
        clave_cruda, regla_cruda = entrada.split(separador, maxsplit=1)
        clave = clave_cruda.strip()
        if not clave:
            raise ValueError(f"Clave vacía detectada en {nombre_variable}.")
        resultado[clave] = _normalizar_secuencia_regla(
            regla_cruda,
            f"{nombre_variable}[{clave}]",
        )
    return resultado


class PasarelaSimuladaA:
    """Primera implementación intercambiable de `PasarelaPago` (`simulada_a`, estilo WompiMock).

    Cumple `ADR-004` y `EAC-02`:
    - Genera referencias externas con formato propio `REF-A-001`, `REF-A-002`, ...
    - Mapea estados internos `APPROVED`, `DECLINED`, `PENDING` y `VOIDED_REFUNDED` y almacena
      montos internos en centavos de COP.
    - Encapsula toda la simulación por configuración externa (`.env` o métodos del adaptador)
      cubriendo `aprobado`, `rechazado`, `pendiente`, `PasarelaPagoError`, secuencias de reintento,
      transiciones en `consultar_estado` y reembolsos idempotentes, con `0` cambios en `core/`.
    """

    def __init__(
        self,
        *,
        estado_defecto: EstadoPago | str = EstadoPago.aprobado,
        simular_falla: bool = False,
        estado_consulta: EstadoPago | str | None = None,
        secuencia_estados: Sequence[EstadoPago | str] = (),
        reglas_documento: Mapping[str, EntradaReglaSimulacion] | None = None,
        reglas_referencia: Mapping[str, EntradaReglaSimulacion] | None = None,
    ) -> None:
        self._lock = Lock()
        self._estado_defecto: EstadoPago = _normalizar_estado_inicial(
            estado_defecto,
            "estado_defecto",
        )
        self._simular_falla: bool = _validar_booleano(simular_falla, "simular_falla")
        self._estado_consulta: EstadoPago | str | None = self._validar_estado_consulta(
            estado_consulta
        )
        self._secuencia_estados: tuple[EstadoPago | str, ...] = (
            tuple(_normalizar_paso_simulacion(paso, "secuencia_estados") for paso in secuencia_estados)
            if secuencia_estados
            else ()
        )
        self._reglas_documento: dict[str, tuple[EstadoPago | str, ...]] = {}
        if reglas_documento is not None:
            for doc, regla in reglas_documento.items():
                clave_doc = doc.strip()
                if not clave_doc:
                    raise ValueError("El documento en 'reglas_documento' no puede estar vacío.")
                self._reglas_documento[clave_doc] = _normalizar_secuencia_regla(
                    regla,
                    f"reglas_documento[{clave_doc}]",
                )

        self._reglas_referencia: dict[str, tuple[EstadoPago | str, ...]] = {}
        if reglas_referencia is not None:
            for ref, regla in reglas_referencia.items():
                clave_ref = ref.strip()
                if not clave_ref:
                    raise ValueError("La referencia en 'reglas_referencia' no puede estar vacía.")
                self._reglas_referencia[clave_ref] = _normalizar_secuencia_regla(
                    regla,
                    f"reglas_referencia[{clave_ref}]",
                )

        self._consecutivo: int = 0
        self._transacciones: dict[str, _RegistroTransaccionWompi] = {}
        self._cursores_reserva: dict[UUID, int] = {}
        self._cursores_documento: dict[str, int] = {}
        self._cursores_referencia: dict[str, int] = {}
        self._reembolsos_idempotentes: dict[str, ResultadoPago] = {}

    @classmethod
    def desde_entorno(cls, entorno: Mapping[str, str] | None = None) -> "PasarelaSimuladaA":
        """Construye `PasarelaSimuladaA` leyendo la configuración externa desde variables de entorno."""
        fuente: Mapping[str, str] = os.environ if entorno is None else entorno
        estado_defecto_raw = fuente.get("PASARELA_ESTADO_DEFECTO", "aprobado").strip() or "aprobado"
        simular_falla = _parsear_booleano_entorno(
            fuente.get("PASARELA_SIMULAR_FALLA", "false"),
            "PASARELA_SIMULAR_FALLA",
            defecto=False,
        )
        estado_consulta_raw = fuente.get("PASARELA_ESTADO_CONSULTA", "").strip()
        estado_consulta: EstadoPago | str | None = (
            _normalizar_paso_simulacion(estado_consulta_raw, "PASARELA_ESTADO_CONSULTA")
            if estado_consulta_raw
            else None
        )
        secuencia = _parsear_secuencia_entorno(
            fuente.get("PASARELA_SECUENCIA_ESTADOS", ""),
            "PASARELA_SECUENCIA_ESTADOS",
        )
        reglas_doc = _parsear_mapa_reglas_entorno(
            fuente.get("PASARELA_REGLAS_DOCUMENTO", ""),
            "PASARELA_REGLAS_DOCUMENTO",
        )
        reglas_ref = _parsear_mapa_reglas_entorno(
            fuente.get("PASARELA_REGLAS_REFERENCIA", ""),
            "PASARELA_REGLAS_REFERENCIA",
        )
        return cls(
            estado_defecto=estado_defecto_raw,
            simular_falla=simular_falla,
            estado_consulta=estado_consulta,
            secuencia_estados=secuencia,
            reglas_documento=reglas_doc,
            reglas_referencia=reglas_ref,
        )

    @property
    def simular_falla(self) -> bool:
        """Indica si la pasarela está configurada globalmente para simular falla técnica."""
        with self._lock:
            return self._simular_falla

    def establecer_falla(self, activar: bool) -> None:
        """Activa o desactiva la simulación global de indisponibilidad o timeout."""
        nuevo_estado = _validar_booleano(activar, "activar")
        with self._lock:
            self._simular_falla = nuevo_estado

    def establecer_estado_defecto(self, estado: EstadoPago | str) -> None:
        """Actualiza el estado inicial por defecto retornado en `iniciar_pago`."""
        estado_valido = _normalizar_estado_inicial(estado, "estado_defecto")
        with self._lock:
            self._estado_defecto = estado_valido

    def establecer_estado_consulta(self, estado: EstadoPago | str | None) -> None:
        """Define la transición aplicada al consultar transacciones pendientes sin regla puntual."""
        estado_valido = self._validar_estado_consulta(estado)
        with self._lock:
            self._estado_consulta = estado_valido

    def configurar_secuencia_estados(self, secuencia: Sequence[EstadoPago | str]) -> None:
        """Configura una secuencia de respuestas por reserva para intentos sucesivos de cobro."""
        secuencia_valida = (
            tuple(_normalizar_paso_simulacion(paso, "secuencia_estados") for paso in secuencia)
            if secuencia
            else ()
        )
        with self._lock:
            self._secuencia_estados = secuencia_valida
            self._cursores_reserva.clear()

    def configurar_regla_documento(
        self,
        documento: str,
        regla: EntradaReglaSimulacion,
    ) -> None:
        """Asocia un estado o secuencia de estados/falla a un documento de comprador."""
        clave = documento.strip()
        if not clave:
            raise ValueError("El documento para la regla de simulación no puede estar vacío.")
        secuencia = _normalizar_secuencia_regla(regla, f"reglas_documento[{clave}]")
        with self._lock:
            self._reglas_documento[clave] = secuencia
            self._cursores_documento.pop(clave, None)

    def configurar_regla_referencia(
        self,
        referencia_externa: str,
        regla: EntradaReglaSimulacion,
    ) -> None:
        """Asocia un estado o secuencia de transición para `consultar_estado` sobre una referencia."""
        clave = referencia_externa.strip()
        if not clave:
            raise ValueError("La referencia externa para la regla no puede estar vacía.")
        secuencia = _normalizar_secuencia_regla(regla, f"reglas_referencia[{clave}]")
        with self._lock:
            self._reglas_referencia[clave] = secuencia
            self._cursores_referencia.pop(clave, None)

    def registrar_transaccion_existente(
        self,
        *,
        referencia_externa: str,
        reserva_id: UUID,
        monto_cop: Decimal,
        estado: EstadoPago,
        comprador_documento: str = "0000000000",
        comprador_correo: str = "demo@ucaldas.edu.co",
        descripcion: str = "Transacción semilla",
    ) -> None:
        """Registra en memoria una transacción preexistente (útil para sincronizar datos demo)."""
        referencia = _validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa de la transacción preexistente no puede estar vacía.",
        )
        reserva_obj: object = reserva_id
        if not isinstance(reserva_obj, UUID):
            raise ValidacionDominioError("El identificador de reserva debe ser un UUID válido.")
        estado_obj: object = estado
        if not isinstance(estado_obj, EstadoPago):
            raise ValidacionDominioError("El estado de la transacción preexistente no es válido.")
        monto_entero = _validar_monto_cop(monto_cop)
        with self._lock:
            self._transacciones[referencia] = _RegistroTransaccionWompi(
                id_transaccion=referencia,
                referencia_comercio=str(reserva_obj),
                monto_en_centavos=int(monto_entero) * 100,
                moneda="COP",
                documento_pagador=comprador_documento.strip() or "0000000000",
                correo_pagador=comprador_correo.strip() or "demo@ucaldas.edu.co",
                concepto=descripcion.strip() or "Transacción semilla",
                estado_wompi=_DOMINIO_A_WOMPI[estado_obj],
            )

    def limpiar_reglas(self) -> None:
        """Restablece las reglas dinámicas y cursores de simulación conservando las transacciones."""
        with self._lock:
            self._simular_falla = False
            self._estado_consulta = None
            self._secuencia_estados = ()
            self._reglas_documento.clear()
            self._reglas_referencia.clear()
            self._cursores_reserva.clear()
            self._cursores_documento.clear()
            self._cursores_referencia.clear()

    def nombre_proveedor(self) -> str:
        """Retorna el identificador estable de la primera pasarela simulada (`simulada_a`)."""
        return PROVEEDOR_PASARELA_A

    def iniciar_pago(self, solicitud: SolicitudCobro) -> ResultadoPago:
        """Procesa un cobro simulado estilo WompiMock sin exponer detalles de simulación al núcleo."""
        reserva_id, monto_centavos, documento, correo, descripcion = _validar_solicitud_cobro(
            solicitud
        )
        with self._lock:
            paso = self._resolver_paso_cobro(reserva_id=reserva_id, documento=documento)
            if not isinstance(paso, EstadoPago):
                raise PasarelaPagoError(
                    "Falla técnica o timeout simulado al comunicarse con PasarelaSimuladaA."
                )

            referencia = self._generar_referencia_unica()
            estado_wompi = _DOMINIO_A_WOMPI[paso]
            self._transacciones[referencia] = _RegistroTransaccionWompi(
                id_transaccion=referencia,
                referencia_comercio=str(reserva_id),
                monto_en_centavos=monto_centavos,
                moneda="COP",
                documento_pagador=documento,
                correo_pagador=correo,
                concepto=descripcion,
                estado_wompi=estado_wompi,
            )
            return ResultadoPago(
                estado=paso,
                proveedor_pasarela=PROVEEDOR_PASARELA_A,
                referencia_externa=referencia,
                detalle=f"[WompiMock] Transacción {estado_wompi.value} ({referencia}).",
            )

    def consultar_estado(self, referencia_externa: str) -> ResultadoPago:
        """Consulta y resuelve el estado actual de una referencia en `PasarelaSimuladaA`."""
        referencia = _validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa a consultar no puede estar vacía.",
        )
        with self._lock:
            if self._simular_falla:
                raise PasarelaPagoError(
                    "Falla técnica o timeout simulado al consultar estado en PasarelaSimuladaA."
                )

            registro = self._transacciones.get(referencia)
            if (
                registro is not None
                and registro.estado_wompi is _EstadoTransaccionWompi.VOIDED_REFUNDED
            ):
                raise PasarelaPagoError(
                    f"La transacción '{referencia}' ya figura como reembolsada en PasarelaSimuladaA."
                )

            if referencia in self._reglas_referencia:
                paso_ref = self._consumir_regla(
                    secuencia=self._reglas_referencia[referencia],
                    cursores=self._cursores_referencia,
                    clave=referencia,
                )
                if not isinstance(paso_ref, EstadoPago):
                    raise PasarelaPagoError(
                        f"Timeout simulado al consultar la referencia '{referencia}' en PasarelaSimuladaA."
                    )
                if registro is not None:
                    registro.estado_wompi = _DOMINIO_A_WOMPI[paso_ref]
                codigo_wompi = _DOMINIO_A_WOMPI[paso_ref]
                return ResultadoPago(
                    estado=paso_ref,
                    proveedor_pasarela=PROVEEDOR_PASARELA_A,
                    referencia_externa=referencia,
                    detalle=f"[WompiMock] Consulta {codigo_wompi.value} ({referencia}).",
                )

            if registro is not None:
                estado_actual = _WOMPI_A_DOMINIO[registro.estado_wompi]
                if estado_actual is EstadoPago.pendiente and self._estado_consulta is not None:
                    if not isinstance(self._estado_consulta, EstadoPago):
                        raise PasarelaPagoError(
                            "Falla técnica simulada al consultar pago pendiente en PasarelaSimuladaA."
                        )
                    registro.estado_wompi = _DOMINIO_A_WOMPI[self._estado_consulta]
                    estado_actual = self._estado_consulta
                return ResultadoPago(
                    estado=estado_actual,
                    proveedor_pasarela=PROVEEDOR_PASARELA_A,
                    referencia_externa=referencia,
                    detalle=f"[WompiMock] Consulta {registro.estado_wompi.value} ({referencia}).",
                )

            estado_externo = self._resolver_consulta_sin_registro()
            codigo_externo = _DOMINIO_A_WOMPI[estado_externo]
            return ResultadoPago(
                estado=estado_externo,
                proveedor_pasarela=PROVEEDOR_PASARELA_A,
                referencia_externa=referencia,
                detalle=f"[WompiMock] Consulta {codigo_externo.value} ({referencia}).",
            )

    def solicitar_reembolso(
        self,
        referencia_externa: str,
        monto_cop: Decimal,
        clave_idempotencia: str,
    ) -> ResultadoPago:
        """Ejecuta de forma idempotente el reembolso total de una transacción en `PasarelaSimuladaA`."""
        referencia = _validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa para el reembolso no puede estar vacía.",
        )
        monto_entero = _validar_monto_cop(monto_cop)
        clave = _validar_texto_no_vacio(
            clave_idempotencia,
            "La clave de idempotencia del reembolso no puede estar vacía.",
        )
        monto_centavos = int(monto_entero) * 100

        with self._lock:
            if self._simular_falla:
                raise PasarelaPagoError(
                    "Falla técnica simulada al procesar reembolso en PasarelaSimuladaA."
                )

            previo = self._reembolsos_idempotentes.get(clave)
            if previo is not None:
                if previo.referencia_externa != referencia:
                    raise PasarelaPagoError(
                        "La clave de idempotencia ya fue utilizada para otra referencia externa."
                    )
                return previo

            registro = self._transacciones.get(referencia)
            if registro is not None:
                if registro.estado_wompi is _EstadoTransaccionWompi.DECLINED:
                    raise PasarelaPagoError(
                        f"No es posible reembolsar la transacción rechazada '{referencia}'."
                    )
                if registro.monto_en_centavos != monto_centavos:
                    raise PasarelaPagoError(
                        f"El monto a reembolsar no coincide con el registrado en '{referencia}'."
                    )
                registro.estado_wompi = _EstadoTransaccionWompi.VOIDED_REFUNDED
            else:
                self._transacciones[referencia] = _RegistroTransaccionWompi(
                    id_transaccion=referencia,
                    referencia_comercio="reembolso-externo",
                    monto_en_centavos=monto_centavos,
                    moneda="COP",
                    documento_pagador="0000000000",
                    correo_pagador="reembolso@ucaldas.edu.co",
                    concepto="Reembolso idempotente",
                    estado_wompi=_EstadoTransaccionWompi.VOIDED_REFUNDED,
                )

            resultado = ResultadoPago(
                estado=EstadoPago.reembolsado,
                proveedor_pasarela=PROVEEDOR_PASARELA_A,
                referencia_externa=referencia,
                detalle=(
                    f"[WompiMock] Reembolso {_EstadoTransaccionWompi.VOIDED_REFUNDED.value} "
                    f"({referencia})."
                ),
            )
            self._reembolsos_idempotentes[clave] = resultado
            return resultado

    @staticmethod
    def _validar_estado_consulta(valor: EstadoPago | str | None) -> EstadoPago | str | None:
        if valor is None:
            return None
        if isinstance(valor, EstadoPago):
            return _normalizar_paso_simulacion(valor, "estado_consulta")
        candidato: object = valor
        if not isinstance(candidato, str):
            raise ValueError("El parámetro 'estado_consulta' debe ser texto o EstadoPago.")
        if not candidato.strip():
            return None
        return _normalizar_paso_simulacion(candidato, "estado_consulta")

    def _generar_referencia_unica(self) -> str:
        while True:
            self._consecutivo += 1
            candidata = f"{_PREFIJO_REFERENCIA_A}{self._consecutivo:03d}"
            if candidata not in self._transacciones:
                return candidata

    def _resolver_paso_cobro(self, *, reserva_id: UUID, documento: str) -> EstadoPago | str:
        if self._simular_falla:
            return _PASO_FALLA_TECNICA
        if documento in self._reglas_documento:
            return self._consumir_regla(
                secuencia=self._reglas_documento[documento],
                cursores=self._cursores_documento,
                clave=documento,
            )
        if self._secuencia_estados:
            return self._consumir_regla(
                secuencia=self._secuencia_estados,
                cursores=self._cursores_reserva,
                clave=reserva_id,
            )
        return self._estado_defecto

    def _resolver_consulta_sin_registro(self) -> EstadoPago:
        if self._estado_consulta is None:
            return EstadoPago.pendiente
        if not isinstance(self._estado_consulta, EstadoPago):
            raise PasarelaPagoError(
                "Falla técnica simulada al consultar referencia externa en PasarelaSimuladaA."
            )
        return self._estado_consulta

    @staticmethod
    def _consumir_regla[K](
        *,
        secuencia: tuple[EstadoPago | str, ...],
        cursores: dict[K, int],
        clave: K,
    ) -> EstadoPago | str:
        cursor_actual = cursores.get(clave, 0)
        indice = min(cursor_actual, len(secuencia) - 1)
        cursores[clave] = cursor_actual + 1
        return secuencia[indice]


if TYPE_CHECKING:

    def _verificar_puerto_a(adaptador: PasarelaSimuladaA) -> PasarelaPago:
        return adaptador
