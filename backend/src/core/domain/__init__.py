"""Entidades, enumeraciones y excepciones del dominio de Taquilla Eventos UCaldas."""

from .evento import EstadoEvento, Evento
from .excepciones import (
    ConflictoDominioError,
    ErrorDominio,
    EventoNoEditableError,
    EventoNoEncontradoError,
    EventoNoPerteneceAOrganizadorError,
    EventoNoPublicableError,
    LocalidadNoEncontradaError,
    NombreLocalidadDuplicadoError,
    OrganizadorNoEncontradoError,
    RecursoNoEncontradoError,
    ValidacionDominioError,
)
from .localidad import Localidad
from .organizador import Organizador

__all__ = [
    "ConflictoDominioError",
    "ErrorDominio",
    "EstadoEvento",
    "Evento",
    "EventoNoEditableError",
    "EventoNoEncontradoError",
    "EventoNoPerteneceAOrganizadorError",
    "EventoNoPublicableError",
    "Localidad",
    "LocalidadNoEncontradaError",
    "NombreLocalidadDuplicadoError",
    "Organizador",
    "OrganizadorNoEncontradoError",
    "RecursoNoEncontradoError",
    "ValidacionDominioError",
]
