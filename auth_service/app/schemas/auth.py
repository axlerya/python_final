from pydantic import BaseModel, EmailStr, Field

from app.schemas.base import BaseSchema


class RegisterRequest(BaseSchema):
    email: EmailStr
    password: str = Field(min_length=6)


class LoginRequest(BaseSchema):
    email: EmailStr
    password: str


class TokenPairResponse(BaseSchema):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseSchema):
    refresh_token: str


class AccessTokenResponse(BaseSchema):
    access_token: str
    token_type: str = "bearer"