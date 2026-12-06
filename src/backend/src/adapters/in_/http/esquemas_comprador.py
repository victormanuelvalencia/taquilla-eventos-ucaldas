"""Esquemas Pydantic (DTOs) y conversiones de zona horaria para el módulo Comprador (CU-03 a CU-06)."""

import math
from datetime import date, datetime, time, timedelta, timezone
from typing import Annotated, Any
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from ....core.domain import EstadoPago, EstadoReserva
from ....core.ports.in_ import (
    BoletaEmitida,
    CrearReservaComando,
    EventoCartelera,
    LocalidadDisponibilidad,
    ProcesarPagoComando,
    ReservaCreada,
    ResultadoProcesoPago,
)

ZONA_BOGOTA = ZoneInfo("America/Bogota")
_MENSAJE_CANTIDAD_ENTERA = "La cantidad de boletas debe ser un número entero."


def _convertir_utc_a_bogota(valor: datetime) -> datetime:
    """Convierte un datetime UTC a la zona horaria America/Bogota."""
    if valor.tzinfo is None or valor.utcoffset() is None:
        valor = valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(ZONA_BOGOTA)


def convertir_fecha_bogota_a_rango_utc(fecha: date) -> tuple[datetime, datetime]:
    """Convierte una fecha calendario America/Bogota al intervalo UTC [inicio, fin)."""
    inicio_bogota = datetime.combine(fecha, time.min, tzinfo=ZONA_BOGOTA)
    fin_bogota = inicio_bogota + timedelta(days=1)
    return inicio_bogota.astimezone(timezone.utc), fin_bogota.astimezone(timezone.utc)


def _validar_cantidad_entera(valor: Any) -> Any:
    """Evita coerción silenciosa de booleanos o decimales antes de validar entero en Pydantic."""
    if isinstance(valor, bool):
        raise ValueError(_MENSAJE_CANTIDAD_ENTERA)
    if isinstance(valor, float) and (not math.isfinite(valor) or not valor.is_integer()):
        raise ValueError(_MENSAJE_CANTIDAD_ENTERA)
    return valor


CantidadReservaEntera = Annotated[int, BeforeValidator(_validar_cantidad_entera)]


class CrearReservaPeticion(BaseModel):
    """DTO de entrada público (sin contraseña) para crear una reserva temporal (CU-04)."""

    model_config = ConfigDict(extra="forbid")

    evento_id: UUID = Field(..., description="Identificador UUID del evento publicado.")
    localidad_id: UUID = Field(..., description="Identificador UUID de la localidad seleccionada.")
    cantidad: CantidadReservaEntera = Field(
        ...,
        description="Cantidad de boletas a reservar (entre 1 y 4).",
    )
    documento: str = Field(
        ...,
        description="Documento de identidad del comprador (5 a 12 dígitos numéricos).",
    )
    correo: str = Field(..., description="Correo electrónico del comprador.")
    celular: str = Field(
        ...,
        description="Número celular del comprador (7 a 15 dígitos numéricos).",
    )

    def a_comando(self) -> CrearReservaComando:
        """Transforma la petición HTTP en el comando puro para CrearReservaPort."""
        return CrearReservaComando(
            evento_id=self.evento_id,
            localidad_id=self.localidad_id,
            cantidad=self.cantidad,
            documento=self.documento,
            correo=self.correo,
            celular=self.celular,
        )


