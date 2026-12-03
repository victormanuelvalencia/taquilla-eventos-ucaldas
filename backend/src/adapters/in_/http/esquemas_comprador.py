"""Esquemas Pydantic (DTOs) y conversiones de zona horaria para el módulo Comprador (CU-03)."""

from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

from ....core.ports.in_ import EventoCartelera, LocalidadDisponibilidad

ZONA_BOGOTA = ZoneInfo("America/Bogota")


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
