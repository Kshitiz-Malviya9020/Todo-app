from uuid import uuid4

from fastapi import status
from fastapi.testclient import TestClient

from app.main import app


def register_user(client: TestClient) -> dict:
    unique = uuid4().hex[:8]
    payload = {
        "username": f"user_{unique}",
        "email": f"{unique}@example.com",
        "password": "StrongPass123!",
        "confirm_password": "StrongPass123!",
    }

    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    return payload


def login_user(client: TestClient, user: dict) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": user["email"], "password": user["password"]},
    )
    assert response.status_code == status.HTTP_200_OK


def create_todo(client: TestClient, **overrides) -> dict:
    payload = {
        "title": "Test Todo",
        "description": "Created by an API test",
        "status": "pending",
        "priority": "medium",
    }
    payload.update(overrides)

    response = client.post("/api/v1/todos", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


def test_todo_crud(client: TestClient):
    user = register_user(client)
    login_user(client, user)

    created = create_todo(client)
    todo_id = created["todo_id"]

    assert created["title"] == "Test Todo"
    assert created["status"] == "pending"
    assert created["completed_at"] is None

    list_response = client.get("/api/v1/todos")
    assert list_response.status_code == status.HTTP_200_OK
    assert any(todo["todo_id"] == todo_id for todo in list_response.json())

    get_response = client.get(f"/api/v1/todos/{todo_id}")
    assert get_response.status_code == status.HTTP_200_OK
    assert get_response.json()["todo_id"] == todo_id

    update_response = client.patch(
        f"/api/v1/todos/{todo_id}",
        json={"title": "Updated Todo", "status": "done"},
    )
    assert update_response.status_code == status.HTTP_200_OK
    updated = update_response.json()
    assert updated["title"] == "Updated Todo"
    assert updated["status"] == "done"
    assert updated["completed_at"] is not None

    reopen_response = client.patch(
        f"/api/v1/todos/{todo_id}",
        json={"status": "ongoing"},
    )
    assert reopen_response.status_code == status.HTTP_200_OK
    assert reopen_response.json()["completed_at"] is None

    delete_response = client.delete(f"/api/v1/todos/{todo_id}")
    assert delete_response.status_code == status.HTTP_204_NO_CONTENT

    missing_response = client.get(f"/api/v1/todos/{todo_id}")
    assert missing_response.status_code == status.HTTP_404_NOT_FOUND


def test_todo_endpoints_require_authentication(client: TestClient):
    response = client.get("/api/v1/todos")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_user_cannot_access_another_users_todo(client: TestClient):
    owner = register_user(client)
    login_user(client, owner)
    todo = create_todo(client)
    todo_id = todo["todo_id"]

    # Use a separate client so the second user's cookie is independent.
    with TestClient(app) as other_client:
        other_user = register_user(other_client)
        login_user(other_client, other_user)

        assert other_client.get(
            f"/api/v1/todos/{todo_id}"
        ).status_code == status.HTTP_404_NOT_FOUND

        assert other_client.patch(
            f"/api/v1/todos/{todo_id}",
            json={"title": "Unauthorized update"},
        ).status_code == status.HTTP_404_NOT_FOUND

        assert other_client.delete(
            f"/api/v1/todos/{todo_id}"
        ).status_code == status.HTTP_404_NOT_FOUND

    # Confirm the owner's Todo was not changed or deleted.
    owner_response = client.get(f"/api/v1/todos/{todo_id}")
    assert owner_response.status_code == status.HTTP_200_OK
    assert owner_response.json()["title"] == "Test Todo"