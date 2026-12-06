"""Validación puntual de concurrencia de pagos y prevención de doble cobro (EAC-04, ADR-002, ADR-005)."""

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

_NAMESPACE_CONCURRENCIA_PAGOS: Final[UUID] = uuid5(
    UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8"),
    "taquilla.ucaldas.edu.co/concurrencia-cu06",
)
_ORGANIZADOR_CORREO: Final[str] = "cultura@ucaldas.edu.co"
_EVENTO_PAGOS_ID: Final[UUID] = uuid5(_NAMESPACE_CONCURRENCIA_PAGOS, "evento:pagos-eac04")
_LOC_PAGOS_PLATEA_ID: Final[UUID] = uuid5(
    _NAMESPACE_CONCURRENCIA_PAGOS,
    "localidad:pagos-eac04:platea",
)
_LOC_PAGOS_GRATIS_ID: Final[UUID] = uuid5(
    _NAMESPACE_CONCURRENCIA_PAGOS,
    "localidad:pagos-eac04:entrada-libre",
)
_COMPRADOR_DOCUMENTO: Final[str] = "99000601"
_COMPRADOR_CORREO: Final[str] = "pagos.concurrencia@correo.com"
_COMPRADOR_CELULAR: Final[str] = "3009900601"


@dataclass(frozen=True)
class RespuestaPagoHTTP:
    """Resultado de una solicitud HTTP individual de pago disparada en paralelo."""

    indice: int
    codigo_http: int
    codigo_error: str | None
    pago_estado: str | None
    reserva_estado: str | None
    detalle: str | None
    duracion_segundos: float


@dataclass(frozen=True)
class EscenarioConcurrenciaPagos:
    """Identificadores preparados en PostgreSQL para las pruebas concurrentes de EAC-04."""

    evento_id: UUID
    reserva_pagable_id: UUID
    reserva_pendiente_id: UUID
    reserva_gratuita_id: UUID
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


