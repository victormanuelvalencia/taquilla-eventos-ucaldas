"""Adaptador de entrada HTTP (FastAPI) para recepción de confirmaciones tardías de pago (CU-07)."""

from fastapi import APIRouter, status

from ....core.ports.in_ import ProcesarConfirmacionTardiaPort
from .errores_http import RESPUESTAS_ERROR_HTTP, RutaConMapeoErrores
from .esquemas_pagos import ConfirmacionTardiaPeticion, ConfirmacionTardiaRespuesta


class ReceptorConfirmacionPago:
    """Expone el webhook REST de confirmación tardía sobre `ProcesarConfirmacionTardiaPort`."""

    def __init__(
        self,
        procesar_confirmacion_tardia: ProcesarConfirmacionTardiaPort,
    ) -> None:
        self._procesar_confirmacion_tardia = procesar_confirmacion_tardia
        self.router = self._construir_router()

    def _construir_router(self) -> APIRouter:
        router = APIRouter(
            prefix="/api/pagos",
            tags=["Pagos"],
            route_class=RutaConMapeoErrores,
        )

        router.add_api_route(
            "/confirmacion-tardia",
            self.recibir_confirmacion_tardia,
            methods=["POST"],
            response_model=ConfirmacionTardiaRespuesta,
            status_code=status.HTTP_200_OK,
            summary="Procesar confirmación tardía aprobada de pasarela de pago",
            description=(
                "Procesa de forma atómica e idempotente una confirmación aprobada que llega "
                "cuando la reserva asociada ya superó su plazo de 10 minutos. Confirma y emite "
                "boletas QR si todas las reglas de cupo, inicio, tope y SIA se cumplen, o ejecuta "
                "reembolso automático y notificación al comprador en caso contrario."
            ),
            responses={
                status.HTTP_400_BAD_REQUEST: RESPUESTAS_ERROR_HTTP[status.HTTP_400_BAD_REQUEST],
                status.HTTP_404_NOT_FOUND: RESPUESTAS_ERROR_HTTP[status.HTTP_404_NOT_FOUND],
                status.HTTP_409_CONFLICT: RESPUESTAS_ERROR_HTTP[status.HTTP_409_CONFLICT],
                status.HTTP_422_UNPROCESSABLE_CONTENT: RESPUESTAS_ERROR_HTTP[
                    status.HTTP_422_UNPROCESSABLE_CONTENT
                ],
                status.HTTP_503_SERVICE_UNAVAILABLE: RESPUESTAS_ERROR_HTTP[
                    status.HTTP_503_SERVICE_UNAVAILABLE
                ],
            },
        )
        return router

    def recibir_confirmacion_tardia(
        self,
        peticion: ConfirmacionTardiaPeticion,
    ) -> ConfirmacionTardiaRespuesta:
        """Recibe la notificación de confirmación tardía y delega en el puerto de entrada."""
        resultado = self._procesar_confirmacion_tardia.procesar_confirmacion_tardia(
            peticion.a_comando()
        )
        return ConfirmacionTardiaRespuesta.desde_proyeccion(resultado)


def crear_router_confirmacion_pago(
    procesar_confirmacion_tardia: ProcesarConfirmacionTardiaPort,
) -> APIRouter:
    """Construye el router FastAPI para la recepción de confirmaciones tardías de pago."""
    return ReceptorConfirmacionPago(
        procesar_confirmacion_tardia=procesar_confirmacion_tardia,
    ).router
