"""Adaptador PostgreSQL del puerto de salida RepositorioEventos."""

from collections.abc import Sequence
from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Final, LiteralString
from uuid import UUID

from psycopg import Connection
from psycopg import errors as pg_errors
from psycopg.rows import DictRow

from ....core.domain import (
    ConflictoDominioError,
    ErrorDominio,
    EstadoEvento,
    Evento,
    EventoNoEditableError,
    EventoNoEncontradoError,
    EventoNoPerteneceAOrganizadorError,
    EventoNoPublicableError,
    EventoYaCanceladoError,
    Localidad,
    NombreLocalidadDuplicadoError,
    Organizador,
    OrganizadorNoEncontradoError,
    ValidacionDominioError,
)
from .conexion import ConexionPostgres

if TYPE_CHECKING:
    from ....core.ports.out import RepositorioEventos

_SQL_LISTAR_ORGANIZADORES: Final[LiteralString] = """
    SELECT id, nombre, correo
    FROM organizadores
    ORDER BY nombre ASC, correo ASC
"""

_SQL_OBTENER_ORGANIZADOR: Final[LiteralString] = """
    SELECT id, nombre, correo
    FROM organizadores
    WHERE id = %s
"""

_SQL_INSERTAR_EVENTO: Final[LiteralString] = """
    INSERT INTO eventos (id, organizador_id, nombre, fecha_hora_inicio, lugar, estado)
    VALUES (%s, %s, %s, %s, %s, %s)
"""

_SQL_BLOQUEAR_EVENTO: Final[LiteralString] = """
    SELECT
        id AS evento_id,
        organizador_id,
        nombre AS evento_nombre,
        fecha_hora_inicio,
        lugar,
        estado
    FROM eventos
    WHERE id = %s
    FOR UPDATE
"""

_SQL_ACTUALIZAR_EVENTO_BORRADOR: Final[LiteralString] = """
    UPDATE eventos
    SET organizador_id = %s,
        nombre = %s,
        fecha_hora_inicio = %s,
        lugar = %s,
        estado = %s
    WHERE id = %s AND estado = %s
"""

_SQL_TRANSICIONAR_ESTADO_EVENTO: Final[LiteralString] = """
    UPDATE eventos
    SET estado = %s
    WHERE id = %s AND estado = %s
"""

_SQL_BLOQUEAR_LOCALIDADES_EVENTO: Final[LiteralString] = """
    SELECT
        id AS localidad_id,
        nombre AS localidad_nombre,
        aforo AS localidad_aforo,
        precio_cop AS localidad_precio_cop
    FROM localidades
    WHERE evento_id = %s
    ORDER BY nombre ASC, id ASC
    FOR UPDATE
"""

_SQL_LISTAR_LOCALIDADES_EVENTO: Final[LiteralString] = """
    SELECT
        id AS localidad_id,
        nombre AS localidad_nombre,
        aforo AS localidad_aforo,
        precio_cop AS localidad_precio_cop
    FROM localidades
    WHERE evento_id = %s
    ORDER BY nombre ASC, id ASC
"""

_SQL_BLOQUEAR_IDS_LOCALIDADES_EVENTO: Final[LiteralString] = """
    SELECT id
    FROM localidades
    WHERE evento_id = %s
    ORDER BY id ASC
    FOR UPDATE
"""

_SQL_ELIMINAR_LOCALIDADES_POR_IDS: Final[LiteralString] = """
    DELETE FROM localidades
    WHERE evento_id = %s AND id = ANY(%s)
"""

_SQL_INSERTAR_LOCALIDAD: Final[LiteralString] = """
    INSERT INTO localidades (id, evento_id, nombre, aforo, precio_cop)
    VALUES (%s, %s, %s, %s, %s)
"""

_SQL_ACTUALIZAR_LOCALIDAD: Final[LiteralString] = """
    UPDATE localidades
    SET nombre = %s,
        aforo = %s,
        precio_cop = %s
    WHERE id = %s AND evento_id = %s
"""

