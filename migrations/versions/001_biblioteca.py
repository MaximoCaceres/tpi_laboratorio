"""Instalación o actualización de la estructura académica original."""

import sqlalchemy as sa
from alembic import op

revision = "001"
down_revision = None


def upgrade():
    db = op.get_bind()
    inspector = sa.inspect(db)
    tablas = {"usuarios", "libros", "categorias", "prestamos"}
    presentes = tablas.intersection(inspector.get_table_names())
    if presentes and presentes != tablas:
        raise RuntimeError("Esquema incompleto. Revisá la copia antes de migrar.")
    if not presentes:
        op.create_table(
            "usuarios",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("nombre", sa.String(50), nullable=False),
            sa.Column("email", sa.String(100), nullable=False, unique=True),
            sa.Column("password", sa.String(100), nullable=False),
            sa.Column("rol", sa.Enum("BIBLIOTECARIO", "CLIENTE"), nullable=False),
        )
        op.create_table(
            "categorias",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("nombre", sa.String(50), nullable=False, unique=True),
            sa.Column("descripcion", sa.String(255)),
        )
        op.create_table(
            "libros",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("titulo", sa.String(100), nullable=False),
            sa.Column("autor", sa.String(100), nullable=False),
            sa.Column("isbn", sa.String(20), nullable=False, unique=True),
            sa.Column("editorial", sa.String(200), nullable=False),
            sa.Column(
                "categoria_id",
                sa.Integer,
                sa.ForeignKey("categorias.id"),
                nullable=False,
            ),
        )
        op.create_table(
            "prestamos",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column(
                "libro_id", sa.Integer, sa.ForeignKey("libros.id"), nullable=False
            ),
            sa.Column(
                "usuario_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=False
            ),
            sa.Column("fecha_prestamo", sa.DateTime, nullable=False),
            sa.Column("fecha_devolucion", sa.DateTime),
        )
    elif db.execute(
        sa.text(
            "SELECT libro_id FROM prestamos WHERE fecha_devolucion IS NULL GROUP BY libro_id HAVING COUNT(*)>1 LIMIT 1"
        )
    ).first():
        raise RuntimeError(
            "Existen préstamos activos duplicados. Revisar el historial antes de migrar."
        )
    for tabla in ("libros", "usuarios"):
        if "activo" not in {c["name"] for c in inspector.get_columns(tabla)}:
            op.add_column(
                tabla,
                sa.Column(
                    "activo", sa.Boolean, nullable=False, server_default=sa.true()
                ),
            )
    if "ejemplar_activo" not in {c["name"] for c in inspector.get_columns("prestamos")}:
        op.add_column(
            "prestamos",
            sa.Column(
                "ejemplar_activo",
                sa.Integer,
                sa.Computed(
                    "CASE WHEN fecha_devolucion IS NULL THEN libro_id ELSE NULL END",
                    persisted=False,
                ),
            ),
        )
    if "uq_prestamo_activo" not in {
        i["name"] for i in inspector.get_indexes("prestamos")
    }:
        op.create_index(
            "uq_prestamo_activo", "prestamos", ["ejemplar_activo"], unique=True
        )


def downgrade():
    db = op.get_bind()
    for tabla in ("usuarios", "libros"):
        if db.execute(
            sa.text(f"SELECT id FROM {tabla} WHERE activo=0 LIMIT 1")
        ).first():
            raise RuntimeError(
                "Hay registros inactivos. Recuperá el respaldo para evitar reactivaciones."
            )
    op.drop_index("uq_prestamo_activo", table_name="prestamos")
    op.drop_column("prestamos", "ejemplar_activo")
    for tabla in ("usuarios", "libros"):
        op.drop_column(tabla, "activo")
