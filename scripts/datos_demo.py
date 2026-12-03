"""Carga idempotente de datos semilla de demostración en PostgreSQL (CU-01, CU-02)."""

import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Final
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

_RAIZ_REPOSITORIO: Final[Path] = Path(__file__).resolve().parents[1]
_DIRECTORIO_BACKEND: Final[Path] = _RAIZ_REPOSITORIO / "backend"
if str(_DIRECTORIO_BACKEND) not in sys.path:
    sys.path.insert(0, str(_DIRECTORIO_BACKEND))

from psycopg import Connection  # noqa: E402
from psycopg.rows import DictRow  # noqa: E402

from src.adapters.out.persistence import ConexionPostgres  # noqa: E402
from src.config.bootstrap import cargar_variables_entorno  # noqa: E402
from src.core.domain import EstadoEvento, Evento, Localidad, Organizador  # noqa: E402

_ZONA_BOGOTA: Final[ZoneInfo] = ZoneInfo("America/Bogota")
_NAMESPACE_DEMO: Final[UUID] = uuid5(
    UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8"),
    "taquilla.ucaldas.edu.co",
)

_SQL_UPSERT_ORGANIZADOR: Final[str] = """
    INSERT INTO organizadores (id, nombre, correo)
    VALUES (%s, %s, %s)
    ON CONFLICT (correo) DO UPDATE
    SET nombre = EXCLUDED.nombre
    RETURNING id
"""

_SQL_INSERTAR_EVENTO_IDEMPOTENTE: Final[str] = """
    INSERT INTO eventos (id, organizador_id, nombre, fecha_hora_inicio, lugar, estado)
    VALUES (%s, %s, %s, %s, %s, %s)
    ON CONFLICT (id) DO NOTHING
    RETURNING id
"""

_SQL_INSERTAR_LOCALIDAD_IDEMPOTENTE: Final[str] = """
    INSERT INTO localidades (id, evento_id, nombre, aforo, precio_cop)
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (id) DO NOTHING
"""


@dataclass(frozen=True)
class LocalidadSemilla:
    """Definición declarativa de una localidad semilla."""

    clave: str
    nombre: str
    aforo: int
    precio_cop: Decimal


@dataclass(frozen=True)
class EventoSemilla:
    """Definición declarativa de un evento semilla asociado a un correo de organizador."""

    clave: str
    correo_organizador: str
    nombre: str
    fecha_hora_bogota: tuple[int, int, int, int, int]
    lugar: str
    estado: EstadoEvento
    localidades: tuple[LocalidadSemilla, ...] = ()


@dataclass(frozen=True)
class ResultadoCargaDemo:
    """Resumen de ejecución del script idempotente de datos de demostración."""

    organizadores: tuple[Organizador, ...]
    eventos_creados: int
    eventos_existentes: int
    localidades_creadas: int


_ORGANIZADORES_SEMILLA: Final[tuple[tuple[str, str], ...]] = (
    ("Oficina de Cultura UCaldas", "cultura@ucaldas.edu.co"),
    ("Bienestar Universitario", "bienestar@ucaldas.edu.co"),
)

