import os
import secrets
from tempfile import TemporaryDirectory

import pytest
from sqlalchemy.engine import make_url
from sqlalchemy import inspect
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

tmp = TemporaryDirectory()
url = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{tmp.name}/pruebas.db")
if "TEST_DATABASE_URL" in os.environ:
    destino = make_url(url)
    if destino.get_backend_name() != "mysql" or not (destino.database or "").endswith(
        "_test"
    ):
        raise RuntimeError("Usá una base MySQL vacía terminada en _test")

os.environ.update(DATABASE_URL=url, SECRET_KEY=secrets.token_hex(32), LOAN_DAYS="14")
from app.main import app
from app.config.database import SessionLocal, engine
from app.models.usuario import Usuario, RolEnum
from app.security.security import create_access_token, get_password_hash


@pytest.fixture(scope="session", autouse=True)
def esquema():
    if inspect(engine).get_table_names():
        pytest.fail("La base de prueba debe estar vacía")
    command.upgrade(Config("alembic.ini"), "head")
    yield
    engine.dispose()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def clave():
    return get_password_hash(secrets.token_hex(16))


@pytest.fixture
def cuentas(clave):
    with SessionLocal() as db:

        def alta(rol):
            u = Usuario(
                nombre="Prueba",
                email=f"{secrets.token_hex(8)}@example.com",
                password=clave,
                rol=rol,
            )
            db.add(u)
            db.commit()
            return u.id, {
                "Authorization": "Bearer " + create_access_token({"sub": str(u.id)})
            }

        return alta(RolEnum.BIBLIOTECARIO), alta(RolEnum.CLIENTE)


@pytest.fixture
def admin(cuentas):
    return cuentas[0][1]


@pytest.fixture
def lector(cuentas):
    return cuentas[1][1]


@pytest.fixture
def categoria(client, admin):
    data = {"nombre": secrets.token_hex(8)}
    r = client.post("/categorias/", json=data, headers=admin)
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def datos(categoria):
    base = "978" + str(secrets.randbelow(10**9)).zfill(9)
    digito = -sum(int(n) * (1 if i % 2 == 0 else 3) for i, n in enumerate(base)) % 10
    return dict(
        titulo="Ficciones",
        autor="Borges",
        isbn=base + str(digito),
        categoria_id=categoria["id"],
    )


@pytest.fixture
def libro(client, admin, datos):
    r = client.post("/libros/", headers=admin, json=datos)
    assert r.status_code == 201, r.text
    return r.json()
