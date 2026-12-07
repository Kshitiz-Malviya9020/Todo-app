from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator
from pydantic_core import PydanticCustomError


class Register(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str

    @model_validator(mode="after")
    def validate_password(self):
        if self.password != self.confirm_password:
            raise PydanticCustomError(
                "password_mismatch",
                "Password and confirm password do not match",
            )
        return self


class RegisterResponse(BaseModel):
    user_id: int
    username: str
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)
