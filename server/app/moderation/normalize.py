"""Arabic text normalization.

Two kinds of cleanup:
- `clean_display`: light cleanup of what the player typed, kept for display.
- `normalize_ar`: aggressive normalization used only for comparisons
  (duplicate detection, profanity matching). Never shown to players.
"""

import re
import unicodedata

# Harakat (fatha, damma, kasra, shadda, sukun, tanween...) and Quranic marks.
_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭ]")
_TATWEEL = "ـ"
# Invisible control / formatting characters (zero-width, bidi marks...).
_INVISIBLE = re.compile(r"[​-‏‪-‮⁦-⁩﻿]")
_SPACES = re.compile(r"\s+")

_LETTER_MAP = str.maketrans(
    {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ئ": "ي",
        "ؤ": "و",
        "ة": "ه",
    }
)


def clean_display(text: str) -> str:
    """Strip invisible characters and collapse whitespace, keep the rest."""
    from .. import config  # local import: config is tiny, avoids import cycles

    text = unicodedata.normalize("NFC", (text or "")[: config.RAW_INPUT_MAX_CHARS])
    text = _INVISIBLE.sub("", text)
    text = "".join(ch for ch in text if unicodedata.category(ch)[0] != "C" or ch == " ")
    return _SPACES.sub(" ", text).strip()


def normalize_ar(text: str) -> str:
    """Normalize Arabic text for comparison purposes."""
    text = unicodedata.normalize("NFKC", text or "")
    text = _INVISIBLE.sub("", text)
    text = _DIACRITICS.sub("", text).replace(_TATWEEL, "")
    text = text.translate(_LETTER_MAP).lower()
    return _SPACES.sub(" ", text).strip()


_NON_WORD = re.compile(r"[^\w]|_", re.UNICODE)


def compact(text: str) -> str:
    """Normalize and drop spaces/punctuation: used to spot near-duplicate links."""
    return _NON_WORD.sub("", normalize_ar(text))
