"""Adaptador de entrada HTTP (FastAPI) para el módulo Organizador (CU-01, CU-02, CU-10)."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Path, status

from ....core.ports.in_ import (
    ActualizarLocalidadComando,
    AgregarLocalidadComando,
    CancelarEventoPort,
    EliminarLocalidadComando,
    PublicarEventoPort,
    RegistrarEventoPort,
)
from .errores_http import RESPUESTAS_ERROR_HTTP, RutaConMapeoErrores
from .esquemas_organizador import (
    EditarEventoBorradorPeticion,
    EventoCanceladoRespuesta,
    EventoRespuesta,
    LocalidadPeticion,
    OrganizadorRespuesta,
    RegistrarEventoPeticion,
    construir_comando_cancelar_evento,
    construir_comando_publicar_evento,
)

OrganizadorSeleccionado = Annotated[
    UUID,
    Header(
        alias="X-Organizador-Id",
        description="Identificador UUID del organizador cultural seleccionado.",
    ),
]
EventoIdRuta = Annotated[UUID, Path(description="Identificador UUID del evento.")]
LocalidadIdRuta = Annotated[UUID, Path(description="Identificador UUID de la localidad.")]


class AdaptadorWebOrganizador:
    """Expone los endpoints REST/OpenAPI del módulo Organizador sobre sus puertos de entrada."""

    def __init__(
        self,
        registrar_evento: RegistrarEventoPort,
        publicar_evento: PublicarEventoPort,
        cancelar_evento: CancelarEventoPort,
    ) -> None:
        self._registrar_evento = registrar_evento
        self._publicar_evento = publicar_evento
        self._cancelar_evento = cancelar_evento
        self.router = self._construir_router()

    def _construir_router(self) -> APIRouter:
        router = APIRouter(
            prefix="/api/organizador",
            tags=["Organizador"],
            route_class=RutaConMapeoErrores,
        )

        router.add_api_route(
            "/organizadores",
            self.listar_organizadores,
            methods=["GET"],
            response_model=list[OrganizadorRespuesta],
            status_code=status.HTTP_200_OK,
            summary="Listar organizadores registrados",
            responses={
                status.HTTP_400_BAD_REQUEST: RESPUESTAS_ERROR_HTTP[status.HTTP_400_BAD_REQUEST],
            },
        )
        router.add_api_route(
            "/eventos",
            self.registrar_evento,
            methods=["POST"],
            response_model=EventoRespuesta,
            status_code=status.HTTP_201_CREATED,
            summary="Registrar evento en borrador",
            responses=RESPUESTAS_ERROR_HTTP,
        )
        router.add_api_route(
            "/eventos",
            self.listar_eventos_propios,
            methods=["GET"],
            response_model=list[EventoRespuesta],
            status_code=status.HTTP_200_OK,
            summary="Listar eventos del organizador seleccionado",
            responses=RESPUESTAS_ERROR_HTTP,
        )
        router.add_api_route(
            "/eventos/{evento_id}",
            self.consultar_evento_propio,
            methods=["GET"],
            response_model=EventoRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Consultar detalle de un evento propio",
            responses=RESPUESTAS_ERROR_HTTP,
        )
        router.add_api_route(
            "/eventos/{evento_id}",
            self.editar_evento_borrador,
            methods=["PUT"],
            response_model=EventoRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Editar datos generales de un evento en borrador",
            responses=RESPUESTAS_ERROR_HTTP,
        )
        router.add_api_route(
            "/eventos/{evento_id}/publicar",
            self.publicar_evento,
            methods=["POST"],
            response_model=EventoRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Publicar en cartelera un evento en borrador",
            responses=RESPUESTAS_ERROR_HTTP,
        )
        router.add_api_route(
            "/eventos/{evento_id}/cancelar",
            self.cancelar_evento,
            methods=["POST"],
            response_model=EventoCanceladoRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Cancelar un evento en borrador o publicado",
            responses=RESPUESTAS_ERROR_HTTP,
        )
        router.add_api_route(
            "/eventos/{evento_id}/localidades",
            self.agregar_localidad,
            methods=["POST"],
            response_model=EventoRespuesta,
            status_code=status.HTTP_201_CREATED,
            summary="Agregar localidad a un evento en borrador",
            responses=RESPUESTAS_ERROR_HTTP,
        )
        router.add_api_route(
            "/eventos/{evento_id}/localidades/{localidad_id}",
            self.actualizar_localidad,
            methods=["PUT"],
            response_model=EventoRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Actualizar una localidad de un evento en borrador",
            responses=RESPUESTAS_ERROR_HTTP,
        )
        router.add_api_route(
            "/eventos/{evento_id}/localidades/{localidad_id}",
            self.eliminar_localidad,
            methods=["DELETE"],
            response_model=EventoRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Eliminar una localidad de un evento en borrador",
            responses=RESPUESTAS_ERROR_HTTP,
        )
        return router

    def listar_organizadores(self) -> list[OrganizadorRespuesta]:
        """Retorna la lista de organizadores culturales registrados."""
        organizadores = self._registrar_evento.listar_organizadores()
        return [OrganizadorRespuesta.desde_entidad(org) for org in organizadores]

    def registrar_evento(
        self,
        organizador_id: OrganizadorSeleccionado,
        peticion: RegistrarEventoPeticion,
    ) -> EventoRespuesta:
        """Registra un evento nuevo en estado borrador para el organizador seleccionado."""
        evento = self._registrar_evento.registrar_evento(peticion.a_comando(organizador_id))
        return EventoRespuesta.desde_entidad(evento)

    def listar_eventos_propios(
        self,
        organizador_id: OrganizadorSeleccionado,
    ) -> list[EventoRespuesta]:
        """Lista únicamente los eventos pertenecientes al organizador seleccionado."""
        eventos = self._registrar_evento.listar_eventos_organizador(organizador_id)
        return [EventoRespuesta.desde_entidad(evento) for evento in eventos]

    def consultar_evento_propio(
        self,
        evento_id: EventoIdRuta,
        organizador_id: OrganizadorSeleccionado,
    ) -> EventoRespuesta:
        """Retorna el detalle de un evento propio con sus localidades."""
        evento = self._registrar_evento.consultar_evento(organizador_id, evento_id)
        return EventoRespuesta.desde_entidad(evento)

    def editar_evento_borrador(
        self,
        evento_id: EventoIdRuta,
        organizador_id: OrganizadorSeleccionado,
        peticion: EditarEventoBorradorPeticion,
    ) -> EventoRespuesta:
        """Actualiza los datos generales de un evento propio en estado borrador."""
        evento = self._registrar_evento.editar_evento_borrador(
            peticion.a_comando(organizador_id=organizador_id, evento_id=evento_id)
        )
        return EventoRespuesta.desde_entidad(evento)

    def agregar_localidad(
        self,
        evento_id: EventoIdRuta,
        organizador_id: OrganizadorSeleccionado,
        peticion: LocalidadPeticion,
    ) -> EventoRespuesta:
        """Agrega una nueva localidad a un evento propio en estado borrador."""
        evento = self._registrar_evento.agregar_localidad(
            AgregarLocalidadComando(
                organizador_id=organizador_id,
                evento_id=evento_id,
                nombre=peticion.nombre,
                aforo=peticion.aforo,
                precio_cop=peticion.precio_cop,
            )
        )
        return EventoRespuesta.desde_entidad(evento)

    def actualizar_localidad(
        self,
        evento_id: EventoIdRuta,
        localidad_id: LocalidadIdRuta,
        organizador_id: OrganizadorSeleccionado,
        peticion: LocalidadPeticion,
    ) -> EventoRespuesta:
        """Actualiza una localidad existente de un evento propio en estado borrador."""
        evento = self._registrar_evento.actualizar_localidad(
            ActualizarLocalidadComando(
                organizador_id=organizador_id,
                evento_id=evento_id,
                localidad_id=localidad_id,
                nombre=peticion.nombre,
                aforo=peticion.aforo,
                precio_cop=peticion.precio_cop,
            )
        )
        return EventoRespuesta.desde_entidad(evento)

    def eliminar_localidad(
        self,
        evento_id: EventoIdRuta,
        localidad_id: LocalidadIdRuta,
        organizador_id: OrganizadorSeleccionado,
    ) -> EventoRespuesta:
        """Elimina una localidad existente de un evento propio en estado borrador."""
        evento = self._registrar_evento.eliminar_localidad(
            EliminarLocalidadComando(
                organizador_id=organizador_id,
                evento_id=evento_id,
                localidad_id=localidad_id,
            )
        )
        return EventoRespuesta.desde_entidad(evento)

    def publicar_evento(
        self,
        evento_id: EventoIdRuta,
        organizador_id: OrganizadorSeleccionado,
    ) -> EventoRespuesta:
        """Publica en cartelera un evento propio en estado borrador."""
        evento = self._publicar_evento.publicar_evento(
            construir_comando_publicar_evento(
                organizador_id=organizador_id,
                evento_id=evento_id,
            )
        )
        return EventoRespuesta.desde_entidad(evento)

    def cancelar_evento(
        self,
        evento_id: EventoIdRuta,
        organizador_id: OrganizadorSeleccionado,
    ) -> EventoCanceladoRespuesta:
        """Cancela un evento propio y retorna el resumen de anulaciones, reembolsos y avisos."""
        resultado = self._cancelar_evento.cancelar_evento(
            construir_comando_cancelar_evento(
                organizador_id=organizador_id,
                evento_id=evento_id,
            )
        )
        return EventoCanceladoRespuesta.desde_resultado(resultado)


def crear_router_organizador(
    registrar_evento: RegistrarEventoPort,
    publicar_evento: PublicarEventoPort,
    cancelar_evento: CancelarEventoPort,
) -> APIRouter:
    """Construye y retorna el APIRouter FastAPI para el módulo Organizador."""
    return AdaptadorWebOrganizador(
        registrar_evento=registrar_evento,
        publicar_evento=publicar_evento,
        cancelar_evento=cancelar_evento,
    ).router
