import random

import pytest

from app import config
from app.game.links import LinkBank, parse_links
from app.game.models import REVEAL, VOTING, WRITING, GameError
from app.game.rooms import RoomManager
from app.moderation.filter import ContentFilter, check_link


@pytest.fixture(scope="module")
def bank():
    return LinkBank.from_dir()


def test_files_load_with_enough_pairs(bank):
    for level, pairs in bank.by_level.items():
        assert len(pairs) >= 30, level
    for p in bank.pairs:
        assert len(p.good) >= config.TELLER_OPTIONS + 1, p.key
        assert len(p.fake) >= 8, p.key
        assert max(o.score for o in p.good) == 100, p.key
        assert min(o.score for o in p.good) > max(o.score for o in p.fake), p.key


def test_every_link_passes_the_filter(bank):
    f = ContentFilter.from_file()
    for p in bank.pairs:
        for o in p.good + p.fake:
            assert config.LINK_MIN_LEN <= len(o.text) <= config.LINK_MAX_LEN, o.text
            check_link(o.text, f)  # raises if blocked / not Arabic / has digits
        assert not f.is_blocked(p.a) and not f.is_blocked(p.b)


def test_no_duplicate_pairs(bank):
    keys = [frozenset((p.a, p.b)) for p in bank.pairs]
    assert len(keys) == len(set(keys))


def test_parse_errors_name_the_line():
    with pytest.raises(ValueError, match="line 2"):
        parse_links("## أ | ب\nhello", "easy")


def test_pick_prefers_level_and_avoids_used(bank):
    rng = random.Random(1)
    used = set()
    for _ in range(30):
        p = bank.pick("easy", used, rng)
        assert p.level == "easy"
        assert p.key not in used
        used.update((p.key, p.a, p.b))
    # Easy may run out (shared words): then a neighbour level is used.
    assert bank.pick("easy", used, rng) is not None


def test_solo_options(bank):
    rng = random.Random(3)
    for p in bank.pairs:
        opts = LinkBank.solo_options(p, rng)
        assert len(opts) == config.SOLO_OPTIONS
        assert len({o.text for o in opts}) == len(opts)
        assert max(o.score for o in opts) == 100


# --- the game with ready-made links --------------------------------------------


def start(n_players):
    manager = RoomManager(rng=random.Random(5))
    room, host = manager.create_room("أسامة")
    names = ["سارة", "خالد", "ليلى", "مريم", "يوسف", "هدى", "عمر"]
    players = [host] + [manager.join_room(room.code, names[i])[1] for i in range(n_players - 1)]
    manager.start_game(room, host)
    return manager.engine, room, players


@pytest.mark.parametrize("n", [3, 5, 8])
def test_options_are_dealt_and_never_shared(n):
    engine, room, players = start(n)
    r = room.round
    assert len(r.options[r.teller_id]) == config.TELLER_OPTIONS
    texts = [o.text for opts in r.options.values() for o in opts]
    assert len(texts) == len(set(texts))  # nobody shares a link
    for pid in r.voters():
        assert 1 <= len(r.options[pid]) <= config.OTHER_OPTIONS
    if n <= 4:
        assert all(len(r.options[pid]) == config.OTHER_OPTIONS for pid in r.voters())


def test_scores_hidden_until_chosen_then_final():
    engine, room, players = start(3)
    r = room.round
    teller = next(p for p in players if p.id == r.teller_id)
    view = room.view_for(teller.id)["round"]["me"]
    assert all("score" not in o for o in view["options"])
    engine.choose_link(room, teller, view["options"][0]["id"])
    view = room.view_for(teller.id)["round"]["me"]
    assert all("score" in o for o in view["options"])
    assert view["chose"]
    with pytest.raises(GameError, match="already_chosen"):
        engine.choose_link(room, teller, view["options"][1]["id"])
    with pytest.raises(GameError, match="already_chosen"):
        engine.submit_link(room, teller, "رابط مكتوب باليد")


def test_cannot_choose_someone_elses_option():
    engine, room, players = start(3)
    r = room.round
    teller = next(p for p in players if p.id == r.teller_id)
    other = next(p for p in players if p is not teller)
    with pytest.raises(GameError, match="bad_request"):
        engine.choose_link(room, other, r.options[teller.id][0].id)


def test_full_round_with_choices_shows_scores_at_reveal():
    engine, room, players = start(3)
    r = room.round
    for p in players:
        engine.choose_link(room, p, r.options[p.id][0].id)
    assert room.phase == VOTING
    for p in players:
        if p.id == r.teller_id:
            continue
        target = next(l for l in r.links if l.author_id != p.id)
        engine.cast_vote(room, p, target.id)
    assert room.phase == REVEAL
    links = room.view_for(players[0].id)["round"]["links"]
    assert all(isinstance(l["score"], int) for l in links)


def test_typing_still_works_and_swap_redeals():
    engine, room, players = start(3)
    r = room.round
    teller = next(p for p in players if p.id == r.teller_id)
    other = next(p for p in players if p is not teller)
    engine.submit_link(room, other, "رابط كتبته بنفسي")
    old = {o.text for o in r.options[teller.id]}
    old_words = r.words
    engine.swap_words(room, teller)
    assert room.phase == WRITING
    assert r.words != old_words
    assert {o.text for o in r.options[teller.id]} != old
    assert other.id not in r.submissions


def test_most_convincing_fakes_are_dealt_first():
    engine, room, players = start(3)  # 2 other players x 3 = 6 of the 10 available
    r = room.round
    pair = next(p for p in engine.links.pairs if (p.a, p.b) == tuple(r.words))
    dealt = sorted(o.score for pid in r.voters() for o in r.options[pid])
    teller_texts = {o.text for o in r.options[r.teller_id]}
    available = sorted(
        [o.score for o in pair.fake] + [o.score for o in pair.good if o.text not in teller_texts]
    )
    assert dealt == available[-len(dealt):]
