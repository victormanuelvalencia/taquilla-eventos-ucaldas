"""Implementación del caso de uso CU-09: Liberar reservas vencidas y cerrar ventas."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from ..domain import ValidacionDominioError
from ..ports.in_ import ResultadoExpiracionReservas
from ..ports.out import GestorTransacciones, Reloj
from ..ports.out.repositorio_reservas import RepositorioReservasExpiracion

if TYPE_CHECKING:
    from ..ports.in_ import LiberarReservasYCerrarVentasPort


def _validar_fecha_hora_utc(instante: datetime, mensaje_error: str) -> datetime:
    if (
        not isinstance(instante, datetime)
        or instante.tzinfo is None
        or instante.utcoffset() is None
    ):
        raise ValidacionDominioError(mensaje_error)
    return instante.astimezone(timezone.utc)


def _validar_conteo_no_negativo(valor: int) -> int:
    candidato: object = valor
    if isinstance(candidato, bool) or not isinstance(candidato, int) or candidato < 0:
        raise ValidacionDominioError(
            "El conteo de reservas expiradas retornado por el repositorio no puede ser negativo."
        )
    return valor


class LiberarReservasYCerrarVentas:
    """Caso de uso para expirar atómicamente reservas vigentes cuyo plazo de 10 minutos venció.

    Obtiene el instante actual exclusivamente desde el puerto `Reloj` en UTC (`ADR-003`) y ejecuta
    la transición masiva a `vencida` dentro de `GestorTransacciones` (`ADR-002`), liberando cupo,
    tope acumulado de 4 boletas y beneficio institucional SIA mientras conserva intactos los
    registros de `Pago` en estado `pendiente` para `CU-07` (`RN-01`, `ADR-005`).
    """

    def __init__(
        self,
        gestor_transacciones: GestorTransacciones,
        repositorio_reservas: RepositorioReservasExpiracion,
        reloj: Reloj,
    ) -> None:
        self._gestor_transacciones = gestor_transacciones
        self._repositorio_reservas = repositorio_reservas
        self._reloj = reloj

    def ejecutar(self) -> ResultadoExpiracionReservas:
        """Obtiene `ahora` en UTC desde `Reloj` y expira las reservas vencidas en transacción ACID."""
        ahora_utc = self._obtener_ahora_utc()

        def _expirar_en_transaccion() -> int:
            expiradas = self._repositorio_reservas.expirar_reservas_vencidas(ahora_utc)
            return _validar_conteo_no_negativo(expiradas)

        reservas_vencidas = self._gestor_transacciones.ejecutar_en_transaccion(
            _expirar_en_transaccion
        )
        return ResultadoExpiracionReservas(
            reservas_vencidas=reservas_vencidas,
            ejecutado_en=ahora_utc,
        )

    def _obtener_ahora_utc(self) -> datetime:
        return _validar_fecha_hora_utc(
            self._reloj.ahora(),
            "La fecha y hora provista por el reloj debe incluir zona horaria (UTC).",
        )


if TYPE_CHECKING:

    def _verificar_puerto(
        caso_uso: LiberarReservasYCerrarVentas,
    ) -> LiberarReservasYCerrarVentasPort:
        return caso_uso
