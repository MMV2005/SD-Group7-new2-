# character_settings.1: Physics tuning (pixels per second).
GRAVITY = 1400              # Downward acceleration when Space is released (px/s²).
THRUST = 1200               # Upward acceleration while Space is held (px/s²).
MAX_RISE = -510             # Maximum upward speed (negative px/s).
MAX_FALL = 520              # Maximum downward speed (px/s).

# character_settings.2: Three animation poses played in the order 0, 1, 2, 1.
ANIMATION_FPS = 9           # Player animation frames per second.
FRAME_SEQUENCE = (0, 1, 2, 1)  # Order in which the three poses are played.

# character_settings.3: Decorative jet particles; they are not added to or spent from the wallet.
JET_RATE = 145              # Particles emitted per second at full thrust.
JET_MAX = 110               # On-screen particle limit to keep rendering responsive.
JET_SPEED = (250, 490)      # Backward particle speed (px/s).
JET_SPREAD = (-50, 170)     # Vertical particle velocity range (px/s).
JET_LIFE = (0.35, 0.65)     # Particle lifetime in seconds.
JET_GRAVITY = 500           # Downward particle acceleration (px/s²).

# character_settings.4: Visual effects.
GOOSE_FPS = 6               # Animation frames per second; each goose has two poses.
MAGNET_GLOW_COLOR = (255, 4, 4)  # Magnet aura color (RGB).
BEER_GLOW_COLOR = (255, 208, 12)  # Beer aura color (RGB).
GLOW_OPACITY = 190          # Maximum aura alpha, from 0 to 255.

# Jet particle colors.
COIN_FILL = (242, 171, 24)    # Gold fill.
COIN_EDGE = (255, 214, 99)    # Light outline.

# Particle origin relative to the player's rectangle.
JET_OFFSET_X = 8              # Pixels from the sprite's left edge.
JET_OFFSET_Y = 0.25           # Fraction of sprite height below its center.

# character_settings.5: Flight and walking animations.
# Used for a manually selected skin; the shop selection is not changed.
PLAYER_SKIN = "classic"   # "classic", "gold", "stone" or "mcgregor" if available.

# Maximum on-screen box for the walking sprite.
# The visible pixels in marche_0/1/2 are cropped before the frames are uniformly scaled.
WALK_MAX_SIZE = (112, 110)
WALK_ANIMATION_FPS = 9
WALK_FRAME_SEQUENCE = (0, 1, 2, 1)
