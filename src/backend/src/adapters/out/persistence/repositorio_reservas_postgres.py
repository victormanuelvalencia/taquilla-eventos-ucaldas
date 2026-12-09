"""Adaptador PostgreSQL de RepositorioReservas y sus sub-protocolos de pago, cancelación y expiración."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Final, LiteralString
from uuid import UUID

from psycopg import errors as pg_errors
from psycopg.rows import DictRow

from ....core.domain import (
    CantidadReservaInvalidaError,
    Comprador,
    ConflictoDominioError,
    DatosCompradorInvalidosError,
    ErrorDominio,
    EstadoReserva,
    EventoNoDisponibleParaReservaError,
    LocalidadNoPerteneceAEventoError,
    Reserva,
    ReservaNoEncontradaError,
    ValidacionDominioError,
)
from .conexion import ConexionPostgres

if TYPE_CHECKING:
    from ....core.ports.out import RepositorioReservas, RepositorioReservasPago
    from ....core.ports.out.repositorio_reservas import (
        RepositorioReservasCancelacion,
        RepositorioReservasExpiracion,
    )

_SQL_CONTAR_CUPOS_VIGENTES_POR_LOCALIDAD: Final[LiteralString] = """
    SELECT
        localidad_id,
        COALESCE(SUM(cantidad), 0) AS total_reservados
    FROM reservas
    WHERE evento_id = ANY(%s)
      AND estado = 'vigente'
      AND expira_en > %s
    GROUP BY localidad_id
"""

_SQL_BLOQUEAR_COMPRADOR: Final[LiteralString] = """
    SELECT documento, correo, celular
    FROM compradores
    WHERE documento = %s
    FOR UPDATE
"""

_SQL_INSERTAR_COMPRADOR_SI_NO_EXISTE: Final[LiteralString] = """
    INSERT INTO compradores (documento, correo, celular)
    VALUES (%s, %s, %s)
    ON CONFLICT (documento) DO NOTHING
"""

_SQL_CONTAR_CUPOS_VIGENTES_LOCALIDAD: Final[LiteralString] = """
    SELECT COALESCE(SUM(cantidad), 0) AS total_reservados
    FROM reservas
    WHERE localidad_id = %s
      AND estado = 'vigente'
      AND expira_en > %s
"""

_SQL_CONTAR_CUPOS_VIGENTES_COMPRADOR_EVENTO: Final[LiteralString] = """
    SELECT COALESCE(SUM(cantidad), 0) AS total_reservados
    FROM reservas
    WHERE evento_id = %s
      AND comprador_documento = %s
      AND estado = 'vigente'
      AND expira_en > %s
"""

_SQL_EXISTE_RESERVA_CON_DESCUENTO_SIA_ACTIVA_O_CONFIRMADA: Final[LiteralString] = """
    SELECT EXISTS (
        SELECT 1
        FROM reservas
        WHERE evento_id = %s
          AND comprador_documento = %s
          AND aplico_descuento_sia = TRUE
          AND (
              (estado = 'vigente' AND expira_en > %s)
              OR estado = 'confirmada'
          )
    ) AS existe
"""

_SQL_INSERTAR_RESERVA: Final[LiteralString] = """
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
"""

_SQL_BLOQUEAR_RESERVA_CON_COMPRADOR: Final[LiteralString] = """
    SELECT
        r.id AS reserva_id,
        r.evento_id,
        r.localidad_id,
        r.comprador_documento,
        r.cantidad,
        r.monto_total_cop,
        r.aplico_descuento_sia,
        r.porcentaje_descuento_sia,
        r.estado AS reserva_estado,
        r.creada_en,
        r.expira_en,
        c.documento AS comprador_doc,
        c.correo AS comprador_correo,
        c.celular AS comprador_celular
    FROM reservas AS r
    INNER JOIN compradores AS c ON c.documento = r.comprador_documento
    WHERE r.id = %s
    FOR UPDATE OF r
"""

_SQL_ACTUALIZAR_ESTADO_RESERVA: Final[LiteralString] = """
    UPDATE reservas
    SET estado = %s
    WHERE id = %s
"""

_SQL_BLOQUEAR_RESERVAS_VIGENTES_EXPIRADAS: Final[LiteralString] = """
    SELECT id
    FROM reservas
    WHERE estado = 'vigente'
      AND expira_en <= %s
    FOR UPDATE SKIP LOCKED
