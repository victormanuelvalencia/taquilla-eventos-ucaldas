"""Puerto de salida para la persistencia y consulta de intentos de pago y bitácora de compensaciones."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from ...domain import Pago


@dataclass(frozen=True)
class FallaCompensacion:
    """Registro puro de una falla técnica de reembolso o notificación para bitácora (ADR-005 / DT-03)."""

    tipo_evento: str
    pago_id: UUID | None
    evento_id: UUID | None
    proveedor_pasarela: str | None
    referencia_externa: str | None
    detalle_error: str
    registrado_en: datetime


class RepositorioPagos(Protocol):
    """Puerto de salida para consultar, registrar y actualizar intentos de pago de una reserva."""

    def listar_pagos_reserva(self, reserva_id: UUID) -> list[Pago]:
        """Retorna los intentos de pago asociados a una reserva ordenados cronológicamente."""
        ...

    def obtener_pago_pendiente_reserva(self, reserva_id: UUID) -> Pago | None:
        """Retorna el pago en estado pendiente de una reserva, o None si no existe."""
        ...

    def guardar_pago(self, pago: Pago) -> None:
        """Persiste un nuevo intento de pago dentro de la transacción activa."""
        ...

    def actualizar_pago(self, pago: Pago) -> None:
        """Persiste la transición de estado y marca de actualización de un pago existente."""
        ...


class RepositorioPagosConfirmacionTardia(RepositorioPagos, Protocol):
    """Sub-protocolo segregado para consultar y bloquear pagos por clave externa en CU-07."""

    def obtener_por_proveedor_y_referencia(
        self,
        proveedor_pasarela: str,
        referencia_externa: str,
    ) -> Pago | None:
        """Retorna el pago registrado para el par (proveedor_pasarela, referencia_externa) o None."""
        ...

    def obtener_por_proveedor_y_referencia_para_actualizacion(
        self,
        proveedor_pasarela: str,
        referencia_externa: str,
    ) -> Pago | None:
        """Obtiene y bloquea pesimistamente (FOR UPDATE) el pago por clave externa en la transacción."""
        ...


class RepositorioPagosCancelacion(RepositorioPagos, Protocol):
    """Sub-protocolo segregado para consultar y reembolsar pagos aprobados al cancelar un evento (CU-10)."""

    def listar_pagos_aprobados_evento(self, evento_id: UUID) -> list[Pago]:
        """Retorna los pagos en estado aprobado asociados a reservas del evento ordenados cronológicamente."""
        ...


class RegistroBitacoraCompensacion(Protocol):
    """Puerto de salida segregado para registrar fallas de compensación y notificación (CU-07 / CU-10)."""

    def registrar_falla_compensacion(self, falla: FallaCompensacion) -> None:
        """Persiste un registro en bitácora de compensaciones para trazabilidad y reintento controlado."""
        ...


class ConsultorBoletasReserva(Protocol):
    """Puerto de salida segregado para verificar cuántas boletas están persistidas para una reserva."""

    def contar_boletas_reserva(self, reserva_id: UUID) -> int:
        """Retorna la cantidad de boletas persistidas asociadas a la reserva indicada."""
        ...
