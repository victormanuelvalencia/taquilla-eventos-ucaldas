"""Adaptador PostgreSQL de RepositorioBoletas, ConsultorBoletasReserva y RepositorioBoletasEmision."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Final, LiteralString
from uuid import UUID

from psycopg import errors as pg_errors
from psycopg.rows import DictRow

from ....core.domain import (
    Boleta,
    CodigoQR,
    ColisionCodigoBoletaError,
    Comprador,
    ConflictoDominioError,
    ErrorDominio,
    EventoNoEncontradoError,
    LocalidadNoEncontradaError,
    PagoNoEncontradoError,
    ReservaNoEncontradaError,
    ValidacionDominioError,
)
from .conexion import ConexionPostgres

if TYPE_CHECKING:
    from ....core.ports.out import (
        ConsultorBoletasReserva,
        RepositorioBoletas,
        RepositorioBoletasEmision,
    )

_SQL_CONTAR_BOLETAS_EMITIDAS_POR_LOCALIDAD: Final[LiteralString] = """
    WITH boletas_por_reserva AS (
        SELECT reserva_id, COUNT(*) AS emitidas
        FROM boletas
        WHERE evento_id = ANY(%s)
        GROUP BY reserva_id
    ),
    confirmadas_pendientes AS (
        SELECT
            r.localidad_id,
            SUM(GREATEST(r.cantidad - COALESCE(br.emitidas, 0), 0)) AS faltantes
        FROM reservas AS r
        LEFT JOIN boletas_por_reserva AS br ON br.reserva_id = r.id
        WHERE r.evento_id = ANY(%s)
          AND r.estado = 'confirmada'
        GROUP BY r.localidad_id
    ),
    boletas_por_localidad AS (
        SELECT localidad_id, COUNT(*) AS emitidas
        FROM boletas
        WHERE evento_id = ANY(%s)
        GROUP BY localidad_id
    )
    SELECT
        COALESCE(bl.localidad_id, cp.localidad_id) AS localidad_id,
        COALESCE(bl.emitidas, 0) + COALESCE(cp.faltantes, 0) AS total_emitidas
    FROM boletas_por_localidad AS bl
    FULL OUTER JOIN confirmadas_pendientes AS cp
        ON cp.localidad_id = bl.localidad_id
"""

_SQL_CONTAR_BOLETAS_EMITIDAS_LOCALIDAD: Final[LiteralString] = """
    SELECT
        (
            SELECT COUNT(*)
            FROM boletas
            WHERE localidad_id = %s
        ) + COALESCE(
            (
                SELECT SUM(
                    GREATEST(
                        r.cantidad - (
                            SELECT COUNT(*)
                            FROM boletas AS b
                            WHERE b.reserva_id = r.id
                        ),
                        0
                    )
                )
                FROM reservas AS r
                WHERE r.localidad_id = %s
                  AND r.estado = 'confirmada'
            ),
            0
        ) AS total_emitidas
"""

_SQL_CONTAR_BOLETAS_COMPRADOR_EVENTO: Final[LiteralString] = """
    SELECT
        (
            SELECT COUNT(*)
            FROM boletas
            WHERE evento_id = %s
              AND comprador_documento = %s
        ) + COALESCE(
            (
                SELECT SUM(
                    GREATEST(
                        r.cantidad - (
                            SELECT COUNT(*)
                            FROM boletas AS b
                            WHERE b.reserva_id = r.id
                        ),
                        0
                    )
                )
                FROM reservas AS r
                WHERE r.evento_id = %s
                  AND r.comprador_documento = %s
                  AND r.estado = 'confirmada'
            ),
            0
        ) AS total_boletas
"""

_SQL_EXISTE_BOLETA_CON_DESCUENTO_SIA: Final[LiteralString] = """
    SELECT EXISTS (
        SELECT 1
        FROM boletas
        WHERE evento_id = %s
          AND comprador_documento = %s
          AND tiene_descuento_sia = TRUE
    ) AS existe