_SELECT_EVENTO_CON_LOCALIDADES: Final[LiteralString] = """
    SELECT
        e.id AS evento_id,
        e.organizador_id,
        e.nombre AS evento_nombre,
        e.fecha_hora_inicio,
        e.lugar,
        e.estado,
        l.id AS localidad_id,
        l.nombre AS localidad_nombre,
        l.aforo AS localidad_aforo,
        l.precio_cop AS localidad_precio_cop
    FROM eventos AS e
    LEFT JOIN localidades AS l ON l.evento_id = e.id
"""

_SQL_LISTAR_EVENTOS_POR_ORGANIZADOR: Final[LiteralString] = (
    _SELECT_EVENTO_CON_LOCALIDADES
    + """
    WHERE e.organizador_id = %s
    ORDER BY e.fecha_hora_inicio ASC, e.nombre ASC, e.id ASC, l.nombre ASC, l.id ASC
"""
)

_SQL_LISTAR_EVENTOS_EN_CARTELERA: Final[LiteralString] = (
    _SELECT_EVENTO_CON_LOCALIDADES
    + """
    WHERE e.estado = %s
      AND e.fecha_hora_inicio > %s
      AND (%s::text IS NULL OR e.nombre ILIKE %s ESCAPE '!')
      AND (%s::timestamptz IS NULL OR e.fecha_hora_inicio >= %s)
      AND (%s::timestamptz IS NULL OR e.fecha_hora_inicio < %s)
    ORDER BY e.fecha_hora_inicio ASC, e.nombre ASC, e.id ASC, l.nombre ASC, l.id ASC
"""
)

_SQL_OBTENER_EVENTO: Final[LiteralString] = (
    _SELECT_EVENTO_CON_LOCALIDADES
    + """
    WHERE e.id = %s
    ORDER BY l.nombre ASC, l.id ASC
"""
)

_SQL_OBTENER_CABECERA_EVENTO: Final[LiteralString] = """
    SELECT
        id AS evento_id,
        organizador_id,
        nombre AS evento_nombre,
        fecha_hora_inicio,
        lugar,
        estado
    FROM eventos
    WHERE id = %s
"""

_SQL_BLOQUEAR_LOCALIDAD_POR_EVENTO: Final[LiteralString] = """
    SELECT
        id AS localidad_id,
        nombre AS localidad_nombre,
        aforo AS localidad_aforo,
        precio_cop AS localidad_precio_cop
    FROM localidades
    WHERE id = %s AND evento_id = %s
    FOR UPDATE
"""

_ERRORES_POR_RESTRICCION: Final[dict[str, tuple[type[ErrorDominio], str]]] = {
    "uq_localidades_evento_nombre_ci": (
        NombreLocalidadDuplicadoError,
        "Ya existe una localidad con ese nombre en el evento.",
    ),
    "eventos_pkey": (
        ConflictoDominioError,
        "Ya existe un evento registrado con ese identificador.",
    ),
    "localidades_pkey": (
        ConflictoDominioError,
        "Ya existe una localidad registrada con ese identificador.",
    ),
    "eventos_organizador_id_fkey": (
        OrganizadorNoEncontradoError,
        "El organizador seleccionado no se encuentra registrado.",
    ),
    "localidades_evento_id_fkey": (
        EventoNoEncontradoError,
        "El evento solicitado no existe.",
    ),
    "chk_eventos_nombre_no_vacio": (
        ValidacionDominioError,
        "Los campos obligatorios del evento no pueden estar vacíos (nombre).",
    ),
    "chk_eventos_lugar_no_vacio": (
        ValidacionDominioError,
        "Los campos obligatorios del evento no pueden estar vacíos (lugar).",
    ),
    "chk_eventos_estado_valido": (
        ValidacionDominioError,
        "El estado del evento no es válido.",
    ),
    "chk_localidades_nombre_no_vacio": (
        ValidacionDominioError,
        "El nombre de la localidad es obligatorio.",
    ),
    "chk_localidades_aforo_positivo": (
        ValidacionDominioError,
        "El aforo de la localidad debe ser mayor que cero.",
    ),
    "chk_localidades_precio_cop_entero": (
        ValidacionDominioError,
        "El precio en COP debe ser un número entero mayor o igual a cero.",
    ),
}


