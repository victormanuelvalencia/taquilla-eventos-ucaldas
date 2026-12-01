"""Entidad Organizador del dominio de boletería."""

from dataclasses import dataclass
from uuid import UUID

from .excepciones import ValidacionDominioError


@dataclass
class Organizador:
    """Representa un organizador cultural registrado autorizado para gestionar eventos."""

    id: UUID
    nombre: str
    correo: str

    def __post_init__(self) -> None:
        if not isinstance(self.id, UUID):
            raise ValidacionDominioError("El identificador del organizador debe ser un UUID válido.")
        if not isinstance(self.nombre, str) or not self.nombre.strip():
            raise ValidacionDominioError("El nombre del organizador es obligatorio.")
        if not isinstance(self.correo, str) or not self.correo.strip():
            raise ValidacionDominioError("El correo del organizador es obligatorio.")

        self.nombre = self.nombre.strip()
        self.correo = self.correo.strip()
