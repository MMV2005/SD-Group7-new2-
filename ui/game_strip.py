"""game_strip.py - HUD bar displayed at the top of the game.

The bar shows, from left to right:
    score | coins | clover (to find / found) | pot (0/3) | high score

The bottom of the wooden bar is aligned with CEILING (settings.py), the player's
upper limit. Small clovers extending below the bar are drawn over the scenery.
"""
import pygame
from settings import WINDOWWIDTH, WINDOWHEIGHT, CEILING, ASSETS
from ui.transitions import RAINBOW
from support.sprite_assets import load_image

# --- game_strip.1: image and placement -------------------------------------
HUD_FILE = ASSETS / 'game strip' / 'hud_bar.png'       # Transparent HUD bar image.
HUD_FONT = ASSETS / 'fonts' / 'tiny5_duo.ttf'
HUD_BOTTOM = CEILING        # y-coordinate of the bottom of the wooden bar (90 px).
HUD_TOP_MARGIN = 6          # Space between the screen top and the top of the HUD (px).
BODY_BOTTOM = 215           # Bottom of the wooden body in the cropped reference bar (px).

# --- game_strip.2: clover and pot state -----------------------------------
CLOVER_TO_FIND, CLOVER_FOUND, CLOVER_USING, CLOVER_USED = 'to_find', 'found', 'using', 'used'
CLOVER_TEXT = {CLOVER_TO_FIND: 'To find', CLOVER_FOUND: 'Found!', CLOVER_USING: 'Using'}
CLOVER_COLOR = {CLOVER_TO_FIND: (215, 215, 215), CLOVER_FOUND: (150, 255, 150), CLOVER_USING: (150, 255, 150)}
POT_MAX = 3                                     # Pot counter: 0/3, 1/3, ...

# --- game_strip.3: slots (x1, y1, x2, y2) in hud_bar.png pixels ------------
# Dark interiors measured on the cropped 2145 × 231 reference bar.
# The coordinates are converted to screen scale automatically.
SLOTS = {'score':    (308, 91, 533, 169), 'coins':    (701, 91, 818, 169), 'clover':   (1003, 91, 1223, 169), 'pot':      (1417, 91, 1567, 169), 'high_score': (1800, 91, 1956, 169)}
CLOVER_ICON = (887, 80, 987, 178)               # Clover icon, dimmed until found.

TEXT_COLOR = (255, 255, 255)
SHADOW_COLOR = (25, 12, 0)


def format_number(n):
    """Format an integer with the game's apostrophe thousands separator."""
    return f"{n:,}".replace(',', "'")


