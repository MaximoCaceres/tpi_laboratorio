from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import declarative_base, sessionmaker

from .settings import settings

engine = create_engine(
    settings.DATABASE_URL.get_secret_value(),
    pool_pre_ping=True,
    pool_recycle=300,
    hide_parameters=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


def get_db():
    with SessionLocal() as db:
        yield db


def guardar(db, duplicado):
    """Confirma una operación y traduce restricciones de MySQL y SQLite."""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        code = getattr(exc.orig, "sqlite_errorcode", exc.orig.args[0])
        if code in (1062, 2067, 1555):
            raise HTTPException(409, duplicado) from exc
        if code in (1048, 1299):
            raise HTTPException(422, "Falta un dato obligatorio") from exc
        if code in (1451, 1452, 787):
            raise HTTPException(
                409, "Hay registros relacionados o inexistentes"
            ) from exc
        raise
