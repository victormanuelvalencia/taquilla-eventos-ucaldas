"""Entidad Pago, enumeración EstadoPago y máquina de estados de pagos electrónicos."""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
from typing import Final
from uuid import UUID

from .excepciones import (
    TransicionEstadoPagoInvalidaError,
    ValidacionDominioError,
)


class EstadoPago(StrEnum):
    """Estados del ciclo de vida de un intento de pago electrónico (ADR-005)."""

    pendiente = "pendiente"
    rechazado = "rechazado"
    aprobado = "aprobado"
    reembolsado = "reembolsado"


_ESTADOS_BLOQUEO_REINTENTO: Final[frozenset[EstadoPago]] = frozenset(
    {
        EstadoPago.pendiente,
        EstadoPago.aprobado,
    }
)

_ESTADOS_TERMINALES: Final[frozenset[EstadoPago]] = frozenset(
    {
        EstadoPago.rechazado,
        EstadoPago.reembolsado,
    }
)

_ESTADOS_INICIALES_VALIDOS: Final[frozenset[EstadoPago]] = frozenset(
    {
        EstadoPago.pendiente,
        EstadoPago.rechazado,
        EstadoPago.aprobado,
    }
)

_TRANSICIONES_PERMITIDAS: Final[dict[EstadoPago, frozenset[EstadoPago]]] = {
    EstadoPago.pendiente: frozenset(
        {
            EstadoPago.aprobado,
            EstadoPago.rechazado,
            EstadoPago.reembolsado,
        }
    ),
    EstadoPago.aprobado: frozenset({EstadoPago.reembolsado}),
    EstadoPago.rechazado: frozenset(),
    EstadoPago.reembolsado: frozenset(),
}


def _validar_uuid(valor: UUID, nombre_campo: str) -> UUID:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(f"El identificador de {nombre_campo} debe ser un UUID válido.")
    return valor


def _validar_texto_obligatorio(valor: str, nombre_campo: str) -> str:
    candidato: object = valor
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError(f"El campo '{nombre_campo}' del pago no puede estar vacío.")
    return candidato.strip()


def _validar_monto_cop(monto_cop: Decimal) -> Decimal:
    if not isinstance(monto_cop, Decimal) or not monto_cop.is_finite():
        raise ValidacionDominioError(
            "El monto en COP del pago debe ser un número entero mayor que cero."
        )
    if monto_cop <= Decimal("0"):
        raise ValidacionDominioError(
            "El monto en COP del pago debe ser estrictamente mayor que cero."
        )
    if monto_cop != monto_cop.to_integral_value():
        raise ValidacionDominioError(
            "El monto en COP del pago debe ser un número entero sin decimales."
        )
    return monto_cop.quantize(Decimal("1"))


def _validar_fecha_hora_utc(instante: datetime, mensaje_error: str) -> datetime:
    if (
        not isinstance(instante, datetime)
        or instante.tzinfo is None
        or instante.utcoffset() is None
    ):
        raise ValidacionDominioError(mensaje_error)
    return instante.astimezone(timezone.utc)


@dataclass
class Pago:
    """Representa un intento de pago electrónico asociado a una reserva con máquina de estados."""

    id: UUID
    reserva_id: UUID
    proveedor_pasarela: str
    referencia_externa: str
    monto_cop: Decimal
    estado: EstadoPago
    creado_en: datetime
    actualizado_en: datetime

    def __post_init__(self) -> None:
        _validar_uuid(self.id, "el pago")
        _validar_uuid(self.reserva_id, "la reserva")

        self.proveedor_pasarela = _validar_texto_obligatorio(
            self.proveedor_pasarela,
            "proveedor_pasarela",
        )
        self.referencia_externa = _validar_texto_obligatorio(
            self.referencia_externa,
            "referencia_externa",
        )
        self.monto_cop = _validar_monto_cop(self.monto_cop)

        estado_actual: object = self.estado
        if not isinstance(estado_actual, EstadoPago):
            raise ValidacionDominioError("El estado del pago no es válido.")

        creado_utc = _validar_fecha_hora_utc(
            self.creado_en,
            "La fecha y hora de creación del pago debe incluir zona horaria (UTC).",
        )
        actualizado_utc = _validar_fecha_hora_utc(
            self.actualizado_en,
            "La fecha y hora de actualización del pago debe incluir zona horaria (UTC).",
        )
        if actualizado_utc < creado_utc:
            raise ValidacionDominioError(
                "La fecha de actualización del pago no puede ser anterior a su fecha de creación."
            )

        self.creado_en = creado_utc
        self.actualizado_en = actualizado_utc

    @classmethod
    def crear(
        cls,
        *,
        id: UUID,
        reserva_id: UUID,
        proveedor_pasarela: str,
        referencia_externa: str,
        monto_cop: Decimal,
        estado: EstadoPago,
        creado_en: datetime,
    ) -> "Pago":
        """Crea un nuevo intento de pago con estado inicial reportado por la pasarela."""
        estado_inicial: object = estado
        if not isinstance(estado_inicial, EstadoPago) or estado_inicial not in _ESTADOS_INICIALES_VALIDOS:
            raise ValidacionDominioError(
                "Un pago nuevo solo puede registrarse en estado 'pendiente', 'aprobado' o 'rechazado'."
            )
        creado_utc = _validar_fecha_hora_utc(
            creado_en,
            "La fecha y hora de creación del pago debe incluir zona horaria (UTC).",
        )
        return cls(
            id=id,
            reserva_id=reserva_id,
            proveedor_pasarela=proveedor_pasarela,
            referencia_externa=referencia_externa,
            monto_cop=monto_cop,
            estado=estado_inicial,
            creado_en=creado_utc,
            actualizado_en=creado_utc,
        )

    def bloquea_reintento(self) -> bool:
        """Indica si este pago impide iniciar un nuevo intento de cobro sobre la reserva (EAC-04)."""
        return self.estado in _ESTADOS_BLOQUEO_REINTENTO

    def es_terminal(self) -> bool:
        """Indica si el pago se encuentra en un estado terminal (rechazado o reembolsado)."""
        return self.estado in _ESTADOS_TERMINALES

    def aprobar(self, ahora: datetime) -> None:
        """Transiciona un pago pendiente a aprobado registrando el instante provisto por Reloj."""
        self._transicionar(EstadoPago.aprobado, ahora)

    def rechazar(self, ahora: datetime) -> None:
        """Transiciona un pago pendiente a rechazado (terminal) habilitando reintento en la reserva."""
        self._transicionar(EstadoPago.rechazado, ahora)

    def reembolsar(self, ahora: datetime) -> None:
        """Transiciona un pago pendiente o aprobado a reembolsado (terminal)."""
        self._transicionar(EstadoPago.reembolsado, ahora)

    def _transicionar(self, destino: EstadoPago, ahora: datetime) -> None:
        ahora_utc = _validar_fecha_hora_utc(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )
        if ahora_utc < self.actualizado_en:
            raise ValidacionDominioError(
                "La fecha de transición del pago no puede ser anterior a su última actualización."
            )
        if destino not in _TRANSICIONES_PERMITIDAS[self.estado]:
            if self.es_terminal():
                raise TransicionEstadoPagoInvalidaError(
                    f"No se puede transicionar un pago desde el estado terminal '{self.estado}' "
                    f"hacia '{destino}'."
                )
            raise TransicionEstadoPagoInvalidaError(
                f"Transición de estado de pago no permitida: '{self.estado}' -> '{destino}'."
            )
        self.estado = destino
        self.actualizado_en = ahora_utc
