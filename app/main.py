from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config.settings import settings
from app.middleware.error_handler import error_inesperado
from app.routers import auth, categoria, dashboard, libros, prestamos, usuario
from app.security.exceptions import DuplicateResourceException

app = FastAPI(title="Gestión de biblioteca", version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {key: e[key] for key in ("loc", "msg", "type")} for e in exc.errors()
            ]
        },
    )


@app.exception_handler(DuplicateResourceException)
async def conflicto(request, exc):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


app.add_exception_handler(Exception, error_inesperado)

for modulo in (libros, prestamos, categoria, usuario, auth, dashboard):
    app.include_router(modulo.router)


@app.get("/")
def estado():
    return {"message": "backend en funcionamiento"}


# Servir solo los recursos públicos. La raíz del proyecto contiene .env.

ROOT = Path(__file__).resolve().parents[1]


@app.get("/panel/", include_in_schema=False)
def panel():
    return FileResponse(ROOT / "index.html")


@app.get("/panel/styles.css", include_in_schema=False)
def estilos():
    return FileResponse(ROOT / "styles.css")


app.mount("/panel/js", StaticFiles(directory=ROOT / "js"), name="js")
