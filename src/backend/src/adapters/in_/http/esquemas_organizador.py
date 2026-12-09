"""Esquemas Pydantic (DTOs) y conversiones de entrada/salida del módulo Organizador (CU-01, CU-02, CU-10)."""

import math
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Annotated, Any
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field

from ....core.domain import EstadoEvento, Evento, Localidad, Organizador
from ....core.ports.in_ import (
    CancelarEventoComando,
    EditarEventoBorradorComando,
    LocalidadEntrada,
    PublicarEventoComando,
    RegistrarEventoComando,
    ResultadoCancelacionEvento,
)

ZONA_BOGOTA = ZoneInfo("America/Bogota")
_MENSAJE_PRECIO_ENTERO = "El precio en COP debe ser un número entero sin decimales."
_MENSAJE_AFORO_ENTERO = "El aforo de la localidad debe ser un número entero."


def _normalizar_fecha_hora_a_utc(valor: datetime) -> datetime:
    """Interpreta fechas sin zona horaria en America/Bogota y normaliza a UTC."""
    if valor.tzinfo is None or valor.utcoffset() is None:
        valor_bogota = valor.replace(tzinfo=ZONA_BOGOTA)
        return valor_bogota.astimezone(timezone.utc)
    return valor.astimezone(timezone.utc)


def _convertir_utc_a_bogota(valor: datetime) -> datetime:
    """Convierte un datetime almacenado en UTC hacia la zona horaria America/Bogota."""
    if valor.tzinfo is None or valor.utcoffset() is None:
        valor = valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(ZONA_BOGOTA)


def _validar_aforo_entrada(valor: Any) -> Any:
    """Evita coerción silenciosa de booleanos o decimales antes de validar entero en Pydantic."""
    if isinstance(valor, bool):
        raise ValueError(_MENSAJE_AFORO_ENTERO)
    if isinstance(valor, float) and (not math.isfinite(valor) or not valor.is_integer()):
        raise ValueError(_MENSAJE_AFORO_ENTERO)
    return valor


def _validar_precio_cop_entrada(valor: Any) -> Decimal:
    """Convierte a Decimal rechazando estrictamente decimales fraccionarios y booleanos."""
    if isinstance(valor, bool):
        raise ValueError(_MENSAJE_PRECIO_ENTERO)

    if isinstance(valor, int):
        return Decimal(valor)

    if isinstance(valor, float):
        if not math.isfinite(valor):
            raise ValueError(_MENSAJE_PRECIO_ENTERO)
        numero = Decimal(str(valor))
    elif isinstance(valor, Decimal):
        if not valor.is_finite():
            raise ValueError(_MENSAJE_PRECIO_ENTERO)
        numero = valor
    elif isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            raise ValueError(_MENSAJE_PRECIO_ENTERO)
        try:
            numero = Decimal(texto)
        except InvalidOperation as exc:
            raise ValueError(_MENSAJE_PRECIO_ENTERO) from exc
        if not numero.is_finite():
            raise ValueError(_MENSAJE_PRECIO_ENTERO)
    else:
        raise ValueError(_MENSAJE_PRECIO_ENTERO)

    if numero != numero.to_integral_value():
        raise ValueError(_MENSAJE_PRECIO_ENTERO)

    return Decimal("0") if numero == 0 else numero.quantize(Decimal("1"))


FechaHoraBogotaAUTC = Annotated[datetime, AfterValidator(_normalizar_fecha_hora_a_utc)]
AforoEntero = Annotated[int, BeforeValidator(_validar_aforo_entrada)]
PrecioCopEntero = Annotated[Decimal, BeforeValidator(_validar_precio_cop_entrada)]


class LocalidadPeticion(BaseModel):
    """DTO de entrada para crear o actualizar una localidad de evento."""

    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(..., description="Nombre de la localidad dentro del evento.")
    aforo: AforoEntero = Field(..., description="Cantidad máxima de cupos disponibles (entero > 0).")
    precio_cop: PrecioCopEntero = Field(
        ...,
        description="Precio entero en pesos colombianos (COP >= 0, sin decimales).",
    )

    def a_localidad_entrada(self) -> LocalidadEntrada:
        """Convierte el DTO HTTP a la estructura de entrada del núcleo."""
        return LocalidadEntrada(
            nombre=self.nombre,
            aforo=self.aforo,
            precio_cop=self.precio_cop,
        )


class RegistrarEventoPeticion(BaseModel):
    """DTO de entrada para registrar un nuevo evento cultural en estado borrador."""

    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(..., description="Nombre del evento cultural.")
    fecha_hora_inicio: FechaHoraBogotaAUTC = Field(
        ...,
        description=(
            "Fecha y hora de inicio (ISO-8601). Si no incluye zona horaria se interpreta "
            "como America/Bogota y se convierte a UTC."
        ),
    )
    lugar: str = Field(..., description="Lugar o escenario donde se realizará el evento.")
    localidades: list[LocalidadPeticion] = Field(
        default_factory=list,
        description="Lista inicial de localidades del evento (puede enviarse vacía en borrador).",
    )

    def a_comando(self, organizador_id: UUID) -> RegistrarEventoComando:
        """Transforma la petición HTTP en un comando puro para RegistrarEventoPort."""
        return RegistrarEventoComando(
            organizador_id=organizador_id,
            nombre=self.nombre,
            fecha_hora_inicio=self.fecha_hora_inicio,
            lugar=self.lugar,
            localidades=[loc.a_localidad_entrada() for loc in self.localidades],
        )


