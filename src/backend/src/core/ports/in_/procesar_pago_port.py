"""Puerto de entrada del caso de uso CU-06 (Procesar y reintentar pago de reserva)."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from ...domain import EstadoPago, EstadoReserva
from .emitir_y_entregar_boletas_port import BoletaEmitida


@dataclass(frozen=True)
class ProcesarPagoComando:
    """Comando puro de negocio para procesar o reintentar el pago de una reserva vigente."""

    reserva_id: UUID


@dataclass(frozen=True)
class ResultadoProcesoPago:
    """Resultado de procesar, confirmar (0 COP) o consultar el estado del pago de una reserva."""

    reserva_id: UUID
    reserva_estado: EstadoReserva
    expira_en: datetime
    monto_total_cop: Decimal
    pago_id: UUID | None
    pago_estado: EstadoPago | None
    proveedor_pasarela: str | None
    referencia_externa: str | None
    mensaje: str
    boletas_emitidas: list[BoletaEmitida] = field(default_factory=list)
    advertencia_emision: str | None = None


class ProcesarPagoPort(Protocol):
    """Puerto de entrada para procesar pagos, confirmar reservas gratuitas y consultar pagos pendientes."""

    def procesar_pago(self, comando: ProcesarPagoComando) -> ResultadoProcesoPago:
        """Procesa o reintenta el pago de una reserva vigente o confirma una reserva de 0 COP."""
        ...

    def consultar_estado_pago(self, reserva_id: UUID) -> ResultadoProcesoPago:
        """Consulta y actualiza el estado de un pago pendiente mientras la reserva siga vigente."""
        ...