class RepositorioEventosPostgres:
    """Implementación en PostgreSQL del puerto RepositorioEventos con SQL parametrizado."""

    def __init__(self, conexion: ConexionPostgres) -> None:
        self._conexion = conexion

    def listar_organizadores(self) -> list[Organizador]:
        """Retorna todos los organizadores culturales registrados."""
        with self._conexion.conexion(autocommit=True) as conn:
            filas = conn.execute(_SQL_LISTAR_ORGANIZADORES).fetchall()
        return [_mapear_organizador(fila) for fila in filas]

    def obtener_organizador(self, organizador_id: UUID) -> Organizador | None:
        """Obtiene un organizador por su identificador o None si no existe."""
        with self._conexion.sesion_lectura() as conn:
            fila = conn.execute(_SQL_OBTENER_ORGANIZADOR, (organizador_id,)).fetchone()
        if fila is None:
            return None
        return _mapear_organizador(fila)

    def guardar_evento(self, evento: Evento) -> None:
        """Persiste atómicamente un evento nuevo junto con sus localidades iniciales."""
        try:
            with self._conexion.transaccion() as conn:
                conn.execute(
                    _SQL_INSERTAR_EVENTO,
                    (
                        evento.id,
                        evento.organizador_id,
                        evento.nombre,
                        _asegurar_utc(evento.fecha_hora_inicio),
                        evento.lugar,
                        evento.estado.value,
                    ),
                )
                _insertar_localidades(conn, evento.id, evento.localidades)
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise ValidacionDominioError(
                "Los datos del evento o sus localidades tienen un formato o rango no soportado."
            ) from exc

    def actualizar_evento(self, evento: Evento) -> None:
        """Persiste atómicamente cambios en borrador, publicación o cancelación con bloqueo FOR UPDATE."""
        candidato: object = evento
        if not isinstance(candidato, Evento):
            raise ValidacionDominioError("El evento proporcionado para actualizar no es válido.")

        try:
            with self._conexion.transaccion() as conn:
                fila_evento = conn.execute(_SQL_BLOQUEAR_EVENTO, (evento.id,)).fetchone()
                if fila_evento is None:
                    raise EventoNoEncontradoError("El evento solicitado no existe.")

                organizador_actual_id = _a_uuid(fila_evento["organizador_id"])
                if organizador_actual_id != evento.organizador_id:
                    raise EventoNoPerteneceAOrganizadorError(
                        "El evento no pertenece al organizador seleccionado."
                    )

                estado_actual = _a_estado_evento(fila_evento["estado"])
                estado_objetivo: object = evento.estado
                if estado_objetivo is EstadoEvento.publicado:
                    _publicar_evento_en_transaccion(conn, fila_evento, estado_actual, evento)
                elif estado_objetivo is EstadoEvento.borrador:
                    _actualizar_borrador_en_transaccion(conn, estado_actual, evento)
                elif estado_objetivo is EstadoEvento.cancelado:
                    _cancelar_evento_en_transaccion(conn, fila_evento, estado_actual, evento)
                else:
                    raise ValidacionDominioError(
                        "Estado de evento no soportado para actualización: "
                        "solo se admiten los estados 'borrador', 'publicado' y 'cancelado'."
                    )
        except pg_errors.IntegrityError as exc:
            raise _traducir_error_integridad(exc) from exc
        except pg_errors.DataError as exc:
            raise ValidacionDominioError(
                "Los datos del evento o sus localidades tienen un formato o rango no soportado."
            ) from exc

    def listar_eventos_por_organizador(self, organizador_id: UUID) -> list[Evento]:
        """Retorna únicamente los eventos asociados al identificador del organizador."""
        with self._conexion.conexion(autocommit=True) as conn:
            filas = conn.execute(
                _SQL_LISTAR_EVENTOS_POR_ORGANIZADOR,
                (organizador_id,),
            ).fetchall()
        return _construir_eventos_desde_filas(filas)

    def listar_eventos_en_cartelera(
        self,
        ahora: datetime,
        texto_busqueda: str | None = None,
        fecha_inicio_utc: datetime | None = None,
        fecha_fin_utc: datetime | None = None,
    ) -> list[Evento]:
        """Retorna eventos publicados no iniciados ordenados cronológicamente de menor a mayor."""
        ahora_utc = _asegurar_utc_estricto(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )
        patron_busqueda = _construir_patron_ilike(texto_busqueda)
        inicio_utc = (
            _asegurar_utc_estricto(
                fecha_inicio_utc,
                "La fecha inicial del filtro debe incluir zona horaria (UTC).",
            )
            if fecha_inicio_utc is not None
            else None
        )
        fin_utc = (
            _asegurar_utc_estricto(
                fecha_fin_utc,
                "La fecha final del filtro debe incluir zona horaria (UTC).",
            )
            if fecha_fin_utc is not None
            else None
        )
        with self._conexion.conexion(autocommit=True) as conn:
            filas = conn.execute(
                _SQL_LISTAR_EVENTOS_EN_CARTELERA,
                (
                    EstadoEvento.publicado.value,
                    ahora_utc,
                    patron_busqueda,
                    patron_busqueda,
                    inicio_utc,
                    inicio_utc,
                    fin_utc,
                    fin_utc,
                ),
            ).fetchall()
        return _construir_eventos_desde_filas(filas)

    def obtener_evento(self, evento_id: UUID) -> Evento | None:
        """Obtiene un evento con sus localidades por identificador o None si no existe.

        Si existe una transacción ACID activa en el contexto (p. ej. CU-10), adquiere el bloqueo
        pesimista FOR UPDATE sobre la fila del evento para serializar frente a reservas o pagos.
        """
        conn_activa = self._conexion.conexion_transaccion_activa()
        if conn_activa is not None:
            fila_evento = conn_activa.execute(_SQL_BLOQUEAR_EVENTO, (evento_id,)).fetchone()
            if fila_evento is None:
                return None
            filas_localidades = conn_activa.execute(
                _SQL_LISTAR_LOCALIDADES_EVENTO,
                (evento_id,),
            ).fetchall()
            localidades = [_mapear_localidad(fila, evento_id) for fila in filas_localidades]
            return _mapear_evento(fila_evento, localidades)

        with self._conexion.conexion(autocommit=True) as conn:
            filas = conn.execute(_SQL_OBTENER_EVENTO, (evento_id,)).fetchall()
        eventos = _construir_eventos_desde_filas(filas)
        if not eventos:
            return None
        return eventos[0]

    def obtener_evento_con_localidad_bloqueada(
        self,
        evento_id: UUID,
        localidad_id: UUID,
    ) -> tuple[Evento, Localidad] | tuple[Evento, None] | None:
        """Obtiene el evento y bloquea con FOR UPDATE la localidad solicitada en la transacción activa."""
        candidato_evento: object = evento_id
        if not isinstance(candidato_evento, UUID):
            raise ValidacionDominioError("El identificador del evento debe ser un UUID válido.")
        candidato_localidad: object = localidad_id
        if not isinstance(candidato_localidad, UUID):
            raise ValidacionDominioError("El identificador de la localidad debe ser un UUID válido.")

        conn = self._conexion.requerir_transaccion_activa()
        fila_evento = conn.execute(_SQL_OBTENER_CABECERA_EVENTO, (evento_id,)).fetchone()
        if fila_evento is None:
            return None

        fila_localidad = conn.execute(
            _SQL_BLOQUEAR_LOCALIDAD_POR_EVENTO,
            (localidad_id, evento_id),
        ).fetchone()
        if fila_localidad is None:
            return _mapear_evento(fila_evento, []), None

        localidad = _mapear_localidad(fila_localidad, evento_id)
        return _mapear_evento(fila_evento, [localidad]), localidad


