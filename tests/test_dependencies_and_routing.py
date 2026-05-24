import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.storage import clear_storage

@pytest.fixture
def client():
    clear_storage()
    return TestClient(app)

@pytest.fixture
def admin_headers():
    return {"X-User-Id": "1", "X-User-Role": "admin"}

@pytest.fixture
def user_headers():
    return {"X-User-Id": "10", "X-User-Role": "user"}

def test_users_me_returns_current_user(client, user_headers):
    response = client.get("/users/users/me", headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 10
    assert data["role"] == "user"

def test_no_user_id_returns_401(client):
    response = client.get("/users/users/me", headers={"X-User-Role": "user"})
    assert response.status_code == 401

def test_regular_user_cannot_access_admin_stats(client, user_headers):
    response = client.get("/admin/admin/stats", headers=user_headers)
    assert response.status_code == 403

def test_admin_can_access_stats(client, admin_headers, user_headers):
    client.post("/tasks/tasks", json={"title": "Task1", "status": "todo", "priority": 3}, headers=user_headers)
    client.post("/tasks/tasks", json={"title": "Task2", "status": "done", "priority": 4}, headers=user_headers)
    response = client.get("/admin/admin/stats", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_tasks"] == 2
    assert data["by_status"]["todo"] == 1
    assert data["by_status"]["done"] == 1

def test_regular_user_cannot_delete_foreign_task(client, user_headers):
    create = client.post("/tasks/tasks", json={"title": "Foreign Task", "status": "todo", "priority": 3}, headers={"X-User-Id": "20"})
    task_id = create.json()["id"]
    response = client.delete(f"/tasks/tasks/{task_id}", headers=user_headers)
    assert response.status_code == 404

def test_admin_can_delete_foreign_task(client, admin_headers):
    create = client.post("/tasks/tasks", json={"title": "Foreign Task", "status": "todo", "priority": 3}, headers={"X-User-Id": "20", "X-User-Role": "user"})
    task_id = create.json()["id"]
    response = client.delete(f"/admin/admin/tasks/{task_id}", headers=admin_headers)
    assert response.status_code == 204

def test_websocket_connection():
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    with client.websocket_connect("/ws/rooms/python?username=alice") as websocket:
        data = websocket.receive_json()
        assert data["type"] == "system"
        assert "joined" in data["message"]

def test_websocket_message_too_long():
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    with client.websocket_connect("/ws/rooms/python?username=alice") as websocket:
        websocket.receive_json()
        websocket.send_json({"type": "message", "text": "a" * 301})
        response = websocket.receive_json()
        assert response["type"] == "error"
        assert response["detail"] == "Message is too long"

def test_websocket_two_clients_same_room():
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    with client.websocket_connect("/ws/rooms/python?username=alice") as ws1, \
         client.websocket_connect("/ws/rooms/python?username=bob") as ws2:
        ws1.receive_json()
        ws2.receive_json()
        ws1.send_json({"type": "message", "text": "Hello everyone"})
        msg1 = ws1.receive_json()
        msg2 = ws2.receive_json()
        assert msg1["text"] == "Hello everyone"
        assert msg2["text"] == "Hello everyone"

def test_rooms_users_endpoint():
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    with client.websocket_connect("/ws/rooms/python?username=alice"):
        response = client.get("/rooms/python/users")
        assert response.status_code == 200
        data = response.json()
        assert data["room_id"] == "python"
        assert "alice" in data["users"]

def test_user_disappears_after_disconnect():
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    with client.websocket_connect("/ws/rooms/python?username=alice") as websocket:
        response = client.get("/rooms/python/users")
        assert "alice" in response.json()["users"]
    response = client.get("/rooms/python/users")
    assert "alice" not in response.json()["users"]