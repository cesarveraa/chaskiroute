"""Arma datos/osm.csv con los recorridos de La Paz y El Alto que hay en OpenStreetMap.

    python3 datos/descargar_osm.py

Los datos son de colaboradores de OpenStreetMap, con licencia ODbL:
https://www.openstreetmap.org/copyright
"""

import csv
import json
import re
from collections import Counter
from math import ceil, cos, hypot, radians
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SERVIDOR = "https://overpass-api.de/api/interpreter"
CONSULTA = """
[out:json][timeout:60][bbox:-16.64,-68.28,-16.42,-68.00];
(
  relation[type=route][route~"^(bus|minibus|share_taxi)$"];
  way[aerialway=gondola];
  nwr[aerialway=station];
);
out geom;
"""
SALIDA = Path(__file__).with_name("osm.csv")

# Al minibús se sube en todo el camino: se agregan puntos donde la calle es recta.
PASO_M = 70
CORTE_M = 400
MINIMO_M = 1_000
ESTACION_M = 120

Punto = tuple[float, float]


def metros(a: Punto, b: Punto) -> float:
    return hypot(a[0] - b[0], (a[1] - b[1]) * cos(radians(a[0]))) * 111_320


def largo(puntos: list[Punto]) -> float:
    return sum(metros(a, b) for a, b in zip(puntos, puntos[1:]))


def cercano(puntos: list[Punto], a: Punto) -> int:
    return min(range(len(puntos)), key=lambda i: metros(puntos[i], a))


def unir(vias: list[list[Punto]]) -> list[Punto]:
    """Pone las calles una tras otra, en el sentido del recorrido. Si falta un pedazo largo, deja el tramo mayor."""
    pedazos: list[list[Punto]] = [[]]
    for i, via in enumerate(vias):
        actual = pedazos[-1]
        siguiente = vias[i + 1] if i + 1 < len(vias) else None
        if via[0] == via[-1] and len(via) > 2:  # Una rotonda: solo la parte que se recorre.
            entrada = cercano(via, actual[-1]) if actual else 0
            giro = via[entrada:-1] + via[:entrada]
            via = giro
            if siguiente:
                salida = min((giro[cercano(giro, p)] for p in (siguiente[0], siguiente[-1])),
                             key=lambda q: min(metros(q, siguiente[0]), metros(q, siguiente[-1])))
                via = giro[: giro.index(salida) + 1]
        elif actual:
            if metros(actual[-1], via[-1]) < metros(actual[-1], via[0]):
                via = via[::-1]
        elif siguiente:
            if min(metros(via[0], p) for p in (siguiente[0], siguiente[-1])) < min(
                metros(via[-1], p) for p in (siguiente[0], siguiente[-1])
            ):
                via = via[::-1]
        if actual and metros(actual[-1], via[0]) > CORTE_M:
            pedazos.append([])
        pedazos[-1].extend(p for p in via if not pedazos[-1] or p != pedazos[-1][-1])
    return max(pedazos, key=largo)


def rellenar(puntos: list[Punto]) -> list[Punto]:
    todos = [puntos[0]]
    for a, b in zip(puntos, puntos[1:]):
        partes = max(1, ceil(metros(a, b) / PASO_M))
        todos += [(a[0] + (b[0] - a[0]) * i / partes, a[1] + (b[1] - a[1]) * i / partes)
                  for i in range(1, partes + 1)]
    return todos


def linea_de_bus(relacion: dict) -> tuple[str, str, str, list[Punto]] | None:
    datos = relacion["tags"]
    vias = [
        [(p["lat"], p["lon"]) for p in m["geometry"] if p]
        for m in relacion["members"]
        if m["type"] == "way" and not m["role"].startswith("platform") and m.get("geometry")
    ]
    vias = [v for v in vias if len(v) > 1]
    texto = datos.get("name", "")
    if not vias or not texto:
        return None
    puma = "puma" in texto.lower()
    numero = re.match(r"(?:mini|micro)?\s*bus\s+(\d+)|trufi\s+(\d+)", texto, re.I)
    if puma:
        nombre = re.sub(r"^PumaKatari-", "", datos.get("ref", ""))
    elif numero:
        nombre = numero[1] or f"Trufi {numero[2]}"
    else:
        return None
    destino = datos.get("to") or (re.split("→", texto)[1].split(" - ")[0].strip() if "→" in texto else "")
    puntos = rellenar(unir(vias))
    if largo(puntos) < MINIMO_M:
        return None
    return nombre, "pumakatari" if puma else "minibus", f"hacia {destino}" if destino else "Ida", puntos


