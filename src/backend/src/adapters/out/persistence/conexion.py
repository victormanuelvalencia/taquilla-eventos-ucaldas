"""Gestión de conexiones y transacciones ACID hacia PostgreSQL con psycopg v3."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Final, LiteralString

import psycopg
from psycopg import Connection
from psycopg.rows import DictRow, dict_row

_SQL_AISLAMIENTO_READ_COMMITTED: Final[LiteralString] = (
    "SET TRANSACTION ISOLATION LEVEL READ COMMITTED"
)


class ConexionPostgres:
    """Administra conexiones y transacciones ACID hacia la base de datos PostgreSQL."""

    def __init__(self, database_url: str) -> None:
        if not isinstance(database_url, str) or not database_url.strip():
            raise ValueError("La cadena de conexión DATABASE_URL es obligatoria.")
        self._database_url = database_url.strip()
        self._conexion_transaccion_activa: ContextVar[Connection[DictRow] | None] = ContextVar(
            f"conexion_postgres_tx_{id(self)}",
            default=None,
        )

    @classmethod
    def desde_entorno(cls) -> "ConexionPostgres":
        """Construye el administrador leyendo DATABASE_URL desde las variables de entorno."""
        database_url = os.environ.get("DATABASE_URL", "").strip()
        if not database_url:
            raise RuntimeError(
                "La variable de entorno DATABASE_URL es obligatoria para conectar con PostgreSQL."
            )
        return cls(database_url=database_url)

    def conexion_transaccion_activa(self) -> Connection[DictRow] | None:
        """Retorna la conexión de la transacción activa en el contexto actual, si existe."""
        return self._conexion_transaccion_activa.get()

    def requerir_transaccion_activa(self) -> Connection[DictRow]:
        """Retorna la conexión transaccional activa o falla si no hay transacción abierta."""
        conn = self._conexion_transaccion_activa.get()
        if conn is None:
            raise RuntimeError(
                "Se requiere una transacción ACID activa para ejecutar esta operación."
            )
        return conn

    @contextmanager
    def conexion(self, *, autocommit: bool = False) -> Iterator[Connection[DictRow]]:
        """Abre una conexión con filas tipo diccionario y garantiza su cierre al salir."""
        with psycopg.connect(
            self._database_url,
            autocommit=autocommit,
            row_factory=dict_row,
        ) as conn:
            yield conn

    @contextmanager
    def sesion_lectura(self) -> Iterator[Connection[DictRow]]:
        """Reutiliza la transacción activa en el contexto o abre una conexión autocommit de lectura."""
        conn_activa = self._conexion_transaccion_activa.get()
        if conn_activa is not None:
            yield conn_activa
            return
        with self.conexion(autocommit=True) as conn:
            yield conn

    @contextmanager
    def transaccion(self) -> Iterator[Connection[DictRow]]:
        """Ejecuta el bloque en una transacción ACID READ COMMITTED compartida por ContextVar."""
        conn_activa = self._conexion_transaccion_activa.get()
        if conn_activa is not None:
            with conn_activa.transaction():
                yield conn_activa
            return

        with self.conexion() as conn:
            with conn.transaction():
                conn.execute(_SQL_AISLAMIENTO_READ_COMMITTED)
                token = self._conexion_transaccion_activa.set(conn)
                try:
                    yield conn
                finally:
                    self._conexion_transaccion_activa.reset(token)
