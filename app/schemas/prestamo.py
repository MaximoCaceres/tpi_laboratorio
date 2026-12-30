from datetime import UTC, datetime, timedelta

from pydantic import BaseModel, computed_field, field_validator

from app.config.settings import settings

from .libros import LibroResponse
from .usuario import UsuarioResponse


class PrestamoBase(BaseModel):
    libro_id: int
    usuario_id: int


class PrestamoCreate(BaseModel):
    libro_id: int
    usuario_id: int | None = None


class PrestamoUpdate(BaseModel):
    fecha_devolucion: datetime | None = None


class PrestamoResponse(PrestamoBase):
    id: int
    fecha_prestamo: datetime
    fecha_devolucion: datetime | None = None
    esta_activo: bool

    @field_validator("fecha_prestamo", "fecha_devolucion")
    @classmethod
    def normalizar_utc(cls, value):
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value

    @computed_field
    @property
    def fecha_devolucion_esperada(self) -> datetime:
        return self.fecha_prestamo + timedelta(days=settings.LOAN_DAYS)

    libro: LibroResponse
    usuario: UsuarioResponse

    model_config = {"from_attributes": True}


class PrestamoDevolucion(BaseModel):
    prestamo_id: int


class PrestamoHistorial(BaseModel):
    usuario_id: int | None = None
    activos: bool = False
    page: int = 1
    size: int = 10
