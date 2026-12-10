"""FortuneWheel: roue de la fortune affichée juste avant le Game Over.

Comme show_pause() et show_game_over(), la roue est bloquante : run() prend la
main, fait tourner sa propre boucle, puis renvoie le gain au main.
Les réglages (segments, poids, jackpot, images) sont dans settings.py.
"""
import random
import sys

import pygame
from pygame.locals import *

from menu import FONTS_DIR, MENU_ASSETS_DIR
from settings import ASSETS, FPS, WHEEL_DIAMETER, WHEEL_SEGMENTS, WINDOWHEIGHT, WINDOWWIDTH
from sprite_assets import resolve_image_path


SEGMENT_ANGLE = 360 / len(WHEEL_SEGMENTS)
WHEEL_DISC_FILE = ASSETS / "wheel" / "wheel_disc.png"
WHEEL_FRAME_FILE = ASSETS / "wheel" / "frame.png"
WHEEL_POINTER_FILE = ASSETS / "wheel" / "arrow.png"


def _scale_keep_ratio(image, target, by="max"):
    """Resize while preserving aspect ratio; by='max' uses the longest side."""
    w, h = image.get_size()
    factor = target / (max(w, h) if by == "max" else w)
    return pygame.transform.smoothscale(image, (int(w * factor), int(h * factor)))


class FortuneWheel:
    SPIN_SECONDS = 4.5
    RESULT_SECONDS = 2.0
    INPUT_DELAY = 0.6
    MIN_TURNS, MAX_TURNS = 4, 6
    POINTER_TIP = 0.17
    PANEL_W = 1100
    PANEL_H = 150

    def __init__(self):
        wheel = pygame.image.load(str(WHEEL_DISC_FILE)).convert_alpha()
        frame = pygame.image.load(str(WHEEL_FRAME_FILE)).convert_alpha()
        pointer = pygame.image.load(str(WHEEL_POINTER_FILE)).convert_alpha()
        self.wheel_img = _scale_keep_ratio(wheel, WHEEL_DIAMETER)
        self.frame_img = _scale_keep_ratio(frame, WHEEL_DIAMETER)
        self.pointer_img = _scale_keep_ratio(pointer, int(WHEEL_DIAMETER * 0.17), "width")

        self.center = (WINDOWWIDTH // 2, WINDOWHEIGHT // 2 + 10)
        self.overlay = pygame.Surface((WINDOWWIDTH, WINDOWHEIGHT), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 170))

        self.title_font = pygame.font.Font(str(FONTS_DIR / "press_start.ttf"), 20)
        self.hint_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 24)
        self.result_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 24)
        self.reset()

        panel_path = resolve_image_path(MENU_ASSETS_DIR / "wooden_button.png")
        panel = pygame.image.load(str(panel_path)).convert_alpha()
        panel_width = min(self.PANEL_W, WINDOWWIDTH - 20)
        self.title_panel = pygame.transform.smoothscale(panel, (panel_width, self.PANEL_H))
        self.bottom_panel = pygame.transform.smoothscale(panel, (panel_width, self.PANEL_H))

    def reset(self):
        self.state = "idle"
        self.angle = 0.0
        self.target_angle = 0.0
        self.spin_t = 0.0
        self.result_t = 0.0
        self.age = 0.0
        self.result = None
        self.coins = 0
        self.revive = False
        self.jackpot = False

    @property
    def done(self):
        return self.state == "done"

    def _start_spin(self):
        weights = [segment["weight"] for segment in WHEEL_SEGMENTS]
        index = random.choices(range(len(WHEEL_SEGMENTS)), weights=weights, k=1)[0]
        self.result = WHEEL_SEGMENTS[index]

        half = SEGMENT_ANGLE / 2
        offset = random.uniform(-(half - 5), half - 5)
        turns = random.randint(self.MIN_TURNS, self.MAX_TURNS)
        self.angle %= 360
        self.target_angle = (
            self.angle
            + 360 * turns
            + (index * SEGMENT_ANGLE + offset - self.angle) % 360
        )
        self.start_angle = self.angle
        self.spin_t = 0.0
        self.state = "spinning"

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

    def handle_event(self, event):
        if self.age < self.INPUT_DELAY:
            return
        pressed = event.type == MOUSEBUTTONDOWN or (
            event.type == KEYDOWN and event.key in (K_SPACE, K_RETURN)
        )
        if not pressed:
            return
        if self.state == "idle":
            self._start_spin()
        elif self.state == "result":
            self.result_t = self.RESULT_SECONDS

    def update(self, dt):
        self.age += dt

        if self.state == "spinning":
            self.spin_t += dt
            progress = min(self.spin_t / self.SPIN_SECONDS, 1.0)
            eased = 1 - (1 - progress) ** 3
            self.angle = self.start_angle + (self.target_angle - self.start_angle) * eased
            if progress >= 1.0:
                self.angle = self.target_angle
                self._resolve()
                self.result_t = 0.0
                self.state = "result"

        elif self.state == "result":
            self.result_t += dt
            if self.result_t >= self.RESULT_SECONDS:
                if self.result["kind"] == "luck":
                    self._start_spin()
                else:
                    self.state = "done"

    def _text(self, screen, font, text, color, y):
        surface = font.render(text, True, color)
        outline = font.render(text, True, (45, 20, 10))
        x = WINDOWWIDTH // 2
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            screen.blit(outline, outline.get_rect(center=(x + dx, y + dy)))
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

        rotated = pygame.transform.rotozoom(self.wheel_img, self.angle, 1.0)
        screen.blit(rotated, rotated.get_rect(center=self.center))
        screen.blit(self.frame_img, self.frame_img.get_rect(center=self.center))

        top = self.center[1] - WHEEL_DIAMETER // 2
        pointer_rect = self.pointer_img.get_rect(
            midbottom=(self.center[0], top + int(WHEEL_DIAMETER * self.POINTER_TIP))
        )
        screen.blit(self.pointer_img, pointer_rect)

        title_rect = self.title_panel.get_rect(midtop=(WINDOWWIDTH // 2, -15))
        screen.blit(self.title_panel, title_rect)
        self._text(
            screen, self.title_font, "WHEEL OF FORTUNE", (255, 205, 35), title_rect.centery
        )

        bottom_rect = self.bottom_panel.get_rect(
            midbottom=(WINDOWWIDTH // 2, WINDOWHEIGHT + 25)
        )
        if self.state == "idle" and self.age >= self.INPUT_DELAY:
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

    def run(self, screen, clock):
        background = screen.copy()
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
