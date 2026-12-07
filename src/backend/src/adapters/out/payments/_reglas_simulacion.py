"""Motor interno compartido de parseo `.env`, validación y cursores de simulación (ADR-004)."""

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Final
from uuid import UUID

from ....core.domain import EstadoPago, PasarelaPagoError, ValidacionDominioError
from ....core.ports.out import SolicitudCobro

PASO_FALLA_TECNICA: Final[str] = "falla"

ESTADOS_INICIALES_PERMITIDOS: Final[frozenset[EstadoPago]] = frozenset(
    {
        EstadoPago.aprobado,
        EstadoPago.rechazado,
        EstadoPago.pendiente,
    }
)

ESTADOS_FINALES_CONSULTA: Final[frozenset[EstadoPago]] = frozenset(
    {
        EstadoPago.aprobado,
        EstadoPago.rechazado,
    }
)

_VALORES_BOOL_VERDADERO: Final[frozenset[str]] = frozenset(
    {"1", "true", "si", "sí", "yes", "on"}
)
_VALORES_BOOL_FALSO: Final[frozenset[str]] = frozenset({"0", "false", "no", "off", ""})

type EntradaReglaSimulacion = EstadoPago | str | Sequence[EstadoPago | str]


def validar_booleano(valor: bool, nombre_parametro: str) -> bool:
    """Verifica que el parámetro recibido sea estrictamente un booleano."""
    candidato: object = valor
    if not isinstance(candidato, bool):
        raise ValueError(f"El parámetro '{nombre_parametro}' debe ser un valor booleano.")
    return valor


def parsear_booleano_entorno(valor: str, nombre_variable: str, defecto: bool = False) -> bool:
    """Convierte el texto de una variable de entorno booleana ('true'/'false')."""
    normalizado = valor.strip().lower()
    if not normalizado:
        return defecto
    if normalizado in _VALORES_BOOL_VERDADERO:
        return True
    if normalizado in _VALORES_BOOL_FALSO:
        return False
    raise ValueError(f"La variable de entorno {nombre_variable} debe ser 'true' o 'false'.")


def validar_texto_no_vacio(valor: str, mensaje_error: str) -> str:
    """Valida que una cadena obligatoria no sea vacía ni de tipo distinto a `str`."""
    candidato: object = valor
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError(mensaje_error)
    return candidato.strip()


def validar_uuid(valor: UUID, mensaje_error: str) -> UUID:
    """Valida que un identificador corresponda a una instancia de `UUID`."""
    candidato: object = valor
    if not isinstance(candidato, UUID):
        raise ValidacionDominioError(mensaje_error)
    return valor


def validar_estado_pago(valor: EstadoPago, mensaje_error: str) -> EstadoPago:
    """Valida que el valor recibido sea un miembro de `EstadoPago`."""
    candidato: object = valor
    if not isinstance(candidato, EstadoPago):
        raise ValidacionDominioError(mensaje_error)
    return valor


def validar_monto_cop(monto_cop: Decimal) -> Decimal:
    """Valida que el monto en pesos colombianos sea un entero finito estrictamente positivo."""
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


def validar_solicitud_cobro(
    solicitud: SolicitudCobro,
) -> tuple[UUID, Decimal, str, str, str]:
    """Valida y extrae los campos puros de dominio de `SolicitudCobro`."""
    candidato: object = solicitud
    if not isinstance(candidato, SolicitudCobro):
        raise ValidacionDominioError("La solicitud de cobro enviada a la pasarela no es válida.")
    reserva_id = validar_uuid(
        solicitud.reserva_id,
        "El identificador de reserva en el cobro debe ser un UUID.",
    )
    monto_cop = validar_monto_cop(solicitud.monto_cop)
    documento = validar_texto_no_vacio(
        solicitud.comprador_documento,
        "El documento del comprador es obligatorio para iniciar el pago.",
    )
    correo = validar_texto_no_vacio(
        solicitud.comprador_correo,
        "El correo del comprador es obligatorio para iniciar el pago.",
    )
    descripcion = validar_texto_no_vacio(
        solicitud.descripcion,
        "La descripción del cobro es obligatoria para iniciar el pago.",
    )
    return reserva_id, monto_cop, documento, correo, descripcion


