"""Mapeo de excepciones de dominio y errores de validación hacia respuestas HTTP JSON."""

from collections.abc import Callable, Coroutine
from typing import Any, Final

from fastapi import FastAPI, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel

from ....core.domain import (
    CantidadReservaInvalidaError,
    ConflictoDominioError,
    CupoInsuficienteError,
    DatosCompradorInvalidosError,
    ErrorCompensacionReembolso,
    ErrorDominio,
    EventoCanceladoError,
    EventoNoDisponibleEnCarteleraError,
    EventoNoDisponibleParaReservaError,
    EventoNoEditableError,
    EventoNoEncontradoError,
    EventoNoPerteneceAOrganizadorError,
    EventoNoPublicableError,
    EventoSinLocalidadesError,
    EventoYaCanceladoError,
    InconsistenciaContactoCompradorError,
    LimiteBoletasCompradorError,
    LocalidadNoEncontradaError,
    LocalidadNoPerteneceAEventoError,
    NombreLocalidadDuplicadoError,
    OrganizadorNoEncontradoError,
    PagoNoEncontradoError,
    PagoPendienteEnCursoError,
    PagoReembolsadoError,
    PagosCerradosEventoError,
    PagoYaAprobadoError,
    PasarelaPagoError,
    RecursoNoEncontradoError,
    ReservaAnuladaError,
    ReservaNoEncontradaError,
    ReservaVencidaError,
    ReservaYaConfirmadaError,
    TransicionEstadoPagoInvalidaError,
    TransicionEstadoReservaInvalidaError,
    ValidacionDominioError,
    VentasCerradasEventoError,
)


class DetalleCampoErrorHTTP(BaseModel):
    """Detalle puntual de un campo que falló la validación HTTP."""

    campo: str
    mensaje: str


class ErrorHTTP(BaseModel):
    """Estructura estándar de respuesta de error HTTP del adaptador web."""

    codigo: str
    detail: str
    errores: list[DetalleCampoErrorHTTP] | None = None


