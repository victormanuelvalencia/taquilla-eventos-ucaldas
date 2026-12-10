"""Implementación del caso de uso CU-06: Procesar y reintentar pago de reserva."""

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Final
from uuid import UUID, uuid4

from ..domain import (
    Comprador,
    ErrorDominio,
    EstadoEvento,
    EstadoPago,
    EstadoReserva,
    Evento,
    EventoCanceladoError,
    EventoNoEncontradoError,
    Pago,
    PagoPendienteEnCursoError,
    PagoReembolsadoError,
    PagoYaAprobadoError,
    PasarelaPagoError,
    Reserva,
    ReservaNoEncontradaError,
    ReservaYaConfirmadaError,
    ValidacionDominioError,
)
from ..ports.in_ import (
    BoletaEmitida,
    EmisionBoletasParcialError,
    EmitirYEntregarBoletasPort,
    ProcesarPagoComando,
    ResultadoProcesoPago,
)
from ..ports.out import (
    GestorTransacciones,
    PasarelaPago,
    RegistroPasarelasPago,
    Reloj,
    RepositorioEventos,
    RepositorioPagos,
    RepositorioReservasPago,
    ResultadoPago,
    SolicitudCobro,
)

if TYPE_CHECKING:
    from ..ports.in_ import ProcesarPagoPort

_ESTADOS_RESPUESTA_PASARELA: Final[frozenset[EstadoPago]] = frozenset(
    {
        EstadoPago.aprobado,
        EstadoPago.rechazado,
        EstadoPago.pendiente,
    }
)

_ADVERTENCIA_EMISION_GENERICA: Final[str] = (
    "La compra fue confirmada, pero ocurrió un inconveniente al emitir o entregar las boletas."
)


@dataclass(frozen=True)
class _ResultadoTransaccionPago:
    """Resultado interno de la fase transaccional ACID antes de la emisión post-commit."""

    resultado: ResultadoProcesoPago
    debe_emitir_boletas: bool = False
    reserva: Reserva | None = None
    pago: Pago | None = None
    comprador: Comprador | None = None


def _validar_uuid(valor: UUID, nombre_campo: str) -> UUID:
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(f"El identificador de {nombre_campo} debe ser un UUID válido.")
    return valor


def _validar_fecha_hora_utc(instante: datetime, mensaje_error: str) -> datetime:
    if (
        not isinstance(instante, datetime)
        or instante.tzinfo is None
        or instante.utcoffset() is None
    ):
        raise ValidacionDominioError(mensaje_error)
    return instante.astimezone(timezone.utc)


