"""Entidad Localidad y sus invariantes de dominio en COP."""

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from .excepciones import ValidacionDominioError


def _validar_entero_no_negativo(valor: int, nombre_campo: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
        raise ValidacionDominioError(
            f"El valor de '{nombre_campo}' debe ser un número entero mayor o igual a cero."
        )
    return valor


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

    def calcular_cupo_disponible(
        self,
        reservados_vigentes: int,
        boletas_emitidas: int,
    ) -> int:
        """Calcula los cupos disponibles sin retornar valores negativos."""
        _validar_entero_no_negativo(reservados_vigentes, "reservados_vigentes")
        _validar_entero_no_negativo(boletas_emitidas, "boletas_emitidas")
        disponible = self.aforo - reservados_vigentes - boletas_emitidas
        return max(0, disponible)

    def tiene_cupo(self, cantidad: int, cupos_ocupados: int) -> bool:
        """Indica si la localidad dispone de cupo suficiente para la cantidad solicitada."""
        if isinstance(cantidad, bool) or not isinstance(cantidad, int) or cantidad <= 0:
            raise ValidacionDominioError(
                "La cantidad de boletas solicitada debe ser un número entero mayor que cero."
            )
        _validar_entero_no_negativo(cupos_ocupados, "cupos_ocupados")
        return self.calcular_cupo_disponible(cupos_ocupados, 0) >= cantidad
