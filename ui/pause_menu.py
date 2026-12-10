import pygame

from ui.menu import FONTS_DIR, draw_text, load_image


# --- Layout settings -------------------------------------------------------
# Positions and widths are fractions of the visible panel
# (0.0 = top/left edge, 1.0 = bottom/right edge).
TITLE_Y = 0.287           # Title center, including a font alignment adjustment.
RESUME_Y = 0.50           # Resume button center.
BOTTOM_Y = 0.754          # Center of the Restart and Menu row.
RESUME_WIDTH = 0.5        # Visible width of the Resume button.
BOTTOM_WIDTH = 0.32       # Visible width of each lower button.
BOTTOM_GAP = 0.03         # Horizontal gap between the lower buttons.

# Font sizes
TITLE_SIZE = 28
RESUME_FONT_SIZE = 30
BOTTOM_FONT_SIZE = 22


def crop_visible(image):
    """Remove transparent margins from an image.

        get_bounding_rect() returns the smallest rectangle containing visible pixels
        (alpha >= 100). Cropping to those bounds sizes and positions visible artwork.
    """
    return image.subsurface(image.get_bounding_rect(min_alpha=100)).copy()


def fit_width(image, width):
    """Resize an image to a given width while preserving its aspect ratio."""
    ratio = image.get_height() / image.get_width()
    return pygame.transform.scale(image, (int(width), int(width * ratio)))


def show_pause(window):
    """Display the pause menu over the frozen game.

    Return "resume", "restart", or "menu".
    """

    clock = pygame.time.Clock()
    center_x, center_y = window.get_rect().center

    # Keep the last game frame as the background.
    frozen_game = window.copy()

    # Dark overlay over the game.
    overlay = pygame.Surface(window.get_size(), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 140))

    # Crop the panel to its visible area, then center it on screen.
    panel = crop_visible(load_image("wooden_frame", (600, 310)))
    panel_rect = panel.get_rect(center=(center_x, center_y))
    pw, ph = panel_rect.size

    # Crop buttons to their visible area, then resize them to the desired width.
    green_base = crop_visible(load_image("green_button", (260, 48)))
    wooden_base = crop_visible(load_image("wooden_button", (260, 48)))

    resume_image = fit_width(green_base, RESUME_WIDTH * pw)
    restart_image = fit_width(wooden_base, BOTTOM_WIDTH * pw)
    menu_image = fit_width(wooden_base, BOTTOM_WIDTH * pw)

    # Create fonts before input handling because each entry stores its font.
    title_font = pygame.font.Font(str(FONTS_DIR / "press_start.ttf"), TITLE_SIZE)
    resume_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), RESUME_FONT_SIZE)
    bottom_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), BOTTOM_FONT_SIZE)

    # Offset lower buttons by half the combined button width and gap.
    side_offset = (BOTTOM_WIDTH + BOTTOM_GAP) / 2 * pw

    resume_y = panel_rect.top + RESUME_Y * ph
    bottom_y = panel_rect.top + BOTTOM_Y * ph

    # Each entry stores its label, return value, image, rectangle, and font.
    entries = [("RESUME", "resume", resume_image, resume_image.get_rect(center=(panel_rect.centerx, resume_y)), resume_font), ("RESTART", "restart", restart_image, restart_image.get_rect(center=(panel_rect.centerx - side_offset, bottom_y)), bottom_font), ("MENU", "menu", menu_image, menu_image.get_rect(center=(panel_rect.centerx + side_offset, bottom_y)), bottom_font),]

    previous_cursor_visibility = pygame.mouse.get_visible()
    pygame.mouse.set_visible(True)

    try:
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    raise SystemExit

                # P, Escape, or Enter resumes the run.
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_p, pygame.K_ESCAPE, pygame.K_RETURN):
                        return "resume"

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for _, action, _, rect, _ in entries:
                        if rect.collidepoint(event.pos):
                            return action

            # Redraw the frozen game, overlay, and panel.
            window.blit(frozen_game, (0, 0))
            window.blit(overlay, (0, 0))
            window.blit(panel, panel_rect)

            # Position the title relative to the panel.
            draw_text(window, "PAUSE", (panel_rect.centerx, panel_rect.top + TITLE_Y * ph), title_font,)

            for label, _, image, rect, font in entries:
                window.blit(image, rect)
                draw_text(window, label, rect.center, font)

            pygame.display.flip()
            clock.tick(60)

    finally:
        if pygame.display.get_init():
            pygame.mouse.set_visible(previous_cursor_visibility)