def _actualizar_borrador_en_transaccion(
    conn: Connection[DictRow],
    estado_actual: EstadoEvento,
    evento: Evento,
) -> None:
    if estado_actual is EstadoEvento.publicado:
        raise EventoNoEditableError(
            "Un evento en estado 'publicado' no puede editarse y sus localidades son "
            "inmutables; solo se pueden editar eventos en estado 'borrador'."
        )
    if estado_actual is EstadoEvento.cancelado:
        raise EventoNoEditableError(
            "Un evento en estado 'cancelado' no puede editarse; solo se pueden editar "
            "eventos en estado 'borrador'."
        )

    resultado = conn.execute(
        _SQL_ACTUALIZAR_EVENTO_BORRADOR,
        (
            evento.organizador_id,
            evento.nombre,
            _asegurar_utc(evento.fecha_hora_inicio),
            evento.lugar,
            EstadoEvento.borrador.value,
            evento.id,
            EstadoEvento.borrador.value,
        ),
    )
    if resultado.rowcount != 1:
        raise EventoNoEditableError("Solo se pueden editar eventos en estado 'borrador'.")
    _sincronizar_localidades(conn, evento)


def _publicar_evento_en_transaccion(
    conn: Connection[DictRow],
    fila_evento: DictRow,
    estado_actual: EstadoEvento,
    evento: Evento,
) -> None:
    if estado_actual is EstadoEvento.publicado:
        raise EventoNoPublicableError(
            "El evento ya se encuentra publicado y solo pueden publicarse "
            "eventos en estado 'borrador'."
        )
    if estado_actual is EstadoEvento.cancelado:
        raise EventoNoPublicableError(
            "Un evento en estado 'cancelado' no puede publicarse; solo pueden "
            "publicarse eventos en estado 'borrador'."
        )

    filas_localidades = conn.execute(_SQL_BLOQUEAR_LOCALIDADES_EVENTO, (evento.id,)).fetchall()
    localidades_persistidas = [
        _mapear_localidad(fila_localidad, evento.id) for fila_localidad in filas_localidades
    ]
    evento_persistido = _mapear_evento(fila_evento, localidades_persistidas)
    evento_persistido.publicar()

    resultado = conn.execute(
        _SQL_TRANSICIONAR_ESTADO_EVENTO,
        (
            EstadoEvento.publicado.value,
            evento.id,
            EstadoEvento.borrador.value,
        ),
    )
    if resultado.rowcount != 1:
        raise EventoNoPublicableError(
            "El evento ya no se encuentra en estado 'borrador' para publicarse."
        )

    evento.nombre = evento_persistido.nombre
    evento.fecha_hora_inicio = evento_persistido.fecha_hora_inicio
    evento.lugar = evento_persistido.lugar
    evento.localidades = list(evento_persistido.localidades)
    evento.estado = EstadoEvento.publicado


