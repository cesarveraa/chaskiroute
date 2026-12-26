"""Buscador de lugares con datos/lugares.csv, sin depender de un servicio externo."""

import csv
import unicodedata
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from .datos import DATOS
from .geo import distancia_m
from .limite import MINUTO, Limite

consultas = Limite(300, MINUTO)
rutas = APIRouter(tags=["Lugares"], dependencies=[Depends(consultas)])
CERCA_M = 400


class Lugar(BaseModel):
    nombre: str
    tipo: str
    lat: float
    lng: float


def simple(texto: str) -> str:
    letras = (c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c))
    return " ".join("".join(c if c.isalnum() else " " for c in letras).split())


@lru_cache(maxsize=1)
def _lugares() -> list[tuple[str, int, Lugar]]:
    with (DATOS / "lugares.csv").open(encoding="utf-8", newline="") as f:
        return [(simple(x["nombre"]), int(x["orden"]), Lugar(**x)) for x in csv.DictReader(f)]


@rutas.get("/lugares")
def buscar(q: Annotated[str, Query(min_length=2, max_length=60)]) -> list[Lugar]:
    """Lugares que contienen todas las palabras; primero los más conocidos y los que empiezan igual."""
    palabras = simple(q).split()
    if not palabras:
        return []
    hallados = [
        (2 * orden + (not nombre.startswith(palabras[0])), len(nombre), i)
        for i, (nombre, orden, _) in enumerate(_lugares())
        if all(f" {p}" in f" {nombre}" for p in palabras)
    ]
    return [_lugares()[i][2] for *_, i in sorted(hallados)[:8]]


@rutas.get("/lugares/cerca")
def cerca(
    lat: Annotated[float, Query(ge=-90, le=90)], lng: Annotated[float, Query(ge=-180, le=180)]
) -> Lugar | None:
    """El lugar conocido más cercano, para no mostrar coordenadas."""
    # Un lugar conocido pesa más que una tienda a la misma distancia.
    distancia, _, lugar = min(
        ((distancia_m((lat, lng), (x.lat, x.lng)), orden, x) for _, orden, x in _lugares()),
        key=lambda t: t[0] * t[1],
    )
    return lugar if distancia <= CERCA_M else None
