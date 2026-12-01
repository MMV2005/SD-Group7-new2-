"""Centralized settings for game music and sound effects."""

from pathlib import Path

ASSETS_AUDIO = Path(__file__).resolve().parent / "assets"
MUSIC_DIR = ASSETS_AUDIO / "sound"

# Game keys mapped to existing music folders.
MUSIC_FOLDERS = {"menu": "menu", "meadow": "meadow", "pub": "pub", "cave": "cave", "gold": "gold_city",}

# None automatically selects music from each folder.
# If a folder contains multiple files, set the exact filename here.
MUSIC_FILES = {"menu": None, "meadow": None, "pub": None, "cave": None, "gold": None,}

MUSIC_EXTENSIONS = (".ogg", ".mp3", ".wav", ".mid", ".midi")

MUSIC_VOLUME = 0.7
MUSIC_FADE_IN_MS = 350
GAMEOVER_VOLUME = 1.0
PICKUP_VOLUME = 1
PICKUP_COOLDOWN_MS = 60

# One-shot sound effects stored directly in assets/.
GAMEOVER_SOUND = ASSETS_AUDIO / "gameover.mp3"
PICKUP_SOUND = ASSETS_AUDIO / "pickup.mp3"
