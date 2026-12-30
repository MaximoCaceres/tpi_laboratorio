from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
    field_validator,
)

from app.models.usuario import RolEnum

Nombre = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]
Correo = Annotated[EmailStr, Field(max_length=100)]


class UsuarioBase(BaseModel):
    nombre: Nombre
    email: Correo


class UsuarioCreate(UsuarioBase):
    model_config = ConfigDict(extra="forbid")
    password: SecretStr = Field(min_length=6)

    @field_validator("password")
    @classmethod
    def validar_password(cls, v):
        if len(v.get_secret_value().encode()) > 72:
            raise ValueError("La contraseña supera los 72 bytes permitidos")
        return v


class UsuarioUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombre: Nombre | None = None
    email: Correo | None = None

    @field_validator("nombre", "email", "rol", check_fields=False)
    @classmethod
    def no_nulo(cls, value):
        if value is None:
            raise ValueError("El campo no admite null")
        return value


class UsuarioAdminUpdate(UsuarioUpdate):
    rol: RolEnum | None = None


class UsuarioResponse(UsuarioBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    rol: RolEnum


class UsuarioLogin(BaseModel):
    email: Correo
    password: SecretStr


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UsuarioResponse
