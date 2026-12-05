"""Puerto de entrada del caso de uso CU-05 (Consultar SIA y aplicar descuento institucional)."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class ConsultarDescuentoSIAComando:
    """Datos de entrada para calcular el descuento institucional SIA sobre una reserva."""

    documento: str
    precio_cop: Decimal
    cantidad: int
    beneficio_ya_ocupado_en_evento: bool = False


@dataclass(frozen=True)
class ResultadoDescuentoSIA:
    """Resultado puro del cálculo de tarifa con o sin descuento institucional del SIA."""

    porcentaje_descuento_sia: Decimal
    descuento_cop: Decimal
    monto_total_cop: Decimal
    aplico_descuento_sia: bool
    advertencia_sia: str | None = None


class ConsultarDescuentoSIAPort(Protocol):
    """Puerto de entrada para consultar la vinculación SIA y calcular el descuento aplicable."""

    def consultar_descuento(
        self,
        comando: ConsultarDescuentoSIAComando,
    ) -> ResultadoDescuentoSIA:
        """Calcula el descuento institucional sobre máximo 1 boleta o aplica respaldo seguro."""
        ...
