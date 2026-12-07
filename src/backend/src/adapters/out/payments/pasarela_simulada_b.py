"""Adaptador de salida PasarelaSimuladaB (estilo PayUMock) para PasarelaPago (ADR-004, CU-06)."""

import hashlib
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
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

PROVEEDOR_PASARELA_B: Final[str] = "simulada_b"
_PREFIJO_REFERENCIA_B: Final[str] = "REF-B-"

# Mapeo interno estilo PayU (state_pol numérico + código POL propio, independiente de Pasarela A)
_CODIGO_POL_APROBADO: Final[tuple[int, str]] = (4, "POL_APPROVED")
_CODIGO_POL_RECHAZADO: Final[tuple[int, str]] = (6, "POL_DECLINED")
_CODIGO_POL_PENDIENTE: Final[tuple[int, str]] = (7, "POL_PENDING")
_CODIGO_POL_REEMBOLSADO: Final[tuple[int, str]] = (15, "POL_REFUNDED")

_DOMINIO_A_POL: Final[dict[EstadoPago, tuple[int, str]]] = {
    EstadoPago.aprobado: _CODIGO_POL_APROBADO,
    EstadoPago.rechazado: _CODIGO_POL_RECHAZADO,
    EstadoPago.pendiente: _CODIGO_POL_PENDIENTE,
    EstadoPago.reembolsado: _CODIGO_POL_REEMBOLSADO,
}

_STATE_POL_A_DOMINIO: Final[dict[int, EstadoPago]] = {
    4: EstadoPago.aprobado,
    6: EstadoPago.rechazado,
    7: EstadoPago.pendiente,
    15: EstadoPago.reembolsado,
}


@dataclass
class _OrdenPagoPayU:
    """Estructura interna de orden en PasarelaSimuladaB (modelo independiente de PasarelaSimuladaA)."""

    order_id: int
    transaction_code: str
    reference_sale: str
    tx_value_cop: Decimal
    buyer_dni: str
    buyer_email: str
    description: str
    state_pol: int
    response_code_pol: str


