import jwt

from app.core.config import settings
from app.core.jwt import create_access_token, decode_access_token


def test_create_access_token():
    token = create_access_token(user_id=1)

    assert isinstance(token, str)
    assert len(token) > 0


def test_decode_valid_access_token():
    token = create_access_token(user_id=1)

    payload = decode_access_token(token)

    assert payload is not None
    assert payload["sub"] == "1"
    assert "exp" in payload


def test_decode_invalid_token():
    payload = decode_access_token("invalid.token.value")

    assert payload is None


def test_decode_token_with_wrong_secret():
    token = jwt.encode(
        {"sub": "1", "exp": 4102444800},
        "incorrect-secret-that-is-at-least-32-bytes-long",
        algorithm="HS256",
    )

    assert decode_access_token(token) is None


def test_decode_token_with_missing_subject():
    token = jwt.encode(
        {"exp": 4102444800},
        settings.JWT_SECRET_KEY.get_secret_value(),
        algorithm="HS256",
    )

    assert decode_access_token(token) is None
