"""Check data/words/ar.json after editing it.

Run from the repository root:
    python tools/validate_words.py

Reports: duplicates (even with different hamza/spelling), words caught by the
profanity filter, unknown levels, and counts per category and level.
"""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))

from app.game.words import LEVELS  # noqa: E402
from app.moderation.filter import ContentFilter  # noqa: E402
from app.moderation.normalize import normalize_ar  # noqa: E402


def main() -> int:
    data = json.loads((ROOT / "data/words/ar.json").read_text(encoding="utf-8"))
    content_filter = ContentFilter.from_file()
    problems = []
    seen: dict[str, str] = {}
    counts: Counter = Counter()

    for category, levels in data.items():
        if category.startswith("_"):
            continue
        for level, words in levels.items():
            if level not in LEVELS:
                problems.append(f"{category}: unknown level '{level}' (use {', '.join(LEVELS)})")
                continue
            for word in words:
                key = normalize_ar(word)
                if key in seen:
                    problems.append(f"duplicate: '{word}' ({category}) and '{seen[key]}'")
                seen[key] = f"{word} ({category})"
                if content_filter.is_blocked(word):
                    problems.append(f"blocked by the profanity filter: '{word}' ({category})")
                counts[(category, level)] += 1

    categories = sorted({c for c, _ in counts})
    print(f"{'category':<14}" + "".join(f"{lv:>8}" for lv in LEVELS) + f"{'total':>8}")
    for c in categories:
        row = [counts[(c, lv)] for lv in LEVELS]
        print(f"{c:<14}" + "".join(f"{n:>8}" for n in row) + f"{sum(row):>8}")
    totals = [sum(counts[(c, lv)] for c in categories) for lv in LEVELS]
    print(f"{'TOTAL':<14}" + "".join(f"{n:>8}" for n in totals) + f"{sum(totals):>8}")

    if problems:
        print("\nProblems:")
        for p in problems:
            print("  -", p)
        return 1
    print("\nAll good ✓")
    return 0


if __name__ == "__main__":
    sys.exit(main())
