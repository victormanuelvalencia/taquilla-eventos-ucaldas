"""Puerto de entrada del caso de uso CU-02 (Publicar evento en cartelera)."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from ...domain import Evento


@dataclass(frozen=True)
class PublicarEventoComando:
    """Comando para publicar en cartelera un evento propio en estado borrador."""

    organizador_id: UUID
    evento_id: UUID


class PublicarEventoPort(Protocol):
    """Puerto de entrada para publicar eventos propios en estado borrador en cartelera."""

    def publicar_evento(self, comando: PublicarEventoComando) -> Evento:
        """Publica en cartelera un evento propio en estado borrador con sus localidades validadas."""
        ...
