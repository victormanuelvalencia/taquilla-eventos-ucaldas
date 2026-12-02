"""Excepciones puras del dominio para reglas de negocio e invariantes."""


class ErrorDominio(Exception):
    """Excepción base para errores propios de las reglas e invariantes del dominio."""


class ValidacionDominioError(ErrorDominio):
    """Error producido cuando una entidad u operación recibe datos inválidos."""


class ConflictoDominioError(ErrorDominio):
    """Error producido cuando una operación entra en conflicto con el estado actual."""


class NombreLocalidadDuplicadoError(ConflictoDominioError):
    """Se lanza cuando se intenta registrar o renombrar una localidad con nombre repetido."""


class EventoNoEditableError(ConflictoDominioError):
    """Se lanza cuando se intenta editar un evento que no está en estado borrador."""


class EventoNoPublicableError(ConflictoDominioError):
    """Se lanza cuando se intenta publicar un evento cuyo estado no es borrador."""


class EventoSinLocalidadesError(ValidacionDominioError):
    """Se lanza cuando se intenta publicar un evento sin localidades asociadas."""


class RecursoNoEncontradoError(ErrorDominio):
    """Error base cuando una entidad solicitada en el dominio no existe."""


class OrganizadorNoEncontradoError(RecursoNoEncontradoError):
    """Se lanza cuando el organizador seleccionado no se encuentra registrado."""


class EventoNoEncontradoError(RecursoNoEncontradoError):
    """Se lanza cuando el evento solicitado no existe."""


class LocalidadNoEncontradaError(RecursoNoEncontradoError):
    """Se lanza cuando la localidad solicitada no existe dentro del evento."""


class EventoNoPerteneceAOrganizadorError(ErrorDominio):
    """Se lanza cuando un organizador intenta consultar o editar un evento ajeno."""


class EventoNoDisponibleEnCarteleraError(RecursoNoEncontradoError):
    """Se lanza cuando un evento no existe o no está disponible en la cartelera pública."""

    def __init__(
        self,
        mensaje: str = "El evento no está disponible en la cartelera pública.",
    ) -> None:
        super().__init__(mensaje)
