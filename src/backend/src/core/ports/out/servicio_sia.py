"""Puerto de salida para consultar la vinculación institucional de un comprador en el SIA."""

from typing import Protocol

from ...domain import EstadoVinculacionSIA


class ServicioSIAError(Exception):
    """Error de puerto lanzado ante fallas técnicas o indisponibilidad del servicio SIA."""

    def __init__(
        self,
        mensaje: str = "No fue posible consultar la vinculación institucional en el SIA.",
    ) -> None:
        super().__init__(mensaje)


class ServicioSIA(Protocol):
    """Puerto de salida agnóstico para consultar si un documento es estudiante o egresado."""

    def consultar_vinculacion(self, documento: str) -> EstadoVinculacionSIA:
        """Retorna la vinculación institucional del documento o lanza ServicioSIAError."""
        ...
