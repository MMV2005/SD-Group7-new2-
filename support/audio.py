# Manage music and sound effects through pygame.mixer.

import pygame

from support.audio_settings import *

class Audio:
    def __init__(self):
        # Construct this object only after pygame.init().
        self.enabled = True
        self.current_track = None
        self.available = pygame.mixer.get_init() is not None
        self.game_over_sound = None
        self.pickup_sound = None
        self.last_pickup_time = -PICKUP_COOLDOWN_MS

        # Audio remains optional so the game can still run without a mixer device.
        if not self.available:
            print("[Audio] Mixer unavailable; continuing without sound.")
            return

        self.game_over_sound = self._load_sound(GAMEOVER_SOUND)
        self.pickup_sound = self._load_sound(PICKUP_SOUND)
        # Apply configured volumes after the effects have been loaded.
        self.set_enabled(True)

    @staticmethod
    def _load_sound(path):
        # Load an optional effect without stopping the game if the file is missing.
        # Missing optional effects should not prevent startup.
        if not path.is_file():
            print(f"[Audio] Sound file not found: {path}")
            return None

        try:
            return pygame.mixer.Sound(str(path))
        except (pygame.error, OSError) as exc:
            print(f"[Audio] Could not load {path.name}: {exc}")
            return None

    @staticmethod
    def _find_music(world):
        # Return the configured track or the first available file in its folder.
        # Prefer an explicitly configured filename when one is provided.
        directory_name = MUSIC_FOLDERS.get(world)
        if directory_name is None:
            raise ValueError(f"Unknown audio world: {world!r}")

        folder = MUSIC_DIR / directory_name
        chosen_name = MUSIC_FILES.get(world)

        if chosen_name:
            path = folder / chosen_name
            return path if path.is_file() else None

        if not folder.is_dir():
            return None

        # Use a stable alphabetical fallback when the folder contains several tracks.
        candidates = sorted((path for path in folder.iterdir() if path.is_file() and path.suffix.lower() in MUSIC_EXTENSIONS), key=lambda path: path.name.lower(),)
        return candidates[0] if candidates else None

    def set_enabled(self, enabled):
        # Apply the SOUND ON/OFF setting to music and sound effects.
        # Store the user preference even when audio hardware is unavailable.
        self.enabled = bool(enabled)
        if not self.available:
            return

        pygame.mixer.music.set_volume(MUSIC_VOLUME if self.enabled else 0.0)
        if self.game_over_sound is not None:
            self.game_over_sound.set_volume(GAMEOVER_VOLUME if self.enabled else 0.0)
        if self.pickup_sound is not None:
            self.pickup_sound.set_volume(PICKUP_VOLUME if self.enabled else 0.0)

    def play(self, world):
        # Loop the selected world's music when a matching file exists.
        # Avoid reloading the same track on every frame of the gameplay loop.
        if not self.available or world == self.current_track:
            return

        path = self._find_music(world)
        if path is None:
            self.stop_music()
            print(f"[Audio] No music found for {world!r}.")
            return

        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(MUSIC_VOLUME if self.enabled else 0.0)
            pygame.mixer.music.play(-1, fade_ms=MUSIC_FADE_IN_MS)
            self.current_track = world
        except (pygame.error, OSError) as exc:
            self.stop_music()
            print(f"[Audio] Could not play {path.name}: {exc}")

    def pause(self):
        # Pause only the music channel; sound effects remain controlled separately.
        if self.available:
            pygame.mixer.music.pause()

    def unpause(self):
        # Resume the currently loaded world track.
        if self.available:
            pygame.mixer.music.unpause()

    def stop_music(self):
        # Clear the track marker so the next play() call loads its requested world.
        if self.available:
            pygame.mixer.music.stop()
        self.current_track = None

    def stop_game_over(self):
        # Stop any previous one-shot before returning to active gameplay.
        if self.game_over_sound is not None:
            self.game_over_sound.stop()

    def play_game_over(self):
        # Replace background music with the one-shot game-over effect.
        self.stop_music()
        if self.game_over_sound is not None and self.enabled:
            self.game_over_sound.play()

    def play_pickup(self):
        # Play the pickup effect after the player collects one or more coins.
        if not self.available or not self.enabled:
            return
        if self.pickup_sound is None:
            return

        now = pygame.time.get_ticks()
        # Avoid repeatedly triggering the pickup effect during rapid collections.
        if now - self.last_pickup_time < PICKUP_COOLDOWN_MS:
            return

        self.pickup_sound.play()
        self.last_pickup_time = now
