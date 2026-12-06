"""Adaptador de entrada HTTP (FastAPI) para el módulo Comprador (CU-03 a CU-06)."""

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path, Query, status

from ....core.ports.in_ import ConsultarCarteleraPort, CrearReservaPort, ProcesarPagoPort
from .errores_http import RESPUESTAS_ERROR_HTTP, RutaConMapeoErrores
from .esquemas_comprador import (
    CrearReservaPeticion,
    EventoCarteleraRespuesta,
    ReservaCreadaRespuesta,
    ResultadoProcesoPagoRespuesta,
    construir_comando_procesar_pago,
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
ReservaIdRuta = Annotated[UUID, Path(description="Identificador UUID de la reserva temporal.")]


class AdaptadorWebComprador:
    """Expone los endpoints REST/OpenAPI públicos del módulo Comprador sobre sus puertos de entrada."""

    def __init__(
        self,
        consultar_cartelera: ConsultarCarteleraPort,
        crear_reserva: CrearReservaPort,
        procesar_pago: ProcesarPagoPort,
    ) -> None:
        self._consultar_cartelera = consultar_cartelera
        self._crear_reserva = crear_reserva
        self._procesar_pago = procesar_pago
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
        router.add_api_route(
            "/reservas",
            self.crear_reserva,
            methods=["POST"],
            response_model=ReservaCreadaRespuesta,
            status_code=status.HTTP_201_CREATED,
            summary="Crear reserva temporal de boletas sin contraseña",
            description=(
                "Crea una reserva temporal vigente por 10 minutos sin requerir cuenta ni contraseña. "
                "Consulta automáticamente el SIA para aplicar el descuento institucional en 1 boleta "
                "cuando corresponda y expone `aplico_descuento_sia`, `porcentaje_descuento_sia`, "
                "`monto_total_cop` y `advertencia_sia` en caso de indisponibilidad del SIA."
            ),
            responses={
                status.HTTP_400_BAD_REQUEST: RESPUESTAS_ERROR_HTTP[status.HTTP_400_BAD_REQUEST],
                status.HTTP_404_NOT_FOUND: RESPUESTAS_ERROR_HTTP[status.HTTP_404_NOT_FOUND],
                status.HTTP_409_CONFLICT: RESPUESTAS_ERROR_HTTP[status.HTTP_409_CONFLICT],
                status.HTTP_422_UNPROCESSABLE_CONTENT: RESPUESTAS_ERROR_HTTP[
                    status.HTTP_422_UNPROCESSABLE_CONTENT
                ],
            },
        )
        router.add_api_route(
            "/reservas/{reserva_id}/pagos",
            self.procesar_pago,
            methods=["POST"],
            response_model=ResultadoProcesoPagoRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Procesar o reintentar pago de una reserva (o confirmar reserva de 0 COP)",
            description=(
                "Procesa el pago de una reserva vigente, reintenta tras pagos rechazados o "
                "confirma directamente una reserva gratuita de 0 COP sin invocar la pasarela. "
                "Bloquea nuevos intentos si existe un pago pendiente o aprobado."
            ),
            responses={
                status.HTTP_400_BAD_REQUEST: RESPUESTAS_ERROR_HTTP[status.HTTP_400_BAD_REQUEST],
                status.HTTP_404_NOT_FOUND: RESPUESTAS_ERROR_HTTP[status.HTTP_404_NOT_FOUND],
                status.HTTP_409_CONFLICT: RESPUESTAS_ERROR_HTTP[status.HTTP_409_CONFLICT],
                status.HTTP_422_UNPROCESSABLE_CONTENT: RESPUESTAS_ERROR_HTTP[
                    status.HTTP_422_UNPROCESSABLE_CONTENT
                ],
                status.HTTP_502_BAD_GATEWAY: RESPUESTAS_ERROR_HTTP[status.HTTP_502_BAD_GATEWAY],
            },
        )
        router.add_api_route(
            "/reservas/{reserva_id}/pagos/consultar",
            self.consultar_estado_pago,
            methods=["POST"],
            response_model=ResultadoProcesoPagoRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Consultar y actualizar el estado de un pago pendiente",
            description=(
                "Consulta en la pasarela configurada el estado de un pago pendiente mientras la "
                "reserva continúe vigente y el evento no haya iniciado."
            ),
            responses={
                status.HTTP_400_BAD_REQUEST: RESPUESTAS_ERROR_HTTP[status.HTTP_400_BAD_REQUEST],
                status.HTTP_404_NOT_FOUND: RESPUESTAS_ERROR_HTTP[status.HTTP_404_NOT_FOUND],
                status.HTTP_409_CONFLICT: RESPUESTAS_ERROR_HTTP[status.HTTP_409_CONFLICT],
                status.HTTP_422_UNPROCESSABLE_CONTENT: RESPUESTAS_ERROR_HTTP[
                    status.HTTP_422_UNPROCESSABLE_CONTENT
                ],
                status.HTTP_502_BAD_GATEWAY: RESPUESTAS_ERROR_HTTP[status.HTTP_502_BAD_GATEWAY],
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

    def crear_reserva(self, peticion: CrearReservaPeticion) -> ReservaCreadaRespuesta:
        """Crea una reserva temporal vigente por 10 minutos exponiendo el detalle y advertencia SIA."""
        reserva = self._crear_reserva.crear_reserva(peticion.a_comando())
        return ReservaCreadaRespuesta.desde_proyeccion(reserva)

    def procesar_pago(self, reserva_id: ReservaIdRuta) -> ResultadoProcesoPagoRespuesta:
        """Procesa o reintenta el pago de una reserva vigente (o confirma una de 0 COP)."""
        resultado = self._procesar_pago.procesar_pago(construir_comando_procesar_pago(reserva_id))
        return ResultadoProcesoPagoRespuesta.desde_proyeccion(resultado)

    def consultar_estado_pago(self, reserva_id: ReservaIdRuta) -> ResultadoProcesoPagoRespuesta:
        """Consulta y refresca el estado de un pago pendiente mientras la reserva siga vigente."""
        resultado = self._procesar_pago.consultar_estado_pago(reserva_id)
        return ResultadoProcesoPagoRespuesta.desde_proyeccion(resultado)


def crear_router_comprador(
    consultar_cartelera: ConsultarCarteleraPort,
    crear_reserva: CrearReservaPort,
    procesar_pago: ProcesarPagoPort,
) -> APIRouter:
    """Construye y retorna el APIRouter FastAPI para el módulo Comprador."""
    return AdaptadorWebComprador(
        consultar_cartelera=consultar_cartelera,
        crear_reserva=crear_reserva,
        procesar_pago=procesar_pago,
    ).router
