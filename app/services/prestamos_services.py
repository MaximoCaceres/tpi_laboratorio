from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.config.database import guardar
from app.models.categoria import Categoria
from app.models.libros import Libro
from app.models.prestamo import Prestamo
from app.models.usuario import Usuario
from app.schemas.prestamo import PrestamoCreate
from app.security.exceptions import (
    libro_no_disponible_exception,
    libro_not_found_exception,
    prestamo_not_found_exception,
    usuario_not_found_exception,
)


class PrestamoService:
    @staticmethod
    def get_prestamo_by_id(db: Session, prestamo_id: int) -> Prestamo:
        """
        Obtener préstamo por ID
        """
        prestamo = db.query(Prestamo).filter(Prestamo.id == prestamo_id).first()
        if not prestamo:
            raise prestamo_not_found_exception()
        return prestamo

    @staticmethod
    def get_prestamos_activos_usuario(db: Session, usuario_id: int) -> list[Prestamo]:
        """
        Obtener préstamos activos de un usuario
        """
        return (
            db.query(Prestamo)
            .filter(
                and_(
                    Prestamo.usuario_id == usuario_id,
                    Prestamo.fecha_devolucion.is_(None),
                )
            )
            .all()
        )

    @staticmethod
    def get_historial_prestamos_usuario(db: Session, usuario_id: int) -> list[Prestamo]:
        """
        Obtener historial completo de préstamos de un usuario
        """
        return (
            db.query(Prestamo)
            .filter(Prestamo.usuario_id == usuario_id)
            .order_by(Prestamo.fecha_prestamo.desc())
            .all()
        )

    @staticmethod
    def get_todos_prestamos_activos(db: Session) -> list[Prestamo]:
        """
        Obtener todos los préstamos activos del sistema
        """
        return db.query(Prestamo).filter(Prestamo.fecha_devolucion.is_(None)).all()

    @staticmethod
    def create_prestamo(
        db: Session, prestamo_data: PrestamoCreate, usuario_id: int
    ) -> Prestamo:
        """
        Crear nuevo préstamo
        """
        # Primero el ejemplar, después el lector. Las bajas toman los mismos bloqueos.
        libro = (
            db.query(Libro.id)
            .filter_by(id=prestamo_data.libro_id, activo=True)
            .with_for_update()
            .first()
        )
        if not libro:
            raise libro_not_found_exception()
        if (
            not db.query(Usuario.id)
            .filter_by(id=usuario_id, activo=True)
            .with_for_update()
            .first()
        ):
            raise usuario_not_found_exception()
        if (
            db.query(Prestamo.id)
            .filter_by(libro_id=libro.id, fecha_devolucion=None)
            .with_for_update()
            .first()
        ):
            raise libro_no_disponible_exception()
        prestamo = Prestamo(libro_id=libro.id, usuario_id=usuario_id)
        db.add(prestamo)
        guardar(db, "El ejemplar ya está prestado")
        return prestamo

    @staticmethod
    def devolver_libro(
        db: Session, prestamo_id: int, usuario_id: int | None = None
    ) -> Prestamo:
        prestamo = (
            db.query(Prestamo)
            .enable_eagerloads(False)
            .filter_by(id=prestamo_id)
            .with_for_update()
            .first()
        )
        if not prestamo:
            raise prestamo_not_found_exception()
        if usuario_id is not None and prestamo.usuario_id != usuario_id:
            raise HTTPException(403, "No tenés permisos para devolver este préstamo")
        if not prestamo.esta_activo:
            raise HTTPException(409, "Este préstamo ya fue devuelto")
        prestamo.fecha_devolucion = datetime.now(UTC).replace(tzinfo=None)
        guardar(db, "Conflicto al devolver")
        return prestamo

    @staticmethod
    def get_estadisticas_dashboard(db: Session) -> dict:
        """
        Obtener estadísticas para el dashboard
        """
        # Total de libros
        total_libros = db.query(Libro).filter_by(activo=True).count()

        # Préstamos activos
        prestamos_activos = (
            db.query(Prestamo).filter(Prestamo.fecha_devolucion.is_(None)).count()
        )

        # Total de usuarios
        total_usuarios = db.query(Usuario).filter_by(activo=True).count()

        # Categoría más popular (más libros prestados)
        categoria_popular = (
            db.query(Categoria.nombre, func.count(Prestamo.id).label("prestamos_count"))
            .join(Libro, Categoria.id == Libro.categoria_id)
            .join(Prestamo, Libro.id == Prestamo.libro_id)
            .group_by(Categoria.id, Categoria.nombre)
            .order_by(func.count(Prestamo.id).desc())
            .first()
        )

        return {
            "total_libros": total_libros,
            "prestamos_activos": prestamos_activos,
            "total_usuarios": total_usuarios,
            "categoria_mas_popular": {
                "nombre": categoria_popular.nombre if categoria_popular else "N/A",
                "prestamos": categoria_popular.prestamos_count
                if categoria_popular
                else 0,
            },
        }
