import shutil

import pytest
from fastapi.testclient import TestClient

from app import cuentas, cuidado, datos, lineas, lugares, main
from app.datos import DATOS


@pytest.fixture
def servidor(tmp_path, monkeypatch):
    """Un servidor con base propia y la red de ejemplo, sin tocar datos/privado."""
    carpeta = tmp_path / "datos"
    carpeta.mkdir()
    shutil.copy(DATOS / "ejemplo.csv", carpeta)
    monkeypatch.setattr(datos, "BASE", tmp_path / "servidor.db")
    monkeypatch.setattr(lineas, "DATOS", carpeta)
    lineas.red_base.cache_clear()
    lineas._red_con.cache_clear()
    propios = (cuentas.altas, cuentas.ingresos, cuentas.fallos, lineas.cambios, lugares.consultas)
    for limite in (*propios, *cuidado.TODOS):
        limite._vistos.clear()
    with TestClient(main.app) as cliente:
        yield cliente
    lineas.red_base.cache_clear()
    lineas._red_con.cache_clear()


@pytest.fixture
def persona(servidor):
    """Crea cuentas: persona("ana") devuelve la cabecera de su sesión."""

    def crear(nombre: str, admin: bool = False) -> dict[str, str]:
        alta = {"nombre": nombre, "correo": f"{nombre}@ejemplo.com", "clave": "clave-de-prueba"}
        respuesta = servidor.post("/cuentas", json=alta)
        assert respuesta.status_code == 201, respuesta.text
        if admin:
            with datos.conectar(datos.BASE) as base:
                base.execute("UPDATE cuentas SET admin = 1 WHERE correo = ?", (alta["correo"],))
        return {"Authorization": f"Bearer {respuesta.json()['sesion']}"}

    return crear
