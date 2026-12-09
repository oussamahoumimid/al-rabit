"""Socket.IO event handlers: the bridge between phones and game logic.

Every handler returns an "ack" dict to the caller:
    {"ok": True, ...}  or  {"ok": False, "error": "<code>"}
After any change, `sync(room)` sends each player their own view of the room
and (re)arms the timer that ends the current phase.
"""

import asyncio
import time

import socketio

from . import config
from .game.models import LOBBY, GameError, Player, Room
from .game.rooms import RoomManager


def register(sio: socketio.AsyncServer, manager: RoomManager) -> None:
    engine = manager.engine
    # player_id -> pending "grace period expired" task
    grace_tasks: dict[str, asyncio.Task] = {}
    # room code -> task that fires when the current phase's time is up
    phase_tasks: dict[str, asyncio.Task] = {}
    # sid -> timestamps of recent events (simple flood protection)
    recent_events: dict[str, list[float]] = {}
    sweeper_started = False

    # --- broadcasting & timers -------------------------------------------------

    async def sync(room: Room | None) -> None:
        if room is None or room.code not in manager.rooms:
            return
        engine.update_pause(room)
        room.empty_since = None if room.connected_count() else (room.empty_since or time.time())
        for p in room.players.values():
            if p.sid:
                await sio.emit("room_state", room.view_for(p.id), to=p.sid)
        arm_timer(room)

    def arm_timer(room: Room) -> None:
        old = phase_tasks.pop(room.code, None)
        if old and old is not asyncio.current_task():
            old.cancel()
        if room.phase_deadline is None:
            return
        token = room.phase_token

        async def fire() -> None:
            await asyncio.sleep(max(0.0, room.phase_deadline - time.time()))
            # Ignore if the phase already moved on, or the room is gone.
            if manager.rooms.get(room.code) is room and room.phase_token == token:
                engine.phase_timeout(room)
                await sync(room)

        phase_tasks[room.code] = asyncio.create_task(fire())

    def cancel_grace(player_id: str) -> None:
        task = grace_tasks.pop(player_id, None)
        if task:
            task.cancel()

    async def sweep_idle_rooms() -> None:
        """Every minute, delete rooms where nobody has been online for a while."""
        while True:
            await asyncio.sleep(60)
            now = time.time()
            for code, room in list(manager.rooms.items()):
                if room.empty_since and now - room.empty_since > config.ROOM_IDLE_SECONDS:
                    manager.rooms.pop(code, None)
                    task = phase_tasks.pop(code, None)
                    if task:
                        task.cancel()
                    for pid in room.players:
                        cancel_grace(pid)

    def too_many_events(sid: str) -> bool:
        now = time.time()
        stamps = [t for t in recent_events.get(sid, []) if now - t < config.RATE_LIMIT_WINDOW]
        stamps.append(now)
        recent_events[sid] = stamps
        return len(stamps) > config.RATE_LIMIT_EVENTS

    async def remove(room: Room, player_id: str) -> None:
        cancel_grace(player_id)
        result = manager.remove_player(room, player_id)
        if result is None:  # room deleted
            task = phase_tasks.pop(room.code, None)
            if task:
                task.cancel()
        await sync(result)

    # --- session binding ---------------------------------------------------------

    async def unbind(sid: str) -> None:
        await sio.save_session(sid, {})

    async def bind(sid: str, room: Room, player: Player) -> dict:
        """Attach this connection to a player seat and return the success ack."""
        cancel_grace(player.id)
        player.sid = sid
        player.connected = True
        await sio.save_session(sid, {"code": room.code, "player_id": player.id})
        await sync(room)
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
            if too_many_events(sid):
                return {"ok": False, "error": "slow_down"}
            try:
                return await fn(sid, data if isinstance(data, dict) else {})
            except GameError as e:
                return {"ok": False, "error": e.code}

        sio.on(fn.__name__, wrapped)
        return fn

    # --- connection lifecycle ------------------------------------------------------

    @sio.event
    async def connect(sid, environ, auth=None):
        nonlocal sweeper_started
        if not sweeper_started:
            sweeper_started = True
            asyncio.create_task(sweep_idle_rooms())
        await sio.save_session(sid, {})

    @sio.event
    async def disconnect(sid, reason=None):
        recent_events.pop(sid, None)
        try:
            room, player = await current(sid)
        except GameError:
            return
        player.connected = False
        player.sid = None
        await sync(room)

        async def grace_expired(code: str, player_id: str) -> None:
            await asyncio.sleep(config.RECONNECT_GRACE_SECONDS)
            grace_tasks.pop(player_id, None)
            room = manager.rooms.get(code)
            p = room.players.get(player_id) if room else None
            if p is None or p.connected:
                return
            if room.phase == LOBBY:
                await remove(room, player_id)
            else:
                # Mid-game: keep the seat and score so they can come back,
                # but don't let the game wait for them.
                manager.transfer_host_if_offline(room)
                engine.check_progress(room)
                await sync(room)

        cancel_grace(player.id)
        grace_tasks[player.id] = asyncio.create_task(grace_expired(room.code, player.id))

    # --- room actions ----------------------------------------------------------------

    @handler
    async def create_room(sid, data):
        await leave_current(sid)
        room, player = manager.create_room(data.get("name"))
        return await bind(sid, room, player)

    @handler
    async def join_room(sid, data):
        await leave_current(sid)
        room, player = manager.join_room(data.get("code"), data.get("name"))
        return await bind(sid, room, player)

    @handler
    async def resume(sid, data):
        room, player = manager.resume(data.get("code"), data.get("playerId"), data.get("token"))
        return await bind(sid, room, player)

    async def leave_current(sid: str) -> None:
        """If this connection already sits in a room, leave it first."""
        try:
            room, player = await current(sid)
        except GameError:
            return
        await unbind(sid)
        await remove(room, player.id)

    @handler
    async def leave_room(sid, data):
        room, player = await current(sid)
        await unbind(sid)
        await remove(room, player.id)
        return {"ok": True}

    @handler
    async def update_settings(sid, data):
        room, player = await current(sid)
        manager.update_settings(room, player, data)
        await sync(room)
        return {"ok": True}

    @handler
    async def start_game(sid, data):
        room, player = await current(sid)
        manager.start_game(room, player)
        await sync(room)
        return {"ok": True}

    # --- round actions -------------------------------------------------------------------

    @handler
    async def swap_words(sid, data):
        room, player = await current(sid)
        engine.swap_words(room, player)
        await sync(room)
        return {"ok": True}

    @handler
    async def submit_link(sid, data):
        room, player = await current(sid)
        engine.submit_link(room, player, data.get("text"))
        await sync(room)
        return {"ok": True}

    @handler
    async def choose_link(sid, data):
        room, player = await current(sid)
        engine.choose_link(room, player, data.get("optionId"))
        await sync(room)
        return {"ok": True}

    @handler
    async def cast_vote(sid, data):
        room, player = await current(sid)
        engine.cast_vote(room, player, data.get("linkId"))
        await sync(room)
        return {"ok": True}

    @handler
    async def next_round(sid, data):
        room, player = await current(sid)
        engine.next_round(room, player)
        await sync(room)
        return {"ok": True}

    @handler
    async def end_game(sid, data):
        room, player = await current(sid)
        engine.end_game(room, player)
        await sync(room)
        return {"ok": True}

    @handler
    async def play_again(sid, data):
        room, player = await current(sid)
        engine.play_again(room, player)
        await sync(room)
        return {"ok": True}