def lineas_de_teleferico(elementos: list[dict]) -> list[tuple[str, str, str, list[Punto]]]:
    estaciones = []
    for e in elementos:
        if e.get("tags", {}).get("aerialway") == "station":
            if e["type"] == "node":
                estaciones.append((e["lat"], e["lon"]))
            elif b := e.get("bounds"):
                estaciones.append(((b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2))
    tramos: dict[str, list[list[Punto]]] = {}
    for e in elementos:
        if e.get("tags", {}).get("aerialway") != "gondola":
            continue
        color = re.search(r"l[ií]nea\s+(\w+)", e["tags"].get("name", ""), re.I)
        if color:
            tramos.setdefault(color[1].capitalize(), []).append([(p["lat"], p["lon"]) for p in e["geometry"]])
    salida = []
    for color, cables in tramos.items():
        cable = unir(ordenar(cables))
        # Solo se sube en las estaciones, no en las torres.
        intermedias = {cercano(cable, s) for s in estaciones if metros(cable[cercano(cable, s)], s) < ESTACION_M}
        indices = sorted({0, len(cable) - 1} | intermedias)
        paradas = [cable[indices[0]]]
        for i in indices[1:]:
            if metros(paradas[-1], cable[i]) > 300:
                paradas.append(cable[i])
        paradas[-1] = cable[-1]
        salida += [(color, "teleferico", "Ida", paradas), (color, "teleferico", "Vuelta", paradas[::-1])]
    return salida


def ordenar(cables: list[list[Punto]]) -> list[list[Punto]]:
    """De una punta de la línea a la otra."""
    if len(cables) == 1:
        return cables

    def aislado(cable: list[Punto]) -> float:
        otros = [p for c in cables if c is not cable for p in (c[0], c[-1])]
        return max(min(metros(q, p) for p in otros) for q in (cable[0], cable[-1]))

    faltan = sorted(cables, key=aislado, reverse=True)
    orden = [faltan.pop(0)]
    while faltan:
        faltan.sort(key=lambda c: min(metros(p, q) for p in (c[0], c[-1]) for q in (orden[-1][0], orden[-1][-1])))
        orden.append(faltan.pop(0))
    return orden


def main() -> None:
    pedido = Request(SERVIDOR, urlencode({"data": CONSULTA}).encode(), {"User-Agent": "chaskiroute-datos/3.0"})
    with urlopen(pedido, timeout=90) as respuesta:
        elementos = json.load(respuesta)["elements"]
    buses = [x for e in elementos if e["type"] == "relation" and (x := linea_de_bus(e))]
    todas = lineas_de_teleferico(elementos) + buses
    if len(todas) < 20:
        raise SystemExit("Llegaron muy pocas líneas. No se cambió el archivo.")

    usadas: Counter[tuple[str, str, str]] = Counter()
    with SALIDA.open("w", encoding="utf-8", newline="") as f:
        filas = csv.writer(f, lineterminator="\n")
        filas.writerow(["linea", "modo", "sentido", "orden", "lat", "lng"])
        for nombre, modo, sentido, puntos in todas:
            usadas[nombre, modo, sentido] += 1
            if (vez := usadas[nombre, modo, sentido]) > 1:
                sentido = f"{sentido} ({vez})"
            for i, (lat, lng) in enumerate(puntos):
                filas.writerow([nombre, modo, sentido, i, f"{lat:.5f}", f"{lng:.5f}"])
    print(f"{SALIDA.name}: {len(todas)} recorridos.")
    for modo, n in Counter(m for _, m in {(x[0], x[1]) for x in todas}).items():
        print(f"  {modo}: {n} líneas")


if __name__ == "__main__":
    main()
