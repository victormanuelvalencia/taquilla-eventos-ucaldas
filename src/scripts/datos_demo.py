"""Carga idempotente de datos semilla de demostración en PostgreSQL y perfiles SIA (CU-01 a CU-10)."""

import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Final
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

_RAIZ_REPOSITORIO: Final[Path] = Path(__file__).resolve().parents[2]
_DIRECTORIO_BACKEND: Final[Path] = _RAIZ_REPOSITORIO / "src" / "backend"
if str(_DIRECTORIO_BACKEND) not in sys.path:
    sys.path.insert(0, str(_DIRECTORIO_BACKEND))

from psycopg import Connection  # noqa: E402
from psycopg.rows import DictRow  # noqa: E402

from src.adapters.out.persistence import ConexionPostgres  # noqa: E402
from src.adapters.out.sia import VINCULACIONES_SIA_DEMO, SIASimulado  # noqa: E402
from src.config.bootstrap import cargar_variables_entorno  # noqa: E402
from src.core.domain import (  # noqa: E402
    EstadoEvento,
    EstadoVinculacionSIA,
    Evento,
    Localidad,
    Organizador,
)

_ZONA_BOGOTA: Final[ZoneInfo] = ZoneInfo("America/Bogota")
_NAMESPACE_DEMO: Final[UUID] = uuid5(
    UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8"),
    "taquilla.ucaldas.edu.co",
)
_QR_PNG_BASE64_DEMO: Final[str] = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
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

_SQL_UPSERT_COMPRADOR: Final[str] = """
    INSERT INTO compradores (documento, correo, celular)
    VALUES (%s, %s, %s)
    ON CONFLICT (documento) DO UPDATE
    SET correo = EXCLUDED.correo,
        celular = EXCLUDED.celular
"""

_SQL_INSERTAR_RESERVA_IDEMPOTENTE: Final[str] = """
    INSERT INTO reservas (
        id,
        evento_id,
        localidad_id,
        comprador_documento,
        cantidad,
        monto_total_cop,
        aplico_descuento_sia,
        porcentaje_descuento_sia,
        estado,
        creada_en,
        expira_en
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (id) DO NOTHING
    RETURNING id
"""

_SQL_INSERTAR_PAGO_IDEMPOTENTE: Final[str] = """
    INSERT INTO pagos (
        id,
        reserva_id,
        proveedor_pasarela,
        referencia_externa,
        monto_cop,
        estado,
        creado_en,
        actualizado_en
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (id) DO NOTHING
    RETURNING id
"""

