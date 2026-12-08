"""Entidad Evento, enumeración EstadoEvento y reglas de ciclo de vida y localidades."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID

from .excepciones import (
    ConflictoDominioError,
    EventoNoDisponibleParaReservaError,
    EventoNoEditableError,
    EventoNoPublicableError,
    EventoSinLocalidadesError,
    EventoYaCanceladoError,
    LocalidadNoEncontradaError,
    NombreLocalidadDuplicadoError,
    ValidacionDominioError,
    VentasCerradasEventoError,
)
from .localidad import Localidad


class EstadoEvento(StrEnum):
    """Estados del ciclo de vida de un evento cultural."""

    borrador = "borrador"
    publicado = "publicado"
    cancelado = "cancelado"


def _normalizar_nombre_localidad(nombre: str) -> str:
    return nombre.strip().lower()


def _validar_fecha_hora_utc(instante: datetime, mensaje_error: str) -> datetime:
    if (
        not isinstance(instante, datetime)
        or instante.tzinfo is None
        or instante.utcoffset() is None
    ):
        raise ValidacionDominioError(mensaje_error)
    return instante.astimezone(timezone.utc)


def _validar_datos_generales(
    nombre: str,
    fecha_hora_inicio: datetime,
    lugar: str,
) -> tuple[str, datetime, str]:
    campos_vacios: list[str] = []
    if not isinstance(nombre, str) or not nombre.strip():
        campos_vacios.append("nombre")
    if not isinstance(lugar, str) or not lugar.strip():
        campos_vacios.append("lugar")
    if campos_vacios:
        detalle = ", ".join(campos_vacios)
        raise ValidacionDominioError(
            f"Los campos obligatorios del evento no pueden estar vacíos ({detalle})."
        )

    fecha_hora_utc = _validar_fecha_hora_utc(
        fecha_hora_inicio,
        "La fecha y hora de inicio del evento debe incluir zona horaria (UTC).",
    )

    return nombre.strip(), fecha_hora_utc, lugar.strip()


@dataclass
class Evento:
    """Representa un evento cultural con sus localidades y ciclo de vida."""

    id: UUID
    organizador_id: UUID
    nombre: str
    fecha_hora_inicio: datetime
    lugar: str
    estado: EstadoEvento = EstadoEvento.borrador
    localidades: list[Localidad] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._validar_identificadores_evento()
        estado_actual: object = self.estado
        if not isinstance(estado_actual, EstadoEvento):
            raise ValidacionDominioError("El estado del evento no es válido.")

        self.nombre, self.fecha_hora_inicio, self.lugar = _validar_datos_generales(
            self.nombre,
            self.fecha_hora_inicio,
            self.lugar,
        )
        self.localidades = self._validar_localidades_iniciales(self.localidades)

    def editar_borrador(self, nombre: str, fecha_hora_inicio: datetime, lugar: str) -> None:
        """Actualiza los datos generales del evento únicamente si está en estado borrador."""
        self._verificar_editable_en_borrador()
        self.nombre, self.fecha_hora_inicio, self.lugar = _validar_datos_generales(
            nombre,
            fecha_hora_inicio,
            lugar,
        )

    def agregar_localidad(self, localidad: Localidad) -> None:
        """Agrega una localidad nueva al evento únicamente si está en estado borrador."""
        self._verificar_editable_en_borrador()
        self._validar_localidad_para_evento(localidad)
        if any(existente.id == localidad.id for existente in self.localidades):
            raise ConflictoDominioError("Ya existe una localidad con ese identificador en el evento.")
        self._asegurar_nombre_localidad_unico(localidad.nombre)
        self.localidades.append(localidad)

    def actualizar_localidad(self, localidad: Localidad) -> None:
        """Actualiza una localidad existente del evento únicamente si está en estado borrador."""
        self._verificar_editable_en_borrador()
        self._validar_localidad_para_evento(localidad)
        indice = self._buscar_indice_localidad(localidad.id)
        self._asegurar_nombre_localidad_unico(localidad.nombre, ignorar_id=localidad.id)
        self.localidades[indice] = localidad

    def eliminar_localidad(self, localidad_id: UUID) -> None:
        """Elimina una localidad existente del evento únicamente si está en estado borrador."""
        self._verificar_editable_en_borrador()
        indice = self._buscar_indice_localidad(localidad_id)
        self.localidades.pop(indice)

    def publicar(self) -> None:
        """Publica el evento en cartelera si está en borrador y cumple todas sus invariantes."""
        self._verificar_publicable_en_borrador()
        self._validar_identificadores_evento()
        nombre_limpio, fecha_hora_utc, lugar_limpio = _validar_datos_generales(
            self.nombre,
            self.fecha_hora_inicio,
            self.lugar,
        )

        coleccion_localidades: object = self.localidades
        if not isinstance(coleccion_localidades, list | tuple):
            raise ValidacionDominioError("Las localidades del evento deben ser una lista válida.")
        if len(coleccion_localidades) < 1:
            raise EventoSinLocalidadesError(
                "El evento debe tener al menos una localidad para publicarse."
            )

        localidades_validadas = self._validar_localidades_iniciales(self.localidades)

        self.nombre = nombre_limpio
        self.fecha_hora_inicio = fecha_hora_utc
        self.lugar = lugar_limpio
        self.localidades = localidades_validadas
        self.estado = EstadoEvento.publicado

    def cancelar(self) -> None:
        """Cancela el evento desde borrador o publicado hacia el estado terminal cancelado."""
        self._verificar_cancelable()
        self._validar_identificadores_evento()
        self.estado = EstadoEvento.cancelado
        
    def ha_iniciado(self, ahora: datetime) -> bool:
        """Indica si el evento ya alcanzó o superó exactamente su fecha y hora de inicio en UTC."""
        ahora_utc = _validar_fecha_hora_utc(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )
        return ahora_utc >= self.fecha_hora_inicio

    def esta_en_cartelera(self, ahora: datetime) -> bool:
        """Indica si el evento está publicado y aún no alcanza su hora de inicio."""
        return self._esta_publicado_antes_de_inicio(ahora)

    def esta_abierto_para_ventas(self, ahora: datetime) -> bool:
        """Indica si el evento está publicado y abierto para reservas y pagos (ahora < fecha_hora_inicio)."""
        return self._esta_publicado_antes_de_inicio(ahora)

    def validar_abierto_para_ventas(self, ahora: datetime) -> None:
        """Verifica que el evento esté publicado y no haya alcanzado su hora de inicio."""
        ahora_utc = _validar_fecha_hora_utc(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )
        if self.estado is not EstadoEvento.publicado:
            raise EventoNoDisponibleParaReservaError()
        if ahora_utc >= self.fecha_hora_inicio:
            raise VentasCerradasEventoError()

    def _esta_publicado_antes_de_inicio(self, ahora: datetime) -> bool:
        ahora_utc = _validar_fecha_hora_utc(
            ahora,
            "La fecha y hora actual debe incluir zona horaria (UTC).",
        )
        return self.estado is EstadoEvento.publicado and ahora_utc < self.fecha_hora_inicio

    def _validar_identificadores_evento(self) -> None:
        id_evento: object = self.id
        if not isinstance(id_evento, UUID):
            raise ValidacionDominioError("El identificador del evento debe ser un UUID válido.")
        id_organizador: object = self.organizador_id
        if not isinstance(id_organizador, UUID):
            raise ValidacionDominioError("El identificador del organizador debe ser un UUID válido.")

    def _validar_localidades_iniciales(self, localidades: list[Localidad]) -> list[Localidad]:
        coleccion: object = localidades
        if not isinstance(coleccion, list | tuple):
            raise ValidacionDominioError("Las localidades del evento deben ser una lista válida.")

        validadas: list[Localidad] = []
        nombres_vistos: set[str] = set()
        ids_vistos: set[UUID] = set()

        for localidad in localidades:
            self._validar_localidad_para_evento(localidad)
            if localidad.id in ids_vistos:
                raise ConflictoDominioError(
                    "No se permiten identificadores de localidad repetidos en el mismo evento."
                )
            clave_nombre = _normalizar_nombre_localidad(localidad.nombre)
            if clave_nombre in nombres_vistos:
                raise NombreLocalidadDuplicadoError(
                    "No se permiten nombres de localidad repetidos en el mismo evento."
                )
            ids_vistos.add(localidad.id)
            nombres_vistos.add(clave_nombre)
            validadas.append(localidad)

        return validadas

    def _verificar_editable_en_borrador(self) -> None:
        estado_actual: object = self.estado
        if not isinstance(estado_actual, EstadoEvento):
            raise EventoNoEditableError("Solo se pueden editar eventos en estado 'borrador'.")
        if estado_actual is EstadoEvento.borrador:
            return
        if estado_actual is EstadoEvento.publicado:
            raise EventoNoEditableError(
                "Un evento en estado 'publicado' no puede editarse y sus localidades son "
                "inmutables; solo se pueden editar eventos en estado 'borrador'."
            )
        raise EventoNoEditableError(
            "Un evento en estado 'cancelado' no puede editarse; solo se pueden editar "
            "eventos en estado 'borrador'."
        )

    def _verificar_publicable_en_borrador(self) -> None:
        estado_actual: object = self.estado
        if not isinstance(estado_actual, EstadoEvento):
            raise ValidacionDominioError("El estado del evento no es válido.")
        if estado_actual is EstadoEvento.borrador:
            return
        if estado_actual is EstadoEvento.publicado:
            raise EventoNoPublicableError(
                "El evento ya se encuentra publicado y solo pueden publicarse "
                "eventos en estado 'borrador'."
            )
        raise EventoNoPublicableError(
            "Un evento en estado 'cancelado' no puede publicarse; solo pueden "
            "publicarse eventos en estado 'borrador'."
        )

    def _verificar_cancelable(self) -> None:
        estado_actual: object = self.estado
        if not isinstance(estado_actual, EstadoEvento):
            raise ValidacionDominioError("El estado del evento no es válido.")
        if estado_actual is EstadoEvento.cancelado:
            raise EventoYaCanceladoError(
                "El evento ya se encuentra en estado 'cancelado' y no puede cancelarse nuevamente."
            )

    def _validar_localidad_para_evento(self, localidad: Localidad) -> None:
        candidata: object = localidad
        if not isinstance(candidata, Localidad):
            raise ValidacionDominioError("La localidad proporcionada no es válida.")
        localidad.validar_invariantes()
        if localidad.evento_id != self.id:
            raise ValidacionDominioError(
                "La localidad no corresponde al identificador de este evento."
            )

    def _buscar_indice_localidad(self, localidad_id: UUID) -> int:
        identificador: object = localidad_id
        if not isinstance(identificador, UUID):
            raise ValidacionDominioError("El identificador de la localidad debe ser un UUID válido.")
        for indice, existente in enumerate(self.localidades):
            if existente.id == localidad_id:
                return indice
        raise LocalidadNoEncontradaError("La localidad solicitada no existe en el evento.")

    def _asegurar_nombre_localidad_unico(
        self,
        nombre: str,
        ignorar_id: UUID | None = None,
    ) -> None:
        clave_nueva = _normalizar_nombre_localidad(nombre)
        for existente in self.localidades:
            if ignorar_id is not None and existente.id == ignorar_id:
                continue
            if _normalizar_nombre_localidad(existente.nombre) == clave_nueva:
                raise NombreLocalidadDuplicadoError(
                    "Ya existe una localidad con ese nombre en el evento."
                )
