"""Build data/words/pairs.json: word pairs per difficulty level.

Uses ConceptNet Numberbatch word vectors (multilingual, CC BY-SA 4.0) to
measure how close two words are (cosine similarity), then:
  - drops pairs that are TOO close (the link would be obvious: قطة / فأر),
  - easy   = two easy words that are a bit related (easier to link),
  - medium = medium words, or easy words that are further apart,
  - hard   = a hard word, or very distant words.

Usage (from the repository root):
    python tools/build_pairs.py --vectors numberbatch-ar.txt

Getting the vectors (3.2 GB download, only the Arabic part is kept, ~300 MB):
    python tools/build_pairs.py --download numberbatch-ar.txt

Only the standard library and numpy are needed:  pip install numpy
"""

import argparse
import gzip
import itertools
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))

from app.game.words import LEVELS  # noqa: E402
from app.moderation.normalize import normalize_ar  # noqa: E402

NUMBERBATCH_URL = "https://conceptnet.s3.amazonaws.com/downloads/2019/numberbatch/numberbatch-19.08.txt.gz"
TOO_CLOSE = 0.33  # pairs above this similarity are skipped (link too obvious)


def download(target: Path) -> None:
    print(f"Streaming {NUMBERBATCH_URL}\n(keeping only Arabic lines, this takes a while)...")
    kept = 0
    with urllib.request.urlopen(NUMBERBATCH_URL) as resp, gzip.open(resp, "rt", encoding="utf-8") as src:
        with target.open("w", encoding="utf-8") as out:
            for line in src:
                if line.startswith("/c/ar/"):
                    out.write(line)
                    kept += 1
    print(f"Saved {kept} Arabic vectors to {target}")


def load_vectors(path: Path) -> dict[str, np.ndarray]:
    """normalized term -> unit vector"""
    vectors: dict[str, np.ndarray] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            key, *values = line.rstrip().split(" ")
            term = normalize_ar(key.removeprefix("/c/ar/").replace("_", " "))
            if term in vectors or len(values) < 10:
                continue
            v = np.asarray(values, dtype=np.float32)
            n = np.linalg.norm(v)
            if n:
                vectors[term] = v / n
    return vectors


def strip_al(word: str) -> str:
    return word[2:] if word.startswith("ال") and len(word) > 3 else word


def word_vector(word: str, vectors: dict[str, np.ndarray]) -> np.ndarray | None:
    w = normalize_ar(word)
    for candidate in (w, strip_al(w), "ال" + w):
        if candidate in vectors:
            return vectors[candidate]
    # Multi-word terms ("طبيب أسنان"): average of the parts that are known.
    parts = [vectors.get(p) if p in vectors else vectors.get(strip_al(p)) for p in w.split(" ")]
    parts = [p for p in parts if p is not None]
    if len(parts) >= 1 and " " in w:
        v = np.mean(parts, axis=0)
        return v / np.linalg.norm(v)
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vectors", type=Path, help="Arabic Numberbatch file (lines starting with /c/ar/)")
    ap.add_argument("--download", type=Path, metavar="FILE", help="download the Arabic vectors to FILE first")
    ap.add_argument("--out", type=Path, default=ROOT / "data/words/pairs.json")
    args = ap.parse_args()

    if args.download:
        download(args.download)
        args.vectors = args.vectors or args.download
    if not args.vectors:
        ap.error("give --vectors FILE (or --download FILE)")

    data = json.loads((ROOT / "data/words/ar.json").read_text(encoding="utf-8"))
    words = []  # (word, category, level)
    for category, levels in data.items():
        if not category.startswith("_"):
            for level in LEVELS:
                words += [(w, category, level) for w in levels.get(level, [])]

    print("Loading vectors...")
    vectors = load_vectors(args.vectors)
    vec = {w: word_vector(w, vectors) for w, _, _ in words}
    missing = [w for w, v in vec.items() if v is None]
    print(f"{len(vectors)} Arabic terms loaded; {len(words) - len(missing)}/{len(words)} words found")
    if missing:
        print("No vector (paired by level only):", "، ".join(missing))

    rank = {lv: i for i, lv in enumerate(LEVELS)}
    candidates = []  # (a, b, base_level, sim)
    too_close = []
    for (a, ca, la), (b, cb, lb) in itertools.combinations(words, 2):
        if ca == cb:
            continue
        base = max(la, lb, key=rank.get)
        sim = float(vec[a] @ vec[b]) if vec[a] is not None and vec[b] is not None else None
        if sim is not None and sim > TOO_CLOSE:
            too_close.append((sim, a, b))
            continue
        candidates.append((a, b, base, sim))

    def median(values):
        values = sorted(values)
        return values[len(values) // 2] if values else 0.0

    easy_mid = median([s for _, _, base, s in candidates if base == "easy" and s is not None])
    medium_low = sorted(s for _, _, base, s in candidates if base == "medium" and s is not None)
    medium_low = medium_low[len(medium_low) // 4] if medium_low else 0.0

    pairs = {lv: [] for lv in LEVELS}
    for a, b, base, sim in candidates:
        if sim is None:
            level = base
        elif base == "easy":
            level = "easy" if sim >= easy_mid else "medium"
        elif base == "medium":
            level = "medium" if sim >= medium_low else "hard"
        else:
            level = "hard"
        pairs[level].append([a, b, None if sim is None else round(sim, 3)])

    args.out.write_text(
        json.dumps(
            {"_source": "ConceptNet Numberbatch 19.08 (CC BY-SA 4.0), built by tools/build_pairs.py", **pairs},
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )

    print(f"\nSkipped {len(too_close)} pairs that are too close (similarity > {TOO_CLOSE}), e.g.:")
    for sim, a, b in sorted(too_close, reverse=True)[:12]:
        print(f"  {sim:.2f}  {a} / {b}")
    for lv in LEVELS:
        sample = sorted(pairs[lv], key=lambda p: -(p[2] or 0))
        print(f"\n{lv}: {len(pairs[lv])} pairs. Examples:")
        for a, b, s in sample[:: max(1, len(sample) // 8)][:8]:
            print(f"  {s if s is not None else '-':>6}  {a} / {b}")
    print(f"\nWrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
