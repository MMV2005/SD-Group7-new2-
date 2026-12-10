"""Transition effects that keep the portal visible until it leaves the screen."""
# transitions.1: Module setup.
from functools import lru_cache
import math
import pygame
from settings import WINDOWWIDTH, WINDOWHEIGHT, TRANSITION_SECONDS, ASSETS
from support.sprite_assets import load_image

RAINBOW = [(224, 83, 83), (242, 163, 67), (245, 212, 81), (88, 179, 108), (77, 159, 209), (123, 104, 185)]

# transitions.2: Load and cache transition textures.
@lru_cache(maxsize=2)
def curtain_texture(name):
    source = load_image(str(ASSETS / 'transition' / (name + '.png'))).convert()
    small = pygame.transform.scale(source, (WINDOWWIDTH // 2, WINDOWHEIGHT // 2))
    return pygame.transform.scale(small, (WINDOWWIDTH, WINDOWHEIGHT))

# transitions.3: Cover part of the screen with an opaque texture.
def draw_fog(screen, left, right=WINDOWWIDTH, name='fog', offset=None):
    left, right = round(left), round(right)
    if right <= 0 or left >= WINDOWWIDTH:
        return
    clip = screen.get_clip()
    screen.set_clip(pygame.Rect(left, 0, max(0, right - left), WINDOWHEIGHT))
    texture = curtain_texture(name)
    origin = left if offset is None else round(offset)
    origin = origin % WINDOWWIDTH - WINDOWWIDTH
    # Repeat the texture to cover the screen even when the left edge is negative.
    if name == 'rainbow':
        # Draw one rainbow image to avoid a visible seam between repeated textures.
        for y in range(0, WINDOWHEIGHT, 6):
            edge = left + (round(26 * math.sin(y / 55)) if left != 0 else 0)
            end = right + (round(20 * math.sin(y / 70)) if right < WINDOWWIDTH else 0)
            screen.set_clip(pygame.Rect(edge, y, max(0, end - edge), 6).clip(clip))
            screen.blit(texture, (0, 0))
    else:
        for x in range(origin, right, WINDOWWIDTH):
            screen.blit(texture, (x, 0))
    screen.set_clip(clip)

# transitions.4: Track progress through a world change.
class Transition:
    # transitions.5: Store the destination, style, and initial portal position.
    def __init__(self, destination, style=None, start_x=None, portal_x=None):
        self.destination, self.style = destination, style or destination
        self.elapsed, self.switched = 0.0, False
        self.start_x = WINDOWWIDTH if start_x is None else start_x
        self.portal_start = portal_x

    # transitions.5b: Use an immediate curtain without a portal for Gold City travel.
    @classmethod
    def rainbow(cls, destination):
        return cls(destination, style='gold', start_x=WINDOWWIDTH, portal_x=None)


    # transitions.6: Calculate progress from zero to one.
    @property
    def progress(self):
        return min(1.0, self.elapsed / TRANSITION_SECONDS)

    # transitions.7: Report whether the transition has finished.
    @property
    def done(self):
        return self.progress >= 1

    # transitions.8: Ease the start and end of the animation.
    @staticmethod
    def ease(t):
        return t * t * (3 - 2 * t)

    # transitions.9: Calculate the curtain's left edge.
    @property
    def left(self):
        # Move the edge 240 px beyond the screen so the entire portal exits.
        t = min(1, self.progress / 0.45)
        return self.start_x + (-240 - self.start_x) * self.ease(t)

    # transitions.10: Calculate the portal's continuous position.
    @property
    def portal_x(self):
        if self.portal_start is None:
            return None
        return self.portal_start + self.left - self.start_x

    # transitions.11: Advance time and signal the midpoint only once.
    def update(self, dt):
        self.elapsed += dt
        if self.progress >= 0.5 and not self.switched:
            self.switched = True
            return True
        return False

    # transitions.12: Draw the incoming curtain, full cover, and outgoing curtain.
    def draw(self, screen, portal_image=None):
        p = self.progress
        if p >= 1:
            return
        texture = 'rainbow' if self.style == 'gold' else 'fog'
        if p <= 0.45:
            draw_fog(screen, self.left, name=texture)
            if portal_image is not None and self.portal_x is not None:
                # Keep the same sprite and initial position, then move it continuously.
                screen.blit(portal_image, portal_image.get_rect(center=(round(self.portal_x + 26), 282)))
        elif p <= 0.55:
            draw_fog(screen, 0, name=texture, offset=-240)
        else:
            right = WINDOWWIDTH * (1 - self.ease((p - 0.55) / 0.45))
            draw_fog(screen, 0, right, texture, offset=-240 - (WINDOWWIDTH - right))