def _cancelar_evento_en_transaccion(
    conn: Connection[DictRow],
    fila_evento: DictRow,
    estado_actual: EstadoEvento,
    evento: Evento,
) -> None:
    if estado_actual is EstadoEvento.cancelado:
        raise EventoYaCanceladoError(
            "El evento ya se encuentra en estado 'cancelado' y no puede cancelarse nuevamente."
        )

    filas_localidades = conn.execute(_SQL_BLOQUEAR_LOCALIDADES_EVENTO, (evento.id,)).fetchall()
    localidades_persistidas = [
        _mapear_localidad(fila_localidad, evento.id) for fila_localidad in filas_localidades
    ]
    evento_persistido = _mapear_evento(fila_evento, localidades_persistidas)
    evento_persistido.cancelar()

    resultado = conn.execute(
        _SQL_TRANSICIONAR_ESTADO_EVENTO,
        (
            EstadoEvento.cancelado.value,
            evento.id,
            estado_actual.value,
        ),
    )
    if resultado.rowcount != 1:
        raise EventoYaCanceladoError(
            "El evento ya se encuentra en estado 'cancelado' y no puede cancelarse nuevamente."
        )

    evento.nombre = evento_persistido.nombre
    evento.fecha_hora_inicio = evento_persistido.fecha_hora_inicio
    evento.lugar = evento_persistido.lugar
    evento.localidades = list(evento_persistido.localidades)
    evento.estado = EstadoEvento.cancelado


