from datetime import timedelta
from app.security.security import create_access_token


def test_registro_login(client):
    datos = dict(nombre="Prueba", email="prueba@example.com", password="Prueba1234")
    for cambio in (
        {"password": "a"},
        {"email": "incorrecto"},
        {"nombre": "  "},
        {"rol": "bibliotecario"},
    ):
        r = client.post("/auth/register", json=datos | cambio)
        assert r.status_code == 422 and "Prueba1234" not in r.text
    r = client.post("/auth/register", json=datos)
    assert r.status_code == 201 and r.json()["rol"] == "cliente"
    assert client.post("/auth/register", json=datos).status_code == 409
    assert (
        client.post("/auth/login", json=datos | {"password": "equivocada"}).status_code
        == 401
    )
    token = client.post("/auth/login", json=datos).json()["access_token"]
    assert (
        client.get(
            "/usuarios/me", headers={"Authorization": "Bearer " + token}
        ).status_code
        == 200
    )


def test_autorizacion(client, cuentas, lector, admin):
    uid = cuentas[1][0]
    for token in (
        "incorrecto",
        create_access_token({"sub": str(uid)}, timedelta(minutes=-1)),
    ):
        assert (
            client.get(
                "/usuarios/me", headers={"Authorization": "Bearer " + token}
            ).status_code
            == 401
        )
    assert client.get("/libros/").status_code == 401
    assert client.get("/dashboard/estadisticas", headers=lector).status_code == 403
    assert (
        client.put(
            "/usuarios/me", headers=lector, json={"rol": "bibliotecario"}
        ).status_code
        == 422
    )
    assert (
        client.put(
            f"/usuarios/{uid}", headers=lector, json={"rol": "bibliotecario"}
        ).status_code
        == 403
    )
    assert (
        client.put(f"/usuarios/{uid}", headers=admin, json={"nombre": "Cambio"}).json()[
            "nombre"
        ]
        == "Cambio"
    )
    assert client.delete(f"/usuarios/{uid}", headers=admin).status_code == 204
    assert client.get("/usuarios/me", headers=lector).status_code == 401
