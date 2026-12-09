import random

import pytest

from app import config
from app.game.models import FINAL, LOBBY, REVEAL, VOTING, WRITING, GameError
from app.game.rooms import RoomManager


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def game():
    """A started game with 4 players: host + 3 others."""
    manager = RoomManager(rng=random.Random(7))
    manager.engine.clock = FakeClock()
    room, host = manager.create_room("أسامة")
    others = [manager.join_room(room.code, n)[1] for n in ("سارة", "خالد", "ليلى")]
    manager.start_game(room, host)
    return manager, room, [host, *others]


def err(code):
    return pytest.raises(GameError, match=code)


def roles(room, players):
    teller = next(p for p in players if p.id == room.round.teller_id)
    fakers = [p for p in players if p is not teller]
    return teller, fakers


def write_all(engine, room, players, skip=()):
    teller, fakers = roles(room, players)
    engine.submit_link(room, teller, "كلاهما يعمل بصمت طوال اليوم")
    for i, f in enumerate(fakers):
        if f not in skip:
            engine.submit_link(room, f, f"رابط مزيف رقم {i} مقنع جداً")


def link_by(room, player):
    return room.round.link_of(player.id)


def test_first_round_setup(game):
    _, room, players = game
    r = room.round
    assert room.phase == WRITING
    assert r.number == 1 and room.total_rounds == config.ROUNDS_DEFAULT
    assert r.teller_id == players[0].id  # first to join tells the truth first
    assert len(r.words) == 2 and r.words[0] != r.words[1]
    assert room.phase_deadline == 1000.0 + config.SPEEDS["normal"]["write"]


def test_link_validation(game):
    manager, room, players = game
    engine = manager.engine
    teller, fakers = roles(room, players)
    with err("link_too_short"):
        engine.submit_link(room, teller, "  قصير ")
    with err("link_too_long"):
        engine.submit_link(room, teller, "ا" * (config.LINK_MAX_LEN + 1))
    engine.submit_link(room, teller, "النملة تقرأ الكتب ليلاً")
    with err("link_duplicate"):
        engine.submit_link(room, fakers[0], "النمله  تقرأ الكتب، ليلا!")  # same after normalization


def test_everyone_submits_moves_to_voting(game):
    manager, room, players = game
    write_all(manager.engine, room, players)
    assert room.phase == VOTING
    assert len(room.round.links) == 4
    assert sum(l.is_true for l in room.round.links) == 1


def test_voting_rules(game):
    manager, room, players = game
    engine = manager.engine
    write_all(engine, room, players)
    teller, fakers = roles(room, players)
    with err("cannot_vote"):
        engine.cast_vote(room, teller, link_by(room, fakers[0]).id)
    with err("own_link"):
        engine.cast_vote(room, fakers[0], link_by(room, fakers[0]).id)
    engine.cast_vote(room, fakers[0], link_by(room, fakers[1]).id)
    with err("already_voted"):
        engine.cast_vote(room, fakers[0], link_by(room, teller).id)


def test_scoring(game):
    manager, room, players = game
    engine = manager.engine
    write_all(engine, room, players)
    teller, (a, b, c) = roles(room, players)
    true_id = link_by(room, teller).id
    engine.cast_vote(room, a, true_id)  # a finds the truth: +1
    engine.cast_vote(room, b, link_by(room, a).id)  # b fooled by a: a +1
    engine.cast_vote(room, c, link_by(room, a).id)  # c fooled by a: a +1
    assert room.phase == REVEAL
    pts = room.round.points
    assert pts[a.id] == 3  # 1 correct + 2 fooled
    assert pts[b.id] == 0 and pts[c.id] == 0
    assert pts[teller.id] == 2  # found by some, not all
    assert a.score == 3 and teller.score == 2


def test_teller_no_bonus_when_everyone_finds_it(game):
    manager, room, players = game
    engine = manager.engine
    write_all(engine, room, players)
    teller, fakers = roles(room, players)
    for f in fakers:
        engine.cast_vote(room, f, link_by(room, teller).id)
    assert room.round.points[teller.id] == 0
    assert all(room.round.points[f.id] == 1 for f in fakers)


def test_timeout_without_true_link_restarts_round_with_next_teller(game):
    manager, room, players = game
    engine = manager.engine
    first_teller = room.round.teller_id
    engine.phase_timeout(room)
    assert room.phase == WRITING
    assert room.round.number == 1
    assert room.round.notice == "teller_timeout"
    assert room.round.teller_id == players[1].id != first_teller


def test_timeout_with_missing_fakes_still_votes(game):
    manager, room, players = game
    engine = manager.engine
    teller, fakers = roles(room, players)
    write_all(engine, room, players, skip=fakers[1:])
    assert room.phase == WRITING  # still waiting for two fakers
    engine.phase_timeout(room)
    assert room.phase == VOTING and len(room.round.links) == 2


def test_no_fake_links_skips_voting(game):
    manager, room, players = game
    engine = manager.engine
    teller, _ = roles(room, players)
    engine.submit_link(room, teller, "رابط حقيقي ولا أحد غيره")
    engine.phase_timeout(room)
    assert room.phase == REVEAL


