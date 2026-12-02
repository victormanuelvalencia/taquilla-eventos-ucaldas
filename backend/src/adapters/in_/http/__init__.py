"""Adaptadores HTTP (FastAPI + Pydantic) de Taquilla Eventos UCaldas."""

from .adaptador_web_organizador import AdaptadorWebOrganizador, crear_router_organizador
from .errores_http import (
    RESPUESTAS_ERROR_HTTP,
    DetalleCampoErrorHTTP,
    ErrorHTTP,
    RutaConMapeoErrores,
    construir_respuesta_error_dominio,
    construir_respuesta_error_validacion,
    mapear_error_dominio,
    registrar_manejadores_error,
)
from .esquemas_organizador import (
    EditarEventoBorradorPeticion,
    EventoRespuesta,
    LocalidadPeticion,
    LocalidadRespuesta,
    OrganizadorRespuesta,
    RegistrarEventoPeticion,
)

__all__ = [
    "AdaptadorWebOrganizador",
    "DetalleCampoErrorHTTP",
    "EditarEventoBorradorPeticion",
    "ErrorHTTP",
    "EventoRespuesta",
    "LocalidadPeticion",
    "LocalidadRespuesta",
    "OrganizadorRespuesta",
    "RESPUESTAS_ERROR_HTTP",
    "RegistrarEventoPeticion",
    "RutaConMapeoErrores",
    "construir_respuesta_error_dominio",
    "construir_respuesta_error_validacion",
    "crear_router_organizador",
    "mapear_error_dominio",
    "registrar_manejadores_error",
]