"""

_SQL_MARCAR_RESERVAS_VENCIDAS: Final[LiteralString] = """
    UPDATE reservas
    SET estado = 'vencida'
    WHERE id = ANY(%s)
      AND estado = 'vigente'
"""

_SQL_BLOQUEAR_RESERVAS_ACTIVAS_EVENTO_CON_COMPRADOR: Final[LiteralString] = """
    SELECT
        r.id AS reserva_id,
        r.evento_id,
        r.localidad_id,
        r.comprador_documento,
        r.cantidad,
        r.monto_total_cop,
        r.aplico_descuento_sia,
        r.porcentaje_descuento_sia,
        r.estado AS reserva_estado,
        r.creada_en,
        r.expira_en,
        c.documento AS comprador_doc,
        c.correo AS comprador_correo,
        c.celular AS comprador_celular
    FROM reservas AS r
    INNER JOIN compradores AS c ON c.documento = r.comprador_documento
    WHERE r.evento_id = %s
      AND r.estado IN ('vigente', 'confirmada')
    ORDER BY r.creada_en ASC, r.id ASC
    FOR UPDATE OF r
"""

_SQL_ANULAR_RESERVAS_POR_IDS: Final[LiteralString] = """
    UPDATE reservas
    SET estado = 'anulada'
    WHERE evento_id = %s
      AND id = ANY(%s)
      AND estado IN ('vigente', 'confirmada')
