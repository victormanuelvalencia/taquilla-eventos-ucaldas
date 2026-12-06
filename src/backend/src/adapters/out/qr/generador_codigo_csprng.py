"""Adaptador de generación criptográficamente segura de códigos de boleta (ADR-006)."""

import secrets
from typing import TYPE_CHECKING, Final

from ....core.domain import MAX_LONGITUD_CODIGO_BOLETA, ValidacionDominioError

if TYPE_CHECKING:
    from ....core.ports.out import GeneradorCodigoSeguro

# Alfabeto Base32 sin caracteres visualmente ambiguos (excluye 0, 1, I y O): 5 bits por carácter.
_ALFABETO_BASE32_SIN_AMBIGUOS: Final[str] = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
_BITS_POR_CARACTER: Final[int] = 5
MIN_BYTES_ENTROPIA: Final[int] = 16  # 128 bits mínimos exigidos por ADR-006 / EAC-05
DEFAULT_PREFIJO_CODIGO: Final[str] = "UCAL"
DEFAULT_LONGITUD_BLOQUE: Final[int] = 4


def _validar_entero_minimo(valor: int, minimo: int, nombre_campo: str) -> int:
    candidato: object = valor
    if isinstance(candidato, bool) or not isinstance(candidato, int) or candidato < minimo:
        raise ValidacionDominioError(
            f"El parámetro '{nombre_campo}' debe ser un entero mayor o igual a {minimo}."
        )
    return candidato


def _validar_prefijo(prefijo: str) -> str:
    candidato: object = prefijo
    if not isinstance(candidato, str) or not candidato.strip():
        raise ValidacionDominioError("El prefijo del código de boleta no puede estar vacío.")
    prefijo_limpio = candidato.strip().upper()
    if not prefijo_limpio.isalnum():
        raise ValidacionDominioError(
            "El prefijo del código de boleta solo puede contener caracteres alfanuméricos."
        )
    return prefijo_limpio


def _codificar_base32_sin_ambiguos(datos: bytes) -> str:
    """Codifica biyectivamente `datos` en Base32 legible sin perder bits de entropía."""
    total_bits = len(datos) * 8
    longitud_objetivo = (total_bits + _BITS_POR_CARACTER - 1) // _BITS_POR_CARACTER
    valor = int.from_bytes(datos, byteorder="big", signed=False)
    base = len(_ALFABETO_BASE32_SIN_AMBIGUOS)

    caracteres: list[str] = []
    for _ in range(longitud_objetivo):
        valor, residuo = divmod(valor, base)
        caracteres.append(_ALFABETO_BASE32_SIN_AMBIGUOS[residuo])
    caracteres.reverse()
    return "".join(caracteres)


def _agrupar_bloques(texto: str, longitud_bloque: int) -> str:
    return "-".join(
        texto[indice : indice + longitud_bloque]
        for indice in range(0, len(texto), longitud_bloque)
    )


class GeneradorCodigoCSPRNG:
    """Genera códigos únicos, no consecutivos y criptográficamente aleatorios (>= 128 bits)."""

    def __init__(
        self,
        *,
        bytes_entropia: int = MIN_BYTES_ENTROPIA,
        prefijo: str = DEFAULT_PREFIJO_CODIGO,
        longitud_bloque: int = DEFAULT_LONGITUD_BLOQUE,
    ) -> None:
        self._bytes_entropia = _validar_entero_minimo(
            bytes_entropia,
            MIN_BYTES_ENTROPIA,
            "bytes_entropia",
        )
        self._prefijo = _validar_prefijo(prefijo)
        self._longitud_bloque = _validar_entero_minimo(
            longitud_bloque,
            1,
            "longitud_bloque",
        )

        longitud_estimada = len(self._formatear_codigo(b"\x00" * self._bytes_entropia))
        if longitud_estimada > MAX_LONGITUD_CODIGO_BOLETA:
            raise ValidacionDominioError(
                f"La configuración del código de boleta produce {longitud_estimada} caracteres, "
                f"superando el máximo permitido de {MAX_LONGITUD_CODIGO_BOLETA}."
            )

    @property
    def bits_entropia(self) -> int:
        """Retorna la cantidad de bits de entropía CSPRNG configurados por código."""
        return self._bytes_entropia * 8

    def generar_codigo(self) -> str:
        """Genera un código único de boleta usando `secrets.token_bytes` (>= 128 bits)."""
        bytes_aleatorios = secrets.token_bytes(self._bytes_entropia)
        return self._formatear_codigo(bytes_aleatorios)

    def _formatear_codigo(self, bytes_aleatorios: bytes) -> str:
        codificado = _codificar_base32_sin_ambiguos(bytes_aleatorios)
        bloques = _agrupar_bloques(codificado, self._longitud_bloque)
        return f"{self._prefijo}-{bloques}"


if TYPE_CHECKING:

    def _verificar_puerto(generador: GeneradorCodigoCSPRNG) -> GeneradorCodigoSeguro:
        return generador


__all__ = [
    "DEFAULT_LONGITUD_BLOQUE",
    "DEFAULT_PREFIJO_CODIGO",
    "GeneradorCodigoCSPRNG",
    "MIN_BYTES_ENTROPIA",
]
