"""Implementación del caso de uso CU-08: Emitir y entregar boletas con código QR."""

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING, Final
from uuid import UUID, uuid4

from ..domain import (
    Boleta,
    CodigoQR,
    ColisionCodigoBoletaError,
    Comprador,
    Evento,
    EventoNoEncontradoError,
    Localidad,
    LocalidadNoPerteneceAEventoError,
    Pago,
    ReintentosCodigoBoletaAgotadosError,
    Reserva,
    ValidacionDominioError,
)
from ..ports.in_ import BoletaEmitida, EmisionBoletasParcialError
from ..ports.out import (
    GeneradorCodigoSeguro,
    GeneradorQR,
    GestorTransacciones,
    Reloj,
    RepositorioBoletasEmision,
    RepositorioEventos,
    ServicioMensajeria,
    ServicioMensajeriaError,
)

if TYPE_CHECKING:
    from ..ports.in_ import EmitirYEntregarBoletasPort

DEFAULT_MAX_REINTENTOS_CODIGO: Final[int] = 5
_CERO_COP: Final[Decimal] = Decimal("0")
_ADVERTENCIA_MENSAJERIA_DEFECTO: Final[str] = (
    "Las boletas con código QR fueron emitidas y persistidas correctamente, pero falló "
    "temporalmente su envío por el servicio de mensajería."
)


@dataclass(frozen=True)
class _AsignacionPrecioBoleta:
    """Precio individual y marca de descuento SIA calculados para una boleta a emitir."""

    precio_pagado_cop: Decimal
    tiene_descuento_sia: bool


def _validar_fecha_hora_utc(instante: datetime, mensaje_error: str) -> datetime:
    if (
        not isinstance(instante, datetime)
        or instante.tzinfo is None
        or instante.utcoffset() is None
    ):
        raise ValidacionDominioError(mensaje_error)
    return instante.astimezone(timezone.utc)


def _validar_max_reintentos(valor: int) -> int:
    candidato: object = valor
    if isinstance(candidato, bool) or not isinstance(candidato, int) or candidato < 1:
        raise ValidacionDominioError(
            "El número máximo de reintentos de código único debe ser un entero mayor o igual a 1."
        )
    return candidato