class GameStrip:
    def __init__(self):
        source = load_image(str(HUD_FILE)).convert_alpha()
        # Crop transparent margins to keep differently padded source images aligned.
        source = source.subsurface(source.get_bounding_rect(min_alpha=128)).copy()
        sw, sh = source.get_size()

        # Use a uniform scale so pixel art is not distorted and the bar fits the screen.
        self.scale = (HUD_BOTTOM - HUD_TOP_MARGIN) / BODY_BOTTOM
        # Limit the scale to fit the 2145-pixel-wide reference layout.
        self.scale = min(self.scale, (WINDOWWIDTH - 12) / 2145)
        size = (round(sw * self.scale), round(sh * self.scale))
        self.image = pygame.transform.smoothscale(source, size)

        # Center the bar and align its wooden body's bottom with HUD_BOTTOM.
        self.pos = ((WINDOWWIDTH - size[0]) // 2, HUD_BOTTOM - round(BODY_BOTTOM * self.scale))

        # Convert the reference slot coordinates to screen rectangles.
        self.slots = {name: self._to_screen(box) for name, box in SLOTS.items()}
        self.pause_rect = self._to_screen((2025, 77, 2135, 190))

        # Keep HUD-specific clover and pot state here; the main loop only sets values.
        self.reset()

        # game_strip.4: Prepare the rainbow timer bar without text.
        self.gold_rect = pygame.Rect(20, WINDOWHEIGHT - 22, WINDOWWIDTH - 40, 12)
        self.gold_bar = pygame.Surface(self.gold_rect.size)
        for x in range(self.gold_rect.width):
            position = x / max(1, self.gold_rect.width - 1) * (len(RAINBOW) - 1)
            index = min(int(position), len(RAINBOW) - 2)
            fraction = position - index
            color = tuple(round(a + (b - a) * fraction) for a, b in zip(RAINBOW[index], RAINBOW[index + 1]))
            pygame.draw.line(self.gold_bar, color, (x, 0), (x, self.gold_rect.height - 1))

        # Scale the font to the height of the coin slot.
        self.font_size = round(self.slots['coins'].height * 0.8)
        self.font = pygame.font.Font(str(HUD_FONT), self.font_size)

        # Prepare a dimmed clover icon once.
        icon_rect = self._to_screen(CLOVER_ICON)                 # Screen position.
        local_rect = icon_rect.move(-self.pos[0], -self.pos[1])  # Position within the source image.
        self.clover_pos = icon_rect.topleft
        self.clover_dim = self._make_dim(self.image.subsurface(local_rect).copy())

    @property
    def clover(self):
        return self._clover

    @clover.setter
    def clover(self, state):
        # Allow another clover to be collected after the shield has been used.
        self._clover = CLOVER_TO_FIND if state == CLOVER_USED else state

    def reset(self):
        """Reset HUD counters at the start of each run."""
        self.clover = CLOVER_TO_FIND
        self.pot = 0
        self.pot_max = POT_MAX

    # -- helpers -----------------------------------------------------------
    def _to_screen(self, box):
        x1, y1, x2, y2 = box
        s = self.scale
        return pygame.Rect(self.pos[0] + round(x1 * s), self.pos[1] + round(y1 * s), round((x2 - x1) * s), round((y2 - y1) * s))

    @staticmethod
    def _make_dim(icon):
        """Replace green pixels with gray while preserving the wooden background."""
        for x in range(icon.get_width()):
            for y in range(icon.get_height()):
                r, g, b, a = icon.get_at((x, y))
                if a > 0 and g > r + 25 and g > b + 25:
                    v = int((0.3 * r + 0.59 * g + 0.11 * b) * 0.75)
                    icon.set_at((x, y), (v, v, v, a))
        return icon

    def _draw_text(self, screen, text, slot, color=TEXT_COLOR):
        """Draw text centered on its visible pixels within a HUD slot."""
        surf = self.font.render(text, True, color)
        shadow = self.font.render(text, True, SHADOW_COLOR)
        max_w = slot.width - 10
        if surf.get_bounding_rect().width > max_w:              # Scale down text that does not fit.
            k = max_w / surf.get_bounding_rect().width
            new_size = (max(1, round(surf.get_width() * k)), max(1, round(surf.get_height() * k)))
            surf = pygame.transform.smoothscale(surf, new_size)
            shadow = pygame.transform.smoothscale(shadow, new_size)
        ink = surf.get_bounding_rect()                  # Visible text bounds without font margins.
        pos = (slot.centerx - ink.centerx, slot.centery - ink.centery)
        screen.blit(shadow, (pos[0] + 1, pos[1] + 1))
        screen.blit(surf, pos)

    # -- drawing -----------------------------------------------------------
    def draw(self, screen, score, coins, record):
        """Draw the HUD last so its bar overlays all game objects.

        score: current run score
        coins: coins collected in this run
        record: highest score
        Clover and pot values come from self.clover and self.pot.
        """
        screen.blit(self.image, self.pos)

        if self.clover not in (CLOVER_FOUND, CLOVER_USING):  # Dim the icon until a shield charge is available.
            screen.blit(self.clover_dim, self.clover_pos)

        self._draw_text(screen, format_number(score), self.slots['score'])
        self._draw_text(screen, format_number(coins), self.slots['coins'])
        self._draw_text(screen, CLOVER_TEXT[self.clover], self.slots['clover'], CLOVER_COLOR[self.clover])
        self._draw_text(screen, f'{self.pot}/{self.pot_max}', self.slots['pot'])
        self._draw_text(screen, format_number(record), self.slots['high_score'])

    # game_strip.5: Reduce the visible width as the remaining time decreases.
    def draw_gold_timer(self, screen, remaining, total):
        fraction = max(0.0, min(1.0, remaining / total)) if total > 0 else 0.0
        pygame.draw.rect(screen, (35, 23, 45), self.gold_rect)
        width = round(self.gold_rect.width * fraction)
        if width > 0:
            screen.blit(self.gold_bar, self.gold_rect.topleft, pygame.Rect(0, 0, width, self.gold_rect.height))
        pygame.draw.rect(screen, (255, 225, 145), self.gold_rect.inflate(4, 4), 2)
