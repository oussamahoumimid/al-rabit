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

# --- Words -------------------------------------------------------------------
WORDS_FILE = "data/words/ar.json"  # relative to the repository root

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
