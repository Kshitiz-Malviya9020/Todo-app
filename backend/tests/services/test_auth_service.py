import pytest
from fastapi import HTTPException, status

from app.core.security import verify_password
from app.models import User
from app.schemas.register import Register
from app.services.auth_service import register_user


def test_register_user_successfully(db_session):
    user_data = Register(
        username="bittu",
        email="bittu@example.com",
        password="Password123",
        confirm_password="Password123",
    )

    new_user = register_user(user_data, db_session)

    assert new_user.user_id is not None
    assert new_user.username == "bittu"
    assert new_user.email == "bittu@example.com"
    assert new_user.hashed_password != "Password123"

    assert verify_password(
        "Password123",
        new_user.hashed_password,
    )


def test_register_duplicate_email(db_session):
    existing_user = User(
        username="existing",
        email="bittu@example.com",
        hashed_password="existing_hash",
    )

    db_session.add(existing_user)
    db_session.commit()

    user_data = Register(
        username="another",
        email="bittu@example.com",
        password="Password123",
        confirm_password="Password123",
    )

    with pytest.raises(HTTPException) as exc:
        register_user(user_data, db_session)

    assert exc.value.status_code == status.HTTP_409_CONFLICT


def test_register_user_password_is_not_plaintext(db_session):
    user_data = Register(
        username="testuser",
        email="test@example.com",
        password="Password123",
        confirm_password="Password123",
    )

    new_user = register_user(user_data, db_session)

    assert new_user.hashed_password != user_data.password
    assert verify_password(
        user_data.password,
        new_user.hashed_password,
    )
