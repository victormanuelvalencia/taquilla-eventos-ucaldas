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

    def __init__(
        self,
        mensaje: str = "La transición solicitada sobre el estado de la reserva no es válida.",
    ) -> None:
        super().__init__(mensaje)


class ReservaNoEncontradaError(RecursoNoEncontradoError):
    """Se lanza cuando la reserva solicitada no existe."""

    def __init__(
        self,
        mensaje: str = "La reserva solicitada no existe.",
    ) -> None:
        super().__init__(mensaje)


class ReservaVencidaError(ConflictoDominioError):
    """Se lanza cuando se intenta pagar una reserva cuyo plazo de 10 minutos ya venció."""

    def __init__(
        self,
        mensaje: str = "La reserva expiró al cumplirse su plazo de 10 minutos y no puede pagarse.",
    ) -> None:
        super().__init__(mensaje)


class ReservaAnuladaError(ConflictoDominioError):
    """Se lanza cuando se intenta pagar una reserva que se encuentra en estado anulada."""

    def __init__(
        self,
        mensaje: str = "La reserva está anulada y no admite pagos.",
    ) -> None:
        super().__init__(mensaje)


class ReservaYaConfirmadaError(ConflictoDominioError):
    """Se lanza cuando se intenta pagar una reserva que ya fue pagada y confirmada."""

    def __init__(
        self,
        mensaje: str = "La reserva ya fue pagada y confirmada.",
    ) -> None:
        super().__init__(mensaje)


class PagoPendienteEnCursoError(ConflictoDominioError):
    """Se lanza al reintentar un cobro cuando la reserva ya tiene un pago pendiente."""

    def __init__(
        self,
        mensaje: str = (
            "La reserva ya tiene un pago en estado pendiente en curso y no permite nuevos intentos."
        ),
    ) -> None:
        super().__init__(mensaje)


class PagoYaAprobadoError(ConflictoDominioError):
    """Se lanza al intentar cobrar una reserva que ya posee un pago aprobado."""

    def __init__(
        self,
        mensaje: str = "La reserva ya cuenta con un pago aprobado y no admite cobros adicionales.",
    ) -> None:
        super().__init__(mensaje)


class PagoReembolsadoError(ConflictoDominioError):
    """Se lanza cuando se intenta pagar una reserva cuyo pago previo fue reembolsado."""

    def __init__(
        self,
        mensaje: str = (
            "La reserva no se encuentra vigente y su pago previo ya fue reembolsado."
        ),
    ) -> None:
        super().__init__(mensaje)


class TransicionEstadoPagoInvalidaError(ConflictoDominioError):
    """Se lanza cuando se intenta una transición no permitida en la máquina de estados de Pago."""


class EventoCanceladoError(ConflictoDominioError):
    """Se lanza cuando se intenta procesar un pago para un evento en estado cancelado."""

    def __init__(
        self,
        mensaje: str = "El evento fue cancelado y no admite pagos.",
    ) -> None:
        super().__init__(mensaje)


class PagosCerradosEventoError(VentasCerradasEventoError):
    """Se lanza cuando los pagos y ventas cerraron al alcanzar la hora de inicio del evento."""

    def __init__(
        self,
        mensaje: str = "Los pagos y las ventas cerraron al iniciar el evento.",
    ) -> None:
        super().__init__(mensaje)


class PasarelaPagoError(ErrorDominio):
    """Error técnico ante indisponibilidad, falla de comunicación o timeout de la pasarela."""

    def __init__(
        self,
        mensaje: str = (
            "No fue posible comunicarse con la pasarela de pago. Intenta nuevamente."
        ),
    ) -> None:
        super().__init__(mensaje)


class PagoNoEncontradoError(RecursoNoEncontradoError):
    """Se lanza cuando no existe un pago para el identificador o par proveedor/referencia dado."""

    def __init__(
        self,
        mensaje: str = "El pago solicitado no existe.",
    ) -> None:
        super().__init__(mensaje)


class ErrorCompensacionReembolso(ErrorDominio):
    """Se lanza cuando falla el reembolso automático y el error queda registrado para reintento."""

    def __init__(
        self,
        mensaje: str = (
            "No fue posible completar el reembolso automático en la pasarela de pago; "
            "el intento fue registrado en la bitácora de compensación para reintento controlado."
        ),
    ) -> None:
        super().__init__(mensaje)


class ReservaNoConfirmadaParaEmisionError(ConflictoDominioError):
    """Se lanza al intentar emitir boletas para una reserva cuyo estado no es confirmada."""

    def __init__(
        self,
        mensaje: str = "Solo se pueden emitir boletas para una reserva en estado 'confirmada'.",
    ) -> None:
        super().__init__(mensaje)


class PagoNoAprobadoParaEmisionError(ConflictoDominioError):
    """Se lanza al emitir boletas de una reserva con monto > 0 COP sin pago aprobado."""

    def __init__(
        self,
        mensaje: str = (
            "La reserva confirmada con monto mayor a 0 COP requiere un pago aprobado "
            "para emitir boletas."
        ),
    ) -> None:
        super().__init__(mensaje)


class ColisionCodigoBoletaError(ConflictoDominioError):
    """Se lanza cuando el código único generado para una boleta ya existe en persistencia."""

    def __init__(
        self,
        mensaje: str = "El código único generado para la boleta ya se encuentra registrado.",
    ) -> None:
        super().__init__(mensaje)


class ReintentosCodigoBoletaAgotadosError(ErrorDominio):
    """Se lanza cuando se agotan los reintentos de generación de código único tras colisiones."""

    def __init__(
        self,
        mensaje: str = (
            "No fue posible generar un código único para la boleta tras agotar los reintentos "
            "permitidos."
        ),
    ) -> None:
        super().__init__(mensaje)


class EventoYaCanceladoError(ConflictoDominioError):
    """Se lanza cuando se intenta cancelar un evento que ya se encuentra en estado cancelado."""

    def __init__(
        self,
        mensaje: str = "El evento ya se encuentra en estado cancelado.",
    ) -> None:
        super().__init__(mensaje)
