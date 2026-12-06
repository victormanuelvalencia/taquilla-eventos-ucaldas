"""Puerto de salida agnóstico para notificaciones del servicio de mensajería (ADR-004)."""

from typing import Protocol

from ...domain import Boleta, Comprador, ErrorDominio, Evento, Localidad, Pago


class ServicioMensajeriaError(ErrorDominio):
    """Error técnico ante falla de entrega o indisponibilidad del servicio de mensajería."""

    def __init__(
        self,
        mensaje: str = "No fue posible entregar la notificación por el servicio de mensajería.",
    ) -> None:
        super().__init__(mensaje)


class ServicioMensajeria(Protocol):
    """Puerto de salida para enviar boletas y notificaciones al comprador por el proveedor configurado."""

    def enviar_boletas(
        self,
        comprador: Comprador,
        evento: Evento,
        localidad: Localidad,
        boletas: list[Boleta],
    ) -> None:
        """Envía al comprador las boletas individuales emitidas con su código único e imagen QR."""
        ...

    def notificar_reembolso(
        self,
        comprador: Comprador,
        evento: Evento,
        pago: Pago,
        motivo: str,
    ) -> None:
        """Notifica al comprador la ejecución de un reembolso automático y el motivo del rechazo tardío."""
        ...

    def notificar_cancelacion_evento(
        self,
        comprador: Comprador,
        evento: Evento,
        motivo: str,
        pago_reembolsado: Pago | None = None,
    ) -> None:
        """Notifica al comprador la cancelación del evento y, si aplica, el reembolso asociado."""
        ...


__all__ = [
    "ServicioMensajeria",
    "ServicioMensajeriaError",
]
