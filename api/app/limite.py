"""Topes de uso. Viven en memoria: valen para un solo proceso y se reinician con él."""

import logging
from ipaddress import IPv6Address, ip_address
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request

MINUTO, HORA, DIA = 60, 3600, 86_400
LIMPIAR_DESDE = 10_000
AVISO = "Demasiados intentos. Espera un poco y vuelve a probar."
registro = logging.getLogger("uvicorn.error")


def origen(pedido: Request) -> str:
    """La red de quien pide. En IPv6 una sola casa tiene millones de direcciones: se cuenta el bloque /64."""
    texto = pedido.client.host if pedido.client else ""
    try:
        ip = ip_address(texto)
    except ValueError:
        return texto
    if isinstance(ip, IPv6Address):
        return str(ip.ipv4_mapped) if ip.ipv4_mapped else f"{ip.exploded[:19]}::/64"
    return texto


class Limite:
    """Cuántas veces puede alguien hacer algo en un lapso."""

    def __init__(self, usos: int, segundos: float, aviso: str = AVISO):
        self.usos, self.segundos, self.aviso = usos, segundos, aviso
        self._vistos: dict[str, tuple[float, int | set[str]]] = {}
        self._limpieza = 0.0
        self._candado = Lock()

    def usar(self, quien: str) -> None:
        with self._candado:
            inicio, usos = self._leer(quien, 0)
            if usos >= self.usos:
                self._frenar(inicio)
            self._vistos[quien] = inicio, usos + 1

    def olvidar(self, quien: str) -> None:
        self._vistos.pop(quien, None)

    def _leer(self, quien: str, vacio):
        ahora = monotonic()
        if len(self._vistos) > LIMPIAR_DESDE and ahora - self._limpieza > MINUTO:
            self._limpieza = ahora
            self._vistos = {q: v for q, v in self._vistos.items() if ahora - v[0] < self.segundos}
        inicio, valor = self._vistos.get(quien, (ahora, vacio))
        return (inicio, valor) if ahora - inicio < self.segundos else (ahora, vacio)

    def _frenar(self, inicio: float) -> None:
        espera = max(1, round(inicio + self.segundos - monotonic()))
        raise HTTPException(429, self.aviso, headers={"Retry-After": str(espera)})

    def __call__(self, pedido: Request) -> None:
        self.usar(origen(pedido))


class LimiteDistintos(Limite):
    """Cuántas cosas distintas puede ver alguien en un lapso. Repetir una ya vista no cuenta."""

    def ver(self, quien: str, cosas: set[str]) -> None:
        with self._candado:
            inicio, vistas = self._leer(quien, frozenset())
            if len(vistas | cosas) > self.usos:
                self._frenar(inicio)
            self._vistos[quien] = inicio, vistas | cosas
