"""Adaptadores de salida intercambiables para el puerto ServicioMensajeria (ADR-004, CU-08)."""

from .mensajeria_archivo import (
    PROVEEDOR_MENSAJERIA_ARCHIVO,
    RUTA_ARCHIVO_MENSAJERIA_DEFECTO,
    MensajeriaArchivo,
)
from .mensajeria_consola import PROVEEDOR_MENSAJERIA_CONSOLA, MensajeriaConsola

__all__ = [
    "MensajeriaArchivo",
    "MensajeriaConsola",
    "PROVEEDOR_MENSAJERIA_ARCHIVO",
    "PROVEEDOR_MENSAJERIA_CONSOLA",
    "RUTA_ARCHIVO_MENSAJERIA_DEFECTO",
]
