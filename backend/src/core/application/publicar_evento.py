"""Implementación del caso de uso CU-02: Publicar evento en cartelera."""

from typing import TYPE_CHECKING
from uuid import UUID

from ..domain import (
    Evento,
    EventoNoEncontradoError,
    EventoNoPerteneceAOrganizadorError,
    Organizador,
    OrganizadorNoEncontradoError,
    ValidacionDominioError,
)
from ..ports.in_ import PublicarEventoComando
from ..ports.out import RepositorioEventos

if TYPE_CHECKING:
    from ..ports.in_ import PublicarEventoPort


class PublicarEvento:
    """Caso de uso para publicar en cartelera un evento propio en estado borrador."""

    def __init__(self, repositorio_eventos: RepositorioEventos) -> None:
        self._repositorio_eventos = repositorio_eventos

    def publicar_evento(self, comando: PublicarEventoComando) -> Evento:
        """Valida pertenencia y publica el evento en cartelera sin consultar el puerto Reloj."""
        entrada: object = comando
        if not isinstance(entrada, PublicarEventoComando):
            raise ValidacionDominioError("El comando para publicar el evento no es válido.")

        evento = self._obtener_evento_propio(comando.organizador_id, comando.evento_id)
        evento.publicar()
        self._repositorio_eventos.actualizar_evento(evento)
        return evento

    def _obtener_organizador_existente(self, organizador_id: UUID) -> Organizador:
        identificador: object = organizador_id
        if not isinstance(identificador, UUID):
            raise ValidacionDominioError("El identificador del organizador debe ser un UUID válido.")
        organizador = self._repositorio_eventos.obtener_organizador(organizador_id)
        if organizador is None:
            raise OrganizadorNoEncontradoError(
                "El organizador seleccionado no se encuentra registrado."
            )
        return organizador

    def _obtener_evento_propio(self, organizador_id: UUID, evento_id: UUID) -> Evento:
        organizador = self._obtener_organizador_existente(organizador_id)
        identificador_evento: object = evento_id
        if not isinstance(identificador_evento, UUID):
            raise ValidacionDominioError("El identificador del evento debe ser un UUID válido.")
        evento = self._repositorio_eventos.obtener_evento(evento_id)
        if evento is None:
            raise EventoNoEncontradoError("El evento solicitado no existe.")
        if evento.organizador_id != organizador.id:
            raise EventoNoPerteneceAOrganizadorError(
                "El evento no pertenece al organizador seleccionado."
            )
        return evento


if TYPE_CHECKING:

    def _verificar_puerto(caso_uso: PublicarEvento) -> PublicarEventoPort:
        return caso_uso
