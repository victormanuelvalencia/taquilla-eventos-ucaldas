"""Puerto de salida agnóstico para notificaciones del servicio de mensajería (ADR-004)."""

from typing import Protocol

from ...domain import Comprador, ErrorDominio, Evento, Pago


class ServicioMensajeriaError(ErrorDominio):
    """Error técnico ante falla de entrega o indisponibilidad del servicio de mensajería."""

    def __init__(
        self,
        mensaje: str = "No fue posible entregar la notificación por el servicio de mensajería.",
    ) -> None:
        super().__init__(mensaje)


class ServicioMensajeria(Protocol):
    """Puerto de salida para enviar notificaciones al comprador por el proveedor configurado."""

    def notificar_reembolso(
        self,
        comprador: Comprador,
        evento: Evento,
        pago: Pago,
        motivo: str,
    ) -> None:
        """Notifica al comprador la ejecución de un reembolso automático y el motivo del rechazo tardío."""
        ...


__all__ = [
    "ServicioMensajeria",
    "ServicioMensajeriaError",
]
