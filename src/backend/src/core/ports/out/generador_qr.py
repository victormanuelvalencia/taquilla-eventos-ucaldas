"""Puerto de salida para la generación de imágenes de código QR individuales (ADR-006)."""

from typing import Protocol

from ...domain import CodigoQR


class GeneradorQR(Protocol):
    """Puerto de salida para renderizar la imagen de código QR verificable de una boleta."""

    def generar_imagen(self, contenido: str) -> CodigoQR:
        """Genera el objeto de valor CodigoQR con imagen Base64 (SVG o PNG) para el contenido dado."""
        ...


__all__ = [
    "GeneradorQR",
]
