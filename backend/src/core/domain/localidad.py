"""Entidad Localidad y sus invariantes de dominio en COP."""

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from .excepciones import ValidacionDominioError


@dataclass
class Localidad:
    """Representa una localidad de un evento con aforo positivo y precio entero en COP."""

    id: UUID
    evento_id: UUID
    nombre: str
    aforo: int
    precio_cop: Decimal

    def __post_init__(self) -> None:
        self.validar_invariantes()

    def validar_invariantes(self) -> None:
        """Valida las invariantes obligatorias de la localidad (nombre, aforo y precio en COP)."""
        if not isinstance(self.id, UUID):
            raise ValidacionDominioError("El identificador de la localidad debe ser un UUID válido.")
        if not isinstance(self.evento_id, UUID):
            raise ValidacionDominioError("El identificador del evento asociado debe ser un UUID válido.")
        if not isinstance(self.nombre, str) or not self.nombre.strip():
            raise ValidacionDominioError("El nombre de la localidad es obligatorio.")
        if isinstance(self.aforo, bool) or not isinstance(self.aforo, int) or self.aforo <= 0:
            raise ValidacionDominioError("El aforo de la localidad debe ser mayor que cero.")

        self._validar_precio_cop()
        self.nombre = self.nombre.strip()
        self.precio_cop = Decimal("0") if self.precio_cop == 0 else self.precio_cop.quantize(Decimal("1"))

    def _validar_precio_cop(self) -> None:
        if not isinstance(self.precio_cop, Decimal) or not self.precio_cop.is_finite():
            raise ValidacionDominioError(
                "El precio en COP debe ser un número entero mayor o igual a cero."
            )
        if self.precio_cop < Decimal("0"):
            raise ValidacionDominioError(
                "El precio en COP debe ser un número entero mayor o igual a cero."
            )
        if self.precio_cop != self.precio_cop.to_integral_value():
            raise ValidacionDominioError("El precio en COP debe ser un número entero sin decimales.")