class PasarelaSimuladaB:
    """Segunda implementación intercambiable de `PasarelaPago` (`simulada_b`, estilo PayUMock).

    Demuestra la independencia del contrato `PasarelaPago` (`ADR-004`, `EAC-02`):
    - Genera referencias propias `REF-B-0001-XXXX` con huella `blake2s` por orden y reserva.
    - Utiliza un modelo interno distinto basado en órdenes PayU (`state_pol` numérico `4`/`6`/`7`/`15`
      y `response_code_pol` `POL_*`).
    - Delega el parseo `.env` y el motor de simulación a `MotorReglasSimulacion` con `0` cambios en `core/`.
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
        self._ultimo_order_id: int = 0
        self._ordenes_por_codigo: dict[str, _OrdenPagoPayU] = {}
        self._reembolsos_por_llave: dict[str, ResultadoPago] = {}

    @classmethod
    def desde_entorno(cls, entorno: Mapping[str, str] | None = None) -> "PasarelaSimuladaB":
        """Construye `PasarelaSimuladaB` leyendo las variables de configuración externa."""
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
        """Indica si la pasarela B simula actualmente indisponibilidad de comunicación."""
        with self._lock:
            return self._motor.simular_falla

    def establecer_falla(self, activar: bool) -> None:
        """Activa o desactiva la simulación global de error de red (`POL_COMMUNICATION_ERROR`)."""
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
        codigo_tx = validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa para simular falla de reembolso no puede estar vacía.",
        )
        flag = validar_booleano(activar, "activar")
        with self._lock:
            if flag:
                self._referencias_falla_reembolso.add(codigo_tx)
            else:
                self._referencias_falla_reembolso.discard(codigo_tx)

    def establecer_estado_defecto(self, estado: EstadoPago | str) -> None:
        """Cambia el estado inicial por defecto aplicado cuando no existen reglas específicas."""
        with self._lock:
            self._motor.establecer_estado_defecto(estado)

    def establecer_estado_consulta(self, estado: EstadoPago | str | None) -> None:
        """Configura el resultado por defecto al consultar órdenes en estado `POL_PENDING`."""
        with self._lock:
            self._motor.establecer_estado_consulta(estado)

    def configurar_secuencia_estados(self, secuencia: Sequence[EstadoPago | str]) -> None:
        """Define la secuencia de estados simulados por reserva en `iniciar_pago`."""
        with self._lock:
            self._motor.configurar_secuencia_estados(secuencia)

    def configurar_regla_documento(
        self,
        documento: str,
        regla: EntradaReglaSimulacion,
    ) -> None:
        """Registra una regla o secuencia de simulación asociada al documento del comprador."""
        with self._lock:
            self._motor.configurar_regla_documento(documento, regla)

    def configurar_regla_referencia(
        self,
        referencia_externa: str,
        regla: EntradaReglaSimulacion,
    ) -> None:
        """Registra una regla o secuencia de consulta asociada a una referencia externa."""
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
        descripcion: str = "Orden semilla",
    ) -> None:
        """Carga en memoria una orden preexistente para consultas o reembolsos de datos demo."""
        codigo = validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa de la orden preexistente no puede estar vacía.",
        )
        reserva_valida = validar_uuid(
            reserva_id,
            "El identificador de reserva debe ser un UUID válido.",
        )
        estado_valido = validar_estado_pago(
            estado,
            "El estado de la orden preexistente no es válido.",
        )
        monto = validar_monto_cop(monto_cop)
        state_pol, response_code = _DOMINIO_A_POL[estado_valido]
        with self._lock:
            self._motor.descartar_estado_externo(codigo)
            self._ultimo_order_id += 1
            self._ordenes_por_codigo[codigo] = _OrdenPagoPayU(
                order_id=self._ultimo_order_id,
                transaction_code=codigo,
                reference_sale=str(reserva_valida),
                tx_value_cop=monto,
                buyer_dni=comprador_documento.strip() or "0000000000",
                buyer_email=comprador_correo.strip() or "demo@ucaldas.edu.co",
                description=descripcion.strip() or "Orden semilla",
                state_pol=state_pol,
                response_code_pol=response_code,
            )

    def limpiar_reglas(self) -> None:
        """Limpia las reglas y contadores de simulación conservando las órdenes ya creadas."""
        with self._lock:
            self._motor.limpiar_reglas()
            self._simular_falla_reembolso = False
            self._referencias_falla_reembolso.clear()

    def nombre_proveedor(self) -> str:
        """Retorna el identificador estable de la segunda pasarela simulada (`simulada_b`)."""
        return PROVEEDOR_PASARELA_B

    def iniciar_pago(self, solicitud: SolicitudCobro) -> ResultadoPago:
        """Inicia una orden de pago simulada estilo PayUMock con formato propio `REF-B-*`."""
        reserva_id, monto_cop, dni, email, descripcion = validar_solicitud_cobro(solicitud)
        with self._lock:
            decision = self._motor.resolver_cobro(
                reserva_id=reserva_id,
                documento=dni,
                mensaje_falla=(
                    "Error de comunicación simulado (POL_COMMUNICATION_ERROR) "
                    "en PasarelaSimuladaB."
                ),
            )
            order_id, codigo_tx = self._emitir_codigo_transaccion_b(reserva_id)
            state_pol, response_code = _DOMINIO_A_POL[decision]
            self._ordenes_por_codigo[codigo_tx] = _OrdenPagoPayU(
                order_id=order_id,
                transaction_code=codigo_tx,
                reference_sale=str(reserva_id),
                tx_value_cop=monto_cop,
                buyer_dni=dni,
                buyer_email=email,
                description=descripcion,
                state_pol=state_pol,
                response_code_pol=response_code,
            )
            return ResultadoPago(
                estado=decision,
                proveedor_pasarela=PROVEEDOR_PASARELA_B,
                referencia_externa=codigo_tx,
                detalle=(
                    f"[PayUMock] state_pol={state_pol} ({response_code}) "
                    f"order={order_id} ref={codigo_tx}."
                ),
            )

    def consultar_estado(self, referencia_externa: str) -> ResultadoPago:
        """Consulta el estado actual de una orden en `PasarelaSimuladaB` traduciendo `state_pol`."""
        codigo_tx = validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa a consultar no puede estar vacía.",
        )
        with self._lock:
            orden = self._ordenes_por_codigo.get(codigo_tx)
            if orden is not None and orden.state_pol == _CODIGO_POL_REEMBOLSADO[0]:
                if self._motor.simular_falla:
                    raise PasarelaPagoError(
                        "Error de comunicación simulado al consultar estado en PasarelaSimuladaB."
                    )
                raise PasarelaPagoError(
                    f"La orden '{codigo_tx}' ya figura en estado POL_REFUNDED en PasarelaSimuladaB."
                )

            estado_registrado = (
                _STATE_POL_A_DOMINIO[orden.state_pol] if orden is not None else None
            )
            estado_final = self._motor.resolver_consulta(
                referencia=codigo_tx,
                estado_registrado=estado_registrado,
                mensaje_falla_global=(
                    "Error de comunicación simulado al consultar estado en PasarelaSimuladaB."
                ),
                mensaje_falla_referencia=(
                    f"Timeout simulado al consultar la orden '{codigo_tx}' en PasarelaSimuladaB."
                ),
                mensaje_falla_consulta=(
                    "Falla técnica simulada al consultar orden pendiente en PasarelaSimuladaB."
                ),
            )
            state_pol, response_code = _DOMINIO_A_POL[estado_final]
            if orden is not None and estado_registrado is EstadoPago.pendiente:
                orden.state_pol = state_pol
                orden.response_code_pol = response_code

            return ResultadoPago(
                estado=estado_final,
                proveedor_pasarela=PROVEEDOR_PASARELA_B,
                referencia_externa=codigo_tx,
                detalle=(
                    f"[PayUMock] Consulta state_pol={state_pol} "
                    f"({response_code}) ref={codigo_tx}."
                ),
            )

    def solicitar_reembolso(
        self,
        referencia_externa: str,
        monto_cop: Decimal,
        clave_idempotencia: str,
    ) -> ResultadoPago:
        """Procesa de manera idempotente el reembolso (`POL_REFUNDED`) en `PasarelaSimuladaB`."""
        codigo_tx = validar_texto_no_vacio(
            referencia_externa,
            "La referencia externa para el reembolso no puede estar vacía.",
        )
        monto = validar_monto_cop(monto_cop)
        llave = validar_texto_no_vacio(
            clave_idempotencia,
            "La clave de idempotencia del reembolso no puede estar vacía.",
        )

        with self._lock:
            if (
                self._motor.simular_falla
                or self._simular_falla_reembolso
                or codigo_tx in self._referencias_falla_reembolso
            ):
                raise PasarelaPagoError(
                    "Error de comunicación simulado al solicitar reembolso en PasarelaSimuladaB."
                )

            existente = self._reembolsos_por_llave.get(llave)
            if existente is not None:
                if existente.referencia_externa != codigo_tx:
                    raise PasarelaPagoError(
                        "La clave de idempotencia ya está asociada a otra orden en PasarelaSimuladaB."
                    )
                return existente

            orden = self._ordenes_por_codigo.get(codigo_tx)
            state_reembolso, codigo_reembolso = _CODIGO_POL_REEMBOLSADO
            if orden is not None:
                if orden.state_pol == state_reembolso:
                    raise PasarelaPagoError(
                        f"La orden '{codigo_tx}' ya fue reembolsada con otra clave de "
                        "idempotencia."
                    )
                if orden.state_pol == _CODIGO_POL_RECHAZADO[0]:
                    raise PasarelaPagoError(
                        f"No se admite reembolso para la orden rechazada '{codigo_tx}'."
                    )
                if orden.tx_value_cop != monto:
                    raise PasarelaPagoError(
                        f"El monto solicitado para reembolso no coincide con la orden '{codigo_tx}'."
                    )
                orden.state_pol = state_reembolso
                orden.response_code_pol = codigo_reembolso
            else:
                self._motor.descartar_estado_externo(codigo_tx)
                self._ultimo_order_id += 1
                self._ordenes_por_codigo[codigo_tx] = _OrdenPagoPayU(
                    order_id=self._ultimo_order_id,
                    transaction_code=codigo_tx,
                    reference_sale="reembolso-externo",
                    tx_value_cop=monto,
                    buyer_dni="0000000000",
                    buyer_email="reembolso@ucaldas.edu.co",
                    description="Reembolso idempotente",
                    state_pol=state_reembolso,
                    response_code_pol=codigo_reembolso,
                )

            respuesta = ResultadoPago(
                estado=EstadoPago.reembolsado,
                proveedor_pasarela=PROVEEDOR_PASARELA_B,
                referencia_externa=codigo_tx,
                detalle=(
                    f"[PayUMock] Reembolso state_pol={state_reembolso} "
                    f"({codigo_reembolso}) ref={codigo_tx}."
                ),
            )
            self._reembolsos_por_llave[llave] = respuesta
            return respuesta

    def _emitir_codigo_transaccion_b(self, reserva_id: UUID) -> tuple[int, str]:
        while True:
            self._ultimo_order_id += 1
            order_id = self._ultimo_order_id
            huella = hashlib.blake2s(
                f"{order_id}:{reserva_id}".encode(),
                digest_size=2,
            ).hexdigest().upper()
            codigo = f"{_PREFIJO_REFERENCIA_B}{order_id:04d}-{huella}"
            if codigo not in self._ordenes_por_codigo:
                return order_id, codigo


if TYPE_CHECKING:

    def _verificar_puerto_b(adaptador: PasarelaSimuladaB) -> PasarelaPago:
        return adaptador
