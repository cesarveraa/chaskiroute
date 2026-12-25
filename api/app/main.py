import os
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .red import Red
from .rutas import Preferencias, buscar_viajes

DATOS = Path(os.getenv("CHASKI_DATOS", Path(__file__).resolve().parents[2] / "datos"))
ORIGENES = os.getenv("CHASKI_ORIGENES", "http://localhost:3000").split(",")

Modo = Literal["minibus", "pumakatari", "teleferico"]
Coordenada = tuple[Annotated[float, Field(ge=-90, le=90)], Annotated[float, Field(ge=-180, le=180)]]


class Consulta(BaseModel):
    origen: Coordenada
    destino: Coordenada
    modos: list[Modo] = Field(default=["minibus", "pumakatari", "teleferico"], min_length=1)
    max_transbordos: int = Field(default=2, ge=0, le=3)
    max_caminata_m: float = Field(default=600, ge=100, le=1500)
    alternativas: int = Field(default=3, ge=1, le=5)


class TramoSalida(BaseModel):
    tipo: Literal["caminata", "minibus", "pumakatari", "teleferico"]
    linea: str | None
    sentido: str | None
    distancia_m: int
    duracion_min: int
    espera_min: int
    trazo: list[Coordenada]


class ViajeSalida(BaseModel):
    duracion_min: int
    transbordos: int
    caminata_m: int
    tramos: list[TramoSalida]


class Resumen(BaseModel):
    lineas: dict[str, int]


@lru_cache(maxsize=1)
def obtener_red() -> Red:
    # Los recorridos reales no se publican (ver datos/LEEME.md).
    archivos = sorted((DATOS / "privado").glob("*.csv")) or [DATOS / "ejemplo.csv"]
    return Red.desde_csv(*archivos)


RedActual = Annotated[Red, Depends(obtener_red)]

app = FastAPI(
    title="ChaskiRoute",
    description="Viajes en transporte público por La Paz y El Alto.",
    version="2.0.0",
)
app.add_middleware(
    CORSMiddleware, allow_origins=ORIGENES, allow_methods=["GET", "POST"], allow_headers=["*"]
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"estado": "ok"}


@app.get("/lineas")
def lineas(red: RedActual) -> Resumen:
    """Cuántas líneas hay cargadas de cada transporte."""
    return Resumen(lineas=Counter(modo for modo, _ in {(r.modo, r.linea) for r in red.recorridos}))


@app.post("/viajes")
def viajes(consulta: Consulta, red: RedActual) -> list[ViajeSalida]:
    """Opciones de viaje entre dos puntos, de la más rápida a la más lenta."""
    encontrados = buscar_viajes(
        red,
        consulta.origen,
        consulta.destino,
        Preferencias(
            modos=frozenset(consulta.modos),
            max_transbordos=consulta.max_transbordos,
            max_caminata_m=consulta.max_caminata_m,
            alternativas=consulta.alternativas,
        ),
    )
    if not encontrados:
        raise HTTPException(404, "No encontramos un viaje entre esos puntos. Prueba caminar un poco más.")
    return [
        ViajeSalida(
            duracion_min=max(1, round(v.duracion_s / 60)),
            transbordos=v.transbordos,
            caminata_m=round(sum(t.distancia_m for t in v.tramos if t.tipo == "caminata")),
            tramos=[
                TramoSalida(
                    tipo=t.tipo,
                    linea=t.linea,
                    sentido=t.sentido,
                    distancia_m=round(t.distancia_m),
                    duracion_min=round(t.duracion_s / 60),
                    espera_min=round(t.espera_s / 60),
                    trazo=t.trazo,
                )
                for t in v.tramos
            ],
        )
        for v in encontrados
    ]
