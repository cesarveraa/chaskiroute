import pytest
from fastapi.testclient import TestClient

from app.datos import DATOS
from app.lineas import obtener_red
from app.main import app
from app.red import Recorrido, Red
from app.rutas import Preferencias, buscar_viajes

LAT, LNG = -16.5, -68.13


def punto(este: float, norte: float) -> tuple[float, float]:
    """Punto a tantos metros al este y al norte de una esquina de referencia."""
    return LAT + norte / 111_320, LNG + este / 106_740


def linea(nombre, *extremos, modo="minibus", paso=100):
    puntos = []
    for (x1, y1), (x2, y2) in zip(extremos, extremos[1:]):
        partes = max(abs(x2 - x1), abs(y2 - y1)) // paso
        puntos += [punto(x1 + (x2 - x1) * i / partes, y1 + (y2 - y1) * i / partes) for i in range(partes + 1)]
    return Recorrido(nombre, modo, "Ida", puntos)


@pytest.fixture
def red():
    return Red([
        linea("A", (0, 0), (5000, 0)),
        linea("B", (5000, 100), (5000, 5000)),
        linea("Roja", (0, 0), (0, 5000), modo="teleferico", paso=1000),
    ])


def test_linea_directa(red):
    [viaje] = buscar_viajes(red, punto(0, 50), punto(4000, 50), Preferencias())
    assert viaje.lineas == ("A",)
    assert [t.tipo for t in viaje.tramos] == ["caminata", "minibus", "caminata"]
    assert viaje.tramos[1].distancia_m == pytest.approx(4000, abs=150)


def test_transbordo_caminando_a_otra_linea(red):
    viaje = buscar_viajes(red, punto(0, 0), punto(5000, 4500), Preferencias())[0]
    assert viaje.lineas == ("A", "B")
    assert viaje.transbordos == 1


def test_sin_transbordos_no_combina_lineas(red):
    assert buscar_viajes(red, punto(0, 0), punto(5000, 4500), Preferencias(max_transbordos=0)) == []


def test_respeta_el_sentido(red):
    assert buscar_viajes(red, punto(4000, 0), punto(0, 0), Preferencias()) == []


def test_filtra_por_modo(red):
    solo_teleferico = Preferencias(modos=frozenset({"teleferico"}))
    assert buscar_viajes(red, punto(0, 0), punto(4000, 0), solo_teleferico) == []
    assert buscar_viajes(red, punto(0, 0), punto(0, 4000), solo_teleferico)[0].lineas == ("Roja",)


def test_ofrece_caminar_si_es_cerca(red):
    viajes = buscar_viajes(red, punto(0, 0), punto(300, 0), Preferencias())
    assert viajes[0].lineas == ()


def test_prefiere_el_directo_si_tarda_poco_mas():
    red = Red([
        linea("Directa", (0, 0), (0, 200), (5000, 200), (5000, 0)),
        linea("Roja", (0, 0), (2500, 0), modo="teleferico", paso=500),
        linea("Verde", (2500, 0), (5000, 0), modo="teleferico", paso=500),
    ])
    primero, segundo = buscar_viajes(red, punto(0, 0), punto(5000, 0), Preferencias())
    assert primero.lineas == ("Directa",) and segundo.lineas == ("Roja", "Verde")
    assert primero.duracion_s > segundo.duracion_s


def test_junta_las_lineas_que_hacen_lo_mismo():
    red = Red([
        linea("1", (0, 0), (5000, 0)),
        linea("22", (-1000, 0), (6000, 0)),
        linea("3", (5000, 0), (0, 0)),
        linea("4", (0, 0), (0, 3000), (5000, 3000), (5000, 0)),
    ])
    primero, segundo = buscar_viajes(red, punto(200, 0), punto(4800, 0), Preferencias())
    tramo = primero.tramos[1]
    assert {tramo.linea, *tramo.tambien} == {"1", "22"}
    assert segundo.lineas == ("4",)


def test_los_tramos_estan_conectados(red):
    origen, destino = punto(30, 40), punto(4980, 4500)
    tramos = buscar_viajes(red, origen, destino, Preferencias())[0].tramos
    assert tramos[0].desde == origen and tramos[-1].hasta == destino
    assert all(a.hasta == b.desde for a, b in zip(tramos, tramos[1:]))


def test_red_vacia():
    with pytest.raises(ValueError):
        Red([])


@pytest.fixture(scope="module")
def red_ejemplo():
    return Red.desde_csv(DATOS / "ejemplo.csv")


@pytest.fixture
def cliente(red_ejemplo):
    app.dependency_overrides[obtener_red] = lambda: red_ejemplo
    yield TestClient(app)
    app.dependency_overrides.clear()


class TestConDatosDeEjemplo:
    """Usan la red inventada de datos/ejemplo.csv."""

    PUNTOS = {
        "chasquipampa": (-16.5336, -68.0371),
        "irpavi": (-16.5300, -68.0890),
        "16_de_julio": (-16.4976, -68.1643),
        "cementerio": (-16.4980, -68.1535),
        "obrajes": (-16.5236, -68.1105),
        "centro": (-16.5048, -68.1300),
    }

    @pytest.mark.parametrize("origen", PUNTOS)
    @pytest.mark.parametrize("destino", PUNTOS)
    def test_nunca_repite_linea_ni_opcion(self, red_ejemplo, origen, destino):
        if origen == destino:
            return
        viajes = buscar_viajes(
            red_ejemplo, self.PUNTOS[origen], self.PUNTOS[destino], Preferencias(max_caminata_m=1000)
        )
        assert viajes
        for viaje in viajes:
            assert len(set(viaje.lineas)) == len(viaje.lineas)
        assert len({v.lineas for v in viajes}) == len(viajes)

    def test_api_responde_un_viaje(self, cliente):
        cuerpo = {
            "origen": [-16.515, -68.170],
            "destino": [-16.512, -68.124],
            "modos": ["teleferico"],
        }
        respuesta = cliente.post("/viajes", json=cuerpo)
        assert respuesta.status_code == 200
        assert respuesta.json()[0]["tramos"][1]["linea"] == "Ejemplo 5"

    def test_api_sin_viaje(self, cliente):
        cuerpo = {"origen": [-17.5, -68.0], "destino": self.PUNTOS["centro"]}
        assert cliente.post("/viajes", json=cuerpo).status_code == 404

    def test_api_rechaza_coordenadas_invalidas(self, cliente):
        cuerpo = {"origen": [120, 0], "destino": self.PUNTOS["centro"]}
        assert cliente.post("/viajes", json=cuerpo).status_code == 422
