"""Implementación del caso de uso CU-05: Consultar SIA y aplicar descuento institucional."""

from decimal import Decimal
from typing import TYPE_CHECKING, Final

from ..domain import (
    MAX_BOLETAS_POR_RESERVA,
    MIN_BOLETAS_POR_RESERVA,
    PORCENTAJE_DESCUENTO_PUBLICO_GENERAL,
    CantidadReservaInvalidaError,
    Comprador,
    EstadoVinculacionSIA,
    ValidacionDominioError,
)
from ..ports.in_ import ConsultarDescuentoSIAComando, ResultadoDescuentoSIA
from ..ports.out import ServicioSIA, ServicioSIAError

if TYPE_CHECKING:
    from ..ports.in_ import ConsultarDescuentoSIAPort

ADVERTENCIA_SIA_NO_DISPONIBLE: Final[str] = (
    "No fue posible validar tu descuento institucional en el SIA en este momento; "
    "se aplicó tarifa completa de público general."
)

_CERO_COP: Final[Decimal] = Decimal("0")
_ENTERO_COP: Final[Decimal] = Decimal("1")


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


def _validar_cantidad(cantidad: int) -> int:
    if (
        isinstance(cantidad, bool)
        or not isinstance(cantidad, int)
        or cantidad < MIN_BOLETAS_POR_RESERVA
        or cantidad > MAX_BOLETAS_POR_RESERVA
    ):
        raise CantidadReservaInvalidaError()
    return cantidad


def _validar_booleano(valor: bool, nombre_campo: str) -> bool:
    candidato: object = valor
    if not isinstance(candidato, bool):
        raise ValidacionDominioError(f"El indicador '{nombre_campo}' debe ser un valor booleano.")
    return valor


class ConsultarDescuentoSIA:
    """Caso de uso para consultar el SIA y calcular el descuento institucional sobre 1 boleta."""

    def __init__(self, servicio_sia: ServicioSIA) -> None:
        self._servicio_sia = servicio_sia

    def consultar_descuento(
        self,
        comando: ConsultarDescuentoSIAComando,
    ) -> ResultadoDescuentoSIA:
        """Valida la entrada, consulta el SIA y retorna el cálculo de tarifa en COP."""
        documento, precio_cop, cantidad, beneficio_ya_ocupado = self._validar_entrada(comando)
        monto_base_cop = precio_cop * cantidad

        if precio_cop == _CERO_COP or beneficio_ya_ocupado:
            return self._resultado_sin_descuento(monto_base_cop=monto_base_cop)

        try:
            vinculacion = self._servicio_sia.consultar_vinculacion(documento)
        except ServicioSIAError:
            return self._resultado_sin_descuento(
                monto_base_cop=monto_base_cop,
                advertencia_sia=ADVERTENCIA_SIA_NO_DISPONIBLE,
            )

        vinculacion_obj: object = vinculacion
        if not isinstance(vinculacion_obj, EstadoVinculacionSIA):
            raise ValidacionDominioError(
                "La respuesta de vinculación provista por el servicio SIA no es válida."
            )

        porcentaje = vinculacion.porcentaje_descuento()
        descuento_cop = vinculacion.calcular_descuento_una_boleta(precio_cop)
        aplico_descuento = porcentaje > PORCENTAJE_DESCUENTO_PUBLICO_GENERAL
        monto_total_cop = monto_base_cop - descuento_cop

        return ResultadoDescuentoSIA(
            porcentaje_descuento_sia=porcentaje,
            descuento_cop=descuento_cop,
            monto_total_cop=monto_total_cop,
            aplico_descuento_sia=aplico_descuento,
            advertencia_sia=None,
        )

    def _validar_entrada(
        self,
        comando: ConsultarDescuentoSIAComando,
    ) -> tuple[str, Decimal, int, bool]:
        entrada: object = comando
        if not isinstance(entrada, ConsultarDescuentoSIAComando):
            raise ValidacionDominioError(
                "El comando para consultar el descuento institucional del SIA no es válido."
            )

        documento = Comprador.validar_documento(comando.documento)
        precio_cop = _validar_precio_cop(comando.precio_cop)
        cantidad = _validar_cantidad(comando.cantidad)
        beneficio_ya_ocupado = _validar_booleano(
            comando.beneficio_ya_ocupado_en_evento,
            "beneficio_ya_ocupado_en_evento",
        )
        return documento, precio_cop, cantidad, beneficio_ya_ocupado

    @staticmethod
    def _resultado_sin_descuento(
        *,
        monto_base_cop: Decimal,
        advertencia_sia: str | None = None,
    ) -> ResultadoDescuentoSIA:
        return ResultadoDescuentoSIA(
            porcentaje_descuento_sia=PORCENTAJE_DESCUENTO_PUBLICO_GENERAL,
            descuento_cop=_CERO_COP,
            monto_total_cop=monto_base_cop,
            aplico_descuento_sia=False,
            advertencia_sia=advertencia_sia,
        )


if TYPE_CHECKING:

    def _verificar_puerto(caso_uso: ConsultarDescuentoSIA) -> ConsultarDescuentoSIAPort:
        return caso_uso
