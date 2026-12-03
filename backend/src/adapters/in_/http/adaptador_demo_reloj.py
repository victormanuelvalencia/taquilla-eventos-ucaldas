"""Adaptador de entrada HTTP (FastAPI) para controlar el reloj en modo demostración (ADR-003)."""

from collections.abc import Callable

from fastapi import APIRouter, status

from .control_tiempo_demo import ControlTiempoDemo
from .errores_http import RESPUESTAS_ERROR_HTTP, RutaConMapeoErrores
from .esquemas_demo_reloj import (
    AvanzarRelojPeticion,
    EstadoRelojRespuesta,
    FijarRelojPeticion,
)


class AdaptadorDemoReloj:
    """Expone /api/demo/reloj únicamente cuando RELOJ_MODO=controlable."""

    def __init__(
        self,
        control_tiempo: ControlTiempoDemo,
        al_cambiar_tiempo: Callable[[], object] | None = None,
    ) -> None:
        self._control_tiempo = control_tiempo
        self._al_cambiar_tiempo = al_cambiar_tiempo
        self.router = self._construir_router()

    def _construir_router(self) -> APIRouter:
        router = APIRouter(
            prefix="/api/demo/reloj",
            tags=["Demo Reloj"],
            route_class=RutaConMapeoErrores,
        )

        router.add_api_route(
            "",
            self.consultar_estado,
            methods=["GET"],
            response_model=EstadoRelojRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Consultar fecha y hora actual del reloj de demostración",
        )
        router.add_api_route(
            "",
            self.fijar_reloj,
            methods=["PUT"],
            response_model=EstadoRelojRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Fijar el reloj de demostración en una fecha y hora específica",
            responses={
                status.HTTP_422_UNPROCESSABLE_CONTENT: RESPUESTAS_ERROR_HTTP[
                    status.HTTP_422_UNPROCESSABLE_CONTENT
                ],
            },
        )
        router.add_api_route(
            "/avanzar",
            self.avanzar_reloj,
            methods=["POST"],
            response_model=EstadoRelojRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Avanzar el reloj de demostración una cantidad positiva de minutos",
            responses={
                status.HTTP_422_UNPROCESSABLE_CONTENT: RESPUESTAS_ERROR_HTTP[
                    status.HTTP_422_UNPROCESSABLE_CONTENT
                ],
            },
        )
        router.add_api_route(
            "/restablecer",
            self.restablecer_reloj,
            methods=["POST"],
            response_model=EstadoRelojRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Restablecer el reloj de demostración a la hora real del sistema",
        )
        return router

    def consultar_estado(self) -> EstadoRelojRespuesta:
        """Retorna el instante actual y si el reloj se encuentra fijado en tiempo simulado."""
        instante_utc = self._control_tiempo.ahora()
        return EstadoRelojRespuesta.desde_instante(
            instante_utc=instante_utc,
            fijado=self._control_tiempo.esta_fijado,
        )

    def fijar_reloj(self, peticion: FijarRelojPeticion) -> EstadoRelojRespuesta:
        """Fija el reloj simulado en la fecha y hora indicada."""
        instante_utc = self._control_tiempo.fijar(peticion.fecha_hora)
        self._notificar_cambio_tiempo()
        return EstadoRelojRespuesta.desde_instante(
            instante_utc=instante_utc,
            fijado=self._control_tiempo.esta_fijado,
        )

    def avanzar_reloj(self, peticion: AvanzarRelojPeticion) -> EstadoRelojRespuesta:
        """Avanza el reloj simulado la cantidad de minutos indicada."""
        instante_utc = self._control_tiempo.avanzar_minutos(peticion.minutos)
        self._notificar_cambio_tiempo()
        return EstadoRelojRespuesta.desde_instante(
            instante_utc=instante_utc,
            fijado=self._control_tiempo.esta_fijado,
        )

    def restablecer_reloj(self) -> EstadoRelojRespuesta:
        """Restablece el reloj simulado al tiempo real del sistema en UTC."""
        instante_utc = self._control_tiempo.restablecer()
        self._notificar_cambio_tiempo()
        return EstadoRelojRespuesta.desde_instante(
            instante_utc=instante_utc,
            fijado=self._control_tiempo.esta_fijado,
        )

    def _notificar_cambio_tiempo(self) -> None:
        if self._al_cambiar_tiempo is not None:
            self._al_cambiar_tiempo()


def crear_router_demo_reloj(
    control_tiempo: ControlTiempoDemo,
    al_cambiar_tiempo: Callable[[], object] | None = None,
) -> APIRouter:
    """Construye y retorna el APIRouter FastAPI para controlar el reloj de demostración."""
    return AdaptadorDemoReloj(
        control_tiempo=control_tiempo,
        al_cambiar_tiempo=al_cambiar_tiempo,
    ).router
