"""Adaptador PostgreSQL del puerto de salida RepositorioBoletas."""

from typing import TYPE_CHECKING, Final, LiteralString
from uuid import UUID

from ....core.domain import Comprador, ValidacionDominioError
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

_SQL_CONTAR_BOLETAS_EMITIDAS_LOCALIDAD: Final[LiteralString] = """
    SELECT COUNT(*) AS total_emitidas
    FROM boletas
    WHERE localidad_id = %s
"""

_SQL_CONTAR_BOLETAS_COMPRADOR_EVENTO: Final[LiteralString] = """
    SELECT COUNT(*) AS total_boletas
    FROM boletas
    WHERE evento_id = %s
      AND comprador_documento = %s
"""

_SQL_EXISTE_BOLETA_CON_DESCUENTO_SIA: Final[LiteralString] = """
    SELECT EXISTS (
        SELECT 1
        FROM boletas
        WHERE evento_id = %s
          AND comprador_documento = %s
          AND tiene_descuento_sia = TRUE
    ) AS existe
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

        with self._conexion.sesion_lectura() as conn:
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

    def contar_boletas_emitidas_localidad(self, localidad_id: UUID) -> int:
        """Retorna la cantidad total de boletas emitidas para una localidad específica."""
        _validar_uuid(localidad_id, "la localidad")
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_CONTAR_BOLETAS_EMITIDAS_LOCALIDAD,
                (localidad_id,),
            ).fetchone()
        if fila is None:
            return 0
        return int(fila["total_emitidas"])

    def contar_boletas_comprador_evento(self, evento_id: UUID, documento: str) -> int:
        """Retorna la cantidad de boletas pagadas o emitidas del comprador para un evento."""
        _validar_uuid(evento_id, "el evento")
        documento_limpio = Comprador.validar_documento(documento)
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_CONTAR_BOLETAS_COMPRADOR_EVENTO,
                (evento_id, documento_limpio),
            ).fetchone()
        if fila is None:
            return 0
        return int(fila["total_boletas"])

    def existe_boleta_con_descuento_sia(self, evento_id: UUID, documento: str) -> bool:
        """Indica si el comprador ya posee una boleta pagada con descuento SIA en el evento."""
        _validar_uuid(evento_id, "el evento")
        documento_limpio = Comprador.validar_documento(documento)
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_EXISTE_BOLETA_CON_DESCUENTO_SIA,
                (evento_id, documento_limpio),
            ).fetchone()
        if fila is None:
            return False
        return bool(fila["existe"])


def _validar_uuid(valor: UUID, nombre_campo: str) -> None:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(f"El identificador de {nombre_campo} debe ser un UUID válido.")


if TYPE_CHECKING:

    def _verificar_puerto(repo: RepositorioBoletasPostgres) -> RepositorioBoletas:
        return repo
