from fastapi import Header, HTTPException, status, WebSocket
from typing import Dict

class RoomManager:
    def __init__(self):
        self.rooms: Dict[str, Dict[str, WebSocket]] = {}
    
    async def connect(self, room_id: str, username: str, websocket: WebSocket):
        await websocket.accept()
        if room_id not in self.rooms:
            self.rooms[room_id] = {}
        self.rooms[room_id][username] = websocket
        await self.broadcast(room_id, {
            "type": "system",
            "message": f"{username} joined the room"
        })
    
    async def disconnect(self, room_id: str, username: str, websocket: WebSocket):
        if room_id in self.rooms and username in self.rooms[room_id]:
            del self.rooms[room_id][username]
            await self.broadcast(room_id, {
                "type": "system",
                "message": f"{username} left the room"
            })
            if not self.rooms[room_id]:
                del self.rooms[room_id]
    
    async def broadcast(self, room_id: str, payload: dict):
        if room_id in self.rooms:
            for username, ws in self.rooms[room_id].items():
                try:
                    await ws.send_json(payload)
                except:
                    pass
    
    def get_users(self, room_id: str) -> list:
        if room_id in self.rooms:
            return list(self.rooms[room_id].keys())
        return []

room_manager = RoomManager()

_tasks_storage = {}
_task_id_counter = 1

def get_storage():
    return {"tasks": _tasks_storage, "counter": _task_id_counter}

def get_current_user(
    x_user_id: str = Header(None, alias="X-User-Id"),
    x_user_role: str = Header("user", alias="X-User-Role")
):
    if x_user_id is None:
        raise HTTPException(status_code=401, detail="X-User-Id header required")
    try:
        user_id = int(x_user_id)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid X-User-Id")
    return {"id": user_id, "role": x_user_role}

def require_admin(current_user: dict = None):
    if not current_user or current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

def get_room_manager():
    return room_manager