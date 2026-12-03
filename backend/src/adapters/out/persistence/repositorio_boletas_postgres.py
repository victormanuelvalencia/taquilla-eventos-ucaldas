"""Adaptador PostgreSQL del puerto de salida RepositorioBoletas."""

from typing import TYPE_CHECKING, Final, LiteralString
from uuid import UUID

from .conexion import ConexionPostgres

if TYPE_CHECKING:
    from ....core.ports.out import RepositorioBoletas

_SQL_CONTAR_BOLETAS_EMITIDAS_POR_LOCALIDAD: Final[LiteralString] = """
    SELECT
        localidad_id,
        COUNT(*) AS total_emitidas
    FROM boletas
    WHERE evento_id = ANY(%s)
    GROUP BY localidad_id
"""


class RepositorioBoletasPostgres:
    """Implementación en PostgreSQL del puerto RepositorioBoletas con SQL parametrizado."""

    def __init__(self, conexion: ConexionPostgres) -> None:
        self._conexion = conexion

    def contar_boletas_emitidas_por_localidad(
        self,
        evento_ids: list[UUID],
    ) -> dict[UUID, int]:
        """Retorna la cantidad de boletas emitidas agrupadas por identificador de localidad."""
        if not evento_ids:
            return {}

        with self._conexion.conexion(autocommit=True) as conn:
            filas = conn.execute(
                _SQL_CONTAR_BOLETAS_EMITIDAS_POR_LOCALIDAD,
                (list(evento_ids),),
            ).fetchall()

        resultado: dict[UUID, int] = {}
        for fila in filas:
            localidad_id = fila["localidad_id"]
            clave = localidad_id if isinstance(localidad_id, UUID) else UUID(str(localidad_id))
            resultado[clave] = int(fila["total_emitidas"])
        return resultado


if TYPE_CHECKING:

    def _verificar_puerto(repo: RepositorioBoletasPostgres) -> RepositorioBoletas:
        return repo
