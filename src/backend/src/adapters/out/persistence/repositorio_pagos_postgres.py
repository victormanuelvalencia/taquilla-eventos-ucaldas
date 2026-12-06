"""Adaptador PostgreSQL del puerto de salida RepositorioPagos."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Final, LiteralString
from uuid import UUID

from psycopg import errors as pg_errors
from psycopg.rows import DictRow

from ....core.domain import (
    ConflictoDominioError,
    ErrorDominio,
    EstadoPago,
    Pago,
    PagoPendienteEnCursoError,
    PagoYaAprobadoError,
    ReservaNoEncontradaError,
    ValidacionDominioError,
)
from .conexion import ConexionPostgres

if TYPE_CHECKING:
    from ....core.ports.out import RepositorioPagos

_COLUMNAS_PAGO: Final[LiteralString] = """
    id,
    reserva_id,
    proveedor_pasarela,
    referencia_externa,
    monto_cop,
    estado,
    creado_en,
    actualizado_en
"""

_SQL_LISTAR_PAGOS_RESERVA: Final[LiteralString] = (
    "SELECT "
    + _COLUMNAS_PAGO
    + """
    FROM pagos
    WHERE reserva_id = %s
    ORDER BY creado_en ASC, actualizado_en ASC, id ASC
"""
)

_SQL_OBTENER_PAGO_PENDIENTE_RESERVA: Final[LiteralString] = (
    "SELECT "
    + _COLUMNAS_PAGO
    + """
    FROM pagos
    WHERE reserva_id = %s
      AND estado = 'pendiente'
    ORDER BY creado_en DESC, id ASC
    LIMIT 1
"""
)

_SQL_BLOQUEAR_PAGO_PENDIENTE_RESERVA: Final[LiteralString] = (
    "SELECT "
    + _COLUMNAS_PAGO
    + """
    FROM pagos
    WHERE reserva_id = %s
      AND estado = 'pendiente'
    ORDER BY creado_en DESC, id ASC
    LIMIT 1
    FOR UPDATE
"""
)

_SQL_INSERTAR_PAGO: Final[LiteralString] = """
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
"""

_SQL_ACTUALIZAR_PAGO: Final[LiteralString] = """
    UPDATE pagos
    SET estado = %s,
        actualizado_en = %s
    WHERE id = %s
      AND reserva_id = %s
