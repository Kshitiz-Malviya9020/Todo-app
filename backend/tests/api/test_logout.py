def test_logout(client):
    # First register a user
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "bittu",
            "email": "bittu@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )

    # Login to obtain authentication cookie
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "bittu@example.com",
            "password": "Password123",
        },
    )

    assert login_response.status_code == 200
    assert client.cookies.get("access_token") is not None

    # Logout
    logout_response = client.post("/api/v1/auth/logout")

    assert logout_response.status_code == 200
    assert logout_response.json()["message"] == "Logout successful"

    # Verify cookie has been cleared
    assert client.cookies.get("access_token") is None
