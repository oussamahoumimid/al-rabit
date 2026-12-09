"""The round engine: the game's state machine.

    lobby -> writing -> voting -> reveal -> writing (next round) ... -> final

Pure logic, no networking: every function changes the Room in place.
The socket layer calls these, then broadcasts and (re)arms the phase timer
using `room.phase_deadline`.
"""

import random
import secrets
import time

from .. import config
from ..moderation.filter import ContentFilter, check_link
from ..moderation.normalize import clean_display, compact
from .links import LinkBank, LinkPair
from .models import FINAL, LOBBY, REVEAL, VOTING, WRITING, GameError, LinkEntry, Option, Player, Room, Round
from .words import WordBank, level_for_round


class GameEngine:
    def __init__(
        self,
        words: WordBank,
        rng: random.Random | None = None,
        clock=time.time,
        content_filter: ContentFilter | None = None,
        links: LinkBank | None = None,
    ):
        self.words = words
        self.links = links or LinkBank([])
        self.filter = content_filter or ContentFilter([])
        self.rng = rng or random.SystemRandom()
        self.clock = clock

    # --- helpers -------------------------------------------------------------

    def _set_phase(self, room: Room, phase: str, seconds: int | None = None) -> None:
        room.paused = False
        room.paused_remaining = None
        room.phase = phase
        room.phase_token += 1
        room.phase_deadline = self.clock() + seconds if seconds else None
        room.phase_seconds = seconds or 0

    def _speed(self, room: Room) -> dict:
        return config.SPEEDS[room.settings.speed]

    def _next_teller(self, room: Room) -> Player | None:
        """Next connected player after the previous Truth Teller, in join order."""
        ordered = [p for p in room.ordered_players() if p.connected]
        if not ordered:
            return None
        after = [p for p in ordered if p.join_order > room.last_teller_order]
        return (after or ordered)[0]

    def _pick_words(self, room: Room, level: str) -> tuple[tuple[str, str], LinkPair | None]:
        """A ready-made pair (with links to choose from) if any, else two random words."""
        pair = self.links.pick(level, room.used_words, self.rng)
        if pair is not None:
            room.used_words.update((pair.key, pair.a, pair.b))
            return (pair.a, pair.b), pair
        words = self.words.pick_pair(level, room.used_words, self.rng)
        room.used_words.update(words)
        return words, None

    def _deal(self, r: Round, pair: LinkPair | None) -> None:
        """Give the Truth Teller good links, and every other player different fake links."""
        r.options = {}
        r.chosen = {}
        if pair is None:
            return
        new = lambda o: Option(id=secrets.token_hex(4), text=o.text, score=o.score)  # noqa: E731
        good = list(pair.good)
        fake = list(pair.fake)
        self.rng.shuffle(good)
        self.rng.shuffle(fake)
        r.options[r.teller_id] = [new(o) for o in good[: config.TELLER_OPTIONS]]
        # The most convincing fakes are dealt first (pop() takes from the end):
        # unused good links, then fakes by score. Shuffled first, so equal
        # scores come out in a random order.
        pool = sorted(fake, key=lambda o: o.score) + good[config.TELLER_OPTIONS :]
        others = r.voters()
        for pid in others:
            r.options[pid] = []
        # Deal one at a time, round-robin, so everyone gets a fair share.
        while pool and others:
            for pid in others:
                if pool and len(r.options[pid]) < config.OTHER_OPTIONS:
                    r.options[pid].append(new(pool.pop()))
            if all(len(r.options[pid]) >= config.OTHER_OPTIONS for pid in others):
                break

    # --- game lifecycle -------------------------------------------------------

    def start_game(self, room: Room) -> None:
        for p in room.players.values():
            p.score = 0
        connected = room.connected_count()
        room.total_rounds = connected if room.settings.round_per_player else room.settings.rounds
        room.round = None
        room.last_teller_order = -1
        room.used_words = set()
        room.cancelled_in_a_row = 0
        self._start_round(room, number=1)

    def _start_round(self, room: Room, number: int, notice: str | None = None) -> None:
        teller = self._next_teller(room)
        if teller is None:  # nobody left online
            self._finish(room)
            return
        room.last_teller_order = teller.join_order
        level = level_for_round(number, room.total_rounds, room.settings.difficulty)
        words, pair = self._pick_words(room, level)
        participants = [p.id for p in room.ordered_players() if p.connected]
        room.round = Round(
            number=number,
            teller_id=teller.id,
            words=words,
            participants=participants,
            notice=notice,
            level=level,
        )
        self._deal(room.round, pair)
        self._set_phase(room, WRITING, self._speed(room)["write"])

    def _finish(self, room: Room) -> None:
        self._set_phase(room, FINAL)

    def end_game(self, room: Room, player: Player) -> None:
        """Host only: stop early (e.g. while waiting for players) and show results."""
        if room.host_id != player.id:
            raise GameError("not_host")
        if room.phase not in (WRITING, VOTING, REVEAL):
            raise GameError("wrong_phase")
        self._finish(room)

    # --- pause when too few players are online ----------------------------------

    def update_pause(self, room: Room) -> None:
        """Pause the timed game while fewer than MIN_PLAYERS are connected.

        The remaining time is frozen and given back when players return.
        """
        in_game = room.phase in (WRITING, VOTING, REVEAL)
        should_pause = in_game and room.connected_count() < config.MIN_PLAYERS
        if should_pause and not room.paused:
            room.paused = True
            if room.phase_deadline is not None:
                room.paused_remaining = max(1.0, room.phase_deadline - self.clock())
                room.phase_deadline = None
                room.phase_token += 1
        elif not should_pause and room.paused:
            room.paused = False
            if room.paused_remaining is not None:
                # Give at least 10 seconds back so players can get their bearings.
                room.phase_deadline = self.clock() + max(10.0, room.paused_remaining)
                room.paused_remaining = None
                room.phase_token += 1
            self.check_progress(room)

    def _require_running(self, room: Room) -> None:
        if room.paused:
            raise GameError("game_paused")

    def play_again(self, room: Room, player: Player) -> None:
        """Host only, from the final screen: back to the lobby with fresh scores."""
        if room.host_id != player.id:
            raise GameError("not_host")
        if room.phase != FINAL:
            raise GameError("bad_request")
        for p in room.players.values():
            p.score = 0
        room.round = None
        self._set_phase(room, LOBBY)

    # --- writing ---------------------------------------------------------------

    def swap_words(self, room: Room, player: Player) -> None:
        """Truth Teller only, once per round: new words of the same level, timer restarts."""
        r = room.round
        if room.phase != WRITING or r is None:
            raise GameError("wrong_phase")
        if player.id != r.teller_id:
            raise GameError("not_teller")
        if r.swapped:
            raise GameError("already_swapped")
        self._require_running(room)
        words, pair = self._pick_words(room, r.level)
        r.words = words
        r.swapped = True
        r.notice = "swapped"
        r.submissions.clear()  # links for the old words no longer fit
        self._deal(r, pair)
        self._set_phase(room, WRITING, self._speed(room)["write"])

    def submit_link(self, room: Room, player: Player, raw_text: object) -> None:
        r = room.round
        if room.phase != WRITING or r is None:
            raise GameError("wrong_phase")
        if player.id not in r.participants:
            raise GameError("not_in_round")
        self._require_running(room)
        if player.id in r.chosen:
            raise GameError("already_chosen")
        text = clean_display(raw_text if isinstance(raw_text, str) else "")
        if len(text) < config.LINK_MIN_LEN:
            raise GameError("link_too_short")
        if len(text) > config.LINK_MAX_LEN:
            raise GameError("link_too_long")
        check_link(text, self.filter)
        key = compact(text)
        if any(compact(t) == key for pid, t in r.submissions.items() if pid != player.id):
            raise GameError("link_duplicate")
        r.submissions[player.id] = text  # resubmitting replaces the previous text
        self.check_progress(room)

    def choose_link(self, room: Room, player: Player, option_id: object) -> None:
        """Pick one of my ready-made links. Final: the scores are shown right after."""
        r = room.round
        if room.phase != WRITING or r is None:
            raise GameError("wrong_phase")
        if player.id not in r.participants:
            raise GameError("not_in_round")
        self._require_running(room)
        if player.id in r.submissions:
            raise GameError("already_chosen")
        option = next((o for o in r.options.get(player.id, []) if o.id == option_id), None)
        if option is None:
            raise GameError("bad_request")
        r.submissions[player.id] = option.text
        r.chosen[player.id] = option.score
        self.check_progress(room)

    def _end_writing(self, room: Room) -> None:
        r = room.round
        if r.teller_id not in r.submissions:
            # No true link: replay this round with the next Truth Teller.
            room.cancelled_in_a_row += 1
            if room.cancelled_in_a_row > max(len(room.players), 1):
                self._finish(room)  # everyone is idle: stop instead of looping forever
                return
            self._start_round(room, number=r.number, notice="teller_timeout")
            return
        room.cancelled_in_a_row = 0
        links = []
        for pid, text in r.submissions.items():
            p = room.players.get(pid)
            links.append(
                LinkEntry(
                    id=secrets.token_hex(4),
                    author_id=pid,
                    author_name=p.name if p else "؟",
                    author_color=p.color if p else "#999999",
                    text=text,
                    is_true=pid == r.teller_id,
                    score=r.chosen.get(pid),
                )
            )
        self.rng.shuffle(links)
        r.links = links
        if len(links) < 2:
            # Nobody wrote a fake link: nothing to vote on, go straight to the reveal.
            self._reveal(room)
        else:
            self._set_phase(room, VOTING, self._speed(room)["vote"])
            self.check_progress(room)

    # --- voting ------------------------------------------------------------------

    def cast_vote(self, room: Room, player: Player, link_id: object) -> None:
        r = room.round
        if room.phase != VOTING or r is None:
            raise GameError("wrong_phase")
        if player.id not in r.voters():
            raise GameError("cannot_vote")
        self._require_running(room)
        if player.id in r.votes:
            raise GameError("already_voted")
        link = next((l for l in r.links if l.id == link_id), None)
        if link is None:
            raise GameError("bad_request")
        if link.author_id == player.id:
            raise GameError("own_link")
        r.votes[player.id] = link.id
        self.check_progress(room)

    # --- reveal & scoring ----------------------------------------------------------

    def _reveal(self, room: Room) -> None:
        r = room.round
        points: dict[str, int] = {pid: 0 for pid in r.participants}
        by_id = {l.id: l for l in r.links}
        correct = 0
        for voter, link_id in r.votes.items():
            link = by_id[link_id]
            if link.is_true:
                points[voter] = points.get(voter, 0) + 1  # found the truth
                correct += 1
            else:
                points[link.author_id] = points.get(link.author_id, 0) + 1  # fooled someone
        # Truth Teller: +2 if at least one, but not every, voter found the true link.
        if 0 < correct < len(r.votes):
            points[r.teller_id] = points.get(r.teller_id, 0) + 2
        r.points = points
        for pid, pts in points.items():
            if pid in room.players:
                room.players[pid].score += pts
        self._set_phase(room, REVEAL)

    def next_round(self, room: Room, player: Player) -> None:
        """Host only, from the reveal screen."""
        if room.host_id != player.id:
            raise GameError("not_host")
        if room.phase != REVEAL:
            raise GameError("wrong_phase")
        self._require_running(room)
        if room.round.number >= room.total_rounds:
            self._finish(room)
        else:
            self._start_round(room, number=room.round.number + 1)

    # --- timers & progress -----------------------------------------------------------

    def check_progress(self, room: Room) -> None:
        """Move on early when every connected player has done their part."""
        r = room.round
        if r is None or room.paused:
            return
        if room.phase == WRITING:
            # Always wait for the Truth Teller (a quick page refresh must not
            # cancel the round); for the others, only wait for connected players.
            waiting = [
                pid
                for pid in r.participants
                if pid not in r.submissions and (room.is_connected(pid) or pid == r.teller_id)
            ]
            if not waiting:
                self._end_writing(room)
        elif room.phase == VOTING:
            waiting = [pid for pid in r.voters() if room.is_connected(pid) and pid not in r.votes]
            if not waiting:
                self._reveal(room)

    def phase_timeout(self, room: Room) -> None:
        """Called by the timer when the phase deadline passes."""
        if room.phase == WRITING:
            self._end_writing(room)
        elif room.phase == VOTING:
            self._reveal(room)

    def on_player_removed(self, room: Room, player_id: str) -> None:
        """A player left for good during a game."""
        r = room.round
        if r is None or room.phase not in (WRITING, VOTING):
            return
        if room.phase == WRITING and player_id == r.teller_id:
            r.submissions.pop(player_id, None)
            self._end_writing(room)  # no true link -> the round restarts
            return
        self.check_progress(room)
