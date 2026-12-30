"""Prueba opcional del panel en Chromium con una base temporal."""

import os
import secrets
import socket
import threading
import time
from tempfile import TemporaryDirectory
from pathlib import Path

import uvicorn
from alembic import command
from alembic.config import Config
from playwright.sync_api import expect, sync_playwright


def probar(url, clave):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = browser.new_page()
        page.set_default_timeout(6000)
        errors, requests = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append((r.method, r.url)))
        page.route(
            "https://cdnjs.cloudflare.com/**",
            lambda r: r.fulfill(body="", content_type="text/css"),
        )
        page.goto(url + "/panel/")

        def login(nombre):
            page.fill("#login-email", nombre + "@example.com")
            page.fill("#login-password", clave)
            page.click('#login-form button[type="submit"]')
            expect(page.locator("#user-name")).to_contain_text(nombre)

        page.click("#show-register")
        for campo, valor in [
            ("name", "lector"),
            ("email", "lector@example.com"),
            ("password", clave),
            ("confirm-password", clave),
        ]:
            page.fill("#register-" + campo, valor)
        page.click('#register-form button[type="submit"]')

        def verificar_panel(admin):
            expect(page.locator("#user-role")).to_have_text(
                "Bibliotecario" if admin else "Cliente"
            )
            for width in (1366, 390, 320):
                page.set_viewport_size({"width": width, "height": 840})
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                )
                expect(page.locator("#menu-books")).to_be_visible()
                assert page.is_visible("#menu-users") == admin
                for table, count in [("books", 5), ("categories", 2), ("loans", 5)]:
                    body = page.locator(f"#{table}-table-body")
                    headers = body.locator("xpath=..").locator("th:not([hidden])")
                    expect(headers).to_have_count(count + int(admin))
                    expect(body.locator("tr").first.locator("td")).to_have_count(
                        count + int(admin)
                    )
                    assert ("Acciones" in headers.all_text_contents()) == (
                        admin or table == "loans"
                    )
                    assert ("Lector" in headers.all_text_contents()) == (
                        admin and table == "loans"
                    )
                expect(page.locator(".return-btn")).to_be_visible()
            page.set_viewport_size({"width": 1366, "height": 840})

        login("admin")
        page.click("#add-category-btn")
        page.fill("#categoria-nombre", "Cuentos")
        page.click("#save-category-btn")
        page.click("#add-book-btn")
        page.fill("#libro-titulo", "Ficciones <b>texto</b>")
        page.fill("#libro-autor", "Borges")
        page.fill("#libro-isbn", "9780306406157")
        page.select_option("#libro-categoria", label="Cuentos")
        page.click("#save-book-btn")
        expect(page.locator("#books-table-body")).to_contain_text("<b>texto</b>")
        assert not page.locator("#books-table-body b").count()
        page.fill("#book-search", "Ficciones")
        with page.expect_response("**/libros/buscar"):
            page.click("#search-btn")
        assert sum("/libros/buscar" in path for _, path in requests) == 1
        page.click("#add-loan-btn")
        page.select_option("#loan-book-id", index=1)
        page.select_option("#loan-user-id", "2")
        page.click('#new-loan-form button[type="submit"]')
        rows = page.locator("#loans-table-body tr:has(.return-btn)")
        expect(rows).to_contain_text("lector")
        expect(page.locator("#prestamos-count")).to_have_text("1")
        verificar_panel(True)
        page.once("dialog", lambda d: d.dismiss())
        rows.locator(".return-btn").click()
        page.reload()
        expect(rows).to_have_count(1)
        assert not any(m == "PATCH" for m, _ in requests)
        page.once("dialog", lambda d: d.accept())
        rows.locator(".return-btn").click()
        expect(rows).to_have_count(0)
        expect(page.locator("#prestamos-count")).to_have_text("0")
        assert sum(m == "PATCH" for m, _ in requests) == 1
        page.click("#menu-users")
        expect(page.locator("#users-list-body")).to_contain_text("lector")
        page.click("#close-users-modal")
        page.click("#logout-btn")
        expect(page.locator("#login-form")).to_be_visible()
        requests.clear()
        login("lector")
        expect(page.locator("#loans-table-body")).to_contain_text("No hay")
        expect(page.locator("#add-book-btn")).to_be_hidden()
        assert not any(
            "/dashboard/" in p or p.endswith("/prestamos/activos") for _, p in requests
        )
        expect(page.locator("#loans-table-body td")).to_have_attribute("colspan", "5")
        expect(page.locator("#add-loan-btn")).to_have_text("Solicitar préstamo")
        page.click("#add-loan-btn")
        expect(page.locator("#loan-user-id")).to_be_hidden()
        page.select_option("#loan-book-id", index=1)
        page.click('#new-loan-form button[type="submit"]')
        expect(rows).to_have_count(1)
        verificar_panel(False)
        page.once("dialog", lambda d: d.accept())
        rows.locator(".return-btn").click()
        expect(rows).to_have_count(0)
        assert not errors, errors
        browser.close()


def main():
    with TemporaryDirectory() as tmp, socket.socket() as sock:
        os.environ.update(
            DATABASE_URL="sqlite:///" + (Path(tmp) / "panel.db").as_posix(),
            SECRET_KEY=secrets.token_hex(32),
        )
        from app.main import app
        from app.config.database import SessionLocal, engine
        from app.models.usuario import Usuario, RolEnum
        from app.security.security import get_password_hash

        command.upgrade(Config("alembic.ini"), "head")
        clave = secrets.token_hex(12)
        with SessionLocal() as db:
            db.add(
                Usuario(
                    nombre="admin",
                    email="admin@example.com",
                    password=get_password_hash(clave),
                    rol=RolEnum.BIBLIOTECARIO,
                )
            )
            db.commit()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(0.05)
            probar(f"http://127.0.0.1:{port}", clave)
            print("OK — panel y permisos")
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            engine.dispose()


if __name__ == "__main__":
    main()
