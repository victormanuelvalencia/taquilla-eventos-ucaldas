"""Adaptador de salida PasarelaSimuladaB (estilo PayUMock) para PasarelaPago (ADR-004, CU-06)."""

import hashlib
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from threading import Lock
from typing import TYPE_CHECKING, Final
from uuid import UUID

from ....core.domain import EstadoPago, PasarelaPagoError, ValidacionDominioError
from ....core.ports.out import ResultadoPago, SolicitudCobro

if TYPE_CHECKING:
    from ....core.ports.out import PasarelaPago

PROVEEDOR_PASARELA_B: Final[str] = "simulada_b"
_PREFIJO_REFERENCIA_B: Final[str] = "REF-B-"
_ACCION_ERROR_COMUNICACION: Final[str] = "falla"

_ESTADOS_COBRO_VALIDOS: Final[frozenset[EstadoPago]] = frozenset(
    {
        EstadoPago.aprobado,
        EstadoPago.rechazado,
        EstadoPago.pendiente,
    }
)
_VALORES_BOOL_VERDADERO: Final[frozenset[str]] = frozenset(
    {"1", "true", "si", "sí", "yes", "on"}
)
_VALORES_BOOL_FALSO: Final[frozenset[str]] = frozenset({"0", "false", "no", "off", ""})

# Mapeo interno estilo PayU (state_pol numérico + código POL propio, independiente de Pasarela A)
_CODIGO_POL_APROBADO: Final[tuple[int, str]] = (4, "POL_APPROVED")
_CODIGO_POL_RECHAZADO: Final[tuple[int, str]] = (6, "POL_DECLINED")
_CODIGO_POL_PENDIENTE: Final[tuple[int, str]] = (7, "POL_PENDING")
_CODIGO_POL_REEMBOLSADO: Final[tuple[int, str]] = (15, "POL_REFUNDED")

_DOMINIO_A_POL: Final[dict[EstadoPago, tuple[int, str]]] = {
    EstadoPago.aprobado: _CODIGO_POL_APROBADO,
    EstadoPago.rechazado: _CODIGO_POL_RECHAZADO,
    EstadoPago.pendiente: _CODIGO_POL_PENDIENTE,
    EstadoPago.reembolsado: _CODIGO_POL_REEMBOLSADO,
}

_STATE_POL_A_DOMINIO: Final[dict[int, EstadoPago]] = {
    4: EstadoPago.aprobado,
    6: EstadoPago.rechazado,
    7: EstadoPago.pendiente,
    15: EstadoPago.reembolsado,
}

type ReglaSimulacionPayU = EstadoPago | str | Sequence[EstadoPago | str]


@dataclass
class _OrdenPagoPayU:
    """Estructura interna de orden en PasarelaSimuladaB (modelo independiente de PasarelaSimuladaA)."""

    order_id: int
    transaction_code: str
    reference_sale: str
    tx_value_cop: Decimal
    buyer_dni: str
    buyer_email: str
    description: str
    state_pol: int
    response_code_pol: str


def _asegurar_booleano(valor: bool, nombre_parametro: str) -> bool:
    candidato: object = valor
    if not isinstance(candidato, bool):
        raise ValueError(f"El parámetro '{nombre_parametro}' debe ser booleano.")
    return valor


def _leer_booleano_entorno(valor: str, nombre_variable: str, defecto: bool = False) -> bool:
    normalizado = valor.strip().lower()
    if not normalizado:
        return defecto
    if normalizado in _VALORES_BOOL_VERDADERO:
        return True
    if normalizado in _VALORES_BOOL_FALSO:
        return False
    raise ValueError(f"La variable de entorno {nombre_variable} debe ser 'true' o 'false'.")


def _exigir_texto(valor: str, mensaje_error: str) -> str:
    candidato: object = valor
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError(mensaje_error)
    return candidato.strip()


def _exigir_monto_entero_positivo(monto_cop: Decimal) -> Decimal:
    candidato: object = monto_cop
    if not isinstance(candidato, Decimal) or not candidato.is_finite():
        raise ValidacionDominioError(
            "El monto en COP enviado a la pasarela debe ser un entero mayor que cero."
        )
    if candidato <= Decimal("0") or candidato != candidato.to_integral_value():
        raise ValidacionDominioError(
            "El monto en COP enviado a la pasarela debe ser un entero estrictamente positivo."
        )
    return candidato.quantize(Decimal("1"))


