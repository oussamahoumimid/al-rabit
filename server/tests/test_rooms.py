import random

import pytest

from app import config
from app.game.models import GameError
from app.game.rooms import RoomManager


@pytest.fixture
def manager():
    return RoomManager(rng=random.Random(42))


def err(code):
    return pytest.raises(GameError, match=code)


def test_create_room_makes_creator_host(manager):
    room, player = manager.create_room("  أسامة  ")
    assert player.name == "أسامة"
    assert room.host_id == player.id
    assert len(room.code) == config.ROOM_CODE_DIGITS and room.code.isdigit()


@pytest.mark.parametrize(
    "name, code",
    [("", "name_too_short"), ("ا", "name_too_short"), ("ا" * 16, "name_too_long"), ("123", "name_invalid"), (None, "name_too_short")],
)
def test_bad_names_rejected(manager, name, code):
    with err(code):
        manager.create_room(name)


def test_join_and_duplicate_name_after_normalization(manager):
    room, _ = manager.create_room("أحمد")
    with err("name_taken"):
        manager.join_room(room.code, "احمد")  # same name without hamza
    _, p2 = manager.join_room(room.code, "سارة")
    assert p2.color != room.players[room.host_id].color


def test_room_not_found(manager):
    with err("room_not_found"):
        manager.join_room("0000", "سارة")


def test_room_full(manager):
    room, _ = manager.create_room("لاعب0")
    for i in range(1, config.MAX_PLAYERS):
        manager.join_room(room.code, f"لاعب{i}")
    with err("room_full"):
        manager.join_room(room.code, "متأخر")


def test_resume_requires_correct_token(manager):
    room, p = manager.create_room("أسامة")
    assert manager.resume(room.code, p.id, p.token)[1] is p
    with err("session_expired"):
        manager.resume(room.code, p.id, "wrong")


def test_host_transfer_prefers_connected_player(manager):
    room, host = manager.create_room("أ أ")
    _, p2 = manager.join_room(room.code, "ب ب")
    _, p3 = manager.join_room(room.code, "ج ج")
    p2.connected = False
    manager.remove_player(room, host.id)
    assert room.host_id == p3.id


def test_empty_room_is_deleted(manager):
    room, host = manager.create_room("أسامة")
    assert manager.remove_player(room, host.id) is None
    assert room.code not in manager.rooms


def test_settings_host_only_and_clamped(manager):
    room, host = manager.create_room("أسامة")
    _, p2 = manager.join_room(room.code, "سارة")
    with err("not_host"):
        manager.update_settings(room, p2, {"rounds": 7})
    manager.update_settings(room, host, {"rounds": 99, "speed": "fast", "roundPerPlayer": True})
    assert room.settings.rounds == config.ROUNDS_MAX
    assert room.settings.speed == "fast"
    assert room.settings.round_per_player is True
    with err("bad_request"):
        manager.update_settings(room, host, {"speed": "turbo"})


def test_start_needs_min_connected_players(manager):
    room, host = manager.create_room("أسامة")
    _, p2 = manager.join_room(room.code, "سارة")
    with err("not_enough_players"):
        manager.start_game(room, host)
    _, p3 = manager.join_room(room.code, "خالد")
    p3.connected = False
    with err("not_enough_players"):
        manager.start_game(room, host)
    p3.connected = True
    manager.start_game(room, host)
    assert room.phase == "writing"
    # Late joiners may enter, but only play from the next round.
    _, late = manager.join_room(room.code, "متأخر")
    assert late.id not in room.round.participants


def test_rounds_delta_applies_each_tap(manager):
    room, host = manager.create_room("أسامة")
    manager.update_settings(room, host, {"roundsDelta": -1})
    manager.update_settings(room, host, {"roundsDelta": -1})
    assert room.settings.rounds == config.ROUNDS_DEFAULT - 2
    with pytest.raises(GameError):
        manager.update_settings(room, host, {"roundsDelta": 5})


def test_blocked_names(manager):
    with err("name_blocked"):
        manager.create_room("قحبة")
    room, _ = manager.create_room("خولة")  # innocent name that contains a blocked word
    assert room
