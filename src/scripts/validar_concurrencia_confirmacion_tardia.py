"""Validación puntual de concurrencia en confirmación tardía (EAC-01 y EAC-04, CU-07)."""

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

_NAMESPACE_CU07: Final[UUID] = uuid5(
    UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8"),
    "taquilla.ucaldas.edu.co/concurrencia-cu07",
)
_ORGANIZADOR_CORREO: Final[str] = "cultura@ucaldas.edu.co"
_EVENTO_CU07_ID: Final[UUID] = uuid5(_NAMESPACE_CU07, "evento:confirmacion-tardia-conc")
_LOC_PLATEA_ID: Final[UUID] = uuid5(_NAMESPACE_CU07, "localidad:confirmacion-tardia:platea")
_LOC_BALCON_ID: Final[UUID] = uuid5(_NAMESPACE_CU07, "localidad:confirmacion-tardia:balcon")

_REF_EAC01: Final[str] = "REF-A-CONC-EAC01"
_REF_EAC04: Final[str] = "REF-B-CONC-EAC04"


@dataclass(frozen=True)
class RespuestaHTTP:
    """Resultado de una petición HTTP concurrente."""

    tipo: str
    indice: int
    codigo_http: int
    accion: str | None
    pago_estado: str | None
    reserva_estado: str | None
    codigo_error: str | None
    detalle: str | None
    duracion_segundos: float


