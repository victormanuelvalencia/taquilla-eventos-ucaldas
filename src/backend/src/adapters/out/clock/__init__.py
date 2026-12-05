"""Adaptadores de salida de tiempo (RelojSistema y RelojControlable)."""

from .reloj_controlable import RelojControlable
from .reloj_sistema import RelojSistema

__all__ = [
    "RelojControlable",
    "RelojSistema",
]
