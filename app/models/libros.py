from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, select, true
from sqlalchemy.orm import column_property, relationship

from app.config.database import Base
from app.models.prestamo import Prestamo


class Libro(Base):
    __tablename__ = "libros"
    activo = Column(Boolean, nullable=False, server_default=true())

    id = Column(Integer, primary_key=True, autoincrement=True)
    titulo = Column(String(100), nullable=False)
    autor = Column(String(100), nullable=False)
    isbn = Column(String(20), unique=True, nullable=False)
    editorial = Column(String(200), nullable=False)
    categoria_id = Column(Integer, ForeignKey("categorias.id"), nullable=False)

    # Relaciones
    categoria = relationship("Categoria", lazy="joined", back_populates="libros")
    prestamos = relationship("Prestamo", back_populates="libro")


# Una expresión SQL para catálogo, búsquedas y préstamos anidados.
Libro.disponible = column_property(
    ~select(Prestamo.id)
    .where(Prestamo.libro_id == Libro.id, Prestamo.fecha_devolucion.is_(None))
    .correlate_except(Prestamo)
    .exists()
)
