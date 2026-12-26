from contextlib import closing

from app import cuentas, datos

ANA = {"nombre": "Ana", "correo": "Ana@Ejemplo.com ", "clave": "clave-de-prueba"}


def test_registrarse_y_volver_a_entrar(servidor):
    alta = servidor.post("/cuentas", json=ANA)
    assert alta.status_code == 201
    assert alta.json()["cuenta"] == {"id": 1, "nombre": "Ana", "correo": "ana@ejemplo.com", "admin": False}

    ingreso = servidor.post("/sesiones", json={"correo": "ANA@ejemplo.com", "clave": ANA["clave"]})
    cabecera = {"Authorization": f"Bearer {ingreso.json()['sesion']}"}
    assert servidor.get("/cuenta", headers=cabecera).json()["nombre"] == "Ana"


def test_no_se_repite_el_correo(servidor):
    servidor.post("/cuentas", json=ANA)
    assert servidor.post("/cuentas", json=ANA).status_code == 409


def test_rechaza_datos_invalidos(servidor):
    for cambio in ({"correo": "ana"}, {"clave": "corta"}, {"nombre": " "}):
        assert servidor.post("/cuentas", json={**ANA, **cambio}).status_code == 422


def test_clave_equivocada_y_correo_desconocido_responden_igual(servidor):
    servidor.post("/cuentas", json=ANA)
    mala = servidor.post("/sesiones", json={"correo": "ana@ejemplo.com", "clave": "otra-clave"})
    nadie = servidor.post("/sesiones", json={"correo": "nadie@ejemplo.com", "clave": "otra-clave"})
    assert mala.status_code == nadie.status_code == 401
    assert mala.json() == nadie.json()


def test_frena_los_intentos_seguidos(servidor):
    servidor.post("/cuentas", json=ANA)
    ingreso = {"correo": "ana@ejemplo.com", "clave": "otra-clave"}
    estados = [servidor.post("/sesiones", json=ingreso).status_code for _ in range(11)]
    assert estados == [401] * 10 + [429]


def test_cerrar_sesion_la_anula(servidor, persona):
    ana = persona("ana")
    assert servidor.delete("/sesiones", headers=ana).status_code == 204
    assert servidor.get("/cuenta", headers=ana).status_code == 401


def test_la_sesion_vence(servidor, persona, monkeypatch):
    monkeypatch.setattr(cuentas, "SESION_S", -1)
    assert servidor.get("/cuenta", headers=persona("ana")).status_code == 401


def test_no_guarda_claves_ni_sesiones_legibles(servidor, persona):
    sesion = persona("ana")["Authorization"].removeprefix("Bearer ")
    with closing(datos.conectar(datos.BASE)) as base:
        guardado = "\n".join(base.iterdump())
    assert "clave-de-prueba" not in guardado
    assert sesion not in guardado


def test_borrar_la_cuenta_pide_la_clave(servidor, persona):
    ana = persona("ana")
    assert servidor.post("/cuenta/borrar", json={"clave": "otra"}, headers=ana).status_code == 403
    assert servidor.post("/cuenta/borrar", json={"clave": "clave-de-prueba"}, headers=ana).status_code == 204
    assert servidor.get("/cuenta", headers=ana).status_code == 401


def test_rechaza_envios_enormes(servidor):
    assert servidor.post("/cuentas", json={**ANA, "nombre": "a" * 300_000}).status_code == 413
