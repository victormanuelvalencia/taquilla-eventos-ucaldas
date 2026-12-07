"""Adaptador PostgreSQL del puerto de salida GestorTransacciones."""

import hashlib
from collections.abc import Callable
from typing import TYPE_CHECKING, Final, LiteralString, TypeVar
from uuid import UUID

from ....core.domain import Comprador, ValidacionDominioError
from .conexion import ConexionPostgres

if TYPE_CHECKING:
    from ....core.ports.out import GestorTransacciones

_T = TypeVar("_T")

_SQL_BLOQUEAR_COMPRADOR_EVENTO: Final[LiteralString] = "SELECT pg_advisory_xact_lock(%s)"


def _clave_bloqueo_comprador_evento(evento_id: UUID, documento: str) -> int:
    """Genera una clave entera de 64 bits con signo y determinista para pg_advisory_xact_lock."""
    carga = f"cu04:reserva:{evento_id}:{documento}".encode()
    resumen = hashlib.sha256(carga).digest()[:8]
    return int.from_bytes(resumen, byteorder="big", signed=True)


def _clave_bloqueo_reserva(reserva_id: UUID) -> int:
    """Genera una clave entera de 64 bits con signo y determinista para serializar emisión por reserva."""
    carga = f"cu08:emision:{reserva_id}".encode()
    resumen = hashlib.sha256(carga).digest()[:8]
    return int.from_bytes(resumen, byteorder="big", signed=True)


class GestorTransaccionesPostgres:
    """Implementación en PostgreSQL del puerto GestorTransacciones con psycopg v3."""

    def __init__(self, conexion: ConexionPostgres) -> None:
        self._conexion = conexion

    def ejecutar_en_transaccion(self, operacion: Callable[[], _T]) -> _T:
        """Ejecuta una operación completa dentro de una transacción ACID (COMMIT o ROLLBACK)."""
        if not callable(operacion):
            raise ValidacionDominioError("La operación transaccional debe ser invocable.")
        with self._conexion.transaccion():
            return operacion()

    def bloquear_comprador_evento(self, evento_id: UUID, documento: str) -> None:
        """Adquiere el bloqueo lógico transaccional para (evento_id, documento) en la transacción activa."""
        candidato_evento: object = evento_id
        if not isinstance(candidato_evento, UUID):
            raise ValidacionDominioError("El identificador del evento debe ser un UUID válido.")
        documento_limpio = Comprador.validar_documento(documento)

        conn = self._conexion.requerir_transaccion_activa()
        clave_bloqueo = _clave_bloqueo_comprador_evento(evento_id, documento_limpio)
        conn.execute(_SQL_BLOQUEAR_COMPRADOR_EVENTO, (clave_bloqueo,))

    def bloquear_reserva(self, reserva_id: UUID) -> None:
        """Adquiere el bloqueo lógico transaccional para `reserva_id` en la transacción activa."""
        candidato_reserva: object = reserva_id
        if not isinstance(candidato_reserva, UUID):
            raise ValidacionDominioError("El identificador de la reserva debe ser un UUID válido.")

        conn = self._conexion.requerir_transaccion_activa()
        clave_bloqueo = _clave_bloqueo_reserva(reserva_id)
        conn.execute(_SQL_BLOQUEAR_COMPRADOR_EVENTO, (clave_bloqueo,))


if TYPE_CHECKING:

    def _verificar_puerto(gestor: GestorTransaccionesPostgres) -> GestorTransacciones:
        return gestor
