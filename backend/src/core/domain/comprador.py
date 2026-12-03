"""Entidad Comprador e invariantes de identificación sin cuenta ni contraseña."""

import re
from dataclasses import dataclass
from typing import Final

from .excepciones import (
    DatosCompradorInvalidosError,
    InconsistenciaContactoCompradorError,
    ValidacionDominioError,
)

_PATRON_DOCUMENTO: Final[re.Pattern[str]] = re.compile(r"^[0-9]{5,12}$")
_PATRON_CELULAR: Final[re.Pattern[str]] = re.compile(r"^[0-9]{7,15}$")
_PATRON_CORREO: Final[re.Pattern[str]] = re.compile(
    r"^[^\s@]+@[^\s@.]+\.[^\s@.]+(?:\.[^\s@.]+)*$"
)
_MAX_LONGITUD_CORREO: Final[int] = 255


def _validar_correo_electronico(correo: str) -> str:
    if not isinstance(correo, str) or not correo.strip():
        raise DatosCompradorInvalidosError(
            "Documento, correo y celular son obligatorios sin requerir contraseña."
        )
    correo_limpio = correo.strip()
    if len(correo_limpio) > _MAX_LONGITUD_CORREO or not _PATRON_CORREO.fullmatch(correo_limpio):
        raise DatosCompradorInvalidosError(
            "El correo debe tener un formato válido de correo electrónico."
        )
    return correo_limpio


def _validar_celular(celular: str) -> str:
    if not isinstance(celular, str) or not celular.strip():
        raise DatosCompradorInvalidosError(
            "Documento, correo y celular son obligatorios sin requerir contraseña."
        )
    celular_limpio = celular.strip()
    if not _PATRON_CELULAR.fullmatch(celular_limpio):
        raise DatosCompradorInvalidosError(
            "El celular debe contener únicamente dígitos numéricos entre 7 y 15 caracteres."
        )
    return celular_limpio


@dataclass
class Comprador:
    """Representa un comprador identificado sin cuenta ni contraseña."""

    documento: str
    correo: str
    celular: str

    def __post_init__(self) -> None:
        self.validar_identificacion_sin_contrasena()

    @staticmethod
    def validar_documento(documento: str) -> str:
        """Valida que el documento sea numérico y tenga entre 5 y 12 dígitos."""
        if not isinstance(documento, str) or not documento.strip():
            raise DatosCompradorInvalidosError(
                "El documento del comprador es obligatorio y debe tener entre 5 y 12 dígitos numéricos."
            )
        documento_limpio = documento.strip()
        if not _PATRON_DOCUMENTO.fullmatch(documento_limpio):
            raise DatosCompradorInvalidosError(
                "El documento debe contener únicamente dígitos numéricos entre 5 y 12 caracteres."
            )
        return documento_limpio

    def validar_identificacion_sin_contrasena(self) -> None:
        """Valida que documento, correo y celular sean obligatorios y cumplan formato."""
        if (
            not isinstance(self.documento, str)
            or not self.documento.strip()
            or not isinstance(self.correo, str)
            or not self.correo.strip()
            or not isinstance(self.celular, str)
            or not self.celular.strip()
        ):
            raise DatosCompradorInvalidosError(
                "Documento, correo y celular son obligatorios sin requerir contraseña."
            )

        self.documento = Comprador.validar_documento(self.documento)
        self.correo = _validar_correo_electronico(self.correo)
        self.celular = _validar_celular(self.celular)

    def verificar_consistencia_contacto(self, comprador_registrado: "Comprador") -> None:
        """Verifica que correo y celular coincidan exactamente con un registro previo del documento."""
        candidato: object = comprador_registrado
        if not isinstance(candidato, Comprador):
            raise ValidacionDominioError("El comprador registrado proporcionado no es válido.")
        if self.documento != comprador_registrado.documento:
            raise ValidacionDominioError(
                "No se puede verificar consistencia de contacto entre documentos distintos."
            )
        if (
            self.correo != comprador_registrado.correo
            or self.celular != comprador_registrado.celular
        ):
            raise InconsistenciaContactoCompradorError()
