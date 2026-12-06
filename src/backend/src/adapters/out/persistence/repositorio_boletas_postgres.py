"""Adaptador PostgreSQL de los puertos RepositorioBoletas y ConsultorBoletasReserva."""

from typing import TYPE_CHECKING, Final, LiteralString
from uuid import UUID

from ....core.domain import Comprador, ValidacionDominioError
from .conexion import ConexionPostgres

if TYPE_CHECKING:
    from ....core.ports.out import ConsultorBoletasReserva, RepositorioBoletas

_SQL_CONTAR_BOLETAS_EMITIDAS_POR_LOCALIDAD: Final[LiteralString] = """
    WITH boletas_por_reserva AS (
        SELECT reserva_id, COUNT(*) AS emitidas
        FROM boletas
        WHERE evento_id = ANY(%s)
        GROUP BY reserva_id
    ),
    confirmadas_pendientes AS (
        SELECT
            r.localidad_id,
            SUM(GREATEST(r.cantidad - COALESCE(br.emitidas, 0), 0)) AS faltantes
        FROM reservas AS r
        LEFT JOIN boletas_por_reserva AS br ON br.reserva_id = r.id
        WHERE r.evento_id = ANY(%s)
          AND r.estado = 'confirmada'
        GROUP BY r.localidad_id
    ),
    boletas_por_localidad AS (
        SELECT localidad_id, COUNT(*) AS emitidas
        FROM boletas
        WHERE evento_id = ANY(%s)
        GROUP BY localidad_id
    )
    SELECT
        COALESCE(bl.localidad_id, cp.localidad_id) AS localidad_id,
        COALESCE(bl.emitidas, 0) + COALESCE(cp.faltantes, 0) AS total_emitidas
    FROM boletas_por_localidad AS bl
    FULL OUTER JOIN confirmadas_pendientes AS cp
        ON cp.localidad_id = bl.localidad_id
"""

_SQL_CONTAR_BOLETAS_EMITIDAS_LOCALIDAD: Final[LiteralString] = """
    SELECT
        (
            SELECT COUNT(*)
            FROM boletas
            WHERE localidad_id = %s
        ) + COALESCE(
            (
                SELECT SUM(
                    GREATEST(
                        r.cantidad - (
                            SELECT COUNT(*)
                            FROM boletas AS b
                            WHERE b.reserva_id = r.id
                        ),
                        0
                    )
                )
                FROM reservas AS r
                WHERE r.localidad_id = %s
                  AND r.estado = 'confirmada'
            ),
            0
        ) AS total_emitidas
"""

_SQL_CONTAR_BOLETAS_COMPRADOR_EVENTO: Final[LiteralString] = """
    SELECT
        (
            SELECT COUNT(*)
            FROM boletas
            WHERE evento_id = %s
              AND comprador_documento = %s
        ) + COALESCE(
            (
                SELECT SUM(
                    GREATEST(
                        r.cantidad - (
                            SELECT COUNT(*)
                            FROM boletas AS b
                            WHERE b.reserva_id = r.id
                        ),
                        0
                    )
                )
                FROM reservas AS r
                WHERE r.evento_id = %s
                  AND r.comprador_documento = %s
                  AND r.estado = 'confirmada'
            ),
            0
        ) AS total_boletas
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

_SQL_CONTAR_BOLETAS_RESERVA: Final[LiteralString] = """
    SELECT COUNT(*) AS total_boletas
    FROM boletas
    WHERE reserva_id = %s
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

        ids_eventos = list(evento_ids)
        with self._conexion.sesion_lectura() as conn:
            filas = conn.execute(
                _SQL_CONTAR_BOLETAS_EMITIDAS_POR_LOCALIDAD,
                (ids_eventos, ids_eventos, ids_eventos),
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
                (localidad_id, localidad_id),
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
                (evento_id, documento_limpio, evento_id, documento_limpio),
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

    def contar_boletas_reserva(self, reserva_id: UUID) -> int:
        """Retorna la cantidad de boletas persistidas asociadas a la reserva indicada."""
        _validar_uuid(reserva_id, "la reserva")
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_CONTAR_BOLETAS_RESERVA,
                (reserva_id,),
            ).fetchone()
        if fila is None:
            return 0
        return int(fila["total_boletas"])


def _validar_uuid(valor: UUID, nombre_campo: str) -> None:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(f"El identificador de {nombre_campo} debe ser un UUID válido.")


if TYPE_CHECKING:

    def _verificar_puerto(repo: RepositorioBoletasPostgres) -> RepositorioBoletas:
        return repo

    def _verificar_consultor_reserva(
        repo: RepositorioBoletasPostgres,
    ) -> ConsultorBoletasReserva:
        return repo
