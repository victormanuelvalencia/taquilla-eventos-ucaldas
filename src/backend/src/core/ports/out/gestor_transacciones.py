"""Puerto de salida para gestionar transacciones ACID y bloqueos lógicos."""

from collections.abc import Callable
from typing import Protocol, TypeVar
from uuid import UUID

_T = TypeVar("_T")


class GestorTransacciones(Protocol):
    """Puerto de salida para ejecutar operaciones atómicas en transacción y adquirir bloqueos."""

    def ejecutar_en_transaccion(self, operacion: Callable[[], _T]) -> _T:
        """Ejecuta una operación completa dentro de una transacción ACID (COMMIT o ROLLBACK)."""
        ...

    def bloquear_comprador_evento(self, evento_id: UUID, documento: str) -> None:
        """Adquiere el bloqueo lógico transaccional para (evento_id, documento) en la transacción activa."""
        ...

    def bloquear_reserva(self, reserva_id: UUID) -> None:
        """Adquiere el bloqueo lógico transaccional para `reserva_id` en la transacción activa."""
        ...
