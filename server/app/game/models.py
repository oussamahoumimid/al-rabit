"""Plain data classes describing a room and its players.

`public()` methods return only what every player is allowed to see.
Secrets (like the reconnect token) never leave the server through them.
"""

from dataclasses import dataclass, field
import time

from .. import config


class GameError(Exception):
    """A rule was broken. `code` is translated to Arabic by the client."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass
class Player:
    id: str
    token: str  # secret, used to resume after a disconnect
    name: str
    color: str
    join_order: int
    sid: str | None = None  # current Socket.IO connection id
    connected: bool = True
    score: int = 0

    def public(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "color": self.color,
            "connected": self.connected,
            "score": self.score,
        }


@dataclass
class Settings:
    rounds: int = config.ROUNDS_DEFAULT
    round_per_player: bool = False  # if True, rounds = number of players
    speed: str = config.DEFAULT_SPEED

    def public(self) -> dict:
        return {
            "rounds": self.rounds,
            "roundPerPlayer": self.round_per_player,
            "speed": self.speed,
        }


@dataclass
class Room:
    code: str
    host_id: str = ""
    players: dict[str, Player] = field(default_factory=dict)
    settings: Settings = field(default_factory=Settings)
    phase: str = "lobby"  # lobby -> playing (rounds arrive in M2)
    created_at: float = field(default_factory=time.time)
    next_join_order: int = 0

    def ordered_players(self) -> list[Player]:
        return sorted(self.players.values(), key=lambda p: p.join_order)

    def connected_count(self) -> int:
        return sum(1 for p in self.players.values() if p.connected)

    def public(self) -> dict:
        return {
            "code": self.code,
            "phase": self.phase,
            "hostId": self.host_id,
            "settings": self.settings.public(),
            "players": [p.public() for p in self.ordered_players()],
            "minPlayers": config.MIN_PLAYERS,
            "maxPlayers": config.MAX_PLAYERS,
        }