def _insertar_localidades(
    conn: Connection[DictRow],
    evento_id: UUID,
    localidades: Sequence[Localidad],
) -> None:
    if not localidades:
        return
    parametros = [(loc.id, evento_id, loc.nombre, loc.aforo, loc.precio_cop) for loc in localidades]
    with conn.cursor() as cursor:
        cursor.executemany(_SQL_INSERTAR_LOCALIDAD, parametros)


def _sincronizar_localidades(conn: Connection[DictRow], evento: Evento) -> None:
    filas_existentes = conn.execute(
        _SQL_BLOQUEAR_IDS_LOCALIDADES_EVENTO,
        (evento.id,),
    ).fetchall()
    ids_existentes = {_a_uuid(fila["id"]) for fila in filas_existentes}
    ids_objetivo = {loc.id for loc in evento.localidades}

    ids_a_eliminar = [loc_id for loc_id in ids_existentes if loc_id not in ids_objetivo]
    if ids_a_eliminar:
        conn.execute(_SQL_ELIMINAR_LOCALIDADES_POR_IDS, (evento.id, ids_a_eliminar))

    localidades_actualizadas = [
        (loc.nombre, loc.aforo, loc.precio_cop, loc.id, evento.id)
        for loc in evento.localidades
        if loc.id in ids_existentes
    ]
    if localidades_actualizadas:
        with conn.cursor() as cursor:
            cursor.executemany(_SQL_ACTUALIZAR_LOCALIDAD, localidades_actualizadas)

    localidades_nuevas = [loc for loc in evento.localidades if loc.id not in ids_existentes]
    _insertar_localidades(conn, evento.id, localidades_nuevas)


def _construir_eventos_desde_filas(filas: Sequence[DictRow]) -> list[Evento]:
    cabeceras: dict[UUID, DictRow] = {}
    localidades_por_evento: dict[UUID, list[Localidad]] = {}

    for fila in filas:
        evento_id = _a_uuid(fila["evento_id"])
        if evento_id not in cabeceras:
            cabeceras[evento_id] = fila
            localidades_por_evento[evento_id] = []

        if fila["localidad_id"] is not None:
            localidades_por_evento[evento_id].append(_mapear_localidad(fila, evento_id))

    return [
        _mapear_evento(cabecera, localidades_por_evento[evento_id])
        for evento_id, cabecera in cabeceras.items()
    ]


def _mapear_organizador(fila: DictRow) -> Organizador:
    return Organizador(
        id=_a_uuid(fila["id"]),
        nombre=_a_texto(fila["nombre"]),
        correo=_a_texto(fila["correo"]),
    )


