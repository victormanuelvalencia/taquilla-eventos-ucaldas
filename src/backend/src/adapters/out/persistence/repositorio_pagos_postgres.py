"""Adaptadores PostgreSQL de pagos y bitácora de compensaciones (CU-06 / CU-07 / CU-10)."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Final, LiteralString
from uuid import UUID, uuid4

from psycopg import errors as pg_errors
from psycopg.rows import DictRow

from ....core.domain import (
    ConflictoDominioError,
    ErrorDominio,
    EstadoPago,
    EventoNoEncontradoError,
    Pago,
    PagoNoEncontradoError,
    PagoPendienteEnCursoError,
    PagoYaAprobadoError,
    ReservaNoEncontradaError,
    ValidacionDominioError,
)
from ....core.ports.out import FallaCompensacion
from .conexion import ConexionPostgres

if TYPE_CHECKING:
    from ....core.ports.out import (
        RegistroBitacoraCompensacion,
        RepositorioPagos,
        RepositorioPagosConfirmacionTardia,
    )
    from ....core.ports.out.repositorio_pagos import RepositorioPagosCancelacion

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

_SQL_OBTENER_PAGO_POR_PROVEEDOR_Y_REFERENCIA: Final[LiteralString] = (
    "SELECT "
    + _COLUMNAS_PAGO
    + """
    FROM pagos
    WHERE proveedor_pasarela = %s
      AND referencia_externa = %s
"""
)

_SQL_BLOQUEAR_PAGO_POR_PROVEEDOR_Y_REFERENCIA: Final[LiteralString] = (
    "SELECT "
    + _COLUMNAS_PAGO
    + """
    FROM pagos
    WHERE proveedor_pasarela = %s
      AND referencia_externa = %s
    FOR UPDATE
"""
)

_SQL_LISTAR_PAGOS_APROBADOS_EVENTO: Final[LiteralString] = """
    SELECT
        p.id,
        p.reserva_id,
        p.proveedor_pasarela,
        p.referencia_externa,
        p.monto_cop,
        p.estado,
        p.creado_en,
        p.actualizado_en
    FROM pagos AS p
    INNER JOIN reservas AS r ON r.id = p.reserva_id
    WHERE r.evento_id = %s
      AND p.estado = 'aprobado'
    ORDER BY p.creado_en ASC, p.actualizado_en ASC, p.id ASC
"""

_SQL_BLOQUEAR_PAGOS_APROBADOS_EVENTO: Final[LiteralString] = (
    _SQL_LISTAR_PAGOS_APROBADOS_EVENTO
    + """    FOR UPDATE OF p
