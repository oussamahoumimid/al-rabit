"""Room management: create, join, resume, leave, settings.

This module is pure game logic with no networking, so it is easy to test.
`sockets.py` calls it and broadcasts the results.
"""

import random
import secrets

from .. import config
from ..moderation.filter import ContentFilter
from ..moderation.normalize import clean_display, normalize_ar
from .engine import GameEngine
from .links import LinkBank
from .models import LOBBY, GameError, Player, Room
from .words import WordBank


def validate_name(raw: object, content_filter: ContentFilter | None = None) -> str:
    """Return a cleaned nickname or raise GameError."""
    name = clean_display(raw if isinstance(raw, str) else "")
    if len(name) < config.NAME_MIN_LEN:
        raise GameError("name_too_short")
    if len(name) > config.NAME_MAX_LEN:
        raise GameError("name_too_long")
    if not any(ch.isalpha() for ch in name):
        raise GameError("name_invalid")
    if content_filter and content_filter.is_blocked(name):
        raise GameError("name_blocked")
    return name


class RoomManager:
    def __init__(
        self,
        rng: random.Random | None = None,
        words: WordBank | None = None,
        content_filter: ContentFilter | None = None,
        links: LinkBank | None = None,
    ):
        self.rooms: dict[str, Room] = {}
        self._rng = rng or random.SystemRandom()
        self.filter = content_filter or ContentFilter.from_file()
        self.engine = GameEngine(
            words or WordBank.from_file(),
            rng=self._rng,
            content_filter=self.filter,
            links=links if links is not None else LinkBank.from_dir(),
        )

    # --- helpers ---------------------------------------------------------------

    def _new_code(self) -> str:
        digits = config.ROOM_CODE_DIGITS
        for _ in range(1000):
            code = str(self._rng.randrange(10**digits)).zfill(digits)
            if code not in self.rooms:
                return code
        raise GameError("server_busy")

    def _add_player(self, room: Room, name: str) -> Player:
        used_colors = {p.color for p in room.players.values()}
        color = next(c for c in config.PLAYER_COLORS if c not in used_colors)
        player = Player(
            id=secrets.token_hex(6),
            token=secrets.token_urlsafe(24),
            name=name,
            color=color,
            join_order=room.next_join_order,
        )
        room.next_join_order += 1
        room.players[player.id] = player
        if not room.host_id:
            room.host_id = player.id
        return player

    def get(self, code: object) -> Room:
        room = self.rooms.get(str(code or "").strip())
        if room is None:
            raise GameError("room_not_found")
        return room

    def _require_host(self, room: Room, player: Player) -> None:
        if room.host_id != player.id:
            raise GameError("not_host")

    # --- actions ---------------------------------------------------------------

    def create_room(self, raw_name: object) -> tuple[Room, Player]:
        name = validate_name(raw_name, self.filter)
        room = Room(code=self._new_code())
        self.rooms[room.code] = room
        player = self._add_player(room, name)
        return room, player

    def join_room(self, code: object, raw_name: object) -> tuple[Room, Player]:
        room = self.get(code)
        name = validate_name(raw_name, self.filter)
        # Joining mid-game is allowed: the newcomer watches until the next round.
        if len(room.players) >= config.MAX_PLAYERS:
            raise GameError("room_full")
        key = normalize_ar(name)
        if any(normalize_ar(p.name) == key for p in room.players.values()):
            raise GameError("name_taken")
        return room, self._add_player(room, name)

    def resume(self, code: object, player_id: object, token: object) -> tuple[Room, Player]:
        room = self.get(code)
        player = room.players.get(str(player_id or ""))
        if player is None or not secrets.compare_digest(player.token, str(token or "")):
            raise GameError("session_expired")
        return room, player

    def remove_player(self, room: Room, player_id: str) -> Room | None:
        """Remove a player. Returns the room, or None if it was deleted."""
        room.players.pop(player_id, None)
        if not room.players:
            self.rooms.pop(room.code, None)
            return None
        if room.host_id == player_id:
            # Prefer the earliest-joined player who is still connected.
            ordered = room.ordered_players()
            connected = [p for p in ordered if p.connected]
            room.host_id = (connected or ordered)[0].id
        self.engine.on_player_removed(room, player_id)
        return room

    def transfer_host_if_offline(self, room: Room) -> None:
        """Give the crown to a connected player if the host is offline."""
        host = room.players.get(room.host_id)
        if host and host.connected:
            return
        connected = [p for p in room.ordered_players() if p.connected]
        if connected:
            room.host_id = connected[0].id

    def update_settings(self, room: Room, player: Player, data: object) -> None:
        self._require_host(room, player)
        if room.phase != LOBBY:
            raise GameError("game_in_progress")
        if not isinstance(data, dict):
            raise GameError("bad_request")
        s = room.settings
        if "roundsDelta" in data:
            # Relative change (+1 / -1): safe even when taps arrive faster than updates.
            delta = data["roundsDelta"]
            if delta not in (-1, 1) or isinstance(delta, bool):
                raise GameError("bad_request")
            data = {**data, "rounds": s.rounds + delta}
        if "rounds" in data:
            rounds = data["rounds"]
            if not isinstance(rounds, int) or isinstance(rounds, bool):
                raise GameError("bad_request")
            s.rounds = max(config.ROUNDS_MIN, min(config.ROUNDS_MAX, rounds))
        if "roundPerPlayer" in data:
            s.round_per_player = bool(data["roundPerPlayer"])
        if "difficulty" in data:
            if data["difficulty"] not in config.DIFFICULTIES:
                raise GameError("bad_request")
            s.difficulty = data["difficulty"]
        if "speed" in data:
            if data["speed"] not in config.SPEEDS:
                raise GameError("bad_request")
            s.speed = data["speed"]

    def start_game(self, room: Room, player: Player) -> None:
        self._require_host(room, player)
        if room.phase != LOBBY:
            raise GameError("game_in_progress")
        if room.connected_count() < config.MIN_PLAYERS:
            raise GameError("not_enough_players")
        self.engine.start_game(room)
