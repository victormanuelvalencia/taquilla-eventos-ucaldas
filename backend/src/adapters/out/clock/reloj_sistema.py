"""Adaptador de salida de reloj real del sistema en UTC (ADR-003)."""

from datetime import datetime, timezone


class RelojSistema:
    """Implementación del puerto Reloj basada en el reloj real del sistema en UTC."""

    def ahora(self) -> datetime:
        """Retorna la fecha y hora actual del sistema en UTC consciente de zona horaria."""
        return datetime.now(timezone.utc)
