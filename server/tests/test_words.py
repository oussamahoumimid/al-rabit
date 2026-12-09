import random

import pytest

from app.game.words import LEVELS, WordBank, level_for_round


@pytest.mark.parametrize(
    "total, expected",
    [
        (3, ["easy", "medium", "hard"]),
        (5, ["easy", "easy", "medium", "medium", "hard"]),
        (10, ["easy"] * 4 + ["medium"] * 3 + ["hard"] * 3),
    ],
)
def test_progressive_schedule(total, expected):
    assert [level_for_round(n, total, "progressive") for n in range(1, total + 1)] == expected


def test_fixed_difficulty():
    assert {level_for_round(n, 5, "easy") for n in range(1, 6)} == {"easy"}
    assert {level_for_round(n, 5, "hard") for n in range(1, 6)} == {"hard"}


def test_real_word_list_loads():
    bank = WordBank.from_file(pairs_path=None)
    for level in LEVELS:
        assert len(bank.words_at(level)) >= 40


@pytest.fixture
def bank():
    return WordBank.from_file(pairs_path=None)


@pytest.mark.parametrize("level", LEVELS)
def test_random_pairs_respect_level_and_categories(bank, level):
    rng = random.Random(1)
    for _ in range(200):
        a, b = bank.pick_pair(level, set(), rng)
        assert bank.category_of[a] != bank.category_of[b]
        assert bank.level_of[a] == level  # the first word sets the level
        assert LEVELS.index(bank.level_of[b]) <= LEVELS.index(level)


def test_easy_pairs_use_only_easy_words(bank):
    rng = random.Random(2)
    for _ in range(200):
        a, b = bank.pick_pair("easy", set(), rng)
        assert bank.level_of[a] == bank.level_of[b] == "easy"


def test_ready_made_pairs_preferred_and_stale_ones_ignored():
    data = {"animals": {"easy": ["قطة"]}, "food": {"easy": ["تفاحة", "خبز"]}}
    pairs = {"easy": [["قطة", "تفاحة", 0.2], ["قطة", "كلمة_محذوفة", 0.1]]}
    bank = WordBank(data, pairs)
    assert bank.pairs["easy"] == [("قطة", "تفاحة")]
    assert set(bank.pick_pair("easy", set(), random.Random(0))) == {"قطة", "تفاحة"}
    # Once those words are used, it falls back to random pairs.
    assert set(bank.pick_pair("easy", {"تفاحة"}, random.Random(0))) == {"قطة", "خبز"}


def test_no_repeats_within_a_game(bank):
    rng, used = random.Random(3), set()
    for _ in range(30):
        pair = bank.pick_pair("easy", used, rng)
        assert not (set(pair) & used)
        used.update(pair)
