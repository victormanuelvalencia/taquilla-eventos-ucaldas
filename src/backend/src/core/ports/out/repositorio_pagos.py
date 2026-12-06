"""Puerto de salida para la persistencia y consulta de intentos de pago."""

from typing import Protocol
from uuid import UUID

from ...domain import Pago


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