_MAPEO_ERRORES_DOMINIO: Final[dict[type[ErrorDominio], tuple[int, str]]] = {
    EventoNoPerteneceAOrganizadorError: (
        status.HTTP_403_FORBIDDEN,
        "evento_no_pertenece_a_organizador",
    ),
    OrganizadorNoEncontradoError: (
        status.HTTP_404_NOT_FOUND,
        "organizador_no_encontrado",
    ),
    EventoNoEncontradoError: (
        status.HTTP_404_NOT_FOUND,
        "evento_no_encontrado",
    ),
    EventoNoDisponibleEnCarteleraError: (
        status.HTTP_404_NOT_FOUND,
        "evento_no_disponible_en_cartelera",
    ),
    EventoNoDisponibleParaReservaError: (
        status.HTTP_404_NOT_FOUND,
        "evento_no_disponible_para_reserva",
    ),
    LocalidadNoPerteneceAEventoError: (
        status.HTTP_404_NOT_FOUND,
        "localidad_no_pertenece_a_evento",
    ),
    LocalidadNoEncontradaError: (
        status.HTTP_404_NOT_FOUND,
        "localidad_no_encontrada",
    ),
    ReservaNoEncontradaError: (
        status.HTTP_404_NOT_FOUND,
        "reserva_no_encontrada",
    ),
    PagoNoEncontradoError: (
        status.HTTP_404_NOT_FOUND,
        "pago_no_encontrado",
    ),
    RecursoNoEncontradoError: (
        status.HTTP_404_NOT_FOUND,
        "recurso_no_encontrado",
    ),
    InconsistenciaContactoCompradorError: (
        status.HTTP_409_CONFLICT,
        "inconsistencia_contacto_comprador",
    ),
    PagosCerradosEventoError: (
        status.HTTP_409_CONFLICT,
        "pagos_cerrados_evento",
    ),
    VentasCerradasEventoError: (
        status.HTTP_409_CONFLICT,
        "ventas_cerradas_evento",
    ),
    EventoCanceladoError: (
        status.HTTP_409_CONFLICT,
        "evento_cancelado",
    ),
    EventoYaCanceladoError: (
        status.HTTP_409_CONFLICT,
        "evento_ya_cancelado",
    ),
    ReservaVencidaError: (
        status.HTTP_409_CONFLICT,
        "reserva_vencida",
    ),
    ReservaAnuladaError: (
        status.HTTP_409_CONFLICT,
        "reserva_anulada",
    ),
    ReservaYaConfirmadaError: (
        status.HTTP_409_CONFLICT,
        "reserva_ya_confirmada",
    ),
    PagoPendienteEnCursoError: (
        status.HTTP_409_CONFLICT,
        "pago_pendiente_en_curso",
    ),
    PagoYaAprobadoError: (
        status.HTTP_409_CONFLICT,
        "pago_ya_aprobado",
    ),
    PagoReembolsadoError: (
        status.HTTP_409_CONFLICT,
        "pago_reembolsado",
    ),
    TransicionEstadoPagoInvalidaError: (
        status.HTTP_409_CONFLICT,
        "transicion_estado_pago_invalida",
    ),
    CupoInsuficienteError: (
        status.HTTP_409_CONFLICT,
        "cupo_insuficiente",
    ),
    LimiteBoletasCompradorError: (
        status.HTTP_409_CONFLICT,
        "limite_boletas_comprador",
    ),
    TransicionEstadoReservaInvalidaError: (
        status.HTTP_409_CONFLICT,
        "transicion_estado_reserva_invalida",
    ),
    NombreLocalidadDuplicadoError: (
        status.HTTP_409_CONFLICT,
        "nombre_localidad_duplicado",
    ),
    EventoNoEditableError: (
        status.HTTP_409_CONFLICT,
        "evento_no_editable",
    ),
    EventoNoPublicableError: (
        status.HTTP_409_CONFLICT,
        "evento_no_publicable",
    ),
    ConflictoDominioError: (
        status.HTTP_409_CONFLICT,
        "conflicto_dominio",
    ),
    PasarelaPagoError: (
        status.HTTP_502_BAD_GATEWAY,
        "pasarela_pago_error",
    ),
    ErrorCompensacionReembolso: (
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "error_compensacion_reembolso",
    ),
    DatosCompradorInvalidosError: (
        status.HTTP_400_BAD_REQUEST,
        "datos_comprador_invalidos",
    ),
    CantidadReservaInvalidaError: (
        status.HTTP_400_BAD_REQUEST,
        "cantidad_reserva_invalida",
    ),
    EventoSinLocalidadesError: (
        status.HTTP_400_BAD_REQUEST,
        "evento_sin_localidades",
    ),
    ValidacionDominioError: (
        status.HTTP_400_BAD_REQUEST,
        "validacion_dominio",
    ),
    ErrorDominio: (
        status.HTTP_400_BAD_REQUEST,
        "error_dominio",
    ),
}

RESPUESTAS_ERROR_HTTP: Final[dict[int | str, dict[str, Any]]] = {
    status.HTTP_400_BAD_REQUEST: {
        "model": ErrorHTTP,
        "description": "Error de validación de invariantes o requisitos de publicación en el dominio.",
    },
    status.HTTP_403_FORBIDDEN: {
        "model": ErrorHTTP,
        "description": "El evento solicitado no pertenece al organizador seleccionado.",
    },
    status.HTTP_404_NOT_FOUND: {
        "model": ErrorHTTP,
        "description": "Organizador, evento o localidad solicitada no existe o no está disponible.",
    },
    status.HTTP_409_CONFLICT: {
        "model": ErrorHTTP,
        "description": (
            "Conflicto de estado o regla de negocio (cupo insuficiente, tope de 4 boletas, "
            "ventas cerradas, inconsistencia de contacto, evento no editable o duplicidad)."
        ),
    },
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "model": ErrorHTTP,
        "description": "Error de formato o estructura en los datos de entrada HTTP.",
    },
    status.HTTP_502_BAD_GATEWAY: {
        "model": ErrorHTTP,
        "description": (
            "Falla técnica o tiempo de espera agotado al comunicarse con la pasarela de pago."
        ),
    },
    status.HTTP_503_SERVICE_UNAVAILABLE: {
        "model": ErrorHTTP,
        "description": (
            "Falla técnica al ejecutar el reembolso automático en la pasarela de pago; "
            "el intento fue registrado en bitácora de compensación."
        ),
    },
}