"""

_ERRORES_POR_RESTRICCION: Final[dict[str, tuple[type[ErrorDominio], str]]] = {
    "chk_compradores_documento_no_vacio": (
        DatosCompradorInvalidosError,
        "El documento del comprador es obligatorio.",
    ),
    "chk_compradores_documento_formato": (
        DatosCompradorInvalidosError,
        "El documento debe contener únicamente dígitos numéricos entre 5 y 12 caracteres.",
    ),
    "chk_compradores_correo_no_vacio": (
        DatosCompradorInvalidosError,
        "El correo del comprador es obligatorio.",
    ),
    "chk_compradores_celular_no_vacio": (
        DatosCompradorInvalidosError,
        "El celular del comprador es obligatorio.",
    ),
    "chk_compradores_celular_formato": (
        DatosCompradorInvalidosError,
        "El celular debe contener únicamente dígitos numéricos entre 7 y 15 caracteres.",
    ),
    "reservas_pkey": (
        ConflictoDominioError,
        "Ya existe una reserva registrada con ese identificador.",
    ),
    "reservas_evento_id_fkey": (
        EventoNoDisponibleParaReservaError,
        "El evento no está disponible para reservar.",
    ),
    "reservas_localidad_id_fkey": (
        LocalidadNoPerteneceAEventoError,
        "La localidad no pertenece al evento seleccionado.",
    ),
    "reservas_comprador_documento_fkey": (
        ConflictoDominioError,
        "El comprador asociado a la reserva no se encuentra registrado.",
    ),
    "chk_reservas_cantidad_valida": (
        CantidadReservaInvalidaError,
        "Cada reserva permite únicamente entre 1 y 4 boletas.",
    ),
    "chk_reservas_monto_total_entero": (
        ValidacionDominioError,
        "El monto total en COP de la reserva debe ser un número entero mayor o igual a cero.",
    ),
    "chk_reservas_porcentaje_descuento_valido": (
        ValidacionDominioError,
        "El porcentaje de descuento SIA debe estar entre 0 y 100.",
    ),
    "chk_reservas_estado_valido": (
        ValidacionDominioError,
        "El estado de la reserva no es válido.",
    ),
    "chk_reservas_vigencia_coherente": (
        ValidacionDominioError,
        "La fecha de expiración de la reserva debe ser posterior a su creación.",
    ),
}


class RepositorioReservasPostgres:
    """Implementación en PostgreSQL del puerto RepositorioReservas con SQL parametrizado."""

    def __init__(self, conexion: ConexionPostgres) -> None:
        self._conexion = conexion

    def contar_cupos_vigentes_por_localidad(
        self,
        evento_ids: list[UUID],
        ahora: datetime,
    ) -> dict[UUID, int]:
        """Retorna la suma de cupos en reservas vigentes (expira_en > ahora) por localidad."""
        ahora_utc = _asegurar_utc_estricto(ahora)
        if not evento_ids:
            return {}

        with self._conexion.sesion_lectura() as conn:
            filas = conn.execute(
                _SQL_CONTAR_CUPOS_VIGENTES_POR_LOCALIDAD,
                (list(evento_ids), ahora_utc),
            ).fetchall()

        resultado: dict[UUID, int] = {}
        for fila in filas:
            localidad_id = fila["localidad_id"]
            clave = localidad_id if isinstance(localidad_id, UUID) else UUID(str(localidad_id))
            resultado[clave] = int(fila["total_reservados"])
        return resultado

    def obtener_comprador_para_actualizacion(self, documento: str) -> Comprador | None:
        """Obtiene y bloquea el registro del comprador por documento en la transacción activa."""
        documento_limpio = Comprador.validar_documento(documento)
        conn = self._conexion.requerir_transaccion_activa()
        fila = conn.execute(_SQL_BLOQUEAR_COMPRADOR, (documento_limpio,)).fetchone()
        if fila is None:
            return None
        return _mapear_comprador(fila)

    def registrar_comprador(self, comprador: Comprador) -> Comprador:
        """Registra un comprador nuevo si no existe y retorna el registro persistido y bloqueado."""
        candidato: object = comprador
        if not isinstance(candidato, Comprador):
            raise ValidacionDominioError("El comprador proporcionado no es válido.")
        comprador.validar_identificacion_sin_contrasena()

        conn = self._conexion.requerir_transaccion_activa()
        try:
            conn.execute(
                _SQL_INSERTAR_COMPRADOR_SI_NO_EXISTE,
                (comprador.documento, comprador.correo, comprador.celular),
            )
            fila = conn.execute(_SQL_BLOQUEAR_COMPRADOR, (comprador.documento,)).fetchone()
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise DatosCompradorInvalidosError(
                "Los datos del comprador tienen un formato o longitud no soportados."
            ) from exc

        if fila is None:
            raise ConflictoDominioError(
                "No fue posible registrar o recuperar el comprador en la transacción."
            )
        return _mapear_comprador(fila)

    def contar_cupos_vigentes_localidad(self, localidad_id: UUID, ahora: datetime) -> int:
        """Retorna la suma de cupos en reservas vigentes (expira_en > ahora) de una localidad."""
        _validar_uuid(localidad_id, "la localidad")
        ahora_utc = _asegurar_utc_estricto(ahora)
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_CONTAR_CUPOS_VIGENTES_LOCALIDAD,
                (localidad_id, ahora_utc),
            ).fetchone()
        if fila is None:
            return 0
        return int(fila["total_reservados"])

    def contar_cupos_vigentes_comprador_evento(
        self,
        evento_id: UUID,
        documento: str,
        ahora: datetime,
    ) -> int:
        """Retorna la suma de boletas en reservas vigentes del comprador para un evento."""
        _validar_uuid(evento_id, "el evento")
        documento_limpio = Comprador.validar_documento(documento)
        ahora_utc = _asegurar_utc_estricto(ahora)
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_CONTAR_CUPOS_VIGENTES_COMPRADOR_EVENTO,
                (evento_id, documento_limpio, ahora_utc),
            ).fetchone()
        if fila is None:
            return 0
        return int(fila["total_reservados"])

    def existe_reserva_con_descuento_sia_activa_o_confirmada(
        self,
        evento_id: UUID,
        documento: str,
        ahora: datetime,
    ) -> bool:
        """Indica si existe una reserva vigente (expira_en > ahora) o confirmada con descuento SIA."""
        _validar_uuid(evento_id, "el evento")
        documento_limpio = Comprador.validar_documento(documento)
        ahora_utc = _asegurar_utc_estricto(ahora)
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(
                _SQL_EXISTE_RESERVA_CON_DESCUENTO_SIA_ACTIVA_O_CONFIRMADA,
                (evento_id, documento_limpio, ahora_utc),
            ).fetchone()
        if fila is None:
            return False
        return bool(fila["existe"])

    def guardar_reserva(self, reserva: Reserva) -> None:
        """Persiste una nueva reserva dentro de la transacción activa."""
        candidato: object = reserva
        if not isinstance(candidato, Reserva):
            raise ValidacionDominioError("La reserva proporcionada no es válida.")

        conn = self._conexion.requerir_transaccion_activa()
        creada_utc = _asegurar_utc_estricto(
            reserva.creada_en,
            "La fecha y hora de creación de la reserva debe incluir zona horaria (UTC).",
        )
        expira_utc = _asegurar_utc_estricto(
            reserva.expira_en,
            "La fecha y hora de expiración de la reserva debe incluir zona horaria (UTC).",
        )

        try:
            conn.execute(
                _SQL_INSERTAR_RESERVA,
                (
                    reserva.id,
                    reserva.evento_id,
                    reserva.localidad_id,
                    reserva.comprador_documento,
                    reserva.cantidad,
                    reserva.monto_total_cop,
                    reserva.aplico_descuento_sia,
                    reserva.porcentaje_descuento_sia,
                    reserva.estado.value,
                    creada_utc,
                    expira_utc,
                ),
            )
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise ValidacionDominioError(
                "Los datos de la reserva tienen un formato o rango no soportado."
            ) from exc

    def obtener_reserva_para_actualizacion(
        self,
        reserva_id: UUID,
    ) -> tuple[Reserva, Comprador] | None:
        """Obtiene y bloquea pesimistamente la reserva junto con su comprador en la transacción activa."""
        _validar_uuid(reserva_id, "la reserva")
        conn = self._conexion.requerir_transaccion_activa()
        fila = conn.execute(_SQL_BLOQUEAR_RESERVA_CON_COMPRADOR, (reserva_id,)).fetchone()
        if fila is None:
            return None
        return _mapear_reserva_y_comprador(fila)

    def actualizar_reserva(self, reserva: Reserva) -> None:
        """Persiste los cambios de estado de una reserva dentro de la transacción activa."""
        candidato: object = reserva
        if not isinstance(candidato, Reserva):
            raise ValidacionDominioError("La reserva proporcionada no es válida.")

        conn = self._conexion.requerir_transaccion_activa()
        try:
            resultado = conn.execute(
                _SQL_ACTUALIZAR_ESTADO_RESERVA,
                (
                    reserva.estado.value,
                    reserva.id,
                ),
            )
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise ValidacionDominioError(
                "Los datos de la reserva tienen un formato o rango no soportado."
            ) from exc

        if resultado.rowcount != 1:
            raise ReservaNoEncontradaError()

    def expirar_reservas_vencidas(self, ahora: datetime) -> int:
        """Marca atómicamente como vencidas las reservas vigentes con expira_en <= ahora (CU-09)."""
        ahora_utc = _asegurar_utc_estricto(ahora)
        conn = self._conexion.requerir_transaccion_activa()

        try:
            filas = conn.execute(
                _SQL_BLOQUEAR_RESERVAS_VIGENTES_EXPIRADAS,
                (ahora_utc,),
            ).fetchall()
            if not filas:
                return 0

            ids_vencidas = [_a_uuid(fila["id"]) for fila in filas]
            resultado = conn.execute(
                _SQL_MARCAR_RESERVAS_VENCIDAS,
                (ids_vencidas,),
            )
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise ValidacionDominioError(
                "Los datos para expirar reservas tienen un formato o rango no soportado."
            ) from exc

        return max(int(resultado.rowcount), 0)

    def anular_reservas_activas_evento(
        self,
        evento_id: UUID,
    ) -> list[tuple[Reserva, Comprador]]:
        """Bloquea pesimistamente y anula reservas 'vigente' y 'confirmada' del evento (CU-10)."""
        _validar_uuid(evento_id, "el evento")
        conn = self._conexion.requerir_transaccion_activa()

        try:
            filas = conn.execute(
                _SQL_BLOQUEAR_RESERVAS_ACTIVAS_EVENTO_CON_COMPRADOR,
                (evento_id,),
            ).fetchall()
            if not filas:
                return []

            pares = [_mapear_reserva_y_comprador(fila) for fila in filas]
            for reserva, _ in pares:
                reserva.anular()

            ids_reservas = [reserva.id for reserva, _ in pares]
            resultado = conn.execute(
                _SQL_ANULAR_RESERVAS_POR_IDS,
                (evento_id, ids_reservas),
            )
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise ValidacionDominioError(
                "Los datos para anular las reservas del evento tienen un formato no soportado."
            ) from exc

        if resultado.rowcount != len(ids_reservas):
            raise ConflictoDominioError(
                "No fue posible anular la totalidad de las reservas activas del evento."
            )

        return pares


def _validar_uuid(valor: UUID, nombre_campo: str) -> None:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(f"El identificador de {nombre_campo} debe ser un UUID válido.")


def _asegurar_utc_estricto(
    instante: Any,
    mensaje_error: str = "La fecha y hora actual debe incluir zona horaria (UTC).",
) -> datetime:
    if not isinstance(instante, datetime) or instante.tzinfo is None or instante.utcoffset() is None:
        raise ValidacionDominioError(mensaje_error)
    return instante.astimezone(timezone.utc)


def _mapear_comprador(fila: DictRow) -> Comprador:
    return Comprador(
        documento=str(fila["documento"]),
        correo=str(fila["correo"]),
        celular=str(fila["celular"]),
    )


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


def _a_entero(valor: Any) -> int:
    if isinstance(valor, bool):
        raise ValidacionDominioError("El valor numérico entero recuperado no es válido.")
    if isinstance(valor, int):
        return valor
    return int(valor)


def _a_booleano(valor: Any) -> bool:
    if isinstance(valor, bool):
        return valor
    raise ValidacionDominioError("El valor booleano recuperado de la reserva no es válido.")


def _a_decimal(valor: Any) -> Decimal:
    if isinstance(valor, Decimal):
        return valor
    return Decimal(str(valor))


def _a_porcentaje_decimal(valor: Any) -> Decimal:
    dec = _a_decimal(valor)
    if dec == 0:
        return Decimal("0")
    if dec == dec.to_integral_value():
        return dec.quantize(Decimal("1"))
    return dec


def _a_estado_reserva(valor: Any) -> EstadoReserva:
    try:
        return EstadoReserva(str(valor))
    except ValueError as exc:
        raise ValidacionDominioError("El estado de la reserva almacenada no es válido.") from exc


def _mapear_reserva_y_comprador(fila: DictRow) -> tuple[Reserva, Comprador]:
    reserva = Reserva(
        id=_a_uuid(fila["reserva_id"]),
        evento_id=_a_uuid(fila["evento_id"]),
        localidad_id=_a_uuid(fila["localidad_id"]),
        comprador_documento=str(fila["comprador_documento"]),
        cantidad=_a_entero(fila["cantidad"]),
        monto_total_cop=_a_decimal(fila["monto_total_cop"]),
        aplico_descuento_sia=_a_booleano(fila["aplico_descuento_sia"]),
        porcentaje_descuento_sia=_a_porcentaje_decimal(fila["porcentaje_descuento_sia"]),
        estado=_a_estado_reserva(fila["reserva_estado"]),
        creada_en=_asegurar_utc_almacenado(
            fila["creada_en"],
            "La fecha de creación de la reserva almacenada no es válida.",
        ),
        expira_en=_asegurar_utc_almacenado(
            fila["expira_en"],
            "La fecha de expiración de la reserva almacenada no es válida.",
        ),
    )
    comprador = Comprador(
        documento=str(fila["comprador_doc"]),
        correo=str(fila["comprador_correo"]),
        celular=str(fila["comprador_celular"]),
    )
    return reserva, comprador


def _traducir_error_integridad(exc: pg_errors.IntegrityError) -> ErrorDominio:
    restriccion = exc.diag.constraint_name
    if restriccion is not None and restriccion in _ERRORES_POR_RESTRICCION:
        clase_error, mensaje = _ERRORES_POR_RESTRICCION[restriccion]
        return clase_error(mensaje)
    if isinstance(exc, pg_errors.UniqueViolation):
        return ConflictoDominioError("Conflicto de unicidad al persistir el comprador o la reserva.")
    if isinstance(exc, pg_errors.ForeignKeyViolation):
        return ConflictoDominioError("La operación viola una referencia de integridad en base de datos.")
    if isinstance(exc, pg_errors.CheckViolation):
        return ValidacionDominioError(
            "Los datos incumplen las restricciones de validación en base de datos."
        )
    return ConflictoDominioError("Error de integridad al persistir el comprador o la reserva.")


if TYPE_CHECKING:

    def _verificar_puerto(repo: RepositorioReservasPostgres) -> RepositorioReservas:
        return repo

    def _verificar_puerto_pago(repo: RepositorioReservasPostgres) -> RepositorioReservasPago:
        return repo

    def _verificar_puerto_expiracion(
        repo: RepositorioReservasPostgres,
    ) -> RepositorioReservasExpiracion:
        return repo

    def _verificar_puerto_cancelacion(
        repo: RepositorioReservasPostgres,
    ) -> RepositorioReservasCancelacion:
        return repo
