from datetime import timedelta

from sqlalchemy.orm import Session

from app.config.database import guardar
from app.config.settings import settings
from app.models.usuario import RolEnum, Usuario
from app.schemas.usuario import UsuarioCreate, UsuarioLogin
from app.security.exceptions import (
    invalid_credentials_exception,
)
from app.security.security import (
    create_access_token,
    get_password_hash,
    verify_password,
)


class AuthService:
    @staticmethod
    def register_user(db: Session, user_data: UsuarioCreate) -> Usuario:
        """
        Registra un nuevo usuario en la base de datos.
        """
        hashed_password = get_password_hash(user_data.password.get_secret_value())
        new_user = Usuario(
            nombre=user_data.nombre,
            email=user_data.email,
            password=hashed_password,
            rol=RolEnum.CLIENTE,
        )
        db.add(new_user)
        guardar(db, "Ya existe un usuario con este email")
        return new_user

    @staticmethod
    def authenticate_user(db: Session, login_data: UsuarioLogin) -> Usuario:
        """
        Autentica al usuario y devuelve un token JWT si las credenciales son válidas.
        """
        user = db.query(Usuario).filter(Usuario.email == login_data.email).first()
        plain_password = login_data.password.get_secret_value()
        if (
            not user
            or not user.activo
            or not verify_password(plain_password, user.password)
        ):
            raise invalid_credentials_exception()
        return user

    @staticmethod
    def create_user_token(user: Usuario) -> dict:
        """
        Crea un token JWT para el usuario autenticado.
        """
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": str(user.id), "role": user.rol.value},
            expires_delta=access_token_expires,
        )
        return {"access_token": access_token, "token_type": "bearer", "user": user}
