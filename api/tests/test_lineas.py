import pytest

# Una zona del sur que la red de ejemplo no cubre.
A, B, C = (-16.600, -68.080), (-16.600, -68.060), (-16.580, -68.060)
LINEA = {
    "nombre": "Prueba 1",
    "modo": "minibus",
    "sindicato": "Sindicato de prueba",
    "sentido": "Ida",
    "paradas": [{"nombre": n, "lat": p[0], "lng": p[1]} for n, p in zip("ABC", (A, B, C))],
}


def viaje(servidor, desde=A, hasta=C, headers=None):
    cuerpo = {"origen": desde, "destino": hasta, "modos": ["minibus"]}
    return servidor.post("/viajes", json=cuerpo, headers=headers or {})


def test_registrar_pide_una_cuenta(servidor):
    assert servidor.post("/lineas/registradas", json=LINEA).status_code == 401


def test_quien_la_registra_la_usa_enseguida(servidor, persona):
    ana, beto = persona("ana"), persona("beto")
    linea = servidor.post("/lineas/registradas", json=LINEA, headers=ana).json()
    assert linea["mia"] and not linea["publica"] and linea["autor"] == "ana"
    assert viaje(servidor, headers=ana).json()[0]["tramos"][1]["linea"] == "Prueba 1"
    assert viaje(servidor, headers=beto).status_code == 404
    assert viaje(servidor).status_code == 404
    assert servidor.get("/lineas/registradas", headers=beto).json() == []


def test_publicada_la_usan_todos(servidor, persona):
    ana, admin = persona("ana"), persona("admin", admin=True)
    id = servidor.post("/lineas/registradas", json=LINEA, headers=ana).json()["id"]
    assert servidor.post(f"/lineas/registradas/{id}/publicar", headers=ana).status_code == 403
    assert servidor.post(f"/lineas/registradas/{id}/publicar", headers=admin).json()["publica"]
    assert viaje(servidor).status_code == 200
    [vista] = servidor.get("/lineas/registradas").json()
    assert vista["nombre"] == "Prueba 1" and not vista["mia"]
    assert "correo" not in vista


def test_corregirla_la_devuelve_a_revision(servidor, persona):
    ana, admin = persona("ana"), persona("admin", admin=True)
    ruta = f"/lineas/registradas/{servidor.post('/lineas/registradas', json=LINEA, headers=ana).json()['id']}"
    servidor.post(f"{ruta}/publicar", headers=admin)
    corregida = servidor.put(ruta, json={**LINEA, "nombre": "Prueba 2"}, headers=ana).json()
    assert corregida["nombre"] == "Prueba 2" and not corregida["publica"]
    assert viaje(servidor).status_code == 404
    assert viaje(servidor, headers=ana).json()[0]["tramos"][1]["linea"] == "Prueba 2"


def test_solo_la_cambia_quien_la_registro(servidor, persona):
    ana, beto = persona("ana"), persona("beto")
    ruta = f"/lineas/registradas/{servidor.post('/lineas/registradas', json=LINEA, headers=ana).json()['id']}"
    assert servidor.delete(ruta, headers=beto).status_code == 404
    servidor.post(f"{ruta}/publicar", headers=persona("admin", admin=True))
    assert servidor.put(ruta, json=LINEA, headers=beto).status_code == 403
    assert servidor.delete(ruta, headers=ana).status_code == 204
    assert viaje(servidor, headers=ana).status_code == 404


def test_respeta_el_sentido(servidor, persona):
    ana = persona("ana")
    ruta = f"/lineas/registradas/{servidor.post('/lineas/registradas', json=LINEA, headers=ana).json()['id']}"
    assert viaje(servidor, C, A, ana).status_code == 404
    servidor.put(ruta, json={**LINEA, "sentido": "Ida y vuelta"}, headers=ana)
    assert viaje(servidor, C, A, ana).json()[0]["tramos"][1]["sentido"] == "Vuelta"


def test_una_linea_no_vigente_no_se_usa(servidor, persona):
    ana = persona("ana")
    servidor.post("/lineas/registradas", json={**LINEA, "vigente": False}, headers=ana)
    assert viaje(servidor, headers=ana).status_code == 404
    assert len(servidor.get("/lineas/registradas", headers=ana).json()) == 1


def test_al_minibus_se_sube_entre_paradas_y_al_teleferico_no(servidor, persona):
    ana, mitad = persona("ana"), (-16.600, -68.070)
    servidor.post("/lineas/registradas", json=LINEA, headers=ana)
    assert viaje(servidor, mitad, C, ana).status_code == 200
    servidor.post("/lineas/registradas", json={**LINEA, "modo": "teleferico"}, headers=ana)
    cuerpo = {"origen": mitad, "destino": C, "modos": ["teleferico"]}
    assert servidor.post("/viajes", json=cuerpo, headers=ana).status_code == 404


@pytest.mark.parametrize("cambio", [
    {"nombre": ""},
    {"modo": "taxi"},
    {"paradas": LINEA["paradas"][:1]},
    {"paradas": [LINEA["paradas"][0]] * 2},
    {"paradas": [{"nombre": "Lima", "lat": -12.0, "lng": -77.0}, LINEA["paradas"][0]]},
])
def test_rechaza_lineas_invalidas(servidor, persona, cambio):
    respuesta = servidor.post("/lineas/registradas", json={**LINEA, **cambio}, headers=persona("ana"))
    assert respuesta.status_code == 422


def test_borrar_la_cuenta_conserva_lo_publicado(servidor, persona):
    ana, admin = persona("ana"), persona("admin", admin=True)
    id = servidor.post("/lineas/registradas", json=LINEA, headers=ana).json()["id"]
    servidor.post("/lineas/registradas", json={**LINEA, "nombre": "Sin revisar"}, headers=ana)
    servidor.post(f"/lineas/registradas/{id}/publicar", headers=admin)
    servidor.post("/cuenta/borrar", json={"clave": "clave-de-prueba"}, headers=ana)
    [queda] = servidor.get("/lineas/registradas", headers=admin).json()
    assert queda["nombre"] == "Prueba 1" and queda["autor"] is None