def normalizar_estado_inicial(valor: EstadoPago | str, origen: str) -> EstadoPago:
    """Normaliza un estado inicial de cobro ('aprobado', 'rechazado' o 'pendiente')."""
    candidato: object = valor
    if isinstance(candidato, EstadoPago):
        if candidato in ESTADOS_INICIALES_PERMITIDOS:
            return candidato
        raise ValueError(
            f"El estado configurado en {origen} debe ser 'aprobado', 'rechazado' o 'pendiente'."
        )
    if isinstance(candidato, str):
        texto = candidato.strip().lower()
        for estado in ESTADOS_INICIALES_PERMITIDOS:
            if estado.value == texto:
                return estado
    raise ValueError(
        f"El estado configurado en {origen} debe ser 'aprobado', 'rechazado' o 'pendiente'."
    )


def normalizar_paso_simulacion(valor: object, origen: str) -> EstadoPago | str:
    """Normaliza un paso de regla o secuencia ('aprobado', 'rechazado', 'pendiente' o 'falla')."""
    if isinstance(valor, EstadoPago):
        if valor in ESTADOS_INICIALES_PERMITIDOS:
            return valor
        raise ValueError(
            f"El paso en {origen} debe ser 'aprobado', 'rechazado', 'pendiente' o 'falla'."
        )
    if isinstance(valor, str):
        texto = valor.strip().lower()
        if texto in {"falla", "error", "timeout"}:
            return PASO_FALLA_TECNICA
        for estado in ESTADOS_INICIALES_PERMITIDOS:
            if estado.value == texto:
                return estado
    raise ValueError(
        f"El paso en {origen} debe ser 'aprobado', 'rechazado', 'pendiente' o 'falla'."
    )


def normalizar_estado_consulta(valor: EstadoPago | str | None, origen: str) -> EstadoPago | str | None:
    """Normaliza el estado opcional configurado para consultas de pagos pendientes."""
    if valor is None:
        return None
    if isinstance(valor, EstadoPago):
        return normalizar_paso_simulacion(valor, origen)
    candidato: object = valor
    if not isinstance(candidato, str):
        raise ValueError(f"El parámetro '{origen}' debe ser texto o EstadoPago.")
    if not candidato.strip():
        return None
    return normalizar_paso_simulacion(candidato, origen)


def normalizar_secuencia_regla(
    regla: EntradaReglaSimulacion,
    origen: str,
) -> tuple[EstadoPago | str, ...]:
    """Convierte una regla individual o secuencia (`>` / `|` / colección) en tupla inmutable."""
    candidato: object = regla
    if isinstance(candidato, EstadoPago):
        return (normalizar_paso_simulacion(candidato, origen),)
    if isinstance(candidato, str):
        texto = candidato.strip()
        if not texto:
            raise ValueError(f"La regla de simulación en {origen} no puede estar vacía.")
        partes = [
            fragmento.strip()
            for fragmento in texto.replace("|", ">").split(">")
            if fragmento.strip()
        ]
        if not partes:
            raise ValueError(f"La regla de simulación en {origen} no contiene estados válidos.")
        return tuple(normalizar_paso_simulacion(parte, origen) for parte in partes)
    if isinstance(candidato, Sequence):
        elementos: list[object] = list(candidato)
        if not elementos:
            raise ValueError(f"La secuencia de simulación en {origen} no puede estar vacía.")
        return tuple(normalizar_paso_simulacion(item, origen) for item in elementos)
    raise ValueError(f"Formato de regla no válido en {origen}.")


def parsear_secuencia_entorno(valor_crudo: str, nombre_variable: str) -> tuple[EstadoPago | str, ...]:
    """Parsea `PASARELA_SECUENCIA_ESTADOS` admitiendo separadores `>`, `,` o `|`."""
    limpio = valor_crudo.strip()
    if not limpio:
        return ()
    partes = [
        item.strip()
        for item in limpio.replace(",", ">").replace("|", ">").split(">")
        if item.strip()
    ]
    return tuple(normalizar_paso_simulacion(parte, nombre_variable) for parte in partes)


