"""Cuentas y sesiones. La clave se guarda con scrypt y de la sesión solo se guarda su huella."""

import hashlib
import hmac
import secrets
import sqlite3
from time import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, StringConstraints

from .datos import Base
from .limite import DIA, Limite, origen

SESION_S = 90 * 24 * 3600

rutas = APIRouter(tags=["Cuentas"])
altas = Limite(10, DIA)
ingresos = Limite(100, 900)
fallos = Limite(10, 900)
credencial = HTTPBearer(auto_error=False)

Correo = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=120, pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$"
    ),
]
Clave = Annotated[str, Field(min_length=8, max_length=128)]


class Cuenta(BaseModel):
    id: int
    nombre: str
    correo: str
    admin: bool


class Ingreso(BaseModel):
    correo: Correo
    clave: Annotated[str, Field(max_length=128)]


class Alta(BaseModel):
    nombre: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)]
    correo: Correo
    clave: Clave


class Baja(BaseModel):
    clave: Annotated[str, Field(max_length=128)]


class Sesion(BaseModel):
    sesion: str
    cuenta: Cuenta


def cifrar(clave: str, sal: bytes | None = None) -> str:
    sal = sal or secrets.token_bytes(16)
    return f"{sal.hex()}${hashlib.scrypt(clave.encode(), salt=sal, n=2**14, r=8, p=1).hex()}"


def coincide(clave: str, guardada: str) -> bool:
    return hmac.compare_digest(cifrar(clave, bytes.fromhex(guardada.split("$")[0])), guardada)


# Para que un correo sin cuenta tarde lo mismo que una clave equivocada.
NADIE = cifrar(secrets.token_hex())


def huella(sesion: str) -> str:
    return hashlib.sha256(sesion.encode()).hexdigest()


def cuenta_opcional(
    base: Base, enviada: Annotated[HTTPAuthorizationCredentials | None, Depends(credencial)]
) -> Cuenta | None:
    if enviada is None:
        return None
    fila = base.execute(
        "SELECT c.* FROM sesiones s JOIN cuentas c ON c.id = s.cuenta WHERE s.huella = ? AND s.vence > ?",
        (huella(enviada.credentials), time()),
    ).fetchone()
    if fila is None:
        raise HTTPException(401, "Tu sesión venció. Inicia sesión de nuevo.")
    return Cuenta(**fila)


def cuenta_obligatoria(cuenta: Annotated[Cuenta | None, Depends(cuenta_opcional)]) -> Cuenta:
    if cuenta is None:
        raise HTTPException(401, "Inicia sesión para hacer esto.")
    return cuenta


Quiza = Annotated[Cuenta | None, Depends(cuenta_opcional)]
Persona = Annotated[Cuenta, Depends(cuenta_obligatoria)]


def _abrir_sesion(base: sqlite3.Connection, cuenta: sqlite3.Row) -> Sesion:
    sesion = secrets.token_urlsafe(32)
    base.execute("DELETE FROM sesiones WHERE vence <= ?", (time(),))
    vence = int(time()) + SESION_S
    base.execute("INSERT INTO sesiones VALUES (?, ?, ?)", (huella(sesion), cuenta["id"], vence))
    return Sesion(sesion=sesion, cuenta=Cuenta(**cuenta))


def _buscar(base: sqlite3.Connection, correo: str) -> sqlite3.Row | None:
    return base.execute("SELECT * FROM cuentas WHERE correo = ?", (correo,)).fetchone()


@rutas.post("/cuentas", status_code=201, dependencies=[Depends(altas)])
def registrarse(alta: Alta, base: Base) -> Sesion:
    try:
        base.execute(
            "INSERT INTO cuentas (nombre, correo, clave) VALUES (?, ?, ?)",
            (alta.nombre, alta.correo, cifrar(alta.clave)),
        )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Ya hay una cuenta con ese correo.") from None
    return _abrir_sesion(base, _buscar(base, alta.correo))


@rutas.post("/sesiones", status_code=201, dependencies=[Depends(ingresos)])
def iniciar_sesion(ingreso: Ingreso, base: Base, pedido: Request) -> Sesion:
    quien = f"{origen(pedido)} {ingreso.correo}"
    fallos.usar(quien)
    cuenta = _buscar(base, ingreso.correo)
    if not coincide(ingreso.clave, cuenta["clave"] if cuenta else NADIE):
        raise HTTPException(401, "El correo o la contraseña no coinciden.")
    fallos.olvidar(quien)
    return _abrir_sesion(base, cuenta)


@rutas.delete("/sesiones", status_code=204)
def cerrar_sesion(
    _: Persona, base: Base, enviada: Annotated[HTTPAuthorizationCredentials, Depends(credencial)]
) -> None:
    base.execute("DELETE FROM sesiones WHERE huella = ?", (huella(enviada.credentials),))


@rutas.get("/cuenta")
def mi_cuenta(cuenta: Persona) -> Cuenta:
    return cuenta


@rutas.post("/cuenta/borrar", status_code=204)
def borrar_cuenta(baja: Baja, cuenta: Persona, base: Base) -> None:
    """Las líneas publicadas quedan sin autor; las que nadie revisó se borran."""
    fallos.usar(f"baja {cuenta.id}")
    if not coincide(baja.clave, _buscar(base, cuenta.correo)["clave"]):
        raise HTTPException(403, "La contraseña no coincide.")
    base.execute("DELETE FROM lineas WHERE autor = ? AND NOT publica", (cuenta.id,))
    base.execute("DELETE FROM cuentas WHERE id = ?", (cuenta.id,))
