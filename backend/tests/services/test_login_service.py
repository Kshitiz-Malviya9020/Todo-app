import pytest
from fastapi import HTTPException, status

from app.core.jwt import decode_access_token
from app.core.security import hash_password
from app.models import User
from app.schemas.login import Login
from app.services.auth_service import login_user


def test_login_successfully(db_session):
    user = User(
        username="bittu",
        email="bittu@example.com",
        hashed_password=hash_password("Password123"),
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    login_data = Login(
        email="bittu@example.com",
        password="Password123",
    )

    token = login_user(login_data, db_session)

    payload = decode_access_token(token)

    assert payload is not None
    assert payload["sub"] == str(user.user_id)


def test_login_with_wrong_password(db_session):
    user = User(
        username="bittu",
        email="bittu@example.com",
        hashed_password=hash_password("Password123"),
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    login_data = Login(
        email="bittu@example.com",
        password="WrongPassword123",
    )

    with pytest.raises(HTTPException) as exc:
        login_user(login_data, db_session)

    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED


def test_login_with_unknown_email(db_session):
    login_data = Login(
        email="unknown@example.com",
        password="Password123",
    )

    with pytest.raises(HTTPException) as exc:
        login_user(login_data, db_session)

    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED


def test_login_with_inactive_account(db_session):
    user = User(
        username="inactive",
        email="inactive@example.com",
        hashed_password=hash_password("Password123"),
        is_active=False,
    )
    db_session.add(user)
    db_session.commit()

    login_data = Login(
        email="inactive@example.com",
        password="Password123",
    )

    with pytest.raises(HTTPException) as exc:
        login_user(login_data, db_session)

    assert exc.value.status_code == status.HTTP_403_FORBIDDEN