"""
)

_SQL_INSERTAR_BITACORA_COMPENSACION: Final[LiteralString] = """
    INSERT INTO bitacora_compensaciones (
        id,
        tipo_evento,
        pago_id,
        evento_id,
        proveedor_pasarela,
        referencia_externa,
        detalle_error,
        registrado_en
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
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
    "bitacora_compensaciones_pago_id_fkey": (
        PagoNoEncontradoError,
        "El pago referenciado en la bitácora de compensaciones no existe.",
    ),
    "bitacora_compensaciones_evento_id_fkey": (
        EventoNoEncontradoError,
        "El evento referenciado en la bitácora de compensaciones no existe.",
    ),
    "chk_bitacora_comp_tipo_evento_no_vacio": (
        ValidacionDominioError,
        "El campo 'tipo_evento' de la bitácora de compensaciones no puede estar vacío.",
    ),
    "chk_bitacora_comp_detalle_error_no_vacio": (
        ValidacionDominioError,
        "El campo 'detalle_error' de la bitácora de compensaciones no puede estar vacío.",
    ),
    "chk_bitacora_comp_proveedor_no_vacio": (
        ValidacionDominioError,
        "El campo 'proveedor_pasarela' de la bitácora de compensaciones no puede estar vacío.",
    ),
    "chk_bitacora_comp_referencia_no_vacia": (
        ValidacionDominioError,
        "El campo 'referencia_externa' de la bitácora de compensaciones no puede estar vacío.",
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

    def obtener_por_proveedor_y_referencia(
        self,
        proveedor_pasarela: str,
        referencia_externa: str,
    ) -> Pago | None:
        """Retorna el pago registrado para el par (proveedor_pasarela, referencia_externa) o None."""
        proveedor = _validar_texto_obligatorio(proveedor_pasarela, "proveedor_pasarela")
        referencia = _validar_texto_obligatorio(referencia_externa, "referencia_externa")
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_OBTENER_PAGO_POR_PROVEEDOR_Y_REFERENCIA,
                (proveedor, referencia),
            ).fetchone()
        if fila is None:
            return None
        return _mapear_pago(fila)

    def obtener_por_proveedor_y_referencia_para_actualizacion(
        self,
        proveedor_pasarela: str,
        referencia_externa: str,
    ) -> Pago | None:
        """Obtiene y bloquea pesimistamente (FOR UPDATE) el pago por clave externa en la transacción."""
        proveedor = _validar_texto_obligatorio(proveedor_pasarela, "proveedor_pasarela")
        referencia = _validar_texto_obligatorio(referencia_externa, "referencia_externa")
        conn = self._conexion.requerir_transaccion_activa()
        fila = conn.execute(
            _SQL_BLOQUEAR_PAGO_POR_PROVEEDOR_Y_REFERENCIA,
            (proveedor, referencia),
        ).fetchone()
        if fila is None:
            return None
        return _mapear_pago(fila)

    def listar_pagos_aprobados_evento(self, evento_id: UUID) -> list[Pago]:
        """Retorna los pagos en estado aprobado asociados a reservas del evento ordenados cronológicamente."""
        _validar_uuid(evento_id, "el evento")
        conn_activa = self._conexion.conexion_transaccion_activa()
        if conn_activa is not None:
            filas = conn_activa.execute(
                _SQL_BLOQUEAR_PAGOS_APROBADOS_EVENTO,
                (evento_id,),
            ).fetchall()
        else:
            with self._conexion.conexion(autocommit=True) as conn:
                filas = conn.execute(
                    _SQL_LISTAR_PAGOS_APROBADOS_EVENTO,
                    (evento_id,),
                ).fetchall()
        return [_mapear_pago(fila) for fila in filas]


class RegistroBitacoraCompensacionPostgres:
    """Adaptador PostgreSQL segregado para persistir fallas en bitacora_compensaciones."""

    def __init__(self, conexion: ConexionPostgres) -> None:
        self._conexion = conexion

    def registrar_falla_compensacion(self, falla: FallaCompensacion) -> None:
        """Persiste un registro en bitácora de compensaciones dentro de la transacción activa."""
        candidato: object = falla
        if not isinstance(candidato, FallaCompensacion):
            raise ValidacionDominioError("El registro de falla de compensación no es válido.")

        tipo_evento = _validar_texto_obligatorio(falla.tipo_evento, "tipo_evento")
        detalle_error = _validar_texto_obligatorio(falla.detalle_error, "detalle_error")
        if falla.pago_id is not None:
            _validar_uuid(falla.pago_id, "el pago")
        if falla.evento_id is not None:
            _validar_uuid(falla.evento_id, "el evento")
        proveedor = _validar_texto_opcional(falla.proveedor_pasarela, "proveedor_pasarela")
        referencia = _validar_texto_opcional(falla.referencia_externa, "referencia_externa")
        registrado_utc = _asegurar_utc_estricto(
            falla.registrado_en,
            "La fecha y hora de registro en bitácora debe incluir zona horaria (UTC).",
        )

        conn = self._conexion.requerir_transaccion_activa()
        try:
            conn.execute(
                _SQL_INSERTAR_BITACORA_COMPENSACION,
                (
                    uuid4(),
                    tipo_evento,
                    falla.pago_id,
                    falla.evento_id,
                    proveedor,
                    referencia,
                    detalle_error,
                    registrado_utc,
                ),
            )
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise ValidacionDominioError(
                "Los datos de la bitácora de compensaciones tienen un formato o rango no soportado."
            ) from exc


def _validar_uuid(valor: UUID, nombre_campo: str) -> None:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(
            f"El identificador de {nombre_campo} debe ser un UUID válido."
        )


def _validar_texto_obligatorio(valor: str, nombre_campo: str) -> str:
    candidato: object = valor
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError(f"El campo '{nombre_campo}' no puede estar vacío.")
    return candidato.strip()


def _validar_texto_opcional(valor: str | None, nombre_campo: str) -> str | None:
    if valor is None:
        return None
    return _validar_texto_obligatorio(valor, nombre_campo)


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

    def _verificar_puerto_confirmacion_tardia(
        repo: RepositorioPagosPostgres,
    ) -> RepositorioPagosConfirmacionTardia:
        return repo

    def _verificar_puerto_cancelacion(
        repo: RepositorioPagosPostgres,
    ) -> RepositorioPagosCancelacion:
        return repo

    def _verificar_puerto_bitacora(
        registro: RegistroBitacoraCompensacionPostgres,
    ) -> RegistroBitacoraCompensacion:
        return registro