def test_rounds_rotate_and_finish(game):
    manager, room, players = game
    engine = manager.engine
    host = players[0]
    tellers = []
    for n in range(1, room.total_rounds + 1):
        assert room.round.number == n
        tellers.append(room.round.teller_id)
        write_all(engine, room, players)
        engine.phase_timeout(room)  # voting time out with no votes
        assert room.phase == REVEAL
        with err("not_host"):
            engine.next_round(room, players[1])
        engine.next_round(room, host)
    assert room.phase == FINAL
    # 5 rounds, 4 players: everyone tells the truth, then it wraps around.
    assert tellers[:4] == [p.id for p in players] and tellers[4] == players[0].id
    engine.play_again(room, host)
    assert room.phase == LOBBY and all(p.score == 0 for p in players)


def test_disconnected_faker_does_not_block_but_teller_does(game):
    manager, room, players = game
    engine = manager.engine
    teller, fakers = roles(room, players)
    fakers[2].connected = False
    write_all(engine, room, players, skip=[fakers[2]])
    assert room.phase == VOTING  # did not wait for the offline faker
    # In voting, offline voters are not waited for either.
    engine.cast_vote(room, fakers[0], link_by(room, teller).id)
    engine.cast_vote(room, fakers[1], link_by(room, teller).id)
    assert room.phase == REVEAL


def test_teller_leaving_restarts_round(game):
    manager, room, players = game
    teller, _ = roles(room, players)
    manager.remove_player(room, teller.id)
    assert room.phase == WRITING and room.round.notice == "teller_timeout"
    assert room.round.teller_id != teller.id


def test_views_hide_secrets(game):
    manager, room, players = game
    engine = manager.engine
    teller, fakers = roles(room, players)
    engine.submit_link(room, teller, "سر لا يعرفه أحد أبداً")
    v = room.view_for(fakers[0].id)
    assert "سر" not in str(v)  # nobody else sees the text while writing
    assert room.view_for(teller.id)["round"]["me"]["submission"] == "سر لا يعرفه أحد أبداً"
    write_all(engine, room, players)
    v = room.view_for(fakers[0].id)["round"]
    assert all(set(l) == {"id", "text"} for l in v["links"])  # no authors while voting


def test_round_per_player(game):
    manager, room, players = game
    room.phase = LOBBY
    manager.update_settings(room, players[0], {"roundPerPlayer": True})
    manager.start_game(room, players[0])
    assert room.total_rounds == len(players)


def test_pause_freezes_timer_and_resumes(game):
    manager, room, players = game
    engine = manager.engine
    clock = engine.clock
    teller, fakers = roles(room, players)
    clock.now += 20  # 70 of 90 seconds left
    fakers[0].connected = fakers[1].connected = False
    engine.update_pause(room)
    assert room.paused and room.phase_deadline is None
    with err("game_paused"):
        engine.submit_link(room, teller, "رابط أثناء التوقف المؤقت")
    clock.now += 500  # a long pause does not eat the timer
    fakers[0].connected = True
    engine.update_pause(room)
    assert not room.paused
    assert room.phase_deadline == pytest.approx(clock.now + 70)


def test_resume_gives_at_least_ten_seconds(game):
    manager, room, players = game
    engine = manager.engine
    engine.clock.now += 88  # 2 seconds left
    players[1].connected = players[2].connected = False
    engine.update_pause(room)
    players[1].connected = True
    engine.update_pause(room)
    assert room.phase_deadline == pytest.approx(engine.clock.now + 10)


def test_host_can_end_game_early(game):
    manager, room, players = game
    with err("not_host"):
        manager.engine.end_game(room, players[1])
    manager.engine.end_game(room, players[0])
    assert room.phase == FINAL


def test_blocked_link_rejected(game):
    manager, room, players = game
    teller, _ = roles(room, players)
    with err("link_blocked"):
        manager.engine.submit_link(room, teller, "كلاهما شرموطة")
    with err("link_has_url"):
        manager.engine.submit_link(room, teller, "شاهد www.test.com")


def test_rounds_follow_progressive_levels(game):
    manager, room, players = game
    engine = manager.engine
    levels = []
    for n in range(1, room.total_rounds + 1):
        levels.append(room.round.level)
        write_all(engine, room, players)
        engine.phase_timeout(room)
        engine.next_round(room, players[0])
    assert levels == ["easy", "easy", "medium", "medium", "hard"]


def test_swap_words_once(game):
    manager, room, players = game
    engine = manager.engine
    teller, fakers = roles(room, players)
    old = room.round.words
    engine.submit_link(room, fakers[0], "رابط كتبته قبل التبديل")
    engine.clock.now += 50
    with err("not_teller"):
        engine.swap_words(room, fakers[0])
    engine.swap_words(room, teller)
    r = room.round
    assert r.words != old and not set(r.words) & set(old)
    assert r.level == "easy" and r.swapped and r.notice == "swapped"
    assert r.submissions == {}  # old links are cleared
    assert room.phase_deadline == engine.clock.now + config.SPEEDS["normal"]["write"]  # timer restarted
    with err("already_swapped"):
        engine.swap_words(room, teller)


def test_difficulty_setting(game):
    manager, room, players = game
    room.phase = LOBBY
    with err("bad_request"):
        manager.update_settings(room, players[0], {"difficulty": "insane"})
    manager.update_settings(room, players[0], {"difficulty": "hard"})
    manager.start_game(room, players[0])
    assert room.round.level == "hard"
