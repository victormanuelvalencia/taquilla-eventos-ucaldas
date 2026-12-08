"""Entidad Reserva, enumeración EstadoReserva e invariantes de vigencia temporal."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enum import StrEnum
from typing import Final
from uuid import UUID

from .comprador import Comprador
from .evento import EstadoEvento, Evento
from .excepciones import (
    CantidadReservaInvalidaError,
    EventoCanceladoError,
    PagosCerradosEventoError,
    ReservaAnuladaError,
    ReservaVencidaError,
    ReservaYaConfirmadaError,
    TransicionEstadoReservaInvalidaError,
    ValidacionDominioError,
)

MIN_BOLETAS_POR_RESERVA: Final[int] = 1
MAX_BOLETAS_POR_RESERVA: Final[int] = 4
MAX_BOLETAS_COMPRADOR_EVENTO: Final[int] = 4
MINUTOS_VIGENCIA_RESERVA: Final[int] = 10
PLAZO_VIGENCIA_RESERVA: Final[timedelta] = timedelta(minutes=MINUTOS_VIGENCIA_RESERVA)


class EstadoReserva(StrEnum):
    """Estados del ciclo de vida de una reserva temporal de boletas."""

    vigente = "vigente"
    confirmada = "confirmada"
    vencida = "vencida"
    anulada = "anulada"


def _validar_fecha_hora_utc(instante: datetime, mensaje_error: str) -> datetime:
    if (
        not isinstance(instante, datetime)
        or instante.tzinfo is None
        or instante.utcoffset() is None
    ):
        raise ValidacionDominioError(mensaje_error)
    return instante.astimezone(timezone.utc)


def _validar_uuid(valor: UUID, nombre_campo: str) -> UUID:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(f"El identificador de {nombre_campo} debe ser un UUID válido.")
    return valor


def _validar_cantidad_reserva(cantidad: int) -> int:
    if (
        isinstance(cantidad, bool)
        or not isinstance(cantidad, int)
        or cantidad < MIN_BOLETAS_POR_RESERVA
        or cantidad > MAX_BOLETAS_POR_RESERVA
    ):
        raise CantidadReservaInvalidaError()
    return cantidad


def _validar_monto_total_cop(monto_total_cop: Decimal) -> Decimal:
    if not isinstance(monto_total_cop, Decimal) or not monto_total_cop.is_finite():
        raise ValidacionDominioError(
            "El monto total en COP de la reserva debe ser un número entero mayor o igual a cero."
        )
    if monto_total_cop < Decimal("0"):
        raise ValidacionDominioError(
            "El monto total en COP de la reserva debe ser mayor o igual a cero."
        )
    if monto_total_cop != monto_total_cop.to_integral_value():
        raise ValidacionDominioError(
            "El monto total en COP de la reserva debe ser un número entero sin decimales."
        )
    return Decimal("0") if monto_total_cop == 0 else monto_total_cop.quantize(Decimal("1"))


def _validar_descuento_sia(
    aplico_descuento_sia: bool,
    porcentaje_descuento_sia: Decimal,
) -> tuple[bool, Decimal]:
    bandera: object = aplico_descuento_sia
    if not isinstance(bandera, bool):
        raise ValidacionDominioError(
            "El indicador de aplicación de descuento SIA debe ser un valor booleano."
        )
    if not isinstance(porcentaje_descuento_sia, Decimal) or not porcentaje_descuento_sia.is_finite():
        raise ValidacionDominioError("El porcentaje de descuento SIA debe ser un valor numérico válido.")
    if porcentaje_descuento_sia < Decimal("0") or porcentaje_descuento_sia > Decimal("100"):
        raise ValidacionDominioError(
            "El porcentaje de descuento SIA debe estar entre 0 y 100."
        )
    if not aplico_descuento_sia and porcentaje_descuento_sia != Decimal("0"):
        raise ValidacionDominioError(
            "El porcentaje de descuento SIA debe ser 0 cuando no se aplicó descuento."
        )
    if aplico_descuento_sia and porcentaje_descuento_sia <= Decimal("0"):
        raise ValidacionDominioError(
            "El porcentaje de descuento SIA debe ser mayor que cero cuando se aplicó descuento."
        )
    porcentaje_normalizado = (
        Decimal("0") if porcentaje_descuento_sia == 0 else porcentaje_descuento_sia
    )
    return aplico_descuento_sia, porcentaje_normalizado


@dataclass
class Reserva:
    """Representa un apartado temporal de 1 a 4 boletas de un evento y localidad por 10 minutos."""

    id: UUID
    evento_id: UUID
    localidad_id: UUID
    comprador_documento: str
    cantidad: int
    monto_total_cop: Decimal
    aplico_descuento_sia: bool
    porcentaje_descuento_sia: Decimal
    estado: EstadoReserva
    creada_en: datetime
    expira_en: datetime

    def __post_init__(self) -> None:
        _validar_uuid(self.id, "la reserva")
        _validar_uuid(self.evento_id, "el evento")
        _validar_uuid(self.localidad_id, "la localidad")

        self.comprador_documento = Comprador.validar_documento(self.comprador_documento)
        self.cantidad = _validar_cantidad_reserva(self.cantidad)
        self.monto_total_cop = _validar_monto_total_cop(self.monto_total_cop)
        self.aplico_descuento_sia, self.porcentaje_descuento_sia = _validar_descuento_sia(
            self.aplico_descuento_sia,
            self.porcentaje_descuento_sia,
        )

        estado_actual: object = self.estado
        if not isinstance(estado_actual, EstadoReserva):
            raise ValidacionDominioError("El estado de la reserva no es válido.")

        creada_utc = _validar_fecha_hora_utc(
            self.creada_en,
            "La fecha y hora de creación de la reserva debe incluir zona horaria (UTC).",
        )
        expira_utc = _validar_fecha_hora_utc(
            self.expira_en,
            "La fecha y hora de expiración de la reserva debe incluir zona horaria (UTC).",
        )
        if expira_utc != creada_utc + PLAZO_VIGENCIA_RESERVA:
            raise ValidacionDominioError(
                "La reserva debe tener una vigencia exacta de 10 minutos desde su creación."
            )

        self.creada_en = creada_utc
        self.expira_en = expira_utc

    @classmethod
    def crear_nueva(
        cls,
        *,
        id: UUID,
        evento_id: UUID,
        localidad_id: UUID,
        comprador_documento: str,
        cantidad: int,
        monto_total_cop: Decimal,
        creada_en: datetime,
        aplico_descuento_sia: bool = False,
        porcentaje_descuento_sia: Decimal = Decimal("0"),
    ) -> "Reserva":
        """Crea una reserva en estado vigente asignando automáticamente 10 minutos de expiración."""
        creada_utc = _validar_fecha_hora_utc(
            creada_en,
            "La fecha y hora de creación de la reserva debe incluir zona horaria (UTC).",
        )
        return cls(
            id=id,
            evento_id=evento_id,
            localidad_id=localidad_id,
            comprador_documento=comprador_documento,
            cantidad=cantidad,
            monto_total_cop=monto_total_cop,
            aplico_descuento_sia=aplico_descuento_sia,
            porcentaje_descuento_sia=porcentaje_descuento_sia,
            estado=EstadoReserva.vigente,
            creada_en=creada_utc,
            expira_en=creada_utc + PLAZO_VIGENCIA_RESERVA,
        )

    def esta_vigente(self, ahora: datetime) -> bool:
        """Indica si la reserva está en estado vigente y aún no alcanzó su hora de expiración."""
        ahora_utc = _validar_fecha_hora_utc(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )
        return self.estado is EstadoReserva.vigente and self.expira_en > ahora_utc

    def ha_vencido_plazo(self, ahora: datetime) -> bool:
        """Indica si el instante actual en UTC alcanzó o superó la hora de expiración de 10 minutos."""
        ahora_utc = _validar_fecha_hora_utc(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )
        return self.expira_en <= ahora_utc

    def debe_marcarse_vencida(self, ahora: datetime) -> bool:
        """Indica si la reserva está en estado vigente y ya alcanzó su expiración (aun con pago pendiente)."""
        ahora_utc = _validar_fecha_hora_utc(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )
        return self.estado is EstadoReserva.vigente and self.expira_en <= ahora_utc

    def cupos_ocupados_vigentes(self, ahora: datetime) -> int:
        """Retorna los cupos retenidos temporalmente por esta reserva mientras siga vigente."""
        return self.cantidad if self.esta_vigente(ahora) else 0

    def ocupa_beneficio_sia(self, ahora: datetime) -> bool:
        """Indica si la reserva retiene el derecho al descuento SIA (confirmada o vigente no expirada)."""
        ahora_utc = _validar_fecha_hora_utc(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )
        if not self.aplico_descuento_sia:
            return False
        return self.estado is EstadoReserva.confirmada or (
            self.estado is EstadoReserva.vigente and self.expira_en > ahora_utc
        )

    def es_gratuita(self) -> bool:
        """Indica si el monto total fijado en la reserva es exactamente 0 COP."""
        return self.monto_total_cop == Decimal("0")

    def puede_iniciar_pago(self, ahora: datetime, evento: Evento) -> bool:
        """Indica si la reserva sigue vigente y el evento asociado permanece abierto para ventas."""
        ahora_utc = self._validar_contexto_pago(ahora, evento)
        return self.esta_vigente(ahora_utc) and evento.esta_abierto_para_ventas(ahora_utc)

    def validar_para_pago(self, ahora: datetime, evento: Evento) -> None:
        """Valida que la reserva y el evento permitan iniciar o reintentar un pago en este instante."""
        ahora_utc = self._validar_contexto_pago(ahora, evento)
        if evento.estado is EstadoEvento.cancelado:
            raise EventoCanceladoError()
        if self.estado is EstadoReserva.confirmada:
            raise ReservaYaConfirmadaError()
        if self.estado is EstadoReserva.anulada:
            raise ReservaAnuladaError()
        if self.estado is EstadoReserva.vencida or ahora_utc >= self.expira_en:
            raise ReservaVencidaError()
        if not evento.esta_abierto_para_ventas(ahora_utc):
            raise PagosCerradosEventoError()

    def _validar_contexto_pago(self, ahora: datetime, evento: Evento) -> datetime:
        evento_obj: object = evento
        if not isinstance(evento_obj, Evento):
            raise ValidacionDominioError("El evento proporcionado para validar la reserva no es válido.")
        if evento.id != self.evento_id:
            raise ValidacionDominioError("El evento proporcionado no corresponde a la reserva.")
        return _validar_fecha_hora_utc(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )

    def confirmar(self) -> None:
        """Transiciona la reserva de vigente a confirmada conservando intacta su expiración."""
        if self.estado is not EstadoReserva.vigente:
            raise TransicionEstadoReservaInvalidaError(
                f"Solo se puede confirmar una reserva en estado 'vigente' (estado actual: '{self.estado}')."
            )
        self.estado = EstadoReserva.confirmada

    def reactivar_y_confirmar(self) -> None:
        """Reactiva y confirma una reserva vigente o vencida ante confirmación tardía válida."""
        if self.estado not in {EstadoReserva.vigente, EstadoReserva.vencida}:
            raise TransicionEstadoReservaInvalidaError(
                "Solo se puede reactivar y confirmar una reserva en estado 'vigente' o 'vencida' "
                f"(estado actual: '{self.estado}')."
            )
        self.estado = EstadoReserva.confirmada

    def marcar_vencida(self, ahora: datetime) -> None:
        """Marca como vencida una reserva vigente cuyo plazo de 10 minutos ya expiró (expira_en <= ahora).

        Regla de negocio (RN-01, ADR-003, ADR-005): la transición ocurre al cumplirse los 10 minutos
        incluso si existe un Pago asociado en estado 'pendiente', liberando cupo, tope de 4 boletas
        y beneficio SIA sin alterar reservas 'confirmada' ni 'anulada'.
        """
        ahora_utc = _validar_fecha_hora_utc(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )
        if self.estado is not EstadoReserva.vigente:
            raise TransicionEstadoReservaInvalidaError(
                f"Solo se puede marcar como vencida una reserva 'vigente' (estado actual: '{self.estado}')."
            )
        if self.expira_en > ahora_utc:
            raise TransicionEstadoReservaInvalidaError(
                "No se puede marcar como vencida una reserva cuyo plazo de 10 minutos aún sigue vigente."
            )
        self.estado = EstadoReserva.vencida

    def anular(self) -> None:
        """Anula una reserva vigente o confirmada por cancelación del evento."""
        if self.estado not in {EstadoReserva.vigente, EstadoReserva.confirmada}:
            raise TransicionEstadoReservaInvalidaError(
                "Solo se puede anular una reserva en estado 'vigente' o 'confirmada' "
                f"(estado actual: '{self.estado}')."
            )
        self.estado = EstadoReserva.anulada
