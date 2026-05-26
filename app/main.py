from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.routers import tasks_router, users_router, admin_router
from app.storage import get_storage
from app.schemas import HealthResponse

app = FastAPI(title="Task Manager API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tasks_router)
app.include_router(users_router)
app.include_router(admin_router)


@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check() -> dict:
    return {"status": "ok"}


# WebSocket для задания 3
from fastapi import WebSocket, WebSocketDisconnect, Query
from typing import Dict
import json


class RoomManager:
    def __init__(self) -> None:
        self.rooms: Dict[str, Dict[str, WebSocket]] = {}

    def connect(self, room_id: str, username: str, websocket: WebSocket) -> None:
        if room_id not in self.rooms:
            self.rooms[room_id] = {}
        self.rooms[room_id][username] = websocket

    def disconnect(self, room_id: str, username: str) -> None:
        if room_id in self.rooms:
            if username in self.rooms[room_id]:
                del self.rooms[room_id][username]
            if not self.rooms[room_id]:
                del self.rooms[room_id]

    async def broadcast(self, room_id: str, payload: dict) -> None:
        if room_id in self.rooms:
            for username, ws in self.rooms[room_id].items():
                try:
                    await ws.send_json(payload)
                except Exception:
                    pass

    def get_users(self, room_id: str) -> list:
        if room_id in self.rooms:
            return list(self.rooms[room_id].keys())
        return []


room_manager = RoomManager()


@app.websocket("/ws/rooms/{room_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    room_id: str,
    username: str = Query(None)
) -> None:
    if not username or not username.strip():
        await websocket.close(code=1008)
        return
    
    username = username.strip()
    await websocket.accept()
    
    room_manager.connect(room_id, username, websocket)
    
    # Оповещение о подключении
    await room_manager.broadcast(room_id, {
        "type": "system",
        "message": f"{username} connected",
        "users": room_manager.get_users(room_id)
    })
    
    try:
        while True:
            data = await websocket.receive_json()
            message_text = data.get("text", "")
            
            if len(message_text) > 300:
                await websocket.send_json({
                    "type": "error",
                    "detail": "Message is too long"
                })
                continue
            
            if data.get("type") == "message":
                await room_manager.broadcast(room_id, {
                    "type": "message",
                    "room_id": room_id,
                    "username": username,
                    "text": message_text
                })
    
    except WebSocketDisconnect:
        room_manager.disconnect(room_id, username)
        await room_manager.broadcast(room_id, {
            "type": "system",
            "message": f"{username} disconnected",
            "users": room_manager.get_users(room_id)
        })


@app.get("/rooms/{room_id}/users", tags=["rooms"])
async def get_room_users(room_id: str) -> dict:
    return {"room_id": room_id, "users": room_manager.get_users(room_id)}