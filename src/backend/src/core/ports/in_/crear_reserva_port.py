"""Puerto de entrada del caso de uso CU-04 (Crear reserva temporal de boletas)."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from ...domain import EstadoReserva


@dataclass(frozen=True)
class CrearReservaComando:
    """Comando para crear una reserva temporal de 1 a 4 boletas sin contraseña."""

    evento_id: UUID
    localidad_id: UUID
    cantidad: int
    documento: str
    correo: str
    celular: str


@dataclass(frozen=True)
class ReservaCreada:
    """Proyección pública de la reserva creada (sin exponer aforo total)."""

    id: UUID
    evento_id: UUID
    evento_nombre: str
    localidad_id: UUID
    localidad_nombre: str
    comprador_documento: str
    cantidad: int
    monto_total_cop: Decimal
    aplico_descuento_sia: bool
    porcentaje_descuento_sia: Decimal
    estado: EstadoReserva
    creada_en: datetime
    expira_en: datetime
    advertencia_sia: str | None = None


class CrearReservaPort(Protocol):
    """Puerto de entrada para la creación de reservas temporales de boletas."""

    def crear_reserva(self, comando: CrearReservaComando) -> ReservaCreada:
        """Crea una reserva temporal vigente por 10 minutos respetando aforo y tope por evento."""
        ...
