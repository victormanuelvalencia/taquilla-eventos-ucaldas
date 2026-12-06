"""Puerto de salida para la generación criptográficamente segura de códigos de boleta (ADR-006)."""

from typing import Protocol


class GeneradorCodigoSeguro(Protocol):
    """Puerto de salida para generar códigos únicos aleatorios (CSPRNG >= 128 bits, no consecutivos)."""

    def generar_codigo(self) -> str:
        """Genera un código único, aleatorio criptográfico y no consecutivo para una boleta."""
        ...


__all__ = [
    "GeneradorCodigoSeguro",
]
