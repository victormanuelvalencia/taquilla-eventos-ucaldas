"""Adaptador de salida PasarelaSimuladaA (estilo WompiMock) para PasarelaPago (ADR-004, CU-06)."""

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from threading import Lock
from typing import TYPE_CHECKING, Final
from uuid import UUID

from ....core.domain import EstadoPago, PasarelaPagoError
from ....core.ports.out import ResultadoPago, SolicitudCobro
from ._reglas_simulacion import (
    ConfiguracionSimulacionPasarela,
    EntradaReglaSimulacion,
    MotorReglasSimulacion,
    parsear_booleano_entorno,
    validar_booleano,
    validar_estado_pago,
    validar_monto_cop,
    validar_solicitud_cobro,
    validar_texto_no_vacio,
    validar_uuid,
)

if TYPE_CHECKING:
    from ....core.ports.out import PasarelaPago

PROVEEDOR_PASARELA_A: Final[str] = "simulada_a"
_PREFIJO_REFERENCIA_A: Final[str] = "REF-A-"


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


class PasarelaSimuladaA:
    """Primera implementación intercambiable de `PasarelaPago` (`simulada_a`, estilo WompiMock).

    Cumple `ADR-004` y `EAC-02`:
    - Genera referencias externas con formato propio `REF-A-001`, `REF-A-002`, ...
    - Mapea estados internos `APPROVED`, `DECLINED`, `PENDING` y `VOIDED_REFUNDED` y almacena
      montos internos en centavos de COP.
    - Delega el parseo `.env` y los cursores de simulación a `MotorReglasSimulacion` sin tocar `core/`.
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
        simular_falla_reembolso: bool = False,
        referencias_falla_reembolso: Sequence[str] = (),
    ) -> None:
        self._lock = Lock()
        self._motor = MotorReglasSimulacion(
            estado_defecto=estado_defecto,
            simular_falla=simular_falla,
            estado_consulta=estado_consulta,
            secuencia_estados=secuencia_estados,
            reglas_documento=reglas_documento,
            reglas_referencia=reglas_referencia,
        )
        self._simular_falla_reembolso: bool = validar_booleano(
            simular_falla_reembolso,
            "simular_falla_reembolso",
        )
        self._referencias_falla_reembolso: set[str] = {
            item.strip() for item in referencias_falla_reembolso if item.strip()
        }
        self._consecutivo: int = 0
        self._transacciones: dict[str, _RegistroTransaccionWompi] = {}
        self._reembolsos_idempotentes: dict[str, ResultadoPago] = {}

    @classmethod
    def desde_entorno(cls, entorno: Mapping[str, str] | None = None) -> "PasarelaSimuladaA":
        """Construye `PasarelaSimuladaA` leyendo la configuración externa desde variables de entorno."""
        fuente: Mapping[str, str] = os.environ if entorno is None else entorno
        config = ConfiguracionSimulacionPasarela.desde_entorno(fuente)
        simular_falla_reembolso = parsear_booleano_entorno(
            fuente.get("PASARELA_SIMULAR_FALLA_REEMBOLSO", "false"),
            "PASARELA_SIMULAR_FALLA_REEMBOLSO",
            defecto=False,
        )
        refs_raw = fuente.get("PASARELA_REEMBOLSO_FALLA_REFERENCIAS", "")
        referencias_falla_reembolso = tuple(
            item.strip() for item in refs_raw.replace(";", ",").split(",") if item.strip()
        )
        return cls(
            estado_defecto=config.estado_defecto,
            simular_falla=config.simular_falla,
            estado_consulta=config.estado_consulta,
            secuencia_estados=config.secuencia_estados,
            reglas_documento=config.reglas_documento,
            reglas_referencia=config.reglas_referencia,
            simular_falla_reembolso=simular_falla_reembolso,
            referencias_falla_reembolso=referencias_falla_reembolso,
        )

    @property
    def simular_falla(self) -> bool:
        """Indica si la pasarela está configurada globalmente para simular falla técnica."""
        with self._lock:
            return self._motor.simular_falla

    def establecer_falla(self, activar: bool) -> None:
        """Activa o desactiva la simulación global de indisponibilidad o timeout."""
        with self._lock:
            self._motor.establecer_falla(activar)

    def establecer_falla_reembolso(self, activar: bool) -> None:
        """Activa o desactiva la simulación de falla técnica exclusiva para reembolsos."""
        with self._lock:
            self._simular_falla_reembolso = validar_booleano(activar, "activar")

    def configurar_falla_reembolso_referencia(
        self,
        referencia_externa: str,
        activar: bool = True,
    ) -> None:
        """Activa o desactiva falla simulada de reembolso para una referencia puntual."""
        referencia = validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa para simular falla de reembolso no puede estar vacía.",
        )
        flag = validar_booleano(activar, "activar")
        with self._lock:
            if flag:
                self._referencias_falla_reembolso.add(referencia)
            else:
                self._referencias_falla_reembolso.discard(referencia)

    def establecer_estado_defecto(self, estado: EstadoPago | str) -> None:
        """Actualiza el estado inicial por defecto retornado en `iniciar_pago`."""
        with self._lock:
            self._motor.establecer_estado_defecto(estado)

    def establecer_estado_consulta(self, estado: EstadoPago | str | None) -> None:
        """Define la transición aplicada al consultar transacciones pendientes sin regla puntual."""
        with self._lock:
            self._motor.establecer_estado_consulta(estado)

    def configurar_secuencia_estados(self, secuencia: Sequence[EstadoPago | str]) -> None:
        """Configura una secuencia de respuestas por reserva para intentos sucesivos de cobro."""
        with self._lock:
            self._motor.configurar_secuencia_estados(secuencia)

    def configurar_regla_documento(
        self,
        documento: str,
        regla: EntradaReglaSimulacion,
    ) -> None:
        """Asocia un estado o secuencia de estados/falla a un documento de comprador."""
        with self._lock:
            self._motor.configurar_regla_documento(documento, regla)

    def configurar_regla_referencia(
        self,
        referencia_externa: str,
        regla: EntradaReglaSimulacion,
    ) -> None:
        """Asocia un estado o secuencia de transición para `consultar_estado` sobre una referencia."""
        with self._lock:
            self._motor.configurar_regla_referencia(referencia_externa, regla)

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
        referencia = validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa de la transacción preexistente no puede estar vacía.",
        )
        reserva_valida = validar_uuid(
            reserva_id,
            "El identificador de reserva debe ser un UUID válido.",
        )
        estado_valido = validar_estado_pago(
            estado,
            "El estado de la transacción preexistente no es válido.",
        )
        monto_entero = validar_monto_cop(monto_cop)
        with self._lock:
            self._motor.descartar_estado_externo(referencia)
            self._transacciones[referencia] = _RegistroTransaccionWompi(
                id_transaccion=referencia,
                referencia_comercio=str(reserva_valida),
                monto_en_centavos=int(monto_entero) * 100,
                moneda="COP",
                documento_pagador=comprador_documento.strip() or "0000000000",
                correo_pagador=comprador_correo.strip() or "demo@ucaldas.edu.co",
                concepto=descripcion.strip() or "Transacción semilla",
                estado_wompi=_DOMINIO_A_WOMPI[estado_valido],
            )

    def limpiar_reglas(self) -> None:
        """Restablece las reglas dinámicas y cursores de simulación conservando las transacciones."""
        with self._lock:
            self._motor.limpiar_reglas()
            self._simular_falla_reembolso = False
            self._referencias_falla_reembolso.clear()

    def nombre_proveedor(self) -> str:
        """Retorna el identificador estable de la primera pasarela simulada (`simulada_a`)."""
        return PROVEEDOR_PASARELA_A

    def iniciar_pago(self, solicitud: SolicitudCobro) -> ResultadoPago:
        """Procesa un cobro simulado estilo WompiMock sin exponer detalles de simulación al núcleo."""
        reserva_id, monto_cop, documento, correo, descripcion = validar_solicitud_cobro(solicitud)
        monto_centavos = int(monto_cop) * 100

        with self._lock:
            estado_resuelto = self._motor.resolver_cobro(
                reserva_id=reserva_id,
                documento=documento,
                mensaje_falla=(
                    "Falla técnica o timeout simulado al comunicarse con PasarelaSimuladaA."
                ),
            )
            referencia = self._generar_referencia_unica()
            estado_wompi = _DOMINIO_A_WOMPI[estado_resuelto]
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
                estado=estado_resuelto,
                proveedor_pasarela=PROVEEDOR_PASARELA_A,
                referencia_externa=referencia,
                detalle=f"[WompiMock] Transacción {estado_wompi.value} ({referencia}).",
            )

    def consultar_estado(self, referencia_externa: str) -> ResultadoPago:
        """Consulta el estado actual de una referencia en `PasarelaSimuladaA`."""
        referencia = validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa a consultar no puede estar vacía.",
        )
        with self._lock:
            registro = self._transacciones.get(referencia)
            if (
                registro is not None
                and registro.estado_wompi is _EstadoTransaccionWompi.VOIDED_REFUNDED
            ):
                if self._motor.simular_falla:
                    raise PasarelaPagoError(
                        "Falla técnica o timeout simulado al consultar estado en PasarelaSimuladaA."
                    )
                raise PasarelaPagoError(
                    f"La transacción '{referencia}' ya figura como reembolsada en PasarelaSimuladaA."
                )

            estado_registrado = (
                _WOMPI_A_DOMINIO[registro.estado_wompi] if registro is not None else None
            )
            estado_final = self._motor.resolver_consulta(
                referencia=referencia,
                estado_registrado=estado_registrado,
                mensaje_falla_global=(
                    "Falla técnica o timeout simulado al consultar estado en PasarelaSimuladaA."
                ),
                mensaje_falla_referencia=(
                    f"Timeout simulado al consultar la referencia '{referencia}' "
                    "en PasarelaSimuladaA."
                ),
                mensaje_falla_consulta=(
                    "Falla técnica simulada al consultar pago pendiente en PasarelaSimuladaA."
                ),
            )
            codigo_wompi = _DOMINIO_A_WOMPI[estado_final]
            if registro is not None and estado_registrado is EstadoPago.pendiente:
                registro.estado_wompi = codigo_wompi

            return ResultadoPago(
                estado=estado_final,
                proveedor_pasarela=PROVEEDOR_PASARELA_A,
                referencia_externa=referencia,
                detalle=f"[WompiMock] Consulta {codigo_wompi.value} ({referencia}).",
            )

    def solicitar_reembolso(
        self,
        referencia_externa: str,
        monto_cop: Decimal,
        clave_idempotencia: str,
    ) -> ResultadoPago:
        """Ejecuta de forma idempotente el reembolso total de una transacción en `PasarelaSimuladaA`."""
        referencia = validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa para el reembolso no puede estar vacía.",
        )
        monto_entero = validar_monto_cop(monto_cop)
        clave = validar_texto_no_vacio(
            clave_idempotencia,
            "La clave de idempotencia del reembolso no puede estar vacía.",
        )
        monto_centavos = int(monto_entero) * 100

        with self._lock:
            if (
                self._motor.simular_falla
                or self._simular_falla_reembolso
                or referencia in self._referencias_falla_reembolso
            ):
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
                if registro.estado_wompi is _EstadoTransaccionWompi.VOIDED_REFUNDED:
                    raise PasarelaPagoError(
                        f"La transacción '{referencia}' ya fue reembolsada con otra clave de "
                        "idempotencia."
                    )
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
                self._motor.descartar_estado_externo(referencia)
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

    def _generar_referencia_unica(self) -> str:
        while True:
            self._consecutivo += 1
            candidata = f"{_PREFIJO_REFERENCIA_A}{self._consecutivo:03d}"
            if candidata not in self._transacciones:
                return candidata


if TYPE_CHECKING:

    def _verificar_puerto_a(adaptador: PasarelaSimuladaA) -> PasarelaPago:
        return adaptador
