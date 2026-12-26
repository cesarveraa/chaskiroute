import os
from collections import Counter
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import cuentas, lineas, lugares
from .cuidado import VisitaActual
from .datos import preparar
from .lineas import Modo, RedActual
from .rutas import Preferencias, buscar_viajes
from .tarifas import co2_kg, precio_bs, viaje_en_taxi

ORIGENES = os.getenv("CHASKI_ORIGENES", "http://localhost:3000").split(",")

Coordenada = tuple[Annotated[float, Field(ge=-90, le=90)], Annotated[float, Field(ge=-180, le=180)]]


class Consulta(BaseModel):
    origen: Coordenada
    destino: Coordenada
    modos: list[Modo | Literal["taxi"]] = Field(default=["minibus", "pumakatari", "teleferico"], min_length=1)
    max_transbordos: int = Field(default=2, ge=0, le=3)
    max_caminata_m: float = Field(default=600, ge=100, le=1500)
    alternativas: int = Field(default=3, ge=1, le=5)


class TramoSalida(BaseModel):
    tipo: Modo | Literal["caminata", "taxi"]
    linea: str | None
    sentido: str | None
    tambien: list[str]
    distancia_m: int
    duracion_min: int
    espera_min: int
    trazo: list[Coordenada]


class ViajeSalida(BaseModel):
    duracion_min: int
    transbordos: int
    caminata_m: int
    precio_bs: float
    co2_kg: float
    tramos: list[TramoSalida]


class Resumen(BaseModel):
    lineas: dict[str, int]
    fuente: lineas.Fuente


@asynccontextmanager
async def arrancar(_: FastAPI) -> AsyncIterator[None]:
    preparar()
    lineas.red_base()
    yield


app = FastAPI(
    title="ChaskiRoute",
    description="Viajes en transporte público por La Paz y El Alto. Lo usan ChaskiRoute y Ayi.",
    version="3.0.0",
    lifespan=arrancar,
)
app.add_middleware(
    CORSMiddleware, allow_origins=ORIGENES, allow_methods=["*"], allow_headers=["*"]
)
app.add_middleware(GZipMiddleware, minimum_size=2000)
app.include_router(cuentas.rutas)
app.include_router(lineas.rutas)
app.include_router(lugares.rutas)
MAXIMO_BYTES = 200_000


@app.middleware("http")
async def frenar_envios_grandes(
    pedido: Request, seguir: Callable[[Request], Awaitable[Response]]
) -> Response:
    largo = pedido.headers.get("content-length", "0")
    if "transfer-encoding" in pedido.headers or not largo.isdigit() or int(largo) > MAXIMO_BYTES:
        return JSONResponse({"detail": "El envío es demasiado grande."}, 413)
    return await seguir(pedido)


@app.get("/health")
def health() -> dict[str, str]:
    return {"estado": "ok"}


@app.get("/lineas")
def contar_lineas(red: RedActual) -> Resumen:
    """Cuántas líneas hay cargadas de cada transporte."""
    por_modo = Counter(modo for modo, _ in {(r.modo, r.linea) for r in red.recorridos})
    return Resumen(lineas=por_modo, fuente=lineas.fuente())


@app.post("/viajes")
def viajes(consulta: Consulta, visita: VisitaActual, red: RedActual) -> list[ViajeSalida]:
    """Opciones de viaje entre dos puntos, de la más conveniente a la menos."""
    encontrados = []
    if modos := frozenset(consulta.modos) - {"taxi"}:
        preferencias = Preferencias(
            modos=modos,
            max_transbordos=consulta.max_transbordos,
            max_caminata_m=consulta.max_caminata_m,
            alternativas=consulta.alternativas,
        )
        encontrados = buscar_viajes(red, consulta.origen, consulta.destino, preferencias)
        if lineas.fuente() == "privada":
            visita.ver_lineas({linea for v in encontrados for linea in v.lineas})
    if "taxi" in consulta.modos:
        encontrados.append(viaje_en_taxi(consulta.origen, consulta.destino))
    if not encontrados:
        raise HTTPException(404, "No encontramos un viaje entre esos puntos. Prueba caminar un poco más.")
    return [
        ViajeSalida(
            duracion_min=max(1, round(v.duracion_s / 60)),
            transbordos=v.transbordos,
            caminata_m=round(sum(t.distancia_m for t in v.tramos if t.tipo == "caminata")),
            precio_bs=precio_bs(v),
            co2_kg=co2_kg(v),
            tramos=[
                TramoSalida(
                    tipo=t.tipo,
                    linea=t.linea,
                    sentido=t.sentido,
                    tambien=t.tambien,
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


# En Docker la API también entrega la web. Va al final para no tapar las rutas de arriba.
if web := os.getenv("CHASKI_WEB"):
    app.mount("/", StaticFiles(directory=web, html=True), name="web")
