"""Adaptador PostgreSQL del puerto de salida RepositorioReservas."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Final, LiteralString
from uuid import UUID

from ....core.domain import ValidacionDominioError
from .conexion import ConexionPostgres

if TYPE_CHECKING:
    from ....core.ports.out import RepositorioReservas

_SQL_CONTAR_CUPOS_VIGENTES_POR_LOCALIDAD: Final[LiteralString] = """
    SELECT
        localidad_id,
        COALESCE(SUM(cantidad), 0) AS total_reservados
    FROM reservas
    WHERE evento_id = ANY(%s)
      AND estado = 'vigente'
      AND expira_en > %s
    GROUP BY localidad_id
"""


class RepositorioReservasPostgres:
    """Implementación en PostgreSQL del puerto RepositorioReservas con SQL parametrizado."""

    def __init__(self, conexion: ConexionPostgres) -> None:
        self._conexion = conexion

    def contar_cupos_vigentes_por_localidad(
        self,
        evento_ids: list[UUID],
        ahora: datetime,
    ) -> dict[UUID, int]:
        """Retorna la suma de cupos en reservas vigentes (expira_en > ahora) por localidad."""
        if not isinstance(ahora, datetime) or ahora.tzinfo is None or ahora.utcoffset() is None:
            raise ValidacionDominioError("La fecha y hora actual debe incluir zona horaria (UTC).")
        if not evento_ids:
            return {}

        ahora_utc = ahora.astimezone(timezone.utc)
        with self._conexion.conexion(autocommit=True) as conn:
            filas = conn.execute(
                _SQL_CONTAR_CUPOS_VIGENTES_POR_LOCALIDAD,
                (list(evento_ids), ahora_utc),
            ).fetchall()

        resultado: dict[UUID, int] = {}
        for fila in filas:
            localidad_id = fila["localidad_id"]
            clave = localidad_id if isinstance(localidad_id, UUID) else UUID(str(localidad_id))
            resultado[clave] = int(fila["total_reservados"])
        return resultado


if TYPE_CHECKING:

    def _verificar_puerto(repo: RepositorioReservasPostgres) -> RepositorioReservas:
        return repo
