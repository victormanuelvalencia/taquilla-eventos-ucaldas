"""Adaptadores de entrada periódicos (schedulers) para tareas programadas (CU-09)."""

from .planificador_expiracion import (
    INTERVALO_EXPIRACION_SEGUNDOS_DEFECTO,
    PlanificadorExpiracion,
)

__all__ = [
    "INTERVALO_EXPIRACION_SEGUNDOS_DEFECTO",
    "PlanificadorExpiracion",
]
