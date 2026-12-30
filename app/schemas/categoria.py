from pydantic import BaseModel, Field, field_validator


class CategoriaBase(BaseModel):
    nombre: str = Field(max_length=50)
    descripcion: str | None = Field(None, max_length=255)

    @field_validator("nombre")
    def validar_nombre(cls, v):
        if not v.strip():
            raise ValueError("El nombre no puede estar vacío")
        return v


class CategoriaCreate(CategoriaBase):
    pass


class CategoriaUpdate(BaseModel):
    nombre: str | None = Field(None, max_length=50)
    descripcion: str | None = Field(None, max_length=255)

    @field_validator("nombre")
    def validar_nombre(cls, v):
        if not v or not v.strip():
            raise ValueError("El nombre no puede estar vacío")
        return v


class CategoriaResponse(CategoriaBase):
    id: int

    model_config = {"from_attributes": True}


class CategoriaContarLibros(CategoriaResponse):
    cantidad_libros: int = 0
