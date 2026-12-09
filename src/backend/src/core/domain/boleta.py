"""Entidad Boleta e invariantes de emisión de comprobantes digitales con código QR."""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Final
from uuid import UUID

from .codigo_qr import CodigoQR
from .comprador import Comprador
from .excepciones import (
    PagoNoAprobadoParaEmisionError,
    ReservaNoConfirmadaParaEmisionError,
    ValidacionDominioError,
)
from .pago import EstadoPago, Pago
from .reserva import EstadoReserva, Reserva

MAX_LONGITUD_CODIGO_BOLETA: Final[int] = 64

_CERO_COP: Final[Decimal] = Decimal("0")
_ENTERO_COP: Final[Decimal] = Decimal("1")


def _validar_uuid(valor: UUID, nombre_campo: str) -> UUID:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(f"El identificador de {nombre_campo} debe ser un UUID válido.")
    return valor


def _validar_uuid_opcional(valor: UUID | None, nombre_campo: str) -> UUID | None:
    if valor is None:
        return None
    return _validar_uuid(valor, nombre_campo)


def _validar_codigo_boleta(codigo: str) -> str:
    candidato: object = codigo
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError("El código único de la boleta no puede estar vacío.")
    codigo_limpio = candidato.strip()
    if len(codigo_limpio) > MAX_LONGITUD_CODIGO_BOLETA:
        raise ValidacionDominioError(
            f"El código único de la boleta no puede superar {MAX_LONGITUD_CODIGO_BOLETA} caracteres."
        )
    return codigo_limpio


def _validar_precio_pagado_cop(precio_pagado_cop: Decimal) -> Decimal:
    candidato: object = precio_pagado_cop
    if not isinstance(candidato, Decimal) or not candidato.is_finite():
        raise ValidacionDominioError(
            "El precio pagado en COP de la boleta debe ser un número entero mayor o igual a cero."
        )
    if candidato < _CERO_COP:
        raise ValidacionDominioError(
            "El precio pagado en COP de la boleta debe ser mayor o igual a cero."
        )
    if candidato != candidato.to_integral_value():
        raise ValidacionDominioError(
            "El precio pagado en COP de la boleta debe ser un número entero sin decimales."
        )
    return _CERO_COP if candidato == 0 else candidato.quantize(_ENTERO_COP)


def _validar_booleano(valor: bool, nombre_campo: str) -> bool:
    candidato: object = valor
    if not isinstance(candidato, bool):
        raise ValidacionDominioError(
            f"El indicador '{nombre_campo}' de la boleta debe ser un valor booleano."
        )
    return valor


def _validar_fecha_hora_utc(instante: datetime, mensaje_error: str) -> datetime:
    candidato: object = instante
    if (
        not isinstance(candidato, datetime)
        or candidato.tzinfo is None
        or candidato.utcoffset() is None
    ):
        raise ValidacionDominioError(mensaje_error)
    return candidato.astimezone(timezone.utc)


@dataclass(frozen=True)
class Boleta:
    """Comprobante digital individual e inmutable emitido por cada cupo confirmado (`ADR-006`).

    Invariantes de dominio (`CU-08`, `01-logica.md`, `002_reservas_pagos_boletas.sql`):
    - Posee un `codigo` único no vacío (generado fuera del núcleo por `GeneradorCodigoSeguro`).
    - `precio_pagado_cop` es un entero en COP mayor o igual a cero.
    - Si `precio_pagado_cop == 0` (localidad gratuita), `pago_id` debe ser `None` y
      `tiene_descuento_sia` debe ser `False`.
    - Si `precio_pagado_cop > 0`, `pago_id` es obligatorio.
    - Incluye su objeto de valor `CodigoQR` individual y marca de tiempo `emitida_en` en UTC.
    """

    id: UUID
    codigo: str
    evento_id: UUID
    localidad_id: UUID
    reserva_id: UUID
    pago_id: UUID | None
    comprador_documento: str
    precio_pagado_cop: Decimal
    tiene_descuento_sia: bool
    codigo_qr: CodigoQR
    emitida_en: datetime

    def __post_init__(self) -> None:
        _validar_uuid(self.id, "la boleta")
        codigo_validado = _validar_codigo_boleta(self.codigo)
        _validar_uuid(self.evento_id, "el evento")
        _validar_uuid(self.localidad_id, "la localidad")
        _validar_uuid(self.reserva_id, "la reserva")
        pago_id_validado = _validar_uuid_opcional(self.pago_id, "el pago")
        documento_validado = Comprador.validar_documento(self.comprador_documento)
        precio_validado = _validar_precio_pagado_cop(self.precio_pagado_cop)
        tiene_descuento = _validar_booleano(self.tiene_descuento_sia, "tiene_descuento_sia")

        if precio_validado > _CERO_COP and pago_id_validado is None:
            raise ValidacionDominioError(
                "Una boleta con precio pagado mayor a 0 COP debe tener un pago asociado."
            )
        if precio_validado == _CERO_COP and pago_id_validado is not None:
            raise ValidacionDominioError(
                "Una boleta gratuita de 0 COP no debe tener un pago asociado."
            )
        if precio_validado == _CERO_COP and tiene_descuento:
            raise ValidacionDominioError(
                "Una boleta gratuita de 0 COP no puede tener descuento SIA aplicado."
            )

        qr_candidato: object = self.codigo_qr
        if not isinstance(qr_candidato, CodigoQR):
            raise ValidacionDominioError("El código QR asociado a la boleta no es válido.")

        emitida_utc = _validar_fecha_hora_utc(
            self.emitida_en,
            "La fecha y hora de emisión de la boleta debe incluir zona horaria (UTC).",
        )

        object.__setattr__(self, "codigo", codigo_validado)
        object.__setattr__(self, "comprador_documento", documento_validado)
        object.__setattr__(self, "precio_pagado_cop", precio_validado)
        object.__setattr__(self, "emitida_en", emitida_utc)

    def es_gratuita(self) -> bool:
        """Indica si la boleta corresponde a una localidad gratuita de 0 COP."""
        return self.precio_pagado_cop == _CERO_COP

    @staticmethod
    def validar_precondiciones_emision(reserva: Reserva, pago: Pago | None) -> None:
        """Valida que la reserva y su respaldo de pago cumplan las precondiciones de emisión."""
        reserva_candidata: object = reserva
        if not isinstance(reserva_candidata, Reserva):
            raise ValidacionDominioError("La reserva proporcionada para emisión no es válida.")

        if reserva.estado is not EstadoReserva.confirmada:
            raise ReservaNoConfirmadaParaEmisionError(
                "Solo se pueden emitir boletas para una reserva en estado 'confirmada' "
                f"(estado actual: '{reserva.estado}')."
            )

        if reserva.es_gratuita():
            if pago is not None:
                raise ValidacionDominioError(
                    "Una reserva gratuita de 0 COP no debe incluir un pago asociado para emitir "
                    "boletas."
                )
            return

        pago_candidato: object = pago
        if not isinstance(pago_candidato, Pago):
            raise PagoNoAprobadoParaEmisionError()
        if pago_candidato.reserva_id != reserva.id:
            raise PagoNoAprobadoParaEmisionError(
                "El pago proporcionado no corresponde a la reserva confirmada."
            )
        if pago_candidato.estado is not EstadoPago.aprobado:
            raise PagoNoAprobadoParaEmisionError(
                "La reserva confirmada con monto mayor a 0 COP requiere un pago en estado "
                f"'aprobado' para emitir boletas (estado actual: '{pago_candidato.estado}')."
            )
