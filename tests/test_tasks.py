import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.storage import clear_storage

@pytest.fixture
def client():
    clear_storage()
    return TestClient(app)

@pytest.fixture
def auth_headers():
    return {"X-User-Id": "10"}

def test_create_task_success(client, auth_headers):
    response = client.post("/tasks/tasks", json={
        "title": "Test Task",
        "description": "Test Description",
        "status": "todo",
        "priority": 3
    }, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Task"
    assert data["owner_id"] == 10
    assert "id" in data

def test_create_task_invalid_title(client, auth_headers):
    response = client.post("/tasks/tasks", json={
        "title": "ab",
        "description": "Test",
        "status": "todo",
        "priority": 3
    }, headers=auth_headers)
    assert response.status_code == 422

def test_create_task_no_auth(client):
    response = client.post("/tasks/tasks", json={
        "title": "Test Task",
        "description": "Test",
        "status": "todo",
        "priority": 3
    })
    assert response.status_code == 401

def test_user_sees_only_own_tasks(client, auth_headers):
    client.post("/tasks/tasks", json={"title": "Task1", "status": "todo", "priority": 3}, headers=auth_headers)
    client.post("/tasks/tasks", json={"title": "Task2", "status": "done", "priority": 4}, headers={"X-User-Id": "20"})
    response = client.get("/tasks/tasks", headers=auth_headers)
    data = response.json()
    assert len(data) == 1
    assert data[0]["title"] == "Task1"

def test_filter_tasks(client, auth_headers):
    client.post("/tasks/tasks", json={"title": "Task Low", "status": "todo", "priority": 2}, headers=auth_headers)
    client.post("/tasks/tasks", json={"title": "Task High", "status": "done", "priority": 5}, headers=auth_headers)
    response = client.get("/tasks/tasks?status=todo", headers=auth_headers)
    data = response.json()
    assert len(data) == 1
    assert data[0]["status"] == "todo"
    response = client.get("/tasks/tasks?min_priority=3", headers=auth_headers)
    data = response.json()
    assert len(data) == 1
    assert data[0]["priority"] >= 3

def test_update_task_status(client, auth_headers):
    create = client.post("/tasks/tasks", json={"title": "Update Test", "status": "todo", "priority": 3}, headers=auth_headers)
    task_id = create.json()["id"]
    response = client.patch(f"/tasks/tasks/{task_id}/status", json={"status": "done"}, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "done"

def test_access_foreign_task_404(client, auth_headers):
    create = client.post("/tasks/tasks", json={"title": "My Task", "status": "todo", "priority": 3}, headers={"X-User-Id": "20"})
    task_id = create.json()["id"]
    response = client.get(f"/tasks/tasks/{task_id}", headers=auth_headers)
    assert response.status_code == 404

def test_delete_task_success(client, auth_headers):
    create = client.post("/tasks/tasks", json={"title": "Delete Me", "status": "todo", "priority": 3}, headers=auth_headers)
    task_id = create.json()["id"]
    response = client.delete(f"/tasks/tasks/{task_id}", headers=auth_headers)
    assert response.status_code == 204
    get_response = client.get(f"/tasks/tasks/{task_id}", headers=auth_headers)
    assert get_response.status_code == 404

def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}