"""Cálculo de viajes con RAPTOR.

Cada ronda agrega un vehículo. En la ronda k se sabe lo más temprano que se
puede llegar a cada nodo usando k vehículos; la ronda siguiente parte de ahí.
"""

from collections import defaultdict
from dataclasses import dataclass, field, replace

from .geo import Punto, distancia_m
from .red import RODEO_A_PIE, Recorrido, Red

INFINITO = float("inf")

# Estimaciones: los datos no traen horarios ni velocidades.
VELOCIDAD_M_S = {"minibus": 4.2, "pumakatari": 4.5, "teleferico": 5.0}
ESPERA_S = {"minibus": 300, "pumakatari": 600, "teleferico": 60}
MAXIMO_SOLO_A_PIE_M = 1_500
# Lo que alguien prefiere viajar de más antes que cambiar de vehículo.
COSTO_TRANSBORDO_S = 480
# Un viaje directo se ofrece aunque tarde más, hasta este límite.
MAXIMO_DIRECTO = 1.6
# Para que otra línea sirva igual: parar cerca y no dar mucha vuelta.
CERCA_DE_LA_PARADA_M = 150
RODEO_IGUAL = 1.25


@dataclass(frozen=True)
class Preferencias:
    modos: frozenset[str] = frozenset(VELOCIDAD_M_S)
    max_transbordos: int = 2
    max_caminata_m: float = 600
    velocidad_a_pie: float = 1.2
    alternativas: int = 3


@dataclass(frozen=True)
class Tramo:
    tipo: str
    desde: Punto
    hasta: Punto
    trazo: list[Punto]
    distancia_m: float
    duracion_s: float
    linea: str | None = None
    sentido: str | None = None
    espera_s: float = 0
    tambien: tuple[str, ...] = ()


@dataclass(frozen=True)
class Viaje:
    tramos: list[Tramo]

    @property
    def duracion_s(self) -> float:
        return sum(t.duracion_s + t.espera_s for t in self.tramos)

    @property
    def lineas(self) -> tuple[str, ...]:
        return tuple(t.linea for t in self.tramos if t.linea)

    @property
    def transbordos(self) -> int:
        return max(0, len(self.lineas) - 1)

    @property
    def costo_s(self) -> float:
        return self.duracion_s + COSTO_TRANSBORDO_S * self.transbordos


@dataclass
class Ronda:
    """Llegadas de una ronda. `listo` incluye caminar hasta otro nodo cercano."""

    listo: dict[int, float] = field(default_factory=dict)
    en_vehiculo: dict[int, float] = field(default_factory=dict)
    subida: dict[int, tuple[int, int, int]] = field(default_factory=dict)
    a_pie_desde: dict[int, int] = field(default_factory=dict)


def buscar_viajes(red: Red, origen: Punto, destino: Punto, pref: Preferencias) -> list[Viaje]:
    """Opciones con líneas distintas. Un cambio de vehículo pesa como varios minutos más."""
    viajes = []
    evitar: set[str] = set()
    while len(viajes) < pref.alternativas:
        viaje = _mejor_viaje(red, origen, destino, pref, evitar)
        if viaje is None:
            break
        viajes.append(viaje)
        # La siguiente opción no repite la línea en la que más se viaja, ni las que hacen lo mismo.
        principal = max((t for t in viaje.tramos if t.linea), key=lambda t: t.distancia_m)
        evitar |= {principal.linea, *principal.tambien}

    if viajes and all(v.transbordos for v in viajes):
        directo = _mejor_viaje(red, origen, destino, replace(pref, max_transbordos=0), set())
        if directo and directo.duracion_s <= viajes[0].duracion_s * MAXIMO_DIRECTO:
            viajes = [*viajes[: pref.alternativas - 1], directo]

    if distancia_m(origen, destino) * RODEO_A_PIE <= MAXIMO_SOLO_A_PIE_M:
        viajes.append(Viaje([_caminar(origen, destino, pref)]))
    return sorted(viajes, key=lambda v: v.costo_s)[: pref.alternativas]


def _mejor_viaje(
    red: Red, origen: Punto, destino: Punto, pref: Preferencias, evitar: set[str]
) -> Viaje | None:
    salida = {n: d / pref.velocidad_a_pie for n, d in red.nodos_cerca(origen, pref.max_caminata_m)}
    llegada = {n: d / pref.velocidad_a_pie for n, d in red.nodos_cerca(destino, pref.max_caminata_m)}
    if not salida or not llegada:
        return None

    rondas = [Ronda(listo=salida)]
    mejor = dict(salida)
    for _ in range(pref.max_transbordos + 1):
        ronda = _nueva_ronda(red, rondas[-1], mejor, pref, evitar)
        if not ronda.en_vehiculo:
            break
        rondas.append(ronda)

    finales = sorted(
        (tiempo + llegada[nodo] + COSTO_TRANSBORDO_S * (k - 1), k, nodo)
        for k, ronda in enumerate(rondas)
        for nodo, tiempo in ronda.en_vehiculo.items()
        if nodo in llegada
    )
    for _, k, nodo in finales:
        viaje = _reconstruir(red, rondas, k, nodo, origen, destino, pref)
        if len(set(viaje.lineas)) == len(viaje.lineas):
            return viaje
    return None