class EditarEventoBorradorPeticion(BaseModel):
    """DTO de entrada para actualizar los datos generales de un evento en borrador."""

    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(..., description="Nombre actualizado del evento cultural.")
    fecha_hora_inicio: FechaHoraBogotaAUTC = Field(
        ...,
        description=(
            "Fecha y hora de inicio actualizada (ISO-8601). Si no incluye zona horaria "
            "se interpreta como America/Bogota y se convierte a UTC."
        ),
    )
    lugar: str = Field(..., description="Lugar actualizado del evento.")

    def a_comando(self, organizador_id: UUID, evento_id: UUID) -> EditarEventoBorradorComando:
        """Transforma la petición HTTP en un comando puro de edición de borrador."""
        return EditarEventoBorradorComando(
            organizador_id=organizador_id,
            evento_id=evento_id,
            nombre=self.nombre,
            fecha_hora_inicio=self.fecha_hora_inicio,
            lugar=self.lugar,
        )


def construir_comando_publicar_evento(
    organizador_id: UUID,
    evento_id: UUID,
) -> PublicarEventoComando:
    """Construye el comando puro de publicación de evento para PublicarEventoPort."""
    return PublicarEventoComando(
        organizador_id=organizador_id,
        evento_id=evento_id,
    )


def construir_comando_cancelar_evento(
    organizador_id: UUID,
    evento_id: UUID,
) -> CancelarEventoComando:
    """Construye el comando puro de cancelación de evento para CancelarEventoPort."""
    return CancelarEventoComando(
        organizador_id=organizador_id,
        evento_id=evento_id,
    )


class OrganizadorRespuesta(BaseModel):
    """DTO de salida con los datos públicos del perfil de organizador."""

    id: UUID
    nombre: str
    correo: str

    @classmethod
    def desde_entidad(cls, organizador: Organizador) -> "OrganizadorRespuesta":
        """Construye la respuesta HTTP a partir de la entidad Organizador."""
        return cls(
            id=organizador.id,
            nombre=organizador.nombre,
            correo=organizador.correo,
        )


class LocalidadRespuesta(BaseModel):
    """DTO de salida con los datos de una localidad perteneciente a un evento."""

    id: UUID
    evento_id: UUID
    nombre: str
    aforo: int
    precio_cop: int

    @classmethod
    def desde_entidad(cls, localidad: Localidad) -> "LocalidadRespuesta":
        """Construye la respuesta HTTP a partir de la entidad Localidad."""
        return cls(
            id=localidad.id,
            evento_id=localidad.evento_id,
            nombre=localidad.nombre,
            aforo=localidad.aforo,
            precio_cop=int(localidad.precio_cop),
        )


class EventoRespuesta(BaseModel):
    """DTO de salida de un evento cultural con hora formateada en America/Bogota."""

    id: UUID
    organizador_id: UUID
    nombre: str
    fecha_hora_inicio: datetime = Field(
        ...,
        description="Fecha y hora de inicio convertida a la zona horaria America/Bogota.",
    )
    lugar: str
    estado: EstadoEvento
    localidades: list[LocalidadRespuesta]

    @classmethod
    def desde_entidad(cls, evento: Evento) -> "EventoRespuesta":
        """Construye la respuesta HTTP a partir de la entidad Evento."""
        return cls(
            id=evento.id,
            organizador_id=evento.organizador_id,
            nombre=evento.nombre,
            fecha_hora_inicio=_convertir_utc_a_bogota(evento.fecha_hora_inicio),
            lugar=evento.lugar,
            estado=evento.estado,
            localidades=[LocalidadRespuesta.desde_entidad(loc) for loc in evento.localidades],
        )


class EventoCanceladoRespuesta(BaseModel):
    """DTO de salida con el evento cancelado y el resumen de anulaciones, reembolsos y avisos."""

    evento: EventoRespuesta
    reservas_anuladas: int
    reembolsos_exitosos: int
    reembolsos_fallidos: int
    notificaciones_enviadas: int
    notificaciones_fallidas: int
    advertencias: list[str]

    @classmethod
    def desde_resultado(cls, resultado: ResultadoCancelacionEvento) -> "EventoCanceladoRespuesta":
        """Construye la respuesta HTTP a partir del resultado de CancelarEventoPort."""
        return cls(
            evento=EventoRespuesta.desde_entidad(resultado.evento),
            reservas_anuladas=resultado.reservas_anuladas,
            reembolsos_exitosos=resultado.reembolsos_exitosos,
            reembolsos_fallidos=resultado.reembolsos_fallidos,
            notificaciones_enviadas=resultado.notificaciones_enviadas,
            notificaciones_fallidas=resultado.notificaciones_fallidas,
            advertencias=list(resultado.advertencias),
        )
