"""Gestión de conexiones y transacciones ACID hacia PostgreSQL con psycopg v3."""

import os
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg import Connection
from psycopg.rows import DictRow, dict_row


class ConexionPostgres:
    """Administra conexiones y transacciones ACID hacia la base de datos PostgreSQL."""

    def __init__(self, database_url: str) -> None:
        if not isinstance(database_url, str) or not database_url.strip():
            raise ValueError("La cadena de conexión DATABASE_URL es obligatoria.")
        self._database_url = database_url.strip()

    @classmethod
    def desde_entorno(cls) -> "ConexionPostgres":
        """Construye el administrador leyendo DATABASE_URL desde las variables de entorno."""
        database_url = os.environ.get("DATABASE_URL", "").strip()
        if not database_url:
            raise RuntimeError(
                "La variable de entorno DATABASE_URL es obligatoria para conectar con PostgreSQL."
            )
        return cls(database_url=database_url)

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
    def transaccion(self) -> Iterator[Connection[DictRow]]:
        """Ejecuta el bloque dentro de una transacción ACID con commit o rollback automático."""
        with self.conexion() as conn:
            with conn.transaction():
                yield conn
