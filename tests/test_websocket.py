import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.storage import get_storage
import json


@pytest.fixture
def client():
    storage = get_storage()
    storage.clear()
    return TestClient(app)


def test_websocket_connect_valid_username(client):
    with client.websocket_connect("/ws/rooms/test?username=alice") as websocket:
        data = websocket.receive_json()
        assert data["type"] == "system"
        assert "alice connected" in data["message"]


def test_websocket_connect_invalid_username(client):
    with pytest.raises(Exception):
        with client.websocket_connect("/ws/rooms/test?username=") as websocket:
            pass


def test_websocket_send_and_receive_message(client):
    with client.websocket_connect("/ws/rooms/chat?username=bob") as websocket:
        # Получаем системное сообщение о подключении
        data = websocket.receive_json()
        assert data["type"] == "system"
        
        # Отправляем сообщение
        websocket.send_json({"type": "message", "text": "Hello, world!"})
        
        # Получаем ответ
        response = websocket.receive_json()
        assert response["type"] == "message"
        assert response["text"] == "Hello, world!"
        assert response["username"] == "bob"
        assert response["room_id"] == "chat"


def test_two_clients_same_room_receive_message(client):
    with client.websocket_connect("/ws/rooms/same?username=alice") as ws1:
        # alice получает системное сообщение о своём подключении
        msg = ws1.receive_json()
        assert msg["type"] == "system"
        assert "alice connected" in msg["message"]
        
        with client.websocket_connect("/ws/rooms/same?username=bob") as ws2:
            # bob получает системное сообщение о своём подключении
            msg = ws2.receive_json()
            assert msg["type"] == "system"
            assert "bob connected" in msg["message"]
            
            # alice получает системное сообщение о подключении bob (broadcast)
            msg = ws1.receive_json()
            assert msg["type"] == "system"
            assert "bob connected" in msg["message"]
            
            # Alice отправляет сообщение
            ws1.send_json({"type": "message", "text": "Hi Bob!"})
            
            # alice получает своё сообщение
            msg1 = ws1.receive_json()
            assert msg1["type"] == "message"
            assert msg1["text"] == "Hi Bob!"
            assert msg1["username"] == "alice"
            
            # bob получает сообщение от alice
            msg2 = ws2.receive_json()
            assert msg2["type"] == "message"
            assert msg2["text"] == "Hi Bob!"
            assert msg2["username"] == "alice"


def test_different_rooms_do_not_share_messages(client):
    with client.websocket_connect("/ws/rooms/room1?username=alice") as ws1:
        # Пропускаем системное сообщение
        ws1.receive_json()
        
        with client.websocket_connect("/ws/rooms/room2?username=bob") as ws2:
            # Пропускаем системное сообщение для bob
            ws2.receive_json()
            
            ws1.send_json({"type": "message", "text": "Secret"})
            
            # ws1 получает своё сообщение
            msg1 = ws1.receive_json()
            assert msg1["type"] == "message"
            assert msg1["text"] == "Secret"
            
            # Проверяем что ws2 не получает чужие сообщения
            with pytest.raises(Exception):
                ws2.receive_json(timeout=0.5)


def test_message_too_long_returns_error(client):
    with client.websocket_connect("/ws/rooms/long?username=alice") as websocket:
        # Пропускаем системное сообщение
        websocket.receive_json()
        
        long_text = "a" * 301
        websocket.send_json({"type": "message", "text": long_text})
        
        error = websocket.receive_json()
        assert error["type"] == "error"
        assert "too long" in error["detail"].lower()


def test_user_removed_from_room_after_disconnect(client):
    with client.websocket_connect("/ws/rooms/disconnect?username=alice") as websocket:
        # Пропускаем системное сообщение
        websocket.receive_json()
        
        response = client.get("/rooms/disconnect/users")
        assert response.status_code == 200
        assert "alice" in response.json()["users"]
    
    # После закрытия соединения даем время на обработку
    import time
    time.sleep(0.1)
    
    response = client.get("/rooms/disconnect/users")
    assert response.status_code == 200
    assert "alice" not in response.json()["users"]