def _post_vacio_http(url: str, timeout: float) -> tuple[int, dict[str, Any], float]:
    peticion = Request(
        url=url,
        method="POST",
        headers={"Accept": "application/json"},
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
        if codigo_reloj == 200 and isinstance(estado_reloj, dict) and bool(estado_reloj.get("fijado")):
            valor_utc = estado_reloj.get("fecha_hora_utc")
            if isinstance(valor_utc, str):
                instante_demo = datetime.fromisoformat(valor_utc)
                if instante_demo.tzinfo is None:
                    instante_demo = instante_demo.replace(tzinfo=timezone.utc)
                return instante_demo.astimezone(timezone.utc)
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

    organizador_id = uuid5(_NAMESPACE_CONCURRENCIA_PAGOS, f"organizador:{_ORGANIZADOR_CORREO}")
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


def _preparar_datos_concurrencia_pagos(
    conexion: ConexionPostgres,
    ahora_referencia_utc: datetime,
) -> EscenarioConcurrenciaPagos:
    fecha_inicio_evento = (ahora_referencia_utc + timedelta(days=15)).replace(
        second=0,
        microsecond=0,
    )
    creada_en = (ahora_referencia_utc - timedelta(minutes=1)).replace(microsecond=0)
    expira_en = creada_en + timedelta(minutes=10)

    reserva_pagable_id = uuid5(_NAMESPACE_CONCURRENCIA_PAGOS, "reserva:pagable")
    reserva_pendiente_id = uuid5(_NAMESPACE_CONCURRENCIA_PAGOS, "reserva:pendiente")
    reserva_gratuita_id = uuid5(_NAMESPACE_CONCURRENCIA_PAGOS, "reserva:gratuita")
    pago_pendiente_id = uuid5(_NAMESPACE_CONCURRENCIA_PAGOS, "pago:pendiente")

    with conexion.transaccion() as conn:
        organizador_id = _asegurar_organizador(conn)

        conn.execute(
            """
            INSERT INTO eventos (id, organizador_id, nombre, fecha_hora_inicio, lugar, estado)
            VALUES (%s, %s, %s, %s, %s, 'publicado')
            ON CONFLICT (id) DO UPDATE
            SET fecha_hora_inicio = EXCLUDED.fecha_hora_inicio,
                estado = 'publicado'
            """,
            (
                _EVENTO_PAGOS_ID,
                organizador_id,
                "Validación Concurrencia Pagos EAC-04",
                fecha_inicio_evento,
                "Teatro 8 de Junio",
            ),
        )
        conn.execute("DELETE FROM boletas WHERE evento_id = %s", (_EVENTO_PAGOS_ID,))
        conn.execute(
            """
            DELETE FROM pagos
            WHERE reserva_id IN (SELECT id FROM reservas WHERE evento_id = %s)
            """,
            (_EVENTO_PAGOS_ID,),
        )
        conn.execute("DELETE FROM reservas WHERE evento_id = %s", (_EVENTO_PAGOS_ID,))

        for loc_id, nombre, aforo, precio in (
            (_LOC_PAGOS_PLATEA_ID, "Platea", 100, Decimal("45000")),
            (_LOC_PAGOS_GRATIS_ID, "Entrada libre", 100, Decimal("0")),
        ):
            conn.execute(
                """
                INSERT INTO localidades (id, evento_id, nombre, aforo, precio_cop)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                (loc_id, _EVENTO_PAGOS_ID, nombre, aforo, precio),
            )

        conn.execute(
            """
            INSERT INTO compradores (documento, correo, celular)
            VALUES (%s, %s, %s)
            ON CONFLICT (documento) DO UPDATE
            SET correo = EXCLUDED.correo,
                celular = EXCLUDED.celular
            """,
            (_COMPRADOR_DOCUMENTO, _COMPRADOR_CORREO, _COMPRADOR_CELULAR),
        )

        for res_id, loc_id, cantidad, monto in (
            (reserva_pagable_id, _LOC_PAGOS_PLATEA_ID, 2, Decimal("90000")),
            (reserva_pendiente_id, _LOC_PAGOS_PLATEA_ID, 1, Decimal("45000")),
            (reserva_gratuita_id, _LOC_PAGOS_GRATIS_ID, 1, Decimal("0")),
        ):
            conn.execute(
                """
                INSERT INTO reservas (
                    id, evento_id, localidad_id, comprador_documento, cantidad,
                    monto_total_cop, aplico_descuento_sia, porcentaje_descuento_sia,
                    estado, creada_en, expira_en
                )
                VALUES (%s, %s, %s, %s, %s, %s, FALSE, 0, 'vigente', %s, %s)
                """,
                (
                    res_id,
                    _EVENTO_PAGOS_ID,
                    loc_id,
                    _COMPRADOR_DOCUMENTO,
                    cantidad,
                    monto,
                    creada_en,
                    expira_en,
                ),
            )

        conn.execute(
            """
            INSERT INTO pagos (
                id, reserva_id, proveedor_pasarela, referencia_externa,
                monto_cop, estado, creado_en, actualizado_en
            )
            VALUES (%s, %s, 'simulada_a', %s, 45000, 'pendiente', %s, %s)
            """,
            (
                pago_pendiente_id,
                reserva_pendiente_id,
                f"CONC-PEND-{pago_pendiente_id.hex[:10].upper()}",
                creada_en,
                creada_en,
            ),
        )

    return EscenarioConcurrenciaPagos(
        evento_id=_EVENTO_PAGOS_ID,
        reserva_pagable_id=reserva_pagable_id,
        reserva_pendiente_id=reserva_pendiente_id,
        reserva_gratuita_id=reserva_gratuita_id,
        ahora_referencia_utc=ahora_referencia_utc,
    )


def _disparar_pagos_concurrentes(
    base_url: str,
    reserva_id: UUID,
    num_solicitudes: int,
    timeout: float,
) -> list[RespuestaPagoHTTP]:
    barrera = threading.Barrier(num_solicitudes)
    endpoint = f"{base_url}/api/comprador/reservas/{reserva_id}/pagos"

    def _ejecutar_una(indice: int) -> RespuestaPagoHTTP:
        barrera.wait(timeout=timeout)
        codigo_http, cuerpo, duracion = _post_vacio_http(endpoint, timeout=timeout)
        codigo_error = cuerpo.get("codigo")
        pago_estado = cuerpo.get("pago_estado")
        reserva_estado = cuerpo.get("reserva_estado")
        detalle = cuerpo.get("detail") or cuerpo.get("mensaje")
        return RespuestaPagoHTTP(
            indice=indice,
            codigo_http=codigo_http,
            codigo_error=str(codigo_error) if codigo_error is not None else None,
            pago_estado=str(pago_estado) if pago_estado is not None else None,
            reserva_estado=str(reserva_estado) if reserva_estado is not None else None,
            detalle=str(detalle) if detalle is not None else None,
            duracion_segundos=duracion,
        )

    with ThreadPoolExecutor(max_workers=num_solicitudes) as pool:
        futuros = [pool.submit(_ejecutar_una, idx) for idx in range(1, num_solicitudes + 1)]
        return [futuro.result() for futuro in futuros]


def _contar_pagos_reserva(
    conexion: ConexionPostgres,
    reserva_id: UUID,
) -> tuple[int, int, str]:
    with conexion.transaccion() as conn:
        fila_pagos = conn.execute(
            """
            SELECT
                COUNT(*) AS total_pagos,
                COUNT(*) FILTER (WHERE estado IN ('pendiente', 'aprobado')) AS pagos_activos
            FROM pagos
            WHERE reserva_id = %s
            """,
            (reserva_id,),
        ).fetchone()
        fila_reserva = conn.execute(
            "SELECT estado FROM reservas WHERE id = %s",
            (reserva_id,),
        ).fetchone()
    total_pagos = int(fila_pagos["total_pagos"]) if fila_pagos else 0
    pagos_activos = int(fila_pagos["pagos_activos"]) if fila_pagos else 0
    estado_reserva = str(fila_reserva["estado"]) if fila_reserva else "desconocido"
    return total_pagos, pagos_activos, estado_reserva


def _validar_prueba_doble_cobro(
    base_url: str,
    conexion: ConexionPostgres,
    reserva_id: UUID,
    num_solicitudes: int,
    timeout: float,
) -> bool:
    respuestas = _disparar_pagos_concurrentes(
        base_url=base_url,
        reserva_id=reserva_id,
        num_solicitudes=num_solicitudes,
        timeout=timeout,
    )
    exitosas = [r for r in respuestas if r.codigo_http == 200]
    conflictos = [
        r
        for r in respuestas
        if r.codigo_http == 409
        and r.codigo_error
        in {"pago_ya_aprobado", "reserva_ya_confirmada", "pago_pendiente_en_curso"}
    ]
    inesperadas = [r for r in respuestas if r not in exitosas and r not in conflictos]
    duracion_max = max(r.duracion_segundos for r in respuestas)
    total_pagos, pagos_activos, estado_reserva = _contar_pagos_reserva(conexion, reserva_id)

    estado_unico_valido = (
        len(exitosas) == 1
        and exitosas[0].pago_estado in {"aprobado", "pendiente"}
    )
    ok = (
        estado_unico_valido
        and len(conflictos) == num_solicitudes - 1
        and len(inesperadas) == 0
        and total_pagos == 1
        and pagos_activos == 1
    )

    print("\n[Prueba 1 - EAC-04] Prevención de doble cobro ante solicitudes concurrentes:")
    print(
        f"  Solicitudes={num_solicitudes} | 200={len(exitosas)} "
        f"(estado_pago={exitosas[0].pago_estado if exitosas else 'N/A'}) | "
        f"409(bloqueo)={len(conflictos)} | inesperadas={len(inesperadas)} | "
        f"max_latencia={duracion_max:.3f}s"
    )
    print(
        f"  BD PostgreSQL -> total_pagos={total_pagos}, "
        f"pagos_pendientes_o_aprobados={pagos_activos}, estado_reserva={estado_reserva}"
    )
    if not estado_unico_valido and exitosas:
        print(
            "  ADVERTENCIA: La pasarela respondió un estado distinto de 'aprobado'/'pendiente' "
            f"({exitosas[0].pago_estado}); configura PASARELA_ESTADO_DEFECTO=aprobado para validar EAC-04."
        )
    if inesperadas:
        for err in inesperadas:
            print(f"  ERROR inesperado #{err.indice}: HTTP {err.codigo_http} ({err.detalle})")
    return ok


def _validar_prueba_bloqueo_pendiente(
    base_url: str,
    conexion: ConexionPostgres,
    reserva_id: UUID,
    num_solicitudes: int,
    timeout: float,
) -> bool:
    respuestas = _disparar_pagos_concurrentes(
        base_url=base_url,
        reserva_id=reserva_id,
        num_solicitudes=num_solicitudes,
        timeout=timeout,
    )
    bloqueadas = [
        r
        for r in respuestas
        if r.codigo_http == 409 and r.codigo_error == "pago_pendiente_en_curso"
    ]
    inesperadas = [r for r in respuestas if r not in bloqueadas]
    duracion_max = max(r.duracion_segundos for r in respuestas)
    total_pagos, pagos_activos, estado_reserva = _contar_pagos_reserva(conexion, reserva_id)

    ok = (
        len(bloqueadas) == num_solicitudes
        and len(inesperadas) == 0
        and total_pagos == 1
        and pagos_activos == 1
        and estado_reserva == "vigente"
    )

    print("\n[Prueba 2 - EAC-04] Bloqueo concurrente sobre reserva con pago pendiente:")
    print(
        f"  Solicitudes={num_solicitudes} | 409(pago_pendiente_en_curso)={len(bloqueadas)} | "
        f"inesperadas={len(inesperadas)} | max_latencia={duracion_max:.3f}s"
    )
    print(
        f"  BD PostgreSQL -> total_pagos={total_pagos}, "
        f"pagos_pendientes_o_aprobados={pagos_activos}, estado_reserva={estado_reserva}"
    )
    if inesperadas:
        for err in inesperadas:
            print(f"  ERROR inesperado #{err.indice}: HTTP {err.codigo_http} ({err.detalle})")
    return ok


def _validar_prueba_gratuita_concurrente(
    base_url: str,
    conexion: ConexionPostgres,
    reserva_id: UUID,
    num_solicitudes: int,
    timeout: float,
) -> bool:
    respuestas = _disparar_pagos_concurrentes(
        base_url=base_url,
        reserva_id=reserva_id,
        num_solicitudes=num_solicitudes,
        timeout=timeout,
    )
    confirmadas = [
        r
        for r in respuestas
        if r.codigo_http == 200
        and r.reserva_estado == "confirmada"
        and r.pago_estado is None
    ]
    conflictos = [
        r
        for r in respuestas
        if r.codigo_http == 409 and r.codigo_error == "reserva_ya_confirmada"
    ]
    inesperadas = [r for r in respuestas if r not in confirmadas and r not in conflictos]
    duracion_max = max(r.duracion_segundos for r in respuestas)
    total_pagos, _, estado_reserva = _contar_pagos_reserva(conexion, reserva_id)

    ok = (
        len(confirmadas) == 1
        and len(conflictos) == num_solicitudes - 1
        and len(inesperadas) == 0
        and total_pagos == 0
        and estado_reserva == "confirmada"
    )

    print("\n[Prueba 3 - EAC-04] Confirmación concurrente de reserva gratuita (0 COP):")
    print(
        f"  Solicitudes={num_solicitudes} | 200(confirmada sin pasarela)={len(confirmadas)} | "
        f"409(reserva_ya_confirmada)={len(conflictos)} | inesperadas={len(inesperadas)} | "
        f"max_latencia={duracion_max:.3f}s"
    )
    print(
        f"  BD PostgreSQL -> total_pagos={total_pagos} (esperado=0), "
        f"estado_reserva={estado_reserva}"
    )
    if inesperadas:
        for err in inesperadas:
            print(f"  ERROR inesperado #{err.indice}: HTTP {err.codigo_http} ({err.detalle})")
    return ok


def _parsear_argumentos(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Valida por HTTP concurrente (EAC-04, ADR-002, ADR-005) la prevención de doble cobro "
            "y el bloqueo de pagos en estado pendiente."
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
        default=5,
        help="Cantidad de solicitudes simultáneas por prueba sobre la misma reserva (mínimo 2).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="Tiempo máximo en segundos por solicitud HTTP.",
    )
    args = parser.parse_args(argv)
    if args.solicitudes < 2:
        parser.error("--solicitudes debe ser al menos 2 para verificar concurrencia EAC-04.")
    if args.timeout <= 0:
        parser.error("--timeout debe ser mayor que cero.")
    return args


def main(argv: list[str] | None = None) -> int:
    """Ejecuta la demostración de concurrencia de pagos HTTP y verifica consistencia en PostgreSQL."""
    args = _parsear_argumentos(argv)
    base_url = str(args.base_url).rstrip("/")

    cargar_variables_entorno()
    conexion = ConexionPostgres.desde_entorno()

    ahora_referencia_utc = _verificar_servidor_y_reloj(base_url, timeout=float(args.timeout))
    escenario = _preparar_datos_concurrencia_pagos(conexion, ahora_referencia_utc)

    ok_cobro = _validar_prueba_doble_cobro(
        base_url=base_url,
        conexion=conexion,
        reserva_id=escenario.reserva_pagable_id,
        num_solicitudes=int(args.solicitudes),
        timeout=float(args.timeout),
    )
    ok_pendiente = _validar_prueba_bloqueo_pendiente(
        base_url=base_url,
        conexion=conexion,
        reserva_id=escenario.reserva_pendiente_id,
        num_solicitudes=int(args.solicitudes),
        timeout=float(args.timeout),
    )
    ok_gratuita = _validar_prueba_gratuita_concurrente(
        base_url=base_url,
        conexion=conexion,
        reserva_id=escenario.reserva_gratuita_id,
        num_solicitudes=int(args.solicitudes),
        timeout=float(args.timeout),
    )

    if ok_cobro and ok_pendiente and ok_gratuita:
        print(
            "\nRESULTADO EAC-04: APROBADO "
            "(0% cobros duplicados, bloqueo estricto en pendiente y confirmación única de 0 COP)."
        )
        return 0

    print("\nRESULTADO EAC-04: FALLIDO. Revisa los conteos anteriores.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
