# FortuneWheel is displayed just before the Game Over screen.
# Like show_pause() and show_game_over(), run() takes control, runs its own loop,
# then returns the reward to the main game. Wheel settings are in settings.py.
import random
import sys

import pygame
from pygame.locals import *
from ui.menu import FONTS_DIR, MENU_ASSETS_DIR

from settings import (ASSETS, WINDOWWIDTH, WINDOWHEIGHT, FPS, WHEEL_DIAMETER, WHEEL_SEGMENTS)
from support.sprite_assets import resolve_image_path

# Each segment occupies the same angle (45 degrees for 8 segments).
SEGMENT_ANGLE = 360 / len(WHEEL_SEGMENTS)
WHEEL_DISC_FILE = ASSETS / 'wheel' / 'wheel_disc.png'           
WHEEL_FRAME_FILE = ASSETS / 'wheel' / 'frame.png'        
WHEEL_POINTER_FILE = ASSETS / 'wheel' / 'arrow.png'

def _scale_keep_ratio(image, target, by='max'):
    # Resize while preserving the aspect ratio, using the longest side or width.
    w, h = image.get_size()
    factor = target / (max(w, h) if by == "max" else w)
    return pygame.transform.smoothscale(image, (int(w * factor), int(h * factor)))

class FortuneWheel:
    SPIN_SECONDS = 4.5          # Spin duration (seconds)
    RESULT_SECONDS = 2.0        # Result display duration (seconds)
    INPUT_DELAY = 0.6           # Ignore input briefly after the wheel appears
    MIN_TURNS, MAX_TURNS = 4, 6 # Complete rotations before stopping
    POINTER_TIP = 0.17          # Pointer tip height as a fraction of the image diameter
    PANEL_W = 1100              # Panel width (pixels)
    PANEL_H = 150               # Panel height (pixels)

    # fb.1: Load images once before the game loop.
    def __init__(self):
        wheel = pygame.image.load(str(WHEEL_DISC_FILE)).convert_alpha()
        frame = pygame.image.load(str(WHEEL_FRAME_FILE)).convert_alpha()
        pointer = pygame.image.load(str(WHEEL_POINTER_FILE)).convert_alpha()
        self.wheel_img = _scale_keep_ratio(wheel, WHEEL_DIAMETER, 'max')
        self.frame_img = _scale_keep_ratio(frame, WHEEL_DIAMETER, 'max')    # Match the frame scale to the disc so it fits around it.
        self.pointer_img = _scale_keep_ratio(pointer, int(WHEEL_DIAMETER * 0.17), 'width')

        self.center = (WINDOWWIDTH // 2, WINDOWHEIGHT // 2 + 10)
        self.overlay = pygame.Surface((WINDOWWIDTH, WINDOWHEIGHT), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 170))

        # Custom fonts matching the main menu
        self.title_font = pygame.font.Font(str(FONTS_DIR / "press_start.ttf"), 20)
        self.hint_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 24)
        self.result_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 24)
        self.reset()

        # Wooden panels from the main menu
        panel_path = resolve_image_path(MENU_ASSETS_DIR / "wooden_button.png")
        panel = pygame.image.load(str(panel_path)).convert_alpha()
        w = min(self.PANEL_W, WINDOWWIDTH - 20) # Keep the panel inside narrow windows.
        self.title_panel = pygame.transform.smoothscale(panel, (w, self.PANEL_H))
        self.bottom_panel = pygame.transform.smoothscale(panel, (w, self.PANEL_H))  

    # fb.2: Reset the wheel each time it appears.
    def reset(self):
        self.state = 'idle'        # idle -> spinning -> result -> (spinning again for Luck) -> done
        self.angle = 0.0           # Current rotation angle in degrees, counterclockwise
        self.target_angle = 0.0
        self.spin_t = 0.0
        self.result_t = 0.0
        self.age = 0.0
        self.result = None         # Segment selected by the last spin
        # Accumulated rewards for the entire wheel session, including Luck respins.
        self.coins = 0
        self.revive = False
        self.jackpot = False

    @property
    def done(self):
        return self.state == "done"

    # fb.3: Select a weighted segment, then animate the wheel to it.
    def _start_spin(self):
        weights = [segment["weight"] for segment in WHEEL_SEGMENTS]
        index = random.choices(range(len(WHEEL_SEGMENTS)), weights=weights, k=1)[0]
        self.result = WHEEL_SEGMENTS[index]

        # Pygame rotates an image counterclockwise for a positive angle.
        # Segment i is centered at i * SEGMENT_ANGLE clockwise from the top.
        # Rotating the wheel counterclockwise by that angle places it under the pointer.
        # Keep a 5-degree margin from the segment edges for the random offset.
        half = SEGMENT_ANGLE / 2
        offset = random.uniform(-(half - 5), half - 5)
        turns = random.randint(self.MIN_TURNS, self.MAX_TURNS)
        # Preserve the current angle during a respin and limit the animation
        # to 4-6 complete rotations.
        self.angle %= 360
        self.target_angle = (
            self.angle
            + 360 * turns
            + (index * SEGMENT_ANGLE + offset - self.angle) % 360
        )
        self.start_angle = self.angle
        self.spin_t = 0.0
        self.state = "spinning"

    # fb.4: Apply the reward for the selected segment.
    def _resolve(self):
        kind, value = self.result["kind"], self.result["value"]
        if kind == "coins":
            self.coins += value
        elif kind == "revive":
            self.revive = True
        elif kind == "jackpot":
            self.coins += value
            self.revive = True
            self.jackpot = True
        # kind == 'luck': no immediate reward; update() starts another spin.

    # fb.5: Handle Space, Enter, and mouse-click input.
    def handle_event(self, event):
        if self.age < self.INPUT_DELAY:
            return
        pressed = (event.type == MOUSEBUTTONDOWN
                   or (event.type == KEYDOWN and event.key in (K_SPACE, K_RETURN)))
        if not pressed:
            return
        if self.state == "idle":
            self._start_spin()
        elif self.state == 'result':
            self.result_t = self.RESULT_SECONDS   # Show the result screen.

    # fb.6: Update the wheel (dt is in seconds).
    def update(self, dt):
        self.age += dt

        if self.state == "spinning":
            self.spin_t += dt
            p = min(self.spin_t / self.SPIN_SECONDS, 1.0)
            eased = 1 - (1 - p) ** 3          # Cubic ease-out: fast at first, then slow.
            self.angle = self.start_angle + (self.target_angle - self.start_angle) * eased
            if p >= 1.0:
                self.angle = self.target_angle
                self._resolve()
                self.result_t = 0.0
                self.state = "result"

        elif self.state == "result":
            self.result_t += dt
            if self.result_t >= self.RESULT_SECONDS:
                if self.result['kind'] == 'luck':
                    self._start_spin()          # +1 Luck: start another spin automatically.
                else:
                    self.state = "done"

    # fb.7: Draw the wheel over the frozen game frame captured by run().
    def _text(self, screen, font, text, color, y):
    # Render text with a dark outline
        surface = font.render(text, True, color)
        outline = font.render(text, True, (45, 20, 10))
        x = WINDOWWIDTH // 2
        # Draw the outline
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            screen.blit(outline, outline.get_rect(center=(x + dx, y + dy)))
        # Draw the main text
        screen.blit(surface, surface.get_rect(center=(x, y)))

    def _result_message(self):
        kind, value = self.result["kind"], self.result["value"]
        if kind == "coins":
            return f"+{value} coins!"
        if kind == "luck":
            return "Free spin!"
        if kind == "revive":
            return "Free revive!"
        return f"JACKPOT! +{value} coins + revive!"

    def draw(self, screen):
        screen.blit(self.overlay, (0, 0))

        # Only the disc rotates; recenter it because its size changes.
        rotated = pygame.transform.rotozoom(self.wheel_img, self.angle, 1.0)
        screen.blit(rotated, rotated.get_rect(center=self.center))

        # Draw the fixed frame over the disc without rotating it.
        # It also hides any slight overflow around the disc's edge.
        screen.blit(self.frame_img, self.frame_img.get_rect(center=self.center))

        # Keep the pointer fixed at the top, pointing down.
        top = self.center[1] - WHEEL_DIAMETER // 2
        pointer_rect = self.pointer_img.get_rect(
        midbottom=(self.center[0], top + int(WHEEL_DIAMETER * self.POINTER_TIP)))
        screen.blit(self.pointer_img, pointer_rect)

        # Draw the title panel
        title_rect = self.title_panel.get_rect(midtop=(WINDOWWIDTH // 2, -15))
        screen.blit(self.title_panel, title_rect)
        self._text(screen,self.title_font,"WHEEL OF FORTUNE",(255, 205, 35),title_rect.centery)

        # Draw the bottom instruction panel
        bottom_rect = self.bottom_panel.get_rect(midbottom=(WINDOWWIDTH // 2, WINDOWHEIGHT + 25))
        if self.state == 'idle' and self.age >= self.INPUT_DELAY:
            screen.blit(self.bottom_panel, bottom_rect)
            self._text(
                screen, self.hint_font, "PRESS SPACE TO SPIN", (255, 245, 220),
                bottom_rect.centery,
            )
        elif self.state == "result":
            screen.blit(self.bottom_panel, bottom_rect)
            self._text(
                screen, self.result_font, self._result_message(), (255, 205, 35),
                bottom_rect.centery,
            )

    # fb.8: Run the blocking loop and return the rewards to the main game.
    def run(self, screen, clock):
        background = screen.copy()      # Freeze the latest game frame behind the wheel.
        self.reset()
        while not self.done:
            dt = min(clock.tick(FPS) / 1000, 0.05)
            for event in pygame.event.get():
                if event.type == QUIT:
                    pygame.quit()
                    sys.exit()
                self.handle_event(event)
            self.update(dt)
            screen.blit(background, (0, 0))
            self.draw(screen)
            pygame.display.update()
        return {"coins": self.coins, "revive": self.revive, "jackpot": self.jackpot}
