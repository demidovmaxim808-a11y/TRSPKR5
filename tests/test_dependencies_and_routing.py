import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.storage import get_storage


@pytest.fixture
def client():
    storage = get_storage()
    storage.clear()
    return TestClient(app)


def test_users_me_returns_current_user(client):
    response = client.get("/users/me", headers={"X-User-Id": "10", "X-User-Role": "user"})
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 10
    assert data["role"] == "user"


def test_no_x_user_id_header_returns_401(client):
    response = client.get("/users/me")
    assert response.status_code == 401


def test_regular_user_cannot_access_admin_stats(client):
    response = client.get("/admin/stats", headers={"X-User-Id": "10", "X-User-Role": "user"})
    assert response.status_code == 403


def test_admin_can_access_stats(client):
    # Создаём несколько задач
    client.post("/tasks/", json={"title": "Task 1", "status": "todo", "priority": 3}, headers={"X-User-Id": "10"})
    client.post("/tasks/", json={"title": "Task 2", "status": "done", "priority": 4}, headers={"X-User-Id": "10"})
    
    response = client.get("/admin/stats", headers={"X-User-Id": "1", "X-User-Role": "admin"})
    assert response.status_code == 200
    data = response.json()
    assert "total_tasks" in data
    assert "by_status" in data


def test_regular_user_cannot_delete_foreign_task(client):
    # Админ создаёт задачу
    resp = client.post("/tasks/", json={"title": "Admin Task", "status": "todo", "priority": 3}, headers={"X-User-Id": "1", "X-User-Role": "admin"})
    task_id = resp.json()["id"]
    
    # Обычный пользователь пытается удалить
    response = client.delete(f"/tasks/{task_id}", headers={"X-User-Id": "10", "X-User-Role": "user"})
    assert response.status_code == 404


def test_admin_can_delete_any_task(client):
    # Обычный пользователь создаёт задачу
    resp = client.post("/tasks/", json={"title": "User Task", "status": "todo", "priority": 3}, headers={"X-User-Id": "10", "X-User-Role": "user"})
    task_id = resp.json()["id"]
    
    # Админ удаляет
    response = client.delete(f"/admin/tasks/{task_id}", headers={"X-User-Id": "1", "X-User-Role": "admin"})
    assert response.status_code == 204
    
    # Проверяем что задачи нет
    get_resp = client.get(f"/tasks/{task_id}", headers={"X-User-Id": "10"})
    assert get_resp.status_code == 404


def test_admin_stats_aggregates_all_tasks(client):
    storage = get_storage()
    storage.clear()
    
    client.post("/tasks/", json={"title": "Task A", "status": "todo", "priority": 1}, headers={"X-User-Id": "10"})
    client.post("/tasks/", json={"title": "Task B", "status": "in_progress", "priority": 2}, headers={"X-User-Id": "20"})
    client.post("/tasks/", json={"title": "Task C", "status": "done", "priority": 3}, headers={"X-User-Id": "30"})
    
    response = client.get("/admin/stats", headers={"X-User-Id": "1", "X-User-Role": "admin"})
    assert response.status_code == 200
    data = response.json()
    assert data["total_tasks"] == 3
    assert data["by_status"]["todo"] == 1
    assert data["by_status"]["in_progress"] == 1
    assert data["by_status"]["done"] == 1