"""Puerto de entrada del caso de uso CU-10 (Cancelar evento cultural)."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from ...domain import Evento


@dataclass(frozen=True)
class CancelarEventoComando:
    """Comando puro de negocio para cancelar un evento propio en estado borrador o publicado."""

    organizador_id: UUID
    evento_id: UUID


@dataclass(frozen=True)
class ResultadoCancelacionEvento:
    """Resumen consolidado de la cancelación del evento, anulaciones, reembolsos y notificaciones."""

    evento: Evento
    reservas_anuladas: int
    reembolsos_exitosos: int
    reembolsos_fallidos: int
    notificaciones_enviadas: int
    notificaciones_fallidas: int
    advertencias: tuple[str, ...] = ()


class CancelarEventoPort(Protocol):
    """Puerto de entrada para cancelar un evento cultural propio y ejecutar compensaciones."""

    def cancelar_evento(self, comando: CancelarEventoComando) -> ResultadoCancelacionEvento:
        """Cancela el evento, anula reservas activas, reembolsa pagos aprobados y notifica compradores."""
        ...
