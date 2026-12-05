"""Validación puntual de concurrencia para reservas temporales y unicidad SIA (EAC-01, ADR-002)."""

import argparse
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Final
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import UUID, uuid5

_RAIZ_REPOSITORIO: Final[Path] = Path(__file__).resolve().parents[2]
_DIRECTORIO_BACKEND: Final[Path] = _RAIZ_REPOSITORIO / "src" / "backend"
if str(_DIRECTORIO_BACKEND) not in sys.path:
    sys.path.insert(0, str(_DIRECTORIO_BACKEND))

from psycopg import Connection  # noqa: E402
from psycopg.rows import DictRow  # noqa: E402

from src.adapters.out.persistence import ConexionPostgres  # noqa: E402
from src.config.bootstrap import cargar_variables_entorno  # noqa: E402

_NAMESPACE_CONCURRENCIA: Final[UUID] = uuid5(
    UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8"),
    "taquilla.ucaldas.edu.co/concurrencia-cu04",
)
_ORGANIZADOR_CORREO: Final[str] = "cultura@ucaldas.edu.co"
_EVENTO_CUPOS_ID: Final[UUID] = uuid5(_NAMESPACE_CONCURRENCIA, "evento:cupos")
_LOC_CUPOS_ID: Final[UUID] = uuid5(_NAMESPACE_CONCURRENCIA, "localidad:cupos:platea")
_EVENTO_TOPE_ID: Final[UUID] = uuid5(_NAMESPACE_CONCURRENCIA, "evento:tope")
_LOC_TOPE_PLATEA_ID: Final[UUID] = uuid5(_NAMESPACE_CONCURRENCIA, "localidad:tope:platea")
_LOC_TOPE_BALCON_ID: Final[UUID] = uuid5(_NAMESPACE_CONCURRENCIA, "localidad:tope:balcon")
_EVENTO_SIA_ID: Final[UUID] = uuid5(_NAMESPACE_CONCURRENCIA, "evento:sia")
_LOC_SIA_PLATEA_ID: Final[UUID] = uuid5(_NAMESPACE_CONCURRENCIA, "localidad:sia:platea")
_LOC_SIA_BALCON_ID: Final[UUID] = uuid5(_NAMESPACE_CONCURRENCIA, "localidad:sia:balcon")
_DOCUMENTO_ESTUDIANTE_SIA: Final[str] = "1053800101"
_CORREO_ESTUDIANTE_SIA: Final[str] = "est@ucaldas.edu.co"
_CELULAR_ESTUDIANTE_SIA: Final[str] = "3005551122"
_QR_PNG_BASE64_TEST: Final[str] = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


@dataclass(frozen=True)
class RespuestaHTTP:
    """Resultado de una solicitud HTTP individual disparada en paralelo."""

    indice: int
    documento: str
    localidad_id: UUID
    codigo_http: int
    codigo_error: str | None
    detalle: str | None
    duracion_segundos: float
    cuerpo: dict[str, Any]


@dataclass(frozen=True)
class EscenarioConcurrencia:
    """Datos preparados en PostgreSQL para ejecutar las pruebas concurrentes."""

    evento_cupos_id: UUID
    localidad_cupos_id: UUID
    evento_tope_id: UUID
    localidad_tope_platea_id: UUID
    localidad_tope_balcon_id: UUID
    evento_sia_id: UUID
    localidad_sia_platea_id: UUID
    localidad_sia_balcon_id: UUID
    ahora_referencia_utc: datetime


def _obtener_json_http(url: str, timeout: float) -> tuple[int, dict[str, Any] | list[Any] | None]:
    peticion = Request(url=url, method="GET", headers={"Accept": "application/json"})
    try:
        with urlopen(peticion, timeout=timeout) as respuesta:
            carga = json.loads(respuesta.read().decode("utf-8"))
            if isinstance(carga, (dict, list)):
                return respuesta.status, carga
            return respuesta.status, None
    except HTTPError as exc:
        return exc.code, None


