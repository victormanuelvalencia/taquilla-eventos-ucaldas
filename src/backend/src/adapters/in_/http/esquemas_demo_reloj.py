"""Esquemas Pydantic (DTOs) para el adaptador HTTP del reloj de demostración."""

import math
from datetime import datetime, timezone
from typing import Annotated, Any
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field

ZONA_BOGOTA = ZoneInfo("America/Bogota")
_MAX_MINUTOS_AVANCE = 5_256_000
_MENSAJE_MINUTOS_ENTEROS = "La cantidad de minutos a avanzar debe ser un número entero positivo."


def _normalizar_fecha_hora_a_utc(valor: datetime) -> datetime:
    """Exige una zona horaria válida en la fecha de entrada y la normaliza a UTC."""
    if valor.tzinfo is None or valor.utcoffset() is None:
        raise ValueError(
            "La fecha y hora debe incluir una zona horaria válida (por ejemplo, -05:00 o Z)."
        )
    return valor.astimezone(timezone.utc)


def _convertir_utc_a_bogota(valor: datetime) -> datetime:
    """Convierte un datetime UTC a la zona horaria America/Bogota."""
    if valor.tzinfo is None or valor.utcoffset() is None:
        valor = valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(ZONA_BOGOTA)


def _validar_minutos_entrada(valor: Any) -> Any:
    """Evita coerción silenciosa de booleanos o decimales en minutos a avanzar."""
    if isinstance(valor, bool):
        raise ValueError(_MENSAJE_MINUTOS_ENTEROS)
    if isinstance(valor, float) and (not math.isfinite(valor) or not valor.is_integer()):
        raise ValueError(_MENSAJE_MINUTOS_ENTEROS)
    return valor


FechaHoraBogotaAUTC = Annotated[datetime, AfterValidator(_normalizar_fecha_hora_a_utc)]
MinutosAvanceEnteros = Annotated[int, BeforeValidator(_validar_minutos_entrada)]


class FijarRelojPeticion(BaseModel):
    """DTO de entrada para fijar el reloj de demostración en una fecha y hora específica."""

    model_config = ConfigDict(extra="forbid")

    fecha_hora: FechaHoraBogotaAUTC = Field(
        ...,
        description=(
            "Fecha y hora a fijar en formato ISO-8601 con zona horaria válida "
            "(por ejemplo, -05:00 o Z), normalizada internamente a UTC."
        ),
    )


class AvanzarRelojPeticion(BaseModel):
    """DTO de entrada para avanzar el reloj de demostración una cantidad de minutos."""

    model_config = ConfigDict(extra="forbid")

    minutos: MinutosAvanceEnteros = Field(
        ...,
        gt=0,
        le=_MAX_MINUTOS_AVANCE,
        description="Cantidad entera positiva de minutos a avanzar en el reloj simulado.",
    )


class EstadoRelojRespuesta(BaseModel):
    """DTO de salida con el estado y hora actual del reloj controlable."""

    modo: str = Field(
        default="controlable",
        description="Modo activo del reloj del backend.",
    )
    fijado: bool = Field(
        ...,
        description="Indica si el reloj está fijado en un instante simulado o sigue la hora real.",
    )
    fecha_hora_bogota: datetime = Field(
        ...,
        description="Fecha y hora actual del reloj convertida a America/Bogota.",
    )
    fecha_hora_utc: datetime = Field(
        ...,
        description="Fecha y hora actual del reloj en UTC.",
    )

    @classmethod
    def desde_instante(cls, instante_utc: datetime, fijado: bool) -> "EstadoRelojRespuesta":
        """Construye la respuesta HTTP a partir del instante UTC del reloj."""
        instante_normalizado = (
            instante_utc.replace(tzinfo=timezone.utc)
            if instante_utc.tzinfo is None or instante_utc.utcoffset() is None
            else instante_utc.astimezone(timezone.utc)
        )
        return cls(
            modo="controlable",
            fijado=fijado,
            fecha_hora_bogota=_convertir_utc_a_bogota(instante_normalizado),
            fecha_hora_utc=instante_normalizado,
        )
