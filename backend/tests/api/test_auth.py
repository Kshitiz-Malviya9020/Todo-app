def test_register_success(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "bittu",
            "email": "bittu@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["username"] == "bittu"
    assert data["email"] == "bittu@example.com"
    assert "user_id" in data

    # Sensitive fields must never be exposed.
    assert "password" not in data
    assert "hashed_password" not in data


def test_register_duplicate_email(client):
    payload = {
        "username": "bittu",
        "email": "bittu@example.com",
        "password": "Password123",
        "confirm_password": "Password123",
    }

    first_response = client.post("/api/v1/auth/register", json=payload)
    second_response = client.post("/api/v1/auth/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_register_password_mismatch(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "bittu",
            "email": "bittu@example.com",
            "password": "Password123",
            "confirm_password": "DifferentPassword123",
        },
    )

    assert response.status_code == 422


def test_register_invalid_email(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "bittu",
            "email": "invalid-email",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )

    assert response.status_code == 422
