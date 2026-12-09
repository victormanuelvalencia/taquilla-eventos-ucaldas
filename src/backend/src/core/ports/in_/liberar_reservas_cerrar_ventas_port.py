"""Puerto de entrada del caso de uso CU-09 (Liberar reservas vencidas y cerrar ventas)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class ResultadoExpiracionReservas:
    """Resultado puro de la ejecución de expiración de reservas vencidas en UTC."""

    reservas_vencidas: int
    ejecutado_en: datetime


class LiberarReservasYCerrarVentasPort(Protocol):
    """Puerto de entrada para liberar reservas vencidas de 10 minutos (ADR-003, ADR-005)."""

    def ejecutar(self) -> ResultadoExpiracionReservas:
        """Expira atómicamente las reservas vigentes cuyo plazo de 10 minutos ya venció."""
        ...
