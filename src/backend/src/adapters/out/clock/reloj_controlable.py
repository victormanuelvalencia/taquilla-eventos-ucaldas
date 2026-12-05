"""Adaptador de salida de reloj controlable en memoria para validación temporal (ADR-003)."""

from datetime import datetime, timedelta, timezone
from threading import Lock


def _normalizar_a_utc(fecha_hora: datetime) -> datetime:
    """Valida que el instante tenga zona horaria y lo normaliza a UTC."""
    if not isinstance(fecha_hora, datetime) or fecha_hora.tzinfo is None or fecha_hora.utcoffset() is None:
        raise ValueError("La fecha y hora debe incluir zona horaria.")
    return fecha_hora.astimezone(timezone.utc)


def _validar_minutos_positivos(minutos: int) -> int:
    """Valida que la cantidad de minutos a avanzar sea un entero estrictamente positivo."""
    if isinstance(minutos, bool) or not isinstance(minutos, int) or minutos <= 0:
        raise ValueError("Los minutos a avanzar deben ser un número entero positivo.")
    return minutos


class RelojControlable:
    """Reloj en memoria protegido con bloqueo para simular instantes y avances en UTC."""

    def __init__(self, instante_inicial: datetime | None = None) -> None:
        self._lock = Lock()
        self._instante_fijado: datetime | None = (
            _normalizar_a_utc(instante_inicial) if instante_inicial is not None else None
        )

    @property
    def esta_fijado(self) -> bool:
        """Indica si el reloj tiene un instante simulado fijado o sigue la hora real."""
        with self._lock:
            return self._instante_fijado is not None

    def ahora(self) -> datetime:
        """Retorna el instante simulado en UTC si está fijado, o la hora real del sistema."""
        with self._lock:
            if self._instante_fijado is not None:
                return self._instante_fijado
            return datetime.now(timezone.utc)

    def fijar(self, fecha_hora: datetime) -> datetime:
        """Fija el reloj en un instante específico normalizado a UTC."""
        instante_utc = _normalizar_a_utc(fecha_hora)
        with self._lock:
            self._instante_fijado = instante_utc
            return instante_utc

    def avanzar_minutos(self, minutos: int) -> datetime:
        """Avanza determinísticamente el reloj la cantidad de minutos indicada en UTC."""
        cantidad = _validar_minutos_positivos(minutos)
        with self._lock:
            base = self._instante_fijado if self._instante_fijado is not None else datetime.now(timezone.utc)
            nuevo_instante = base + timedelta(minutes=cantidad)
            self._instante_fijado = nuevo_instante
            return nuevo_instante

    def restablecer(self) -> datetime:
        """Libera el instante simulado y vuelve a seguir el reloj real en UTC."""
        with self._lock:
            self._instante_fijado = None
            return datetime.now(timezone.utc)
