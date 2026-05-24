from fastapi import FastAPI
from app.routers import tasks, users, admin
from app.dependencies import get_storage

app = FastAPI(title="Task Manager API")

app.include_router(tasks.router)
app.include_router(users.router)
app.include_router(admin.router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.on_event("startup")
async def startup():
    storage = get_storage()
    storage.clear()

@app.websocket("/ws/rooms/{room_id}")
async def websocket_endpoint(websocket, room_id: str, username: str = None):
    from app.dependencies import room_manager
    if not username or not username.strip():
        await websocket.close(code=1008)
        return
    
    await room_manager.connect(room_id, username.strip(), websocket)
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "message":
                text = data.get("text", "")
                if len(text) > 300:
                    await websocket.send_json({"type": "error", "detail": "Message is too long"})
                else:
                    await room_manager.broadcast(room_id, {
                        "type": "message",
                        "room_id": room_id,
                        "username": username.strip(),
                        "text": text
                    })
    except:
        await room_manager.disconnect(room_id, username.strip(), websocket)