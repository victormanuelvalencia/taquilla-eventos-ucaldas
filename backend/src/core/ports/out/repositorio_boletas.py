"""Puerto de salida para consultar la ocupación por boletas emitidas."""

from typing import Protocol
from uuid import UUID


class RepositorioBoletas(Protocol):
    """Puerto de salida para consultar la cantidad de boletas emitidas por localidad."""

    def contar_boletas_emitidas_por_localidad(
        self,
        evento_ids: list[UUID],
    ) -> dict[UUID, int]:
        """Retorna la cantidad de boletas emitidas agrupadas por identificador de localidad."""
        ...
