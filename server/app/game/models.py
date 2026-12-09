"""Plain data classes describing a room, its players and the current round.

`view_for(player_id)` builds what ONE player is allowed to see: public info
plus their own secrets (their link, their vote). Other players' links stay
hidden until the voting phase, and their authors until the reveal.
"""

from dataclasses import dataclass, field
import time

from .. import config

# Room phases, in game order.
LOBBY = "lobby"
WRITING = "writing"
VOTING = "voting"
REVEAL = "reveal"
FINAL = "final"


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
    difficulty: str = config.DEFAULT_DIFFICULTY  # progressive | easy | hard

    def public(self) -> dict:
        return {
            "rounds": self.rounds,
            "roundPerPlayer": self.round_per_player,
            "speed": self.speed,
            "difficulty": self.difficulty,
        }


@dataclass
class LinkEntry:
    id: str  # random id, reveals nothing about the author
    author_id: str
    author_name: str  # kept in case the author leaves before the reveal
    author_color: str
    text: str
    is_true: bool
    score: int | None = None  # closeness of a ready-made link; None if typed


@dataclass
class Option:
    """A ready-made link offered to one player in this round."""

    id: str
    text: str
    score: int


@dataclass
class Round:
    number: int
    teller_id: str  # the "Truth Teller" of this round
    words: tuple[str, str]
    participants: list[str]  # players taking part (late joiners wait)
    notice: str | None = None  # "teller_timeout" (round restarted) or "swapped"
    level: str = "easy"  # word difficulty: easy | medium | hard
    swapped: bool = False  # the Truth Teller may swap the words once
    submissions: dict[str, str] = field(default_factory=dict)  # player -> link text
    options: dict[str, list[Option]] = field(default_factory=dict)  # player -> their own choices
    chosen: dict[str, int] = field(default_factory=dict)  # player -> score of the chosen option
    links: list[LinkEntry] = field(default_factory=list)  # shuffled, built for voting
    votes: dict[str, str] = field(default_factory=dict)  # voter -> link id
    points: dict[str, int] = field(default_factory=dict)  # player -> points this round

    def voters(self) -> list[str]:
        """Everyone taking part except the Truth Teller votes."""
        return [pid for pid in self.participants if pid != self.teller_id]

    def link_of(self, player_id: str) -> LinkEntry | None:
        return next((l for l in self.links if l.author_id == player_id), None)


@dataclass
class Room:
    code: str
    host_id: str = ""
    players: dict[str, Player] = field(default_factory=dict)
    settings: Settings = field(default_factory=Settings)
    phase: str = LOBBY
    created_at: float = field(default_factory=time.time)
    next_join_order: int = 0

    # --- game progress (reset when a new game starts) ---
    total_rounds: int = 0
    round: Round | None = None
    last_teller_order: int = -1  # join_order of the previous Truth Teller
    used_words: set[str] = field(default_factory=set)
    cancelled_in_a_row: int = 0
    phase_deadline: float | None = None  # time.time() when the timed phase ends
    phase_seconds: int = 0  # full length of the timed phase
    phase_token: int = 0  # changes every phase, so stale timers can be ignored
    paused: bool = False  # too few players online: timer frozen
    paused_remaining: float | None = None  # seconds that were left when paused
    empty_since: float | None = None  # when the last player went offline

    def ordered_players(self) -> list[Player]:
        return sorted(self.players.values(), key=lambda p: p.join_order)

    def connected_count(self) -> int:
        return sum(1 for p in self.players.values() if p.connected)

    def is_connected(self, player_id: str) -> bool:
        p = self.players.get(player_id)
        return bool(p and p.connected)

    # --- views -------------------------------------------------------------

    def _round_view(self, me: str | None) -> dict | None:
        r = self.round
        if r is None:
            return None
        view = {
            "number": r.number,
            "total": self.total_rounds,
            "tellerId": r.teller_id,
            "words": list(r.words),
            "participants": r.participants,
            "notice": r.notice,
            "level": r.level,
            "swapped": r.swapped,
            "submittedIds": list(r.submissions),
        }
        if self.phase == VOTING:
            view["links"] = [{"id": l.id, "text": l.text} for l in r.links]
            view["votedIds"] = list(r.votes)
            view["voterIds"] = r.voters()
        elif self.phase in (REVEAL, FINAL):
            view["links"] = [
                {
                    "id": l.id,
                    "text": l.text,
                    "authorId": l.author_id,
                    "authorName": l.author_name,
                    "authorColor": l.author_color,
                    "isTrue": l.is_true,
                    "score": l.score,
                    "voterIds": [v for v, lid in r.votes.items() if lid == l.id],
                }
                for l in r.links
            ]
            view["points"] = r.points
        # The viewer's own secrets.
        if me:
            mine = r.link_of(me)
            # Scores of my options stay hidden until I have chosen.
            done = me in r.submissions
            view["me"] = {
                "submission": r.submissions.get(me),
                "chose": me in r.chosen,
                "options": [
                    {"id": o.id, "text": o.text, **({"score": o.score} if done else {})}
                    for o in r.options.get(me, [])
                ],
                "linkId": mine.id if mine else None,
                "vote": r.votes.get(me),
            }
        return view

    def view_for(self, player_id: str | None) -> dict:
        ends_in = None
        if self.phase_deadline is not None:
            ends_in = max(0, int((self.phase_deadline - time.time()) * 1000))
        return {
            "code": self.code,
            "phase": self.phase,
            "hostId": self.host_id,
            "settings": self.settings.public(),
            "players": [p.public() for p in self.ordered_players()],
            "minPlayers": config.MIN_PLAYERS,
            "maxPlayers": config.MAX_PLAYERS,
            "linkMinLen": config.LINK_MIN_LEN,
            "linkMaxLen": config.LINK_MAX_LEN,
            "phaseEndsIn": ends_in,  # milliseconds left in the timed phase
            "phaseDuration": self.phase_seconds * 1000,
            "paused": self.paused,
            "round": self._round_view(player_id),
        }
