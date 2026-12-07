from app.core.jwt import decode_access_token


def test_login_success(client):
    # Register a user first
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "bittu",
            "email": "bittu@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )

    assert register_response.status_code == 201

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "bittu@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Login successful"

    # Verify the cookie exists
    cookie = response.cookies.get("access_token")
    assert cookie is not None

    # Verify JWT contents
    payload = decode_access_token(cookie)
    assert payload is not None
    assert payload["sub"] == str(register_response.json()["user_id"])

    # Verify the token isn't exposed in JSON
    assert "access_token" not in response.json()


def test_login_wrong_password(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "bittu",
            "email": "bittu@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "bittu@example.com",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401
