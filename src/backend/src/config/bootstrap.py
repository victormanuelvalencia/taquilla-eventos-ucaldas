"""Composition Root del backend: lee variables de entorno e inyecta adaptadores al núcleo."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..adapters.in_.http import (
    crear_router_confirmacion_pago,
    crear_router_organizador,
    registrar_manejadores_error,
)
from ..adapters.in_.http.adaptador_demo_reloj import crear_router_demo_reloj
from ..adapters.in_.http.adaptador_web_comprador import crear_router_comprador
from ..adapters.in_.http.control_tiempo_demo import ControlTiempoDemo
from ..adapters.in_.scheduler import (
    INTERVALO_EXPIRACION_SEGUNDOS_DEFECTO,
    PlanificadorExpiracion,
)
from ..adapters.out.clock import RelojControlable, RelojSistema
from ..adapters.out.messaging import (
    PROVEEDOR_MENSAJERIA_ARCHIVO,
    PROVEEDOR_MENSAJERIA_CONSOLA,
    RUTA_ARCHIVO_MENSAJERIA_DEFECTO,
    MensajeriaArchivo,
    MensajeriaConsola,
)
from ..adapters.out.payments import (
    PROVEEDOR_PASARELA_A,
    PROVEEDOR_PASARELA_B,
    PasarelaSimuladaA,
    PasarelaSimuladaB,
)
from ..adapters.out.persistence import (
    ConexionPostgres,
    GestorTransaccionesPostgres,
    RegistroBitacoraCompensacionPostgres,
    RepositorioEventosPostgres,
    RepositorioPagosPostgres,
)
from ..adapters.out.persistence.repositorio_boletas_postgres import RepositorioBoletasPostgres
from ..adapters.out.persistence.repositorio_reservas_postgres import RepositorioReservasPostgres
from ..adapters.out.qr import GeneradorCodigoCSPRNG, GeneradorQRLibreria
from ..adapters.out.sia import SIASimulado
from ..core.application import (
    CancelarEvento,
    ConsultarCartelera,
    ConsultarDescuentoSIA,
    CrearReserva,
    EmitirYEntregarBoletas,
    LiberarReservasYCerrarVentas,
    ProcesarConfirmacionTardia,
    ProcesarPago,
    PublicarEvento,
    RegistrarEvento,
)
from ..core.domain import PasarelaPagoError
from ..core.ports.in_ import EmitirYEntregarBoletasPort
from ..core.ports.out import (
    GeneradorCodigoSeguro,
    GeneradorQR,
    PasarelaPago,
    RegistroPasarelasPago,
    Reloj,
    ServicioMensajeria,
    ServicioSIA,
)

_RAIZ_REPOSITORIO = Path(__file__).resolve().parents[4]
_HOST_DEFECTO = "0.0.0.0"
_PUERTO_DEFECTO = 8000
_RELOJ_MODO_DEFECTO = "sistema"
_MODOS_RELOJ_VALIDOS: tuple[str, ...] = ("sistema", "controlable")
_SIA_PROVEEDOR_DEFECTO = "simulado"
_PROVEEDORES_SIA_VALIDOS: tuple[str, ...] = ("simulado",)
_PASARELA_PAGO_DEFECTO = PROVEEDOR_PASARELA_A
_PROVEEDORES_PASARELA_VALIDOS: tuple[str, ...] = (PROVEEDOR_PASARELA_A, PROVEEDOR_PASARELA_B)
_MENSAJERIA_PROVEEDOR_DEFECTO = PROVEEDOR_MENSAJERIA_CONSOLA
_PROVEEDORES_MENSAJERIA_VALIDOS: tuple[str, ...] = (
    PROVEEDOR_MENSAJERIA_CONSOLA,
    PROVEEDOR_MENSAJERIA_ARCHIVO,
)
_VALORES_BOOL_VERDADERO: frozenset[str] = frozenset({"1", "true", "si", "sí", "yes", "on"})
_VALORES_BOOL_FALSO: frozenset[str] = frozenset({"0", "false", "no", "off", ""})
_ORIGENES_CORS_DEFECTO: tuple[str, ...] = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


def _limpiar_valor_env(valor_crudo: str) -> str:
    valor = valor_crudo.strip()
    if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in {'"', "'"}:
        return valor[1:-1]
    return valor


def _parsear_linea_env(linea: str) -> tuple[str, str] | None:
    contenido = linea.strip()
    if not contenido or contenido.startswith("#"):
        return None
    if contenido.startswith("export "):
        contenido = contenido.removeprefix("export ").strip()
    if "=" not in contenido:
        return None
    clave, valor_crudo = contenido.split("=", maxsplit=1)
    clave_limpia = clave.strip()
    if not clave_limpia:
        return None
    return clave_limpia, _limpiar_valor_env(valor_crudo)


def cargar_variables_entorno(ruta_env: Path | None = None) -> None:
    """Carga variables desde .env sin sobrescribir las ya definidas en el entorno."""
    candidatos: list[Path]
    if ruta_env is not None:
        candidatos = [ruta_env]
    else:
        ruta_explicita = os.environ.get("ENV_FILE", "").strip()
        if ruta_explicita:
            candidatos = [Path(ruta_explicita)]
        else:
            candidatos = [Path.cwd() / ".env", _RAIZ_REPOSITORIO / ".env"]

    rutas_vistas: set[Path] = set()
    for candidato in candidatos:
        ruta_resuelta = candidato.resolve()
        if ruta_resuelta in rutas_vistas or not ruta_resuelta.is_file():
            continue
        rutas_vistas.add(ruta_resuelta)
        for linea in ruta_resuelta.read_text(encoding="utf-8").splitlines():
            par = _parsear_linea_env(linea)
            if par is not None:
                clave, valor = par
                os.environ.setdefault(clave, valor)


def _leer_puerto_entorno() -> int:
    valor_crudo = os.environ.get("BACKEND_PORT", str(_PUERTO_DEFECTO)).strip()
    if not valor_crudo:
        return _PUERTO_DEFECTO
    try:
        puerto = int(valor_crudo)
    except ValueError as exc:
        raise ValueError("La variable de entorno BACKEND_PORT debe ser un número entero.") from exc
    if puerto < 1 or puerto > 65535:
        raise ValueError("La variable de entorno BACKEND_PORT debe estar entre 1 y 65535.")
    return puerto


def _leer_origenes_cors() -> tuple[str, ...]:
    valor_crudo = os.environ.get("CORS_ORIGINS")
    if valor_crudo is None:
        return _ORIGENES_CORS_DEFECTO
    origenes = tuple(origen.strip() for origen in valor_crudo.split(",") if origen.strip())
    return origenes


def _validar_reloj_modo(modo: str) -> str:
    modo_limpio = modo.strip().lower()
    if not modo_limpio:
        return _RELOJ_MODO_DEFECTO
    if modo_limpio not in _MODOS_RELOJ_VALIDOS:
        raise ValueError("La variable de entorno RELOJ_MODO debe ser 'sistema' o 'controlable'.")
    return modo_limpio


def _leer_reloj_modo() -> str:
    valor_crudo = os.environ.get("RELOJ_MODO", _RELOJ_MODO_DEFECTO)
    return _validar_reloj_modo(valor_crudo)


def _validar_expiracion_intervalo_segundos(intervalo: int) -> int:
    candidato: object = intervalo
    if isinstance(candidato, bool) or not isinstance(candidato, int) or candidato < 1:
        raise ValueError(
            "La variable de entorno EXPIRACION_INTERVALO_SEGUNDOS debe ser un entero mayor o igual a 1."
        )
    return intervalo


def _leer_expiracion_intervalo_segundos() -> int:
    valor_crudo = os.environ.get(
        "EXPIRACION_INTERVALO_SEGUNDOS",
        str(INTERVALO_EXPIRACION_SEGUNDOS_DEFECTO),
    ).strip()
    if not valor_crudo:
        return INTERVALO_EXPIRACION_SEGUNDOS_DEFECTO
    try:
        intervalo = int(valor_crudo)
    except ValueError as exc:
        raise ValueError(
            "La variable de entorno EXPIRACION_INTERVALO_SEGUNDOS debe ser un número entero."
        ) from exc
    return _validar_expiracion_intervalo_segundos(intervalo)


def _validar_sia_proveedor(proveedor: str) -> str:
    proveedor_limpio = proveedor.strip().lower()
    if not proveedor_limpio:
        return _SIA_PROVEEDOR_DEFECTO
    if proveedor_limpio not in _PROVEEDORES_SIA_VALIDOS:
        raise ValueError("La variable de entorno SIA_PROVEEDOR debe ser 'simulado'.")
    return proveedor_limpio


def _leer_sia_proveedor() -> str:
    valor_crudo = os.environ.get("SIA_PROVEEDOR", _SIA_PROVEEDOR_DEFECTO)
    return _validar_sia_proveedor(valor_crudo)


def _parsear_booleano_entorno(valor: str, nombre_variable: str, defecto: bool = False) -> bool:
    normalizado = valor.strip().lower()
    if not normalizado:
        return defecto
    if normalizado in _VALORES_BOOL_VERDADERO:
        return True
    if normalizado in _VALORES_BOOL_FALSO:
        return False
    raise ValueError(f"La variable de entorno {nombre_variable} debe ser 'true' o 'false'.")


def _leer_sia_simular_falla() -> bool:
    valor_crudo = os.environ.get("SIA_SIMULAR_FALLA", "false")
    return _parsear_booleano_entorno(valor_crudo, "SIA_SIMULAR_FALLA", defecto=False)


def _construir_servicio_sia(config: "ConfiguracionAplicacion") -> ServicioSIA:
    proveedor = _validar_sia_proveedor(config.sia_proveedor)
    candidato_falla: object = config.sia_simular_falla
    if not isinstance(candidato_falla, bool):
        raise ValueError("La configuración sia_simular_falla debe ser un valor booleano.")
    if proveedor == "simulado":
        return SIASimulado(simular_falla=config.sia_simular_falla)
    raise ValueError(f"Proveedor SIA no soportado: '{proveedor}'.")


def _validar_pasarela_pago(proveedor: str) -> str:
    proveedor_limpio = proveedor.strip().lower()
    if not proveedor_limpio:
        return _PASARELA_PAGO_DEFECTO
    if proveedor_limpio not in _PROVEEDORES_PASARELA_VALIDOS:
        raise ValueError(
            "La variable de entorno PASARELA_PAGO debe ser 'simulada_a' o 'simulada_b'."
        )
    return proveedor_limpio


def _leer_pasarela_pago() -> str:
    valor_crudo = os.environ.get("PASARELA_PAGO", _PASARELA_PAGO_DEFECTO)
    return _validar_pasarela_pago(valor_crudo)


def _validar_mensajeria_proveedor(proveedor: str) -> str:
    proveedor_limpio = proveedor.strip().lower()
    if not proveedor_limpio:
        return _MENSAJERIA_PROVEEDOR_DEFECTO
    if proveedor_limpio not in _PROVEEDORES_MENSAJERIA_VALIDOS:
        raise ValueError(
            "La variable de entorno MENSAJERIA_PROVEEDOR debe ser 'consola' o 'archivo'."
        )
    return proveedor_limpio


def _leer_mensajeria_proveedor() -> str:
    valor_crudo = os.environ.get("MENSAJERIA_PROVEEDOR", _MENSAJERIA_PROVEEDOR_DEFECTO)
    return _validar_mensajeria_proveedor(valor_crudo)


def _validar_mensajeria_archivo_ruta(ruta: Path | str) -> str:
    candidato: object = ruta
    if isinstance(candidato, Path):
        texto = str(candidato).strip()
        return texto or RUTA_ARCHIVO_MENSAJERIA_DEFECTO
    if isinstance(candidato, str):
        texto = candidato.strip()
        return texto or RUTA_ARCHIVO_MENSAJERIA_DEFECTO
    raise ValueError(
        "La configuración mensajeria_archivo_ruta debe ser una cadena o instancia de Path."
    )


def _leer_mensajeria_archivo_ruta() -> str:
    valor_crudo = os.environ.get("MENSAJERIA_ARCHIVO_RUTA", RUTA_ARCHIVO_MENSAJERIA_DEFECTO)
    return _validar_mensajeria_archivo_ruta(valor_crudo)


def _leer_mensajeria_simular_falla() -> bool:
    valor_crudo = os.environ.get("MENSAJERIA_SIMULAR_FALLA", "false")
    return _parsear_booleano_entorno(valor_crudo, "MENSAJERIA_SIMULAR_FALLA", defecto=False)


def _resolver_ruta_archivo_mensajeria(ruta_configurada: Path | str) -> Path:
    texto_ruta = _validar_mensajeria_archivo_ruta(ruta_configurada)
    ruta = Path(texto_ruta).expanduser()
    if not ruta.is_absolute():
        return (_RAIZ_REPOSITORIO / ruta).resolve()
    return ruta


def _construir_servicio_mensajeria(config: "ConfiguracionAplicacion") -> ServicioMensajeria:
    proveedor = _validar_mensajeria_proveedor(config.mensajeria_proveedor)
    candidato_falla: object = config.mensajeria_simular_falla
    if not isinstance(candidato_falla, bool):
        raise ValueError("La configuración mensajeria_simular_falla debe ser un valor booleano.")
    ruta_resuelta = _resolver_ruta_archivo_mensajeria(config.mensajeria_archivo_ruta)
    if proveedor == PROVEEDOR_MENSAJERIA_CONSOLA:
        return MensajeriaConsola(simular_falla=config.mensajeria_simular_falla)
    if proveedor == PROVEEDOR_MENSAJERIA_ARCHIVO:
        return MensajeriaArchivo(
            ruta_archivo=ruta_resuelta,
            simular_falla=config.mensajeria_simular_falla,
        )
    raise ValueError(f"Proveedor de mensajería no soportado: '{proveedor}'.")


class _RegistroPasarelasPagoEnMemoria:
    """Registro de adaptadores de pasarela disponibles por identificador de proveedor (ADR-004)."""

    def __init__(self, pasarelas: dict[str, PasarelaPago]) -> None:
        self._pasarelas = dict(pasarelas)

    def obtener_pasarela(self, proveedor_pasarela: str) -> PasarelaPago:
        """Retorna la pasarela asociada al identificador o lanza PasarelaPagoError."""
        clave = proveedor_pasarela.strip().lower()
        pasarela = self._pasarelas.get(clave)
        if pasarela is None:
            raise PasarelaPagoError(
                f"El proveedor de pasarela '{proveedor_pasarela}' no está registrado."
            )
        return pasarela


def _construir_registro_pasarelas() -> RegistroPasarelasPago:
    pasarelas: dict[str, PasarelaPago] = {
        PROVEEDOR_PASARELA_A: PasarelaSimuladaA.desde_entorno(),
        PROVEEDOR_PASARELA_B: PasarelaSimuladaB.desde_entorno(),
    }
    return _RegistroPasarelasPagoEnMemoria(pasarelas)


@dataclass(frozen=True)
class ConfiguracionAplicacion:
    """Configuración de arranque del backend leída desde variables de entorno."""

    database_url: str
    backend_host: str = _HOST_DEFECTO
    backend_port: int = _PUERTO_DEFECTO
    cors_origins: tuple[str, ...] = _ORIGENES_CORS_DEFECTO
    reloj_modo: str = _RELOJ_MODO_DEFECTO
    expiracion_intervalo_segundos: int = INTERVALO_EXPIRACION_SEGUNDOS_DEFECTO
    sia_proveedor: str = _SIA_PROVEEDOR_DEFECTO
    sia_simular_falla: bool = False
    pasarela_pago: str = _PASARELA_PAGO_DEFECTO
    mensajeria_proveedor: str = _MENSAJERIA_PROVEEDOR_DEFECTO
    mensajeria_archivo_ruta: str = RUTA_ARCHIVO_MENSAJERIA_DEFECTO
    mensajeria_simular_falla: bool = False

    @classmethod
    def desde_entorno(cls, ruta_env: Path | None = None) -> "ConfiguracionAplicacion":
        """Carga .env si existe y construye la configuración validada desde el entorno."""
        cargar_variables_entorno(ruta_env=ruta_env)
        database_url = os.environ.get("DATABASE_URL", "").strip()
        if not database_url:
            raise RuntimeError(
                "La variable de entorno DATABASE_URL es obligatoria para conectar con PostgreSQL."
            )
        backend_host = os.environ.get("BACKEND_HOST", _HOST_DEFECTO).strip() or _HOST_DEFECTO
        return cls(
            database_url=database_url,
            backend_host=backend_host,
            backend_port=_leer_puerto_entorno(),
            cors_origins=_leer_origenes_cors(),
            reloj_modo=_leer_reloj_modo(),
            expiracion_intervalo_segundos=_leer_expiracion_intervalo_segundos(),
            sia_proveedor=_leer_sia_proveedor(),
            sia_simular_falla=_leer_sia_simular_falla(),
            pasarela_pago=_leer_pasarela_pago(),
            mensajeria_proveedor=_leer_mensajeria_proveedor(),
            mensajeria_archivo_ruta=_leer_mensajeria_archivo_ruta(),
            mensajeria_simular_falla=_leer_mensajeria_simular_falla(),
        )


@dataclass(frozen=True)
class ContenedorAplicacion:
    """Agrupa las instancias ensambladas del núcleo y sus adaptadores de salida."""

    conexion: ConexionPostgres
    reloj: Reloj
    servicio_sia: ServicioSIA
    pasarela_pago: PasarelaPago
    registro_pasarelas: RegistroPasarelasPago
    servicio_mensajeria: ServicioMensajeria
    generador_codigo_seguro: GeneradorCodigoSeguro
    generador_qr: GeneradorQR
    gestor_transacciones: GestorTransaccionesPostgres
    repositorio_eventos: RepositorioEventosPostgres
    repositorio_reservas: RepositorioReservasPostgres
    repositorio_boletas: RepositorioBoletasPostgres
    repositorio_pagos: RepositorioPagosPostgres
    registro_bitacora: RegistroBitacoraCompensacionPostgres
    emitir_y_entregar_boletas: EmitirYEntregarBoletasPort
    registrar_evento: RegistrarEvento
    publicar_evento: PublicarEvento
    cancelar_evento: CancelarEvento
    consultar_cartelera: ConsultarCartelera
    consultar_descuento_sia: ConsultarDescuentoSIA
    crear_reserva: CrearReserva
    procesar_pago: ProcesarPago
    procesar_confirmacion_tardia: ProcesarConfirmacionTardia
    liberar_reservas: LiberarReservasYCerrarVentas
    control_tiempo_demo: ControlTiempoDemo | None = None
    planificador_expiracion: PlanificadorExpiracion | None = None


def construir_dependencias(
    config: ConfiguracionAplicacion | None = None,
) -> ContenedorAplicacion:
    """Compone los adaptadores de salida y casos de uso según la configuración activa."""
    config_activa = config or ConfiguracionAplicacion.desde_entorno()
    reloj_modo = _validar_reloj_modo(config_activa.reloj_modo)

    control_tiempo_demo: ControlTiempoDemo | None = None
    if reloj_modo == "controlable":
        reloj_controlable = RelojControlable()
        reloj: Reloj = reloj_controlable
        control_tiempo_demo = reloj_controlable
    else:
        reloj = RelojSistema()

    servicio_sia = _construir_servicio_sia(config_activa)
    pasarela_activa_nombre = _validar_pasarela_pago(config_activa.pasarela_pago)
    registro_pasarelas = _construir_registro_pasarelas()
    pasarela_pago = registro_pasarelas.obtener_pasarela(pasarela_activa_nombre)
    servicio_mensajeria = _construir_servicio_mensajeria(config_activa)
    generador_codigo_seguro: GeneradorCodigoSeguro = GeneradorCodigoCSPRNG()
    generador_qr: GeneradorQR = GeneradorQRLibreria()

    conexion = ConexionPostgres(database_url=config_activa.database_url)
    gestor_transacciones = GestorTransaccionesPostgres(conexion=conexion)
    repositorio_eventos = RepositorioEventosPostgres(conexion=conexion)
    repositorio_reservas = RepositorioReservasPostgres(conexion=conexion)
    repositorio_boletas = RepositorioBoletasPostgres(conexion=conexion)
    repositorio_pagos = RepositorioPagosPostgres(conexion=conexion)
    registro_bitacora = RegistroBitacoraCompensacionPostgres(conexion=conexion)
    emitir_y_entregar_boletas: EmitirYEntregarBoletasPort = EmitirYEntregarBoletas(
        repositorio_eventos=repositorio_eventos,
        repositorio_boletas=repositorio_boletas,
        generador_codigo_seguro=generador_codigo_seguro,
        generador_qr=generador_qr,
        servicio_mensajeria=servicio_mensajeria,
        reloj=reloj,
        gestor_transacciones=gestor_transacciones,
    )

    registrar_evento = RegistrarEvento(repositorio_eventos=repositorio_eventos)
    publicar_evento = PublicarEvento(repositorio_eventos=repositorio_eventos)
    consultar_cartelera = ConsultarCartelera(
        repositorio_eventos=repositorio_eventos,
        repositorio_reservas=repositorio_reservas,
        repositorio_boletas=repositorio_boletas,
        reloj=reloj,
    )
    consultar_descuento_sia = ConsultarDescuentoSIA(servicio_sia=servicio_sia)
    crear_reserva = CrearReserva(
        gestor_transacciones=gestor_transacciones,
        repositorio_eventos=repositorio_eventos,
        repositorio_reservas=repositorio_reservas,
        repositorio_boletas=repositorio_boletas,
        reloj=reloj,
        consultar_descuento_sia=consultar_descuento_sia,
    )
    procesar_pago = ProcesarPago(
        gestor_transacciones=gestor_transacciones,
        repositorio_eventos=repositorio_eventos,
        repositorio_reservas=repositorio_reservas,
        repositorio_pagos=repositorio_pagos,
        pasarela_pago=pasarela_pago,
        reloj=reloj,
        emitir_y_entregar_boletas=emitir_y_entregar_boletas,
        registro_pasarelas=registro_pasarelas,
    )
    procesar_confirmacion_tardia = ProcesarConfirmacionTardia(
        gestor_transacciones=gestor_transacciones,
        repositorio_eventos=repositorio_eventos,
        repositorio_reservas=repositorio_reservas,
        repositorio_reservas_pago=repositorio_reservas,
        repositorio_pagos=repositorio_pagos,
        repositorio_boletas=repositorio_boletas,
        consultor_boletas_reserva=repositorio_boletas,
        registro_bitacora=registro_bitacora,
        registro_pasarelas=registro_pasarelas,
        servicio_mensajeria=servicio_mensajeria,
        reloj=reloj,
        emitir_y_entregar_boletas=emitir_y_entregar_boletas,
    )
    cancelar_evento = CancelarEvento(
        gestor_transacciones=gestor_transacciones,
        repositorio_eventos=repositorio_eventos,
        repositorio_reservas=repositorio_reservas,
        repositorio_pagos=repositorio_pagos,
        registro_bitacora=registro_bitacora,
        registro_pasarelas=registro_pasarelas,
        servicio_mensajeria=servicio_mensajeria,
        reloj=reloj,
    )
    liberar_reservas = LiberarReservasYCerrarVentas(
        gestor_transacciones=gestor_transacciones,
        repositorio_reservas=repositorio_reservas,
        reloj=reloj,
    )
    expiracion_intervalo_segundos = _validar_expiracion_intervalo_segundos(
        config_activa.expiracion_intervalo_segundos
    )
    planificador_expiracion: PlanificadorExpiracion | None = None
    if reloj_modo == "sistema":
        planificador_expiracion = PlanificadorExpiracion(
            liberar_reservas=liberar_reservas,
            intervalo_segundos=expiracion_intervalo_segundos,
        )
    return ContenedorAplicacion(
        conexion=conexion,
        reloj=reloj,
        servicio_sia=servicio_sia,
        pasarela_pago=pasarela_pago,
        registro_pasarelas=registro_pasarelas,
        servicio_mensajeria=servicio_mensajeria,
        generador_codigo_seguro=generador_codigo_seguro,
        generador_qr=generador_qr,
        gestor_transacciones=gestor_transacciones,
        repositorio_eventos=repositorio_eventos,
        repositorio_reservas=repositorio_reservas,
        repositorio_boletas=repositorio_boletas,
        repositorio_pagos=repositorio_pagos,
        registro_bitacora=registro_bitacora,
        emitir_y_entregar_boletas=emitir_y_entregar_boletas,
        registrar_evento=registrar_evento,
        publicar_evento=publicar_evento,
        cancelar_evento=cancelar_evento,
        consultar_cartelera=consultar_cartelera,
        consultar_descuento_sia=consultar_descuento_sia,
        crear_reserva=crear_reserva,
        procesar_pago=procesar_pago,
        procesar_confirmacion_tardia=procesar_confirmacion_tardia,
        liberar_reservas=liberar_reservas,
        control_tiempo_demo=control_tiempo_demo,
        planificador_expiracion=planificador_expiracion,
    )


def crear_aplicacion(config: ConfiguracionAplicacion | None = None) -> FastAPI:
    """Construye la aplicación FastAPI componiendo CORS, manejadores HTTP y routers."""
    config_activa = config or ConfiguracionAplicacion.desde_entorno()
    contenedor = construir_dependencias(config=config_activa)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if contenedor.planificador_expiracion is not None:
            contenedor.planificador_expiracion.iniciar()
        try:
            yield
        finally:
            if contenedor.planificador_expiracion is not None:
                contenedor.planificador_expiracion.detener()

    aplicacion = FastAPI(
        title="Taquilla Eventos UCaldas API",
        version="0.1.0",
        description=(
            "API de boletería para eventos culturales universitarios "
            "(Universidad de Caldas)."
        ),
        lifespan=lifespan,
    )

    if config_activa.cors_origins:
        aplicacion.add_middleware(
            CORSMiddleware,
            allow_origins=list(config_activa.cors_origins),
            allow_credentials="*" not in config_activa.cors_origins,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    registrar_manejadores_error(aplicacion)
    aplicacion.include_router(
        crear_router_organizador(
            registrar_evento=contenedor.registrar_evento,
            publicar_evento=contenedor.publicar_evento,
            cancelar_evento=contenedor.cancelar_evento,
        )
    )
    aplicacion.include_router(
        crear_router_comprador(
            consultar_cartelera=contenedor.consultar_cartelera,
            crear_reserva=contenedor.crear_reserva,
            procesar_pago=contenedor.procesar_pago,
        )
    )
    aplicacion.include_router(
        crear_router_confirmacion_pago(
            procesar_confirmacion_tardia=contenedor.procesar_confirmacion_tardia,
        )
    )
    if contenedor.control_tiempo_demo is not None:
        aplicacion.include_router(
            crear_router_demo_reloj(
                contenedor.control_tiempo_demo,
                al_cambiar_tiempo=contenedor.liberar_reservas.ejecutar,
            )
        )
    return aplicacion


def ejecutar_servidor() -> None:
    """Ejecuta el servidor ASGI Uvicorn con el host y puerto configurados en entorno."""
    config = ConfiguracionAplicacion.desde_entorno()
    aplicacion = crear_aplicacion(config=config)
    uvicorn.run(
        aplicacion,
        host=config.backend_host,
        port=config.backend_port,
    )


if __name__ == "__main__":
    ejecutar_servidor()
