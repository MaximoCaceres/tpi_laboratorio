from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from .categoria import CategoriaResponse


def normalizar_isbn(value: str) -> str:
    isbn = "".join(value.split()).replace("-", "").upper()
    if not isbn.isascii():
        raise ValueError("ISBN inválido")
    if len(isbn) == 10 and isbn[:9].isdigit() and isbn[-1] in "0123456789X":
        digits = [int(c) if c != "X" else 10 for c in isbn]
        if sum(d * (10 - i) for i, d in enumerate(digits)) % 11 == 0:
            return isbn
    if len(isbn) == 13 and isbn.isdigit() and isbn.startswith(("978", "979")):
        if sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(isbn)) % 10 == 0:
            return isbn
    raise ValueError("Verificá el ISBN-10 o ISBN-13 y su dígito de control")


Texto = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
ISBN = Annotated[str, AfterValidator(normalizar_isbn)]


class LibroCreate(BaseModel):
    titulo: Texto
    autor: Texto
    isbn: ISBN
    editorial: str = Field("", max_length=200)
    categoria_id: int = Field(gt=0)


class LibroUpdate(BaseModel):
    titulo: Texto | None = None
    autor: Texto | None = None
    isbn: ISBN | None = None
    editorial: str | None = Field(None, max_length=200)
    categoria_id: int | None = Field(None, gt=0)

    @field_validator("*")
    @classmethod
    def no_nulo(cls, value):
        if value is None:
            raise ValueError("El campo no admite null")
        return value


class LibroResponse(BaseModel):
    # Los ISBN históricos se pueden consultar aunque no pasen la validación de alta.
    model_config = ConfigDict(from_attributes=True)
    id: int
    titulo: str
    autor: str
    isbn: str
    editorial: str
    categoria_id: int
    disponible: bool
    categoria: CategoriaResponse


class LibroBusqueda(BaseModel):
    query: str = Field(max_length=200)
    tipo: Literal["todos", "titulo", "autor", "categoria", "isbn"] = "todos"
