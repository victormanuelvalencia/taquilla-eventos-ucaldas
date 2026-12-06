"""Adaptadores de salida intercambiables para el puerto PasarelaPago (ADR-004, CU-06)."""

from .pasarela_simulada_a import PROVEEDOR_PASARELA_A, PasarelaSimuladaA
from .pasarela_simulada_b import PROVEEDOR_PASARELA_B, PasarelaSimuladaB

__all__ = [
    "PROVEEDOR_PASARELA_A",
    "PROVEEDOR_PASARELA_B",
    "PasarelaSimuladaA",
    "PasarelaSimuladaB",
]
