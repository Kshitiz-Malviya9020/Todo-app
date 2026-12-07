from pydantic import BaseModel, EmailStr


class Login(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    message: str
    token_type: str = "bearer"
