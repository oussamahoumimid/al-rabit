"""Word bank: loads the editable word file and picks two unrelated words."""

import json
import random
from pathlib import Path

from .. import config

ROOT_DIR = Path(__file__).resolve().parents[3]


class WordBank:
    def __init__(self, categories: dict[str, list[str]]):
        # Keep only real categories with at least one word.
        self.categories = {k: list(v) for k, v in categories.items() if not k.startswith("_") and v}
        if len(self.categories) < 2:
            raise ValueError("The word list needs at least two categories")

    @classmethod
    def from_file(cls, path: str | Path = config.WORDS_FILE) -> "WordBank":
        path = Path(path)
        if not path.is_absolute():
            path = ROOT_DIR / path
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def pick_pair(self, used: set[str], rng: random.Random) -> tuple[str, str]:
        """Two words from two different categories, avoiding words already used.

        If the game has used up the list, repeats are allowed again.
        """
        fresh = {c: [w for w in ws if w not in used] for c, ws in self.categories.items()}
        fresh = {c: ws for c, ws in fresh.items() if ws}
        pool = fresh if len(fresh) >= 2 else self.categories
        cat_a, cat_b = rng.sample(sorted(pool), 2)
        return rng.choice(pool[cat_a]), rng.choice(pool[cat_b])
