"""Puerto de entrada del caso de uso CU-01 (Registrar y editar evento en borrador)."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from ...domain import Evento, Organizador


@dataclass(frozen=True)
class LocalidadEntrada:
    """Datos de entrada para crear una localidad al registrar un evento."""

    nombre: str
    aforo: int
    precio_cop: Decimal


@dataclass(frozen=True)
class RegistrarEventoComando:
    """Comando para registrar un evento nuevo en estado borrador."""

    organizador_id: UUID
    nombre: str
    fecha_hora_inicio: datetime
    lugar: str
    localidades: Sequence[LocalidadEntrada] = ()


@dataclass(frozen=True)
class EditarEventoBorradorComando:
    """Comando para actualizar los datos generales de un evento propio en borrador."""

    organizador_id: UUID
    evento_id: UUID
    nombre: str
    fecha_hora_inicio: datetime
    lugar: str


@dataclass(frozen=True)
class AgregarLocalidadComando:
    """Comando para agregar una localidad nueva a un evento propio en borrador."""

    organizador_id: UUID
    evento_id: UUID
    nombre: str
    aforo: int
    precio_cop: Decimal


@dataclass(frozen=True)
class ActualizarLocalidadComando:
    """Comando para actualizar una localidad existente de un evento propio en borrador."""

    organizador_id: UUID
    evento_id: UUID
    localidad_id: UUID
    nombre: str
    aforo: int
    precio_cop: Decimal


@dataclass(frozen=True)
class EliminarLocalidadComando:
    """Comando para eliminar una localidad existente de un evento propio en borrador."""

    organizador_id: UUID
    evento_id: UUID
    localidad_id: UUID


class RegistrarEventoPort(Protocol):
    """Puerto de entrada para la gestión de eventos en borrador por el organizador."""

    def listar_organizadores(self) -> list[Organizador]:
        """Retorna los organizadores culturales registrados."""
        ...

    def registrar_evento(self, comando: RegistrarEventoComando) -> Evento:
        """Registra un evento nuevo en estado borrador con sus localidades iniciales."""
        ...

    def listar_eventos_organizador(self, organizador_id: UUID) -> list[Evento]:
        """Retorna únicamente los eventos pertenecientes al organizador seleccionado."""
        ...

    def consultar_evento(self, organizador_id: UUID, evento_id: UUID) -> Evento:
        """Retorna el detalle completo de un evento perteneciente al organizador."""
        ...

    def editar_evento_borrador(self, comando: EditarEventoBorradorComando) -> Evento:
        """Actualiza los datos generales de un evento propio en estado borrador."""
        ...

    def agregar_localidad(self, comando: AgregarLocalidadComando) -> Evento:
        """Agrega una localidad nueva a un evento propio en estado borrador."""
        ...

    def actualizar_localidad(self, comando: ActualizarLocalidadComando) -> Evento:
        """Actualiza una localidad existente de un evento propio en estado borrador."""
        ...

    def eliminar_localidad(self, comando: EliminarLocalidadComando) -> Evento:
        """Elimina una localidad existente de un evento propio en estado borrador."""
        ...