@dataclass(frozen=True)
class EscenarioConcurrenciaCU07:
    """Identificadores preparados en PostgreSQL para validar EAC-01 y EAC-04."""

    evento_id: UUID
    localidad_platea_id: UUID
    localidad_balcon_id: UUID
    reserva_eac01_id: UUID
    reserva_eac04_id: UUID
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
    cuerpo: dict[str, Any],
    timeout: float,
) -> tuple[int, dict[str, Any], float]:
    datos_bytes = json.dumps(cuerpo).encode("utf-8")
    peticion = Request(
        url=url,
        data=datos_bytes,
        method="POST",
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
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

    organizador_id = uuid5(_NAMESPACE_CU07, f"organizador:{_ORGANIZADOR_CORREO}")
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


def _preparar_datos_concurrencia(
    conexion: ConexionPostgres,
    ahora_referencia_utc: datetime,
) -> EscenarioConcurrenciaCU07:
    fecha_inicio_evento = (ahora_referencia_utc + timedelta(days=15)).replace(
        second=0,
        microsecond=0,
    )
    creada_en = (ahora_referencia_utc - timedelta(minutes=25)).replace(microsecond=0)
    expira_en = creada_en + timedelta(minutes=10)

    reserva_eac01_id = uuid5(_NAMESPACE_CU07, "reserva:eac01-platea")
    reserva_eac04_id = uuid5(_NAMESPACE_CU07, "reserva:eac04-balcon")
    pago_eac01_id = uuid5(_NAMESPACE_CU07, "pago:eac01-platea")
    pago_eac04_id = uuid5(_NAMESPACE_CU07, "pago:eac04-balcon")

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
                _EVENTO_CU07_ID,
                organizador_id,
                "Validación Concurrencia Confirmación Tardía CU-07",
                fecha_inicio_evento,
                "Teatro 8 de Junio",
            ),
        )
        conn.execute("DELETE FROM bitacora_compensaciones WHERE evento_id = %s", (_EVENTO_CU07_ID,))
        conn.execute("DELETE FROM boletas WHERE evento_id = %s", (_EVENTO_CU07_ID,))
        conn.execute(
            """
            DELETE FROM pagos
            WHERE reserva_id IN (SELECT id FROM reservas WHERE evento_id = %s)
            """,
            (_EVENTO_CU07_ID,),
        )
        conn.execute("DELETE FROM reservas WHERE evento_id = %s", (_EVENTO_CU07_ID,))

        conn.execute(
            """
            INSERT INTO localidades (id, evento_id, nombre, aforo, precio_cop)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE
            SET aforo = EXCLUDED.aforo,
                precio_cop = EXCLUDED.precio_cop
            """,
            (_LOC_PLATEA_ID, _EVENTO_CU07_ID, "Platea EAC-01", 2, Decimal("45000")),
        )
        conn.execute(
            """
            INSERT INTO localidades (id, evento_id, nombre, aforo, precio_cop)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE
            SET aforo = EXCLUDED.aforo,
                precio_cop = EXCLUDED.precio_cop
            """,
            (_LOC_BALCON_ID, _EVENTO_CU07_ID, "Balcón EAC-04", 10, Decimal("25000")),
        )

        for documento, correo, celular in (
            ("99000701", "tardia.eac01@correo.com", "3009900701"),
            ("99000702", "tardia.eac04@correo.com", "3009900702"),
        ):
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

        conn.execute(
            """
            INSERT INTO reservas (
                id, evento_id, localidad_id, comprador_documento, cantidad,
                monto_total_cop, aplico_descuento_sia, porcentaje_descuento_sia,
                estado, creada_en, expira_en
            )
            VALUES (%s, %s, %s, %s, %s, %s, false, 0, 'vencida', %s, %s)
            """,
            (
                reserva_eac01_id,
                _EVENTO_CU07_ID,
                _LOC_PLATEA_ID,
                "99000701",
                2,
                Decimal("90000"),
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
            VALUES (%s, %s, %s, %s, %s, 'pendiente', %s, %s)
            """,
            (
                pago_eac01_id,
                reserva_eac01_id,
                "simulada_a",
                _REF_EAC01,
                Decimal("90000"),
                creada_en,
                creada_en,
            ),
        )

        conn.execute(
            """
            INSERT INTO reservas (
                id, evento_id, localidad_id, comprador_documento, cantidad,
                monto_total_cop, aplico_descuento_sia, porcentaje_descuento_sia,
                estado, creada_en, expira_en
            )
            VALUES (%s, %s, %s, %s, %s, %s, false, 0, 'vencida', %s, %s)
            """,
            (
                reserva_eac04_id,
                _EVENTO_CU07_ID,
                _LOC_BALCON_ID,
                "99000702",
                2,
                Decimal("50000"),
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
            VALUES (%s, %s, %s, %s, %s, 'pendiente', %s, %s)
            """,
            (
                pago_eac04_id,
                reserva_eac04_id,
                "simulada_b",
                _REF_EAC04,
                Decimal("50000"),
                creada_en,
                creada_en,
            ),
        )

    return EscenarioConcurrenciaCU07(
        evento_id=_EVENTO_CU07_ID,
        localidad_platea_id=_LOC_PLATEA_ID,
        localidad_balcon_id=_LOC_BALCON_ID,
        reserva_eac01_id=reserva_eac01_id,
        reserva_eac04_id=reserva_eac04_id,
        ahora_referencia_utc=ahora_referencia_utc,
    )


def _validar_eac01_tardia_vs_reservas(
    *,
    base_url: str,
    conexion: ConexionPostgres,
    escenario: EscenarioConcurrenciaCU07,
    num_reservas_competidoras: int,
    timeout: float,
) -> bool:
    total_hilos = 1 + num_reservas_competidoras
    barrera = threading.Barrier(total_hilos)

    def _enviar_tardia() -> RespuestaHTTP:
        barrera.wait()
        codigo, datos, duracion = _post_json_http(
            f"{base_url}/api/pagos/confirmacion-tardia",
            {"proveedor_pasarela": "simulada_a", "referencia_externa": _REF_EAC01},
            timeout=timeout,
        )
        return RespuestaHTTP(
            tipo="confirmacion_tardia",
            indice=0,
            codigo_http=codigo,
            accion=str(datos.get("accion")) if datos.get("accion") is not None else None,
            pago_estado=str(datos.get("pago_estado")) if datos.get("pago_estado") is not None else None,
            reserva_estado=(
                str(datos.get("reserva_estado")) if datos.get("reserva_estado") is not None else None
            ),
            codigo_error=str(datos.get("codigo")) if datos.get("codigo") is not None else None,
            detalle=str(datos.get("detail")) if datos.get("detail") is not None else None,
            duracion_segundos=duracion,
        )

    def _enviar_reserva(indice: int) -> RespuestaHTTP:
        documento = f"990071{indice:02d}"
        barrera.wait()
        codigo, datos, duracion = _post_json_http(
            f"{base_url}/api/comprador/reservas",
            {
                "evento_id": str(escenario.evento_id),
                "localidad_id": str(escenario.localidad_platea_id),
                "cantidad": 2,
                "documento": documento,
                "correo": f"competidor.{indice}@correo.com",
                "celular": f"3009971{indice:03d}",
            },
            timeout=timeout,
        )
        return RespuestaHTTP(
            tipo="nueva_reserva",
            indice=indice,
            codigo_http=codigo,
            accion=None,
            pago_estado=None,
            reserva_estado=str(datos.get("estado")) if datos.get("estado") is not None else None,
            codigo_error=str(datos.get("codigo")) if datos.get("codigo") is not None else None,
            detalle=str(datos.get("detail")) if datos.get("detail") is not None else None,
            duracion_segundos=duracion,
        )

    with ThreadPoolExecutor(max_workers=total_hilos) as ejecutor:
        futuros = [ejecutor.submit(_enviar_tardia)] + [
            ejecutor.submit(_enviar_reserva, idx)
            for idx in range(1, num_reservas_competidoras + 1)
        ]
        respuestas = [f.result() for f in futuros]

    resp_tardia = next(r for r in respuestas if r.tipo == "confirmacion_tardia")
    resps_reserva = [r for r in respuestas if r.tipo == "nueva_reserva"]
    reservas_creadas = [r for r in resps_reserva if r.codigo_http == 201]
    reservas_rechazadas = [
        r for r in resps_reserva if r.codigo_http == 409 and r.codigo_error == "cupo_insuficiente"
    ]
    reservas_inesperadas = [
        r for r in resps_reserva if r not in reservas_creadas and r not in reservas_rechazadas
    ]

    with conexion.conexion() as conn:
        fila_boletas = conn.execute(
            "SELECT COUNT(*) AS total FROM boletas WHERE localidad_id = %s",
            (escenario.localidad_platea_id,),
        ).fetchone()
        fila_vigentes = conn.execute(
            """
            SELECT COALESCE(SUM(cantidad), 0) AS total
            FROM reservas
            WHERE localidad_id = %s AND estado = 'vigente'
            """,
            (escenario.localidad_platea_id,),
        ).fetchone()
        boletas_emitidas = int(fila_boletas["total"]) if fila_boletas else 0
        cupos_vigentes = int(fila_vigentes["total"]) if fila_vigentes else 0

    ocupacion_total = boletas_emitidas + cupos_vigentes
    tardia_confirmo = (
        resp_tardia.codigo_http == 200
        and resp_tardia.accion == "confirmada"
        and resp_tardia.pago_estado == "aprobado"
    )
    tardia_reembolso = (
        resp_tardia.codigo_http == 200
        and resp_tardia.accion == "reembolsada"
        and resp_tardia.pago_estado == "reembolsado"
    )

    ok = (
        len(reservas_inesperadas) == 0
        and ocupacion_total == 2
        and (
            (tardia_confirmo and len(reservas_creadas) == 0 and boletas_emitidas == 2)
            or (tardia_reembolso and len(reservas_creadas) == 1 and boletas_emitidas == 0)
        )
    )

    print("\n[Prueba 1 - EAC-01] Confirmación tardía vs reservas concurrentes (aforo=2):")
    print(
        f"  Confirmación tardía -> HTTP {resp_tardia.codigo_http}, accion={resp_tardia.accion}, "
        f"pago={resp_tardia.pago_estado}, reserva={resp_tardia.reserva_estado}"
    )
    print(
        f"  Reservas competidoras={num_reservas_competidoras} | 201={len(reservas_creadas)} | "
        f"409(cupo_insuficiente)={len(reservas_rechazadas)} | inesperadas={len(reservas_inesperadas)}"
    )
    print(
        f"  BD PostgreSQL -> boletas_emitidas={boletas_emitidas}, cupos_vigentes={cupos_vigentes}, "
        f"ocupacion_total={ocupacion_total}/2 (0% sobreventa)"
    )
    return ok


def _validar_eac04_webhooks_duplicados(
    *,
    base_url: str,
    conexion: ConexionPostgres,
    escenario: EscenarioConcurrenciaCU07,
    num_solicitudes: int,
    timeout: float,
) -> bool:
    barrera = threading.Barrier(num_solicitudes)

    def _enviar_duplicada(indice: int) -> RespuestaHTTP:
        barrera.wait()
        codigo, datos, duracion = _post_json_http(
            f"{base_url}/api/pagos/confirmacion-tardia",
            {"proveedor_pasarela": "simulada_b", "referencia_externa": _REF_EAC04},
            timeout=timeout,
        )
        return RespuestaHTTP(
            tipo="webhook_duplicado",
            indice=indice,
            codigo_http=codigo,
            accion=str(datos.get("accion")) if datos.get("accion") is not None else None,
            pago_estado=str(datos.get("pago_estado")) if datos.get("pago_estado") is not None else None,
            reserva_estado=(
                str(datos.get("reserva_estado")) if datos.get("reserva_estado") is not None else None
            ),
            codigo_error=str(datos.get("codigo")) if datos.get("codigo") is not None else None,
            detalle=str(datos.get("detail")) if datos.get("detail") is not None else None,
            duracion_segundos=duracion,
        )

    with ThreadPoolExecutor(max_workers=num_solicitudes) as ejecutor:
        futuros = [ejecutor.submit(_enviar_duplicada, idx) for idx in range(1, num_solicitudes + 1)]
        respuestas = [f.result() for f in futuros]

    confirmadas = [r for r in respuestas if r.codigo_http == 200 and r.accion == "confirmada"]
    idempotentes = [r for r in respuestas if r.codigo_http == 200 and r.accion == "idempotente"]
    inesperadas = [r for r in respuestas if r not in confirmadas and r not in idempotentes]

    with conexion.conexion() as conn:
        fila_boletas = conn.execute(
            "SELECT COUNT(*) AS total FROM boletas WHERE reserva_id = %s",
            (escenario.reserva_eac04_id,),
        ).fetchone()
        fila_pago = conn.execute(
            "SELECT estado FROM pagos WHERE reserva_id = %s",
            (escenario.reserva_eac04_id,),
        ).fetchone()
        boletas_reserva = int(fila_boletas["total"]) if fila_boletas else 0
        estado_pago = str(fila_pago["estado"]) if fila_pago else None

    ok = (
        len(confirmadas) == 1
        and len(idempotentes) == num_solicitudes - 1
        and len(inesperadas) == 0
        and boletas_reserva == 2
        and estado_pago == "aprobado"
    )

    print("\n[Prueba 2 - EAC-04] Webhooks simultáneos idénticos sobre confirmación tardía:")
    print(
        f"  Solicitudes={num_solicitudes} | 200(confirmada)={len(confirmadas)} | "
        f"200(idempotente)={len(idempotentes)} | inesperadas={len(inesperadas)}"
    )
    print(
        f"  BD PostgreSQL -> boletas_reserva={boletas_reserva} (esperado=2), "
        f"estado_pago={estado_pago}"
    )
    return ok


def _parsear_argumentos(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Valida por HTTP concurrente (EAC-01 y EAC-04) la confirmación tardía "
            "contra nuevas reservas y webhooks duplicados simultáneos."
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
        help="Cantidad de solicitudes competidoras/duplicadas simultáneas (mínimo 2).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="Tiempo máximo en segundos por solicitud HTTP.",
    )
    args = parser.parse_args(argv)
    if args.solicitudes < 2:
        parser.error("--solicitudes debe ser al menos 2.")
    if args.timeout <= 0:
        parser.error("--timeout debe ser mayor que cero.")
    return args


def main(argv: list[str] | None = None) -> int:
    """Ejecuta la validación concurrente de CU-07 (EAC-01 y EAC-04)."""
    args = _parsear_argumentos(argv)
    base_url = str(args.base_url).rstrip("/")

    cargar_variables_entorno()
    conexion = ConexionPostgres.desde_entorno()

    ahora_referencia_utc = _verificar_servidor_y_reloj(base_url, timeout=float(args.timeout))
    escenario = _preparar_datos_concurrencia(conexion, ahora_referencia_utc)

    ok_eac01 = _validar_eac01_tardia_vs_reservas(
        base_url=base_url,
        conexion=conexion,
        escenario=escenario,
        num_reservas_competidoras=int(args.solicitudes),
        timeout=float(args.timeout),
    )
    ok_eac04 = _validar_eac04_webhooks_duplicados(
        base_url=base_url,
        conexion=conexion,
        escenario=escenario,
        num_solicitudes=int(args.solicitudes),
        timeout=float(args.timeout),
    )

    if ok_eac01 and ok_eac04:
        print(
            "\nRESULTADO CU-07 (EAC-01 y EAC-04): APROBADO "
            "(0% sobreventa y 0% emisión o reembolso duplicado)."
        )
        return 0

    print("\nRESULTADO CU-07: FALLIDO. Revisa los conteos anteriores.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
