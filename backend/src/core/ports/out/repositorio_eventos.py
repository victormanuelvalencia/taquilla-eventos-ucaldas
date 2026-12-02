"""Puerto de salida para la persistencia de organizadores, eventos y localidades."""

from typing import Protocol
from uuid import UUID

from ...domain import Evento, Organizador


class RepositorioEventos(Protocol):
    """Puerto de salida para consultar y persistir organizadores y eventos."""

    def listar_organizadores(self) -> list[Organizador]:
        """Retorna todos los organizadores culturales registrados."""
        ...

    def obtener_organizador(self, organizador_id: UUID) -> Organizador | None:
        """Obtiene un organizador por su identificador o None si no existe."""
        ...

    def guardar_evento(self, evento: Evento) -> None:
        """Persiste un evento nuevo junto con sus localidades iniciales."""
        ...

    def actualizar_evento(self, evento: Evento) -> None:
        """Persiste los cambios y transiciones de estado de un evento existente y sus localidades."""
        ...

    def listar_eventos_por_organizador(self, organizador_id: UUID) -> list[Evento]:
        """Retorna todos los eventos asociados al identificador del organizador."""
        ...

    def obtener_evento(self, evento_id: UUID) -> Evento | None:
        """Obtiene un evento con sus localidades por identificador o None si no existe."""
        ...