_SQL_INSERTAR_BOLETA_IDEMPOTENTE: Final[str] = """
    INSERT INTO boletas (
        id,
        codigo,
        evento_id,
        localidad_id,
        reserva_id,
        pago_id,
        comprador_documento,
        precio_pagado_cop,
        tiene_descuento_sia,
        qr_contenido,
        qr_imagen_base64,
        qr_formato,
        emitida_en
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (id) DO NOTHING
    RETURNING id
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
class CompradorSemilla:
    """Definición declarativa de un comprador de prueba sin contraseña."""

    documento: str
    correo: str
    celular: str


@dataclass(frozen=True)
class ReservaSemilla:
    """Definición declarativa de una reserva semilla junto con su pago y boletas opcionales."""

    clave: str
    clave_evento: str
    clave_localidad: str
    comprador_documento: str
    cantidad: int
    monto_total_cop: Decimal
    estado: str
    creada_en_bogota: tuple[int, int, int, int, int]
    expira_en_bogota: tuple[int, int, int, int, int]
    aplico_descuento_sia: bool = False
    porcentaje_descuento_sia: Decimal = Decimal("0")
    estado_pago: str | None = None
    proveedor_pasarela: str = "simulada_a"
    referencia_externa: str | None = None
    emitir_boletas: bool = False
    precio_boleta_cop: Decimal | None = None
    precio_boleta_descuento_cop: Decimal | None = None
    boleta_con_descuento_sia: bool = False


@dataclass(frozen=True)
class ResultadoCargaDemo:
    """Resumen de ejecución del script idempotente de datos de demostración."""

    organizadores: tuple[Organizador, ...]
    eventos_creados: int
    eventos_existentes: int
    localidades_creadas: int
    compradores_sincronizados: int = 0
    reservas_creadas: int = 0
    pagos_creados: int = 0
    boletas_creadas: int = 0
    perfiles_sia_disponibles: int = 0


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
    EventoSemilla(
        clave="evento:gala-folclorica-ucaldas",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Gala Folclórica UCaldas",
        fecha_hora_bogota=(2026, 12, 15, 19, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:gala-folclorica-ucaldas:platea",
                nombre="Platea",
                aforo=10,
                precio_cop=Decimal("45000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:obra-matinal-universitaria",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Obra Matinal Universitaria",
        fecha_hora_bogota=(2026, 12, 18, 10, 0),
        lugar="Sala Carlos Náder",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:obra-matinal-universitaria:general",
                nombre="General",
                aforo=80,
                precio_cop=Decimal("20000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:recital-vespertino-cuerdas",
        correo_organizador="bienestar@ucaldas.edu.co",
        nombre="Recital Vespertino de Cuerdas",
        fecha_hora_bogota=(2026, 12, 18, 17, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:recital-vespertino-cuerdas:general",
                nombre="General",
                aforo=120,
                precio_cop=Decimal("25000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:charla-historia-cultural",
        correo_organizador="bienestar@ucaldas.edu.co",
        nombre="Charla Historia Cultural UCaldas",
        fecha_hora_bogota=(2026, 12, 19, 10, 0),
        lugar="Auditorio Tulio Gómez Estrada",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:charla-historia-cultural:entrada-libre",
                nombre="Entrada libre",
                aforo=200,
                precio_cop=Decimal("0"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:noche-jazz-universitario",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Noche de Jazz Universitario",
        fecha_hora_bogota=(2026, 12, 24, 19, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:noche-jazz-universitario:platea",
                nombre="Platea",
                aforo=20,
                precio_cop=Decimal("45000"),
            ),
            LocalidadSemilla(
                clave="localidad:noche-jazz-universitario:balcon",
                nombre="Balcón",
                aforo=30,
                precio_cop=Decimal("25000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:obra-teatro-universitario",
        correo_organizador="bienestar@ucaldas.edu.co",
        nombre="Obra de Teatro Universitario",
        fecha_hora_bogota=(2026, 12, 26, 18, 0),
        lugar="Sala Carlos Náder",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:obra-teatro-universitario:unica",
                nombre="Única",
                aforo=12,
                precio_cop=Decimal("15000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:concierto-apertura-pasado",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Concierto de Apertura Pasado",
        fecha_hora_bogota=(2026, 11, 15, 19, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:concierto-apertura-pasado:general",
                nombre="General",
                aforo=100,
                precio_cop=Decimal("20000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:encuentro-cultural-palogrande",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Encuentro Cultural Palogrande",
        fecha_hora_bogota=(2026, 12, 29, 19, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:encuentro-cultural-palogrande:platea",
                nombre="Platea",
                aforo=60,
                precio_cop=Decimal("45000"),
            ),
            LocalidadSemilla(
                clave="localidad:encuentro-cultural-palogrande:balcon",
                nombre="Balcón",
                aforo=80,
                precio_cop=Decimal("25000"),
            ),
            LocalidadSemilla(
                clave="localidad:encuentro-cultural-palogrande:entrada-libre",
                nombre="Entrada libre",
                aforo=100,
                precio_cop=Decimal("0"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:recital-piano-ucaldas",
        correo_organizador="bienestar@ucaldas.edu.co",
        nombre="Recital de Piano UCaldas",
        fecha_hora_bogota=(2026, 12, 30, 19, 0),
        lugar="Sala Carlos Náder",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:recital-piano-ucaldas:unica",
                nombre="Única",
                aforo=10,
                precio_cop=Decimal("40000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:encuentro-descuento-sia",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Encuentro Cultural Descuento SIA",
        fecha_hora_bogota=(2026, 12, 25, 19, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:encuentro-descuento-sia:platea",
                nombre="Platea",
                aforo=120,
                precio_cop=Decimal("45000"),
            ),
            LocalidadSemilla(
                clave="localidad:encuentro-descuento-sia:balcon",
                nombre="Balcón",
                aforo=80,
                precio_cop=Decimal("25000"),
            ),
            LocalidadSemilla(
                clave="localidad:encuentro-descuento-sia:preferencial",
                nombre="Preferencial",
                aforo=50,
                precio_cop=Decimal("40000"),
            ),
            LocalidadSemilla(
                clave="localidad:encuentro-descuento-sia:entrada-libre",
                nombre="Entrada libre",
                aforo=200,
                precio_cop=Decimal("0"),
            ),
            LocalidadSemilla(
                clave="localidad:encuentro-descuento-sia:redondeo-10001",
                nombre="Redondeo Par 10001",
                aforo=100,
                precio_cop=Decimal("10001"),
            ),
            LocalidadSemilla(
                clave="localidad:encuentro-descuento-sia:redondeo-10002",
                nombre="Redondeo Decimal 10002",
                aforo=100,
                precio_cop=Decimal("10002"),
            ),
            LocalidadSemilla(
                clave="localidad:encuentro-descuento-sia:redondeo-10003",
                nombre="Redondeo Impar 10003",
                aforo=100,
                precio_cop=Decimal("10003"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:muestra-ocupacion-sia",
        correo_organizador="bienestar@ucaldas.edu.co",
        nombre="Muestra Cultural Ocupación SIA",
        fecha_hora_bogota=(2026, 12, 26, 19, 0),
        lugar="Auditorio Tulio Gómez Estrada",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:muestra-ocupacion-sia:platea",
                nombre="Platea",
                aforo=60,
                precio_cop=Decimal("45000"),
            ),
            LocalidadSemilla(
                clave="localidad:muestra-ocupacion-sia:balcon",
                nombre="Balcón",
                aforo=80,
                precio_cop=Decimal("25000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:cu06-jornada-pagos",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Jornada Cultural de Pagos UCaldas",
        fecha_hora_bogota=(2026, 12, 20, 19, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:cu06-jornada-pagos:platea",
                nombre="Platea",
                aforo=100,
                precio_cop=Decimal("45000"),
            ),
            LocalidadSemilla(
                clave="localidad:cu06-jornada-pagos:entrada-libre",
                nombre="Entrada libre",
                aforo=100,
                precio_cop=Decimal("0"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:cu06-cierre-inminente",
        correo_organizador="bienestar@ucaldas.edu.co",
        nombre="Concierto Cierre Inminente CU-06",
        fecha_hora_bogota=(2026, 12, 15, 19, 0),
        lugar="Sala Carlos Náder",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:cu06-cierre-inminente:platea",
                nombre="Platea",
                aforo=80,
                precio_cop=Decimal("45000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:cu07-confirmacion-tardia",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Gala Sinfónica Confirmación Tardía CU-07",
        fecha_hora_bogota=(2026, 12, 15, 19, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:cu07-confirmacion-tardia:platea-con-cupo",
                nombre="Platea Con Cupo",
                aforo=10,
                precio_cop=Decimal("45000"),
            ),
            LocalidadSemilla(
                clave="localidad:cu07-confirmacion-tardia:platea-sin-cupo",
                nombre="Platea Sin Cupo",
                aforo=3,
                precio_cop=Decimal("45000"),
            ),
            LocalidadSemilla(
                clave="localidad:cu07-confirmacion-tardia:balcon-tope-sia",
                nombre="Balcón Tope y SIA",
                aforo=20,
                precio_cop=Decimal("25000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:cu09-cierre-y-expiracion",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Jornada Temporal de Expiración y Cierre CU-09",
        fecha_hora_bogota=(2026, 12, 15, 19, 0),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:cu09-cierre-y-expiracion:platea",
                nombre="Platea",
                aforo=20,
                precio_cop=Decimal("45000"),
            ),
        ),
    ),
    EventoSemilla(
        clave="evento:cu10-cancelable",
        correo_organizador="cultura@ucaldas.edu.co",
        nombre="Gala Cancelable CU-10",
        fecha_hora_bogota=(2026, 12, 30, 19, 30),
        lugar="Teatro 8 de Junio",
        estado=EstadoEvento.publicado,
        localidades=(
            LocalidadSemilla(
                clave="localidad:cu10-cancelable:platea",
                nombre="Platea",
                aforo=50,
                precio_cop=Decimal("30000"),
            ),
            LocalidadSemilla(
                clave="localidad:cu10-cancelable:balcon",
                nombre="Balcón",
                aforo=50,
                precio_cop=Decimal("45000"),
            ),
            LocalidadSemilla(
                clave="localidad:cu10-cancelable:entrada-libre",
                nombre="Entrada libre",
                aforo=50,
                precio_cop=Decimal("0"),
            ),
        ),
    ),
)

_COMPRADORES_SEMILLA: Final[tuple[CompradorSemilla, ...]] = (
    CompradorSemilla(
        documento="1053800101",
        correo="est@ucaldas.edu.co",
        celular="3005551122",
    ),
    CompradorSemilla(
        documento="1053800102",
        correo="egresado@ucaldas.edu.co",
        celular="3112223344",
    ),
    CompradorSemilla(
        documento="1053800103",
        correo="doble@ucaldas.edu.co",
        celular="3123334455",
    ),
    CompradorSemilla(
        documento="1053800001",
        correo="carlos@correo.com",
        celular="3001234567",
    ),
    CompradorSemilla(
        documento="1053800002",
        correo="laura@correo.com",
        celular="3001234568",
    ),
    CompradorSemilla(
        documento="1053800003",
        correo="mateo@correo.com",
        celular="3001234569",
    ),
    CompradorSemilla(
        documento="1053800004",
        correo="sofia@correo.com",
        celular="3001234570",
    ),
    CompradorSemilla(
        documento="1053800201",
        correo="estudiante.demo@ucaldas.edu.co",
        celular="3005552101",
    ),
    CompradorSemilla(
        documento="1053800202",
        correo="egresado.demo@ucaldas.edu.co",
        celular="3112222102",
    ),
    CompradorSemilla(
        documento="1053800203",
        correo="doble.demo@ucaldas.edu.co",
        celular="3123332103",
    ),
    CompradorSemilla(
        documento="1053800204",
        correo="publico.demo@correo.com",
        celular="3154442104",
    ),
)

_RESERVAS_SEMILLA: Final[tuple[ReservaSemilla, ...]] = (
    # Concierto Sinfónico (aforo 300): 10 boletas emitidas + 9 cupos en reservas vigentes = 281 disponibles
    ReservaSemilla(
        clave="reserva:sinfonico:confirmada-1",
        clave_evento="evento:concierto-sinfonico",
        clave_localidad="localidad:concierto-sinfonico:general",
        comprador_documento="1053800101",
        cantidad=4,
        monto_total_cop=Decimal("120000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 10, 0),
        expira_en_bogota=(2026, 12, 1, 10, 10),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("30000"),
    ),
    ReservaSemilla(
        clave="reserva:sinfonico:confirmada-2",
        clave_evento="evento:concierto-sinfonico",
        clave_localidad="localidad:concierto-sinfonico:general",
        comprador_documento="1053800102",
        cantidad=4,
        monto_total_cop=Decimal("120000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 11, 0),
        expira_en_bogota=(2026, 12, 1, 11, 10),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("30000"),
    ),
    ReservaSemilla(
        clave="reserva:sinfonico:confirmada-3",
        clave_evento="evento:concierto-sinfonico",
        clave_localidad="localidad:concierto-sinfonico:general",
        comprador_documento="1053800103",
        cantidad=2,
        monto_total_cop=Decimal("60000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 12, 0),
        expira_en_bogota=(2026, 12, 1, 12, 10),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("30000"),
    ),
    ReservaSemilla(
        clave="reserva:sinfonico:vigente-pendiente",
        clave_evento="evento:concierto-sinfonico",
        clave_localidad="localidad:concierto-sinfonico:general",
        comprador_documento="1053800101",
        cantidad=4,
        monto_total_cop=Decimal("120000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 22, 18, 45),
        expira_en_bogota=(2026, 12, 22, 18, 55),
        estado_pago="pendiente",
    ),
    ReservaSemilla(
        clave="reserva:sinfonico:vigente-rechazado",
        clave_evento="evento:concierto-sinfonico",
        clave_localidad="localidad:concierto-sinfonico:general",
        comprador_documento="1053800102",
        cantidad=2,
        monto_total_cop=Decimal("60000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 22, 18, 46),
        expira_en_bogota=(2026, 12, 22, 18, 56),
        estado_pago="rechazado",
    ),
    ReservaSemilla(
        clave="reserva:sinfonico:vigente-sin-pago",
        clave_evento="evento:concierto-sinfonico",
        clave_localidad="localidad:concierto-sinfonico:general",
        comprador_documento="1053800103",
        cantidad=3,
        monto_total_cop=Decimal("90000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 22, 18, 47),
        expira_en_bogota=(2026, 12, 22, 18, 57),
    ),
    ReservaSemilla(
        clave="reserva:sinfonico:expirada-con-pendiente",
        clave_evento="evento:concierto-sinfonico",
        clave_localidad="localidad:concierto-sinfonico:general",
        comprador_documento="1053800101",
        cantidad=4,
        monto_total_cop=Decimal("120000"),
        estado="vigente",
        creada_en_bogota=(2026, 11, 30, 14, 0),
        expira_en_bogota=(2026, 11, 30, 14, 10),
        estado_pago="pendiente",
    ),
    ReservaSemilla(
        clave="reserva:sinfonico:anulada",
        clave_evento="evento:concierto-sinfonico",
        clave_localidad="localidad:concierto-sinfonico:general",
        comprador_documento="1053800102",
        cantidad=3,
        monto_total_cop=Decimal("90000"),
        estado="anulada",
        creada_en_bogota=(2026, 11, 30, 15, 0),
        expira_en_bogota=(2026, 11, 30, 15, 10),
    ),
    ReservaSemilla(
        clave="reserva:sinfonico:vencida",
        clave_evento="evento:concierto-sinfonico",
        clave_localidad="localidad:concierto-sinfonico:general",
        comprador_documento="1053800103",
        cantidad=2,
        monto_total_cop=Decimal("60000"),
        estado="vencida",
        creada_en_bogota=(2026, 11, 30, 16, 0),
        expira_en_bogota=(2026, 11, 30, 16, 10),
    ),
    # Charla Historia Cultural (0 COP): 1 boleta gratuita sin pago asociado -> 199 disponibles
    ReservaSemilla(
        clave="reserva:charla-historia:gratuita-1",
        clave_evento="evento:charla-historia-cultural",
        clave_localidad="localidad:charla-historia-cultural:entrada-libre",
        comprador_documento="1053800101",
        cantidad=1,
        monto_total_cop=Decimal("0"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 9, 0),
        expira_en_bogota=(2026, 12, 1, 9, 10),
        estado_pago=None,
        emitir_boletas=True,
        precio_boleta_cop=Decimal("0"),
    ),
    # Noche de Jazz Universitario: Platea agotada (16 emitidas + 4 vigentes = 0), Balcón 25 disponibles
    ReservaSemilla(
        clave="reserva:jazz:platea-confirmada-1",
        clave_evento="evento:noche-jazz-universitario",
        clave_localidad="localidad:noche-jazz-universitario:platea",
        comprador_documento="1053800101",
        cantidad=4,
        monto_total_cop=Decimal("180000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 13, 0),
        expira_en_bogota=(2026, 12, 1, 13, 10),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("45000"),
    ),
    ReservaSemilla(
        clave="reserva:jazz:platea-confirmada-2",
        clave_evento="evento:noche-jazz-universitario",
        clave_localidad="localidad:noche-jazz-universitario:platea",
        comprador_documento="1053800102",
        cantidad=4,
        monto_total_cop=Decimal("180000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 13, 15),
        expira_en_bogota=(2026, 12, 1, 13, 25),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("45000"),
    ),
    ReservaSemilla(
        clave="reserva:jazz:platea-confirmada-3",
        clave_evento="evento:noche-jazz-universitario",
        clave_localidad="localidad:noche-jazz-universitario:platea",
        comprador_documento="1053800103",
        cantidad=4,
        monto_total_cop=Decimal("180000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 13, 30),
        expira_en_bogota=(2026, 12, 1, 13, 40),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("45000"),
    ),
    ReservaSemilla(
        clave="reserva:jazz:platea-confirmada-4",
        clave_evento="evento:noche-jazz-universitario",
        clave_localidad="localidad:noche-jazz-universitario:platea",
        comprador_documento="1053800101",
        cantidad=4,
        monto_total_cop=Decimal("180000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 13, 45),
        expira_en_bogota=(2026, 12, 1, 13, 55),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("45000"),
    ),
    ReservaSemilla(
        clave="reserva:jazz:platea-vigente",
        clave_evento="evento:noche-jazz-universitario",
        clave_localidad="localidad:noche-jazz-universitario:platea",
        comprador_documento="1053800102",
        cantidad=4,
        monto_total_cop=Decimal("180000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 24, 18, 45),
        expira_en_bogota=(2026, 12, 24, 18, 55),
        estado_pago="pendiente",
    ),
    ReservaSemilla(
        clave="reserva:jazz:balcon-confirmada-1",
        clave_evento="evento:noche-jazz-universitario",
        clave_localidad="localidad:noche-jazz-universitario:balcon",
        comprador_documento="1053800103",
        cantidad=4,
        monto_total_cop=Decimal("100000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 14, 0),
        expira_en_bogota=(2026, 12, 1, 14, 10),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("25000"),
    ),
    ReservaSemilla(
        clave="reserva:jazz:balcon-confirmada-2",
        clave_evento="evento:noche-jazz-universitario",
        clave_localidad="localidad:noche-jazz-universitario:balcon",
        comprador_documento="1053800101",
        cantidad=1,
        monto_total_cop=Decimal("25000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 14, 15),
        expira_en_bogota=(2026, 12, 1, 14, 25),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("25000"),
    ),
    # Obra de Teatro Universitario: 12 emitidas (totalmente agotada, sigue visible en cartelera)
    ReservaSemilla(
        clave="reserva:teatro-univ:confirmada-1",
        clave_evento="evento:obra-teatro-universitario",
        clave_localidad="localidad:obra-teatro-universitario:unica",
        comprador_documento="1053800101",
        cantidad=4,
        monto_total_cop=Decimal("60000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 15, 0),
        expira_en_bogota=(2026, 12, 1, 15, 10),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("15000"),
    ),
    ReservaSemilla(
        clave="reserva:teatro-univ:confirmada-2",
        clave_evento="evento:obra-teatro-universitario",
        clave_localidad="localidad:obra-teatro-universitario:unica",
        comprador_documento="1053800102",
        cantidad=4,
        monto_total_cop=Decimal("60000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 15, 15),
        expira_en_bogota=(2026, 12, 1, 15, 25),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("15000"),
    ),
    ReservaSemilla(
        clave="reserva:teatro-univ:confirmada-3",
        clave_evento="evento:obra-teatro-universitario",
        clave_localidad="localidad:obra-teatro-universitario:unica",
        comprador_documento="1053800103",
        cantidad=4,
        monto_total_cop=Decimal("60000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 15, 30),
        expira_en_bogota=(2026, 12, 1, 15, 40),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("15000"),
    ),
    # Gala Folclórica UCaldas (2026-12-15 19:00): reserva de 3 que expira a las 18:59 (EAC-03)
    ReservaSemilla(
        clave="reserva:gala-folclorica:vigente-eac03",
        clave_evento="evento:gala-folclorica-ucaldas",
        clave_localidad="localidad:gala-folclorica-ucaldas:platea",
        comprador_documento="1053800103",
        cantidad=3,
        monto_total_cop=Decimal("135000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 15, 18, 49),
        expira_en_bogota=(2026, 12, 15, 18, 59),
    ),
    # Encuentro Cultural Palogrande (CU-04): tope acumulado de 4, localidad gratuita 0 COP,
    # reserva vencida con pago pendiente y reserva anulada
    ReservaSemilla(
        clave="reserva:palogrande:carlos-pagada-1",
        clave_evento="evento:encuentro-cultural-palogrande",
        clave_localidad="localidad:encuentro-cultural-palogrande:platea",
        comprador_documento="1053800001",
        cantidad=1,
        monto_total_cop=Decimal("45000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 16, 0),
        expira_en_bogota=(2026, 12, 1, 16, 10),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("45000"),
    ),
    ReservaSemilla(
        clave="reserva:palogrande:carlos-vigente-1",
        clave_evento="evento:encuentro-cultural-palogrande",
        clave_localidad="localidad:encuentro-cultural-palogrande:platea",
        comprador_documento="1053800001",
        cantidad=1,
        monto_total_cop=Decimal("45000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 29, 18, 45),
        expira_en_bogota=(2026, 12, 29, 18, 55),
        estado_pago="pendiente",
    ),
    ReservaSemilla(
        clave="reserva:palogrande:ana-vencida-pendiente",
        clave_evento="evento:encuentro-cultural-palogrande",
        clave_localidad="localidad:encuentro-cultural-palogrande:platea",
        comprador_documento="1053800101",
        cantidad=4,
        monto_total_cop=Decimal("180000"),
        estado="vigente",
        creada_en_bogota=(2026, 11, 30, 14, 0),
        expira_en_bogota=(2026, 11, 30, 14, 10),
        estado_pago="pendiente",
    ),
    ReservaSemilla(
        clave="reserva:palogrande:ana-anulada",
        clave_evento="evento:encuentro-cultural-palogrande",
        clave_localidad="localidad:encuentro-cultural-palogrande:platea",
        comprador_documento="1053800101",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="anulada",
        creada_en_bogota=(2026, 11, 30, 15, 0),
        expira_en_bogota=(2026, 11, 30, 15, 10),
    ),
    ReservaSemilla(
        clave="reserva:palogrande:carlos-egresado-gratuita",
        clave_evento="evento:encuentro-cultural-palogrande",
        clave_localidad="localidad:encuentro-cultural-palogrande:entrada-libre",
        comprador_documento="1053800102",
        cantidad=2,
        monto_total_cop=Decimal("0"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 16, 30),
        expira_en_bogota=(2026, 12, 1, 16, 40),
        estado_pago=None,
        emitir_boletas=True,
        precio_boleta_cop=Decimal("0"),
    ),
    ReservaSemilla(
        clave="reserva:palogrande:laura-vencida",
        clave_evento="evento:encuentro-cultural-palogrande",
        clave_localidad="localidad:encuentro-cultural-palogrande:balcon",
        comprador_documento="1053800103",
        cantidad=3,
        monto_total_cop=Decimal("75000"),
        estado="vencida",
        creada_en_bogota=(2026, 11, 30, 16, 0),
        expira_en_bogota=(2026, 11, 30, 16, 10),
    ),
    # Recital de Piano UCaldas (aforo 10): 8 boletas emitidas -> 2 cupos disponibles
    ReservaSemilla(
        clave="reserva:piano:confirmada-1",
        clave_evento="evento:recital-piano-ucaldas",
        clave_localidad="localidad:recital-piano-ucaldas:unica",
        comprador_documento="1053800101",
        cantidad=4,
        monto_total_cop=Decimal("160000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 17, 0),
        expira_en_bogota=(2026, 12, 1, 17, 10),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("40000"),
    ),
    ReservaSemilla(
        clave="reserva:piano:confirmada-2",
        clave_evento="evento:recital-piano-ucaldas",
        clave_localidad="localidad:recital-piano-ucaldas:unica",
        comprador_documento="1053800102",
        cantidad=4,
        monto_total_cop=Decimal("160000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 17, 15),
        expira_en_bogota=(2026, 12, 1, 17, 25),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("40000"),
    ),
    # Muestra Cultural Ocupación SIA (CU-05): escenarios de ocupación y liberación del beneficio SIA
    ReservaSemilla(
        clave="reserva:sia:estudiante-confirmada-con-descuento",
        clave_evento="evento:muestra-ocupacion-sia",
        clave_localidad="localidad:muestra-ocupacion-sia:platea",
        comprador_documento="1053800101",
        cantidad=1,
        monto_total_cop=Decimal("22500"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 1, 18, 0),
        expira_en_bogota=(2026, 12, 1, 18, 10),
        aplico_descuento_sia=True,
        porcentaje_descuento_sia=Decimal("50"),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("45000"),
        precio_boleta_descuento_cop=Decimal("22500"),
        boleta_con_descuento_sia=True,
    ),
    ReservaSemilla(
        clave="reserva:sia:doble-vigente-con-descuento",
        clave_evento="evento:muestra-ocupacion-sia",
        clave_localidad="localidad:muestra-ocupacion-sia:platea",
        comprador_documento="1053800103",
        cantidad=1,
        monto_total_cop=Decimal("22500"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 26, 18, 45),
        expira_en_bogota=(2026, 12, 26, 18, 55),
        aplico_descuento_sia=True,
        porcentaje_descuento_sia=Decimal("50"),
        estado_pago="pendiente",
    ),
    ReservaSemilla(
        clave="reserva:sia:egresado-expirada-con-pendiente",
        clave_evento="evento:muestra-ocupacion-sia",
        clave_localidad="localidad:muestra-ocupacion-sia:platea",
        comprador_documento="1053800102",
        cantidad=1,
        monto_total_cop=Decimal("31500"),
        estado="vigente",
        creada_en_bogota=(2026, 11, 30, 14, 0),
        expira_en_bogota=(2026, 11, 30, 14, 10),
        aplico_descuento_sia=True,
        porcentaje_descuento_sia=Decimal("30"),
        estado_pago="pendiente",
    ),
    ReservaSemilla(
        clave="reserva:sia:egresado-anulada-con-descuento",
        clave_evento="evento:muestra-ocupacion-sia",
        clave_localidad="localidad:muestra-ocupacion-sia:platea",
        comprador_documento="1053800102",
        cantidad=1,
        monto_total_cop=Decimal("31500"),
        estado="anulada",
        creada_en_bogota=(2026, 11, 30, 15, 0),
        expira_en_bogota=(2026, 11, 30, 15, 10),
        aplico_descuento_sia=True,
        porcentaje_descuento_sia=Decimal("30"),
    ),
    # Jornada Cultural de Pagos UCaldas y escenarios dedicados de CU-06
    ReservaSemilla(
        clave="reserva:cu06:vigente-pagable",
        clave_evento="evento:cu06-jornada-pagos",
        clave_localidad="localidad:cu06-jornada-pagos:platea",
        comprador_documento="1053800001",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
    ),
    ReservaSemilla(
        clave="reserva:cu06:vigente-gratuita",
        clave_evento="evento:cu06-jornada-pagos",
        clave_localidad="localidad:cu06-jornada-pagos:entrada-libre",
        comprador_documento="1053800001",
        cantidad=2,
        monto_total_cop=Decimal("0"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
    ),
    ReservaSemilla(
        clave="reserva:cu06:vigente-descuento-sia",
        clave_evento="evento:cu06-jornada-pagos",
        clave_localidad="localidad:cu06-jornada-pagos:platea",
        comprador_documento="1053800101",
        cantidad=2,
        monto_total_cop=Decimal("67500"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
        aplico_descuento_sia=True,
        porcentaje_descuento_sia=Decimal("50"),
    ),
    ReservaSemilla(
        clave="reserva:cu06:vigente-rechazada",
        clave_evento="evento:cu06-jornada-pagos",
        clave_localidad="localidad:cu06-jornada-pagos:platea",
        comprador_documento="1053800001",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
        estado_pago="rechazado",
    ),
    ReservaSemilla(
        clave="reserva:cu06:vigente-pendiente",
        clave_evento="evento:cu06-jornada-pagos",
        clave_localidad="localidad:cu06-jornada-pagos:platea",
        comprador_documento="1053800001",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
        estado_pago="pendiente",
    ),
    ReservaSemilla(
        clave="reserva:cu06:confirmada-aprobada",
        clave_evento="evento:cu06-jornada-pagos",
        clave_localidad="localidad:cu06-jornada-pagos:platea",
        comprador_documento="1053800102",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 10, 13, 0),
        expira_en_bogota=(2026, 12, 10, 13, 10),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("45000"),
    ),
    ReservaSemilla(
        clave="reserva:cu06:anulada",
        clave_evento="evento:cu06-jornada-pagos",
        clave_localidad="localidad:cu06-jornada-pagos:platea",
        comprador_documento="1053800103",
        cantidad=1,
        monto_total_cop=Decimal("45000"),
        estado="anulada",
        creada_en_bogota=(2026, 12, 10, 13, 30),
        expira_en_bogota=(2026, 12, 10, 13, 40),
    ),
    ReservaSemilla(
        clave="reserva:cu06:reembolsada",
        clave_evento="evento:cu06-jornada-pagos",
        clave_localidad="localidad:cu06-jornada-pagos:platea",
        comprador_documento="1053800103",
        cantidad=1,
        monto_total_cop=Decimal("45000"),
        estado="vencida",
        creada_en_bogota=(2026, 12, 10, 13, 40),
        expira_en_bogota=(2026, 12, 10, 13, 50),
        estado_pago="reembolsado",
    ),
    ReservaSemilla(
        clave="reserva:cu06:proxima-inicio",
        clave_evento="evento:cu06-cierre-inminente",
        clave_localidad="localidad:cu06-cierre-inminente:platea",
        comprador_documento="1053800001",
        cantidad=1,
        monto_total_cop=Decimal("45000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 15, 18, 54),
        expira_en_bogota=(2026, 12, 15, 19, 4),
    ),
    ReservaSemilla(
        clave="reserva:cu06:proxima-inicio-pendiente",
        clave_evento="evento:cu06-cierre-inminente",
        clave_localidad="localidad:cu06-cierre-inminente:platea",
        comprador_documento="1053800101",
        cantidad=1,
        monto_total_cop=Decimal("45000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 15, 18, 54),
        expira_en_bogota=(2026, 12, 15, 19, 4),
        estado_pago="pendiente",
    ),
    ReservaSemilla(
        clave="reserva:cu06:evento-cancelado",
        clave_evento="evento:obra-teatro-clasico",
        clave_localidad="localidad:obra-teatro-clasico:general",
        comprador_documento="1053800001",
        cantidad=1,
        monto_total_cop=Decimal("25000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
    ),
    # Escenarios semilla CU-07 (confirmación tardía con cupo, sin cupo, tope, SIA y evento cancelado)
    ReservaSemilla(
        clave="reserva:cu07:tardia-con-cupo",
        clave_evento="evento:cu07-confirmacion-tardia",
        clave_localidad="localidad:cu07-confirmacion-tardia:platea-con-cupo",
        comprador_documento="1053800002",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="vencida",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
        estado_pago="pendiente",
        proveedor_pasarela="simulada_a",
        referencia_externa="REF-A-DEMO-701",
    ),
    ReservaSemilla(
        clave="reserva:cu07:tardia-sia-ok",
        clave_evento="evento:cu07-confirmacion-tardia",
        clave_localidad="localidad:cu07-confirmacion-tardia:platea-con-cupo",
        comprador_documento="1053800103",
        cantidad=2,
        monto_total_cop=Decimal("67500"),
        estado="vencida",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
        aplico_descuento_sia=True,
        porcentaje_descuento_sia=Decimal("50"),
        estado_pago="pendiente",
        proveedor_pasarela="simulada_a",
        referencia_externa="REF-A-DEMO-702",
    ),
    ReservaSemilla(
        clave="reserva:cu07:ocupacion-previa-sin-cupo",
        clave_evento="evento:cu07-confirmacion-tardia",
        clave_localidad="localidad:cu07-confirmacion-tardia:platea-sin-cupo",
        comprador_documento="1053800102",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 10, 14, 11),
        expira_en_bogota=(2026, 12, 10, 14, 21),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("45000"),
    ),
    ReservaSemilla(
        clave="reserva:cu07:tardia-sin-cupo",
        clave_evento="evento:cu07-confirmacion-tardia",
        clave_localidad="localidad:cu07-confirmacion-tardia:platea-sin-cupo",
        comprador_documento="1053800003",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="vencida",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
        estado_pago="pendiente",
        proveedor_pasarela="simulada_a",
        referencia_externa="REF-A-DEMO-703",
    ),
    ReservaSemilla(
        clave="reserva:cu07:tardia-sin-cupo-b",
        clave_evento="evento:cu07-confirmacion-tardia",
        clave_localidad="localidad:cu07-confirmacion-tardia:platea-sin-cupo",
        comprador_documento="1053800004",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="vencida",
        creada_en_bogota=(2026, 12, 10, 14, 1),
        expira_en_bogota=(2026, 12, 10, 14, 11),
        estado_pago="pendiente",
        proveedor_pasarela="simulada_b",
        referencia_externa="REF-B-DEMO-714",
    ),
    ReservaSemilla(
        clave="reserva:cu07:previa-tope-3",
        clave_evento="evento:cu07-confirmacion-tardia",
        clave_localidad="localidad:cu07-confirmacion-tardia:balcon-tope-sia",
        comprador_documento="1053800001",
        cantidad=3,
        monto_total_cop=Decimal("75000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 10, 14, 12),
        expira_en_bogota=(2026, 12, 10, 14, 22),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("25000"),
    ),
    ReservaSemilla(
        clave="reserva:cu07:tardia-excede-tope",
        clave_evento="evento:cu07-confirmacion-tardia",
        clave_localidad="localidad:cu07-confirmacion-tardia:balcon-tope-sia",
        comprador_documento="1053800001",
        cantidad=2,
        monto_total_cop=Decimal("50000"),
        estado="vencida",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
        estado_pago="pendiente",
        proveedor_pasarela="simulada_a",
        referencia_externa="REF-A-DEMO-706",
    ),
    ReservaSemilla(
        clave="reserva:cu07:previa-sia-ocupado",
        clave_evento="evento:cu07-confirmacion-tardia",
        clave_localidad="localidad:cu07-confirmacion-tardia:balcon-tope-sia",
        comprador_documento="1053800101",
        cantidad=1,
        monto_total_cop=Decimal("12500"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 10, 14, 12),
        expira_en_bogota=(2026, 12, 10, 14, 22),
        aplico_descuento_sia=True,
        porcentaje_descuento_sia=Decimal("50"),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("25000"),
        precio_boleta_descuento_cop=Decimal("12500"),
        boleta_con_descuento_sia=True,
    ),
    ReservaSemilla(
        clave="reserva:cu07:tardia-conflicto-sia",
        clave_evento="evento:cu07-confirmacion-tardia",
        clave_localidad="localidad:cu07-confirmacion-tardia:balcon-tope-sia",
        comprador_documento="1053800101",
        cantidad=1,
        monto_total_cop=Decimal("12500"),
        estado="vencida",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
        aplico_descuento_sia=True,
        porcentaje_descuento_sia=Decimal("50"),
        estado_pago="pendiente",
        proveedor_pasarela="simulada_b",
        referencia_externa="REF-B-DEMO-707",
    ),
    ReservaSemilla(
        clave="reserva:cu07:tardia-evento-cancelado",
        clave_evento="evento:obra-teatro-clasico",
        clave_localidad="localidad:obra-teatro-clasico:general",
        comprador_documento="1053800001",
        cantidad=2,
        monto_total_cop=Decimal("50000"),
        estado="vencida",
        creada_en_bogota=(2026, 12, 10, 14, 0),
        expira_en_bogota=(2026, 12, 10, 14, 10),
        estado_pago="pendiente",
        proveedor_pasarela="simulada_b",
        referencia_externa="REF-B-DEMO-705",
    ),
    # Escenarios semilla CU-09 / EAC-03 (expiración 10 min sin pago, con pago pendiente,
    # liberación de tope/SIA, estados intactos y cierre de ventas a la hora de inicio)
    ReservaSemilla(
        clave="reserva:cu09:vigente-sin-pago",
        clave_evento="evento:cu09-cierre-y-expiracion",
        clave_localidad="localidad:cu09-cierre-y-expiracion:platea",
        comprador_documento="1053800002",
        cantidad=3,
        monto_total_cop=Decimal("135000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 15, 18, 49),
        expira_en_bogota=(2026, 12, 15, 18, 59),
    ),
    ReservaSemilla(
        clave="reserva:cu09:vigente-con-pago-pendiente",
        clave_evento="evento:cu09-cierre-y-expiracion",
        clave_localidad="localidad:cu09-cierre-y-expiracion:platea",
        comprador_documento="1053800001",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 15, 18, 49),
        expira_en_bogota=(2026, 12, 15, 18, 59),
        estado_pago="pendiente",
        proveedor_pasarela="simulada_a",
        referencia_externa="REF-A-DEMO-901",
    ),
    ReservaSemilla(
        clave="reserva:cu09:vigente-sia-4-boletas",
        clave_evento="evento:cu09-cierre-y-expiracion",
        clave_localidad="localidad:cu09-cierre-y-expiracion:platea",
        comprador_documento="1053800101",
        cantidad=4,
        monto_total_cop=Decimal("157500"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 15, 18, 49),
        expira_en_bogota=(2026, 12, 15, 18, 59),
        aplico_descuento_sia=True,
        porcentaje_descuento_sia=Decimal("50"),
    ),
    ReservaSemilla(
        clave="reserva:cu09:vigente-cierre-inicio",
        clave_evento="evento:cu09-cierre-y-expiracion",
        clave_localidad="localidad:cu09-cierre-y-expiracion:platea",
        comprador_documento="1053800003",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 15, 18, 55),
        expira_en_bogota=(2026, 12, 15, 19, 5),
    ),
    ReservaSemilla(
        clave="reserva:cu09:confirmada-intacta",
        clave_evento="evento:cu09-cierre-y-expiracion",
        clave_localidad="localidad:cu09-cierre-y-expiracion:platea",
        comprador_documento="1053800102",
        cantidad=1,
        monto_total_cop=Decimal("45000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 15, 18, 40),
        expira_en_bogota=(2026, 12, 15, 18, 50),
        estado_pago="aprobado",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("45000"),
    ),
    ReservaSemilla(
        clave="reserva:cu09:anulada-intacta",
        clave_evento="evento:cu09-cierre-y-expiracion",
        clave_localidad="localidad:cu09-cierre-y-expiracion:platea",
        comprador_documento="1053800004",
        cantidad=1,
        monto_total_cop=Decimal("45000"),
        estado="anulada",
        creada_en_bogota=(2026, 12, 15, 18, 40),
        expira_en_bogota=(2026, 12, 15, 18, 50),
    ),
    # Escenarios semilla CU-10: evento publicado cancelable con reservas vigentes, pagadas
    # (simulada_a / simulada_b), gratuita de 0 COP sin pago y vigente con pago pendiente
    ReservaSemilla(
        clave="reserva:cu10:vigente-sin-pago",
        clave_evento="evento:cu10-cancelable",
        clave_localidad="localidad:cu10-cancelable:platea",
        comprador_documento="1053800001",
        cantidad=1,
        monto_total_cop=Decimal("30000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 10, 14, 55),
        expira_en_bogota=(2026, 12, 10, 15, 5),
    ),
    ReservaSemilla(
        clave="reserva:cu10:confirmada-pago-a",
        clave_evento="evento:cu10-cancelable",
        clave_localidad="localidad:cu10-cancelable:platea",
        comprador_documento="1053800101",
        cantidad=2,
        monto_total_cop=Decimal("60000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 9, 10, 0),
        expira_en_bogota=(2026, 12, 9, 10, 10),
        estado_pago="aprobado",
        proveedor_pasarela="simulada_a",
        referencia_externa="REF-A-1001",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("30000"),
    ),
    ReservaSemilla(
        clave="reserva:cu10:confirmada-pago-b",
        clave_evento="evento:cu10-cancelable",
        clave_localidad="localidad:cu10-cancelable:balcon",
        comprador_documento="1053800102",
        cantidad=2,
        monto_total_cop=Decimal("90000"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 9, 11, 0),
        expira_en_bogota=(2026, 12, 9, 11, 10),
        estado_pago="aprobado",
        proveedor_pasarela="simulada_b",
        referencia_externa="REF-B-1002",
        emitir_boletas=True,
        precio_boleta_cop=Decimal("45000"),
    ),
    ReservaSemilla(
        clave="reserva:cu10:confirmada-gratuita",
        clave_evento="evento:cu10-cancelable",
        clave_localidad="localidad:cu10-cancelable:entrada-libre",
        comprador_documento="1053800103",
        cantidad=2,
        monto_total_cop=Decimal("0"),
        estado="confirmada",
        creada_en_bogota=(2026, 12, 9, 12, 0),
        expira_en_bogota=(2026, 12, 9, 12, 10),
        emitir_boletas=True,
        precio_boleta_cop=Decimal("0"),
    ),
    ReservaSemilla(
        clave="reserva:cu10:vigente-pago-pendiente",
        clave_evento="evento:cu10-cancelable",
        clave_localidad="localidad:cu10-cancelable:platea",
        comprador_documento="1053800002",
        cantidad=1,
        monto_total_cop=Decimal("30000"),
        estado="vigente",
        creada_en_bogota=(2026, 12, 10, 14, 55),
        expira_en_bogota=(2026, 12, 10, 15, 5),
        estado_pago="pendiente",
        proveedor_pasarela="simulada_a",
        referencia_externa="REF-A-1003",
    ),
)

_PERFILES_SIA_DEMO: Final[dict[str, EstadoVinculacionSIA]] = dict(VINCULACIONES_SIA_DEMO)


def construir_sia_simulado_demo(*, simular_falla: bool = False) -> SIASimulado:
    """Construye una instancia de SIASimulado cargada con los perfiles demo UCaldas (CU-05)."""
    return SIASimulado(vinculaciones=_PERFILES_SIA_DEMO, simular_falla=simular_falla)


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


def _asegurar_compradores(conn: Connection[DictRow]) -> int:
    parametros = [
        (comprador.documento, comprador.correo, comprador.celular)
        for comprador in _COMPRADORES_SEMILLA
    ]
    with conn.cursor() as cursor:
        cursor.executemany(_SQL_UPSERT_COMPRADOR, parametros)
    return len(_COMPRADORES_SEMILLA)


def _insertar_reserva_y_derivados(
    conn: Connection[DictRow],
    semilla: ReservaSemilla,
) -> tuple[int, int, int]:
    reserva_id = _uuid_demo(semilla.clave)
    evento_id = _uuid_demo(semilla.clave_evento)
    localidad_id = _uuid_demo(semilla.clave_localidad)
    creada_en = _fecha_bogota_a_utc(semilla.creada_en_bogota)
    expira_en = _fecha_bogota_a_utc(semilla.expira_en_bogota)

    fila_reserva = conn.execute(
        _SQL_INSERTAR_RESERVA_IDEMPOTENTE,
        (
            reserva_id,
            evento_id,
            localidad_id,
            semilla.comprador_documento,
            semilla.cantidad,
            semilla.monto_total_cop,
            semilla.aplico_descuento_sia,
            semilla.porcentaje_descuento_sia,
            semilla.estado,
            creada_en,
            expira_en,
        ),
    ).fetchone()
    reservas_creadas = 1 if fila_reserva is not None else 0

    pago_id: UUID | None = None
    pagos_creados = 0
    if semilla.estado_pago is not None:
        pago_id = _uuid_demo(f"{semilla.clave}:pago")
        referencia_externa = (
            semilla.referencia_externa or f"DEMO-REF-{pago_id.hex[:12].upper()}"
        )
        fila_pago = conn.execute(
            _SQL_INSERTAR_PAGO_IDEMPOTENTE,
            (
                pago_id,
                reserva_id,
                semilla.proveedor_pasarela,
                referencia_externa,
                semilla.monto_total_cop,
                semilla.estado_pago,
                creada_en,
                creada_en,
            ),
        ).fetchone()
        if fila_pago is not None:
            pagos_creados = 1

    boletas_creadas = 0
    if semilla.emitir_boletas:
        precio_boleta = (
            semilla.precio_boleta_cop
            if semilla.precio_boleta_cop is not None
            else Decimal("0")
        )
        for indice in range(1, semilla.cantidad + 1):
            boleta_clave = f"{semilla.clave}:boleta:{indice}"
            boleta_id = _uuid_demo(boleta_clave)
            codigo = _uuid_demo(f"codigo:{boleta_clave}").hex
            qr_contenido = f"boleta:{codigo}|evento:{evento_id}|localidad:{localidad_id}"
            tiene_descuento = semilla.boleta_con_descuento_sia and indice == 1
            precio_pagado = (
                semilla.precio_boleta_descuento_cop
                if tiene_descuento and semilla.precio_boleta_descuento_cop is not None
                else precio_boleta
            )
            fila_boleta = conn.execute(
                _SQL_INSERTAR_BOLETA_IDEMPOTENTE,
                (
                    boleta_id,
                    codigo,
                    evento_id,
                    localidad_id,
                    reserva_id,
                    pago_id,
                    semilla.comprador_documento,
                    precio_pagado,
                    tiene_descuento,
                    qr_contenido,
                    _QR_PNG_BASE64_DEMO,
                    "PNG",
                    creada_en,
                ),
            ).fetchone()
            if fila_boleta is not None:
                boletas_creadas += 1

    return reservas_creadas, pagos_creados, boletas_creadas


def cargar_datos_demo(conexion: ConexionPostgres | None = None) -> ResultadoCargaDemo:
    """Carga de forma idempotente los organizadores, eventos y movimientos semilla en PostgreSQL."""
    if conexion is None:
        cargar_variables_entorno()
        conexion_activa = ConexionPostgres.desde_entorno()
    else:
        conexion_activa = conexion

    eventos_creados = 0
    eventos_existentes = 0
    localidades_creadas = 0
    reservas_creadas = 0
    pagos_creados = 0
    boletas_creadas = 0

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

        compradores_sincronizados = _asegurar_compradores(conn)
        for reserva_semilla in _RESERVAS_SEMILLA:
            r_creadas, p_creados, b_creadas = _insertar_reserva_y_derivados(conn, reserva_semilla)
            reservas_creadas += r_creadas
            pagos_creados += p_creados
            boletas_creadas += b_creadas

    sia_demo = construir_sia_simulado_demo()
    return ResultadoCargaDemo(
        organizadores=tuple(organizadores_por_correo.values()),
        eventos_creados=eventos_creados,
        eventos_existentes=eventos_existentes,
        localidades_creadas=localidades_creadas,
        compradores_sincronizados=compradores_sincronizados,
        reservas_creadas=reservas_creadas,
        pagos_creados=pagos_creados,
        boletas_creadas=boletas_creadas,
        perfiles_sia_disponibles=len(sia_demo.listar_vinculaciones()),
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
    print(
        "Resumen de cartelera/reservas: "
        f"compradores={resultado.compradores_sincronizados}, "
        f"reservas_creadas={resultado.reservas_creadas}, "
        f"pagos_creados={resultado.pagos_creados}, "
        f"boletas_creadas={resultado.boletas_creadas}."
    )
    print(
        "Perfiles SIA simulado disponibles: "
        f"total={resultado.perfiles_sia_disponibles}"
    )
    print(
        "  - Estudiantes (50%): 1053800101 (semilla), "
        "1053800201 (estudiante.demo@ucaldas.edu.co / 3005552101, 0 reservas), "
        "1053800301 (libre)"
    )
    print(
        "  - Egresados (30%): 1053800102 (semilla), "
        "1053800202 (egresado.demo@ucaldas.edu.co / 3112222102, 0 reservas), "
        "1053800302 (libre)"
    )
    print(
        "  - Estudiante + Egresado / Ambos (aplica 50%): 1053800103 (semilla), "
        "1053800203 (doble.demo@ucaldas.edu.co / 3123332103, 0 reservas), "
        "1053800303 (libre)"
    )
    print(
        "  - Público general (0%): 1053800001..1053800004 (semilla), "
        "1053800204 (publico.demo@correo.com / 3154442104, 0 reservas), "
        "1053800304 o cualquier documento no vinculado"
    )
    print("Reservas semilla de prueba para pagos (CU-06):")
    for clave_cu06 in (
        "reserva:cu06:vigente-pagable",
        "reserva:cu06:vigente-gratuita",
        "reserva:cu06:vigente-descuento-sia",
        "reserva:cu06:vigente-rechazada",
        "reserva:cu06:vigente-pendiente",
        "reserva:cu06:confirmada-aprobada",
        "reserva:cu06:anulada",
        "reserva:cu06:reembolsada",
        "reserva:cu06:proxima-inicio",
        "reserva:cu06:proxima-inicio-pendiente",
        "reserva:cu06:evento-cancelado",
    ):
        rid = _uuid_demo(clave_cu06)
        extra = ""
        if "pendiente" in clave_cu06:
            pid = _uuid_demo(f"{clave_cu06}:pago")
            extra = f" (ref=DEMO-REF-{pid.hex[:12].upper()})"
        print(f"  - {clave_cu06}: id={rid}{extra}")
    print("Pagos semilla pendientes para confirmación tardía (CU-07):")
    for clave_cu07 in (
        "reserva:cu07:tardia-con-cupo",
        "reserva:cu07:tardia-sia-ok",
        "reserva:cu07:tardia-sin-cupo",
        "reserva:cu07:tardia-sin-cupo-b",
        "reserva:cu07:tardia-excede-tope",
        "reserva:cu07:tardia-conflicto-sia",
        "reserva:cu07:tardia-evento-cancelado",
    ):
        semilla_cu07 = next(r for r in _RESERVAS_SEMILLA if r.clave == clave_cu07)
        print(
            f"  - {clave_cu07}: id={_uuid_demo(clave_cu07)} "
            f"({semilla_cu07.proveedor_pasarela}, {semilla_cu07.referencia_externa})"
        )
    print("Reservas semilla temporales para expiración y cierre de ventas (CU-09 / EAC-03):")
    for clave_cu09 in (
        "reserva:gala-folclorica:vigente-eac03",
        "reserva:cu09:vigente-sin-pago",
        "reserva:cu09:vigente-con-pago-pendiente",
        "reserva:cu09:vigente-sia-4-boletas",
        "reserva:cu09:vigente-cierre-inicio",
        "reserva:cu09:confirmada-intacta",
        "reserva:cu09:anulada-intacta",
    ):
        semilla_cu09 = next(r for r in _RESERVAS_SEMILLA if r.clave == clave_cu09)
        extra_cu09 = (
            f" (pago={semilla_cu09.estado_pago}, ref={semilla_cu09.referencia_externa})"
            if semilla_cu09.referencia_externa
            else ""
        )
        print(f"  - {clave_cu09}: id={_uuid_demo(clave_cu09)}{extra_cu09}")
    print("Evento semilla cancelable y reservas para cancelación de evento (CU-10):")
    print(
        "  - evento:cu10-cancelable (Gala Cancelable CU-10, publicado, cultura@ucaldas.edu.co): "
        f"id={_uuid_demo('evento:cu10-cancelable')}"
    )
    for clave_cu10 in (
        "reserva:cu10:vigente-sin-pago",
        "reserva:cu10:confirmada-pago-a",
        "reserva:cu10:confirmada-pago-b",
        "reserva:cu10:confirmada-gratuita",
        "reserva:cu10:vigente-pago-pendiente",
    ):
        semilla_cu10 = next(r for r in _RESERVAS_SEMILLA if r.clave == clave_cu10)
        extra_cu10 = (
            f" (pago={semilla_cu10.estado_pago}, {semilla_cu10.proveedor_pasarela}, "
            f"ref={semilla_cu10.referencia_externa})"
            if semilla_cu10.referencia_externa
            else ""
        )
        print(f"  - {clave_cu10}: id={_uuid_demo(clave_cu10)}{extra_cu10}")


if __name__ == "__main__":
    main()
