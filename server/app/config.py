"""Central game configuration.

Change gameplay numbers here instead of inside the game logic.
"""

import os

# --- Players -----------------------------------------------------------------
MIN_PLAYERS = 3
MAX_PLAYERS = 8
NAME_MIN_LEN = 2
NAME_MAX_LEN = 15

# --- Rooms -------------------------------------------------------------------
ROOM_CODE_DIGITS = 4
# How long a disconnected player keeps their seat before being removed.
RECONNECT_GRACE_SECONDS = 30

# --- Rounds ------------------------------------------------------------------
ROUNDS_MIN = 3
ROUNDS_MAX = 10
ROUNDS_DEFAULT = 5

# Seconds allowed for each timed phase, per game speed.
SPEEDS = {
    "fast": {"write": 60, "vote": 30},
    "normal": {"write": 90, "vote": 45},
    "relaxed": {"write": 120, "vote": 60},
}
DEFAULT_SPEED = "normal"

# --- Links -------------------------------------------------------------------
LINK_MIN_LEN = 5
LINK_MAX_LEN = 120
# At least this share of the letters in a link must be Arabic.
LINK_MIN_ARABIC_RATIO = 0.6
# Anything longer than this is cut before processing (protects the server).
RAW_INPUT_MAX_CHARS = 500

# --- Moderation --------------------------------------------------------------
BLOCKLIST_FILE = "data/moderation/blocklist_ar.txt"  # relative to the repository root

# --- Abuse protection --------------------------------------------------------
# Each connection may send at most RATE_LIMIT_EVENTS events per RATE_LIMIT_WINDOW seconds.
RATE_LIMIT_EVENTS = 20
RATE_LIMIT_WINDOW = 10
# Rooms where nobody has been connected for this long are deleted.
ROOM_IDLE_SECONDS = 10 * 60

# --- Words -------------------------------------------------------------------
WORDS_FILE = "data/words/ar.json"  # relative to the repository root
PAIRS_FILE = "data/words/pairs.json"  # built by tools/build_pairs.py (optional)
LINKS_DIR = "data/links"  # ready-made links: easy.txt, medium.txt, hard.txt

# Choosing instead of typing (ready-made links)
TELLER_OPTIONS = 4  # good links shown to the Truth Teller
OTHER_OPTIONS = 3  # fake links per other player (each player gets different ones)
SOLO_ROUNDS = 10
SOLO_OPTIONS = 6
DIFFICULTIES = ("progressive", "easy", "hard")
DEFAULT_DIFFICULTY = "progressive"

# One distinct color per seat (8 seats max). Bright colors on a dark background.
PLAYER_COLORS = [
    "#FFD23F",  # lemon
    "#FF6FB5",  # candy pink
    "#3EE6C1",  # turquoise
    "#FF9F43",  # orange
    "#8C7BFF",  # lavender
    "#5BC0FF",  # sky blue
    "#B8F35A",  # lime
    "#FF5E5E",  # coral red
]

# --- Server ------------------------------------------------------------------
# Comma-separated list of extra allowed origins (only needed if the client is
# hosted on a different domain than the server). Empty = same origin only.
_origins = os.getenv("ALLOWED_ORIGINS", "").strip()
ALLOWED_ORIGINS = [o.strip() for o in _origins.split(",") if o.strip()] or None
