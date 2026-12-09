"""Puertos de entrada (casos de uso) del núcleo hexagonal."""

from .cancelar_evento_port import (
    CancelarEventoComando,
    CancelarEventoPort,
    ResultadoCancelacionEvento,
)
from .consultar_cartelera_port import (
    ConsultarCarteleraPort,
    EventoCartelera,
    LocalidadDisponibilidad,
)
from .consultar_descuento_sia_port import (
    ConsultarDescuentoSIAComando,
    ConsultarDescuentoSIAPort,
    ResultadoDescuentoSIA,
)
from .crear_reserva_port import (
    CrearReservaComando,
    CrearReservaPort,
    ReservaCreada,
)
from .emitir_y_entregar_boletas_port import (
    BoletaEmitida,
    EmisionBoletasParcialError,
    EmitirYEntregarBoletasPort,
)
from .liberar_reservas_cerrar_ventas_port import (
    LiberarReservasYCerrarVentasPort,
    ResultadoExpiracionReservas,
)
from .procesar_confirmacion_tardia_port import (
    AccionConfirmacionTardia,
    ConfirmacionTardiaComando,
    ProcesarConfirmacionTardiaPort,
    ResultadoConfirmacionTardia,
)
from .procesar_pago_port import (
    ProcesarPagoComando,
    ProcesarPagoPort,
    ResultadoProcesoPago,
)
from .publicar_evento_port import (
    PublicarEventoComando,
    PublicarEventoPort,
)
from .registrar_evento_port import (
    ActualizarLocalidadComando,
    AgregarLocalidadComando,
    EditarEventoBorradorComando,
    EliminarLocalidadComando,
    LocalidadEntrada,
    RegistrarEventoComando,
    RegistrarEventoPort,
)

__all__ = [
    "AccionConfirmacionTardia",
    "ActualizarLocalidadComando",
    "AgregarLocalidadComando",
    "BoletaEmitida",
    "CancelarEventoComando",
    "CancelarEventoPort",
    "ConfirmacionTardiaComando",
    "ConsultarCarteleraPort",
    "ConsultarDescuentoSIAComando",
    "ConsultarDescuentoSIAPort",
    "CrearReservaComando",
    "CrearReservaPort",
    "EditarEventoBorradorComando",
    "EliminarLocalidadComando",
    "EmisionBoletasParcialError",
    "EmitirYEntregarBoletasPort",
    "EventoCartelera",
    "LiberarReservasYCerrarVentasPort",
    "LocalidadDisponibilidad",
    "LocalidadEntrada",
    "ProcesarConfirmacionTardiaPort",
    "ProcesarPagoComando",
    "ProcesarPagoPort",
    "PublicarEventoComando",
    "PublicarEventoPort",
    "RegistrarEventoComando",
    "RegistrarEventoPort",
    "ReservaCreada",
    "ResultadoCancelacionEvento",
    "ResultadoConfirmacionTardia",
    "ResultadoDescuentoSIA",
    "ResultadoExpiracionReservas",
    "ResultadoProcesoPago",
]
