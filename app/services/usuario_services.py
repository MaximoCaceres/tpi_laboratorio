from fastapi import HTTPException

from app.config.database import guardar
from app.models.prestamo import Prestamo
from app.models.usuario import Usuario
from app.security.exceptions import usuario_not_found_exception


class UsuarioService:
    @staticmethod
    def get_usuario_by_id(db, usuario_id, *, bloquear=False):
        query = db.query(Usuario).filter(
            Usuario.id == usuario_id, Usuario.activo.is_(True)
        )
        if bloquear:
            query = query.with_for_update()
        usuario = query.first()
        if not usuario:
            raise usuario_not_found_exception()
        return usuario

    @staticmethod
    def get_usuarios(db):
        return (
            db.query(Usuario)
            .filter(Usuario.activo.is_(True))
            .order_by(Usuario.id)
            .all()
        )

    @staticmethod
    def update_usuario(db, usuario_id, usuario_data):
        usuario = UsuarioService.get_usuario_by_id(db, usuario_id, bloquear=True)
        for key, value in usuario_data.model_dump(exclude_unset=True).items():
            setattr(usuario, key, value)
        guardar(db, "Ya existe un usuario con este email")
        return usuario

    @staticmethod
    def delete_usuario(db, usuario_id):
        usuario = UsuarioService.get_usuario_by_id(db, usuario_id, bloquear=True)
        if (
            db.query(Prestamo)
            .filter_by(usuario_id=usuario_id, fecha_devolucion=None)
            .with_for_update()
            .first()
        ):
            raise HTTPException(409, "El usuario tiene préstamos activos")
        usuario.activo = False
        guardar(db, "Conflicto al desactivar el usuario")
