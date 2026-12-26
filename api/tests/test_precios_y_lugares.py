import pytest

from app import lineas
from app.rutas import Tramo, Viaje
from app.tarifas import precio_bs, tarifas


def tramo(tipo, km):
    return Tramo(tipo, (0, 0), (0, 0), [], km * 1000, 0)


@pytest.mark.parametrize(("tramos", "esperado"), [
    ([("minibus", 3)], "primera"),
    ([("minibus", 9)], "largo"),
])
def test_minibus_cobra_por_largo(tramos, esperado):
    assert precio_bs(Viaje([tramo(*t) for t in tramos])) == tarifas()["minibus"][esperado]


def test_el_transbordo_del_teleferico_cuesta_menos():
    tarifa = tarifas()["teleferico"]
    viaje = Viaje([tramo("teleferico", 3), tramo("caminata", 0.1), tramo("teleferico", 2)])
    assert precio_bs(viaje) == tarifa["primera"] + tarifa["transbordo"]


def test_taxi(servidor):
    cuerpo = {"origen": [-16.50, -68.13], "destino": [-16.53, -68.09], "modos": ["taxi"]}
    [viaje] = servidor.post("/viajes", json=cuerpo).json()
    [unico] = viaje["tramos"]
    assert unico["tipo"] == "taxi"
    assert viaje["precio_bs"] == round(5 * unico["distancia_m"] / 1000)
    assert viaje["co2_kg"] > 0


def test_busca_lugares_sin_tildes(servidor):
    nombres = [x["nombre"] for x in servidor.get("/lugares", params={"q": "plaza espana"}).json()]
    assert "Plaza España" in nombres
    assert servidor.get("/lugares", params={"q": "¿?"}).json() == []


def test_el_lugar_mas_cercano(servidor):
    [plaza, *_] = servidor.get("/lugares", params={"q": "plaza murillo"}).json()
    donde = {"lat": plaza["lat"], "lng": plaza["lng"]}
    assert servidor.get("/lugares/cerca", params=donde).json()["nombre"] == plaza["nombre"]
    assert servidor.get("/lugares/cerca", params={"lat": 0, "lng": 0}).json() is None


def test_entrega_la_red_de_ejemplo(servidor):
    assert servidor.get("/lineas").json() == {
        "lineas": {"minibus": 2, "pumakatari": 2, "teleferico": 2},
        "fuente": "ejemplo",
    }
    assert len(servidor.get("/red").json()["recorridos"]) == 12


def test_los_recorridos_privados_no_se_entregan(servidor):
    (lineas.DATOS / "privado").mkdir()
    (lineas.DATOS / "ejemplo.csv").rename(lineas.DATOS / "privado" / "reales.csv")
    lineas.red_base.cache_clear()
    assert servidor.get("/lineas").json()["fuente"] == "privada"
    assert servidor.get("/red").json() == {"fuente": "privada", "recorridos": []}
