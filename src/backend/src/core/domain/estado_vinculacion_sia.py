"""Objeto de valor EstadoVinculacionSIA y cálculo del descuento institucional en COP."""

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Final

from .excepciones import ValidacionDominioError

PORCENTAJE_DESCUENTO_ESTUDIANTE: Final[Decimal] = Decimal("50")
PORCENTAJE_DESCUENTO_EGRESADO: Final[Decimal] = Decimal("30")
PORCENTAJE_DESCUENTO_PUBLICO_GENERAL: Final[Decimal] = Decimal("0")

_CIEN: Final[Decimal] = Decimal("100")
_ENTERO_COP: Final[Decimal] = Decimal("1")
_CERO_COP: Final[Decimal] = Decimal("0")


def _validar_booleano(valor: bool, nombre_campo: str) -> bool:
    candidato: object = valor
    if not isinstance(candidato, bool):
        raise ValidacionDominioError(
            f"El indicador '{nombre_campo}' de vinculación SIA debe ser un valor booleano."
        )
    return valor


def _validar_precio_cop(precio_cop: Decimal) -> Decimal:
    candidato: object = precio_cop
    if not isinstance(candidato, Decimal) or not candidato.is_finite():
        raise ValidacionDominioError(
            "El precio en COP debe ser un número entero mayor o igual a cero."
        )
    if candidato < _CERO_COP:
        raise ValidacionDominioError(
            "El precio en COP debe ser un número entero mayor o igual a cero."
        )
    if candidato != candidato.to_integral_value():
        raise ValidacionDominioError("El precio en COP debe ser un número entero sin decimales.")
    return _CERO_COP if candidato == 0 else candidato.quantize(_ENTERO_COP)


@dataclass(frozen=True)
class EstadoVinculacionSIA:
    """Objeto de valor que representa la vinculación académica de un comprador en el SIA.

    Reglas de dominio (`CU-05`, `RN-01`, `ADR-005`):
    - Estudiante (o estudiante y egresado simultáneamente, sin acumular): 50% de descuento.
    - Egresado únicamente: 30% de descuento.
    - Público general (ninguna vinculación): 0% de descuento.
    - El descuento se aplica máximo a 1 boleta por evento, únicamente si `precio_cop > 0`,
      redondeando al entero en COP par más cercano (`ROUND_HALF_EVEN`).
    """

    es_estudiante: bool = False
    es_egresado: bool = False

    def __post_init__(self) -> None:
        _validar_booleano(self.es_estudiante, "es_estudiante")
        _validar_booleano(self.es_egresado, "es_egresado")

    def porcentaje_descuento(self) -> Decimal:
        """Retorna el porcentaje de descuento institucional aplicable (50, 30 o 0)."""
        if self.es_estudiante:
            return PORCENTAJE_DESCUENTO_ESTUDIANTE
        if self.es_egresado:
            return PORCENTAJE_DESCUENTO_EGRESADO
        return PORCENTAJE_DESCUENTO_PUBLICO_GENERAL

    def calcular_descuento_una_boleta(self, precio_cop: Decimal) -> Decimal:
        """Calcula el descuento entero en COP para 1 boleta usando redondeo bancario.

        Si `precio_cop` es 0 COP (localidad gratuita) o el comprador es público general (0%),
        retorna `Decimal("0")`.
        """
        precio_validado = _validar_precio_cop(precio_cop)
        porcentaje = self.porcentaje_descuento()
        if precio_validado == _CERO_COP or porcentaje == PORCENTAJE_DESCUENTO_PUBLICO_GENERAL:
            return _CERO_COP

        descuento_bruto = (precio_validado * porcentaje) / _CIEN
        descuento_redondeado = descuento_bruto.quantize(_ENTERO_COP, rounding=ROUND_HALF_EVEN)
        return _CERO_COP if descuento_redondeado == 0 else descuento_redondeado
