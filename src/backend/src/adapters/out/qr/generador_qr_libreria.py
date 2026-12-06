"""Adaptador de generación de imágenes QR en formato SVG Base64 mediante qrcode puro (ADR-006)."""

import base64
import io
from typing import TYPE_CHECKING, Final

import qrcode
from qrcode.image.svg import SvgPathImage

from ....core.domain import CodigoQR, ValidacionDominioError

if TYPE_CHECKING:
    from ....core.ports.out import GeneradorQR

FORMATO_QR_SVG: Final[str] = "SVG"
DEFAULT_BOX_SIZE: Final[int] = 10
DEFAULT_BORDER: Final[int] = 4


def _validar_contenido(contenido: str) -> str:
    candidato: object = contenido
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError("El contenido del código QR no puede estar vacío.")
    return candidato.strip()


def _validar_entero_minimo(valor: int, minimo: int, nombre_campo: str) -> int:
    candidato: object = valor
    if isinstance(candidato, bool) or not isinstance(candidato, int) or candidato < minimo:
        raise ValidacionDominioError(
            f"El parámetro '{nombre_campo}' del generador QR debe ser un entero >= {minimo}."
        )
    return candidato


class GeneradorQRLibreria:
    """Implementa el puerto GeneradorQR usando `qrcode` puro (SVG Base64, sin Pillow)."""

    def __init__(
        self,
        *,
        box_size: int = DEFAULT_BOX_SIZE,
        border: int = DEFAULT_BORDER,
    ) -> None:
        self._box_size = _validar_entero_minimo(box_size, 1, "box_size")
        self._border = _validar_entero_minimo(border, 0, "border")

    def generar_imagen(self, contenido: str) -> CodigoQR:
        """Renderiza un código QR SVG puro y lo encapsula en CodigoQR con imagen Base64."""
        contenido_limpio = _validar_contenido(contenido)

        generador = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=self._box_size,
            border=self._border,
        )
        generador.add_data(contenido_limpio)
        generador.make(fit=True)

        imagen_svg = generador.make_image(image_factory=SvgPathImage)
        buffer = io.BytesIO()
        imagen_svg.save(buffer)
        imagen_base64 = base64.b64encode(buffer.getvalue()).decode("ascii")

        return CodigoQR(
            contenido=contenido_limpio,
            imagen_base64=imagen_base64,
            formato=FORMATO_QR_SVG,
        )


if TYPE_CHECKING:

    def _verificar_puerto(generador: GeneradorQRLibreria) -> GeneradorQR:
        return generador


__all__ = [
    "DEFAULT_BORDER",
    "DEFAULT_BOX_SIZE",
    "FORMATO_QR_SVG",
    "GeneradorQRLibreria",
]
