"""Fortune wheel displayed immediately before Game Over.

Like show_pause() and show_game_over(), the wheel is blocking: run() owns its
event loop until it returns the result to the main game loop.
Wheel settings (segments, weights, jackpot, and images) are in settings.py.
"""
import random
import sys
import pygame
from pygame.locals import *
from ui.menu import FONTS_DIR, MENU_ASSETS_DIR

from settings import ASSETS, WINDOWWIDTH, WINDOWHEIGHT, FPS, WHEEL_DIAMETER, WHEEL_SEGMENTS
from support.sprite_assets import resolve_image_path

# Every segment occupies the same angle (45 degrees for eight segments).
SEGMENT_ANGLE = 360 / len(WHEEL_SEGMENTS)
WHEEL_DISC_FILE = ASSETS / 'wheel' / 'wheel_disc.png'
WHEEL_FRAME_FILE = ASSETS / 'wheel' / 'frame.png'
WHEEL_POINTER_FILE = ASSETS / 'wheel' / 'arrow.png'


def _scale_keep_ratio(image, target, by='max'):
    """Resize while preserving aspect ratio; by='max' uses the longest side."""
    w, h = image.get_size()
    factor = target / (max(w, h) if by == 'max' else w)
    return pygame.transform.smoothscale(image, (int(w * factor), int(h * factor)))


