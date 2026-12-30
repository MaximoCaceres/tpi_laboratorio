from sqlalchemy import event
from app.config.database import engine


def test_categorias(client, admin, categoria):
    url = f"/categorias/{categoria['id']}"
    assert (
        client.post(
            "/categorias/", headers=admin, json={"nombre": categoria["nombre"]}
        ).status_code
        == 409
    )
    assert (
        client.put(url, headers=admin, json={"descripcion": "Cambio"}).json()[
            "descripcion"
        ]
        == "Cambio"
    )
    assert client.delete(url, headers=admin).status_code == 204


def test_libros(client, admin, libro, datos, categoria):
    url = f"/libros/{libro['id']}"
    assert libro["editorial"] == ""
    assert client.post("/libros/", headers=admin, json=datos).status_code == 409
    assert (
        client.post(
            "/libros/", headers=admin, json=datos | {"categoria_id": 9999999}
        ).status_code
        == 404
    )
    assert (
        client.put(url, headers=admin, json={"isbn": "1234567890"}).status_code == 422
    )
    assert (
        client.put(url, headers=admin, json={"isbn": "0-306-40615-2"}).json()["isbn"]
        == "0306406152"
    )
    assert (
        client.post(
            "/libros/", headers=admin, json=datos | {"isbn": "0306406152"}
        ).status_code
        == 409
    )
    assert (
        client.delete(f"/categorias/{categoria['id']}", headers=admin).status_code
        == 409
    )
    for tipo, q in [
        ("isbn", "0-306"),
        ("titulo", "Ficc"),
        ("autor", "Borges"),
        ("categoria", categoria["nombre"]),
    ]:
        r = client.post(
            "/libros/buscar", headers=admin, json={"tipo": tipo, "query": q}
        )
        assert libro["id"] in [x["id"] for x in r.json()]
    assert client.delete(url, headers=admin).status_code == 204
    assert client.get(url, headers=admin).status_code == 404
    assert (
        client.post(
            "/prestamos/", headers=admin, json={"libro_id": libro["id"]}
        ).status_code
        == 404
    )


def test_consultas(client, admin, libro, datos):
    for isbn in ("9780132350884", "9780201633610", "9780131103627"):
        assert (
            client.post(
                "/libros/", headers=admin, json=datos | {"isbn": isbn}
            ).status_code
            == 201
        )
    queries = []

    def log(conn, cursor, statement, *args):
        if statement.lstrip().upper().startswith("SELECT"):
            queries.append(statement)

    event.listen(engine, "before_cursor_execute", log)
    try:
        r = client.get("/libros/?limit=4", headers=admin)
        assert len(r.json()) == 4
        assert len(queries) == 2  # usuario y catálogo completo
    finally:
        event.remove(engine, "before_cursor_execute", log)
