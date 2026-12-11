"""Centralized settings for game music and sound effects."""

from settings import ASSETS

MUSIC_DIR = ASSETS / "sound"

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

# One-shot sound effects stored in assets/sound/others/.
OTHERS_SOUND_DIR = ASSETS / "sound" / "others"
GAMEOVER_SOUND = OTHERS_SOUND_DIR / "gameover.mp3"
PICKUP_SOUND = OTHERS_SOUND_DIR / "pickup.mp3"