def _nueva_ronda(
    red: Red, previa: Ronda, mejor: dict[int, float], pref: Preferencias, evitar: set[str]
) -> Ronda:
    desde: dict[int, int] = {}
    for nodo in previa.listo:
        for i, posicion in red.pasan_por[nodo]:
            if posicion < desde.get(i, INFINITO):
                desde[i] = posicion

    ronda = Ronda()
    for i, inicio in desde.items():
        recorrido = red.recorridos[i]
        if recorrido.modo not in pref.modos or recorrido.linea in evitar:
            continue
        velocidad, espera = VELOCIDAD_M_S[recorrido.modo], ESPERA_S[recorrido.modo]
        subida, partida, llegada = -1, INFINITO, INFINITO
        for posicion in range(inicio, len(recorrido.visitas)):
            visita = recorrido.visitas[posicion]
            metros = recorrido.acumulado[visita.punto]
            if subida >= 0:
                llegada = partida + metros / velocidad
                if llegada < mejor.get(visita.nodo, INFINITO):
                    mejor[visita.nodo] = ronda.en_vehiculo[visita.nodo] = llegada
                    ronda.subida[visita.nodo] = (i, subida, posicion)
            en_parada = previa.listo.get(visita.nodo)
            if en_parada is not None and en_parada + espera < llegada:
                subida, partida = posicion, en_parada + espera - metros / velocidad

    ronda.listo = dict(ronda.en_vehiculo)
    for nodo, tiempo in ronda.en_vehiculo.items():
        for vecino, metros in red.vecinos[nodo]:
            a_pie = tiempo + metros / pref.velocidad_a_pie
            if a_pie < mejor.get(vecino, INFINITO):
                mejor[vecino] = ronda.listo[vecino] = a_pie
                ronda.a_pie_desde[vecino] = nodo
    return ronda


def _reconstruir(
    red: Red, rondas: list[Ronda], k: int, nodo: int, origen: Punto, destino: Punto, pref: Preferencias
) -> Viaje:
    vehiculos = []
    while k > 0:
        i, subida, bajada = rondas[k].subida[nodo]
        recorrido = red.recorridos[i]
        a, b = recorrido.visitas[subida], recorrido.visitas[bajada]
        metros = recorrido.acumulado[b.punto] - recorrido.acumulado[a.punto]
        vehiculos.append(
            Tramo(
                tipo=recorrido.modo,
                desde=recorrido.puntos[a.punto],
                hasta=recorrido.puntos[b.punto],
                trazo=recorrido.puntos[a.punto : b.punto + 1],
                distancia_m=metros,
                duracion_s=metros / VELOCIDAD_M_S[recorrido.modo],
                linea=recorrido.linea,
                sentido=recorrido.sentido,
                espera_s=ESPERA_S[recorrido.modo],
                tambien=_hacen_lo_mismo(red, recorrido, a.punto, b.punto),
            )
        )
        k -= 1
        nodo = rondas[k].a_pie_desde.get(a.nodo, a.nodo)

    tramos, posicion = [], origen
    for vehiculo in reversed(vehiculos):
        tramos += [_caminar(posicion, vehiculo.desde, pref), vehiculo]
        posicion = vehiculo.hasta
    return Viaje([*tramos, _caminar(posicion, destino, pref)])


def _hacen_lo_mismo(red: Red, elegido: Recorrido, a: int, b: int) -> tuple[str, ...]:
    """Otras líneas que paran cerca de las dos esquinas y llegan sin dar mucha vuelta."""
    maximo = (elegido.acumulado[b] - elegido.acumulado[a]) * RODEO_IGUAL
    suben = _pasan_cerca(red, elegido.puntos[a])
    bajan = _pasan_cerca(red, elegido.puntos[b])
    lineas = set()
    for i in suben.keys() & bajan.keys():
        otro = red.recorridos[i]
        if otro.modo != elegido.modo or otro.linea == elegido.linea:
            continue
        if any(0 < fin - inicio <= maximo for inicio in suben[i] for fin in bajan[i]):
            lineas.add(otro.linea)
    return tuple(sorted(lineas, key=lambda n: (len(n), n)))


def _pasan_cerca(red: Red, punto: Punto) -> dict[int, list[float]]:
    """Recorridos que pasan por ahí, con los metros que llevan andados."""
    pasan: dict[int, list[float]] = defaultdict(list)
    for nodo, _ in red.nodos_cerca(punto, CERCA_DE_LA_PARADA_M):
        for i, posicion in red.pasan_por[nodo]:
            recorrido = red.recorridos[i]
            pasan[i].append(recorrido.acumulado[recorrido.visitas[posicion].punto])
    return pasan


def _caminar(desde: Punto, hasta: Punto, pref: Preferencias) -> Tramo:
    metros = distancia_m(desde, hasta) * RODEO_A_PIE
    return Tramo("caminata", desde, hasta, [desde, hasta], metros, metros / pref.velocidad_a_pie)