def mapear_error_dominio(exc: ErrorDominio) -> tuple[int, ErrorHTTP]:
    """Traduce una excepción de dominio al código HTTP y cuerpo ErrorHTTP correspondiente."""
    codigo_estado = status.HTTP_400_BAD_REQUEST
    codigo_error = "error_dominio"

    for clase in type(exc).__mro__:
        if issubclass(clase, ErrorDominio) and clase in _MAPEO_ERRORES_DOMINIO:
            codigo_estado, codigo_error = _MAPEO_ERRORES_DOMINIO[clase]
            break

    mensaje = str(exc).strip() or "No fue posible procesar la operación solicitada."
    return codigo_estado, ErrorHTTP(codigo=codigo_error, detail=mensaje)


def construir_respuesta_error_dominio(exc: ErrorDominio) -> JSONResponse:
    """Construye la respuesta JSONResponse a partir de una excepción del dominio."""
    codigo_estado, carga = mapear_error_dominio(exc)
    return JSONResponse(status_code=codigo_estado, content=carga.model_dump(exclude_none=True))


def _formatear_ruta_campo(loc: tuple[Any, ...]) -> str:
    partes = [str(elemento) for elemento in loc if elemento != "body"]
    return ".".join(partes) if partes else "solicitud"


def _traducir_mensaje_validacion(error: dict[str, Any], campo: str) -> str:
    tipo = str(error.get("type", ""))
    mensaje = str(error.get("msg", "Entrada inválida."))
    if mensaje.startswith("Value error, "):
        return mensaje.removeprefix("Value error, ").strip()

    if tipo == "missing":
        return f"El campo o encabezado '{campo}' es obligatorio."
    if tipo == "uuid_parsing":
        return f"El campo '{campo}' debe ser un UUID válido."
    if tipo.startswith("datetime_"):
        return f"El campo '{campo}' debe ser una fecha y hora ISO-8601 válida."
    if tipo.startswith("date_"):
        return f"El campo '{campo}' debe ser una fecha válida con formato YYYY-MM-DD."
    if tipo in {"int_parsing", "int_from_float", "int_type"}:
        return f"El campo '{campo}' debe ser un número entero válido."
    if tipo == "string_type":
        return f"El campo '{campo}' debe ser una cadena de texto."
    if tipo == "extra_forbidden":
        return f"El campo '{campo}' no está permitido."
    if tipo == "json_invalid":
        return "El cuerpo de la solicitud no contiene JSON válido."
    return mensaje


def construir_respuesta_error_validacion(exc: RequestValidationError) -> JSONResponse:
    """Construye una respuesta HTTP 422 legible en español para errores de entrada Pydantic."""
    detalles: list[DetalleCampoErrorHTTP] = []
    for error in exc.errors():
        if not isinstance(error, dict):
            continue
        loc = tuple(error.get("loc", ()))
        campo = _formatear_ruta_campo(loc)
        mensaje = _traducir_mensaje_validacion(error, campo)
        detalles.append(DetalleCampoErrorHTTP(campo=campo, mensaje=mensaje))

    resumen = (
        "; ".join(item.mensaje for item in detalles)
        if detalles
        else "Los datos enviados no son válidos."
    )
    carga = ErrorHTTP(
        codigo="validacion_entrada",
        detail=resumen,
        errores=detalles or None,
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=carga.model_dump(exclude_none=True),
    )


class RutaConMapeoErrores(APIRoute):
    """APIRoute que asegura el mapeo uniforme de ErrorDominio y RequestValidationError."""

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        manejador_original = super().get_route_handler()

        async def manejador_con_errores(request: Request) -> Response:
            try:
                return await manejador_original(request)
            except ErrorDominio as exc:
                return construir_respuesta_error_dominio(exc)
            except RequestValidationError as exc:
                return construir_respuesta_error_validacion(exc)

        return manejador_con_errores


def registrar_manejadores_error(app: FastAPI) -> None:
    """Registra manejadores globales en FastAPI para excepciones de dominio y validación HTTP."""

    async def manejar_error_dominio(_request: Request, exc: Exception) -> JSONResponse:
        if isinstance(exc, ErrorDominio):
            return construir_respuesta_error_dominio(exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"codigo": "error_interno", "detail": "Error interno inesperado."},
        )

    async def manejar_error_validacion(_request: Request, exc: Exception) -> JSONResponse:
        if isinstance(exc, RequestValidationError):
            return construir_respuesta_error_validacion(exc)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"codigo": "validacion_entrada", "detail": "Los datos enviados no son válidos."},
        )

    app.add_exception_handler(ErrorDominio, manejar_error_dominio)
    app.add_exception_handler(RequestValidationError, manejar_error_validacion)
