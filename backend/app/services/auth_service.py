from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.jwt import create_access_token
from app.core.security import hash_password, verify_password
from app.models import User
from app.schemas import Login, Register


def register_user(user: Register, db: Session) -> User:
    # Check whether email already exists
    user_data = db.query(User).filter(User.email == user.email).first()

    if user_data:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    # Hash the password
    hashed_password = hash_password(user.password)

    # Create a new user object
    new_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
    )

    try:
        # Save user to database
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except Exception:
        db.rollback()
        raise

    return new_user


def login_user(user: Login, db: Session) -> str:
    db_user = db.query(User).filter(User.email == user.email).first()

    if not db_user or not verify_password(
        user.password,
        db_user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not db_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    access_token = create_access_token(user_id=db_user.user_id)

    return access_token
