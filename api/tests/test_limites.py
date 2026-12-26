import pytest
from fastapi import HTTPException

from app import cuidado, limite, lineas
from app.limite import Limite, LimiteDistintos

VIAJE = {"origen": [-16.515, -68.170], "destino": [-16.512, -68.124]}


def buscar(servidor, headers=None):
    return servidor.post("/viajes", json=VIAJE, headers=headers or {})


def test_cada_quien_tiene_su_tope_y_vence(monkeypatch):
    ahora = 1000.0
    monkeypatch.setattr(limite, "monotonic", lambda: ahora)
    tope = Limite(2, 60)
    tope.usar("ana"), tope.usar("ana"), tope.usar("beto")
    with pytest.raises(HTTPException) as freno:
        tope.usar("ana")
    assert freno.value.status_code == 429 and freno.value.headers == {"Retry-After": "60"}
    ahora += 60
    tope.usar("ana")


def test_repetir_una_linea_no_gasta_el_tope():
    tope = LimiteDistintos(3, 60)
    for _ in range(10):
        tope.ver("ana", {"1", "2", "3"})
    with pytest.raises(HTTPException):
        tope.ver("ana", {"4"})
    tope.ver("ana", {"2"})


@pytest.mark.parametrize("direccion, red", [
    ("200.87.1.2", "200.87.1.2"),
    ("::ffff:200.87.1.2", "200.87.1.2"),
    ("2800:cd0:c303:f900:1::1", "2800:0cd0:c303:f900::/64"),
    ("2800:cd0:c303:f900:2::2", "2800:0cd0:c303:f900::/64"),
    ("testclient", "testclient"),
])
def test_origen(direccion, red):
    pedido = type("Pedido", (), {"client": type("Cliente", (), {"host": direccion})})
    assert limite.origen(pedido) == red


def test_con_cuenta_no_se_comparte_el_tope_de_la_red(servidor, persona, monkeypatch):
    ana = persona("ana")
    monkeypatch.setattr(cuidado.por_minuto, "usos", 2)
    assert [buscar(servidor).status_code for _ in range(3)] == [200, 200, 429]
    assert buscar(servidor, ana).status_code == 200


def test_crear_cuentas_no_saltea_el_tope_de_la_red(servidor, persona, monkeypatch):
    monkeypatch.setattr(cuidado.red_por_dia, "usos", 3)
    estados = [buscar(servidor, persona(f"persona{i}")).status_code for i in range(4)]
    assert estados == [200, 200, 200, 429]


def test_los_recorridos_privados_se_ven_de_a_pocos(servidor, monkeypatch):
    monkeypatch.setattr(cuidado.lineas_sin_cuenta, "usos", 0)
    assert buscar(servidor).status_code == 200
    (lineas.DATOS / "privado").mkdir()
    (lineas.DATOS / "ejemplo.csv").rename(lineas.DATOS / "privado" / "reales.csv")
    lineas.red_base.cache_clear()
    respuesta = buscar(servidor)
    assert respuesta.status_code == 429 and "tramos" not in respuesta.text
