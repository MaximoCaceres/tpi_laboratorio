from fastapi import HTTPException
from sqlalchemy import func, or_

from app.config.database import guardar
from app.models.categoria import Categoria
from app.models.libros import Libro
from app.models.prestamo import Prestamo
from app.security.exceptions import (
    categoria_not_found_exception,
    duplicate_isbn_exception,
    libro_not_found_exception,
)


def isbn_limpio():
    return func.upper(func.replace(func.replace(Libro.isbn, "-", ""), " ", ""))


class LibroService:
    @staticmethod
    def catalogo(db):
        return db.query(Libro).filter(Libro.activo.is_(True)).order_by(Libro.id)

    @staticmethod
    def get_libro_by_id(db, libro_id):
        libro = LibroService.catalogo(db).filter(Libro.id == libro_id).first()
        if not libro:
            raise libro_not_found_exception()
        return libro

    @staticmethod
    def buscar_libros(db, busqueda):
        texto = busqueda.query.strip()
        filtros = {
            "titulo": Libro.titulo.contains(texto, autoescape=True),
            "autor": Libro.autor.contains(texto, autoescape=True),
            "categoria": Categoria.nombre.contains(texto, autoescape=True),
            "isbn": isbn_limpio().contains(
                texto.replace("-", "").replace(" ", "").upper(), autoescape=True
            ),
        }
        criterio = (
            or_(*filtros.values())
            if busqueda.tipo == "todos"
            else filtros[busqueda.tipo]
        )
        return LibroService.catalogo(db).join(Categoria).filter(criterio)

    @staticmethod
    def guardar_libro(db, datos, libro_id=None):
        libro = (
            LibroService.get_libro_by_id(db, libro_id)
            if libro_id is not None
            else Libro()
        )
        campos = datos.model_dump(exclude_unset=libro_id is not None)
        if (
            "categoria_id" in campos
            and db.get(Categoria, campos["categoria_id"]) is None
        ):
            raise categoria_not_found_exception()
        if "isbn" in campos:
            duplicado = db.query(Libro.id).filter(isbn_limpio() == campos["isbn"])
            if libro_id is not None:
                duplicado = duplicado.filter(Libro.id != libro_id)
            if duplicado.first():
                raise duplicate_isbn_exception()
        for key, value in campos.items():
            setattr(libro, key, value)
        db.add(libro)
        guardar(db, "El ISBN ya está registrado")
        return libro

    @staticmethod
    def delete_libro(db, libro_id):
        libro = (
            db.query(Libro)
            .enable_eagerloads(False)
            .filter_by(id=libro_id, activo=True)
            .with_for_update()
            .first()
        )
        if libro is None:
            raise libro_not_found_exception()
        if (
            db.query(Prestamo.id)
            .filter_by(libro_id=libro_id, fecha_devolucion=None)
            .with_for_update()
            .first()
        ):
            raise HTTPException(409, "El libro tiene un préstamo activo")
        libro.activo = False
        guardar(db, "Conflicto al desactivar el libro")
