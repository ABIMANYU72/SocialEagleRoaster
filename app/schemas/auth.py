from typing import Literal

from pydantic import BaseModel, EmailStr


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str


class StudentRegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    batch_number: str
    github_username: str | None = None
    password: str | None = None


class StudentLoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthUserResponse(BaseModel):
    id: str
    role: Literal["admin", "student"]
    email: EmailStr
    full_name: str | None
    is_active: bool