def _desempacar_solicitud(
    solicitud: SolicitudCobro,
) -> tuple[UUID, Decimal, str, str, str]:
    candidato: object = solicitud
    if not isinstance(candidato, SolicitudCobro):
        raise ValidacionDominioError("La solicitud de cobro enviada a la pasarela no es válida.")
    reserva_obj: object = solicitud.reserva_id
    if not isinstance(reserva_obj, UUID):
        raise ValidacionDominioError("El identificador de reserva en el cobro debe ser un UUID.")
    monto_cop = _exigir_monto_entero_positivo(solicitud.monto_cop)
    dni = _exigir_texto(
        solicitud.comprador_documento,
        "El documento del comprador es obligatorio para iniciar el pago.",
    )
    email = _exigir_texto(
        solicitud.comprador_correo,
        "El correo del comprador es obligatorio para iniciar el pago.",
    )
    descripcion = _exigir_texto(
        solicitud.descripcion,
        "La descripción del cobro es obligatoria para iniciar el pago.",
    )
    return reserva_obj, monto_cop, dni, email, descripcion


def _interpretar_estado_base(valor: EstadoPago | str, contexto: str) -> EstadoPago:
    candidato: object = valor
    if isinstance(candidato, EstadoPago):
        if candidato in _ESTADOS_COBRO_VALIDOS:
            return candidato
        raise ValueError(
            f"El estado en {contexto} debe ser 'aprobado', 'rechazado' o 'pendiente'."
        )
    if isinstance(candidato, str):
        limpio = candidato.strip().lower()
        for estado in _ESTADOS_COBRO_VALIDOS:
            if estado.value == limpio:
                return estado
    raise ValueError(
        f"El estado en {contexto} debe ser 'aprobado', 'rechazado' o 'pendiente'."
    )


def _interpretar_paso(valor: object, contexto: str) -> EstadoPago | str:
    if isinstance(valor, EstadoPago):
        if valor in _ESTADOS_COBRO_VALIDOS:
            return valor
        raise ValueError(
            f"El paso en {contexto} debe ser 'aprobado', 'rechazado', 'pendiente' o 'falla'."
        )
    if isinstance(valor, str):
        limpio = valor.strip().lower()
        if limpio in {"falla", "error", "timeout"}:
            return _ACCION_ERROR_COMUNICACION
        for estado in _ESTADOS_COBRO_VALIDOS:
            if estado.value == limpio:
                return estado
    raise ValueError(
        f"El paso en {contexto} debe ser 'aprobado', 'rechazado', 'pendiente' o 'falla'."
    )


def _convertir_regla_a_tupla(
    regla: ReglaSimulacionPayU,
    contexto: str,
) -> tuple[EstadoPago | str, ...]:
    candidato: object = regla
    if isinstance(candidato, EstadoPago):
        return (_interpretar_paso(candidato, contexto),)
    if isinstance(candidato, str):
        limpio = candidato.strip()
        if not limpio:
            raise ValueError(f"La regla de simulación en {contexto} no puede estar vacía.")
        tokens = [
            pieza.strip()
            for pieza in limpio.replace("|", ">").split(">")
            if pieza.strip()
        ]
        if not tokens:
            raise ValueError(f"La regla de simulación en {contexto} no contiene estados válidos.")
        return tuple(_interpretar_paso(token, contexto) for token in tokens)
    if isinstance(candidato, Sequence):
        items: list[object] = list(candidato)
        if not items:
            raise ValueError(f"La secuencia de simulación en {contexto} no puede estar vacía.")
        return tuple(_interpretar_paso(item, contexto) for item in items)
    raise ValueError(f"Formato de regla no válido en {contexto}.")


def _leer_secuencia_entorno(valor_crudo: str, nombre_variable: str) -> tuple[EstadoPago | str, ...]:
    limpio = valor_crudo.strip()
    if not limpio:
        return ()
    tokens = [
        pieza.strip()
        for pieza in limpio.replace(",", ">").replace("|", ">").split(">")
        if pieza.strip()
    ]
    return tuple(_interpretar_paso(token, nombre_variable) for token in tokens)


