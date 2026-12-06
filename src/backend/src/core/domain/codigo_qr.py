"""Objeto de valor CodigoQR para boletas digitales verificables (ADR-006)."""

from dataclasses import dataclass
from typing import Final

from .excepciones import ValidacionDominioError

FORMATOS_QR_PERMITIDOS: Final[frozenset[str]] = frozenset({"SVG", "PNG"})


def _validar_texto_no_vacio(valor: str, nombre_campo: str) -> str:
    candidato: object = valor
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError(
            f"El campo '{nombre_campo}' del código QR no puede estar vacío."
        )
    return candidato.strip()


def _validar_formato_qr(formato: str) -> str:
    formato_limpio = _validar_texto_no_vacio(formato, "formato").upper()
    if formato_limpio not in FORMATOS_QR_PERMITIDOS:
        formatos_ordenados = ", ".join(sorted(FORMATOS_QR_PERMITIDOS))
        raise ValidacionDominioError(
            f"El formato '{formato_limpio}' del código QR no es válido. "
            f"Formatos permitidos: {formatos_ordenados}."
        )
    return formato_limpio


@dataclass(frozen=True)
class CodigoQR:
    """Objeto de valor inmutable que representa el código QR individual de una boleta.

    Reglas de dominio (`CU-08`, `ADR-006`, `01-logica.md`):
    - `contenido` encapsula la información verificable de la boleta (código único, evento y localidad).
    - `imagen_base64` contiene la representación codificada en Base64 de la imagen QR.
    - `formato` admite únicamente `SVG` o `PNG` (`ADR-006`).
    """

    contenido: str
    imagen_base64: str
    formato: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "contenido",
            _validar_texto_no_vacio(self.contenido, "contenido"),
        )
        object.__setattr__(
            self,
            "imagen_base64",
            _validar_texto_no_vacio(self.imagen_base64, "imagen_base64"),
        )
        object.__setattr__(
            self,
            "formato",
            _validar_formato_qr(self.formato),
        )
