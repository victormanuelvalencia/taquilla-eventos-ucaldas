"""Adaptadores de persistencia relacional sobre PostgreSQL (psycopg v3)."""

from .conexion import ConexionPostgres
from .gestor_transacciones_postgres import GestorTransaccionesPostgres
from .repositorio_boletas_postgres import RepositorioBoletasPostgres
from .repositorio_eventos_postgres import RepositorioEventosPostgres
from .repositorio_pagos_postgres import (
    RegistroBitacoraCompensacionPostgres,
    RepositorioPagosPostgres,
)
from .repositorio_reservas_postgres import RepositorioReservasPostgres

__all__ = [
    "ConexionPostgres",
    "GestorTransaccionesPostgres",
    "RegistroBitacoraCompensacionPostgres",
    "RepositorioBoletasPostgres",
    "RepositorioEventosPostgres",
    "RepositorioPagosPostgres",
    "RepositorioReservasPostgres",
]