def _construir_contenido_qr(*, codigo: str, evento: Evento, localidad: Localidad) -> str:
    """Construye la carga verificable del QR con código de boleta, evento y localidad (ADR-006)."""
    return json.dumps(
        {
            "codigo": codigo,
            "evento_id": str(evento.id),
            "evento": evento.nombre,
            "localidad_id": str(localidad.id),
            "localidad": localidad.nombre,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def _mapear_a_boleta_emitida(boleta: Boleta) -> BoletaEmitida:
    """Proyecta una entidad Boleta del dominio hacia el DTO público BoletaEmitida."""
    return BoletaEmitida(
        id=boleta.id,
        codigo=boleta.codigo,
        evento_id=boleta.evento_id,
        localidad_id=boleta.localidad_id,
        reserva_id=boleta.reserva_id,
        pago_id=boleta.pago_id,
        comprador_documento=boleta.comprador_documento,
        precio_pagado_cop=boleta.precio_pagado_cop,
        tiene_descuento_sia=boleta.tiene_descuento_sia,
        codigo_qr_contenido=boleta.codigo_qr.contenido,
        codigo_qr_imagen_base64=boleta.codigo_qr.imagen_base64,
        codigo_qr_formato=boleta.codigo_qr.formato,
        emitida_en=boleta.emitida_en,
    )


class EmitirYEntregarBoletas:
    """Caso de uso sumidero post-commit para emitir boletas con código QR y entregarlas (CU-08)."""

    def __init__(
        self,
        repositorio_eventos: RepositorioEventos,
        repositorio_boletas: RepositorioBoletasEmision,
        generador_codigo_seguro: GeneradorCodigoSeguro,
        generador_qr: GeneradorQR,
        servicio_mensajeria: ServicioMensajeria,
        reloj: Reloj,
        max_reintentos_codigo: int = DEFAULT_MAX_REINTENTOS_CODIGO,
        gestor_transacciones: GestorTransacciones | None = None,
    ) -> None:
        self._repositorio_eventos = repositorio_eventos
        self._repositorio_boletas = repositorio_boletas
        self._generador_codigo_seguro = generador_codigo_seguro
        self._generador_qr = generador_qr
        self._servicio_mensajeria = servicio_mensajeria
        self._reloj = reloj
        self._max_reintentos_codigo = _validar_max_reintentos(max_reintentos_codigo)
        self._gestor_transacciones = gestor_transacciones

    def emitir_y_entregar(
        self,
        reserva: Reserva,
        pago: Pago | None,
        comprador: Comprador,
    ) -> list[BoletaEmitida]:
        """Emite boletas individuales con código CSPRNG y QR, las persiste y las envía al comprador."""
        self._validar_precondiciones(reserva=reserva, pago=pago, comprador=comprador)

        def _emitir_en_transaccion() -> tuple[list[Boleta], Evento | None, Localidad | None, bool]:
            if self._gestor_transacciones is not None:
                self._gestor_transacciones.bloquear_reserva(reserva.id)

            boletas_existentes = list(self._repositorio_boletas.listar_boletas_reserva(reserva.id))
            if len(boletas_existentes) >= reserva.cantidad:
                return boletas_existentes, None, None, False

            evento, localidad = self._cargar_evento_y_localidad(reserva)
            emitida_en = self._obtener_ahora_utc()
            asignaciones = self._calcular_asignaciones_pendientes(
                reserva=reserva,
                localidad=localidad,
                boletas_existentes=boletas_existentes,
            )
            pago_id = None if reserva.es_gratuita() else (pago.id if pago is not None else None)

            boletas_nuevas: list[Boleta] = []
            for asignacion in asignaciones:
                boleta = self._generar_y_persistir_boleta(
                    reserva=reserva,
                    evento=evento,
                    localidad=localidad,
                    pago_id=pago_id,
                    asignacion=asignacion,
                    emitida_en=emitida_en,
                )
                boletas_nuevas.append(boleta)

            return [*boletas_existentes, *boletas_nuevas], evento, localidad, True

        if self._gestor_transacciones is not None:
            boletas_completas, evento, localidad, hubo_emision = (
                self._gestor_transacciones.ejecutar_en_transaccion(_emitir_en_transaccion)
            )
        else:
            boletas_completas, evento, localidad, hubo_emision = _emitir_en_transaccion()

        boletas_emitidas = [_mapear_a_boleta_emitida(boleta) for boleta in boletas_completas]
        if hubo_emision and evento is not None and localidad is not None:
            self._entregar_por_mensajeria(
                comprador=comprador,
                evento=evento,
                localidad=localidad,
                boletas=boletas_completas,
                boletas_emitidas=boletas_emitidas,
            )
        return boletas_emitidas

    def _validar_precondiciones(
        self,
        *,
        reserva: Reserva,
        pago: Pago | None,
        comprador: Comprador,
    ) -> None:
        Boleta.validar_precondiciones_emision(reserva, pago)
        comprador_candidato: object = comprador
        if not isinstance(comprador_candidato, Comprador):
            raise ValidacionDominioError("El comprador proporcionado para emisión no es válido.")
        if comprador.documento != reserva.comprador_documento:
            raise ValidacionDominioError(
                "El comprador proporcionado no corresponde al documento titular de la reserva."
            )

    def _cargar_evento_y_localidad(self, reserva: Reserva) -> tuple[Evento, Localidad]:
        evento = self._repositorio_eventos.obtener_evento(reserva.evento_id)
        if evento is None:
            raise EventoNoEncontradoError("El evento asociado a la reserva no existe.")
        localidad = next(
            (loc for loc in evento.localidades if loc.id == reserva.localidad_id),
            None,
        )
        if localidad is None:
            raise LocalidadNoPerteneceAEventoError()
        return evento, localidad

    def _obtener_ahora_utc(self) -> datetime:
        return _validar_fecha_hora_utc(
            self._reloj.ahora(),
            "La fecha y hora provista por el reloj debe incluir zona horaria (UTC).",
        )

    def _calcular_asignaciones_pendientes(
        self,
        *,
        reserva: Reserva,
        localidad: Localidad,
        boletas_existentes: list[Boleta],
    ) -> list[_AsignacionPrecioBoleta]:
        plan_completo = self._calcular_plan_precios_boletas(reserva=reserva, localidad=localidad)
        if not boletas_existentes:
            return plan_completo

        faltantes = reserva.cantidad - len(boletas_existentes)
        if not reserva.aplico_descuento_sia:
            return plan_completo[:faltantes]

        descuento_ya_emitido = any(boleta.tiene_descuento_sia for boleta in boletas_existentes)
        if descuento_ya_emitido:
            return [
                _AsignacionPrecioBoleta(
                    precio_pagado_cop=localidad.precio_cop,
                    tiene_descuento_sia=False,
                )
                for _ in range(faltantes)
            ]
        return plan_completo[:faltantes]

    def _calcular_plan_precios_boletas(
        self,
        *,
        reserva: Reserva,
        localidad: Localidad,
    ) -> list[_AsignacionPrecioBoleta]:
        if reserva.es_gratuita():
            return [
                _AsignacionPrecioBoleta(
                    precio_pagado_cop=_CERO_COP,
                    tiene_descuento_sia=False,
                )
                for _ in range(reserva.cantidad)
            ]

        precio_base = localidad.precio_cop
        if not reserva.aplico_descuento_sia:
            total_esperado = precio_base * reserva.cantidad
            if total_esperado != reserva.monto_total_cop:
                raise ValidacionDominioError(
                    "El monto total de la reserva no coincide con el precio de la localidad "
                    "para emitir las boletas."
                )
            return [
                _AsignacionPrecioBoleta(
                    precio_pagado_cop=precio_base,
                    tiene_descuento_sia=False,
                )
                for _ in range(reserva.cantidad)
            ]

        precio_con_descuento = reserva.monto_total_cop - (precio_base * (reserva.cantidad - 1))
        if precio_con_descuento <= _CERO_COP or precio_con_descuento >= precio_base:
            raise ValidacionDominioError(
                "El monto total de la reserva con descuento SIA no es consistente con el precio "
                "base de la localidad."
            )

        asignaciones = [
            _AsignacionPrecioBoleta(
                precio_pagado_cop=precio_con_descuento,
                tiene_descuento_sia=True,
            )
        ]
        asignaciones.extend(
            _AsignacionPrecioBoleta(
                precio_pagado_cop=precio_base,
                tiene_descuento_sia=False,
            )
            for _ in range(reserva.cantidad - 1)
        )
        return asignaciones

    def _generar_y_persistir_boleta(
        self,
        *,
        reserva: Reserva,
        evento: Evento,
        localidad: Localidad,
        pago_id: UUID | None,
        asignacion: _AsignacionPrecioBoleta,
        emitida_en: datetime,
    ) -> Boleta:
        for _ in range(self._max_reintentos_codigo):
            codigo = self._generador_codigo_seguro.generar_codigo()
            contenido_qr = _construir_contenido_qr(
                codigo=codigo,
                evento=evento,
                localidad=localidad,
            )
            codigo_qr = self._generar_qr_valido(contenido_qr)
            boleta = Boleta(
                id=uuid4(),
                codigo=codigo,
                evento_id=reserva.evento_id,
                localidad_id=reserva.localidad_id,
                reserva_id=reserva.id,
                pago_id=pago_id,
                comprador_documento=reserva.comprador_documento,
                precio_pagado_cop=asignacion.precio_pagado_cop,
                tiene_descuento_sia=asignacion.tiene_descuento_sia,
                codigo_qr=codigo_qr,
                emitida_en=emitida_en,
            )
            try:
                self._repositorio_boletas.guardar_boleta(boleta)
                return boleta
            except ColisionCodigoBoletaError:
                continue

        raise ReintentosCodigoBoletaAgotadosError()

    def _generar_qr_valido(self, contenido_qr: str) -> CodigoQR:
        codigo_qr_candidato: object = self._generador_qr.generar_imagen(contenido_qr)
        if not isinstance(codigo_qr_candidato, CodigoQR):
            raise ValidacionDominioError(
                "El generador de código QR no devolvió un objeto de valor CodigoQR válido."
            )
        return codigo_qr_candidato

    def _entregar_por_mensajeria(
        self,
        *,
        comprador: Comprador,
        evento: Evento,
        localidad: Localidad,
        boletas: list[Boleta],
        boletas_emitidas: list[BoletaEmitida],
    ) -> None:
        try:
            self._servicio_mensajeria.enviar_boletas(comprador, evento, localidad, boletas)
        except ServicioMensajeriaError as exc:
            detalle = str(exc).strip() or _ADVERTENCIA_MENSAJERIA_DEFECTO
            raise EmisionBoletasParcialError(
                mensaje=detalle,
                boletas_emitidas=boletas_emitidas,
            ) from exc


if TYPE_CHECKING:

    def _verificar_puerto(caso_uso: EmitirYEntregarBoletas) -> EmitirYEntregarBoletasPort:
        return caso_uso


__all__ = [
    "DEFAULT_MAX_REINTENTOS_CODIGO",
    "EmitirYEntregarBoletas",
]
