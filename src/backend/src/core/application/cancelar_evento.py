"""Implementación del caso de uso CU-10: Cancelar evento cultural."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Final
from uuid import UUID

from ..domain import (
    Comprador,
    EstadoPago,
    EstadoReserva,
    Evento,
    EventoNoEncontradoError,
    EventoNoPerteneceAOrganizadorError,
    Organizador,
    OrganizadorNoEncontradoError,
    Pago,
    PasarelaPagoError,
    Reserva,
    ValidacionDominioError,
)
from ..ports.in_ import CancelarEventoComando, ResultadoCancelacionEvento
from ..ports.out import (
    FallaCompensacion,
    GestorTransacciones,
    RegistroBitacoraCompensacion,
    RegistroPasarelasPago,
    Reloj,
    RepositorioEventos,
    ResultadoPago,
    ServicioMensajeria,
    ServicioMensajeriaError,
)
from ..ports.out.repositorio_pagos import RepositorioPagosCancelacion
from ..ports.out.repositorio_reservas import RepositorioReservasCancelacion

if TYPE_CHECKING:
    from ..ports.in_ import CancelarEventoPort

_TIPO_EVENTO_REEMBOLSO_FALLIDO: Final[str] = "reembolso_cancelacion_evento_fallido"
_TIPO_EVENTO_NOTIFICACION_FALLIDA: Final[str] = "notificacion_cancelacion_evento_fallida"

_DETALLE_REEMBOLSO_FALLIDO_GENERICO: Final[str] = (
    "Falla técnica al solicitar el reembolso automático por cancelación del evento."
)
_DETALLE_NOTIFICACION_FALLIDA_GENERICO: Final[str] = (
    "Falla técnica al enviar la notificación de cancelación del evento al comprador."
)


@dataclass(frozen=True)
class _ContextoCancelacionConfirmada:
    """Instantánea consolidada tras el COMMIT de la cancelación del evento y anulación de reservas."""

    evento: Evento
    reservas_anuladas: tuple[tuple[Reserva, Comprador], ...]
    pagos_aprobados: tuple[Pago, ...]


@dataclass(frozen=True)
class _ResumenReembolsos:
    """Resultado intermedio del bucle post-commit de reembolsos automáticos."""

    reembolsos_exitosos: int
    reembolsos_fallidos: int
    pagos_reembolsados_por_reserva: dict[UUID, list[Pago]]
    pagos_fallidos_por_reserva: dict[UUID, list[Pago]]


@dataclass(frozen=True)
class _ResumenNotificaciones:
    """Resultado intermedio del bucle post-commit de notificaciones a compradores afectados."""

    notificaciones_enviadas: int
    notificaciones_fallidas: int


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


def _construir_clave_idempotencia_reembolso(pago: Pago) -> str:
    return f"reembolso:{pago.proveedor_pasarela}:{pago.referencia_externa}"


def _construir_motivo_notificacion_cancelacion(
    *,
    evento: Evento,
    reservas: list[Reserva],
    pagos_reembolsados: list[Pago],
    pagos_fallidos: list[Pago],
) -> str:
    cantidad_reservas = len(reservas)
    etiqueta_reservas = (
        "1 reserva anulada" if cantidad_reservas == 1 else f"{cantidad_reservas} reservas anuladas"
    )
    encabezado = f"El evento '{evento.nombre}' fue cancelado por el organizador ({etiqueta_reservas})."

    fragmentos: list[str] = [encabezado]
    if pagos_reembolsados:
        detalles_reembolso = ", ".join(
            f"{pago.monto_cop} COP en '{pago.proveedor_pasarela}' (referencia '{pago.referencia_externa}')"
            for pago in pagos_reembolsados
        )
        fragmentos.append(f"Reembolso automático ejecutado: {detalles_reembolso}.")

    if pagos_fallidos:
        detalles_pendientes = ", ".join(
            f"{pago.monto_cop} COP en '{pago.proveedor_pasarela}' (referencia '{pago.referencia_externa}')"
            for pago in pagos_fallidos
        )
        fragmentos.append(
            "Reembolso automático pendiente en bitácora de compensación para reintento controlado: "
            f"{detalles_pendientes}."
        )

    if not pagos_reembolsados and not pagos_fallidos:
        if all(reserva.es_gratuita() for reserva in reservas):
            fragmentos.append("Localidad gratuita (0 COP); no requiere reembolso.")
        else:
            fragmentos.append("Sin cobros aprobados asociados para reembolso.")

    return " ".join(fragmentos)


class CancelarEvento:
    """Caso de uso para cancelar un evento propio, anular reservas, reembolsar pagos y notificar."""

    def __init__(
        self,
        gestor_transacciones: GestorTransacciones,
        repositorio_eventos: RepositorioEventos,
        repositorio_reservas: RepositorioReservasCancelacion,
        repositorio_pagos: RepositorioPagosCancelacion,
        registro_bitacora: RegistroBitacoraCompensacion,
        registro_pasarelas: RegistroPasarelasPago,
        servicio_mensajeria: ServicioMensajeria,
        reloj: Reloj,
    ) -> None:
        self._gestor_transacciones = gestor_transacciones
        self._repositorio_eventos = repositorio_eventos
        self._repositorio_reservas = repositorio_reservas
        self._repositorio_pagos = repositorio_pagos
        self._registro_bitacora = registro_bitacora
        self._registro_pasarelas = registro_pasarelas
        self._servicio_mensajeria = servicio_mensajeria
        self._reloj = reloj

    def cancelar_evento(self, comando: CancelarEventoComando) -> ResultadoCancelacionEvento:
        """Cancela atómicamente el evento y ejecuta reembolsos y notificaciones post-commit."""
        organizador_id, evento_id = self._validar_comando(comando)
        ahora_utc = self._obtener_ahora_utc()

        contexto = self._cancelar_y_anular_en_transaccion(
            organizador_id=organizador_id,
            evento_id=evento_id,
        )

        advertencias: list[str] = []
        resumen_reembolsos = self._ejecutar_reembolsos_post_commit(
            evento=contexto.evento,
            pagos_aprobados=contexto.pagos_aprobados,
            ahora_utc=ahora_utc,
            advertencias=advertencias,
        )
        resumen_notificaciones = self._notificar_compradores_post_commit(
            evento=contexto.evento,
            reservas_anuladas=contexto.reservas_anuladas,
            resumen_reembolsos=resumen_reembolsos,
            ahora_utc=ahora_utc,
            advertencias=advertencias,
        )

        return ResultadoCancelacionEvento(
            evento=contexto.evento,
            reservas_anuladas=len(contexto.reservas_anuladas),
            reembolsos_exitosos=resumen_reembolsos.reembolsos_exitosos,
            reembolsos_fallidos=resumen_reembolsos.reembolsos_fallidos,
            notificaciones_enviadas=resumen_notificaciones.notificaciones_enviadas,
            notificaciones_fallidas=resumen_notificaciones.notificaciones_fallidas,
            advertencias=tuple(advertencias),
        )

    def _validar_comando(self, comando: CancelarEventoComando) -> tuple[UUID, UUID]:
        entrada: object = comando
        if not isinstance(entrada, CancelarEventoComando):
            raise ValidacionDominioError("El comando para cancelar el evento no es válido.")
        organizador_id = _validar_uuid(comando.organizador_id, "el organizador")
        evento_id = _validar_uuid(comando.evento_id, "el evento")
        return organizador_id, evento_id

    def _obtener_ahora_utc(self) -> datetime:
        return _validar_fecha_hora_utc(
            self._reloj.ahora(),
            "La fecha y hora provista por el reloj debe incluir zona horaria (UTC).",
        )

    def _cancelar_y_anular_en_transaccion(
        self,
        *,
        organizador_id: UUID,
        evento_id: UUID,
    ) -> _ContextoCancelacionConfirmada:
        def _operacion() -> _ContextoCancelacionConfirmada:
            organizador = self._obtener_organizador_existente(organizador_id)
            evento = self._obtener_evento_propio(organizador, evento_id)

            evento.cancelar()
            self._repositorio_eventos.actualizar_evento(evento)

            reservas_anuladas = self._anular_reservas_activas(evento.id)
            pagos_aprobados = self._listar_pagos_aprobados(evento.id)

            return _ContextoCancelacionConfirmada(
                evento=evento,
                reservas_anuladas=tuple(reservas_anuladas),
                pagos_aprobados=tuple(pagos_aprobados),
            )

        return self._gestor_transacciones.ejecutar_en_transaccion(_operacion)

    def _obtener_organizador_existente(self, organizador_id: UUID) -> Organizador:
        organizador = self._repositorio_eventos.obtener_organizador(organizador_id)
        if organizador is None:
            raise OrganizadorNoEncontradoError(
                "El organizador seleccionado no se encuentra registrado."
            )
        return organizador

    def _obtener_evento_propio(self, organizador: Organizador, evento_id: UUID) -> Evento:
        evento = self._repositorio_eventos.obtener_evento(evento_id)
        if evento is None:
            raise EventoNoEncontradoError("El evento solicitado no existe.")
        if evento.organizador_id != organizador.id:
            raise EventoNoPerteneceAOrganizadorError(
                "El evento no pertenece al organizador seleccionado."
            )
        return evento

    def _anular_reservas_activas(self, evento_id: UUID) -> list[tuple[Reserva, Comprador]]:
        registros = self._repositorio_reservas.anular_reservas_activas_evento(evento_id)
        coleccion: object = registros
        if not isinstance(coleccion, list | tuple):
            raise ValidacionDominioError(
                "El listado de reservas anuladas del evento no tiene un formato válido."
            )

        normalizadas: list[tuple[Reserva, Comprador]] = []
        for par in coleccion:
            elemento: object = par
            if not isinstance(elemento, tuple) or len(elemento) != 2:
                raise ValidacionDominioError(
                    "Cada registro de reserva anulada debe incluir la reserva y su comprador."
                )
            reserva, comprador = elemento
            if not isinstance(reserva, Reserva) or not isinstance(comprador, Comprador):
                raise ValidacionDominioError(
                    "Los datos de la reserva anulada o su comprador no son válidos."
                )
            if reserva.evento_id != evento_id:
                raise ValidacionDominioError(
                    "Una de las reservas anuladas no corresponde al evento cancelado."
                )
            if reserva.comprador_documento != comprador.documento:
                raise ValidacionDominioError(
                    "El comprador asociado no coincide con el documento de la reserva anulada."
                )
            if reserva.estado in {EstadoReserva.vigente, EstadoReserva.confirmada}:
                reserva.anular()
            elif reserva.estado is not EstadoReserva.anulada:
                raise ValidacionDominioError(
                    f"Estado inválido '{reserva.estado}' en reserva anulada por cancelación."
                )
            normalizadas.append((reserva, comprador))

        return normalizadas

    def _listar_pagos_aprobados(self, evento_id: UUID) -> list[Pago]:
        pagos = self._repositorio_pagos.listar_pagos_aprobados_evento(evento_id)
        coleccion: object = pagos
        if not isinstance(coleccion, list | tuple):
            raise ValidacionDominioError(
                "El listado de pagos aprobados del evento no tiene un formato válido."
            )

        aprobados: list[Pago] = []
        for elemento in coleccion:
            candidato: object = elemento
            if not isinstance(candidato, Pago):
                raise ValidacionDominioError("Uno de los pagos aprobados del evento no es válido.")
            if candidato.estado is not EstadoPago.aprobado:
                raise ValidacionDominioError(
                    f"Solo deben listarse pagos en estado 'aprobado' para reembolso "
                    f"(recibido: '{candidato.estado}')."
                )
            aprobados.append(candidato)

        return aprobados

    def _ejecutar_reembolsos_post_commit(
        self,
        *,
        evento: Evento,
        pagos_aprobados: tuple[Pago, ...],
        ahora_utc: datetime,
        advertencias: list[str],
    ) -> _ResumenReembolsos:
        reembolsos_exitosos = 0
        reembolsos_fallidos = 0
        pagos_reembolsados_por_reserva: dict[UUID, list[Pago]] = {}
        pagos_fallidos_por_reserva: dict[UUID, list[Pago]] = {}

        for pago in pagos_aprobados:
            clave_idempotencia = _construir_clave_idempotencia_reembolso(pago)
            try:
                pasarela = self._registro_pasarelas.obtener_pasarela(pago.proveedor_pasarela)
                resultado = pasarela.solicitar_reembolso(
                    pago.referencia_externa,
                    pago.monto_cop,
                    clave_idempotencia,
                )
                self._validar_resultado_reembolso(resultado)
                self._marcar_pago_reembolsado_en_transaccion(pago, ahora_utc)
            except PasarelaPagoError as exc:
                reembolsos_fallidos += 1
                pagos_fallidos_por_reserva.setdefault(pago.reserva_id, []).append(pago)
                detalle = str(exc).strip() or _DETALLE_REEMBOLSO_FALLIDO_GENERICO
                self._registrar_falla_reembolso(
                    evento=evento,
                    pago=pago,
                    detalle=detalle,
                    ahora_utc=ahora_utc,
                    advertencias=advertencias,
                )
            except Exception as exc:
                reembolsos_fallidos += 1
                pagos_fallidos_por_reserva.setdefault(pago.reserva_id, []).append(pago)
                detalle = str(exc).strip() or _DETALLE_REEMBOLSO_FALLIDO_GENERICO
                self._registrar_falla_reembolso(
                    evento=evento,
                    pago=pago,
                    detalle=detalle,
                    ahora_utc=ahora_utc,
                    advertencias=advertencias,
                )
            else:
                reembolsos_exitosos += 1
                pagos_reembolsados_por_reserva.setdefault(pago.reserva_id, []).append(pago)

        return _ResumenReembolsos(
            reembolsos_exitosos=reembolsos_exitosos,
            reembolsos_fallidos=reembolsos_fallidos,
            pagos_reembolsados_por_reserva=pagos_reembolsados_por_reserva,
            pagos_fallidos_por_reserva=pagos_fallidos_por_reserva,
        )

    def _validar_resultado_reembolso(self, resultado: ResultadoPago) -> None:
        candidato: object = resultado
        if not isinstance(candidato, ResultadoPago):
            raise PasarelaPagoError(
                "La pasarela de pago devolvió una respuesta inválida al solicitar el reembolso."
            )
        if resultado.estado is not EstadoPago.reembolsado:
            raise PasarelaPagoError(
                "La pasarela de pago no confirmó el estado 'reembolsado' para la cancelación."
            )

    def _marcar_pago_reembolsado_en_transaccion(self, pago: Pago, ahora_utc: datetime) -> None:
        pago.reembolsar(ahora_utc)

        def _actualizar() -> None:
            self._repositorio_pagos.actualizar_pago(pago)

        self._gestor_transacciones.ejecutar_en_transaccion(_actualizar)

    def _registrar_falla_reembolso(
        self,
        *,
        evento: Evento,
        pago: Pago,
        detalle: str,
        ahora_utc: datetime,
        advertencias: list[str],
    ) -> None:
        advertencias.append(
            f"No fue posible completar el reembolso automático del pago "
            f"'{pago.referencia_externa}' en '{pago.proveedor_pasarela}': {detalle}"
        )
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
            advertencias=advertencias,
        )

    def _notificar_compradores_post_commit(
        self,
        *,
        evento: Evento,
        reservas_anuladas: tuple[tuple[Reserva, Comprador], ...],
        resumen_reembolsos: _ResumenReembolsos,
        ahora_utc: datetime,
        advertencias: list[str],
    ) -> _ResumenNotificaciones:
        compradores_por_documento: dict[str, Comprador] = {}
        reservas_por_documento: dict[str, list[Reserva]] = {}

        for reserva, comprador in reservas_anuladas:
            compradores_por_documento.setdefault(comprador.documento, comprador)
            reservas_por_documento.setdefault(comprador.documento, []).append(reserva)

        notificaciones_enviadas = 0
        notificaciones_fallidas = 0

        for documento, comprador in compradores_por_documento.items():
            reservas_comprador = reservas_por_documento[documento]
            pagos_reembolsados: list[Pago] = []
            pagos_fallidos: list[Pago] = []

            for reserva in reservas_comprador:
                pagos_reembolsados.extend(
                    resumen_reembolsos.pagos_reembolsados_por_reserva.get(reserva.id, [])
                )
                pagos_fallidos.extend(
                    resumen_reembolsos.pagos_fallidos_por_reserva.get(reserva.id, [])
                )

            motivo = _construir_motivo_notificacion_cancelacion(
                evento=evento,
                reservas=reservas_comprador,
                pagos_reembolsados=pagos_reembolsados,
                pagos_fallidos=pagos_fallidos,
            )
            pago_principal = pagos_reembolsados[0] if pagos_reembolsados else None

            try:
                self._servicio_mensajeria.notificar_cancelacion_evento(
                    comprador,
                    evento,
                    motivo,
                    pago_reembolsado=pago_principal,
                )
            except ServicioMensajeriaError as exc:
                notificaciones_fallidas += 1
                detalle = str(exc).strip() or _DETALLE_NOTIFICACION_FALLIDA_GENERICO
                self._registrar_falla_notificacion(
                    evento=evento,
                    comprador=comprador,
                    pago_referencia=pago_principal or (pagos_fallidos[0] if pagos_fallidos else None),
                    detalle=detalle,
                    ahora_utc=ahora_utc,
                    advertencias=advertencias,
                )
            except Exception:
                notificaciones_fallidas += 1
                self._registrar_falla_notificacion(
                    evento=evento,
                    comprador=comprador,
                    pago_referencia=pago_principal or (pagos_fallidos[0] if pagos_fallidos else None),
                    detalle=_DETALLE_NOTIFICACION_FALLIDA_GENERICO,
                    ahora_utc=ahora_utc,
                    advertencias=advertencias,
                )
            else:
                notificaciones_enviadas += 1

        return _ResumenNotificaciones(
            notificaciones_enviadas=notificaciones_enviadas,
            notificaciones_fallidas=notificaciones_fallidas,
        )

    def _registrar_falla_notificacion(
        self,
        *,
        evento: Evento,
        comprador: Comprador,
        pago_referencia: Pago | None,
        detalle: str,
        ahora_utc: datetime,
        advertencias: list[str],
    ) -> None:
        advertencias.append(
            f"No fue posible notificar la cancelación del evento al comprador "
            f"'{comprador.documento}': {detalle}"
        )
        self._registrar_falla_en_bitacora(
            FallaCompensacion(
                tipo_evento=_TIPO_EVENTO_NOTIFICACION_FALLIDA,
                pago_id=pago_referencia.id if pago_referencia is not None else None,
                evento_id=evento.id,
                proveedor_pasarela=(
                    pago_referencia.proveedor_pasarela if pago_referencia is not None else None
                ),
                referencia_externa=(
                    pago_referencia.referencia_externa if pago_referencia is not None else None
                ),
                detalle_error=detalle,
                registrado_en=ahora_utc,
            ),
            advertencias=advertencias,
        )

    def _registrar_falla_en_bitacora(
        self,
        falla: FallaCompensacion,
        *,
        advertencias: list[str],
    ) -> None:
        def _guardar() -> None:
            self._registro_bitacora.registrar_falla_compensacion(falla)

        try:
            self._gestor_transacciones.ejecutar_en_transaccion(_guardar)
        except Exception:
            advertencias.append(
                f"Adicionalmente, no fue posible registrar en bitácora el evento '{falla.tipo_evento}'."
            )


if TYPE_CHECKING:

    def _verificar_puerto(caso_uso: CancelarEvento) -> CancelarEventoPort:
        return caso_uso