def _leer_mapa_reglas_entorno(
    valor_crudo: str,
    nombre_variable: str,
) -> dict[str, tuple[EstadoPago | str, ...]]:
    limpio = valor_crudo.strip()
    if not limpio:
        return {}
    mapa: dict[str, tuple[EstadoPago | str, ...]] = {}
    pares = [bloque.strip() for bloque in limpio.replace(";", ",").split(",") if bloque.strip()]
    for par in pares:
        separador = ":" if ":" in par else ("=" if "=" in par else "")
        if not separador:
            raise ValueError(
                f"Entrada inválida '{par}' en {nombre_variable}; use el formato 'clave:estado'."
            )
        clave_raw, valor_raw = par.split(separador, maxsplit=1)
        clave = clave_raw.strip()
        if not clave:
            raise ValueError(f"Clave vacía detectada en {nombre_variable}.")
        mapa[clave] = _convertir_regla_a_tupla(valor_raw, f"{nombre_variable}[{clave}]")
    return mapa


class PasarelaSimuladaB:
    """Segunda implementación intercambiable de `PasarelaPago` (`simulada_b`, estilo PayUMock).

    Demuestra la independencia del contrato `PasarelaPago` (`ADR-004`, `EAC-02`):
    - Genera referencias propias `REF-B-0001-XXXX` con huella `blake2s` por orden y reserva.
    - Utiliza un modelo interno distinto basado en órdenes PayU (`state_pol` numérico `4`/`6`/`7`/`15`
      y `response_code_pol` `POL_*`).
    - Se controla mediante las mismas variables de entorno externas (`.env`) para sustituir
      `simulada_a` ↔ `simulada_b` con `0` archivos modificados en `src/backend/src/core/`.
    """

    def __init__(
        self,
        *,
        estado_defecto: EstadoPago | str = EstadoPago.aprobado,
        simular_falla: bool = False,
        estado_consulta: EstadoPago | str | None = None,
        secuencia_estados: Sequence[EstadoPago | str] = (),
        reglas_documento: Mapping[str, ReglaSimulacionPayU] | None = None,
        reglas_referencia: Mapping[str, ReglaSimulacionPayU] | None = None,
    ) -> None:
        self._lock = Lock()
        self._estado_defecto: EstadoPago = _interpretar_estado_base(
            estado_defecto,
            "estado_defecto",
        )
        self._simular_falla: bool = _asegurar_booleano(simular_falla, "simular_falla")
        self._estado_consulta: EstadoPago | str | None = self._validar_estado_consulta(
            estado_consulta
        )
        self._secuencia_estados: tuple[EstadoPago | str, ...] = (
            tuple(_interpretar_paso(paso, "secuencia_estados") for paso in secuencia_estados)
            if secuencia_estados
            else ()
        )
        self._reglas_dni: dict[str, tuple[EstadoPago | str, ...]] = {}
        if reglas_documento is not None:
            for dni, regla in reglas_documento.items():
                clave_dni = dni.strip()
                if not clave_dni:
                    raise ValueError("El documento en 'reglas_documento' no puede estar vacío.")
                self._reglas_dni[clave_dni] = _convertir_regla_a_tupla(
                    regla,
                    f"reglas_documento[{clave_dni}]",
                )

        self._reglas_codigo_tx: dict[str, tuple[EstadoPago | str, ...]] = {}
        if reglas_referencia is not None:
            for ref, regla in reglas_referencia.items():
                clave_ref = ref.strip()
                if not clave_ref:
                    raise ValueError("La referencia en 'reglas_referencia' no puede estar vacía.")
                self._reglas_codigo_tx[clave_ref] = _convertir_regla_a_tupla(
                    regla,
                    f"reglas_referencia[{clave_ref}]",
                )

        self._ultimo_order_id: int = 0
        self._ordenes_por_codigo: dict[str, _OrdenPagoPayU] = {}
        self._intentos_por_reserva: dict[UUID, int] = {}
        self._intentos_por_dni: dict[str, int] = {}
        self._consultas_por_codigo: dict[str, int] = {}
        self._reembolsos_por_llave: dict[str, ResultadoPago] = {}

    @classmethod
    def desde_entorno(cls, entorno: Mapping[str, str] | None = None) -> "PasarelaSimuladaB":
        """Construye `PasarelaSimuladaB` leyendo las variables de configuración externa."""
        fuente: Mapping[str, str] = os.environ if entorno is None else entorno
        estado_defecto_raw = fuente.get("PASARELA_ESTADO_DEFECTO", "aprobado").strip() or "aprobado"
        simular_falla = _leer_booleano_entorno(
            fuente.get("PASARELA_SIMULAR_FALLA", "false"),
            "PASARELA_SIMULAR_FALLA",
            defecto=False,
        )
        estado_consulta_raw = fuente.get("PASARELA_ESTADO_CONSULTA", "").strip()
        estado_consulta: EstadoPago | str | None = (
            _interpretar_paso(estado_consulta_raw, "PASARELA_ESTADO_CONSULTA")
            if estado_consulta_raw
            else None
        )
        secuencia = _leer_secuencia_entorno(
            fuente.get("PASARELA_SECUENCIA_ESTADOS", ""),
            "PASARELA_SECUENCIA_ESTADOS",
        )
        reglas_doc = _leer_mapa_reglas_entorno(
            fuente.get("PASARELA_REGLAS_DOCUMENTO", ""),
            "PASARELA_REGLAS_DOCUMENTO",
        )
        reglas_ref = _leer_mapa_reglas_entorno(
            fuente.get("PASARELA_REGLAS_REFERENCIA", ""),
            "PASARELA_REGLAS_REFERENCIA",
        )
        return cls(
            estado_defecto=estado_defecto_raw,
            simular_falla=simular_falla,
            estado_consulta=estado_consulta,
            secuencia_estados=secuencia,
            reglas_documento=reglas_doc,
            reglas_referencia=reglas_ref,
        )

    @property
    def simular_falla(self) -> bool:
        """Indica si la pasarela B simula actualmente indisponibilidad de comunicación."""
        with self._lock:
            return self._simular_falla

    def establecer_falla(self, activar: bool) -> None:
        """Activa o desactiva la simulación global de error de red (`POL_COMMUNICATION_ERROR`)."""
        bandera = _asegurar_booleano(activar, "activar")
        with self._lock:
            self._simular_falla = bandera

    def establecer_estado_defecto(self, estado: EstadoPago | str) -> None:
        """Cambia el estado inicial por defecto aplicado cuando no existen reglas específicas."""
        estado_valido = _interpretar_estado_base(estado, "estado_defecto")
        with self._lock:
            self._estado_defecto = estado_valido

    def establecer_estado_consulta(self, estado: EstadoPago | str | None) -> None:
        """Configura el resultado por defecto al consultar órdenes en estado `POL_PENDING`."""
        estado_valido = self._validar_estado_consulta(estado)
        with self._lock:
            self._estado_consulta = estado_valido

    def configurar_secuencia_estados(self, secuencia: Sequence[EstadoPago | str]) -> None:
        """Define la secuencia de estados simulados por reserva en `iniciar_pago`."""
        secuencia_valida = (
            tuple(_interpretar_paso(paso, "secuencia_estados") for paso in secuencia)
            if secuencia
            else ()
        )
        with self._lock:
            self._secuencia_estados = secuencia_valida
            self._intentos_por_reserva.clear()

    def configurar_regla_documento(
        self,
        documento: str,
        regla: ReglaSimulacionPayU,
    ) -> None:
        """Registra una regla o secuencia de simulación asociada al documento del comprador."""
        clave = documento.strip()
        if not clave:
            raise ValueError("El documento para la regla de simulación no puede estar vacío.")
        secuencia = _convertir_regla_a_tupla(regla, f"reglas_documento[{clave}]")
        with self._lock:
            self._reglas_dni[clave] = secuencia
            self._intentos_por_dni.pop(clave, None)

    def configurar_regla_referencia(
        self,
        referencia_externa: str,
        regla: ReglaSimulacionPayU,
    ) -> None:
        """Registra una regla o secuencia de consulta asociada a una referencia externa."""
        clave = referencia_externa.strip()
        if not clave:
            raise ValueError("La referencia externa para la regla no puede estar vacía.")
        secuencia = _convertir_regla_a_tupla(regla, f"reglas_referencia[{clave}]")
        with self._lock:
            self._reglas_codigo_tx[clave] = secuencia
            self._consultas_por_codigo.pop(clave, None)

    def registrar_transaccion_existente(
        self,
        *,
        referencia_externa: str,
        reserva_id: UUID,
        monto_cop: Decimal,
        estado: EstadoPago,
        comprador_documento: str = "0000000000",
        comprador_correo: str = "demo@ucaldas.edu.co",
        descripcion: str = "Orden semilla",
    ) -> None:
        """Carga en memoria una orden preexistente para consultas o reembolsos de datos demo."""
        codigo = _exigir_texto(
            referencia_externa,
            "La referencia externa de la orden preexistente no puede estar vacía.",
        )
        reserva_obj: object = reserva_id
        if not isinstance(reserva_obj, UUID):
            raise ValidacionDominioError("El identificador de reserva debe ser un UUID válido.")
        estado_obj: object = estado
        if not isinstance(estado_obj, EstadoPago):
            raise ValidacionDominioError("El estado de la orden preexistente no es válido.")
        monto = _exigir_monto_entero_positivo(monto_cop)
        state_pol, response_code = _DOMINIO_A_POL[estado_obj]
        with self._lock:
            self._ultimo_order_id += 1
            self._ordenes_por_codigo[codigo] = _OrdenPagoPayU(
                order_id=self._ultimo_order_id,
                transaction_code=codigo,
                reference_sale=str(reserva_obj),
                tx_value_cop=monto,
                buyer_dni=comprador_documento.strip() or "0000000000",
                buyer_email=comprador_correo.strip() or "demo@ucaldas.edu.co",
                description=descripcion.strip() or "Orden semilla",
                state_pol=state_pol,
                response_code_pol=response_code,
            )

    def limpiar_reglas(self) -> None:
        """Limpia las reglas y contadores de simulación conservando las órdenes ya creadas."""
        with self._lock:
            self._simular_falla = False
            self._estado_consulta = None
            self._secuencia_estados = ()
            self._reglas_dni.clear()
            self._reglas_codigo_tx.clear()
            self._intentos_por_reserva.clear()
            self._intentos_por_dni.clear()
            self._consultas_por_codigo.clear()

    def nombre_proveedor(self) -> str:
        """Retorna el identificador estable de la segunda pasarela simulada (`simulada_b`)."""
        return PROVEEDOR_PASARELA_B

    def iniciar_pago(self, solicitud: SolicitudCobro) -> ResultadoPago:
        """Inicia una orden de pago simulada estilo PayUMock con formato propio `REF-B-*`."""
        reserva_id, monto_cop, dni, email, descripcion = _desempacar_solicitud(solicitud)
        with self._lock:
            decision = self._decidir_resultado_cobro(reserva_id=reserva_id, dni=dni)
            if not isinstance(decision, EstadoPago):
                raise PasarelaPagoError(
                    "Error de comunicación simulado (POL_COMMUNICATION_ERROR) en PasarelaSimuladaB."
                )

            order_id, codigo_tx = self._emitir_codigo_transaccion_b(reserva_id)
            state_pol, response_code = _DOMINIO_A_POL[decision]
            self._ordenes_por_codigo[codigo_tx] = _OrdenPagoPayU(
                order_id=order_id,
                transaction_code=codigo_tx,
                reference_sale=str(reserva_id),
                tx_value_cop=monto_cop,
                buyer_dni=dni,
                buyer_email=email,
                description=descripcion,
                state_pol=state_pol,
                response_code_pol=response_code,
            )
            return ResultadoPago(
                estado=decision,
                proveedor_pasarela=PROVEEDOR_PASARELA_B,
                referencia_externa=codigo_tx,
                detalle=(
                    f"[PayUMock] state_pol={state_pol} ({response_code}) "
                    f"order={order_id} ref={codigo_tx}."
                ),
            )

    def consultar_estado(self, referencia_externa: str) -> ResultadoPago:
        """Consulta el estado actual de una orden en `PasarelaSimuladaB` traduciendo `state_pol`."""
        codigo_tx = _exigir_texto(
            referencia_externa,
            "La referencia externa a consultar no puede estar vacía.",
        )
        with self._lock:
            if self._simular_falla:
                raise PasarelaPagoError(
                    "Error de comunicación simulado al consultar estado en PasarelaSimuladaB."
                )

            orden = self._ordenes_por_codigo.get(codigo_tx)
            if orden is not None and orden.state_pol == _CODIGO_POL_REEMBOLSADO[0]:
                raise PasarelaPagoError(
                    f"La orden '{codigo_tx}' ya figura en estado POL_REFUNDED en PasarelaSimuladaB."
                )

            if codigo_tx in self._reglas_codigo_tx:
                paso_ref = self._avanzar_cursor(
                    secuencia=self._reglas_codigo_tx[codigo_tx],
                    contadores=self._consultas_por_codigo,
                    clave=codigo_tx,
                )
                if not isinstance(paso_ref, EstadoPago):
                    raise PasarelaPagoError(
                        f"Timeout simulado al consultar la orden '{codigo_tx}' en PasarelaSimuladaB."
                    )
                state_pol, response_code = _DOMINIO_A_POL[paso_ref]
                if orden is not None:
                    orden.state_pol = state_pol
                    orden.response_code_pol = response_code
                return ResultadoPago(
                    estado=paso_ref,
                    proveedor_pasarela=PROVEEDOR_PASARELA_B,
                    referencia_externa=codigo_tx,
                    detalle=(
                        f"[PayUMock] Consulta state_pol={state_pol} "
                        f"({response_code}) ref={codigo_tx}."
                    ),
                )

            if orden is not None:
                estado_dominio = _STATE_POL_A_DOMINIO[orden.state_pol]
                if estado_dominio is EstadoPago.pendiente and self._estado_consulta is not None:
                    if not isinstance(self._estado_consulta, EstadoPago):
                        raise PasarelaPagoError(
                            "Falla técnica simulada al consultar orden pendiente en PasarelaSimuladaB."
                        )
                    nuevo_pol, nuevo_codigo = _DOMINIO_A_POL[self._estado_consulta]
                    orden.state_pol = nuevo_pol
                    orden.response_code_pol = nuevo_codigo
                    estado_dominio = self._estado_consulta
                return ResultadoPago(
                    estado=estado_dominio,
                    proveedor_pasarela=PROVEEDOR_PASARELA_B,
                    referencia_externa=codigo_tx,
                    detalle=(
                        f"[PayUMock] Consulta state_pol={orden.state_pol} "
                        f"({orden.response_code_pol}) ref={codigo_tx}."
                    ),
                )

            estado_resuelto = self._resolver_consulta_externa()
            pol_ext, cod_ext = _DOMINIO_A_POL[estado_resuelto]
            return ResultadoPago(
                estado=estado_resuelto,
                proveedor_pasarela=PROVEEDOR_PASARELA_B,
                referencia_externa=codigo_tx,
                detalle=f"[PayUMock] Consulta state_pol={pol_ext} ({cod_ext}) ref={codigo_tx}.",
            )

    def solicitar_reembolso(
        self,
        referencia_externa: str,
        monto_cop: Decimal,
        clave_idempotencia: str,
    ) -> ResultadoPago:
        """Procesa de manera idempotente el reembolso (`POL_REFUNDED`) en `PasarelaSimuladaB`."""
        codigo_tx = _exigir_texto(
            referencia_externa,
            "La referencia externa para el reembolso no puede estar vacía.",
        )
        monto = _exigir_monto_entero_positivo(monto_cop)
        llave = _exigir_texto(
            clave_idempotencia,
            "La clave de idempotencia del reembolso no puede estar vacía.",
        )

        with self._lock:
            if self._simular_falla:
                raise PasarelaPagoError(
                    "Error de comunicación simulado al solicitar reembolso en PasarelaSimuladaB."
                )

            existente = self._reembolsos_por_llave.get(llave)
            if existente is not None:
                if existente.referencia_externa != codigo_tx:
                    raise PasarelaPagoError(
                        "La clave de idempotencia ya está asociada a otra orden en PasarelaSimuladaB."
                    )
                return existente

            orden = self._ordenes_por_codigo.get(codigo_tx)
            state_reembolso, codigo_reembolso = _CODIGO_POL_REEMBOLSADO
            if orden is not None:
                if orden.state_pol == _CODIGO_POL_RECHAZADO[0]:
                    raise PasarelaPagoError(
                        f"No se admite reembolso para la orden rechazada '{codigo_tx}'."
                    )
                if orden.tx_value_cop != monto:
                    raise PasarelaPagoError(
                        f"El monto solicitado para reembolso no coincide con la orden '{codigo_tx}'."
                    )
                orden.state_pol = state_reembolso
                orden.response_code_pol = codigo_reembolso
            else:
                self._ultimo_order_id += 1
                self._ordenes_por_codigo[codigo_tx] = _OrdenPagoPayU(
                    order_id=self._ultimo_order_id,
                    transaction_code=codigo_tx,
                    reference_sale="reembolso-externo",
                    tx_value_cop=monto,
                    buyer_dni="0000000000",
                    buyer_email="reembolso@ucaldas.edu.co",
                    description="Reembolso idempotente",
                    state_pol=state_reembolso,
                    response_code_pol=codigo_reembolso,
                )

            respuesta = ResultadoPago(
                estado=EstadoPago.reembolsado,
                proveedor_pasarela=PROVEEDOR_PASARELA_B,
                referencia_externa=codigo_tx,
                detalle=(
                    f"[PayUMock] Reembolso state_pol={state_reembolso} "
                    f"({codigo_reembolso}) ref={codigo_tx}."
                ),
            )
            self._reembolsos_por_llave[llave] = respuesta
            return respuesta

    @staticmethod
    def _validar_estado_consulta(valor: EstadoPago | str | None) -> EstadoPago | str | None:
        if valor is None:
            return None
        if isinstance(valor, EstadoPago):
            return _interpretar_paso(valor, "estado_consulta")
        candidato: object = valor
        if not isinstance(candidato, str):
            raise ValueError("El parámetro 'estado_consulta' debe ser texto o EstadoPago.")
        if not candidato.strip():
            return None
        return _interpretar_paso(candidato, "estado_consulta")

    def _emitir_codigo_transaccion_b(self, reserva_id: UUID) -> tuple[int, str]:
        while True:
            self._ultimo_order_id += 1
            order_id = self._ultimo_order_id
            huella = hashlib.blake2s(
                f"{order_id}:{reserva_id}".encode(),
                digest_size=2,
            ).hexdigest().upper()
            codigo = f"{_PREFIJO_REFERENCIA_B}{order_id:04d}-{huella}"
            if codigo not in self._ordenes_por_codigo:
                return order_id, codigo

    def _decidir_resultado_cobro(self, *, reserva_id: UUID, dni: str) -> EstadoPago | str:
        if self._simular_falla:
            return _ACCION_ERROR_COMUNICACION
        if dni in self._reglas_dni:
            return self._avanzar_cursor(
                secuencia=self._reglas_dni[dni],
                contadores=self._intentos_por_dni,
                clave=dni,
            )
        if self._secuencia_estados:
            return self._avanzar_cursor(
                secuencia=self._secuencia_estados,
                contadores=self._intentos_por_reserva,
                clave=reserva_id,
            )
        return self._estado_defecto

    def _resolver_consulta_externa(self) -> EstadoPago:
        if self._estado_consulta is None:
            return EstadoPago.pendiente
        if not isinstance(self._estado_consulta, EstadoPago):
            raise PasarelaPagoError(
                "Falla técnica simulada al consultar referencia externa en PasarelaSimuladaB."
            )
        return self._estado_consulta

    @staticmethod
    def _avanzar_cursor[K](
        *,
        secuencia: tuple[EstadoPago | str, ...],
        contadores: dict[K, int],
        clave: K,
    ) -> EstadoPago | str:
        posicion = contadores.get(clave, 0)
        indice = min(posicion, len(secuencia) - 1)
        contadores[clave] = posicion + 1
        return secuencia[indice]


if TYPE_CHECKING:

    def _verificar_puerto_b(adaptador: PasarelaSimuladaB) -> PasarelaPago:
        return adaptador
