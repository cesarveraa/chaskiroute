"""Precio y emisiones de un viaje, con las tarifas de datos/tarifas.json."""

import json
from functools import lru_cache

from .datos import DATOS
from .geo import Punto, distancia_m
from .rutas import Tramo, Viaje

# Kilos de CO₂ por litro de combustible o por kWh.
KG_CO2 = {"gasolina": 2.31, "diesel": 2.68, "electricidad": 0.47}

TAXI_M_S = 5.6
ESPERA_TAXI_S = 300
RODEO_POR_CALLE = 1.35


@lru_cache(maxsize=1)
def tarifas() -> dict:
    return json.loads((DATOS / "tarifas.json").read_text(encoding="utf-8"))


def precio_bs(viaje: Viaje) -> float:
    total, pagados = 0.0, set()
    for tramo in viaje.tramos:
        tarifa = tarifas().get(tramo.tipo)
        if tarifa is None:
            continue
        km = tramo.distancia_m / 1000
        if tramo.tipo == "taxi":
            total += max(tarifa["primera"], round(tarifa["por_km"] * km))
        elif "largo" in tarifa and km > tarifa["largo_desde_km"]:
            total += tarifa["largo"]
        else:
            total += tarifa["transbordo" if tramo.tipo in pagados else "primera"]
        pagados.add(tramo.tipo)
    return round(total, 2)


def co2_kg(viaje: Viaje) -> float:
    """Kilos por pasajero."""
    total = 0.0
    for tramo in viaje.tramos:
        if tarifa := tarifas().get(tramo.tipo):
            gasto = tarifa["consumo_km"] * tramo.distancia_m / 1000
            total += gasto * KG_CO2[tarifa["energia"]] / tarifa["pasajeros"]
    return round(total, 3)


def viaje_en_taxi(origen: Punto, destino: Punto) -> Viaje:
    """Estimado: no sigue las calles, supone un rodeo promedio."""
    metros = distancia_m(origen, destino) * RODEO_POR_CALLE
    return Viaje([
        Tramo("taxi", origen, destino, [origen, destino], metros, metros / TAXI_M_S, espera_s=ESPERA_TAXI_S)
    ])
