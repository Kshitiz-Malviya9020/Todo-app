from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models import User
from app.schemas import Login, LoginResponse, Register, RegisterResponse
from app.services.auth_service import login_user, register_user

auth = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@auth.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_endpoint(
    user_data: Register,
    db: Session = Depends(get_db),
) -> RegisterResponse:
    return register_user(user_data, db)


@auth.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
)
def login_endpoint(
    user_data: Login,
    response: Response,
    db: Session = Depends(get_db),
) -> LoginResponse:

    access_token = login_user(user_data, db)

    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=access_token,
        httponly=settings.AUTH_COOKIE_HTTPONLY,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path=settings.AUTH_COOKIE_PATH,
    )

    return LoginResponse(message="Login successful")


@auth.get("/me")
def get_me(
    current_user: User = Depends(get_current_user),
):
    return {
        "user_id": current_user.user_id,
        "username": current_user.username,
        "email": current_user.email,
    }


@auth.post("/logout")
def logout_endpoint(response: Response):
    response.delete_cookie(
        key=settings.AUTH_COOKIE_NAME,
        httponly=settings.AUTH_COOKIE_HTTPONLY,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path=settings.AUTH_COOKIE_PATH,
    )

    return {"message": "Logout successful"}
