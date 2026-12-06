"""Implementación del caso de uso CU-07: Procesar confirmación tardía de pago."""

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Final
from uuid import UUID

from ..domain import (
    MAX_BOLETAS_COMPRADOR_EVENTO,
    Comprador,
    ErrorCompensacionReembolso,
    ErrorDominio,
    EstadoEvento,
    EstadoPago,
    EstadoReserva,
    Evento,
    EventoNoEncontradoError,
    Localidad,
    LocalidadNoPerteneceAEventoError,
    Pago,
    PagoNoEncontradoError,
    PasarelaPagoError,
    Reserva,
    ReservaNoEncontradaError,
    TransicionEstadoPagoInvalidaError,
    ValidacionDominioError,
)
from ..ports.in_ import (
    AccionConfirmacionTardia,
    ConfirmacionTardiaComando,
    EmisionBoletasParcialError,
    EmitirYEntregarBoletasPort,
    ResultadoConfirmacionTardia,
)
from ..ports.out import (
    ConsultorBoletasReserva,
    FallaCompensacion,
    GestorTransacciones,
    RegistroBitacoraCompensacion,
    RegistroPasarelasPago,
    Reloj,
    RepositorioBoletas,
    RepositorioEventos,
    RepositorioPagosConfirmacionTardia,
    RepositorioReservas,
    RepositorioReservasPago,
    ResultadoPago,
    ServicioMensajeria,
    ServicioMensajeriaError,
)

if TYPE_CHECKING:
    from ..ports.in_ import ProcesarConfirmacionTardiaPort

_TIPO_EVENTO_REEMBOLSO_FALLIDO: Final[str] = "reembolso_tardio_fallido"
_TIPO_EVENTO_NOTIFICACION_FALLIDA: Final[str] = "notificacion_reembolso_fallida"
_TIPO_EVENTO_ENTREGA_BOLETAS_FALLIDA: Final[str] = "entrega_boletas_tardia_fallida"

_ADVERTENCIA_EMISION_GENERICA: Final[str] = (
    "La compra tardía fue confirmada, pero ocurrió un inconveniente al emitir o entregar las boletas."
)
_ADVERTENCIA_NOTIFICACION_REEMBOLSO: Final[str] = (
    "El reembolso automático fue ejecutado, pero falló el envío de la notificación al comprador."
)


@dataclass(frozen=True)
class _ResultadoRevalidacion:
    """Resultado interno de la fase transaccional ACID antes de la emisión post-commit."""

    resultado: ResultadoConfirmacionTardia
    debe_emitir_boletas: bool = False
    reserva: Reserva | None = None
    pago: Pago | None = None
    comprador: Comprador | None = None
    evento: Evento | None = None


class _RequiereCompensacionReembolso(Exception):
    """Señal interna para ejecutar ROLLBACK en GestorTransacciones antes de reembolsar."""

    def __init__(
        self,
        *,
        pago: Pago,
        reserva: Reserva,
        comprador: Comprador,
        evento: Evento,
        motivo: str,
    ) -> None:
        super().__init__(motivo)
        self.pago = pago
        self.reserva = reserva
        self.comprador = comprador
        self.evento = evento
        self.motivo = motivo


def _validar_texto_obligatorio(valor: str, nombre_campo: str) -> str:
    candidato: object = valor
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError(
            f"El campo '{nombre_campo}' de la confirmación tardía no puede estar vacío."
        )
    return candidato.strip()


def _validar_fecha_hora_utc(instante: datetime, mensaje_error: str) -> datetime:
    if (
        not isinstance(instante, datetime)
        or instante.tzinfo is None
        or instante.utcoffset() is None
    ):
        raise ValidacionDominioError(mensaje_error)
    return instante.astimezone(timezone.utc)


def _validar_conteo_no_negativo(valor: int, nombre_campo: str) -> int:
    candidato: object = valor
    if isinstance(candidato, bool) or not isinstance(candidato, int) or candidato < 0:
        raise ValidacionDominioError(f"El conteo '{nombre_campo}' no puede ser negativo.")
    return candidato


def _construir_clave_idempotencia_reembolso(pago: Pago) -> str:
    return f"reembolso:{pago.proveedor_pasarela}:{pago.referencia_externa}"