def parsear_mapa_reglas_entorno(
    valor_crudo: str,
    nombre_variable: str,
) -> dict[str, tuple[EstadoPago | str, ...]]:
    """Parsea mapas `clave:regla1>regla2,otra:regla` desde variables de entorno."""
    limpio = valor_crudo.strip()
    if not limpio:
        return {}
    resultado: dict[str, tuple[EstadoPago | str, ...]] = {}
    entradas = [bloque.strip() for bloque in limpio.replace(";", ",").split(",") if bloque.strip()]
    for entrada in entradas:
        separador = ":" if ":" in entrada else ("=" if "=" in entrada else "")
        if not separador:
            raise ValueError(
                f"Entrada inválida '{entrada}' en {nombre_variable}; use el formato 'clave:estado'."
            )
        clave_cruda, regla_cruda = entrada.split(separador, maxsplit=1)
        clave = clave_cruda.strip()
        if not clave:
            raise ValueError(f"Clave vacía detectada en {nombre_variable}.")
        resultado[clave] = normalizar_secuencia_regla(
            regla_cruda,
            f"{nombre_variable}[{clave}]",
        )
    return resultado


@dataclass(frozen=True)
class ConfiguracionSimulacionPasarela:
    """Configuración normalizada de simulación leída desde entorno o parámetros de construcción."""

    estado_defecto: EstadoPago
    simular_falla: bool
    estado_consulta: EstadoPago | str | None
    secuencia_estados: tuple[EstadoPago | str, ...]
    reglas_documento: dict[str, tuple[EstadoPago | str, ...]]
    reglas_referencia: dict[str, tuple[EstadoPago | str, ...]]
    simular_falla_reembolso: bool = False
    referencias_falla_reembolso: tuple[str, ...] = ()

    @classmethod
    def desde_entorno(
        cls,
        entorno: Mapping[str, str] | None = None,
    ) -> "ConfiguracionSimulacionPasarela":
        """Lee y valida las variables `PASARELA_*` desde el diccionario dado o `os.environ`."""
        fuente: Mapping[str, str] = os.environ if entorno is None else entorno
        estado_defecto_raw = fuente.get("PASARELA_ESTADO_DEFECTO", "aprobado").strip() or "aprobado"
        simular_falla = parsear_booleano_entorno(
            fuente.get("PASARELA_SIMULAR_FALLA", "false"),
            "PASARELA_SIMULAR_FALLA",
            defecto=False,
        )
        estado_consulta = normalizar_estado_consulta(
            fuente.get("PASARELA_ESTADO_CONSULTA", ""),
            "PASARELA_ESTADO_CONSULTA",
        )
        secuencia = parsear_secuencia_entorno(
            fuente.get("PASARELA_SECUENCIA_ESTADOS", ""),
            "PASARELA_SECUENCIA_ESTADOS",
        )
        reglas_doc = parsear_mapa_reglas_entorno(
            fuente.get("PASARELA_REGLAS_DOCUMENTO", ""),
            "PASARELA_REGLAS_DOCUMENTO",
        )
        reglas_ref = parsear_mapa_reglas_entorno(
            fuente.get("PASARELA_REGLAS_REFERENCIA", ""),
            "PASARELA_REGLAS_REFERENCIA",
        )
        simular_falla_reembolso = parsear_booleano_entorno(
            fuente.get("PASARELA_SIMULAR_FALLA_REEMBOLSO", "false"),
            "PASARELA_SIMULAR_FALLA_REEMBOLSO",
            defecto=False,
        )
        refs_raw = fuente.get("PASARELA_REEMBOLSO_FALLA_REFERENCIAS", "")
        referencias_falla_reembolso = tuple(
            item.strip() for item in refs_raw.replace(";", ",").split(",") if item.strip()
        )
        return cls(
            estado_defecto=normalizar_estado_inicial(
                estado_defecto_raw,
                "PASARELA_ESTADO_DEFECTO",
            ),
            simular_falla=simular_falla,
            estado_consulta=estado_consulta,
            secuencia_estados=secuencia,
            reglas_documento=reglas_doc,
            reglas_referencia=reglas_ref,
            simular_falla_reembolso=simular_falla_reembolso,
            referencias_falla_reembolso=referencias_falla_reembolso,
        )


