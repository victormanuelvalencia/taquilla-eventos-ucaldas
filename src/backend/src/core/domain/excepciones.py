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


class DatosCompradorInvalidosError(ValidacionDominioError):
    """Se lanza cuando los datos de identificación sin contraseña del comprador son inválidos."""


class CantidadReservaInvalidaError(ValidacionDominioError):
    """Se lanza cuando la cantidad de boletas de una reserva no está entre 1 y 4."""

    def __init__(
        self,
        mensaje: str = "Cada reserva permite únicamente entre 1 y 4 boletas.",
    ) -> None:
        super().__init__(mensaje)


class InconsistenciaContactoCompradorError(ConflictoDominioError):
    """Se lanza cuando un documento registrado ingresa un correo o celular distinto al previo."""

    def __init__(
        self,
        mensaje: str = (
            "Existe una inconsistencia entre el documento y los datos de contacto "
            "registrados (correo o celular)."
        ),
    ) -> None:
        super().__init__(mensaje)


class EventoNoDisponibleParaReservaError(RecursoNoEncontradoError):
    """Se lanza cuando el evento no existe o no está en estado publicado para reservar."""

    def __init__(
        self,
        mensaje: str = "El evento no está disponible para reservar.",
    ) -> None:
        super().__init__(mensaje)


class VentasCerradasEventoError(ConflictoDominioError):
    """Se lanza cuando la venta y las reservas cerraron al alcanzar la hora de inicio del evento."""

    def __init__(
        self,
        mensaje: str = "La venta y las reservas cerraron al iniciar el evento.",
    ) -> None:
        super().__init__(mensaje)


class LocalidadNoPerteneceAEventoError(LocalidadNoEncontradaError):
    """Se lanza cuando la localidad indicada no existe o no pertenece al evento seleccionado."""

    def __init__(
        self,
        mensaje: str = "La localidad no pertenece al evento seleccionado.",
    ) -> None:
        super().__init__(mensaje)


class CupoInsuficienteError(ConflictoDominioError):
    """Se lanza cuando la localidad no dispone de cupos suficientes para la cantidad solicitada."""

    def __init__(
        self,
        mensaje: str = "No hay cupo suficiente en la localidad seleccionada.",
    ) -> None:
        super().__init__(mensaje)


class LimiteBoletasCompradorError(ConflictoDominioError):
    """Se lanza cuando se supera el tope acumulado de 4 boletas por comprador y evento."""

    def __init__(
        self,
        mensaje: str = (
            "La solicitud supera el límite máximo de 4 boletas por comprador para ese evento."
        ),
    ) -> None:
        super().__init__(mensaje)


class TransicionEstadoReservaInvalidaError(ConflictoDominioError):
    """Se lanza cuando se intenta una transición no permitida sobre el estado de una reserva."""