class ProcesarConfirmacionTardia:
    """Caso de uso para procesar de forma atómica e idempotente confirmaciones tardías de pago."""

    def __init__(
        self,
        gestor_transacciones: GestorTransacciones,
        repositorio_eventos: RepositorioEventos,
        repositorio_reservas: RepositorioReservas,
        repositorio_reservas_pago: RepositorioReservasPago,
        repositorio_pagos: RepositorioPagosConfirmacionTardia,
        repositorio_boletas: RepositorioBoletas,
        consultor_boletas_reserva: ConsultorBoletasReserva,
        registro_bitacora: RegistroBitacoraCompensacion,
        registro_pasarelas: RegistroPasarelasPago,
        servicio_mensajeria: ServicioMensajeria,
        reloj: Reloj,
        emitir_y_entregar_boletas: EmitirYEntregarBoletasPort,
    ) -> None:
        self._gestor_transacciones = gestor_transacciones
        self._repositorio_eventos = repositorio_eventos
        self._repositorio_reservas = repositorio_reservas
        self._repositorio_reservas_pago = repositorio_reservas_pago
        self._repositorio_pagos = repositorio_pagos
        self._repositorio_boletas = repositorio_boletas
        self._consultor_boletas_reserva = consultor_boletas_reserva
        self._registro_bitacora = registro_bitacora
        self._registro_pasarelas = registro_pasarelas
        self._servicio_mensajeria = servicio_mensajeria
        self._reloj = reloj
        self._emitir_y_entregar_boletas = emitir_y_entregar_boletas

    def procesar_confirmacion_tardia(
        self,
        comando: ConfirmacionTardiaComando,
    ) -> ResultadoConfirmacionTardia:
        """Procesa una confirmación tardía aprobada aplicando idempotencia, revalidación y compensación."""
        proveedor, referencia = self._validar_comando(comando)
        ahora_utc = self._obtener_ahora_utc()

        pago_inicial = self._repositorio_pagos.obtener_por_proveedor_y_referencia(
            proveedor,
            referencia,
        )
        if pago_inicial is None:
            raise PagoNoEncontradoError(
                f"No existe un pago registrado para el proveedor '{proveedor}' "
                f"y la referencia '{referencia}'."
            )

        reserva_inicial, comprador_inicial = self._cargar_reserva_inicial(pago_inicial.reserva_id)

        resultado_idempotente = self._resolver_idempotencia_sin_revalidacion(
            pago=pago_inicial,
            reserva=reserva_inicial,
            comprador=comprador_inicial,
            ahora_utc=ahora_utc,
        )
        if resultado_idempotente is not None:
            return resultado_idempotente

        try:
            transaccion = self._revalidar_y_confirmar_en_transaccion(
                proveedor=proveedor,
                referencia=referencia,
                reserva_inicial=reserva_inicial,
                ahora_utc=ahora_utc,
            )
        except _RequiereCompensacionReembolso as compensacion:
            return self._ejecutar_compensacion_reembolso(
                pago=compensacion.pago,
                reserva=compensacion.reserva,
                comprador=compensacion.comprador,
                evento=compensacion.evento,
                motivo=compensacion.motivo,
                ahora_utc=ahora_utc,
            )

        if transaccion.debe_emitir_boletas:
            return self._emitir_boletas_post_commit(transaccion, ahora_utc)
        return transaccion.resultado

    def _validar_comando(self, comando: ConfirmacionTardiaComando) -> tuple[str, str]:
        entrada: object = comando
        if not isinstance(entrada, ConfirmacionTardiaComando):
            raise ValidacionDominioError("El comando de confirmación tardía no es válido.")
        proveedor = _validar_texto_obligatorio(comando.proveedor_pasarela, "proveedor_pasarela")
        referencia = _validar_texto_obligatorio(comando.referencia_externa, "referencia_externa")
        return proveedor, referencia

    def _obtener_ahora_utc(self) -> datetime:
        return _validar_fecha_hora_utc(
            self._reloj.ahora(),
            "La fecha y hora provista por el reloj debe incluir zona horaria (UTC).",
        )

    def _cargar_reserva_inicial(self, reserva_id: UUID) -> tuple[Reserva, Comprador]:
        def _leer() -> tuple[Reserva, Comprador]:
            registro = self._repositorio_reservas_pago.obtener_reserva_para_actualizacion(reserva_id)
            if registro is None:
                raise ReservaNoEncontradaError()
            return registro

        return self._gestor_transacciones.ejecutar_en_transaccion(_leer)

    def _resolver_idempotencia_sin_revalidacion(
        self,
        *,
        pago: Pago,
        reserva: Reserva,
        comprador: Comprador,
        ahora_utc: datetime,
    ) -> ResultadoConfirmacionTardia | None:
        if pago.estado is EstadoPago.reembolsado:
            return ResultadoConfirmacionTardia(
                accion=AccionConfirmacionTardia.idempotente,
                pago_estado=pago.estado,
                reserva_estado=reserva.estado,
                motivo="La confirmación tardía ya fue compensada con reembolso previamente.",
            )

        if pago.estado is EstadoPago.aprobado:
            boletas_persistidas = _validar_conteo_no_negativo(
                self._consultor_boletas_reserva.contar_boletas_reserva(reserva.id),
                "boletas_reserva",
            )
            if boletas_persistidas > 0:
                return ResultadoConfirmacionTardia(
                    accion=AccionConfirmacionTardia.idempotente,
                    pago_estado=pago.estado,
                    reserva_estado=reserva.estado,
                    motivo="La confirmación tardía ya fue procesada previamente con boletas emitidas.",
                )

            resultado_base = ResultadoConfirmacionTardia(
                accion=AccionConfirmacionTardia.idempotente,
                pago_estado=pago.estado,
                reserva_estado=reserva.estado,
                motivo="Pago ya aprobado; se completó la emisión idempotente de boletas.",
            )
            return self._emitir_boletas_post_commit(
                _ResultadoRevalidacion(
                    resultado=resultado_base,
                    debe_emitir_boletas=True,
                    reserva=reserva,
                    pago=pago,
                    comprador=comprador,
                ),
                ahora_utc,
            )

        if pago.estado is EstadoPago.rechazado:
            raise TransicionEstadoPagoInvalidaError(
                "No se puede procesar una confirmación tardía para un pago en estado terminal 'rechazado'."
            )

        return None

    def _revalidar_y_confirmar_en_transaccion(
        self,
        *,
        proveedor: str,
        referencia: str,
        reserva_inicial: Reserva,
        ahora_utc: datetime,
    ) -> _ResultadoRevalidacion:
        def _operacion() -> _ResultadoRevalidacion:
            # Orden determinista anti-deadlock (ADR-002 / cu07-confirmacion-tardia.puml):
            # 1) pg_advisory_xact_lock(evento_id, comprador_documento)
            self._gestor_transacciones.bloquear_comprador_evento(
                reserva_inicial.evento_id,
                reserva_inicial.comprador_documento,
            )

            # 2) SELECT ... FROM localidades ... FOR UPDATE
            registro_evento = self._repositorio_eventos.obtener_evento_con_localidad_bloqueada(
                reserva_inicial.evento_id,
                reserva_inicial.localidad_id,
            )
            if registro_evento is None:
                raise EventoNoEncontradoError("El evento asociado a la reserva no existe.")
            evento, localidad = registro_evento
            if localidad is None:
                raise LocalidadNoPerteneceAEventoError()

            # 3) SELECT ... FROM reservas ... FOR UPDATE y SELECT ... FROM pagos ... FOR UPDATE
            registro_reserva = self._repositorio_reservas_pago.obtener_reserva_para_actualizacion(
                reserva_inicial.id
            )
            if registro_reserva is None:
                raise ReservaNoEncontradaError()
            reserva, comprador = registro_reserva

            pago = self._repositorio_pagos.obtener_por_proveedor_y_referencia_para_actualizacion(
                proveedor,
                referencia,
            )
            if pago is None:
                raise PagoNoEncontradoError(
                    f"No existe un pago registrado para el proveedor '{proveedor}' "
                    f"y la referencia '{referencia}'."
                )

            # Re-verificación post-bloqueo anti-TOCTOU (EAC-04)
            if pago.estado is EstadoPago.reembolsado:
                return _ResultadoRevalidacion(
                    resultado=ResultadoConfirmacionTardia(
                        accion=AccionConfirmacionTardia.idempotente,
                        pago_estado=pago.estado,
                        reserva_estado=reserva.estado,
                        motivo="La confirmación tardía ya fue compensada con reembolso previamente.",
                    )
                )

            if pago.estado is EstadoPago.aprobado:
                boletas_persistidas = _validar_conteo_no_negativo(
                    self._consultor_boletas_reserva.contar_boletas_reserva(reserva.id),
                    "boletas_reserva",
                )
                if boletas_persistidas > 0:
                    return _ResultadoRevalidacion(
                        resultado=ResultadoConfirmacionTardia(
                            accion=AccionConfirmacionTardia.idempotente,
                            pago_estado=pago.estado,
                            reserva_estado=reserva.estado,
                            motivo=(
                                "La confirmación tardía ya fue procesada previamente con boletas emitidas."
                            ),
                        )
                    )
                return _ResultadoRevalidacion(
                    resultado=ResultadoConfirmacionTardia(
                        accion=AccionConfirmacionTardia.idempotente,
                        pago_estado=pago.estado,
                        reserva_estado=reserva.estado,
                        motivo="Pago ya aprobado; se completó la emisión idempotente de boletas.",
                    ),
                    debe_emitir_boletas=True,
                    reserva=reserva,
                    pago=pago,
                    comprador=comprador,
                    evento=evento,
                )

            if pago.estado is not EstadoPago.pendiente:
                raise TransicionEstadoPagoInvalidaError(
                    f"No se puede confirmar un pago en estado '{pago.estado}'."
                )

            motivo_rechazo = self._evaluar_condiciones_revalidacion(
                evento=evento,
                localidad=localidad,
                reserva=reserva,
                ahora_utc=ahora_utc,
            )
            if motivo_rechazo is not None:
                raise _RequiereCompensacionReembolso(
                    pago=pago,
                    reserva=reserva,
                    comprador=comprador,
                    evento=evento,
                    motivo=motivo_rechazo,
                )

            reserva.reactivar_y_confirmar()
            pago.aprobar(ahora_utc)
            self._repositorio_reservas_pago.actualizar_reserva(reserva)
            self._repositorio_pagos.actualizar_pago(pago)

            return _ResultadoRevalidacion(
                resultado=ResultadoConfirmacionTardia(
                    accion=AccionConfirmacionTardia.confirmada,
                    pago_estado=pago.estado,
                    reserva_estado=reserva.estado,
                ),
                debe_emitir_boletas=True,
                reserva=reserva,
                pago=pago,
                comprador=comprador,
                evento=evento,
            )

        return self._gestor_transacciones.ejecutar_en_transaccion(_operacion)

    def _evaluar_condiciones_revalidacion(
        self,
        *,
        evento: Evento,
        localidad: Localidad,
        reserva: Reserva,
        ahora_utc: datetime,
    ) -> str | None:
        """Evalúa las 5 condiciones atómicas (a)-(e) de ADR-005 y retorna el motivo si alguna falla."""
        # Condición (a): evento publicado
        if evento.estado is EstadoEvento.cancelado:
            return "El evento fue cancelado antes de recibir la confirmación tardía."
        if evento.estado is not EstadoEvento.publicado:
            return "El evento no se encuentra en estado publicado."

        # Condición (b): evento aún no iniciado (cierre de ventas ADR-003)
        if not evento.esta_abierto_para_ventas(ahora_utc):
            return "El evento ya alcanzó su hora de inicio y las ventas están cerradas."

        # Guarda de estado de reserva compatible con reactivar_y_confirmar()
        if reserva.estado not in {EstadoReserva.vigente, EstadoReserva.vencida}:
            return (
                f"La reserva se encuentra en estado '{reserva.estado}' y no puede reactivarse."
            )

        descuento_propio = reserva.cantidad if reserva.esta_vigente(ahora_utc) else 0

        # Condición (c): cupo disponible >= reserva.cantidad (0% sobreventa, EAC-01)
        boletas_emitidas_localidad = _validar_conteo_no_negativo(
            self._repositorio_boletas.contar_boletas_emitidas_localidad(localidad.id),
            "boletas_emitidas_localidad",
        )
        cupos_vigentes_localidad = _validar_conteo_no_negativo(
            self._repositorio_reservas.contar_cupos_vigentes_localidad(localidad.id, ahora_utc),
            "cupos_vigentes_localidad",
        )
        cupos_vigentes_otros_localidad = max(0, cupos_vigentes_localidad - descuento_propio)
        if not localidad.tiene_cupo(
            reserva.cantidad,
            boletas_emitidas_localidad + cupos_vigentes_otros_localidad,
        ):
            return (
                f"No hay cupo suficiente en la localidad '{localidad.nombre}' "
                "para confirmar la reserva tardía."
            )

        # Condición (d): tope acumulado de 4 boletas por comprador y evento
        boletas_comprador = _validar_conteo_no_negativo(
            self._repositorio_boletas.contar_boletas_comprador_evento(
                evento.id,
                reserva.comprador_documento,
            ),
            "boletas_comprador_evento",
        )
        cupos_vigentes_comprador = _validar_conteo_no_negativo(
            self._repositorio_reservas.contar_cupos_vigentes_comprador_evento(
                evento.id,
                reserva.comprador_documento,
                ahora_utc,
            ),
            "cupos_vigentes_comprador_evento",
        )
        cupos_vigentes_otros_comprador = max(0, cupos_vigentes_comprador - descuento_propio)
        if (
            boletas_comprador + cupos_vigentes_otros_comprador + reserva.cantidad
            > MAX_BOLETAS_COMPRADOR_EVENTO
        ):
            return (
                "Confirmar la reserva tardía supera el límite máximo de "
                f"{MAX_BOLETAS_COMPRADOR_EVENTO} boletas por comprador para este evento."
            )

        # Condición (e): unicidad del descuento institucional SIA en el evento
        if reserva.aplico_descuento_sia and self._beneficio_sia_ya_ocupado_por_otra_compra(
            evento_id=evento.id,
            reserva=reserva,
            ahora_utc=ahora_utc,
        ):
            return (
                "El comprador ya utilizó su beneficio de descuento institucional SIA "
                "en otra reserva vigente o compra confirmada para este evento."
            )

        return None

    def _beneficio_sia_ya_ocupado_por_otra_compra(
        self,
        *,
        evento_id: UUID,
        reserva: Reserva,
        ahora_utc: datetime,
    ) -> bool:
        if self._repositorio_boletas.existe_boleta_con_descuento_sia(
            evento_id,
            reserva.comprador_documento,
        ):
            return True
        if reserva.esta_vigente(ahora_utc):
            return False
        return self._repositorio_reservas.existe_reserva_con_descuento_sia_activa_o_confirmada(
            evento_id,
            reserva.comprador_documento,
            ahora_utc,
        )

    def _ejecutar_compensacion_reembolso(
        self,
        *,
        pago: Pago,
        reserva: Reserva,
        comprador: Comprador,
        evento: Evento,
        motivo: str,
        ahora_utc: datetime,
    ) -> ResultadoConfirmacionTardia:
        clave_idempotencia = _construir_clave_idempotencia_reembolso(pago)

        try:
            pasarela = self._registro_pasarelas.obtener_pasarela(pago.proveedor_pasarela)
            resultado_reembolso = pasarela.solicitar_reembolso(
                pago.referencia_externa,
                pago.monto_cop,
                clave_idempotencia,
            )
            self._validar_resultado_reembolso(resultado_reembolso)
        except PasarelaPagoError as exc:
            detalle = str(exc).strip() or "Falla técnica al solicitar reembolso automático."
            self._registrar_falla_en_bitacora(
                FallaCompensacion(
                    tipo_evento=_TIPO_EVENTO_REEMBOLSO_FALLIDO,
                    pago_id=pago.id,
                    evento_id=evento.id,
                    proveedor_pasarela=pago.proveedor_pasarela,
                    referencia_externa=pago.referencia_externa,
                    detalle_error=detalle,
                    registrado_en=ahora_utc,
                ),
                ignorar_error=False,
            )
            raise ErrorCompensacionReembolso(
                "No fue posible completar el reembolso automático en la pasarela "
                f"'{pago.proveedor_pasarela}'; el intento fue registrado en la bitácora "
                "de compensación para reintento controlado."
            ) from exc

        pago_reembolsado = self._marcar_pago_reembolsado_en_transaccion(
            proveedor=pago.proveedor_pasarela,
            referencia=pago.referencia_externa,
            ahora_utc=ahora_utc,
        )

        advertencia = self._notificar_reembolso_post_commit(
            comprador=comprador,
            evento=evento,
            pago=pago_reembolsado,
            motivo=motivo,
            ahora_utc=ahora_utc,
        )

        return ResultadoConfirmacionTardia(
            accion=AccionConfirmacionTardia.reembolsada,
            pago_estado=pago_reembolsado.estado,
            reserva_estado=reserva.estado,
            motivo=motivo,
            boletas_emitidas=[],
            advertencia=advertencia,
        )

    def _validar_resultado_reembolso(self, resultado: ResultadoPago) -> None:
        candidato: object = resultado
        if not isinstance(candidato, ResultadoPago):
            raise PasarelaPagoError(
                "La pasarela de pago devolvió una respuesta inválida al solicitar el reembolso."
            )
        if resultado.estado is not EstadoPago.reembolsado:
            raise PasarelaPagoError(
                "La pasarela de pago no confirmó el estado 'reembolsado' para la compensación."
            )

    def _marcar_pago_reembolsado_en_transaccion(
        self,
        *,
        proveedor: str,
        referencia: str,
        ahora_utc: datetime,
    ) -> Pago:
        def _actualizar() -> Pago:
            pago_actual = self._repositorio_pagos.obtener_por_proveedor_y_referencia_para_actualizacion(
                proveedor,
                referencia,
            )
            if pago_actual is None:
                raise PagoNoEncontradoError(
                    f"No existe un pago registrado para el proveedor '{proveedor}' "
                    f"y la referencia '{referencia}'."
                )
            if pago_actual.estado is EstadoPago.reembolsado:
                return pago_actual
            pago_actual.reembolsar(ahora_utc)
            self._repositorio_pagos.actualizar_pago(pago_actual)
            return pago_actual

        return self._gestor_transacciones.ejecutar_en_transaccion(_actualizar)

    def _notificar_reembolso_post_commit(
        self,
        *,
        comprador: Comprador,
        evento: Evento,
        pago: Pago,
        motivo: str,
        ahora_utc: datetime,
    ) -> str | None:
        try:
            self._servicio_mensajeria.notificar_reembolso(comprador, evento, pago, motivo)
            return None
        except ServicioMensajeriaError as exc:
            detalle = str(exc).strip() or _ADVERTENCIA_NOTIFICACION_REEMBOLSO
        except Exception:
            detalle = _ADVERTENCIA_NOTIFICACION_REEMBOLSO

        self._registrar_falla_en_bitacora(
            FallaCompensacion(
                tipo_evento=_TIPO_EVENTO_NOTIFICACION_FALLIDA,
                pago_id=pago.id,
                evento_id=evento.id,
                proveedor_pasarela=pago.proveedor_pasarela,
                referencia_externa=pago.referencia_externa,
                detalle_error=detalle,
                registrado_en=ahora_utc,
            ),
            ignorar_error=True,
        )
        return detalle

    def _emitir_boletas_post_commit(
        self,
        transaccion: _ResultadoRevalidacion,
        ahora_utc: datetime,
    ) -> ResultadoConfirmacionTardia:
        if transaccion.reserva is None or transaccion.comprador is None:
            return transaccion.resultado

        advertencia: str | None = None
        boletas_emitidas = list(transaccion.resultado.boletas_emitidas)

        try:
            boletas = self._emitir_y_entregar_boletas.emitir_y_entregar(
                transaccion.reserva,
                transaccion.pago,
                transaccion.comprador,
            )
            return replace(
                transaccion.resultado,
                boletas_emitidas=list(boletas),
                advertencia=None,
            )
        except EmisionBoletasParcialError as exc:
            boletas_emitidas = list(exc.boletas_emitidas)
            advertencia = str(exc).strip() or _ADVERTENCIA_EMISION_GENERICA
        except ErrorDominio as exc:
            boletas_emitidas = []
            advertencia = str(exc).strip() or _ADVERTENCIA_EMISION_GENERICA
        except Exception:
            boletas_emitidas = []
            advertencia = _ADVERTENCIA_EMISION_GENERICA

        pago = transaccion.pago
        self._registrar_falla_en_bitacora(
            FallaCompensacion(
                tipo_evento=_TIPO_EVENTO_ENTREGA_BOLETAS_FALLIDA,
                pago_id=pago.id if pago is not None else None,
                evento_id=transaccion.reserva.evento_id,
                proveedor_pasarela=pago.proveedor_pasarela if pago is not None else None,
                referencia_externa=pago.referencia_externa if pago is not None else None,
                detalle_error=advertencia,
                registrado_en=ahora_utc,
            ),
            ignorar_error=True,
        )
        return replace(
            transaccion.resultado,
            boletas_emitidas=boletas_emitidas,
            advertencia=advertencia,
        )

    def _registrar_falla_en_bitacora(
        self,
        falla: FallaCompensacion,
        *,
        ignorar_error: bool,
    ) -> None:
        def _guardar() -> None:
            self._registro_bitacora.registrar_falla_compensacion(falla)

        try:
            self._gestor_transacciones.ejecutar_en_transaccion(_guardar)
        except Exception:
            if not ignorar_error:
                raise


if TYPE_CHECKING:

    def _verificar_puerto(caso_uso: ProcesarConfirmacionTardia) -> ProcesarConfirmacionTardiaPort:
        return caso_uso
