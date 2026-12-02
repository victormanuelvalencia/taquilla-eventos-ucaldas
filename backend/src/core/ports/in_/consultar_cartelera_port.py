"""Puerto de entrada del caso de uso CU-03 (Consultar cartelera pública y disponibilidad)."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class LocalidadDisponibilidad:
    """Proyección pública de una localidad con su precio en COP y cupo disponible."""

    id: UUID
    nombre: str
    precio_cop: Decimal
    cupo_disponible: int


@dataclass(frozen=True)
class EventoCartelera:
    """Proyección pública de un evento en cartelera sin organizador ni aforo total."""

    id: UUID
    nombre: str
    fecha_hora_inicio: datetime
    lugar: str
    localidades: list[LocalidadDisponibilidad]


class ConsultarCarteleraPort(Protocol):
    """Puerto de entrada para consultar la cartelera pública y disponibilidad por evento."""

    def listar_cartelera(
        self,
        texto_busqueda: str | None = None,
        fecha_inicio_utc: datetime | None = None,
        fecha_fin_utc: datetime | None = None,
    ) -> list[EventoCartelera]:
        """Lista eventos publicados no iniciados en orden cronológico con sus cupos disponibles."""
        ...

    def consultar_evento(self, evento_id: UUID) -> EventoCartelera:
        """Retorna el detalle público y cupos disponibles de un evento vigente en cartelera."""
        ...
