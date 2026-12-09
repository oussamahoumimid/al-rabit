"""Entry point: one server for the API, the realtime socket and the web page.

Run locally (from the repository root):
    uvicorn app.main:app --app-dir server --reload
"""

from pathlib import Path

import socketio
import random

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import config
from .game.links import LinkBank
from .game.rooms import RoomManager
from .game.words import level_for_round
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


_solo_rng = random.SystemRandom()


@api.get("/api/solo")
def solo(difficulty: str = "progressive") -> dict:
    """A solo game against the bot: rounds of two words and ready-made links.

    The scores are included (solo has nobody to cheat against); the client
    hides them until the player has chosen.
    """
    if difficulty not in config.DIFFICULTIES:
        difficulty = "progressive"
    bank = manager.engine.links
    used: set[str] = set()
    rounds = []
    for n in range(1, config.SOLO_ROUNDS + 1):
        level = level_for_round(n, config.SOLO_ROUNDS, difficulty)
        pair = bank.pick(level, used, _solo_rng)
        if pair is None:
            break
        used.update((pair.key, pair.a, pair.b))
        options = LinkBank.solo_options(pair, _solo_rng)
        rounds.append(
            {
                "words": [pair.a, pair.b],
                "level": pair.level,
                "options": [{"text": o.text, "score": o.score} for o in options],
            }
        )
    return {"rounds": rounds}


# Serve the built Svelte app (client/dist) if it exists.
if CLIENT_DIST.is_dir():
    api.mount("/", StaticFiles(directory=CLIENT_DIST, html=True), name="client")

# Socket.IO handles /socket.io/*, everything else goes to FastAPI.
app = socketio.ASGIApp(sio, other_asgi_app=api)
