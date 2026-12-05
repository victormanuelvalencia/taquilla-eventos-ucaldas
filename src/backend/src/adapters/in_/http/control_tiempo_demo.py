"""Protocolo estructural local para controlar el reloj de demostración fuera del núcleo."""

from datetime import datetime
from typing import Protocol


class ControlTiempoDemo(Protocol):
    """Contrato administrativo del reloj controlable expuesto solo cuando RELOJ_MODO=controlable."""

    @property
    def esta_fijado(self) -> bool:
        """Indica si el reloj opera sobre un instante simulado fijado."""
        ...

    def ahora(self) -> datetime:
        """Retorna el instante actual en UTC."""
        ...

    def fijar(self, fecha_hora: datetime) -> datetime:
        """Fija el reloj en un instante específico en UTC y lo retorna."""
        ...

    def avanzar_minutos(self, minutos: int) -> datetime:
        """Avanza el reloj una cantidad positiva de minutos y retorna el nuevo instante UTC."""
        ...

    def restablecer(self) -> datetime:
        """Restablece el reloj a la hora real del sistema en UTC y la retorna."""
        ...
