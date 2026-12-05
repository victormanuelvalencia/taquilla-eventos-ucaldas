"""Implementación del caso de uso CU-04: Crear reserva temporal de boletas."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from ..domain import (
    MAX_BOLETAS_COMPRADOR_EVENTO,
    MAX_BOLETAS_POR_RESERVA,
    MIN_BOLETAS_POR_RESERVA,
    CantidadReservaInvalidaError,
    Comprador,
    CupoInsuficienteError,
    EstadoEvento,
    Evento,
    EventoNoDisponibleParaReservaError,
    LimiteBoletasCompradorError,
    Localidad,
    LocalidadNoPerteneceAEventoError,
    Reserva,
    ValidacionDominioError,
    VentasCerradasEventoError,
)
from ..ports.in_ import (
    ConsultarDescuentoSIAComando,
    ConsultarDescuentoSIAPort,
    CrearReservaComando,
    ReservaCreada,
    ResultadoDescuentoSIA,
)
from ..ports.out import (
    GestorTransacciones,
    Reloj,
    RepositorioBoletas,
    RepositorioEventos,
    RepositorioReservas,
)

if TYPE_CHECKING:
    from ..ports.in_ import CrearReservaPort


def _validar_fecha_hora_utc(instante: datetime, mensaje_error: str) -> datetime:
    if (
        not isinstance(instante, datetime)
        or instante.tzinfo is None
        or instante.utcoffset() is None
    ):
        raise ValidacionDominioError(mensaje_error)
    return instante.astimezone(timezone.utc)


def _validar_uuid(valor: UUID, nombre_campo: str) -> UUID:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(f"El identificador de {nombre_campo} debe ser un UUID válido.")
    return valor


def _validar_cantidad_solicitada(cantidad: int) -> int:
    if (
        isinstance(cantidad, bool)
        or not isinstance(cantidad, int)
        or cantidad < MIN_BOLETAS_POR_RESERVA
        or cantidad > MAX_BOLETAS_POR_RESERVA
    ):
        raise CantidadReservaInvalidaError()
    return cantidad


class CrearReserva:
    """Caso de uso para crear reservas temporales de boletas por 10 minutos sin contraseña."""

    def __init__(
        self,
        gestor_transacciones: GestorTransacciones,
        repositorio_eventos: RepositorioEventos,
        repositorio_reservas: RepositorioReservas,
        repositorio_boletas: RepositorioBoletas,
        reloj: Reloj,
        consultar_descuento_sia: ConsultarDescuentoSIAPort,
    ) -> None:
        self._gestor_transacciones = gestor_transacciones
        self._repositorio_eventos = repositorio_eventos
        self._repositorio_reservas = repositorio_reservas
        self._repositorio_boletas = repositorio_boletas
        self._reloj = reloj
        self._consultar_descuento_sia = consultar_descuento_sia

    def crear_reserva(self, comando: CrearReservaComando) -> ReservaCreada:
        """Valida comprador y cantidad y crea atómicamente la reserva dentro de una transacción ACID."""
        comprador, cantidad = self._validar_entrada(comando)
        ahora_utc = self._obtener_ahora_utc()

        def _ejecutar_en_transaccion() -> ReservaCreada:
            self._gestor_transacciones.bloquear_comprador_evento(
                comando.evento_id,
                comprador.documento,
            )
            self._asegurar_comprador_consistente(comprador)

            evento, localidad = self._obtener_evento_y_localidad_habilitados(
                evento_id=comando.evento_id,
                localidad_id=comando.localidad_id,
                ahora_utc=ahora_utc,
            )
            self._verificar_cupo_localidad(localidad, cantidad, ahora_utc)
            self._verificar_tope_comprador_evento(evento.id, comprador.documento, cantidad, ahora_utc)

            resultado_descuento = self._calcular_tarifa_con_descuento_sia(
                evento_id=evento.id,
                documento=comprador.documento,
                localidad=localidad,
                cantidad=cantidad,
                ahora_utc=ahora_utc,
            )
            reserva = Reserva.crear_nueva(
                id=uuid4(),
                evento_id=evento.id,
                localidad_id=localidad.id,
                comprador_documento=comprador.documento,
                cantidad=cantidad,
                monto_total_cop=resultado_descuento.monto_total_cop,
                creada_en=ahora_utc,
                aplico_descuento_sia=resultado_descuento.aplico_descuento_sia,
                porcentaje_descuento_sia=resultado_descuento.porcentaje_descuento_sia,
            )
            self._repositorio_reservas.guardar_reserva(reserva)
            return self._construir_respuesta(
                reserva=reserva,
                evento=evento,
                localidad=localidad,
                advertencia_sia=resultado_descuento.advertencia_sia,
            )

        return self._gestor_transacciones.ejecutar_en_transaccion(_ejecutar_en_transaccion)

    def _validar_entrada(self, comando: CrearReservaComando) -> tuple[Comprador, int]:
        entrada: object = comando
        if not isinstance(entrada, CrearReservaComando):
            raise ValidacionDominioError("El comando para crear la reserva no es válido.")

        _validar_uuid(comando.evento_id, "el evento")
        _validar_uuid(comando.localidad_id, "la localidad")

        comprador = Comprador(
            documento=comando.documento,
            correo=comando.correo,
            celular=comando.celular,
        )
        cantidad = _validar_cantidad_solicitada(comando.cantidad)
        return comprador, cantidad

    def _obtener_ahora_utc(self) -> datetime:
        return _validar_fecha_hora_utc(
            self._reloj.ahora(),
            "La fecha y hora provista por el reloj debe incluir zona horaria (UTC).",
        )

    def _asegurar_comprador_consistente(self, comprador: Comprador) -> None:
        comprador_registrado = self._repositorio_reservas.obtener_comprador_para_actualizacion(
            comprador.documento
        )
        if comprador_registrado is None:
            comprador_registrado = self._repositorio_reservas.registrar_comprador(comprador)
        comprador.verificar_consistencia_contacto(comprador_registrado)

    def _obtener_evento_y_localidad_habilitados(
        self,
        *,
        evento_id: UUID,
        localidad_id: UUID,
        ahora_utc: datetime,
    ) -> tuple[Evento, Localidad]:
        resultado = self._repositorio_eventos.obtener_evento_con_localidad_bloqueada(
            evento_id,
            localidad_id,
        )
        if resultado is None:
            raise EventoNoDisponibleParaReservaError()

        evento, localidad = resultado
        if evento.estado is not EstadoEvento.publicado:
            raise EventoNoDisponibleParaReservaError()
        if not evento.esta_abierto_para_ventas(ahora_utc):
            raise VentasCerradasEventoError()
        if localidad is None:
            raise LocalidadNoPerteneceAEventoError()
        return evento, localidad

    def _verificar_cupo_localidad(
        self,
        localidad: Localidad,
        cantidad: int,
        ahora_utc: datetime,
    ) -> None:
        boletas_emitidas = self._repositorio_boletas.contar_boletas_emitidas_localidad(localidad.id)
        reservas_vigentes = self._repositorio_reservas.contar_cupos_vigentes_localidad(
            localidad.id,
            ahora_utc,
        )
        disponibles = localidad.calcular_cupo_disponible(reservas_vigentes, boletas_emitidas)
        if not localidad.tiene_cupo(cantidad, boletas_emitidas + reservas_vigentes):
            if disponibles == 0:
                raise CupoInsuficienteError(
                    "La localidad seleccionada no tiene cupos disponibles."
                )
            raise CupoInsuficienteError(
                f"No hay cupo suficiente en la localidad '{localidad.nombre}'."
            )

    def _verificar_tope_comprador_evento(
        self,
        evento_id: UUID,
        documento: str,
        cantidad: int,
        ahora_utc: datetime,
    ) -> None:
        boletas_pagadas = self._repositorio_boletas.contar_boletas_comprador_evento(
            evento_id,
            documento,
        )
        reservas_vigentes = self._repositorio_reservas.contar_cupos_vigentes_comprador_evento(
            evento_id,
            documento,
            ahora_utc,
        )
        if (
            isinstance(boletas_pagadas, bool)
            or not isinstance(boletas_pagadas, int)
            or boletas_pagadas < 0
            or isinstance(reservas_vigentes, bool)
            or not isinstance(reservas_vigentes, int)
            or reservas_vigentes < 0
        ):
            raise ValidacionDominioError(
                "Los conteos de boletas y reservas del comprador no pueden ser negativos."
            )
        if boletas_pagadas + reservas_vigentes + cantidad > MAX_BOLETAS_COMPRADOR_EVENTO:
            raise LimiteBoletasCompradorError()

    def _beneficio_sia_esta_ocupado(
        self,
        *,
        evento_id: UUID,
        documento: str,
        ahora_utc: datetime,
    ) -> bool:
        if self._repositorio_reservas.existe_reserva_con_descuento_sia_activa_o_confirmada(
            evento_id,
            documento,
            ahora_utc,
        ):
            return True
        return self._repositorio_boletas.existe_boleta_con_descuento_sia(evento_id, documento)

    def _calcular_tarifa_con_descuento_sia(
        self,
        *,
        evento_id: UUID,
        documento: str,
        localidad: Localidad,
        cantidad: int,
        ahora_utc: datetime,
    ) -> ResultadoDescuentoSIA:
        beneficio_ya_ocupado = self._beneficio_sia_esta_ocupado(
            evento_id=evento_id,
            documento=documento,
            ahora_utc=ahora_utc,
        )
        return self._consultar_descuento_sia.consultar_descuento(
            ConsultarDescuentoSIAComando(
                documento=documento,
                precio_cop=localidad.precio_cop,
                cantidad=cantidad,
                beneficio_ya_ocupado_en_evento=beneficio_ya_ocupado,
            )
        )

    def _construir_respuesta(
        self,
        *,
        reserva: Reserva,
        evento: Evento,
        localidad: Localidad,
        advertencia_sia: str | None = None,
    ) -> ReservaCreada:
        return ReservaCreada(
            id=reserva.id,
            evento_id=evento.id,
            evento_nombre=evento.nombre,
            localidad_id=localidad.id,
            localidad_nombre=localidad.nombre,
            comprador_documento=reserva.comprador_documento,
            cantidad=reserva.cantidad,
            monto_total_cop=reserva.monto_total_cop,
            aplico_descuento_sia=reserva.aplico_descuento_sia,
            porcentaje_descuento_sia=reserva.porcentaje_descuento_sia,
            estado=reserva.estado,
            creada_en=reserva.creada_en,
            expira_en=reserva.expira_en,
            advertencia_sia=advertencia_sia,
        )


if TYPE_CHECKING:

    def _verificar_puerto(caso_uso: CrearReserva) -> CrearReservaPort:
        return caso_uso
