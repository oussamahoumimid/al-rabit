"""Content checks for names and links.

- `ContentFilter.is_blocked(text)`: profanity, robust to common tricks
  (diacritics, stretched letters, repeated letters, letters split by spaces
  or dots, attached prefixes like و/ب/ال).
- `check_link(text)`: raises GameError for URLs, phone numbers, e-mails,
  links that are not mostly Arabic, or blocked words.

The word list lives in data/moderation/blocklist_ar.txt (see its header).
"""

import re
from pathlib import Path

from .. import config
from ..game.models import GameError
from .normalize import normalize_ar

ROOT_DIR = Path(__file__).resolve().parents[3]

# Prefixes that can stick to an Arabic word: و ف ب ل ال (and combinations).
# (Normalized forms: "لل" as in "للكلب" collapses to "ل" after squashing.)
# "ك" is left out on purpose: stripping it turned "كسكس" (couscous) into a blocked word.
_PREFIXES = ["و", "ف", "ب", "ل", "ال", "وال", "فال", "بال", "وب", "ول", "فب", "فل", "وبال", "ولل"]
_ARABIC_LETTER = re.compile(r"[ء-يٮ-ۓۺ-ۿ]")
_LETTER_RUNS = re.compile(r"(.)\1+")
_NON_LETTER = re.compile(r"[^\w]|[\d_]")

_URL = re.compile(r"https?://|www\.|\b[\w-]+\.(?:com|net|org|io|me|ly|gg|xyz|info|app)\b|دوت ?كوم", re.I)
_EMAIL = re.compile(r"\S+@\S+\.\S+")
# 7+ digits, possibly separated by spaces/dashes: a phone number (Latin or Arabic-Indic digits).
_PHONE = re.compile(r"(?:[\d٠-٩۰-۹][\s\-.]*){7,}")


def _squash(text: str) -> str:
    """Normalize and collapse repeated letters: 'كلللب' -> 'كلب'."""
    return _LETTER_RUNS.sub(r"\1", normalize_ar(text))


def _compact(text: str) -> str:
    """Letters only, no spaces: catches 'ق ح ب ة' or 'ق.ح.ب.ة'."""
    return _LETTER_RUNS.sub(r"\1", _NON_LETTER.sub("", normalize_ar(text)))


def _word_variants(word: str) -> set[str]:
    """A word plus its forms with a leading prefix removed (والكلب -> كلب)."""
    variants = {word}
    for prefix in _PREFIXES:
        if word.startswith(prefix) and len(word) - len(prefix) >= 2:
            variants.add(word[len(prefix) :])
    return variants


class ContentFilter:
    def __init__(self, lines: list[str]):
        self.words: set[str] = set()  # whole-word matches
        self.phrases: list[str] = []  # multi-word matches on the squashed text
        self.anywhere: list[str] = []  # substring matches on the compact text
        for raw in lines:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.endswith("*"):
                term = _compact(line[:-1])
                if term:
                    self.anywhere.append(term)
            elif " " in line.strip():
                self.phrases.append(_squash(line))
            else:
                self.words.add(_squash(line))

    @classmethod
    def from_file(cls, path: str | Path = config.BLOCKLIST_FILE) -> "ContentFilter":
        path = Path(path)
        if not path.is_absolute():
            path = ROOT_DIR / path
        return cls(path.read_text(encoding="utf-8").splitlines())

    def is_blocked(self, text: str) -> bool:
        squashed = _squash(text)
        tokens = re.findall(r"\w+", squashed)
        for token in tokens:
            if _word_variants(token) & self.words:
                return True
        spaced = f" {' '.join(tokens)} "
        if any(f" {p} " in spaced for p in self.phrases):
            return True
        compact = _compact(text)
        return any(term in compact for term in self.anywhere)


def arabic_ratio(text: str) -> float:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for ch in letters if _ARABIC_LETTER.match(ch)) / len(letters)


def check_link(text: str, content_filter: ContentFilter) -> None:
    """Raise GameError if a (cleaned) link breaks a content rule."""
    if _URL.search(text) or _EMAIL.search(text):
        raise GameError("link_has_url")
    if _PHONE.search(text):
        raise GameError("link_has_number")
    if arabic_ratio(text) < config.LINK_MIN_ARABIC_RATIO:
        raise GameError("link_not_arabic")
    if content_filter.is_blocked(text):
        raise GameError("link_blocked")
