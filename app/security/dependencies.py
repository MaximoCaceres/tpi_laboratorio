from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.models.usuario import RolEnum, Usuario
from app.security.security import verify_token

security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> Usuario:
    """
    Se obtiene el usuario actual desde el Token JWT
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="no se pudieron validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise credentials_exception
    token = credentials.credentials
    subject = verify_token(token)
    if not subject or not subject.isdecimal() or len(subject) > 10:
        raise credentials_exception

    user = (
        db.query(Usuario)
        .filter(Usuario.id == int(subject), Usuario.activo.is_(True))
        .first()
    )
    if user is None:
        raise credentials_exception

    return user


def get_current_bibliotecario(
    current_user: Usuario = Depends(get_current_user),
) -> Usuario:
    """
    se verifica que el usuario actual sea un bibliotecario
    """
    if current_user.rol != RolEnum.BIBLIOTECARIO:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para realizar esta acción",
        )
    return current_user