class ProcesarPago:
    """Caso de uso para procesar pagos, confirmar reservas de 0 COP y consultar pagos pendientes."""

    def __init__(
        self,
        gestor_transacciones: GestorTransacciones,
        repositorio_eventos: RepositorioEventos,
        repositorio_reservas: RepositorioReservasPago,
        repositorio_pagos: RepositorioPagos,
        pasarela_pago: PasarelaPago,
        reloj: Reloj,
        emitir_y_entregar_boletas: EmitirYEntregarBoletasPort,
        registro_pasarelas: RegistroPasarelasPago | None = None,
    ) -> None:
        self._gestor_transacciones = gestor_transacciones
        self._repositorio_eventos = repositorio_eventos
        self._repositorio_reservas = repositorio_reservas
        self._repositorio_pagos = repositorio_pagos
        self._pasarela_pago = pasarela_pago
        self._reloj = reloj
        self._emitir_y_entregar_boletas = emitir_y_entregar_boletas
        self._registro_pasarelas = registro_pasarelas

    def procesar_pago(self, comando: ProcesarPagoComando) -> ResultadoProcesoPago:
        """Procesa o reintenta el pago en transacción ACID y emite boletas post-commit si se confirma."""
        reserva_id = self._validar_comando_pago(comando)
        ahora_utc = self._obtener_ahora_utc()

        def _ejecutar_en_transaccion() -> _ResultadoTransaccionPago:
            reserva, comprador, evento, pagos = self._cargar_contexto_bloqueado(reserva_id)
            self._validar_precondiciones_nuevo_cobro(
                reserva=reserva,
                evento=evento,
                pagos=pagos,
                ahora_utc=ahora_utc,
            )
            if reserva.es_gratuita():
                return self._confirmar_reserva_gratuita(reserva=reserva, comprador=comprador)
            return self._procesar_cobro_en_pasarela(
                reserva=reserva,
                comprador=comprador,
                evento=evento,
                ahora_utc=ahora_utc,
            )

        transaccion = self._gestor_transacciones.ejecutar_en_transaccion(_ejecutar_en_transaccion)
        if transaccion.debe_emitir_boletas:
            return self._emitir_boletas_post_commit(transaccion)
        return transaccion.resultado

    def consultar_estado_pago(self, reserva_id: UUID) -> ResultadoProcesoPago:
        """Consulta el estado de un pago pendiente en vigencia y emite boletas post-commit si aprobó."""
        reserva_id_valido = _validar_uuid(reserva_id, "la reserva")
        ahora_utc = self._obtener_ahora_utc()

        def _ejecutar_en_transaccion() -> _ResultadoTransaccionPago:
            reserva, comprador, evento, pagos = self._cargar_contexto_bloqueado(reserva_id_valido)
            pago_aprobado = next((p for p in pagos if p.estado is EstadoPago.aprobado), None)
            if reserva.estado is EstadoReserva.confirmada or pago_aprobado is not None:
                return _ResultadoTransaccionPago(
                    resultado=self._construir_resultado(
                        reserva=reserva,
                        pago=pago_aprobado,
                        mensaje="La reserva ya se encuentra confirmada.",
                    )
                )

            pago_pendiente = self._repositorio_pagos.obtener_pago_pendiente_reserva(reserva.id)
            if pago_pendiente is None:
                ultimo_pago = pagos[-1] if pagos else None
                return _ResultadoTransaccionPago(
                    resultado=self._construir_resultado(
                        reserva=reserva,
                        pago=ultimo_pago,
                        mensaje="La reserva no tiene un pago pendiente por consultar.",
                    )
                )

            if not reserva.puede_iniciar_pago(ahora_utc, evento):
                return _ResultadoTransaccionPago(
                    resultado=self._construir_resultado(
                        reserva=reserva,
                        pago=pago_pendiente,
                        mensaje=(
                            "La reserva venció o el evento ya inició; la compra no puede confirmarse "
                            "por consulta directa y cualquier aprobación posterior se procesará como "
                            "confirmación tardía."
                        ),
                    )
                )

            return self._actualizar_pago_pendiente_desde_pasarela(
                reserva=reserva,
                comprador=comprador,
                pago_pendiente=pago_pendiente,
                ahora_utc=ahora_utc,
            )

        transaccion = self._gestor_transacciones.ejecutar_en_transaccion(_ejecutar_en_transaccion)
        if transaccion.debe_emitir_boletas:
            return self._emitir_boletas_post_commit(transaccion)
        return transaccion.resultado

    def _validar_comando_pago(self, comando: ProcesarPagoComando) -> UUID:
        entrada: object = comando
        if not isinstance(entrada, ProcesarPagoComando):
            raise ValidacionDominioError("El comando para procesar el pago no es válido.")
        return _validar_uuid(comando.reserva_id, "la reserva")

    def _obtener_ahora_utc(self) -> datetime:
        return _validar_fecha_hora_utc(
            self._reloj.ahora(),
            "La fecha y hora provista por el reloj debe incluir zona horaria (UTC).",
        )

    def _cargar_contexto_bloqueado(
        self,
        reserva_id: UUID,
    ) -> tuple[Reserva, Comprador, Evento, list[Pago]]:
        registro = self._repositorio_reservas.obtener_reserva_para_actualizacion(reserva_id)
        if registro is None:
            raise ReservaNoEncontradaError()
        reserva, comprador = registro

        evento = self._repositorio_eventos.obtener_evento(reserva.evento_id)
        if evento is None:
            raise EventoNoEncontradoError("El evento asociado a la reserva no existe.")

        pagos = self._repositorio_pagos.listar_pagos_reserva(reserva.id)
        return reserva, comprador, evento, pagos

    def _validar_precondiciones_nuevo_cobro(
        self,
        *,
        reserva: Reserva,
        evento: Evento,
        pagos: list[Pago],
        ahora_utc: datetime,
    ) -> None:
        if evento.estado is EstadoEvento.cancelado:
            raise EventoCanceladoError()
        if any(pago.estado is EstadoPago.reembolsado for pago in pagos):
            raise PagoReembolsadoError()
        if reserva.estado is EstadoReserva.confirmada:
            raise ReservaYaConfirmadaError()
        if any(pago.estado is EstadoPago.aprobado for pago in pagos):
            raise PagoYaAprobadoError()
        if any(pago.bloquea_reintento() for pago in pagos):
            raise PagoPendienteEnCursoError()

        reserva.validar_para_pago(ahora_utc, evento)

    def _confirmar_reserva_gratuita(
        self,
        *,
        reserva: Reserva,
        comprador: Comprador,
    ) -> _ResultadoTransaccionPago:
        reserva.confirmar()
        self._repositorio_reservas.actualizar_reserva(reserva)
        resultado = self._construir_resultado(
            reserva=reserva,
            pago=None,
            mensaje="Reserva gratuita de 0 COP confirmada sin invocar pasarela de pago.",
        )
        return _ResultadoTransaccionPago(
            resultado=resultado,
            debe_emitir_boletas=True,
            reserva=reserva,
            pago=None,
            comprador=comprador,
        )

    def _procesar_cobro_en_pasarela(
        self,
        *,
        reserva: Reserva,
        comprador: Comprador,
        evento: Evento,
        ahora_utc: datetime,
    ) -> _ResultadoTransaccionPago:
        solicitud = SolicitudCobro(
            reserva_id=reserva.id,
            monto_cop=reserva.monto_total_cop,
            comprador_documento=comprador.documento,
            comprador_correo=comprador.correo,
            descripcion=f"Reserva {reserva.id} - {evento.nombre} ({reserva.cantidad} boleta(s))",
        )
        resultado_pasarela = self._pasarela_pago.iniciar_pago(solicitud)
        estado, proveedor, referencia = self._validar_resultado_pasarela(resultado_pasarela)

        pago = Pago.crear(
            id=uuid4(),
            reserva_id=reserva.id,
            proveedor_pasarela=proveedor,
            referencia_externa=referencia,
            monto_cop=reserva.monto_total_cop,
            estado=estado,
            creado_en=ahora_utc,
        )
        self._repositorio_pagos.guardar_pago(pago)

        if pago.estado is EstadoPago.aprobado:
            reserva.confirmar()
            self._repositorio_reservas.actualizar_reserva(reserva)
            return _ResultadoTransaccionPago(
                resultado=self._construir_resultado(
                    reserva=reserva,
                    pago=pago,
                    mensaje="Pago aprobado y reserva confirmada.",
                ),
                debe_emitir_boletas=True,
                reserva=reserva,
                pago=pago,
                comprador=comprador,
            )

        if pago.estado is EstadoPago.rechazado:
            return _ResultadoTransaccionPago(
                resultado=self._construir_resultado(
                    reserva=reserva,
                    pago=pago,
                    mensaje=(
                        "El pago fue rechazado. La reserva sigue vigente con su plazo original "
                        "y puedes reintentar el pago antes de su expiración."
                    ),
                )
            )

        return _ResultadoTransaccionPago(
            resultado=self._construir_resultado(
                reserva=reserva,
                pago=pago,
                mensaje=(
                    "El pago quedó pendiente de confirmación. El plazo de vigencia sigue corriendo "
                    "y no puedes iniciar nuevos intentos mientras permanezca pendiente."
                ),
            )
        )

    def _actualizar_pago_pendiente_desde_pasarela(
        self,
        *,
        reserva: Reserva,
        comprador: Comprador,
        pago_pendiente: Pago,
        ahora_utc: datetime,
    ) -> _ResultadoTransaccionPago:
        pasarela_consulta = (
            self._registro_pasarelas.obtener_pasarela(pago_pendiente.proveedor_pasarela)
            if self._registro_pasarelas is not None
            else self._pasarela_pago
        )
        resultado_pasarela = pasarela_consulta.consultar_estado(pago_pendiente.referencia_externa)
        estado, _, _ = self._validar_resultado_pasarela(resultado_pasarela)

        if estado is EstadoPago.pendiente:
            return _ResultadoTransaccionPago(
                resultado=self._construir_resultado(
                    reserva=reserva,
                    pago=pago_pendiente,
                    mensaje=(
                        "El pago continúa pendiente de confirmación y los reintentos permanecen "
                        "bloqueados mientras conserve este estado."
                    ),
                )
            )

        if estado is EstadoPago.rechazado:
            pago_pendiente.rechazar(ahora_utc)
            self._repositorio_pagos.actualizar_pago(pago_pendiente)
            return _ResultadoTransaccionPago(
                resultado=self._construir_resultado(
                    reserva=reserva,
                    pago=pago_pendiente,
                    mensaje=(
                        "El pago pasó a estado rechazado. La reserva sigue vigente y ya puedes "
                        "reintentar el pago dentro del tiempo restante."
                    ),
                )
            )

        pago_pendiente.aprobar(ahora_utc)
        reserva.confirmar()
        self._repositorio_pagos.actualizar_pago(pago_pendiente)
        self._repositorio_reservas.actualizar_reserva(reserva)
        return _ResultadoTransaccionPago(
            resultado=self._construir_resultado(
                reserva=reserva,
                pago=pago_pendiente,
                mensaje="El pago fue confirmado como aprobado y la reserva quedó confirmada.",
            ),
            debe_emitir_boletas=True,
            reserva=reserva,
            pago=pago_pendiente,
            comprador=comprador,
        )

    def _validar_resultado_pasarela(self, resultado: ResultadoPago) -> tuple[EstadoPago, str, str]:
        candidato: object = resultado
        if not isinstance(candidato, ResultadoPago):
            raise PasarelaPagoError("La pasarela de pago devolvió una respuesta inválida.")

        estado: object = resultado.estado
        if not isinstance(estado, EstadoPago) or estado not in _ESTADOS_RESPUESTA_PASARELA:
            raise PasarelaPagoError(
                "La pasarela de pago devolvió un estado de transacción no reconocido."
            )

        proveedor_raw: object = resultado.proveedor_pasarela
        referencia_raw: object = resultado.referencia_externa
        if (
            not isinstance(proveedor_raw, str)
            or not proveedor_raw.strip()
            or not isinstance(referencia_raw, str)
            or not referencia_raw.strip()
        ):
            raise PasarelaPagoError(
                "La pasarela de pago devolvió una respuesta incompleta sin proveedor o referencia."
            )
        return estado, proveedor_raw.strip(), referencia_raw.strip()

    def _emitir_boletas_post_commit(
        self,
        transaccion: _ResultadoTransaccionPago,
    ) -> ResultadoProcesoPago:
        if transaccion.reserva is None or transaccion.comprador is None:
            return transaccion.resultado

        try:
            boletas = self._emitir_y_entregar_boletas.emitir_y_entregar(
                transaccion.reserva,
                transaccion.pago,
                transaccion.comprador,
            )
            return replace(
                transaccion.resultado,
                boletas_emitidas=list(boletas),
                advertencia_emision=None,
            )
        except EmisionBoletasParcialError as exc:
            return replace(
                transaccion.resultado,
                boletas_emitidas=list(exc.boletas_emitidas),
                advertencia_emision=str(exc) or _ADVERTENCIA_EMISION_GENERICA,
            )
        except ErrorDominio as exc:
            return replace(
                transaccion.resultado,
                boletas_emitidas=[],
                advertencia_emision=str(exc).strip() or _ADVERTENCIA_EMISION_GENERICA,
            )
        except Exception:
            return replace(
                transaccion.resultado,
                boletas_emitidas=[],
                advertencia_emision=_ADVERTENCIA_EMISION_GENERICA,
            )

    def _construir_resultado(
        self,
        *,
        reserva: Reserva,
        pago: Pago | None,
        mensaje: str,
        boletas_emitidas: list[BoletaEmitida] | None = None,
        advertencia_emision: str | None = None,
    ) -> ResultadoProcesoPago:
        return ResultadoProcesoPago(
            reserva_id=reserva.id,
            reserva_estado=reserva.estado,
            expira_en=reserva.expira_en,
            monto_total_cop=reserva.monto_total_cop,
            pago_id=pago.id if pago is not None else None,
            pago_estado=pago.estado if pago is not None else None,
            proveedor_pasarela=pago.proveedor_pasarela if pago is not None else None,
            referencia_externa=pago.referencia_externa if pago is not None else None,
            mensaje=mensaje,
            boletas_emitidas=list(boletas_emitidas) if boletas_emitidas is not None else [],
            advertencia_emision=advertencia_emision,
        )


if TYPE_CHECKING:

    def _verificar_puerto(caso_uso: ProcesarPago) -> ProcesarPagoPort:
        return caso_uso
