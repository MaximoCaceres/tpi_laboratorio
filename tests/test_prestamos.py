from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier
import pytest
from app.config.database import engine


def test_ciclo(client, admin, lector, cuentas, libro):
    uid = cuentas[1][0]
    url = f"/libros/{libro['id']}"
    body = {"libro_id": libro["id"], "usuario_id": uid}

    def prestar(headers, **extra):
        return client.post("/prestamos/", headers=headers, json=body | extra)

    assert prestar(lector, usuario_id=cuentas[0][0]).status_code == 403
    assert prestar(admin, usuario_id=9999999).status_code == 404
    assert prestar(admin, libro_id=9999999).status_code == 404
    p = prestar(admin).json()
    assert p["usuario_id"] == uid and not p["libro"]["disponible"]
    assert datetime.fromisoformat(
        p["fecha_devolucion_esperada"]
    ) - datetime.fromisoformat(p["fecha_prestamo"]) == timedelta(days=14)
    assert not client.get(url, headers=lector).json()["disponible"]
    assert prestar(lector).status_code == 409
    assert client.delete(url, headers=admin).status_code == 409
    assert client.delete(f"/usuarios/{uid}", headers=admin).status_code == 409
    assert (
        client.get("/prestamos/mis-prestamos/activos", headers=lector).json()[0]["id"]
        == p["id"]
    )
    assert (
        client.get("/dashboard/estadisticas", headers=admin).json()["estadisticas"][
            "prestamos_activos"
        ]
        >= 1
    )
    devolver = f"/prestamos/{p['id']}/devolver"
    assert client.patch(devolver, headers=lector).json()["libro"]["disponible"]
    assert client.patch(devolver, headers=lector).status_code == 409
    nuevo = prestar(lector).json()
    assert (
        client.post(
            "/prestamos/devolver", headers=admin, json={"prestamo_id": nuevo["id"]}
        ).status_code
        == 200
    )
    assert client.delete(url, headers=admin).status_code == 204
    assert client.delete(f"/usuarios/{uid}", headers=admin).status_code == 204
    assert (
        len(client.get(f"/prestamos/usuario/{uid}/historial", headers=admin).json())
        == 2
    )


def test_ajeno(client, admin, lector, libro):
    p = client.post("/prestamos/", headers=admin, json={"libro_id": libro["id"]}).json()
    url = f"/prestamos/{p['id']}"
    assert client.get(url, headers=lector).status_code == 403
    assert client.patch(url + "/devolver", headers=lector).status_code == 403
    assert client.patch(url + "/devolver", headers=admin).status_code == 200


@pytest.mark.skipif(engine.dialect.name != "mysql", reason="Requiere InnoDB")
def test_concurrencia(client, admin, lector, libro):
    def simultaneas(fn):
        barrera = Barrier(2, timeout=10)

        def ejecutar(h):
            barrera.wait()
            return fn(h)

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(ejecutar, [admin, lector]))

    altas = simultaneas(
        lambda h: client.post("/prestamos/", headers=h, json={"libro_id": libro["id"]})
    )
    assert sorted(r.status_code for r in altas) == [201, 409]
    pid = next(r.json()["id"] for r in altas if r.status_code == 201)
    bajas = simultaneas(
        lambda _: client.patch(f"/prestamos/{pid}/devolver", headers=admin)
    )
    assert sorted(r.status_code for r in bajas) == [200, 409]