def _post_json_http(
    url: str,
    carga: dict[str, Any],
    timeout: float,
) -> tuple[int, dict[str, Any], float]:
    cuerpo_bytes = json.dumps(carga).encode("utf-8")
    peticion = Request(
        url=url,
        data=cuerpo_bytes,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    inicio = time.perf_counter()
    try:
        with urlopen(peticion, timeout=timeout) as respuesta:
            duracion = time.perf_counter() - inicio
            contenido = json.loads(respuesta.read().decode("utf-8"))
            datos = contenido if isinstance(contenido, dict) else {}
            return respuesta.status, datos, duracion
    except HTTPError as exc:
        duracion = time.perf_counter() - inicio
        texto = exc.read().decode("utf-8", errors="replace")
        try:
            contenido_error = json.loads(texto)
            datos_error = contenido_error if isinstance(contenido_error, dict) else {"detail": texto}
        except json.JSONDecodeError:
            datos_error = {"detail": texto}
        return exc.code, datos_error, duracion


def _verificar_servidor_y_reloj(base_url: str, timeout: float) -> datetime:
    url_cartelera = f"{base_url}/api/comprador/cartelera"
    try:
        codigo, _ = _obtener_json_http(url_cartelera, timeout=timeout)
    except URLError as exc:
        raise RuntimeError(
            f"No fue posible conectar con el backend en '{base_url}'. "
            "Asegúrate de iniciar Uvicorn antes de ejecutar este script."
        ) from exc
    if codigo != 200:
        raise RuntimeError(f"El endpoint '{url_cartelera}' respondió HTTP {codigo} en lugar de 200.")

    ahora_utc = datetime.now(timezone.utc)
    try:
        codigo_reloj, estado_reloj = _obtener_json_http(f"{base_url}/api/demo/reloj", timeout=timeout)
        if codigo_reloj == 200 and isinstance(estado_reloj, dict):
            valor_utc = estado_reloj.get("fecha_hora_utc")
            if isinstance(valor_utc, str):
                instante_demo = datetime.fromisoformat(valor_utc)
                if instante_demo.tzinfo is None:
                    instante_demo = instante_demo.replace(tzinfo=timezone.utc)
                if instante_demo > ahora_utc:
                    ahora_utc = instante_demo
    except (URLError, ValueError):
        pass
    return ahora_utc


def _asegurar_organizador(conn: Connection[DictRow]) -> UUID:
    fila = conn.execute(
        "SELECT id FROM organizadores WHERE correo = %s",
        (_ORGANIZADOR_CORREO,),
    ).fetchone()
    if fila is not None:
        valor_id = fila["id"]
        return valor_id if isinstance(valor_id, UUID) else UUID(str(valor_id))

    organizador_id = uuid5(_NAMESPACE_CONCURRENCIA, f"organizador:{_ORGANIZADOR_CORREO}")
    conn.execute(
        """
        INSERT INTO organizadores (id, nombre, correo)
        VALUES (%s, %s, %s)
        ON CONFLICT (correo) DO NOTHING
        """,
        (organizador_id, "Oficina de Cultura UCaldas", _ORGANIZADOR_CORREO),
    )
    fila_creada = conn.execute(
        "SELECT id FROM organizadores WHERE correo = %s",
        (_ORGANIZADOR_CORREO,),
    ).fetchone()
    if fila_creada is None:
        raise RuntimeError("No fue posible obtener o registrar el organizador para la prueba.")
    valor = fila_creada["id"]
    return valor if isinstance(valor, UUID) else UUID(str(valor))


def _asegurar_comprador(conn: Connection[DictRow], documento: str, correo: str, celular: str) -> None:
    conn.execute(
        """
        INSERT INTO compradores (documento, correo, celular)
        VALUES (%s, %s, %s)
        ON CONFLICT (documento) DO UPDATE
        SET correo = EXCLUDED.correo,
            celular = EXCLUDED.celular
        """,
        (documento, correo, celular),
    )


def _limpiar_movimientos_evento(conn: Connection[DictRow], evento_id: UUID) -> None:
    conn.execute("DELETE FROM boletas WHERE evento_id = %s", (evento_id,))
    conn.execute(
        """
        DELETE FROM pagos
        WHERE reserva_id IN (SELECT id FROM reservas WHERE evento_id = %s)
        """,
        (evento_id,),
    )
    conn.execute("DELETE FROM reservas WHERE evento_id = %s", (evento_id,))


def _preparar_datos_concurrencia(
    conexion: ConexionPostgres,
    ahora_referencia_utc: datetime,
) -> EscenarioConcurrencia:
    fecha_inicio_eventos = (ahora_referencia_utc + timedelta(days=15)).replace(
        second=0,
        microsecond=0,
    )
    creada_semilla = (ahora_referencia_utc - timedelta(days=1)).replace(
        second=0,
        microsecond=0,
    )
    expira_semilla = creada_semilla + timedelta(minutes=10)

    with conexion.transaccion() as conn:
        organizador_id = _asegurar_organizador(conn)

        for evento_id, nombre in (
            (_EVENTO_CUPOS_ID, "Validación Concurrencia Cupos EAC-01"),
            (_EVENTO_TOPE_ID, "Validación Concurrencia Tope EAC-01"),
            (_EVENTO_SIA_ID, "Validación Concurrencia SIA EAC-01"),
        ):
            conn.execute(
                """
                INSERT INTO eventos (id, organizador_id, nombre, fecha_hora_inicio, lugar, estado)
                VALUES (%s, %s, %s, %s, %s, 'publicado')
                ON CONFLICT (id) DO UPDATE
                SET fecha_hora_inicio = EXCLUDED.fecha_hora_inicio,
                    estado = 'publicado'
                """,
                (evento_id, organizador_id, nombre, fecha_inicio_eventos, "Teatro 8 de Junio"),
            )
            _limpiar_movimientos_evento(conn, evento_id)

        for loc_id, evento_id, nombre, aforo, precio in (
            (_LOC_CUPOS_ID, _EVENTO_CUPOS_ID, "Platea", 10, Decimal("45000")),
            (_LOC_TOPE_PLATEA_ID, _EVENTO_TOPE_ID, "Platea", 50, Decimal("45000")),
            (_LOC_TOPE_BALCON_ID, _EVENTO_TOPE_ID, "Balcón", 50, Decimal("25000")),
            (_LOC_SIA_PLATEA_ID, _EVENTO_SIA_ID, "Platea", 50, Decimal("45000")),
            (_LOC_SIA_BALCON_ID, _EVENTO_SIA_ID, "Balcón", 50, Decimal("25000")),
        ):
            conn.execute(
                """
                INSERT INTO localidades (id, evento_id, nombre, aforo, precio_cop)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                (loc_id, evento_id, nombre, aforo, precio),
            )

        for doc_base, correo_base, cel_base in (
            ("99000001", "seed.concurrencia1@correo.com", "3009900001"),
            ("99000002", "seed.concurrencia2@correo.com", "3009900002"),
            ("99000099", "tope.concurrencia@correo.com", "3009900099"),
            (_DOCUMENTO_ESTUDIANTE_SIA, _CORREO_ESTUDIANTE_SIA, _CELULAR_ESTUDIANTE_SIA),
        ):
            _asegurar_comprador(conn, doc_base, correo_base, cel_base)

        for indice_res, documento in enumerate(("99000001", "99000002"), start=1):
            reserva_id = uuid5(_NAMESPACE_CONCURRENCIA, f"reserva:seed:{indice_res}")
            pago_id = uuid5(_NAMESPACE_CONCURRENCIA, f"pago:seed:{indice_res}")
            conn.execute(
                """
                INSERT INTO reservas (
                    id, evento_id, localidad_id, comprador_documento, cantidad,
                    monto_total_cop, aplico_descuento_sia, porcentaje_descuento_sia,
                    estado, creada_en, expira_en
                )
                VALUES (%s, %s, %s, %s, 4, 180000, FALSE, 0, 'confirmada', %s, %s)
                """,
                (reserva_id, _EVENTO_CUPOS_ID, _LOC_CUPOS_ID, documento, creada_semilla, expira_semilla),
            )
            conn.execute(
                """
                INSERT INTO pagos (
                    id, reserva_id, proveedor_pasarela, referencia_externa,
                    monto_cop, estado, creado_en, actualizado_en
                )
                VALUES (%s, %s, 'simulada_a', %s, 180000, 'aprobado', %s, %s)
                """,
                (
                    pago_id,
                    reserva_id,
                    f"CONC-SEED-{pago_id.hex[:12].upper()}",
                    creada_semilla,
                    creada_semilla,
                ),
            )
            for num_boleta in range(1, 5):
                boleta_id = uuid5(
                    _NAMESPACE_CONCURRENCIA,
                    f"boleta:seed:{indice_res}:{num_boleta}",
                )
                codigo = boleta_id.hex
                conn.execute(
                    """
                    INSERT INTO boletas (
                        id, codigo, evento_id, localidad_id, reserva_id, pago_id,
                        comprador_documento, precio_pagado_cop, tiene_descuento_sia,
                        qr_contenido, qr_imagen_base64, qr_formato, emitida_en
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 45000, FALSE, %s, %s, 'PNG', %s)
                    """,
                    (
                        boleta_id,
                        codigo,
                        _EVENTO_CUPOS_ID,
                        _LOC_CUPOS_ID,
                        reserva_id,
                        pago_id,
                        documento,
                        f"boleta:{codigo}",
                        _QR_PNG_BASE64_TEST,
                        creada_semilla,
                    ),
                )

    return EscenarioConcurrencia(
        evento_cupos_id=_EVENTO_CUPOS_ID,
        localidad_cupos_id=_LOC_CUPOS_ID,
        evento_tope_id=_EVENTO_TOPE_ID,
        localidad_tope_platea_id=_LOC_TOPE_PLATEA_ID,
        localidad_tope_balcon_id=_LOC_TOPE_BALCON_ID,
        evento_sia_id=_EVENTO_SIA_ID,
        localidad_sia_platea_id=_LOC_SIA_PLATEA_ID,
        localidad_sia_balcon_id=_LOC_SIA_BALCON_ID,
        ahora_referencia_utc=ahora_referencia_utc,
    )


def _disparar_lote_concurrente(
    base_url: str,
    solicitudes: list[tuple[UUID, UUID, int, str, str, str]],
    timeout: float,
) -> list[RespuestaHTTP]:
    barrera = threading.Barrier(len(solicitudes))
    endpoint = f"{base_url}/api/comprador/reservas"

    def _ejecutar_una(indice: int, datos: tuple[UUID, UUID, int, str, str, str]) -> RespuestaHTTP:
        evento_id, localidad_id, cantidad, documento, correo, celular = datos
        carga = {
            "evento_id": str(evento_id),
            "localidad_id": str(localidad_id),
            "cantidad": cantidad,
            "documento": documento,
            "correo": correo,
            "celular": celular,
        }
        barrera.wait(timeout=timeout)
        codigo_http, cuerpo, duracion = _post_json_http(endpoint, carga, timeout=timeout)
        codigo_error = cuerpo.get("codigo")
        detalle = cuerpo.get("detail")
        return RespuestaHTTP(
            indice=indice,
            documento=documento,
            localidad_id=localidad_id,
            codigo_http=codigo_http,
            codigo_error=str(codigo_error) if codigo_error is not None else None,
            detalle=str(detalle) if detalle is not None else None,
            duracion_segundos=duracion,
            cuerpo=cuerpo,
        )

    with ThreadPoolExecutor(max_workers=len(solicitudes)) as pool:
        futuros = [pool.submit(_ejecutar_una, idx, item) for idx, item in enumerate(solicitudes, start=1)]
        return [futuro.result() for futuro in futuros]


def _validar_prueba_cupos(
    base_url: str,
    conexion: ConexionPostgres,
    escenario: EscenarioConcurrencia,
    num_solicitudes: int,
    timeout: float,
) -> bool:
    solicitudes: list[tuple[UUID, UUID, int, str, str, str]] = [
        (
            escenario.evento_cupos_id,
            escenario.localidad_cupos_id,
            2,
            f"990001{idx:02d}",
            f"concurrente{idx}@correo.com",
            f"3009901{idx:03d}",
        )
        for idx in range(1, num_solicitudes + 1)
    ]

    respuestas = _disparar_lote_concurrente(base_url, solicitudes, timeout=timeout)
    creadas = [r for r in respuestas if r.codigo_http == 201]
    conflictos_cupo = [
        r for r in respuestas if r.codigo_http == 409 and r.codigo_error == "cupo_insuficiente"
    ]
    inesperadas = [
        r for r in respuestas if r not in creadas and r not in conflictos_cupo
    ]
    duracion_max = max(r.duracion_segundos for r in respuestas)

    with conexion.transaccion() as conn:
        fila_aforo = conn.execute(
            "SELECT aforo FROM localidades WHERE id = %s",
            (escenario.localidad_cupos_id,),
        ).fetchone()
        fila_boletas = conn.execute(
            "SELECT COALESCE(COUNT(*), 0) AS total FROM boletas WHERE localidad_id = %s",
            (escenario.localidad_cupos_id,),
        ).fetchone()
        fila_reservas = conn.execute(
            """
            SELECT COALESCE(SUM(cantidad), 0) AS total
            FROM reservas
            WHERE localidad_id = %s AND estado = 'vigente'
            """,
            (escenario.localidad_cupos_id,),
        ).fetchone()

    aforo = int(fila_aforo["aforo"]) if fila_aforo else 0
    boletas_emitidas = int(fila_boletas["total"]) if fila_boletas else 0
    cupos_vigentes = int(fila_reservas["total"]) if fila_reservas else 0
    total_ocupado = boletas_emitidas + cupos_vigentes

    codigo_detalle, detalle_evento = _obtener_json_http(
        f"{base_url}/api/comprador/cartelera/{escenario.evento_cupos_id}",
        timeout=timeout,
    )
    cupo_api = -1
    if codigo_detalle == 200 and isinstance(detalle_evento, dict):
        localidades_api = detalle_evento.get("localidades", [])
        if isinstance(localidades_api, list) and localidades_api:
            primera = localidades_api[0]
            if isinstance(primera, dict) and isinstance(primera.get("cupo_disponible"), int):
                cupo_api = primera["cupo_disponible"]

    ok = (
        len(creadas) == 1
        and len(conflictos_cupo) == num_solicitudes - 1
        and len(inesperadas) == 0
        and boletas_emitidas == 8
        and cupos_vigentes == 2
        and total_ocupado == aforo
        and cupo_api == 0
    )

    print("\n[Prueba 1 - EAC-01] Cero sobreventa sobre los últimos 2 cupos disponibles:")
    print(
        f"  Solicitudes={num_solicitudes} x 2 boletas | "
        f"201={len(creadas)} | 409(cupo_insuficiente)={len(conflictos_cupo)} | "
        f"inesperadas={len(inesperadas)} | max_latencia={duracion_max:.3f}s"
    )
    print(
        f"  BD PostgreSQL -> aforo={aforo}, boletas_emitidas={boletas_emitidas}, "
        f"reservas_vigentes={cupos_vigentes}, total_ocupado={total_ocupado}, "
        f"cupo_disponible_api={cupo_api}"
    )
    if inesperadas:
        for err in inesperadas:
            print(f"  ERROR inesperado #{err.indice}: HTTP {err.codigo_http} ({err.detalle})")
    return ok


def _validar_prueba_unicidad_sia(
    base_url: str,
    conexion: ConexionPostgres,
    escenario: EscenarioConcurrencia,
    timeout: float,
) -> bool:
    solicitudes: list[tuple[UUID, UUID, int, str, str, str]] = [
        (
            escenario.evento_sia_id,
            escenario.localidad_sia_platea_id,
            2,
            _DOCUMENTO_ESTUDIANTE_SIA,
            _CORREO_ESTUDIANTE_SIA,
            _CELULAR_ESTUDIANTE_SIA,
        ),
        (
            escenario.evento_sia_id,
            escenario.localidad_sia_balcon_id,
            2,
            _DOCUMENTO_ESTUDIANTE_SIA,
            _CORREO_ESTUDIANTE_SIA,
            _CELULAR_ESTUDIANTE_SIA,
        ),
    ]

    respuestas = _disparar_lote_concurrente(base_url, solicitudes, timeout=timeout)
    creadas = [r for r in respuestas if r.codigo_http == 201]
    inesperadas = [r for r in respuestas if r not in creadas]
    duracion_max = max(r.duracion_segundos for r in respuestas)

    with conexion.transaccion() as conn:
        filas = conn.execute(
            """
            SELECT
                localidad_id,
                cantidad,
                monto_total_cop,
                aplico_descuento_sia,
                porcentaje_descuento_sia
            FROM reservas
            WHERE evento_id = %s
              AND comprador_documento = %s
              AND estado = 'vigente'
            """,
            (escenario.evento_sia_id, _DOCUMENTO_ESTUDIANTE_SIA),
        ).fetchall()

    total_boletas = sum(int(f["cantidad"]) for f in filas)
    con_descuento = [f for f in filas if bool(f["aplico_descuento_sia"])]
    sin_descuento = [f for f in filas if not bool(f["aplico_descuento_sia"])]

    tarifas_validas = False
    if len(con_descuento) == 1 and len(sin_descuento) == 1:
        fila_desc = con_descuento[0]
        fila_sin = sin_descuento[0]
        loc_desc = (
            fila_desc["localidad_id"]
            if isinstance(fila_desc["localidad_id"], UUID)
            else UUID(str(fila_desc["localidad_id"]))
        )
        pct_desc = Decimal(str(fila_desc["porcentaje_descuento_sia"]))
        pct_sin = Decimal(str(fila_sin["porcentaje_descuento_sia"]))
        monto_desc = Decimal(str(fila_desc["monto_total_cop"]))
        monto_sin = Decimal(str(fila_sin["monto_total_cop"]))
        if pct_desc == Decimal("50") and pct_sin == Decimal("0"):
            if loc_desc == escenario.localidad_sia_platea_id:
                tarifas_validas = monto_desc == Decimal("67500") and monto_sin == Decimal("50000")
            elif loc_desc == escenario.localidad_sia_balcon_id:
                tarifas_validas = monto_desc == Decimal("37500") and monto_sin == Decimal("90000")

    ok = (
        len(creadas) == 2
        and len(inesperadas) == 0
        and total_boletas == 4
        and len(con_descuento) == 1
        and len(sin_descuento) == 1
        and tarifas_validas
    )

    print("\n[Prueba 3 - EAC-01 / CU-05] Unicidad concurrente del descuento institucional SIA:")
    print(
        f"  Solicitudes=2 x 2 boletas (Platea 45000 + Balcón 25000, doc={_DOCUMENTO_ESTUDIANTE_SIA}) | "
        f"201={len(creadas)} | inesperadas={len(inesperadas)} | max_latencia={duracion_max:.3f}s"
    )
    print(
        f"  BD PostgreSQL -> total_boletas={total_boletas}, "
        f"reservas_con_descuento_sia={len(con_descuento)} (esperado=1), "
        f"reservas_sin_descuento_sia={len(sin_descuento)} (esperado=1), "
        f"tarifas_validas={tarifas_validas}"
    )
    if inesperadas:
        for err in inesperadas:
            print(f"  ERROR inesperado #{err.indice}: HTTP {err.codigo_http} ({err.detalle})")
    return ok


def _validar_prueba_tope_comprador(
    base_url: str,
    conexion: ConexionPostgres,
    escenario: EscenarioConcurrencia,
    timeout: float,
) -> bool:
    solicitudes: list[tuple[UUID, UUID, int, str, str, str]] = [
        (
            escenario.evento_tope_id,
            escenario.localidad_tope_platea_id,
            3,
            "99000099",
            "tope.concurrencia@correo.com",
            "3009900099",
        ),
        (
            escenario.evento_tope_id,
            escenario.localidad_tope_balcon_id,
            3,
            "99000099",
            "tope.concurrencia@correo.com",
            "3009900099",
        ),
    ]

    respuestas = _disparar_lote_concurrente(base_url, solicitudes, timeout=timeout)
    creadas = [r for r in respuestas if r.codigo_http == 201]
    conflictos_tope = [
        r
        for r in respuestas
        if r.codigo_http == 409 and r.codigo_error == "limite_boletas_comprador"
    ]
    inesperadas = [
        r for r in respuestas if r not in creadas and r not in conflictos_tope
    ]
    duracion_max = max(r.duracion_segundos for r in respuestas)

    with conexion.transaccion() as conn:
        fila_acumulado = conn.execute(
            """
            SELECT COALESCE(SUM(cantidad), 0) AS total
            FROM reservas
            WHERE evento_id = %s AND comprador_documento = '99000099' AND estado = 'vigente'
            """,
            (escenario.evento_tope_id,),
        ).fetchone()

    acumulado_bd = int(fila_acumulado["total"]) if fila_acumulado else 0
    ok = (
        len(creadas) == 1
        and len(conflictos_tope) == 1
        and len(inesperadas) == 0
        and acumulado_bd == 3
    )

    print("\n[Prueba 2 - EAC-01] Tope acumulado de 4 boletas por comprador y evento:")
    print(
        f"  Solicitudes=2 x 3 boletas (Platea + Balcón) | "
        f"201={len(creadas)} | 409(limite_boletas_comprador)={len(conflictos_tope)} | "
        f"inesperadas={len(inesperadas)} | max_latencia={duracion_max:.3f}s"
    )
    print(f"  BD PostgreSQL -> acumulado_comprador_evento={acumulado_bd} (límite=4)")
    if inesperadas:
        for err in inesperadas:
            print(f"  ERROR inesperado #{err.indice}: HTTP {err.codigo_http} ({err.detalle})")
    return ok


def _validar_prueba_unicidad_sia(
    base_url: str,
    conexion: ConexionPostgres,
    escenario: EscenarioConcurrencia,
    timeout: float,
) -> bool:
    solicitudes: list[tuple[UUID, UUID, int, str, str, str]] = [
        (
            escenario.evento_sia_id,
            escenario.localidad_sia_platea_id,
            2,
            _DOCUMENTO_ESTUDIANTE_SIA,
            _CORREO_ESTUDIANTE_SIA,
            _CELULAR_ESTUDIANTE_SIA,
        ),
        (
            escenario.evento_sia_id,
            escenario.localidad_sia_balcon_id,
            2,
            _DOCUMENTO_ESTUDIANTE_SIA,
            _CORREO_ESTUDIANTE_SIA,
            _CELULAR_ESTUDIANTE_SIA,
        ),
    ]

    respuestas = _disparar_lote_concurrente(base_url, solicitudes, timeout=timeout)
    creadas = [r for r in respuestas if r.codigo_http == 201]
    inesperadas = [r for r in respuestas if r not in creadas]
    duracion_max = max(r.duracion_segundos for r in respuestas)

    with conexion.transaccion() as conn:
        filas = conn.execute(
            """
            SELECT
                localidad_id,
                cantidad,
                monto_total_cop,
                aplico_descuento_sia,
                porcentaje_descuento_sia
            FROM reservas
            WHERE evento_id = %s
              AND comprador_documento = %s
              AND estado = 'vigente'
            """,
            (escenario.evento_sia_id, _DOCUMENTO_ESTUDIANTE_SIA),
        ).fetchall()

    total_boletas = sum(int(f["cantidad"]) for f in filas)
    con_descuento = [f for f in filas if bool(f["aplico_descuento_sia"])]
    sin_descuento = [f for f in filas if not bool(f["aplico_descuento_sia"])]

    tarifas_validas = False
    if len(con_descuento) == 1 and len(sin_descuento) == 1:
        fila_desc = con_descuento[0]
        fila_sin = sin_descuento[0]
        loc_desc = (
            fila_desc["localidad_id"]
            if isinstance(fila_desc["localidad_id"], UUID)
            else UUID(str(fila_desc["localidad_id"]))
        )
        pct_desc = Decimal(str(fila_desc["porcentaje_descuento_sia"]))
        pct_sin = Decimal(str(fila_sin["porcentaje_descuento_sia"]))
        monto_desc = Decimal(str(fila_desc["monto_total_cop"]))
        monto_sin = Decimal(str(fila_sin["monto_total_cop"]))
        if pct_desc == Decimal("50") and pct_sin == Decimal("0"):
            if loc_desc == escenario.localidad_sia_platea_id:
                tarifas_validas = monto_desc == Decimal("67500") and monto_sin == Decimal("50000")
            elif loc_desc == escenario.localidad_sia_balcon_id:
                tarifas_validas = monto_desc == Decimal("37500") and monto_sin == Decimal("90000")

    ok = (
        len(creadas) == 2
        and len(inesperadas) == 0
        and total_boletas == 4
        and len(con_descuento) == 1
        and len(sin_descuento) == 1
        and tarifas_validas
    )

    print("\n[Prueba 3 - EAC-01 / CU-05] Unicidad concurrente del descuento institucional SIA:")
    print(
        f"  Solicitudes=2 x 2 boletas (Platea 45000 + Balcón 25000, doc={_DOCUMENTO_ESTUDIANTE_SIA}) | "
        f"201={len(creadas)} | inesperadas={len(inesperadas)} | max_latencia={duracion_max:.3f}s"
    )
    print(
        f"  BD PostgreSQL -> total_boletas={total_boletas}, "
        f"reservas_con_descuento_sia={len(con_descuento)} (esperado=1), "
        f"reservas_sin_descuento_sia={len(sin_descuento)} (esperado=1), "
        f"tarifas_validas={tarifas_validas}"
    )
    if inesperadas:
        for err in inesperadas:
            print(f"  ERROR inesperado #{err.indice}: HTTP {err.codigo_http} ({err.detalle})")
    return ok


def _parsear_argumentos(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Valida por HTTP concurrente (EAC-01, ADR-002) que no haya sobreventa ni exceso "
            "del tope de 4 boletas por comprador y evento."
        ),
    )
    parser.add_argument(
        "--base-url",
        default=os.environ.get("API_BASE_URL", "http://127.0.0.1:8000"),
        help="URL base del backend FastAPI (por defecto http://127.0.0.1:8000).",
    )
    parser.add_argument(
        "--solicitudes",
        type=int,
        default=10,
        help="Cantidad de solicitudes simultáneas para la prueba sobre los últimos 2 cupos (mínimo 10).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="Tiempo máximo en segundos por solicitud HTTP.",
    )
    args = parser.parse_args(argv)
    if args.solicitudes < 10:
        parser.error("--solicitudes debe ser al menos 10 para verificar EAC-01.")
    if args.timeout <= 0:
        parser.error("--timeout debe ser mayor que cero.")
    return args


def main(argv: list[str] | None = None) -> int:
    """Ejecuta la demostración de concurrencia HTTP y verifica consistencia en PostgreSQL."""
    args = _parsear_argumentos(argv)
    base_url = str(args.base_url).rstrip("/")

    cargar_variables_entorno()
    conexion = ConexionPostgres.desde_entorno()

    ahora_referencia_utc = _verificar_servidor_y_reloj(base_url, timeout=float(args.timeout))
    escenario = _preparar_datos_concurrencia(conexion, ahora_referencia_utc)

    ok_cupos = _validar_prueba_cupos(
        base_url=base_url,
        conexion=conexion,
        escenario=escenario,
        num_solicitudes=int(args.solicitudes),
        timeout=float(args.timeout),
    )
    ok_tope = _validar_prueba_tope_comprador(
        base_url=base_url,
        conexion=conexion,
        escenario=escenario,
        timeout=float(args.timeout),
    )
    ok_sia = _validar_prueba_unicidad_sia(
        base_url=base_url,
        conexion=conexion,
        escenario=escenario,
        timeout=float(args.timeout),
    )

    if ok_cupos and ok_tope and ok_sia:
        print(
            "\nRESULTADO EAC-01: APROBADO "
            "(0% sobreventa, 0% exceso sobre tope de 4 boletas y descuento SIA único por evento)."
        )
        return 0

    print("\nRESULTADO EAC-01: FALLIDO. Revisa los conteos anteriores.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
