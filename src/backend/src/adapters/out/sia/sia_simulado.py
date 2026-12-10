"""Adaptador de salida simulado para el puerto ServicioSIA (ADR-004, CU-05)."""

from collections.abc import Mapping
from threading import Lock
from typing import TYPE_CHECKING, Final

from ....core.domain import Comprador, EstadoVinculacionSIA
from ....core.ports.out import ServicioSIAError

if TYPE_CHECKING:
    from ....core.ports.out import ServicioSIA

_SIN_VINCULACION: Final[EstadoVinculacionSIA] = EstadoVinculacionSIA(
    es_estudiante=False,
    es_egresado=False,
)

VINCULACIONES_SIA_DEMO: Final[Mapping[str, EstadoVinculacionSIA]] = {
    # Perfiles base utilizados en escenarios semilla preconfigurados (CU-04 a CU-10)
    "1053800101": EstadoVinculacionSIA(es_estudiante=True, es_egresado=False),
    "1053800102": EstadoVinculacionSIA(es_estudiante=False, es_egresado=True),
    "1053800103": EstadoVinculacionSIA(es_estudiante=True, es_egresado=True),
    # Compradores demo sincronizados en BD con 0 reservas previas (incluye público general 0%)
    "1053800201": EstadoVinculacionSIA(es_estudiante=True, es_egresado=False),
    "1053800202": EstadoVinculacionSIA(es_estudiante=False, es_egresado=True),
    "1053800203": EstadoVinculacionSIA(es_estudiante=True, es_egresado=True),
    "1053800204": EstadoVinculacionSIA(es_estudiante=False, es_egresado=False),
    # Perfiles SIA sin fila previa en compradores (admiten cualquier correo/celular en primer uso)
    "1053800301": EstadoVinculacionSIA(es_estudiante=True, es_egresado=False),
    "1053800302": EstadoVinculacionSIA(es_estudiante=False, es_egresado=True),
    "1053800303": EstadoVinculacionSIA(es_estudiante=True, es_egresado=True),
    "1053800304": EstadoVinculacionSIA(es_estudiante=False, es_egresado=False),
}


def _validar_booleano(valor: bool, nombre_parametro: str) -> bool:
    candidato: object = valor
    if not isinstance(candidato, bool):
        raise ValueError(f"El parámetro '{nombre_parametro}' debe ser un valor booleano.")
    return valor


def _validar_vinculacion(vinculacion: EstadoVinculacionSIA) -> EstadoVinculacionSIA:
    candidato: object = vinculacion
    if not isinstance(candidato, EstadoVinculacionSIA):
        raise ValueError("La vinculación SIA debe ser una instancia de EstadoVinculacionSIA.")
    return vinculacion


def _construir_registro_vinculaciones(
    vinculaciones: Mapping[str, EstadoVinculacionSIA],
) -> dict[str, EstadoVinculacionSIA]:
    registro: dict[str, EstadoVinculacionSIA] = {}
    for documento, estado in vinculaciones.items():
        documento_limpio = Comprador.validar_documento(documento)
        registro[documento_limpio] = _validar_vinculacion(estado)
    return registro


class SIASimulado:
    """Adaptador simulado del SIA universitario en memoria con soporte de falla controlada.

    Implementa el puerto de salida `ServicioSIA` (`ADR-004`):
    - Permite consultar vinculaciones configurables (estudiante, egresado, ambos o público general).
    - Soporta simular indisponibilidad y recuperación técnica (`simular_falla`) lanzando
      `ServicioSIAError` sin modificar archivos del núcleo.
    - Protege el estado interno con `threading.Lock` para acceso concurrente seguro (`EAC-01`).
    """

    def __init__(
        self,
        vinculaciones: Mapping[str, EstadoVinculacionSIA] | None = None,
        *,
        simular_falla: bool = False,
    ) -> None:
        self._lock = Lock()
        self._simular_falla: bool = _validar_booleano(simular_falla, "simular_falla")
        fuente = VINCULACIONES_SIA_DEMO if vinculaciones is None else vinculaciones
        self._vinculaciones: dict[str, EstadoVinculacionSIA] = _construir_registro_vinculaciones(
            fuente
        )

    @property
    def simular_falla(self) -> bool:
        """Indica si el adaptador simulado está configurado para fallar técnicamente."""
        with self._lock:
            return self._simular_falla

    def establecer_falla(self, activar: bool) -> None:
        """Activa o desactiva la simulación de indisponibilidad técnica del SIA."""
        estado_falla = _validar_booleano(activar, "activar")
        with self._lock:
            self._simular_falla = estado_falla

    def registrar_vinculacion(
        self,
        documento: str,
        vinculacion: EstadoVinculacionSIA,
    ) -> None:
        """Registra o actualiza la vinculación institucional de un documento en memoria."""
        documento_limpio = Comprador.validar_documento(documento)
        estado_valido = _validar_vinculacion(vinculacion)
        with self._lock:
            self._vinculaciones[documento_limpio] = estado_valido

    def eliminar_vinculacion(self, documento: str) -> None:
        """Elimina un documento del registro simulado (pasa a público general)."""
        documento_limpio = Comprador.validar_documento(documento)
        with self._lock:
            self._vinculaciones.pop(documento_limpio, None)

    def listar_vinculaciones(self) -> dict[str, EstadoVinculacionSIA]:
        """Retorna una copia del registro actual de documentos vinculados."""
        with self._lock:
            return dict(self._vinculaciones)

    def consultar_vinculacion(self, documento: str) -> EstadoVinculacionSIA:
        """Consulta la vinculación SIA del documento o lanza ServicioSIAError ante falla simulada."""
        documento_limpio = Comprador.validar_documento(documento)
        with self._lock:
            if self._simular_falla:
                raise ServicioSIAError(
                    "El servicio SIA simulado presenta indisponibilidad técnica temporal."
                )
            return self._vinculaciones.get(documento_limpio, _SIN_VINCULACION)


if TYPE_CHECKING:

    def _verificar_puerto(adaptador: SIASimulado) -> ServicioSIA:
        return adaptador
