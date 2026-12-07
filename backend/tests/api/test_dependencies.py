from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import settings
from app.core.jwt import create_access_token
from app.models import User


def create_test_user(db_session, is_active=True):
    from app.core.security import hash_password

    user = User(
        username="testuser",
        email="testuser@example.com",
        hashed_password=hash_password("Password123"),
        is_active=is_active,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def test_missing_cookie(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_invalid_token(client):
    response = client.get(
        "/api/v1/auth/me",
        cookies={"access_token": "invalid-token"},
    )

    assert response.status_code == 401


def test_expired_token(client):
    expired_payload = {
        "sub": "1",
        "exp": datetime.now(UTC) - timedelta(minutes=5),
    }

    token = jwt.encode(
        expired_payload,
        settings.JWT_SECRET_KEY.get_secret_value(),
        algorithm=settings.JWT_ALGORITHM,
    )

    response = client.get(
        "/api/v1/auth/me",
        cookies={"access_token": token},
    )

    assert response.status_code == 401


def test_valid_token(client, db_session):
    user = create_test_user(db_session)

    token = create_access_token(user.user_id)

    response = client.get(
        "/api/v1/auth/me",
        cookies={"access_token": token},
    )

    assert response.status_code == 200
    assert response.json()["username"] == "testuser"


def test_deleted_user(client):
    token = create_access_token(user_id=999)

    response = client.get(
        "/api/v1/auth/me",
        cookies={"access_token": token},
    )

    assert response.status_code == 401


def test_inactive_user(client, db_session):
    user = create_test_user(db_session, is_active=False)

    token = create_access_token(user.user_id)

    response = client.get(
        "/api/v1/auth/me",
        cookies={"access_token": token},
    )

    assert response.status_code == 401