class ReservaCreadaRespuesta(BaseModel):
    """DTO público con el detalle de la reserva temporal creada (sin exponer aforo total)."""

    id: UUID
    evento_id: UUID
    evento_nombre: str
    localidad_id: UUID
    localidad_nombre: str
    comprador_documento: str
    cantidad: int
    monto_total_cop: int = Field(
        ...,
        description=(
            "Monto total entero en pesos colombianos (COP), "
            "con descuento SIA aplicado si corresponde."
        ),
    )
    aplico_descuento_sia: bool = Field(
        ...,
        description="Indica si se aplicó descuento institucional del SIA sobre 1 boleta de la reserva.",
    )
    porcentaje_descuento_sia: float = Field(
        ...,
        description="Porcentaje de descuento institucional del SIA aplicado a 1 boleta (0, 30 o 50).",
    )
    advertencia_sia: str | None = Field(
        default=None,
        description=(
            "Advertencia explícita informando que no fue posible validar la vinculación en el SIA "
            "y que se aplicó tarifa completa de público general."
        ),
    )
    estado: EstadoReserva
    creada_en: datetime = Field(
        ...,
        description="Fecha y hora de creación de la reserva en zona horaria America/Bogota.",
    )
    expira_en: datetime = Field(
        ...,
        description="Fecha y hora límite de vigencia (10 minutos) en zona horaria America/Bogota.",
    )

    @classmethod
    def desde_proyeccion(cls, reserva: ReservaCreada) -> "ReservaCreadaRespuesta":
        """Construye la respuesta HTTP a partir de la proyección ReservaCreada."""
        return cls(
            id=reserva.id,
            evento_id=reserva.evento_id,
            evento_nombre=reserva.evento_nombre,
            localidad_id=reserva.localidad_id,
            localidad_nombre=reserva.localidad_nombre,
            comprador_documento=reserva.comprador_documento,
            cantidad=reserva.cantidad,
            monto_total_cop=int(reserva.monto_total_cop),
            aplico_descuento_sia=reserva.aplico_descuento_sia,
            porcentaje_descuento_sia=float(reserva.porcentaje_descuento_sia),
            advertencia_sia=reserva.advertencia_sia,
            estado=reserva.estado,
            creada_en=_convertir_utc_a_bogota(reserva.creada_en),
            expira_en=_convertir_utc_a_bogota(reserva.expira_en),
        )


class LocalidadPublicaRespuesta(BaseModel):
    """DTO público de una localidad con precio en COP y cupo disponible (sin aforo total)."""

    id: UUID
    nombre: str
    precio_cop: int = Field(
        ...,
        description="Precio entero de la boleta en pesos colombianos (COP).",
    )
    cupo_disponible: int = Field(
        ...,
        description="Cupos disponibles actuales calculados sobre reservas vigentes y boletas emitidas.",
    )

    @classmethod
    def desde_proyeccion(cls, localidad: LocalidadDisponibilidad) -> "LocalidadPublicaRespuesta":
        """Construye el DTO público de localidad a partir de la proyección del núcleo."""
        return cls(
            id=localidad.id,
            nombre=localidad.nombre,
            precio_cop=int(localidad.precio_cop),
            cupo_disponible=localidad.cupo_disponible,
        )


class EventoCarteleraRespuesta(BaseModel):
    """DTO público de un evento en cartelera (sin datos del organizador ni aforo total)."""

    id: UUID
    nombre: str
    fecha_hora_inicio: datetime = Field(
        ...,
        description="Fecha y hora de inicio del evento en zona horaria America/Bogota.",
    )
    fecha: str = Field(
        ...,
        description="Fecha de inicio formateada (YYYY-MM-DD) en zona horaria America/Bogota.",
    )
    hora_inicio: str = Field(
        ...,
        description="Hora de inicio formateada (HH:MM) en zona horaria America/Bogota.",
    )
    lugar: str
    localidades: list[LocalidadPublicaRespuesta]

    @classmethod
    def desde_proyeccion(cls, evento: EventoCartelera) -> "EventoCarteleraRespuesta":
        """Construye el DTO público de evento a partir de la proyección EventoCartelera."""
        fecha_bogota = _convertir_utc_a_bogota(evento.fecha_hora_inicio)
        return cls(
            id=evento.id,
            nombre=evento.nombre,
            fecha_hora_inicio=fecha_bogota,
            fecha=fecha_bogota.strftime("%Y-%m-%d"),
            hora_inicio=fecha_bogota.strftime("%H:%M"),
            lugar=evento.lugar,
            localidades=[
                LocalidadPublicaRespuesta.desde_proyeccion(loc) for loc in evento.localidades
            ],
        )


