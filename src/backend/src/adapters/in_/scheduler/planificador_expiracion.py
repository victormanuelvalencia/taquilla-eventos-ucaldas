"""Adaptador de entrada periódico para expirar reservas vencidas en modo reloj de sistema (CU-09)."""

import logging
import threading
from typing import Final

from ....core.ports.in_ import LiberarReservasYCerrarVentasPort, ResultadoExpiracionReservas

INTERVALO_EXPIRACION_SEGUNDOS_DEFECTO: Final[int] = 30

_logger = logging.getLogger(__name__)


def _validar_intervalo_segundos(intervalo_segundos: int) -> int:
    candidato: object = intervalo_segundos
    if isinstance(candidato, bool) or not isinstance(candidato, int) or candidato < 1:
        raise ValueError(
            "El intervalo de expiración de reservas debe ser un número entero mayor o igual a 1 segundo."
        )
    return intervalo_segundos


class PlanificadorExpiracion:
    """Ejecuta periódicamente `LiberarReservasYCerrarVentasPort` en segundo plano (ADR-001, ADR-003).

    Se activa exclusivamente cuando `RELOJ_MODO=sistema` durante el ciclo de vida (`lifespan`)
    de FastAPI. Utiliza un hilo daemon con `threading.Event` para no bloquear el loop asíncrono
    del servidor HTTP y garantizar apagado limpio mediante `detener()`.
    """

    def __init__(
        self,
        liberar_reservas: LiberarReservasYCerrarVentasPort,
        intervalo_segundos: int = INTERVALO_EXPIRACION_SEGUNDOS_DEFECTO,
    ) -> None:
        self._liberar_reservas = liberar_reservas
        self._intervalo_segundos = _validar_intervalo_segundos(intervalo_segundos)
        self._evento_detencion = threading.Event()
        self._lock = threading.Lock()
        self._hilo: threading.Thread | None = None

    @property
    def intervalo_segundos(self) -> int:
        """Retorna el intervalo en segundos configurado entre ciclos de verificación."""
        return self._intervalo_segundos

    @property
    def esta_activo(self) -> bool:
        """Indica si el hilo en segundo plano del planificador se encuentra en ejecución."""
        with self._lock:
            return self._hilo is not None and self._hilo.is_alive()

    def iniciar(self) -> None:
        """Inicia el ciclo periódico en un hilo daemon de forma idempotente."""
        with self._lock:
            if self._hilo is not None and self._hilo.is_alive():
                return
            self._evento_detencion.clear()
            self._hilo = threading.Thread(
                target=self._bucle_ejecucion,
                name="planificador-expiracion-reservas",
                daemon=True,
            )
            self._hilo.start()
            _logger.info(
                "PlanificadorExpiracion iniciado con intervalo de %s s.",
                self._intervalo_segundos,
            )

    def detener(self, timeout_segundos: float = 5.0) -> None:
        """Señaliza el apagado limpio del planificador y espera la finalización del hilo."""
        with self._lock:
            hilo = self._hilo
            self._evento_detencion.set()
        if hilo is not None and hilo.is_alive():
            hilo.join(timeout=timeout_segundos)
        with self._lock:
            self._hilo = None
            _logger.info("PlanificadorExpiracion detenido.")

    def ejecutar_ciclo(self) -> ResultadoExpiracionReservas | None:
        """Ejecuta una iteración de expiración capturando errores para no derribar el servidor."""
        try:
            resultado = self._liberar_reservas.ejecutar()
        except Exception:
            _logger.exception(
                "Error al ejecutar el ciclo periódico de expiración de reservas vencidas."
            )
            return None

        if resultado.reservas_vencidas > 0:
            _logger.info(
                "PlanificadorExpiracion marcó %s reserva(s) como vencida(s) a las %s.",
                resultado.reservas_vencidas,
                resultado.ejecutado_en.isoformat(),
            )
        return resultado

    def _bucle_ejecucion(self) -> None:
        while not self._evento_detencion.is_set():
            self.ejecutar_ciclo()
            if self._evento_detencion.wait(timeout=self._intervalo_segundos):
                break
