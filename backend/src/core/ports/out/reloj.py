"""Puerto de salida para abstraer la obtención del instante actual en UTC."""

from datetime import datetime
from typing import Protocol


class Reloj(Protocol):
    """Puerto de salida que provee el instante actual en UTC con zona horaria."""

    def ahora(self) -> datetime:
        """Retorna la fecha y hora actual en UTC consciente de zona horaria."""
        ...
