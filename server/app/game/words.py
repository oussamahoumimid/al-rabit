"""Word bank: loads the editable word list and picks two unrelated words.

- data/words/ar.json    the words, by category and level (easy/medium/hard)
- data/words/pairs.json optional, built by tools/build_pairs.py: ready-made
                        pairs per level, chosen with ConceptNet Numberbatch
                        (not too close, not impossible to link).

If pairs.json is missing, or a level runs out of fresh pairs, the bank
falls back to random pairs from two different categories.
"""

import json
import random
from pathlib import Path

from .. import config

ROOT_DIR = Path(__file__).resolve().parents[3]
LEVELS = ("easy", "medium", "hard")


def level_for_round(number: int, total: int, difficulty: str) -> str:
    """Which level a round uses. Progressive: ~40% easy, ~30% medium, ~30% hard.

    5 rounds -> easy, easy, medium, medium, hard
    3 rounds -> easy, medium, hard
    """
    if difficulty in LEVELS:
        return difficulty
    total = max(total, 1)
    easy = max(1, (total * 4 + 5) // 10)
    hard = max(1, total * 3 // 10)
    if number <= easy:
        return "easy"
    if number > total - hard:
        return "hard"
    return "medium"


class WordBank:
    def __init__(self, data: dict, pairs: dict | None = None):
        self.labels: dict[str, str] = data.get("_labels", {})
        self.level_of: dict[str, str] = {}
        self.category_of: dict[str, str] = {}
        for category, levels in data.items():
            if category.startswith("_"):
                continue
            for level in LEVELS:
                for word in levels.get(level, []):
                    self.level_of[word] = level
                    self.category_of[word] = category
        if len(set(self.category_of.values())) < 2:
            raise ValueError("The word list needs at least two categories")

        # Keep only pairs whose words are still in the list (the list may have
        # been edited after pairs.json was built).
        self.pairs: dict[str, list[tuple[str, str]]] = {}
        for level in LEVELS:
            valid = [
                (a, b)
                for a, b, *_ in (pairs or {}).get(level, [])
                if a in self.level_of and b in self.level_of
            ]
            self.pairs[level] = valid

    @classmethod
    def from_file(
        cls,
        path: str | Path = config.WORDS_FILE,
        pairs_path: str | Path | None = config.PAIRS_FILE,
    ) -> "WordBank":
        def resolve(p):
            p = Path(p)
            return p if p.is_absolute() else ROOT_DIR / p

        data = json.loads(resolve(path).read_text(encoding="utf-8"))
        pairs = None
        if pairs_path and resolve(pairs_path).exists():
            pairs = json.loads(resolve(pairs_path).read_text(encoding="utf-8"))
        return cls(data, pairs)

    def words_at(self, level: str) -> list[str]:
        return [w for w, lv in self.level_of.items() if lv == level]

    def pick_pair(self, level: str, used: set[str], rng: random.Random) -> tuple[str, str]:
        """Two words from different categories, at the given level, avoiding used words."""
        fresh = [p for p in self.pairs.get(level, []) if p[0] not in used and p[1] not in used]
        if fresh:
            a, b = rng.choice(fresh)
            return (a, b) if rng.random() < 0.5 else (b, a)
        return self._random_pair(level, used, rng)

    def _random_pair(self, level: str, used: set[str], rng: random.Random) -> tuple[str, str]:
        """Fallback: the first word at the level, the second at the level or easier."""
        rank = LEVELS.index(level) if level in LEVELS else 0
        for allow_used in (False, True):
            ok = lambda w: allow_used or w not in used  # noqa: E731
            first = [w for w in self.words_at(LEVELS[rank]) if ok(w)]
            if not first:
                continue
            a = rng.choice(first)
            second = [
                w
                for w, lv in self.level_of.items()
                if LEVELS.index(lv) <= rank and self.category_of[w] != self.category_of[a] and w != a and ok(w)
            ]
            if second:
                return a, rng.choice(second)
        # Last resort: any two words from different categories.
        a = rng.choice(list(self.level_of))
        b = rng.choice([w for w in self.level_of if self.category_of[w] != self.category_of[a]])
        return a, b
