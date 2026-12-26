"""De dónde salen los datos: la carpeta de recorridos y la base del servidor."""

import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import Annotated

from fastapi import Depends

DATOS = Path(os.getenv("CHASKI_DATOS", Path(__file__).resolve().parents[2] / "datos"))
BASE = Path(os.getenv("CHASKI_BASE", DATOS / "servidor.db"))

ESQUEMA = """
CREATE TABLE IF NOT EXISTS cuentas (
  id INTEGER PRIMARY KEY,
  nombre TEXT NOT NULL,
  correo TEXT NOT NULL UNIQUE,
  clave TEXT NOT NULL,
  admin INTEGER NOT NULL DEFAULT 0,
  creada TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sesiones (
  huella TEXT PRIMARY KEY,
  cuenta INTEGER NOT NULL REFERENCES cuentas(id) ON DELETE CASCADE,
  vence INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS lineas (
  id INTEGER PRIMARY KEY,
  nombre TEXT NOT NULL,
  modo TEXT NOT NULL,
  sindicato TEXT NOT NULL,
  sentido TEXT NOT NULL,
  vigente INTEGER NOT NULL,
  publica INTEGER NOT NULL DEFAULT 0,
  paradas TEXT NOT NULL,
  autor INTEGER REFERENCES cuentas(id) ON DELETE SET NULL,
  version INTEGER NOT NULL DEFAULT 1
);
"""


def conectar(ruta: Path | None = None) -> sqlite3.Connection:
    # Cada consulta abre su conexión, pero FastAPI puede cerrarla desde otro hilo.
    base = sqlite3.connect(ruta or BASE, check_same_thread=False)
    base.row_factory = sqlite3.Row
    base.execute("PRAGMA foreign_keys = ON")
    return base


def preparar(ruta: Path | None = None) -> None:
    with closing(conectar(ruta)) as base:
        base.execute("PRAGMA journal_mode = WAL")
        base.executescript(ESQUEMA)


def abrir() -> Iterator[sqlite3.Connection]:
    with closing(conectar()) as base, base:
        yield base


Base = Annotated[sqlite3.Connection, Depends(abrir, scope="function")]
