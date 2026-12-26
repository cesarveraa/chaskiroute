"""Líneas que registran las personas.

Quien registra una línea la usa enseguida en sus búsquedas. Las demás personas la ven
cuando un administrador la publica.
"""

import json
import sqlite3
from functools import lru_cache
from math import ceil
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints, model_validator

from .cuentas import Cuenta, Persona, Quiza
from .datos import DATOS, Base
from .geo import Punto, distancia_m
from .limite import Limite
from .red import LADO_CELDA_M, Recorrido, Red

Modo = Literal["minibus", "pumakatari", "teleferico"]
Sentido = Literal["Ida", "Vuelta", "Ida y vuelta"]
Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
MAXIMO_KM = 60
MAXIMO_POR_CUENTA = 100

rutas = APIRouter(tags=["Líneas"])
cambios = Limite(60, 3600)


class Parada(BaseModel):
    """Una parada dentro de La Paz, El Alto y sus alrededores."""

    nombre: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""
    lat: float = Field(ge=-17, le=-16)
    lng: float = Field(ge=-68.7, le=-67.7)


class LineaNueva(BaseModel):
    nombre: Texto
    modo: Modo
    sindicato: Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)] = ""
    sentido: Sentido = "Ida y vuelta"
    vigente: bool = True
    paradas: list[Parada] = Field(min_length=2, max_length=200)

    @model_validator(mode="after")
    def _largo(self) -> "LineaNueva":
        puntos = [(p.lat, p.lng) for p in self.paradas]
        metros = sum(distancia_m(a, b) for a, b in zip(puntos, puntos[1:]))
        if not 100 <= metros <= MAXIMO_KM * 1000:
            raise ValueError(f"Una línea debe medir entre 100 m y {MAXIMO_KM} km.")
        return self


class Linea(BaseModel):
    id: int
    nombre: str
    modo: Modo
    sindicato: str
    sentido: Sentido
    vigente: bool
    publica: bool
    mia: bool
    autor: str | None
    paradas: list[Parada]


def _salida(fila: sqlite3.Row, cuenta: Cuenta | None) -> Linea:
    datos = dict(fila)
    return Linea(**{
        **datos,
        "paradas": json.loads(datos["paradas"]),
        "mia": cuenta is not None and datos["autor"] == cuenta.id,
        "autor": datos["nombre_autor"],
    })


CON_AUTOR = "SELECT l.*, c.nombre AS nombre_autor FROM lineas l LEFT JOIN cuentas c ON c.id = l.autor"


def _editable(id: int, cuenta: Persona, base: Base) -> sqlite3.Row:
    fila = base.execute(f"{CON_AUTOR} WHERE l.id = ?", (id,)).fetchone()
    if fila is None or not (fila["publica"] or cuenta.admin or fila["autor"] == cuenta.id):
        raise HTTPException(404, "Esa línea ya no existe.")
    if not cuenta.admin and fila["autor"] != cuenta.id:
        raise HTTPException(403, "Solo puede cambiarla quien la registró.")
    return fila


Editable = Annotated[sqlite3.Row, Depends(_editable)]


@rutas.get("/lineas/registradas")
def registradas(cuenta: Quiza, base: Base) -> list[Linea]:
    """Las publicadas y las propias. Un administrador ve todas."""
    filas = base.execute(
        f"{CON_AUTOR} WHERE l.publica OR l.autor = ? OR ? ORDER BY l.publica, l.nombre",
        (cuenta.id if cuenta else None, bool(cuenta and cuenta.admin)),
    )
    return [_salida(f, cuenta) for f in filas]


@rutas.post("/lineas/registradas", status_code=201)
def registrar(linea: LineaNueva, cuenta: Persona, base: Base) -> Linea:
    cambios.usar(str(cuenta.id))
    [hay] = base.execute("SELECT count(*) FROM lineas WHERE autor = ?", (cuenta.id,)).fetchone()
    if hay >= MAXIMO_POR_CUENTA:
        raise HTTPException(409, f"Llegaste al máximo de {MAXIMO_POR_CUENTA} líneas.")
    campos = _campos(linea)
    nueva = base.execute(
        f"INSERT INTO lineas ({', '.join(campos)}, autor) VALUES ({', '.join('?' * len(campos))}, ?)",
        (*campos.values(), cuenta.id),
    )
    return _leer(base, nueva.lastrowid, cuenta)


@rutas.put("/lineas/registradas/{id}")
def corregir(linea: LineaNueva, anterior: Editable, cuenta: Persona, base: Base) -> Linea:
    """Si la corrige quien la registró, vuelve a esperar revisión."""
    cambios.usar(str(cuenta.id))
    campos = {**_campos(linea), "publica": bool(anterior["publica"] and cuenta.admin)}
    base.execute(
        f"UPDATE lineas SET {', '.join(f'{c} = ?' for c in campos)}, version = version + 1 WHERE id = ?",
        (*campos.values(), anterior["id"]),
    )
    return _leer(base, anterior["id"], cuenta)


