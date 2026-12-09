"""Puerto de salida para la persistencia y consulta de compradores y reservas."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from ...domain import Comprador, Reserva


class RepositorioReservas(Protocol):
    """Puerto de salida para consultar y persistir compradores y reservas temporales."""

    def contar_cupos_vigentes_por_localidad(
        self,
        evento_ids: list[UUID],
        ahora: datetime,
    ) -> dict[UUID, int]:
        """Retorna la suma de cupos en reservas vigentes (expira_en > ahora) por localidad."""
        ...

    def obtener_comprador_para_actualizacion(self, documento: str) -> Comprador | None:
        """Obtiene y bloquea el registro del comprador por documento en la transacción activa."""
        ...

    def registrar_comprador(self, comprador: Comprador) -> Comprador:
        """Registra un comprador nuevo si no existe y retorna el registro persistido y bloqueado."""
        ...

    def contar_cupos_vigentes_localidad(self, localidad_id: UUID, ahora: datetime) -> int:
        """Retorna la suma de cupos en reservas vigentes (expira_en > ahora) de una localidad."""
        ...

    def contar_cupos_vigentes_comprador_evento(
        self,
        evento_id: UUID,
        documento: str,
        ahora: datetime,
    ) -> int:
        """Retorna la suma de boletas en reservas vigentes del comprador para un evento."""
        ...

    def existe_reserva_con_descuento_sia_activa_o_confirmada(
        self,
        evento_id: UUID,
        documento: str,
        ahora: datetime,
    ) -> bool:
        """Indica si existe una reserva vigente (expira_en > ahora) o confirmada con descuento SIA."""
        ...

    def guardar_reserva(self, reserva: Reserva) -> None:
        """Persiste una nueva reserva dentro de la transacción activa."""
        ...


class RepositorioReservasPago(Protocol):
    """Sub-protocolo segregado para bloquear y actualizar reservas durante el pago (CU-06)."""

    def obtener_reserva_para_actualizacion(
        self,
        reserva_id: UUID,
    ) -> tuple[Reserva, Comprador] | None:
        """Obtiene y bloquea pesimistamente la reserva y su comprador en la transacción activa."""
        ...

    def actualizar_reserva(self, reserva: Reserva) -> None:
        """Persiste los cambios de estado de una reserva dentro de la transacción activa."""
        ...


class RepositorioReservasCancelacion(Protocol):
    """Sub-protocolo segregado para anular reservas activas al cancelar un evento (CU-10)."""

    def anular_reservas_activas_evento(
        self,
        evento_id: UUID,
    ) -> list[tuple[Reserva, Comprador]]:
        """Bloquea y anula reservas 'vigente' y 'confirmada' del evento junto con sus compradores."""
        ...
        

class RepositorioReservasExpiracion(RepositorioReservas, Protocol):
    """Extensión de RepositorioReservas para expirar reservas vencidas (CU-09, ADR-002, ADR-005)."""

    def expirar_reservas_vencidas(self, ahora: datetime) -> int:
        """Marca como vencidas las reservas vigentes con expira_en <= ahora y retorna el conteo."""
        ...
