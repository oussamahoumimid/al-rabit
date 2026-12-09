"""Link bank: ready-made links for word pairs, so nobody has to type.

Files: data/links/easy.txt, medium.txt, hard.txt (the file name is the level).
Format, one pair per block:

    ## فيل | شرطي
    + 100 كلاهما ضخم ويُهاب في الشارع
    + 80  ...
    - 40  ...

    "+" = a good (true) link, "-" = a fake link that still sounds plausible.
    The number (0-100) is how close the link is to the best answer; it is
    shown to players only after they choose.

Multiplayer: the Truth Teller gets a few good links, every other player gets
their own different fake links. Solo mode: a mix of both, with scores.
"""

import random
import re
from dataclasses import dataclass, field
from pathlib import Path

from .. import config
from .words import LEVELS

ROOT_DIR = Path(__file__).resolve().parents[3]
_PAIR_RE = re.compile(r"^##\s*(.+?)\s*\|\s*(.+?)\s*$")
_LINK_RE = re.compile(r"^([+-])\s*(\d{1,3})\s+(.+?)\s*$")


@dataclass(frozen=True)
class LinkOption:
    text: str
    score: int  # 0-100: closeness to the best link


@dataclass
class LinkPair:
    a: str
    b: str
    level: str
    good: list[LinkOption] = field(default_factory=list)
    fake: list[LinkOption] = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.a}|{self.b}"


def parse_links(text: str, level: str) -> list[LinkPair]:
    """Parse one level file. Raises ValueError with the line number on bad input."""
    pairs: list[LinkPair] = []
    for n, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or (line.startswith("#") and not line.startswith("##")):
            continue
        if m := _PAIR_RE.match(line):
            pairs.append(LinkPair(m[1], m[2], level))
            continue
        m = _LINK_RE.match(line)
        if not m or not pairs:
            raise ValueError(f"{level}.txt line {n}: cannot read «{line}»")
        score = int(m[2])
        if not 0 <= score <= 100:
            raise ValueError(f"{level}.txt line {n}: score must be 0-100")
        option = LinkOption(m[3], score)
        (pairs[-1].good if m[1] == "+" else pairs[-1].fake).append(option)
    return [p for p in pairs if p.good]


class LinkBank:
    def __init__(self, pairs: list[LinkPair]):
        self.pairs = pairs
        self.by_level: dict[str, list[LinkPair]] = {lv: [p for p in pairs if p.level == lv] for lv in LEVELS}

    @classmethod
    def from_dir(cls, path: str | Path = config.LINKS_DIR) -> "LinkBank":
        folder = Path(path)
        if not folder.is_absolute():
            folder = ROOT_DIR / folder
        pairs: list[LinkPair] = []
        for level in LEVELS:
            file = folder / f"{level}.txt"
            if file.exists():
                pairs += parse_links(file.read_text(encoding="utf-8"), level)
        return cls(pairs)

    def __len__(self) -> int:
        return len(self.pairs)

    def pick(self, level: str, used: set[str], rng: random.Random) -> LinkPair | None:
        """A fresh pair at `level`; if none is left, the nearest level; else any pair."""
        rank = LEVELS.index(level) if level in LEVELS else 0
        order = sorted(LEVELS, key=lambda lv: (abs(LEVELS.index(lv) - rank), LEVELS.index(lv)))
        for lv in order:
            fresh = [p for p in self.by_level[lv] if p.key not in used and p.a not in used and p.b not in used]
            if fresh:
                return rng.choice(fresh)
        candidates = self.by_level.get(level) or self.pairs
        return rng.choice(candidates) if candidates else None

    @staticmethod
    def solo_options(pair: LinkPair, rng: random.Random, count: int = config.SOLO_OPTIONS) -> list[LinkOption]:
        """Solo round: the best link, a couple of other good ones, the rest fakes; shuffled."""
        good = sorted(pair.good, key=lambda o: -o.score)
        best, others = good[0], good[1:]
        rng.shuffle(others)
        fake = list(pair.fake)
        rng.shuffle(fake)
        n_good = min(len(others), 2)
        options = [best, *others[:n_good], *fake[: count - 1 - n_good]]
        if len(options) < count:  # not enough fakes: fill with more good links
            options += others[n_good : n_good + count - len(options)]
        rng.shuffle(options)
        return options
