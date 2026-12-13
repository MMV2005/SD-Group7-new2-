# Centralized settings for game music and sound effects.

from settings import ASSETS

MUSIC_DIR = ASSETS / "sound"                  # Root folder for world and menu music.

# Audio lookup: map game states to asset folders, with optional exact track names.
MUSIC_FOLDERS = {"menu": "menu", "meadow": "meadow", "pub": "pub", "cave": "cave", "gold": "gold_city",}

# None automatically selects music from each folder.
# If a folder contains multiple files, set the exact filename here.
MUSIC_FILES = {"menu": None, "meadow": None, "pub": None, "cave": None, "gold": None,}

# File formats accepted by the automatic music search.
MUSIC_EXTENSIONS = (".ogg", ".mp3", ".wav", ".mid", ".midi")

# Playback levels, fade duration, and pickup-effect throttling.
MUSIC_VOLUME = 0.7                            # Background music level before the user's mute setting.
MUSIC_FADE_IN_MS = 350                        # Fade-in duration when switching tracks (milliseconds).
GAMEOVER_VOLUME = 1.0                         # Game-over effect level.
PICKUP_VOLUME = 1                             # Coin-pickup effect level.
PICKUP_COOLDOWN_MS = 60                       # Minimum delay between pickup sounds (milliseconds).

# One-shot effects bypass the looping world-music channel.
OTHERS_SOUND_DIR = ASSETS / "sound" / "others"  # Folder for effects that play once.
GAMEOVER_SOUND = OTHERS_SOUND_DIR / "gameover.mp3"  # Effect played after a collision.
PICKUP_SOUND = OTHERS_SOUND_DIR / "pickup.mp3"      # Effect played when coins are collected.
