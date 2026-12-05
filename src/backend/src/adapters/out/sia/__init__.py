"""Adaptadores de salida para integración con el SIA universitario (ADR-004)."""

from .sia_simulado import VINCULACIONES_SIA_DEMO, SIASimulado

__all__ = [
    "SIASimulado",
    "VINCULACIONES_SIA_DEMO",
]