class FortuneWheel:
    SPIN_SECONDS = 4.5          # Spin duration (s).
    RESULT_SECONDS = 2.0        # Result display duration (s).
    INPUT_DELAY = 0.6           # Ignore input immediately after death to prevent accidental spins.
    MIN_TURNS, MAX_TURNS = 4, 6 # Complete turns before the wheel stops.
    POINTER_TIP = 0.17          # Pointer tip position as a fraction of the image diameter.
    PANEL_W = 800               # Panel width (px).
    PANEL_H = 150               # Panel height (px).

    # fortune_wheel.1: Load wheel images once before the game loop.
    def __init__(self):
        wheel = pygame.image.load(str(WHEEL_DISC_FILE)).convert_alpha()
        frame = pygame.image.load(str(WHEEL_FRAME_FILE)).convert_alpha()
        pointer = pygame.image.load(str(WHEEL_POINTER_FILE)).convert_alpha()
        self.wheel_img = _scale_keep_ratio(wheel, WHEEL_DIAMETER, 'max')
        # Match the frame and disc canvas sizes so the frame fits around the wheel.
        self.frame_img = _scale_keep_ratio(frame, WHEEL_DIAMETER, 'max')
        self.pointer_img = _scale_keep_ratio(pointer, int(WHEEL_DIAMETER * 0.17), 'width')

        self.center = (WINDOWWIDTH // 2, WINDOWHEIGHT // 2 + 10)
        self.overlay = pygame.Surface((WINDOWWIDTH, WINDOWHEIGHT), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 170))

        # Use fonts that match the main menu.
        self.title_font = pygame.font.Font(str(FONTS_DIR / "press_start.ttf"), 20)
        self.hint_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 24)
        self.result_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 24)
        self.reset()

        # Reuse the wooden panel artwork from the main menu.
        panel_path = resolve_image_path(MENU_ASSETS_DIR / "wooden_button.png")
        panel = pygame.image.load(str(panel_path)).convert_alpha()
        w = min(self.PANEL_W, WINDOWWIDTH - 20)  # Keep the panel inside narrower windows.
        self.title_panel = pygame.transform.smoothscale(panel, (w, self.PANEL_H))
        self.bottom_panel = pygame.transform.smoothscale(panel, (w, self.PANEL_H))  

    # fortune_wheel.2: Reset state each time the wheel appears.
    def reset(self):
        self.state = 'idle'        # idle -> spinning -> result -> (spin again for Luck) -> done.
        self.angle = 0.0           # Current angle in degrees, counterclockwise.
        self.target_angle = 0.0
        self.spin_t = 0.0
        self.result_t = 0.0
        self.age = 0.0
        self.result = None         # Segment selected by the latest spin.
        # Accumulate rewards across all spins in this wheel session.
        self.coins = 0
        self.revive = False
        self.jackpot = False

    @property
    def done(self):
        return self.state == 'done'

    # fortune_wheel.3: Draw a weighted result, then animate to its segment.
    def _start_spin(self):
        weights = [s['weight'] for s in WHEEL_SEGMENTS]
        index = random.choices(range(len(WHEEL_SEGMENTS)), weights=weights, k=1)[0]
        self.result = WHEEL_SEGMENTS[index]

        # Pygame rotates images counterclockwise for positive angles.
        # Segment i is centered 45*i degrees clockwise from the top; rotate it
        # counterclockwise by that amount to place it under the pointer.
        # Keep a random five-degree margin from either edge of the segment.
        half = SEGMENT_ANGLE / 2
        offset = random.uniform(-(half - 5), half - 5)
        turns = random.randint(self.MIN_TURNS, self.MAX_TURNS)
        # Preserve the current angle for a respin while keeping the full-turn count fixed.
        self.angle %= 360
        self.target_angle = self.angle + 360 * turns + (index * SEGMENT_ANGLE + offset - self.angle) % 360
        self.start_angle = self.angle
        self.spin_t = 0.0
        self.state = 'spinning'

    # fortune_wheel.4: Apply the reward for the selected segment.
    def _resolve(self):
        kind, value = self.result['kind'], self.result['value']
        if kind == 'coins':
            self.coins += value
        elif kind == 'revive':
            self.revive = True
        elif kind == 'jackpot':
            self.coins += value
            self.revive = True
            self.jackpot = True
        # Luck has no direct reward; update() starts another spin automatically.

    # fortune_wheel.5: Accept Space, Enter, or a mouse click.
    def handle_event(self, event):
        if self.age < self.INPUT_DELAY:
            return
        pressed = (event.type == MOUSEBUTTONDOWN or (event.type == KEYDOWN and event.key in (K_SPACE, K_RETURN)))
        if not pressed:
            return
        if self.state == 'idle':
            self._start_spin()
        elif self.state == 'result':
            self.result_t = self.RESULT_SECONDS   # Skip the result screen.

    # fortune_wheel.6: Advance the animation by dt seconds.
    def update(self, dt):
        self.age += dt

        if self.state == 'spinning':
            self.spin_t += dt
            p = min(self.spin_t / self.SPIN_SECONDS, 1.0)
            eased = 1 - (1 - p) ** 3          # Cubic ease-out: fast at first and slow near the end.
            self.angle = self.start_angle + (self.target_angle - self.start_angle) * eased
            if p >= 1.0:
                self.angle = self.target_angle
                self._resolve()
                self.result_t = 0.0
                self.state = 'result'

        elif self.state == 'result':
            self.result_t += dt
            if self.result_t >= self.RESULT_SECONDS:
                if self.result['kind'] == 'luck':
                    self._start_spin()          # Luck grants an automatic respin.
                else:
                    self.state = 'done'

    # fortune_wheel.7: Draw the wheel over the frozen game frame.
    def _text(self, screen, font, text, color, y):
        # Render text with a dark outline.
        surface = font.render(text, True, color)
        outline = font.render(text, True, (45, 20, 10))
        x = WINDOWWIDTH // 2
        # Draw the outline first so the main text remains crisp.
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            screen.blit(outline, outline.get_rect(center=(x + dx, y + dy)))
        # Draw the main text.
        screen.blit(surface, surface.get_rect(center=(x, y)))

    def _result_message(self):
        kind, value = self.result['kind'], self.result['value']
        if kind == 'coins':
            return f'+{value} coins!'
        if kind == 'luck':
            return 'Free spin!'
        if kind == 'revive':
            return 'Free revive!'
        return f'JACKPOT! +{value} coins + revive!'

    def draw(self, screen):
        screen.blit(self.overlay, (0, 0))

        # Rotate only the disc and recenter it because its dimensions change.
        rotated = pygame.transform.rotozoom(self.wheel_img, self.angle, 1.0)
        screen.blit(rotated, rotated.get_rect(center=self.center))

        # Draw the frame over the disc without rotating it; it hides any edge overflow.
        screen.blit(self.frame_img, self.frame_img.get_rect(center=self.center))

        # Keep the pointer fixed at the top, pointing down.
        top = self.center[1] - WHEEL_DIAMETER // 2
        pointer_rect = self.pointer_img.get_rect(midbottom=(self.center[0], top + int(WHEEL_DIAMETER * self.POINTER_TIP)))
        screen.blit(self.pointer_img, pointer_rect)

        # Draw the title panel.
        title_rect = self.title_panel.get_rect(midtop=(WINDOWWIDTH // 2, -15))
        screen.blit(self.title_panel, title_rect)
        self._text(screen,self.title_font,"WHEEL OF FORTUNE",(255, 205, 35),title_rect.centery)

        # Draw the bottom instruction or result panel.
        bottom_rect = self.bottom_panel.get_rect(midbottom=(WINDOWWIDTH // 2, WINDOWHEIGHT + 25))
        if self.state == 'idle' and self.age >= self.INPUT_DELAY:
            screen.blit(self.bottom_panel, bottom_rect)
            self._text(screen,self.hint_font,"PRESS SPACE TO SPIN",(255, 245, 220),bottom_rect.centery)
        elif self.state == 'result':
            screen.blit(self.bottom_panel, bottom_rect)
            self._text(screen,self.result_font,self._result_message(),(255, 205, 35),bottom_rect.centery)

    # fortune_wheel.8: Run the blocking event loop and return accumulated rewards.
    def run(self, screen, clock):
        background = screen.copy()      # Freeze the last game frame behind the wheel.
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
        return {'coins': self.coins, 'revive': self.revive, 'jackpot': self.jackpot}