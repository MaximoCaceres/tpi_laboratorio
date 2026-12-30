from datetime import UTC, datetime

from sqlalchemy import Column, Computed, DateTime, ForeignKey, Index, Integer
from sqlalchemy.orm import relationship

from app.config.database import Base


class Prestamo(Base):
    __tablename__ = "prestamos"
    __table_args__ = (Index("uq_prestamo_activo", "ejemplar_activo", unique=True),)
    ejemplar_activo = Column(
        Integer,
        Computed(
            "CASE WHEN fecha_devolucion IS NULL THEN libro_id ELSE NULL END",
            persisted=False,
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    libro_id = Column(Integer, ForeignKey("libros.id"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    fecha_prestamo = Column(
        DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False
    )
    fecha_devolucion = Column(DateTime, nullable=True)

    # Relaciones
    libro = relationship("Libro", lazy="selectin", back_populates="prestamos")
    usuario = relationship("Usuario", lazy="selectin", back_populates="prestamos")

    @property
    def esta_activo(self):
        # Verifica si el libro ha sido prestado
        return self.fecha_devolucion is None