def _mapear_evento(fila: DictRow, localidades: list[Localidad]) -> Evento:
    return Evento(
        id=_a_uuid(fila["evento_id"]),
        organizador_id=_a_uuid(fila["organizador_id"]),
        nombre=_a_texto(fila["evento_nombre"]),
        fecha_hora_inicio=_asegurar_utc(fila["fecha_hora_inicio"]),
        lugar=_a_texto(fila["lugar"]),
        estado=_a_estado_evento(fila["estado"]),
        localidades=localidades,
    )


def _mapear_localidad(fila: DictRow, evento_id: UUID) -> Localidad:
    return Localidad(
        id=_a_uuid(fila["localidad_id"]),
        evento_id=evento_id,
        nombre=_a_texto(fila["localidad_nombre"]),
        aforo=_a_entero(fila["localidad_aforo"]),
        precio_cop=_a_decimal(fila["localidad_precio_cop"]),
    )


def _traducir_error_integridad(exc: pg_errors.IntegrityError) -> ErrorDominio:
    restriccion = exc.diag.constraint_name
    if restriccion is not None and restriccion in _ERRORES_POR_RESTRICCION:
        clase_error, mensaje = _ERRORES_POR_RESTRICCION[restriccion]
        return clase_error(mensaje)

    if isinstance(exc, pg_errors.UniqueViolation):
        return ConflictoDominioError("Conflicto de unicidad al persistir la información del evento.")
    if isinstance(exc, pg_errors.ForeignKeyViolation):
        return ConflictoDominioError("La operación viola una referencia de integridad en base de datos.")
    if isinstance(exc, pg_errors.NotNullViolation):
        columna = exc.diag.column_name
        if columna:
            return ValidacionDominioError(f"El campo obligatorio '{columna}' no puede ser nulo.")
        return ValidacionDominioError("Los datos proporcionados contienen campos obligatorios nulos.")
    if isinstance(exc, pg_errors.CheckViolation):
        return ValidacionDominioError(
            "Los datos del evento o sus localidades incumplen las restricciones de validación."
        )
    return ConflictoDominioError("Error de integridad al persistir la información del evento.")


def _asegurar_utc(valor: Any) -> datetime:
    if not isinstance(valor, datetime):
        raise ValidacionDominioError("La fecha y hora de inicio debe ser una fecha válida.")
    if valor.tzinfo is None or valor.utcoffset() is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(timezone.utc)


def _asegurar_utc_estricto(valor: Any, mensaje_error: str) -> datetime:
    if not isinstance(valor, datetime) or valor.tzinfo is None or valor.utcoffset() is None:
        raise ValidacionDominioError(mensaje_error)
    return valor.astimezone(timezone.utc)


def _construir_patron_ilike(texto_busqueda: str | None) -> str | None:
    if texto_busqueda is None:
        return None
    if not isinstance(texto_busqueda, str):
        raise ValidacionDominioError("El texto de búsqueda debe ser una cadena de texto válida.")
    texto_limpio = texto_busqueda.strip()
    if not texto_limpio:
        return None
    escapado = texto_limpio.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    return f"%{escapado}%"


def _a_estado_evento(valor: Any) -> EstadoEvento:
    try:
        return EstadoEvento(_a_texto(valor))
    except ValueError as exc:
        raise ValidacionDominioError("El estado del evento almacenado no es válido.") from exc


def _a_uuid(valor: Any) -> UUID:
    if isinstance(valor, UUID):
        return valor
    return UUID(str(valor))


def _a_texto(valor: Any) -> str:
    if isinstance(valor, str):
        return valor
    return str(valor)


def _a_entero(valor: Any) -> int:
    if isinstance(valor, bool):
        raise ValidacionDominioError("El valor numérico entero recuperado no es válido.")
    if isinstance(valor, int):
        return valor
    return int(valor)


def _a_decimal(valor: Any) -> Decimal:
    if isinstance(valor, Decimal):
        return valor
    return Decimal(str(valor))


if TYPE_CHECKING:

    def _verificar_puerto(repo: RepositorioEventosPostgres) -> RepositorioEventos:
        return repo
