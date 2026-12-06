"""Puerto de entrada del caso de uso CU-07 (Procesar confirmación tardía de pago)."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol

from ...domain import EstadoPago, EstadoReserva
from .emitir_y_entregar_boletas_port import BoletaEmitida


class AccionConfirmacionTardia(StrEnum):
    """Acción resultante al procesar una notificación de confirmación tardía."""

    confirmada = "confirmada"
    reembolsada = "reembolsada"
    idempotente = "idempotente"


@dataclass(frozen=True)
class ConfirmacionTardiaComando:
    """Comando puro de negocio para procesar una confirmación tardía aprobada de pasarela."""

    proveedor_pasarela: str
    referencia_externa: str


@dataclass(frozen=True)
class ResultadoConfirmacionTardia:
    """Resultado de procesar una confirmación tardía (confirmación, reembolso o idempotencia)."""

    accion: AccionConfirmacionTardia
    pago_estado: EstadoPago
    reserva_estado: EstadoReserva
    motivo: str | None = None
    boletas_emitidas: list[BoletaEmitida] = field(default_factory=list)
    advertencia: str | None = None


class ProcesarConfirmacionTardiaPort(Protocol):
    """Puerto de entrada para procesar de forma atómica e idempotente confirmaciones tardías."""

    def procesar_confirmacion_tardia(
        self,
        comando: ConfirmacionTardiaComando,
    ) -> ResultadoConfirmacionTardia:
        """Revalida cupo, horario, tope y beneficio SIA para confirmar y emitir o reembolsar."""
        ...