"""

_ERRORES_POR_RESTRICCION: Final[dict[str, tuple[type[ErrorDominio], str]]] = {
    "uq_pago_pendiente_reserva": (
        PagoPendienteEnCursoError,
        "La reserva ya tiene un pago en estado pendiente en curso y no permite nuevos intentos.",
    ),
    "uq_pago_aprobado_reserva": (
        PagoYaAprobadoError,
        "La reserva ya cuenta con un pago aprobado y no admite cobros adicionales.",
    ),
    "uq_pagos_proveedor_referencia": (
        ConflictoDominioError,
        "Ya existe un pago registrado para ese proveedor y referencia externa.",
    ),
    "pagos_pkey": (
        ConflictoDominioError,
        "Ya existe un pago registrado con ese identificador.",
    ),
    "pagos_reserva_id_fkey": (
        ReservaNoEncontradaError,
        "La reserva solicitada no existe.",
    ),
    "chk_pagos_proveedor_no_vacio": (
        ValidacionDominioError,
        "El campo 'proveedor_pasarela' del pago no puede estar vacío.",
    ),
    "chk_pagos_referencia_no_vacia": (
        ValidacionDominioError,
        "El campo 'referencia_externa' del pago no puede estar vacío.",
    ),
    "chk_pagos_monto_cop_entero": (
        ValidacionDominioError,
        "El monto en COP del pago debe ser un número entero mayor que cero.",
    ),
    "chk_pagos_estado_valido": (
        ValidacionDominioError,
        "El estado del pago no es válido.",
    ),
}


class RepositorioPagosPostgres:
    """Implementación en PostgreSQL del puerto RepositorioPagos con SQL parametrizado."""

    def __init__(self, conexion: ConexionPostgres) -> None:
        self._conexion = conexion

    def listar_pagos_reserva(self, reserva_id: UUID) -> list[Pago]:
        """Retorna los intentos de pago asociados a una reserva ordenados cronológicamente."""
        _validar_uuid(reserva_id, "la reserva")
        with self._conexion.sesion_lectura() as conn:
            filas = conn.execute(_SQL_LISTAR_PAGOS_RESERVA, (reserva_id,)).fetchall()
        return [_mapear_pago(fila) for fila in filas]

    def obtener_pago_pendiente_reserva(self, reserva_id: UUID) -> Pago | None:
        """Retorna el pago en estado pendiente de una reserva, o None si no existe."""
        _validar_uuid(reserva_id, "la reserva")
        conn_activa = self._conexion.conexion_transaccion_activa()
        if conn_activa is not None:
            fila = conn_activa.execute(
                _SQL_BLOQUEAR_PAGO_PENDIENTE_RESERVA,
                (reserva_id,),
            ).fetchone()
        else:
            with self._conexion.conexion(autocommit=True) as conn:
                fila = conn.execute(
                    _SQL_OBTENER_PAGO_PENDIENTE_RESERVA,
                    (reserva_id,),
                ).fetchone()

        if fila is None:
            return None
        return _mapear_pago(fila)

    def guardar_pago(self, pago: Pago) -> None:
        """Persiste un nuevo intento de pago dentro de la transacción activa."""
        candidato: object = pago
        if not isinstance(candidato, Pago):
            raise ValidacionDominioError("El pago proporcionado no es válido.")

        conn = self._conexion.requerir_transaccion_activa()
        creado_utc = _asegurar_utc_estricto(
            pago.creado_en,
            "La fecha y hora de creación del pago debe incluir zona horaria (UTC).",
        )
        actualizado_utc = _asegurar_utc_estricto(
            pago.actualizado_en,
            "La fecha y hora de actualización del pago debe incluir zona horaria (UTC).",
        )

        try:
            conn.execute(
                _SQL_INSERTAR_PAGO,
                (
                    pago.id,
                    pago.reserva_id,
                    pago.proveedor_pasarela,
                    pago.referencia_externa,
                    pago.monto_cop,
                    pago.estado.value,
                    creado_utc,
                    actualizado_utc,
                ),
            )
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise ValidacionDominioError(
                "Los datos del pago tienen un formato o rango no soportado."
            ) from exc

    def actualizar_pago(self, pago: Pago) -> None:
        """Persiste la transición de estado y marca de actualización de un pago existente."""
        candidato: object = pago
        if not isinstance(candidato, Pago):
            raise ValidacionDominioError("El pago proporcionado no es válido.")

        conn = self._conexion.requerir_transaccion_activa()
        actualizado_utc = _asegurar_utc_estricto(
            pago.actualizado_en,
            "La fecha y hora de actualización del pago debe incluir zona horaria (UTC).",
        )

        try:
            resultado = conn.execute(
                _SQL_ACTUALIZAR_PAGO,
                (
                    pago.estado.value,
                    actualizado_utc,
                    pago.id,
                    pago.reserva_id,
                ),
            )
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise ValidacionDominioError(
                "Los datos del pago tienen un formato o rango no soportado."
            ) from exc

        if resultado.rowcount != 1:
            raise ConflictoDominioError(
                "El pago que se intenta actualizar no existe o no pertenece a la reserva."
            )


def _validar_uuid(valor: UUID, nombre_campo: str) -> None:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(
            f"El identificador de {nombre_campo} debe ser un UUID válido."
        )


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


def _a_decimal(valor: Any) -> Decimal:
    if isinstance(valor, Decimal):
        return valor
    return Decimal(str(valor))


def _a_estado_pago(valor: Any) -> EstadoPago:
    try:
        return EstadoPago(str(valor))
    except ValueError as exc:
        raise ValidacionDominioError("El estado del pago almacenado no es válido.") from exc


def _mapear_pago(fila: DictRow) -> Pago:
    return Pago(
        id=_a_uuid(fila["id"]),
        reserva_id=_a_uuid(fila["reserva_id"]),
        proveedor_pasarela=str(fila["proveedor_pasarela"]),
        referencia_externa=str(fila["referencia_externa"]),
        monto_cop=_a_decimal(fila["monto_cop"]),
        estado=_a_estado_pago(fila["estado"]),
        creado_en=_asegurar_utc_almacenado(
            fila["creado_en"],
            "La fecha de creación del pago almacenado no es válida.",
        ),
        actualizado_en=_asegurar_utc_almacenado(
            fila["actualizado_en"],
            "La fecha de actualización del pago almacenado no es válida.",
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
        return ConflictoDominioError("Conflicto de unicidad al persistir el pago.")
    if isinstance(exc, pg_errors.ForeignKeyViolation):
        return ConflictoDominioError(
            "La operación viola una referencia de integridad al persistir el pago."
        )
    if isinstance(exc, pg_errors.NotNullViolation):
        columna = exc.diag.column_name
        if columna:
            return ValidacionDominioError(f"El campo obligatorio '{columna}' no puede ser nulo.")
        return ValidacionDominioError("Los datos del pago contienen campos obligatorios nulos.")
    if isinstance(exc, pg_errors.CheckViolation):
        return ValidacionDominioError(
            "Los datos del pago incumplen las restricciones de validación en base de datos."
        )
    return ConflictoDominioError("Error de integridad al persistir la información del pago.")


if TYPE_CHECKING:

    def _verificar_puerto(repo: RepositorioPagosPostgres) -> RepositorioPagos:
        return repo
