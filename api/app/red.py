"""Red de transporte en memoria.

Los datos traen el trazo de cada línea, no sus paradas. Para poder combinar
líneas, los puntos cercanos se agrupan en nodos: dos líneas que pasan por el
mismo nodo, o por nodos a poca distancia, permiten un transbordo.
"""

import csv
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from math import cos, floor, radians
from pathlib import Path

from .geo import Punto, distancia_m

METROS_POR_GRADO = 111_320
LADO_CELDA_M = 80
CAMINATA_TRANSBORDO_M = 250
RODEO_A_PIE = 1.3


@dataclass(frozen=True)
class Visita:
    nodo: int
    punto: int


@dataclass
class Recorrido:
    linea: str
    modo: str
    sentido: str
    puntos: list[Punto]
    acumulado: list[float] = field(default_factory=list)
    visitas: list[Visita] = field(default_factory=list)


class Red:
    def __init__(self, recorridos: Iterable[Recorrido]):
        self.recorridos = [r for r in recorridos if len(r.puntos) > 1]
        if not self.recorridos:
            raise ValueError("La red no tiene recorridos.")
        self._factor_lng = cos(radians(self.recorridos[0].puntos[0][0]))
        self._celdas: dict[tuple[int, int], int] = {}
        self.nodos: list[Punto] = []
        self._crear_nodos()
        self.pasan_por: dict[int, list[tuple[int, int]]] = defaultdict(list)
        for i, recorrido in enumerate(self.recorridos):
            for posicion, visita in enumerate(recorrido.visitas):
                self.pasan_por[visita.nodo].append((i, posicion))
        self.vecinos = [
            [(n, d) for n, d in self.nodos_cerca(p, CAMINATA_TRANSBORDO_M) if n != i]
            for i, p in enumerate(self.nodos)
        ]

    @classmethod
    def desde_csv(cls, *archivos: Path) -> "Red":
        trazos: dict[tuple[str, str, str], list[tuple[int, Punto]]] = defaultdict(list)
        for archivo in archivos:
            with archivo.open(encoding="utf-8", newline="") as f:
                for fila in csv.DictReader(f):
                    clave = (fila["linea"], fila["modo"], fila["sentido"])
                    punto = (float(fila["lat"]), float(fila["lng"]))
                    trazos[clave].append((int(fila["orden"]), punto))
        return cls(
            Recorrido(linea, modo, sentido, [p for _, p in sorted(puntos)])
            for (linea, modo, sentido), puntos in trazos.items()
        )

    def nodos_cerca(self, punto: Punto, radio_m: float) -> list[tuple[int, float]]:
        """Nodos a los que se llega caminando, con su distancia a pie."""
        fila, columna = self._celda(punto)
        alcance = int(radio_m // LADO_CELDA_M) + 2
        cerca = []
        for f in range(fila - alcance, fila + alcance + 1):
            for c in range(columna - alcance, columna + alcance + 1):
                nodo = self._celdas.get((f, c))
                if nodo is None:
                    continue
                a_pie = distancia_m(punto, self.nodos[nodo]) * RODEO_A_PIE
                if a_pie <= radio_m:
                    cerca.append((nodo, a_pie))
        return cerca

    def _celda(self, punto: Punto) -> tuple[int, int]:
        lado = LADO_CELDA_M / METROS_POR_GRADO
        return floor(punto[0] / lado), floor(punto[1] * self._factor_lng / lado)

    def _crear_nodos(self) -> None:
        agrupados: list[list[Punto]] = []
        for recorrido in self.recorridos:
            total = 0.0
            for i, punto in enumerate(recorrido.puntos):
                if i:
                    total += distancia_m(recorrido.puntos[i - 1], punto)
                recorrido.acumulado.append(total)
                nodo = self._celdas.setdefault(self._celda(punto), len(agrupados))
                if nodo == len(agrupados):
                    agrupados.append([])
                agrupados[nodo].append(punto)
                if not recorrido.visitas or recorrido.visitas[-1].nodo != nodo:
                    recorrido.visitas.append(Visita(nodo, i))
        self.nodos = [
            (sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps)) for ps in agrupados
        ]