_EVENTOS_SEMILLA: Final[tuple[EventoSemilla, ...]] = (
    EventoSemilla(
        clave="evento:festival-musica-andina",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Festival de Música Andina",
        fecha_hora_bogota=(2026, 12, 15, 19, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.borrador,
        localidades=(
            LocalidadSemilla(
                clave="localidad:festival-musica-andina:platea",
                nombre="Platea",
                aforo=120,
                precio_cop=Decimal("45000"),
            ),
            LocalidadSemilla(
                clave="localidad:festival-musica-andina:balcon",
                nombre="Balcón",
                aforo=80,
                precio_cop=Decimal("25000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:conferencia-arquitectura-cultural",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Conferencia Arquitectura Cultural",
        fecha_hora_bogota=(2026, 12, 16, 10, 0),
        lugar="Auditorio Tulio Gómez Estrada",
        estado=EstadoEvento.borrador,
        localidades=(
            LocalidadSemilla(
                clave="localidad:conferencia-arquitectura-cultural:entrada-libre",
                nombre="Entrada libre",
                aforo=200,
                precio_cop=Decimal("0"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:recital-nocturno",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Recital Nocturno",
        fecha_hora_bogota=(2020, 1, 10, 19, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.borrador,
        localidades=(
            LocalidadSemilla(
                clave="localidad:recital-nocturno:general",
                nombre="General",
                aforo=100,
                precio_cop=Decimal("20000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:muestra-teatral-universitaria",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Muestra Teatral Universitaria",
        fecha_hora_bogota=(2026, 12, 20, 18, 0),
        lugar="Sala Carlos Náder",
        estado=EstadoEvento.borrador,
        localidades=(),
    ),
    EventoSemilla(
        clave="evento:concierto-sinfonico",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Concierto Sinfónico",
        fecha_hora_bogota=(2026, 12, 22, 19, 30),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:concierto-sinfonico:general",
                nombre="General",
                aforo=300,
                precio_cop=Decimal("30000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:obra-teatro-clasico",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Obra de Teatro Clásico",
        fecha_hora_bogota=(2026, 12, 28, 19, 0),
        lugar="Teatro Los Fundadores",
        estado=EstadoEvento.cancelado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:obra-teatro-clasico:general",
                nombre="General",
                aforo=150,
                precio_cop=Decimal("25000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:feria-del-libro",
        correo_organizador="bienestar@ucaldas.edu.co",
        nombre="Feria del Libro",
        fecha_hora_bogota=(2026, 12, 21, 9, 0),
        lugar="Plazoleta Central Campus Palogrande",
        estado=EstadoEvento.borrador,
        localidades=(
            LocalidadSemilla(
                clave="localidad:feria-del-libro:general",
                nombre="General",
                aforo=100,
                precio_cop=Decimal("10000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:encuentro-coral-universitario",
        correo_organizador="bienestar@ucaldas.edu.co",
        nombre="Encuentro Coral Universitario",
        fecha_hora_bogota=(2026, 12, 23, 18, 30),
        lugar="Auditorio Tulio Gómez Estrada",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:encuentro-coral-universitario:general",
                nombre="General",
                aforo=180,
                precio_cop=Decimal("15000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:ciclo-cine-foro-universitario",
        correo_organizador="bienestar@ucaldas.edu.co",
        nombre="Ciclo de Cine Foro Universitario",
        fecha_hora_bogota=(2026, 12, 27, 17, 0),
        lugar="Sala Carlos Náder",
        estado=EstadoEvento.cancelado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:ciclo-cine-foro-universitario:entrada-libre",
                nombre="Entrada libre",
                aforo=90,
                precio_cop=Decimal("0"),
            ),
        ),
    ),
)


def _uuid_demo(clave: str) -> UUID:
    return uuid5(_NAMESPACE_DEMO, clave)


def _fecha_bogota_a_utc(fecha_hora: tuple[int, int, int, int, int]) -> datetime:
    anio, mes, dia, hora, minuto = fecha_hora
    return datetime(anio, mes, dia, hora, minuto, tzinfo=_ZONA_BOGOTA).astimezone(timezone.utc)


def _asegurar_organizadores(conn: Connection[DictRow]) -> dict[str, Organizador]:
    organizadores_por_correo: dict[str, Organizador] = {}
    for nombre, correo in _ORGANIZADORES_SEMILLA:
        organizador_propuesto = Organizador(
            id=_uuid_demo(f"organizador:{correo}"),
            nombre=nombre,
            correo=correo,
        )
        fila = conn.execute(
            _SQL_UPSERT_ORGANIZADOR,
            (
                organizador_propuesto.id,
                organizador_propuesto.nombre,
                organizador_propuesto.correo,
            ),
        ).fetchone()
        if fila is None:
            raise RuntimeError(f"No fue posible registrar el organizador '{correo}'.")
        id_registrado = fila["id"] if isinstance(fila["id"], UUID) else UUID(str(fila["id"]))
        organizadores_por_correo[correo] = Organizador(
            id=id_registrado,
            nombre=organizador_propuesto.nombre,
            correo=organizador_propuesto.correo,
        )
    return organizadores_por_correo


def _construir_evento_semilla(
    semilla: EventoSemilla,
    organizador_id: UUID,
) -> Evento:
    evento_id = _uuid_demo(semilla.clave)
    localidades = [
        Localidad(
            id=_uuid_demo(loc.clave),
            evento_id=evento_id,
            nombre=loc.nombre,
            aforo=loc.aforo,
            precio_cop=loc.precio_cop,
        )
        for loc in semilla.localidades
    ]
    return Evento(
        id=evento_id,
        organizador_id=organizador_id,
        nombre=semilla.nombre,
        fecha_hora_inicio=_fecha_bogota_a_utc(semilla.fecha_hora_bogota),
        lugar=semilla.lugar,
        estado=semilla.estado,
        localidades=localidades,
    )


def _insertar_evento_semilla(conn: Connection[DictRow], evento: Evento) -> tuple[bool, int]:
    fila = conn.execute(
        _SQL_INSERTAR_EVENTO_IDEMPOTENTE,
        (
            evento.id,
            evento.organizador_id,
            evento.nombre,
            evento.fecha_hora_inicio,
            evento.lugar,
            evento.estado.value,
        ),
    ).fetchone()
    if fila is None:
        return False, 0

    if evento.localidades:
        parametros = [
            (loc.id, evento.id, loc.nombre, loc.aforo, loc.precio_cop)
            for loc in evento.localidades
        ]
        with conn.cursor() as cursor:
            cursor.executemany(_SQL_INSERTAR_LOCALIDAD_IDEMPOTENTE, parametros)
    return True, len(evento.localidades)


def cargar_datos_demo(conexion: ConexionPostgres | None = None) -> ResultadoCargaDemo:
    """Carga de forma idempotente los organizadores y eventos semilla en PostgreSQL."""
    if conexion is None:
        cargar_variables_entorno()
        conexion_activa = ConexionPostgres.desde_entorno()
    else:
        conexion_activa = conexion

    eventos_creados = 0
    eventos_existentes = 0
    localidades_creadas = 0

    with conexion_activa.transaccion() as conn:
        organizadores_por_correo = _asegurar_organizadores(conn)
        for semilla in _EVENTOS_SEMILLA:
            organizador = organizadores_por_correo[semilla.correo_organizador]
            evento = _construir_evento_semilla(semilla, organizador.id)
            creado, num_localidades = _insertar_evento_semilla(conn, evento)
            if creado:
                eventos_creados += 1
                localidades_creadas += num_localidades
            else:
                eventos_existentes += 1

    return ResultadoCargaDemo(
        organizadores=tuple(organizadores_por_correo.values()),
        eventos_creados=eventos_creados,
        eventos_existentes=eventos_existentes,
        localidades_creadas=localidades_creadas,
    )


def main() -> None:
    """Punto de entrada CLI para poblar datos de demostración."""
    resultado = cargar_datos_demo()
    print("Datos de demostración sincronizados correctamente en PostgreSQL:")
    for organizador in resultado.organizadores:
        print(f"  - Organizador: {organizador.nombre} ({organizador.correo}) -> id={organizador.id}")
    print(
        "Resumen de eventos: "
        f"creados={resultado.eventos_creados}, "
        f"ya_existentes={resultado.eventos_existentes}, "
        f"localidades_creadas={resultado.localidades_creadas}."
    )


if __name__ == "__main__":
    main()