@rutas.post("/lineas/registradas/{id}/publicar")
def publicar(linea: Editable, cuenta: Persona, base: Base) -> Linea:
    if not cuenta.admin:
        raise HTTPException(403, "Solo un administrador puede publicar líneas.")
    base.execute("UPDATE lineas SET publica = 1, version = version + 1 WHERE id = ?", (linea["id"],))
    return _leer(base, linea["id"], cuenta)


@rutas.delete("/lineas/registradas/{id}", status_code=204)
def borrar(linea: Editable, base: Base) -> None:
    base.execute("DELETE FROM lineas WHERE id = ?", (linea["id"],))


def _campos(linea: LineaNueva) -> dict:
    datos = linea.model_dump(exclude={"paradas"})
    return {**datos, "paradas": json.dumps([p.model_dump() for p in linea.paradas], ensure_ascii=False)}


def _leer(base: sqlite3.Connection, id: int, cuenta: Cuenta) -> Linea:
    return _salida(base.execute(f"{CON_AUTOR} WHERE l.id = ?", (id,)).fetchone(), cuenta)


Fuente = Literal["privada", "osm", "ejemplo"]


def _archivos() -> tuple[Fuente, list[Path]]:
    """Los recorridos propios, si los hay; si no, los de OpenStreetMap o la red de ejemplo."""
    if privados := sorted((DATOS / "privado").glob("*.csv")):
        return "privada", privados
    if (DATOS / "osm.csv").exists():
        return "osm", [DATOS / "osm.csv"]
    return "ejemplo", [DATOS / "ejemplo.csv"]


def fuente() -> Fuente:
    return _archivos()[0]


@lru_cache(maxsize=1)
def red_base() -> Red:
    return Red.desde_csv(*_archivos()[1])


class RecorridoSalida(BaseModel):
    linea: str
    modo: Modo
    sentido: str
    trazo: list[Punto]


class RedSalida(BaseModel):
    fuente: Fuente
    recorridos: list[RecorridoSalida]


@rutas.get("/red")
def red_completa() -> RedSalida:
    """Los recorridos cargados, para buscar sin conexión. Los privados no se entregan."""
    recorridos = [] if fuente() == "privada" else red_base().recorridos
    return RedSalida(
        fuente=fuente(),
        recorridos=[
            RecorridoSalida(linea=r.linea, modo=r.modo, sentido=r.sentido, trazo=r.puntos) for r in recorridos
        ],
    )


def obtener_red(cuenta: Quiza, base: Base) -> Red:
    """La red cargada más las líneas registradas que esta persona puede usar."""
    filas = base.execute(
        "SELECT * FROM lineas WHERE vigente AND (publica OR autor = ?) ORDER BY id",
        (cuenta.id if cuenta else None,),
    ).fetchall()
    return _red_con(tuple(tuple(f) for f in filas)) if filas else red_base()


@lru_cache(maxsize=4)
def _red_con(filas: tuple[tuple, ...]) -> Red:
    columnas = ("id", "nombre", "modo", "sindicato", "sentido", "vigente", "publica", "paradas")
    nuevas = [r for f in filas for r in _recorridos(dict(zip(columnas, f)))]
    return Red([*(Recorrido(r.linea, r.modo, r.sentido, r.puntos) for r in red_base().recorridos), *nuevas])


def _recorridos(linea: dict) -> list[Recorrido]:
    puntos: list[Punto] = [(p["lat"], p["lng"]) for p in json.loads(linea["paradas"])]
    if linea["modo"] == "minibus":
        puntos = _en_cualquier_esquina(puntos)
    sentidos = ["Ida", "Vuelta"] if linea["sentido"] == "Ida y vuelta" else [linea["sentido"]]
    return [
        Recorrido(linea["nombre"], linea["modo"], s, puntos[::-1] if i else puntos)
        for i, s in enumerate(sentidos)
    ]


def _en_cualquier_esquina(puntos: list[Punto]) -> list[Punto]:
    """Al minibús se sube en todo el camino, así que se agregan puntos entre parada y parada."""
    todos = [puntos[0]]
    for a, b in zip(puntos, puntos[1:]):
        partes = max(1, ceil(distancia_m(a, b) / LADO_CELDA_M))
        todos += [
            (a[0] + (b[0] - a[0]) * i / partes, a[1] + (b[1] - a[1]) * i / partes)
            for i in range(1, partes + 1)
        ]
    return todos


RedActual = Annotated[Red, Depends(obtener_red)]
