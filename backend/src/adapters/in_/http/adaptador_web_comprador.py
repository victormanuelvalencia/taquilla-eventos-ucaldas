"""Adaptador de entrada HTTP (FastAPI) para el módulo Comprador (CU-03)."""

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path, Query, status

from ....core.ports.in_ import ConsultarCarteleraPort
from .errores_http import RESPUESTAS_ERROR_HTTP, RutaConMapeoErrores
from .esquemas_comprador import (
    EventoCarteleraRespuesta,
    convertir_fecha_bogota_a_rango_utc,
)

BusquedaCarteleraQuery = Annotated[
    str | None,
    Query(
        description="Texto opcional para filtrar eventos por nombre sin distinguir mayúsculas ni minúsculas.",
    ),
]
FechaCarteleraQuery = Annotated[
    date | None,
    Query(
        description="Fecha calendario opcional en zona horaria America/Bogota (formato YYYY-MM-DD).",
    ),
]
EventoIdRuta = Annotated[UUID, Path(description="Identificador UUID del evento en cartelera.")]


class AdaptadorWebComprador:
    """Expone los endpoints REST/OpenAPI públicos del módulo Comprador sobre ConsultarCarteleraPort."""

    def __init__(self, consultar_cartelera: ConsultarCarteleraPort) -> None:
        self._consultar_cartelera = consultar_cartelera
        self.router = self._construir_router()

    def _construir_router(self) -> APIRouter:
        router = APIRouter(
            prefix="/api/comprador",
            tags=["Comprador"],
            route_class=RutaConMapeoErrores,
        )

        router.add_api_route(
            "/cartelera",
            self.listar_cartelera,
            methods=["GET"],
            response_model=list[EventoCarteleraRespuesta],
            status_code=status.HTTP_200_OK,
            summary="Consultar cartelera pública de eventos disponibles",
            responses={
                status.HTTP_400_BAD_REQUEST: RESPUESTAS_ERROR_HTTP[status.HTTP_400_BAD_REQUEST],
                status.HTTP_422_UNPROCESSABLE_CONTENT: RESPUESTAS_ERROR_HTTP[
                    status.HTTP_422_UNPROCESSABLE_CONTENT
                ],
            },
        )
        router.add_api_route(
            "/cartelera/{evento_id}",
            self.consultar_evento_cartelera,
            methods=["GET"],
            response_model=EventoCarteleraRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Consultar detalle público y disponibilidad de un evento",
            responses={
                status.HTTP_400_BAD_REQUEST: RESPUESTAS_ERROR_HTTP[status.HTTP_400_BAD_REQUEST],
                status.HTTP_404_NOT_FOUND: RESPUESTAS_ERROR_HTTP[status.HTTP_404_NOT_FOUND],
                status.HTTP_422_UNPROCESSABLE_CONTENT: RESPUESTAS_ERROR_HTTP[
                    status.HTTP_422_UNPROCESSABLE_CONTENT
                ],
            },
        )
        return router

    def listar_cartelera(
        self,
        busqueda: BusquedaCarteleraQuery = None,
        fecha: FechaCarteleraQuery = None,
    ) -> list[EventoCarteleraRespuesta]:
        """Lista los eventos publicados no iniciados en orden cronológico con sus cupos disponibles."""
        inicio_utc: datetime | None = None
        fin_utc: datetime | None = None
        if fecha is not None:
            inicio_utc, fin_utc = convertir_fecha_bogota_a_rango_utc(fecha)

        eventos = self._consultar_cartelera.listar_cartelera(
            texto_busqueda=busqueda,
            fecha_inicio_utc=inicio_utc,
            fecha_fin_utc=fin_utc,
        )
        return [EventoCarteleraRespuesta.desde_proyeccion(evento) for evento in eventos]

    def consultar_evento_cartelera(self, evento_id: EventoIdRuta) -> EventoCarteleraRespuesta:
        """Retorna el detalle público y disponibilidad de un evento vigente en cartelera."""
        evento = self._consultar_cartelera.consultar_evento(evento_id)
        return EventoCarteleraRespuesta.desde_proyeccion(evento)


def crear_router_comprador(consultar_cartelera: ConsultarCarteleraPort) -> APIRouter:
    """Construye y retorna el APIRouter FastAPI para el módulo Comprador."""
    return AdaptadorWebComprador(consultar_cartelera=consultar_cartelera).router
