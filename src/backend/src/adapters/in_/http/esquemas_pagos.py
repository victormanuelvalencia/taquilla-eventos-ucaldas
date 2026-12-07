"""Esquemas Pydantic (DTOs) para confirmaciones tardías y webhooks de pago (CU-07)."""

from pydantic import BaseModel, ConfigDict, Field

from ....core.domain import EstadoPago, EstadoReserva
from ....core.ports.in_ import (
    AccionConfirmacionTardia,
    ConfirmacionTardiaComando,
    ResultadoConfirmacionTardia,
)
from .esquemas_comprador import BoletaEmitidaRespuesta


class ConfirmacionTardiaPeticion(BaseModel):
    """DTO de entrada del webhook para procesar una confirmación tardía aprobada (CU-07)."""

    model_config = ConfigDict(extra="forbid")

    proveedor_pasarela: str = Field(
        ...,
        min_length=1,
        description="Identificador del proveedor de pasarela que originó el cobro (ej. simulada_a).",
    )
    referencia_externa: str = Field(
        ...,
        min_length=1,
        description="Referencia externa única asignada por la pasarela de pago.",
    )

    def a_comando(self) -> ConfirmacionTardiaComando:
        """Transforma la petición HTTP en el comando puro de negocio para CU-07."""
        return ConfirmacionTardiaComando(
            proveedor_pasarela=self.proveedor_pasarela,
            referencia_externa=self.referencia_externa,
        )


class ConfirmacionTardiaRespuesta(BaseModel):
    """DTO de salida con el resultado atómico e idempotente de la confirmación tardía (CU-07)."""

    accion: AccionConfirmacionTardia
    pago_estado: EstadoPago
    reserva_estado: EstadoReserva
    motivo: str | None = None
    boletas_emitidas: list[BoletaEmitidaRespuesta] = Field(default_factory=list)
    advertencia: str | None = None

    @classmethod
    def desde_proyeccion(
        cls,
        resultado: ResultadoConfirmacionTardia,
    ) -> "ConfirmacionTardiaRespuesta":
        """Construye la respuesta HTTP a partir de `ResultadoConfirmacionTardia`."""
        return cls(
            accion=resultado.accion,
            pago_estado=resultado.pago_estado,
            reserva_estado=resultado.reserva_estado,
            motivo=resultado.motivo,
            boletas_emitidas=[
                BoletaEmitidaRespuesta.desde_proyeccion(boleta)
                for boleta in resultado.boletas_emitidas
            ],
            advertencia=resultado.advertencia,
        )
