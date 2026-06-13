from pydantic import EmailStr

from app.schemas.base import BaseSchema


class UserPublic(BaseSchema):
    email: EmailStr
    role: str
