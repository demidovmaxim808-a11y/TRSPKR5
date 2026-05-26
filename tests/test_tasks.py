import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.storage import get_storage


@pytest.fixture
def client():
    storage = get_storage()
    storage.clear()
    return TestClient(app)


@pytest.fixture
def auth_headers():
    return {"X-User-Id": "10"}


def test_create_task_success(client, auth_headers):
    response = client.post(
        "/tasks/",
        json={
            "title": "Test Task",
            "description": "Test Description",
            "status": "todo",
            "priority": 3
        },
        headers=auth_headers
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Task"
    assert data["owner_id"] == 10
    assert "id" in data


def test_create_task_invalid_title_short(client, auth_headers):
    response = client.post(
        "/tasks/",
        json={
            "title": "ab",
            "status": "todo",
            "priority": 3
        },
        headers=auth_headers
    )
    assert response.status_code == 422


def test_create_task_missing_user_id(client):
    response = client.post(
        "/tasks/",
        json={
            "title": "Test Task",
            "status": "todo",
            "priority": 3
        }
    )
    assert response.status_code == 401


def test_user_sees_only_own_tasks(client):
    # Создаём задачи для пользователя 10
    client.post("/tasks/", json={"title": "Task 1", "status": "todo", "priority": 3}, headers={"X-User-Id": "10"})
    client.post("/tasks/", json={"title": "Task 2", "status": "done", "priority": 4}, headers={"X-User-Id": "10"})
    # Создаём задачу для пользователя 20
    client.post("/tasks/", json={"title": "Task 3", "status": "todo", "priority": 2}, headers={"X-User-Id": "20"})
    
    response = client.get("/tasks/", headers={"X-User-Id": "10"})
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 2
    for task in tasks:
        assert task["owner_id"] == 10


def test_filter_by_status_and_min_priority(client):
    client.post("/tasks/", json={"title": "Task A", "status": "todo", "priority": 2}, headers={"X-User-Id": "10"})
    client.post("/tasks/", json={"title": "Task B", "status": "in_progress", "priority": 4}, headers={"X-User-Id": "10"})
    client.post("/tasks/", json={"title": "Task C", "status": "todo", "priority": 5}, headers={"X-User-Id": "10"})
    
    response = client.get("/tasks/?status=todo&min_priority=3", headers={"X-User-Id": "10"})
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Task C"


def test_update_status_success(client, auth_headers):
    create_resp = client.post("/tasks/", json={"title": "Update Test", "status": "todo", "priority": 3}, headers=auth_headers)
    task_id = create_resp.json()["id"]
    
    response = client.patch(f"/tasks/{task_id}/status", json={"status": "done"}, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_get_foreign_task_returns_404(client):
    # Создаём задачу для пользователя 20
    resp = client.post("/tasks/", json={"title": "Foreign Task", "status": "todo", "priority": 3}, headers={"X-User-Id": "20"})
    task_id = resp.json()["id"]
    
    # Пользователь 10 пытается получить
    response = client.get(f"/tasks/{task_id}", headers={"X-User-Id": "10"})
    assert response.status_code == 404


def test_delete_task_success(client, auth_headers):
    create_resp = client.post("/tasks/", json={"title": "Delete Test", "status": "todo", "priority": 3}, headers=auth_headers)
    task_id = create_resp.json()["id"]
    
    response = client.delete(f"/tasks/{task_id}", headers=auth_headers)
    assert response.status_code == 204
    
    get_resp = client.get(f"/tasks/{task_id}", headers=auth_headers)
    assert get_resp.status_code == 404


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}