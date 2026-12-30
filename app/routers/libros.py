from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.models.libros import Libro
from app.models.usuario import Usuario
from app.schemas.libros import LibroBusqueda, LibroCreate, LibroResponse, LibroUpdate
from app.security.dependencies import get_current_bibliotecario, get_current_user
from app.services.categoria_services import CategoriaService
from app.services.libro_service import LibroService

router = APIRouter(
    prefix="/libros", tags=["Libros"], dependencies=[Depends(get_current_user)]
)
DB = Annotated[Session, Depends(get_db)]
Admin = Annotated[Usuario, Depends(get_current_bibliotecario)]
Offset = Annotated[int, Query(ge=0)]
Limit = Annotated[int | None, Query(ge=1, le=500)]


def pagina(query, skip, limit):
    return query.offset(skip).limit(limit).all()


@router.get("/", response_model=list[LibroResponse])
def get_libros(db: DB, skip: Offset = 0, limit: Limit = None):
    return pagina(LibroService.catalogo(db), skip, limit)


@router.get("/disponibles", response_model=list[LibroResponse])
def disponibles(db: DB, skip: Offset = 0, limit: Limit = None):
    return pagina(LibroService.catalogo(db).filter(Libro.disponible), skip, limit)


@router.post("/buscar", response_model=list[LibroResponse])
def buscar(busqueda: LibroBusqueda, db: DB, skip: Offset = 0, limit: Limit = None):
    return pagina(LibroService.buscar_libros(db, busqueda), skip, limit)


@router.get("/categoria/{categoria_id}", response_model=list[LibroResponse])
def por_categoria(categoria_id: int, db: DB, skip: Offset = 0, limit: Limit = None):
    CategoriaService.get_categoria_by_id(db, categoria_id)
    return pagina(
        LibroService.catalogo(db).filter_by(categoria_id=categoria_id), skip, limit
    )


@router.get("/{libro_id}", response_model=LibroResponse)
def get_libro_by_id(libro_id: int, db: DB):
    return LibroService.get_libro_by_id(db, libro_id)


@router.post("/", response_model=LibroResponse, status_code=201)
def create_libro(libro_data: LibroCreate, db: DB, admin: Admin):
    return LibroService.guardar_libro(db, libro_data)


@router.put("/{libro_id}", response_model=LibroResponse)
def update_libro(libro_id: int, libro_data: LibroUpdate, db: DB, admin: Admin):
    return LibroService.guardar_libro(db, libro_data, libro_id)


@router.delete("/{libro_id}", status_code=204)
def delete_libro(libro_id: int, db: DB, admin: Admin):
    LibroService.delete_libro(db, libro_id)


@router.get("/{libro_id}/disponibilidad")
def verificar_disponibilidad_libro(libro_id: int, db: DB):
    disponible = LibroService.get_libro_by_id(db, libro_id).disponible
    return {
        "libro_id": libro_id,
        "disponible": disponible,
        "mensaje": "Libro disponible" if disponible else "Libro prestado",
    }