class BoletaEmitidaRespuesta(BaseModel):
    """DTO público de una boleta emitida con su código único y código QR."""

    id: UUID
    codigo: str
    evento_id: UUID
    localidad_id: UUID
    reserva_id: UUID
    pago_id: UUID | None = None
    comprador_documento: str
    precio_pagado_cop: int = Field(
        ...,
        description="Precio entero pagado en pesos colombianos (COP) por esta boleta.",
    )
    tiene_descuento_sia: bool
    codigo_qr_contenido: str
    codigo_qr_imagen_base64: str
    codigo_qr_formato: str
    emitida_en: datetime = Field(
        ...,
        description="Fecha y hora de emisión de la boleta en zona horaria America/Bogota.",
    )

    @classmethod
    def desde_proyeccion(cls, boleta: BoletaEmitida) -> "BoletaEmitidaRespuesta":
        """Construye el DTO HTTP de boleta a partir de la proyección BoletaEmitida."""
        return cls(
            id=boleta.id,
            codigo=boleta.codigo,
            evento_id=boleta.evento_id,
            localidad_id=boleta.localidad_id,
            reserva_id=boleta.reserva_id,
            pago_id=boleta.pago_id,
            comprador_documento=boleta.comprador_documento,
            precio_pagado_cop=int(boleta.precio_pagado_cop),
            tiene_descuento_sia=boleta.tiene_descuento_sia,
            codigo_qr_contenido=boleta.codigo_qr_contenido,
            codigo_qr_imagen_base64=boleta.codigo_qr_imagen_base64,
            codigo_qr_formato=boleta.codigo_qr_formato,
            emitida_en=_convertir_utc_a_bogota(boleta.emitida_en),
        )


class ResultadoProcesoPagoRespuesta(BaseModel):
    """DTO público con el resultado de procesar, confirmar (0 COP) o consultar un pago."""

    reserva_id: UUID
    reserva_estado: EstadoReserva
    expira_en: datetime = Field(
        ...,
        description="Fecha y hora límite de vigencia de la reserva en zona horaria America/Bogota.",
    )
    monto_total_cop: int = Field(
        ...,
        description="Monto total entero en pesos colombianos (COP) fijado en la reserva.",
    )
    pago_id: UUID | None = None
    pago_estado: EstadoPago | None = None
    proveedor_pasarela: str | None = None
    referencia_externa: str | None = None
    mensaje: str
    boletas_emitidas: list[BoletaEmitidaRespuesta] = Field(default_factory=list)
    advertencia_emision: str | None = Field(
        default=None,
        description=(
            "Advertencia controlada si la compra quedó confirmada pero ocurrió un inconveniente "
            "en la emisión o entrega post-commit de boletas."
        ),
    )

    @classmethod
    def desde_proyeccion(cls, resultado: ResultadoProcesoPago) -> "ResultadoProcesoPagoRespuesta":
        """Construye la respuesta HTTP a partir de la proyección ResultadoProcesoPago."""
        return cls(
            reserva_id=resultado.reserva_id,
            reserva_estado=resultado.reserva_estado,
            expira_en=_convertir_utc_a_bogota(resultado.expira_en),
            monto_total_cop=int(resultado.monto_total_cop),
            pago_id=resultado.pago_id,
            pago_estado=resultado.pago_estado,
            proveedor_pasarela=resultado.proveedor_pasarela,
            referencia_externa=resultado.referencia_externa,
            mensaje=resultado.mensaje,
            boletas_emitidas=[
                BoletaEmitidaRespuesta.desde_proyeccion(boleta)
                for boleta in resultado.boletas_emitidas
            ],
            advertencia_emision=resultado.advertencia_emision,
        )


def construir_comando_procesar_pago(reserva_id: UUID) -> ProcesarPagoComando:
    """Construye el comando puro de negocio para procesar el pago sin campos de simulación."""
    return ProcesarPagoComando(reserva_id=reserva_id)
