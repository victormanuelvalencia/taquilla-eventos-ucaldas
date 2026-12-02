"""Composition Root del backend: lee variables de entorno e inyecta adaptadores al núcleo."""

import os
from dataclasses import dataclass
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..adapters.in_.http import crear_router_organizador, registrar_manejadores_error
from ..adapters.out.persistence import ConexionPostgres, RepositorioEventosPostgres
from ..core.application import PublicarEvento, RegistrarEvento

_RAIZ_REPOSITORIO = Path(__file__).resolve().parents[3]
_HOST_DEFECTO = "0.0.0.0"
_PUERTO_DEFECTO = 8000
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


@dataclass(frozen=True)
class ConfiguracionAplicacion:
    """Configuración de arranque del backend leída desde variables de entorno."""

    database_url: str
    backend_host: str = _HOST_DEFECTO
    backend_port: int = _PUERTO_DEFECTO
    cors_origins: tuple[str, ...] = _ORIGENES_CORS_DEFECTO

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
        )


@dataclass(frozen=True)
class ContenedorAplicacion:
    """Agrupa las instancias ensambladas del núcleo y sus adaptadores de salida."""

    conexion: ConexionPostgres
    repositorio_eventos: RepositorioEventosPostgres
    registrar_evento: RegistrarEvento
    publicar_evento: PublicarEvento


def construir_dependencias(
    config: ConfiguracionAplicacion | None = None,
) -> ContenedorAplicacion:
    """Compone los adaptadores de salida y casos de uso según la configuración activa."""
    config_activa = config or ConfiguracionAplicacion.desde_entorno()
    conexion = ConexionPostgres(database_url=config_activa.database_url)
    repositorio_eventos = RepositorioEventosPostgres(conexion=conexion)
    registrar_evento = RegistrarEvento(repositorio_eventos=repositorio_eventos)
    publicar_evento = PublicarEvento(repositorio_eventos=repositorio_eventos)
    return ContenedorAplicacion(
        conexion=conexion,
        repositorio_eventos=repositorio_eventos,
        registrar_evento=registrar_evento,
        publicar_evento=publicar_evento,
    )


def crear_aplicacion(config: ConfiguracionAplicacion | None = None) -> FastAPI:
    """Construye la aplicación FastAPI componiendo CORS, manejadores HTTP y routers."""
    config_activa = config or ConfiguracionAplicacion.desde_entorno()
    contenedor = construir_dependencias(config=config_activa)

    aplicacion = FastAPI(
        title="Taquilla Eventos UCaldas API",
        version="0.1.0",
        description=(
            "API de boletería para eventos culturales universitarios "
            "(Universidad de Caldas)."
        ),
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
