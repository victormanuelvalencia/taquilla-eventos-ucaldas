"""Implementación del caso de uso CU-01: Registrar y editar evento en borrador."""

from collections.abc import Sequence
from decimal import Decimal
from uuid import UUID, uuid4

from ..domain import (
    EstadoEvento,
    Evento,
    EventoNoEncontradoError,
    EventoNoPerteneceAOrganizadorError,
    Localidad,
    Organizador,
    OrganizadorNoEncontradoError,
    ValidacionDominioError,
)
from ..ports.in_ import (
    ActualizarLocalidadComando,
    AgregarLocalidadComando,
    EditarEventoBorradorComando,
    EliminarLocalidadComando,
    LocalidadEntrada,
    RegistrarEventoComando,
)
from ..ports.out import RepositorioEventos


class RegistrarEvento:
    """Caso de uso para crear, consultar y editar eventos propios en estado borrador."""

    def __init__(self, repositorio_eventos: RepositorioEventos) -> None:
        self._repositorio_eventos = repositorio_eventos

    def listar_organizadores(self) -> list[Organizador]:
        """Retorna los organizadores culturales registrados."""
        return list(self._repositorio_eventos.listar_organizadores())

    def registrar_evento(self, comando: RegistrarEventoComando) -> Evento:
        """Registra un evento nuevo en borrador con sus localidades iniciales."""
        organizador = self._obtener_organizador_existente(comando.organizador_id)
        evento_id = uuid4()
        localidades = self._construir_localidades_iniciales(evento_id, comando.localidades)

        evento = Evento(
            id=evento_id,
            organizador_id=organizador.id,
            nombre=comando.nombre,
            fecha_hora_inicio=comando.fecha_hora_inicio,
            lugar=comando.lugar,
            estado=EstadoEvento.borrador,
            localidades=localidades,
        )
        self._repositorio_eventos.guardar_evento(evento)
        return evento

    def listar_eventos_organizador(self, organizador_id: UUID) -> list[Evento]:
        """Retorna únicamente los eventos pertenecientes al organizador seleccionado."""
        organizador = self._obtener_organizador_existente(organizador_id)
        eventos = self._repositorio_eventos.listar_eventos_por_organizador(organizador.id)
        return [evento for evento in eventos if evento.organizador_id == organizador.id]

    def consultar_evento(self, organizador_id: UUID, evento_id: UUID) -> Evento:
        """Retorna el detalle de un evento validando existencia y pertenencia."""
        return self._obtener_evento_propio(organizador_id, evento_id)

    def editar_evento_borrador(self, comando: EditarEventoBorradorComando) -> Evento:
        """Actualiza los datos generales de un evento propio en estado borrador."""
        evento = self._obtener_evento_propio(comando.organizador_id, comando.evento_id)
        evento.editar_borrador(
            nombre=comando.nombre,
            fecha_hora_inicio=comando.fecha_hora_inicio,
            lugar=comando.lugar,
        )
        self._repositorio_eventos.actualizar_evento(evento)
        return evento

    def agregar_localidad(self, comando: AgregarLocalidadComando) -> Evento:
        """Agrega una localidad nueva a un evento propio en estado borrador."""
        evento = self._obtener_evento_propio(comando.organizador_id, comando.evento_id)
        localidad = self._crear_entidad_localidad(
            localidad_id=uuid4(),
            evento_id=evento.id,
            nombre=comando.nombre,
            aforo=comando.aforo,
            precio_cop=comando.precio_cop,
        )
        evento.agregar_localidad(localidad)
        self._repositorio_eventos.actualizar_evento(evento)
        return evento

    def actualizar_localidad(self, comando: ActualizarLocalidadComando) -> Evento:
        """Actualiza una localidad existente de un evento propio en estado borrador."""
        evento = self._obtener_evento_propio(comando.organizador_id, comando.evento_id)
        localidad = self._crear_entidad_localidad(
            localidad_id=comando.localidad_id,
            evento_id=evento.id,
            nombre=comando.nombre,
            aforo=comando.aforo,
            precio_cop=comando.precio_cop,
        )
        evento.actualizar_localidad(localidad)
        self._repositorio_eventos.actualizar_evento(evento)
        return evento

    def eliminar_localidad(self, comando: EliminarLocalidadComando) -> Evento:
        """Elimina una localidad existente de un evento propio en estado borrador."""
        evento = self._obtener_evento_propio(comando.organizador_id, comando.evento_id)
        evento.eliminar_localidad(comando.localidad_id)
        self._repositorio_eventos.actualizar_evento(evento)
        return evento

    def _obtener_organizador_existente(self, organizador_id: UUID) -> Organizador:
        if not isinstance(organizador_id, UUID):
            raise ValidacionDominioError("El identificador del organizador debe ser un UUID válido.")
        organizador = self._repositorio_eventos.obtener_organizador(organizador_id)
        if organizador is None:
            raise OrganizadorNoEncontradoError(
                "El organizador seleccionado no se encuentra registrado."
            )
        return organizador

    def _obtener_evento_propio(self, organizador_id: UUID, evento_id: UUID) -> Evento:
        organizador = self._obtener_organizador_existente(organizador_id)
        if not isinstance(evento_id, UUID):
            raise ValidacionDominioError("El identificador del evento debe ser un UUID válido.")
        evento = self._repositorio_eventos.obtener_evento(evento_id)
        if evento is None:
            raise EventoNoEncontradoError("El evento solicitado no existe.")
        if evento.organizador_id != organizador.id:
            raise EventoNoPerteneceAOrganizadorError(
                "El evento no pertenece al organizador seleccionado."
            )
        return evento

    def _construir_localidades_iniciales(
        self,
        evento_id: UUID,
        localidades_entrada: Sequence[LocalidadEntrada],
    ) -> list[Localidad]:
        if not isinstance(localidades_entrada, (list, tuple)):
            raise ValidacionDominioError("Las localidades del evento deben ser una lista válida.")

        localidades: list[Localidad] = []
        for item in localidades_entrada:
            if not isinstance(item, LocalidadEntrada):
                raise ValidacionDominioError("Cada localidad inicial debe tener datos válidos.")
            localidades.append(
                self._crear_entidad_localidad(
                    localidad_id=uuid4(),
                    evento_id=evento_id,
                    nombre=item.nombre,
                    aforo=item.aforo,
                    precio_cop=item.precio_cop,
                )
            )
        return localidades

    def _crear_entidad_localidad(
        self,
        localidad_id: UUID,
        evento_id: UUID,
        nombre: str,
        aforo: int,
        precio_cop: Decimal,
    ) -> Localidad:
        return Localidad(
            id=localidad_id,
            evento_id=evento_id,
            nombre=nombre,
            aforo=aforo,
            precio_cop=precio_cop,
        )
