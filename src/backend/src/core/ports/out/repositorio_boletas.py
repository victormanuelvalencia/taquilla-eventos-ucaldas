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

    def contar_boletas_emitidas_localidad(self, localidad_id: UUID) -> int:
        """Retorna la cantidad total de boletas emitidas para una localidad específica."""
        ...

    def contar_boletas_comprador_evento(self, evento_id: UUID, documento: str) -> int:
        """Retorna la cantidad de boletas pagadas o emitidas del comprador para un evento."""
        ...

    def existe_boleta_con_descuento_sia(self, evento_id: UUID, documento: str) -> bool:
        """Indica si el comprador ya posee una boleta pagada con descuento SIA en el evento."""
        ...