"""

_SQL_CONTAR_BOLETAS_RESERVA: Final[LiteralString] = """
    SELECT COUNT(*) AS total_boletas
    FROM boletas
    WHERE reserva_id = %s
"""

_COLUMNAS_BOLETA: Final[LiteralString] = """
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
"""

_SQL_LISTAR_BOLETAS_RESERVA: Final[LiteralString] = (
    "SELECT "
    + _COLUMNAS_BOLETA
    + """
    FROM boletas
    WHERE reserva_id = %s
    ORDER BY emitida_en ASC, id ASC
"""
)

_SQL_INSERTAR_BOLETA: Final[LiteralString] = """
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
"""

_ERRORES_POR_RESTRICCION: Final[dict[str, tuple[type[ErrorDominio], str]]] = {
    "boletas_codigo_key": (
        ColisionCodigoBoletaError,
        "El código único generado para la boleta ya se encuentra registrado.",
    ),
    "boletas_pkey": (
        ConflictoDominioError,
        "Ya existe una boleta registrada con ese identificador.",
    ),
    "boletas_evento_id_fkey": (
        EventoNoEncontradoError,
        "El evento referenciado por la boleta no existe.",
    ),
    "boletas_localidad_id_fkey": (
        LocalidadNoEncontradaError,
        "La localidad referenciada por la boleta no existe.",
    ),
    "boletas_reserva_id_fkey": (
        ReservaNoEncontradaError,
        "La reserva referenciada por la boleta no existe.",
    ),
    "boletas_pago_id_fkey": (
        PagoNoEncontradoError,
        "El pago referenciado por la boleta no existe.",
    ),
    "boletas_comprador_documento_fkey": (
        ConflictoDominioError,
        "El comprador referenciado por la boleta no existe.",
    ),
    "chk_boletas_codigo_no_vacio": (
        ValidacionDominioError,
        "El código único de la boleta no puede estar vacío.",
    ),
    "chk_boletas_precio_pagado_entero": (
        ValidacionDominioError,
        "El precio pagado en COP de la boleta debe ser un entero mayor o igual a cero.",
    ),
    "chk_boletas_qr_contenido_no_vacio": (
        ValidacionDominioError,
        "El contenido del código QR de la boleta no puede estar vacío.",
    ),
    "chk_boletas_qr_imagen_no_vacia": (
        ValidacionDominioError,
        "La imagen Base64 del código QR de la boleta no puede estar vacía.",
    ),
    "chk_boletas_qr_formato_no_vacio": (
        ValidacionDominioError,
        "El formato del código QR de la boleta no puede estar vacío.",
    ),
}


class RepositorioBoletasPostgres:
    """Implementación en PostgreSQL del puerto RepositorioBoletas con SQL parametrizado."""

    def __init__(self, conexion: ConexionPostgres) -> None:
        self._conexion = conexion

    def contar_boletas_emitidas_por_localidad(
        self,
        evento_ids: list[UUID],
    ) -> dict[UUID, int]:
        """Retorna la cantidad de boletas emitidas agrupadas por identificador de localidad."""
        if not evento_ids:
            return {}

        ids_eventos = list(evento_ids)
        with self._conexion.sesion_lectura() as conn:
            filas = conn.execute(
                _SQL_CONTAR_BOLETAS_EMITIDAS_POR_LOCALIDAD,
                (ids_eventos, ids_eventos, ids_eventos),
            ).fetchall()

        resultado: dict[UUID, int] = {}
        for fila in filas:
            localidad_id = fila["localidad_id"]
            clave = localidad_id if isinstance(localidad_id, UUID) else UUID(str(localidad_id))
            resultado[clave] = int(fila["total_emitidas"])
        return resultado

    def contar_boletas_emitidas_localidad(self, localidad_id: UUID) -> int:
        """Retorna la cantidad total de boletas emitidas para una localidad específica."""
        _validar_uuid(localidad_id, "la localidad")
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_CONTAR_BOLETAS_EMITIDAS_LOCALIDAD,
                (localidad_id, localidad_id),
            ).fetchone()
        if fila is None:
            return 0
        return int(fila["total_emitidas"])

    def contar_boletas_comprador_evento(self, evento_id: UUID, documento: str) -> int:
        """Retorna la cantidad de boletas pagadas o emitidas del comprador para un evento."""
        _validar_uuid(evento_id, "el evento")
        documento_limpio = Comprador.validar_documento(documento)
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_CONTAR_BOLETAS_COMPRADOR_EVENTO,
                (evento_id, documento_limpio, evento_id, documento_limpio),
            ).fetchone()
        if fila is None:
            return 0
        return int(fila["total_boletas"])

    def existe_boleta_con_descuento_sia(self, evento_id: UUID, documento: str) -> bool:
        """Indica si el comprador ya posee una boleta pagada con descuento SIA en el evento."""
        _validar_uuid(evento_id, "el evento")
        documento_limpio = Comprador.validar_documento(documento)
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_EXISTE_BOLETA_CON_DESCUENTO_SIA,
                (evento_id, documento_limpio),
            ).fetchone()
        if fila is None:
            return False
        return bool(fila["existe"])

    def contar_boletas_reserva(self, reserva_id: UUID) -> int:
        """Retorna la cantidad de boletas persistidas asociadas a la reserva indicada."""
        _validar_uuid(reserva_id, "la reserva")
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_CONTAR_BOLETAS_RESERVA,
                (reserva_id,),
            ).fetchone()
        if fila is None:
            return 0
        return int(fila["total_boletas"])

    def listar_boletas_reserva(self, reserva_id: UUID) -> list[Boleta]:
        """Retorna las boletas emitidas para una reserva ordenadas cronológicamente."""
        _validar_uuid(reserva_id, "la reserva")
        with self._conexion.sesion_lectura() as conn:
            filas = conn.execute(_SQL_LISTAR_BOLETAS_RESERVA, (reserva_id,)).fetchall()
        return [_mapear_boleta(fila) for fila in filas]

    def guardar_boleta(self, boleta: Boleta) -> None:
        """Persiste una boleta individual; lanza ColisionCodigoBoletaError ante UNIQUE(codigo)."""
        candidato: object = boleta
        if not isinstance(candidato, Boleta):
            raise ValidacionDominioError("La boleta proporcionada no es válida.")

        emitida_utc = _asegurar_utc_estricto(
            boleta.emitida_en,
            "La fecha y hora de emisión de la boleta debe incluir zona horaria (UTC).",
        )

        try:
            with self._conexion.transaccion() as conn:
                conn.execute(
                    _SQL_INSERTAR_BOLETA,
                    (
                        boleta.id,
                        boleta.codigo,
                        boleta.evento_id,
                        boleta.localidad_id,
                        boleta.reserva_id,
                        boleta.pago_id,
                        boleta.comprador_documento,
                        boleta.precio_pagado_cop,
                        boleta.tiene_descuento_sia,
                        boleta.codigo_qr.contenido,
                        boleta.codigo_qr.imagen_base64,
                        boleta.codigo_qr.formato,
                        emitida_utc,
                    ),
                )
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise ValidacionDominioError(
                "Los datos de la boleta tienen un formato o rango no soportado."
            ) from exc


def _validar_uuid(valor: UUID, nombre_campo: str) -> None:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(f"El identificador de {nombre_campo} debe ser un UUID válido.")


def _asegurar_utc_estricto(valor: Any, mensaje_error: str) -> datetime:
    if not isinstance(valor, datetime) or valor.tzinfo is None or valor.utcoffset() is None:
        raise ValidacionDominioError(mensaje_error)
    return valor.astimezone(timezone.utc)


def _asegurar_utc_almacenado(valor: Any, mensaje_error: str) -> datetime:
    if not isinstance(valor, datetime):
        raise ValidacionDominioError(mensaje_error)
    if valor.tzinfo is None or valor.utcoffset() is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(timezone.utc)


def _a_uuid(valor: Any) -> UUID:
    if isinstance(valor, UUID):
        return valor
    return UUID(str(valor))


def _a_uuid_opcional(valor: Any) -> UUID | None:
    if valor is None:
        return None
    return _a_uuid(valor)


def _a_decimal(valor: Any) -> Decimal:
    if isinstance(valor, Decimal):
        return valor
    return Decimal(str(valor))


def _mapear_boleta(fila: DictRow) -> Boleta:
    return Boleta(
        id=_a_uuid(fila["id"]),
        codigo=str(fila["codigo"]),
        evento_id=_a_uuid(fila["evento_id"]),
        localidad_id=_a_uuid(fila["localidad_id"]),
        reserva_id=_a_uuid(fila["reserva_id"]),
        pago_id=_a_uuid_opcional(fila["pago_id"]),
        comprador_documento=str(fila["comprador_documento"]),
        precio_pagado_cop=_a_decimal(fila["precio_pagado_cop"]),
        tiene_descuento_sia=bool(fila["tiene_descuento_sia"]),
        codigo_qr=CodigoQR(
            contenido=str(fila["qr_contenido"]),
            imagen_base64=str(fila["qr_imagen_base64"]),
            formato=str(fila["qr_formato"]),
        ),
        emitida_en=_asegurar_utc_almacenado(
            fila["emitida_en"],
            "La fecha de emisión de la boleta almacenada no es válida.",
        ),
    )


def _resolver_nombre_restriccion(exc: pg_errors.IntegrityError) -> str | None:
    restriccion = exc.diag.constraint_name
    if restriccion is not None:
        return restriccion
    texto = str(exc)
    for nombre in _ERRORES_POR_RESTRICCION:
        if nombre in texto:
            return nombre
    return None


def _traducir_error_integridad(exc: pg_errors.IntegrityError) -> ErrorDominio:
    restriccion = _resolver_nombre_restriccion(exc)
    if restriccion is not None and restriccion in _ERRORES_POR_RESTRICCION:
        clase_error, mensaje = _ERRORES_POR_RESTRICCION[restriccion]
        return clase_error(mensaje)
    if isinstance(exc, pg_errors.UniqueViolation):
        if exc.diag.column_name == "codigo" or (
            restriccion is not None and "codigo" in restriccion.lower()
        ):
            return ColisionCodigoBoletaError()
        return ConflictoDominioError("Conflicto de unicidad al persistir la boleta.")
    if isinstance(exc, pg_errors.ForeignKeyViolation):
        return ConflictoDominioError(
            "La operación viola una referencia de integridad al persistir la boleta."
        )
    if isinstance(exc, pg_errors.NotNullViolation):
        columna = exc.diag.column_name
        if columna:
            return ValidacionDominioError(f"El campo obligatorio '{columna}' no puede ser nulo.")
        return ValidacionDominioError("Los datos de la boleta contienen campos obligatorios nulos.")
    if isinstance(exc, pg_errors.CheckViolation):
        return ValidacionDominioError(
            "Los datos de la boleta incumplen las restricciones de validación en base de datos."
        )
    return ConflictoDominioError("Error de integridad al persistir la información de la boleta.")


if TYPE_CHECKING:

    def _verificar_puerto(repo: RepositorioBoletasPostgres) -> RepositorioBoletas:
        return repo

    def _verificar_consultor_reserva(
        repo: RepositorioBoletasPostgres,
    ) -> ConsultorBoletasReserva:
        return repo

    def _verificar_puerto_emision(
        repo: RepositorioBoletasPostgres,
    ) -> RepositorioBoletasEmision:
        return repo
