"""Integration tests: real Socket.IO clients talking to a real server."""

import asyncio
import socket

import pytest
import socketio
import uvicorn

from app import config
from app import main as app_main


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
async def server(monkeypatch):
    monkeypatch.setattr(config, "RECONNECT_GRACE_SECONDS", 0.5)
    app_main.manager.rooms.clear()
    port = free_port()
    srv = uvicorn.Server(uvicorn.Config(app_main.app, port=port, log_level="warning"))
    task = asyncio.create_task(srv.serve())
    while not srv.started:
        await asyncio.sleep(0.02)
    yield f"http://127.0.0.1:{port}"
    srv.should_exit = True
    await task


class Phone:
    """A fake phone: a Socket.IO client that remembers the latest room state."""

    def __init__(self):
        self.sio = socketio.AsyncClient()
        self.state = None
        self.sio.on("room_state", self._on_state)

    async def _on_state(self, data):
        self.state = data

    async def connect(self, url):
        await self.sio.connect(url, transports=["websocket"])
        return self

    async def call(self, event, data=None):
        return await self.sio.call(event, data or {}, timeout=5)

    async def wait_for(self, check, timeout=3.0):
        for _ in range(int(timeout / 0.02)):
            if self.state and check(self.state):
                return self.state
            await asyncio.sleep(0.02)
        raise AssertionError(f"condition not met, last state: {self.state}")


async def make_room(url, names=("أسامة", "سارة", "خالد")):
    phones = [await Phone().connect(url) for _ in names]
    res = await phones[0].call("create_room", {"name": names[0]})
    seats = [res]
    for p, n in zip(phones[1:], names[1:]):
        seats.append(await p.call("join_room", {"code": res["code"], "name": n}))
    return phones, seats


async def test_refresh_resumes_same_seat(server):
    phones, seats = await make_room(server)
    await phones[1].sio.disconnect()  # page refresh = new connection
    fresh = await Phone().connect(server)
    res = await fresh.call("resume", {"code": seats[1]["code"], "playerId": seats[1]["playerId"], "token": seats[1]["token"]})
    assert res["ok"] and res["playerId"] == seats[1]["playerId"]
    state = await phones[0].wait_for(lambda s: all(p["connected"] for p in s["players"]))
    assert len(state["players"]) == 3


async def test_lobby_drops_player_after_grace(server):
    phones, _ = await make_room(server)
    await phones[2].sio.disconnect()
    await phones[0].wait_for(lambda s: len(s["players"]) == 2, timeout=3)


async def test_game_pauses_and_resumes(server):
    phones, seats = await make_room(server)
    assert (await phones[0].call("start_game"))["ok"]
    await phones[0].wait_for(lambda s: s["phase"] == "writing")
    await phones[2].sio.disconnect()  # only 2 of 3 online -> pause
    state = await phones[0].wait_for(lambda s: s["paused"])
    assert state["phaseEndsIn"] is None
    res = await phones[1].call("submit_link", {"text": "رابط أثناء التوقف"})
    assert res == {"ok": False, "error": "game_paused"}
    back = await Phone().connect(server)
    await back.call("resume", {"code": seats[2]["code"], "playerId": seats[2]["playerId"], "token": seats[2]["token"]})
    state = await phones[0].wait_for(lambda s: not s["paused"])
    assert state["phaseEndsIn"] > 0
    # Mid-game the offline player keeps their seat (and score) after the grace period.
    await back.sio.disconnect()
    await asyncio.sleep(1)
    assert len(phones[0].state["players"]) == 3


async def test_second_tab_takes_over(server):
    phones, seats = await make_room(server)
    tab2 = await Phone().connect(server)
    await tab2.call("resume", {"code": seats[0]["code"], "playerId": seats[0]["playerId"], "token": seats[0]["token"]})
    res = await phones[0].call("update_settings", {"speed": "fast"})  # old tab lost control
    assert res == {"ok": False, "error": "session_expired"}
    assert (await tab2.call("update_settings", {"speed": "fast"}))["ok"]


async def test_flood_is_limited(server):
    phones, _ = await make_room(server)
    results = [await phones[0].call("update_settings", {"speed": "fast"}) for _ in range(config.RATE_LIMIT_EVENTS + 5)]
    assert {"ok": False, "error": "slow_down"} in results
