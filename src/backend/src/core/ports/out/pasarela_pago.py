"""Puerto de salida agnóstico para pasarelas de pago intercambiables (ADR-004)."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from ...domain import EstadoPago, PasarelaPagoError


@dataclass(frozen=True)
class SolicitudCobro:
    """Datos puros de dominio requeridos para iniciar un cobro ante la pasarela configurada."""

    reserva_id: UUID
    monto_cop: Decimal
    comprador_documento: str
    comprador_correo: str
    descripcion: str


@dataclass(frozen=True)
class ResultadoPago:
    """Resultado normalizado reportado por la pasarela ante un cobro, consulta o reembolso."""

    estado: EstadoPago
    proveedor_pasarela: str
    referencia_externa: str
    detalle: str | None = None


class PasarelaPago(Protocol):
    """Puerto de salida para operar cobros, consultas de estado y reembolsos con proveedores externos."""

    def nombre_proveedor(self) -> str:
        """Retorna el identificador estable del proveedor de pasarela activo."""
        ...

    def iniciar_pago(self, solicitud: SolicitudCobro) -> ResultadoPago:
        """Solicita el cobro por el monto exacto de la reserva ante el proveedor configurado."""
        ...

    def consultar_estado(self, referencia_externa: str) -> ResultadoPago:
        """Consulta el estado actual de una transacción previamente registrada en la pasarela."""
        ...

    def solicitar_reembolso(
        self,
        referencia_externa: str,
        monto_cop: Decimal,
        clave_idempotencia: str,
    ) -> ResultadoPago:
        """Solicita el reembolso idempotente de una transacción ante el proveedor correspondiente."""
        ...


class RegistroPasarelasPago(Protocol):
    """Puerto de salida para resolver la pasarela original por proveedor registrado (ADR-004)."""

    def obtener_pasarela(self, proveedor_pasarela: str) -> PasarelaPago:
        """Retorna la pasarela correspondiente al identificador del proveedor o lanza PasarelaPagoError."""
        ...


__all__ = [
    "PasarelaPago",
    "PasarelaPagoError",
    "RegistroPasarelasPago",
    "ResultadoPago",
    "SolicitudCobro",
]