class MotorReglasSimulacion:
    """Administra reglas dinámicas y cursores de simulación compartidos por los adaptadores."""

    def __init__(
        self,
        *,
        estado_defecto: EstadoPago | str = EstadoPago.aprobado,
        simular_falla: bool = False,
        estado_consulta: EstadoPago | str | None = None,
        secuencia_estados: Sequence[EstadoPago | str] = (),
        reglas_documento: Mapping[str, EntradaReglaSimulacion] | None = None,
        reglas_referencia: Mapping[str, EntradaReglaSimulacion] | None = None,
    ) -> None:
        self._estado_defecto: EstadoPago = normalizar_estado_inicial(
            estado_defecto,
            "estado_defecto",
        )
        self._simular_falla: bool = validar_booleano(simular_falla, "simular_falla")
        self._estado_consulta: EstadoPago | str | None = normalizar_estado_consulta(
            estado_consulta,
            "estado_consulta",
        )
        self._secuencia_estados: tuple[EstadoPago | str, ...] = (
            tuple(
                normalizar_paso_simulacion(paso, "secuencia_estados")
                for paso in secuencia_estados
            )
            if secuencia_estados
            else ()
        )
        self._reglas_documento: dict[str, tuple[EstadoPago | str, ...]] = {}
        if reglas_documento is not None:
            for doc, regla in reglas_documento.items():
                clave_doc = doc.strip()
                if not clave_doc:
                    raise ValueError("El documento en 'reglas_documento' no puede estar vacío.")
                self._reglas_documento[clave_doc] = normalizar_secuencia_regla(
                    regla,
                    f"reglas_documento[{clave_doc}]",
                )

        self._reglas_referencia: dict[str, tuple[EstadoPago | str, ...]] = {}
        if reglas_referencia is not None:
            for ref, regla in reglas_referencia.items():
                clave_ref = ref.strip()
                if not clave_ref:
                    raise ValueError("La referencia en 'reglas_referencia' no puede estar vacía.")
                self._reglas_referencia[clave_ref] = normalizar_secuencia_regla(
                    regla,
                    f"reglas_referencia[{clave_ref}]",
                )

        self._cursores_reserva: dict[UUID, int] = {}
        self._cursores_documento: dict[str, int] = {}
        self._cursores_referencia: dict[str, int] = {}
        self._estados_finales_externos: dict[str, EstadoPago] = {}

    @classmethod
    def desde_configuracion(
        cls,
        config: ConfiguracionSimulacionPasarela,
    ) -> "MotorReglasSimulacion":
        """Crea el motor a partir de una `ConfiguracionSimulacionPasarela` ya parseada."""
        return cls(
            estado_defecto=config.estado_defecto,
            simular_falla=config.simular_falla,
            estado_consulta=config.estado_consulta,
            secuencia_estados=config.secuencia_estados,
            reglas_documento=config.reglas_documento,
            reglas_referencia=config.reglas_referencia,
        )

    @property
    def simular_falla(self) -> bool:
        """Retorna si la simulación global de falla técnica está activa."""
        return self._simular_falla

    def establecer_falla(self, activar: bool) -> None:
        """Activa o desactiva la simulación global de falla técnica."""
        self._simular_falla = validar_booleano(activar, "activar")

    def establecer_estado_defecto(self, estado: EstadoPago | str) -> None:
        """Actualiza el estado por defecto retornado en `iniciar_pago`."""
        self._estado_defecto = normalizar_estado_inicial(estado, "estado_defecto")

    def establecer_estado_consulta(self, estado: EstadoPago | str | None) -> None:
        """Actualiza el estado por defecto retornado al consultar pagos pendientes."""
        self._estado_consulta = normalizar_estado_consulta(estado, "estado_consulta")

    def configurar_secuencia_estados(self, secuencia: Sequence[EstadoPago | str]) -> None:
        """Define la secuencia de pasos por reserva en `iniciar_pago` y reinicia sus cursores."""
        self._secuencia_estados = (
            tuple(normalizar_paso_simulacion(paso, "secuencia_estados") for paso in secuencia)
            if secuencia
            else ()
        )
        self._cursores_reserva.clear()

    def configurar_regla_documento(self, documento: str, regla: EntradaReglaSimulacion) -> None:
        """Registra o reemplaza una regla de simulación por documento de comprador."""
        clave = documento.strip()
        if not clave:
            raise ValueError("El documento para la regla de simulación no puede estar vacío.")
        self._reglas_documento[clave] = normalizar_secuencia_regla(
            regla,
            f"reglas_documento[{clave}]",
        )
        self._cursores_documento.pop(clave, None)

    def configurar_regla_referencia(
        self,
        referencia_externa: str,
        regla: EntradaReglaSimulacion,
    ) -> None:
        """Registra o reemplaza una regla de simulación para `consultar_estado` por referencia."""
        clave = referencia_externa.strip()
        if not clave:
            raise ValueError("La referencia externa para la regla no puede estar vacía.")
        self._reglas_referencia[clave] = normalizar_secuencia_regla(
            regla,
            f"reglas_referencia[{clave}]",
        )
        self._cursores_referencia.pop(clave, None)
        self._estados_finales_externos.pop(clave, None)

    def descartar_estado_externo(self, referencia_externa: str) -> None:
        """Limpia el estado consolidado externo cuando la referencia pasa a tener registro propio."""
        self._estados_finales_externos.pop(referencia_externa, None)

    def limpiar_reglas(self) -> None:
        """Restablece reglas dinámicas y cursores sin alterar las transacciones de la pasarela."""
        self._simular_falla = False
        self._estado_consulta = None
        self._secuencia_estados = ()
        self._reglas_documento.clear()
        self._reglas_referencia.clear()
        self._cursores_reserva.clear()
        self._cursores_documento.clear()
        self._cursores_referencia.clear()
        self._estados_finales_externos.clear()

    def resolver_cobro(
        self,
        *,
        reserva_id: UUID,
        documento: str,
        mensaje_falla: str,
    ) -> EstadoPago:
        """Determina el `EstadoPago` de un cobro nuevo o lanza `PasarelaPagoError` si corresponde."""
        paso = self._seleccionar_paso_cobro(reserva_id=reserva_id, documento=documento)
        if not isinstance(paso, EstadoPago):
            raise PasarelaPagoError(mensaje_falla)
        return paso

    def resolver_consulta(
        self,
        *,
        referencia: str,
        estado_registrado: EstadoPago | None,
        mensaje_falla_global: str,
        mensaje_falla_referencia: str,
        mensaje_falla_consulta: str,
    ) -> EstadoPago:
        """Resuelve el estado al consultar una referencia sin sobrescribir estados ya resueltos."""
        if self._simular_falla:
            raise PasarelaPagoError(mensaje_falla_global)

        # Una transacción ya resuelta (aprobado o rechazado) nunca se sobrescribe por reglas.
        if estado_registrado in ESTADOS_FINALES_CONSULTA:
            return estado_registrado

        if estado_registrado is None and referencia in self._estados_finales_externos:
            return self._estados_finales_externos[referencia]

        if referencia in self._reglas_referencia:
            paso_ref = self._consumir_regla(
                secuencia=self._reglas_referencia[referencia],
                cursores=self._cursores_referencia,
                clave=referencia,
            )
            if not isinstance(paso_ref, EstadoPago):
                raise PasarelaPagoError(mensaje_falla_referencia)
            if estado_registrado is None and paso_ref in ESTADOS_FINALES_CONSULTA:
                self._estados_finales_externos[referencia] = paso_ref
            return paso_ref

        if self._estado_consulta is not None:
            if not isinstance(self._estado_consulta, EstadoPago):
                raise PasarelaPagoError(mensaje_falla_consulta)
            if estado_registrado is None and self._estado_consulta in ESTADOS_FINALES_CONSULTA:
                self._estados_finales_externos[referencia] = self._estado_consulta
            return self._estado_consulta

        return EstadoPago.pendiente

    def _seleccionar_paso_cobro(self, *, reserva_id: UUID, documento: str) -> EstadoPago | str:
        if self._simular_falla:
            return PASO_FALLA_TECNICA
        if documento in self._reglas_documento:
            return self._consumir_regla(
                secuencia=self._reglas_documento[documento],
                cursores=self._cursores_documento,
                clave=documento,
            )
        if self._secuencia_estados:
            return self._consumir_regla(
                secuencia=self._secuencia_estados,
                cursores=self._cursores_reserva,
                clave=reserva_id,
            )
        return self._estado_defecto

    @staticmethod
    def _consumir_regla[K](
        *,
        secuencia: tuple[EstadoPago | str, ...],
        cursores: dict[K, int],
        clave: K,
    ) -> EstadoPago | str:
        cursor_actual = cursores.get(clave, 0)
        indice = min(cursor_actual, len(secuencia) - 1)
        cursores[clave] = cursor_actual + 1
        return secuencia[indice]
