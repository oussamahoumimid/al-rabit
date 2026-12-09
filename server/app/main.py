"""Entry point: one server for the API, the realtime socket and the web page.

Run locally (from the repository root):
    uvicorn app.main:app --app-dir server --reload
"""

from pathlib import Path

import socketio
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import config
from .game.rooms import RoomManager
from .sockets import register

ROOT_DIR = Path(__file__).resolve().parents[2]
CLIENT_DIST = ROOT_DIR / "client" / "dist"

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=config.ALLOWED_ORIGINS,
    ping_interval=10,  # detect dropped phones quickly
    ping_timeout=10,
)
manager = RoomManager()
register(sio, manager)

api = FastAPI(title="Al-Rabit Al-Ajib")


@api.get("/health")
def health() -> dict:
    """Used by Render to check that the server is alive."""
    return {"ok": True, "rooms": len(manager.rooms)}


# Serve the built Svelte app (client/dist) if it exists.
if CLIENT_DIST.is_dir():
    api.mount("/", StaticFiles(directory=CLIENT_DIST, html=True), name="client")

# Socket.IO handles /socket.io/*, everything else goes to FastAPI.
app = socketio.ASGIApp(sio, other_asgi_app=api)
