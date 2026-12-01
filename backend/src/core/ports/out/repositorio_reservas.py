"""Puerto de salida para consultar la ocupación por reservas vigentes."""

from datetime import datetime
from typing import Protocol
from uuid import UUID


class RepositorioReservas(Protocol):
    """Puerto de salida para consultar cupos apartados por reservas temporales vigentes."""

    def contar_cupos_vigentes_por_localidad(
        self,
        evento_ids: list[UUID],
        ahora: datetime,
    ) -> dict[UUID, int]:
        """Retorna la suma de cupos en reservas vigentes (expira_en > ahora) por localidad."""
        ...
