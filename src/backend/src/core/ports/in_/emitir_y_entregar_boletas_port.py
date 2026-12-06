"""Puerto de entrada del caso de uso CU-08 (Emitir y entregar boletas con código QR)."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from ...domain import Comprador, ErrorDominio, Pago, Reserva


@dataclass(frozen=True)
class BoletaEmitida:
    """Proyección pública de una boleta emitida con su código único e imagen QR."""

    id: UUID
    codigo: str
    evento_id: UUID
    localidad_id: UUID
    reserva_id: UUID
    pago_id: UUID | None
    comprador_documento: str
    precio_pagado_cop: Decimal
    tiene_descuento_sia: bool
    codigo_qr_contenido: str
    codigo_qr_imagen_base64: str
    codigo_qr_formato: str
    emitida_en: datetime


class EmisionBoletasParcialError(ErrorDominio):
    """Error controlado post-commit cuando la entrega falla tras persistir boletas (DT-03)."""

    def __init__(
        self,
        mensaje: str,
        boletas_emitidas: list[BoletaEmitida] | tuple[BoletaEmitida, ...] = (),
    ) -> None:
        mensaje_limpio = mensaje.strip() or (
            "La compra fue confirmada, pero ocurrió un inconveniente al emitir o entregar "
            "las boletas."
        )
        super().__init__(mensaje_limpio)
        self.boletas_emitidas: tuple[BoletaEmitida, ...] = tuple(boletas_emitidas)


class EmitirYEntregarBoletasPort(Protocol):
    """Puerto de entrada para emitir y entregar boletas con código QR tras confirmar una compra."""

    def emitir_y_entregar(
        self,
        reserva: Reserva,
        pago: Pago | None,
        comprador: Comprador,
    ) -> list[BoletaEmitida]:
        """Emite y entrega boletas con QR; puede lanzar EmisionBoletasParcialError tras persistirlas."""
        ...
