"""Socket.IO event handlers: the bridge between phones and game logic.

Every handler returns an "ack" dict to the caller:
    {"ok": True, ...}  or  {"ok": False, "error": "<code>"}
After any change, the full public room state is broadcast to the room.
"""

import asyncio

import socketio

from . import config
from .game.models import GameError, Player, Room
from .game.rooms import RoomManager


def register(sio: socketio.AsyncServer, manager: RoomManager) -> None:
    # player_id -> pending "remove after grace period" task
    removal_tasks: dict[str, asyncio.Task] = {}

    async def broadcast(room: Room | None) -> None:
        if room is not None:
            await sio.emit("room_state", room.public(), room=room.code)

    def cancel_removal(player_id: str) -> None:
        task = removal_tasks.pop(player_id, None)
        if task:
            task.cancel()

    async def unbind(sid: str) -> None:
        """Detach this connection from whatever room it was in."""
        session = await sio.get_session(sid)
        if session.get("code"):
            await sio.leave_room(sid, session["code"])
        await sio.save_session(sid, {})

    async def bind(sid: str, room: Room, player: Player) -> dict:
        """Attach this connection to a player seat and return the success ack."""
        await unbind(sid)
        cancel_removal(player.id)
        player.sid = sid
        player.connected = True
        await sio.save_session(sid, {"code": room.code, "player_id": player.id})
        await sio.enter_room(sid, room.code)
        await broadcast(room)
        return {"ok": True, "code": room.code, "playerId": player.id, "token": player.token}

    async def current(sid: str) -> tuple[Room, Player]:
        """Find the room and player for this connection, or raise."""
        session = await sio.get_session(sid)
        room = manager.rooms.get(session.get("code", ""))
        player = room.players.get(session.get("player_id", "")) if room else None
        # If the player reconnected from another tab, the old tab loses control.
        if room is None or player is None or player.sid != sid:
            raise GameError("session_expired")
        return room, player

    def handler(fn):
        """Decorator: register an event and turn GameError into an error ack."""

        async def wrapped(sid, data=None):
            try:
                return await fn(sid, data if isinstance(data, dict) else {})
            except GameError as e:
                return {"ok": False, "error": e.code}

        wrapped.__name__ = fn.__name__
        sio.on(fn.__name__, wrapped)
        return fn

    # --- connection lifecycle ---------------------------------------------------

    @sio.event
    async def connect(sid, environ, auth=None):
        await sio.save_session(sid, {})

    @sio.event
    async def disconnect(sid, reason=None):
        try:
            room, player = await current(sid)
        except GameError:
            return
        player.connected = False
        player.sid = None
        await broadcast(room)

        async def remove_later(code: str, player_id: str) -> None:
            await asyncio.sleep(config.RECONNECT_GRACE_SECONDS)
            removal_tasks.pop(player_id, None)
            room = manager.rooms.get(code)
            p = room.players.get(player_id) if room else None
            if p is not None and not p.connected:
                await broadcast(manager.remove_player(room, player_id))

        cancel_removal(player.id)
        removal_tasks[player.id] = asyncio.create_task(remove_later(room.code, player.id))

    # --- room actions -----------------------------------------------------------

    @handler
    async def create_room(sid, data):
        room, player = manager.create_room(data.get("name"))
        return await bind(sid, room, player)

    @handler
    async def join_room(sid, data):
        room, player = manager.join_room(data.get("code"), data.get("name"))
        return await bind(sid, room, player)

    @handler
    async def resume(sid, data):
        room, player = manager.resume(data.get("code"), data.get("playerId"), data.get("token"))
        return await bind(sid, room, player)

    @handler
    async def leave_room(sid, data):
        room, player = await current(sid)
        cancel_removal(player.id)
        await unbind(sid)
        await broadcast(manager.remove_player(room, player.id))
        return {"ok": True}

    @handler
    async def update_settings(sid, data):
        room, player = await current(sid)
        manager.update_settings(room, player, data)
        await broadcast(room)
        return {"ok": True}

    @handler
    async def start_game(sid, data):
        room, player = await current(sid)
        manager.start_game(room, player)
        await broadcast(room)
        return {"ok": True}
