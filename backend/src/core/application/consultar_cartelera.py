"""Implementación del caso de uso CU-03: Consultar cartelera pública y disponibilidad."""

from datetime import datetime, timezone
from uuid import UUID

from ..domain import Evento, ValidacionDominioError
from ..domain.excepciones import EventoNoDisponibleEnCarteleraError
from ..ports.in_ import EventoCartelera, LocalidadDisponibilidad
from ..ports.out import Reloj, RepositorioBoletas, RepositorioEventos, RepositorioReservas


def _validar_fecha_hora_utc(instante: datetime, mensaje_error: str) -> datetime:
    if (
        not isinstance(instante, datetime)
        or instante.tzinfo is None
        or instante.utcoffset() is None
    ):
        raise ValidacionDominioError(mensaje_error)
    return instante.astimezone(timezone.utc)


def _normalizar_fecha_opcional_utc(instante: datetime | None, mensaje_error: str) -> datetime | None:
    if instante is None:
        return None
    return _validar_fecha_hora_utc(instante, mensaje_error)


def _normalizar_texto_busqueda(texto_busqueda: str | None) -> str | None:
    if texto_busqueda is None:
        return None
    if not isinstance(texto_busqueda, str):
        raise ValidacionDominioError("El texto de búsqueda debe ser una cadena de texto válida.")
    texto_limpio = texto_busqueda.strip()
    return texto_limpio if texto_limpio else None


class ConsultarCartelera:
    """Caso de uso público para listar la cartelera vigente y consultar disponibilidad."""

    def __init__(
        self,
        repositorio_eventos: RepositorioEventos,
        repositorio_reservas: RepositorioReservas,
        repositorio_boletas: RepositorioBoletas,
        reloj: Reloj,
    ) -> None:
        self._repositorio_eventos = repositorio_eventos
        self._repositorio_reservas = repositorio_reservas
        self._repositorio_boletas = repositorio_boletas
        self._reloj = reloj

    def listar_cartelera(
        self,
        texto_busqueda: str | None = None,
        fecha_inicio_utc: datetime | None = None,
        fecha_fin_utc: datetime | None = None,
    ) -> list[EventoCartelera]:
        """Lista eventos publicados no iniciados ordenados cronológicamente con cupos disponibles."""
        filtro_texto = _normalizar_texto_busqueda(texto_busqueda)
        inicio_utc = _normalizar_fecha_opcional_utc(
            fecha_inicio_utc,
            "La fecha inicial del filtro debe incluir zona horaria (UTC).",
        )
        fin_utc = _normalizar_fecha_opcional_utc(
            fecha_fin_utc,
            "La fecha final del filtro debe incluir zona horaria (UTC).",
        )
        if inicio_utc is not None and fin_utc is not None and inicio_utc > fin_utc:
            raise ValidacionDominioError(
                "La fecha inicial del filtro no puede ser posterior a la fecha final."
            )

        ahora_utc = self._obtener_ahora_utc()
        eventos = self._repositorio_eventos.listar_eventos_en_cartelera(
            ahora=ahora_utc,
            texto_busqueda=filtro_texto,
            fecha_inicio_utc=inicio_utc,
            fecha_fin_utc=fin_utc,
        )
        eventos_visibles = self._filtrar_y_ordenar_eventos(
            eventos=eventos,
            ahora_utc=ahora_utc,
            filtro_texto=filtro_texto,
            inicio_utc=inicio_utc,
            fin_utc=fin_utc,
        )
        if not eventos_visibles:
            return []

        return self._proyectar_eventos_con_disponibilidad(eventos_visibles, ahora_utc)

    def consultar_evento(self, evento_id: UUID) -> EventoCartelera:
        """Consulta el detalle público y disponibilidad de un evento vigente en cartelera."""
        if not isinstance(evento_id, UUID):
            raise ValidacionDominioError("El identificador del evento debe ser un UUID válido.")

        ahora_utc = self._obtener_ahora_utc()
        evento = self._repositorio_eventos.obtener_evento(evento_id)
        if evento is None or not evento.esta_en_cartelera(ahora_utc):
            raise EventoNoDisponibleEnCarteleraError()

        return self._proyectar_eventos_con_disponibilidad([evento], ahora_utc)[0]

    def _obtener_ahora_utc(self) -> datetime:
        return _validar_fecha_hora_utc(
            self._reloj.ahora(),
            "La fecha y hora provista por el reloj debe incluir zona horaria (UTC).",
        )

    def _filtrar_y_ordenar_eventos(
        self,
        eventos: list[Evento],
        ahora_utc: datetime,
        filtro_texto: str | None,
        inicio_utc: datetime | None,
        fin_utc: datetime | None,
    ) -> list[Evento]:
        texto_lower = filtro_texto.casefold() if filtro_texto is not None else None
        visibles = [
            evento
            for evento in eventos
            if evento.esta_en_cartelera(ahora_utc)
            and (texto_lower is None or texto_lower in evento.nombre.casefold())
            and (inicio_utc is None or evento.fecha_hora_inicio >= inicio_utc)
            and (fin_utc is None or evento.fecha_hora_inicio < fin_utc)
        ]
        visibles.sort(key=lambda evento: (evento.fecha_hora_inicio, evento.nombre.casefold(), str(evento.id)))
        return visibles

    def _proyectar_eventos_con_disponibilidad(
        self,
        eventos: list[Evento],
        ahora_utc: datetime,
    ) -> list[EventoCartelera]:
        evento_ids = [evento.id for evento in eventos]
        cupos_reservados = self._repositorio_reservas.contar_cupos_vigentes_por_localidad(
            evento_ids,
            ahora_utc,
        )
        boletas_emitidas = self._repositorio_boletas.contar_boletas_emitidas_por_localidad(evento_ids)
        return [
            self._construir_evento_cartelera(evento, cupos_reservados, boletas_emitidas)
            for evento in eventos
        ]

    def _construir_evento_cartelera(
        self,
        evento: Evento,
        cupos_reservados: dict[UUID, int],
        boletas_emitidas: dict[UUID, int],
    ) -> EventoCartelera:
        localidades = [
            LocalidadDisponibilidad(
                id=localidad.id,
                nombre=localidad.nombre,
                precio_cop=localidad.precio_cop,
                cupo_disponible=localidad.calcular_cupo_disponible(
                    cupos_reservados.get(localidad.id, 0),
                    boletas_emitidas.get(localidad.id, 0),
                ),
            )
            for localidad in evento.localidades
        ]
        return EventoCartelera(
            id=evento.id,
            nombre=evento.nombre,
            fecha_hora_inicio=evento.fecha_hora_inicio,
            lugar=evento.lugar,
            localidades=localidades,
        )
