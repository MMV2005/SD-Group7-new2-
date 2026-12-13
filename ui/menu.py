# Main menu, rules screen, and shared menu drawing helpers.
import pygame
from pathlib import Path
from collections import deque
from functools import lru_cache
from ui.coin_counter import draw_coin_counter
from ui.shop_menu import show_shop
from support.save_data import Profile
from support.sprite_assets import resolve_image_path

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
MENU_ASSETS_DIR = ASSETS_DIR / "menu"
FONTS_DIR = ASSETS_DIR / "fonts"

def crop_transparent_margins(image):
    # Crop an image to its visible pixels when it has a non-empty alpha bound.
    bounds = image.get_bounding_rect()
    if bounds.width and bounds.height:
        return image.subsurface(bounds).copy()
    return image

def scale_image(image, factor):
    # Resize an image while keeping both dimensions at least one pixel.
    width = max(1, round(image.get_width() * factor))
    height = max(1, round(image.get_height() * factor))
    return pygame.transform.scale(image, (width, height))

def remove_outer_black_background(image):
    # Make connected black border pixels transparent without removing enclosed artwork.
    # Limit the number of pixels to examine.
    factor = min(1, 800 / max(image.get_size()))
    image = scale_image(image, factor)
    width, height = image.get_size()

    # Start from all four edges of the image.
    pixels = deque()
    # Seed the queue with every border pixel so only connected outer black is removed.
    for x in range(width):
        pixels.append((x, 0))
        pixels.append((x, height - 1))
    for y in range(height):
        pixels.append((0, y))
        pixels.append((width - 1, y))

    # Flood-fill only the outer region so internal dark details remain untouched.
    visited = set()
    while pixels:
        x, y = pixels.popleft()
        if not (0 <= x < width and 0 <= y < height):
            continue
        if (x, y) in visited:
            continue
        visited.add((x, y))

        red, green, blue, alpha = image.get_at((x, y))
        # Treat transparent and near-black pixels as part of the outer background.
        if alpha == 0 or max(red, green, blue) <= 18:
            image.set_at((x, y), (0, 0, 0, 0))
            pixels.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1),))

    return crop_transparent_margins(image)

@lru_cache(maxsize=32)
def load_image(name, size, remove_black=False):
    # Load an image and fit it inside the requested area.
    # Resolve the source asset, crop its padding, and optionally remove its outer black.
    path = resolve_image_path(MENU_ASSETS_DIR / f"{name}.png")
    image = pygame.image.load(str(path)).convert_alpha()
    image = crop_transparent_margins(image)

    if remove_black:
        image = remove_outer_black_background(image)

    # Preserve the image ratio while fitting it inside the target surface.
    target_width, target_height = size
    factor = min(target_width / image.get_width(), target_height / image.get_height(),)
    image = scale_image(image, factor)

    result = pygame.Surface(size, pygame.SRCALPHA)
    result.blit(image, image.get_rect(center=result.get_rect().center))
    return result

@lru_cache(maxsize=32)
def load_rule_icon(path, size):
    # Load a rules-screen icon and center it inside a fixed-size canvas.
    # Keep every rules icon in a consistent cell regardless of source dimensions.
    image = pygame.image.load(str(ASSETS_DIR / path)).convert_alpha()
    image = crop_transparent_margins(image)
    factor = min(size[0] / image.get_width(), size[1] / image.get_height())
    image = scale_image(image, factor)
    result = pygame.Surface(size, pygame.SRCALPHA)
    result.blit(image, image.get_rect(center=result.get_rect().center))
    return result

def draw_text(window, message, center, font, color=(255, 245, 220)):
    # Render text centered at a screen coordinate.
    rendered_text = font.render(str(message), True, color)
    window.blit(rendered_text, rendered_text.get_rect(center=center))

def draw_left_text(window, message, position, font):
    # Render text aligned to a left edge and vertically centered.
    rendered_text = font.render(str(message), True, (255, 245, 220))
    window.blit(rendered_text, (position[0], position[1] - rendered_text.get_height() // 2),)

def show_menu(window, high_score=0, last_score=None, sound_enabled=True, coins=0, profile=None):
    # Display the main menu and its subpages in a 960 × 540 window.

    # Load fonts and menu content once before entering the input loop.
    clock = pygame.time.Clock()

    content_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 22)
    rules_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 18)
    item_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 14)
    description_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 13)
    scroll_hint_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 11)
    title_font = pygame.font.Font(str(FONTS_DIR / "press_start.ttf"), 20)
    button_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 24)
    small_button_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 14)

    # Pair each rules description with the asset used to illustrate it.
    rule_entries = [("FENCE", "Ground barrier in the meadow; fly over it to avoid a collision.", "obstacles/fence_0.png"),
                    ("ROCKS", "Cave rocks can block the floor, ceiling, or middle of the path.", "obstacles/rock_spike_up.png"),
                    ("BARREL", "Bounces off the floor in the meadow and pub; jump over it.", "obstacles/wooden_barrel.png"),
                    ("GOOSE", "A meadow hazard that flies across your path; avoid contact.", "goose/goose_0.png"),
                    ("RED GOOSE", "Appears after 450 m and follows your height until it passes.", "goose/red_goose_0.png"),
                    ("BAT", "A cave hazard that moves up and down as it crosses the screen.", "bats/bat_1.png"),
                    ("MUG HAZARD", "A spinning pub mug arcs downward after launch; avoid it.", "bonus/beer_mug.png"),
                    ("CANNON", "Pub launcher: a horizontal beam fires after a brief warning.", "shooters/bear_launcher.png"),
                    ("FLAME", "Cave launcher: avoid its horizontal fire beam while it is active.", "shooters/dragon_head.png"),
                    ("COIN", "Adds 1 coin to your run total; an active beer makes it 2.", "bonus/gold_coin.png"),
                    ("BEER PICKUP", "Pub only, doubles collected coins and inverts gravity for 6s.", "bonus/guinness_pint.png"),
                    ("GOLD POT", "Collect 3 in the meadow, pub, or cave to unlock Gold City.", "bonus/pot_of_gold.png"),
                    ("CLOVER", "Collect, then press C to activate a 5 s shield; recollect to refresh.", "bonus/clover.png"),
                    ("MAGNET", "Attracts nearby coins for 6 s; recollect to refresh.", "bonus/magnet.png"),]
    rendered_rule_entries = [(name, description, load_rule_icon(path, (34, 30))) for name, description, path in rule_entries]

    # Prepare reusable menu art, panels, and button hitboxes.
    background = load_image("background", (960, 540))
    title = load_image("title", (540, 170))
    green_button = load_image("green_button", (350, 54))
    wooden_button = load_image("wooden_button", (350, 54))
    small_button = load_image("wooden_button", (180, 38))
    coin_source = pygame.image.load(str(ASSETS_DIR / "bonus" / "gold_coin.png")).convert_alpha()
    coin_icon = pygame.transform.smoothscale(coin_source, (30, 30))
    coin_panel = load_image("wooden_button", (240, 54))

    # Darken the background to make the text easier to read.
    overlay = pygame.Surface((960, 540), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 110))

    # Define page navigation, scrolling limits, and reusable score-screen art.
    buttons = [("PLAY", pygame.Rect(305, 235, 350, 54)), ("HIGH SCORE", pygame.Rect(305, 298, 350, 54)), ("RULES AND CONTROLS", pygame.Rect(305, 361, 350, 54)), ("SHOP", pygame.Rect(305, 424, 350, 54))]
    back_button_rect = pygame.Rect(305, 424, 350, 54)
    sound_button_rect = pygame.Rect(20, 490, 180, 38)
    page = "home"
    rules_scroll = 0
    rules_visible_rows = 4
    rules_row_height = 36
    # Clamp scrolling so the final page always contains a full viewport of entries.
    max_rules_scroll = max(0, len(rendered_rule_entries) - rules_visible_rows)
    high_score_frame = load_image("wooden_frame", (560, 190))
    high_score_clover = load_rule_icon("bonus/clover.png", (26, 26))
    high_score_font = pygame.font.Font(str(FONTS_DIR / "tiny5_duo.ttf"), 36)

    def draw_button(message, rectangle, image):
        # Keep labels centered and adapt long labels to the smaller button font.
        window.blit(image, rectangle)

        # Use smaller text for the rules and sound buttons.
        selected_font = (small_button_font if message == "RULES AND CONTROLS" or message.startswith("SOUND:") else button_font)

        draw_text(window, message, rectangle.center, selected_font)

    def draw_rules():
        # Clip the visible rules to a fixed viewport and draw its scroll indicator.
        panel = pygame.Rect(80, 215, 800, 195)
        pygame.draw.rect(window, (45, 25, 15), panel)
        viewport = pygame.Rect(94, 237, 772, 148)
        draw_left_text(window, "GAME OBJECTS", (viewport.left, 225), rules_font)
        scroll_hint = scroll_hint_font.render("SCROLL: WHEEL / UP-DOWN", True, (255, 245, 220),)
        window.blit(scroll_hint, (panel.right - 12 - scroll_hint.get_width(), 225 - scroll_hint.get_height() // 2),)

        pygame.draw.rect(window, (34, 22, 16), viewport)
        visible_entries = rendered_rule_entries[rules_scroll:rules_scroll + rules_visible_rows]
        for index, (name, description, icon) in enumerate(visible_entries):
            row = pygame.Rect(viewport.left + 2, viewport.top + index * rules_row_height + 1, viewport.width - 14, rules_row_height - 2,)
            pygame.draw.rect(window, (51, 32, 22), row)
            center_y = row.centery
            window.blit(icon, icon.get_rect(midleft=(row.left + 7, center_y)))
            draw_left_text(window, name, (row.left + 49, center_y), item_font)
            draw_left_text(window, description, (row.left + 160, center_y), description_font,)

        track = pygame.Rect(viewport.right - 7, viewport.top, 3, viewport.height)
        pygame.draw.rect(window, (105, 78, 57), track)
        thumb_height = max(18, round(viewport.height * rules_visible_rows / len(rendered_rule_entries)),)
        thumb_range = track.height - thumb_height
        thumb_top = track.top + round(thumb_range * rules_scroll / max(1, max_rules_scroll))
        pygame.draw.rect(window, (238, 196, 123), pygame.Rect(track.left - 1, thumb_top, track.width + 2, thumb_height),)

        draw_text(window, "SPACE: Hold to rise; release to fall. P: Pause / resume. ESC: Quit.", (panel.centerx, 400), item_font,)

    # Keep the mouse available in menus, then restore its previous state on exit.
    previous_cursor_visibility = pygame.mouse.get_visible()
    pygame.mouse.set_visible(True)

    try:
        while True:
            # Handle menu navigation, scrolling, sound, and button selection.
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    raise SystemExit

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        # Escape exits from the home page and returns from subpages.
                        if page == "home":
                            pygame.quit()
                            raise SystemExit
                        page = "home"

                    if event.key == pygame.K_RETURN and page == "home":
                        return sound_enabled

                    if page == "RULES AND CONTROLS" and event.key in (pygame.K_UP, pygame.K_DOWN):
                        # Move by one rule entry and keep the index within the list.
                        direction = -1 if event.key == pygame.K_UP else 1
                        rules_scroll = max(0, min(max_rules_scroll, rules_scroll + direction),)

                if event.type == pygame.MOUSEWHEEL and page == "RULES AND CONTROLS":
                    # Mouse-wheel and arrow-key input share the same bounded scroll state.
                    rules_scroll = max(0, min(max_rules_scroll, rules_scroll - event.y),)

                if (event.type == pygame.MOUSEBUTTONDOWN and page == "RULES AND CONTROLS" and event.button in (4, 5)):
                    direction = -1 if event.button == 4 else 1
                    rules_scroll = max(0, min(max_rules_scroll, rules_scroll + direction),)

                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if sound_button_rect.collidepoint(event.pos):
                        # Persist sound preference when a profile is available.
                        sound_enabled = not sound_enabled
                        if profile is not None:
                            profile.set_sound_enabled(sound_enabled)
                        if pygame.mixer.get_init():
                            # Keep menu music in sync with the same mute toggle.
                            pygame.mixer.music.set_volume(1.0 if sound_enabled else 0.0)

                    elif page == "home":
                        # Dispatch the selected home-page action.
                        for label, rectangle in buttons:
                            if rectangle.collidepoint(event.pos):
                                if label == "PLAY":
                                    return sound_enabled
                                if label == "SHOP":
                                    if profile is None:
                                        # Load a profile if the menu was opened without one.
                                        profile = Profile()
                                    show_shop(window, profile, load_image)
                                    break
                                page = label
                                if page == "RULES AND CONTROLS":
                                    rules_scroll = 0
                                break

                    elif back_button_rect.collidepoint(event.pos):
                        page = "home"

            # Redraw the full menu each frame, then draw the active page and controls.
            window.fill((0, 0, 0))
            window.blit(background, (0, 0))
            window.blit(overlay, (0, 0))
            window.blit(title, (210, 40))
            draw_text(window, "LEPRECHAUN", (480, 125), title_font)
            draw_text(window, "ESCAPE", (480, 155), title_font)
            # Draw the wooden panel behind the coin counter.
            window.blit(coin_panel, (15, 10))

            # Keep the coin amount and icon centered as one counter.
            draw_coin_counter(window, profile.wallet if profile else coins, (135, 37), button_font, coin_icon,)

            if page == "home":
                # Show navigation controls and the previous run's score.
                for label, rectangle in buttons:
                    draw_button(label, rectangle, green_button if label == "PLAY" else wooden_button)

                if last_score is not None:
                    draw_text(window, f"LAST SCORE: {last_score}", (window.get_width() // 2, 510), button_font,)

            else:
                if page == "HIGH SCORE":
                    # Draw the best score inside its dedicated decorative frame.
                    frame_rect = high_score_frame.get_rect(center=(480, 310))
                    window.blit(high_score_frame, frame_rect)
                    draw_text(window, "HIGH SCORE", (480, 260), content_font)

                    score_box = pygame.Rect(320, 282, 320, 58)
                    pygame.draw.rect(window, (42, 24, 14), score_box, border_radius=8)
                    pygame.draw.rect(window, (238, 181, 82), score_box, width=3, border_radius=8)
                    score_text = f"{high_score:,}".replace(",", "'")
                    score_surface = high_score_font.render(score_text, True, (255, 220, 123))
                    if score_surface.get_width() > 230:
                        # Fit unusually large scores inside the framed display.
                        scaled_height = round(score_surface.get_height() * 230 / score_surface.get_width())
                        score_surface = pygame.transform.smoothscale(score_surface, (230, scaled_height))
                    window.blit(high_score_clover, high_score_clover.get_rect(center=(344, score_box.centery)),)
                    window.blit(high_score_clover, high_score_clover.get_rect(center=(616, score_box.centery)),)
                    window.blit(score_surface, score_surface.get_rect(center=score_box.center),)
                    draw_text(window, "PERSONAL BEST", (480, 365), small_button_font,)
                elif page == "RULES AND CONTROLS":
                    draw_rules()

                draw_button("BACK", back_button_rect, wooden_button)

            draw_button("SOUND: " + ("ON" if sound_enabled else "OFF"), sound_button_rect, small_button)
            pygame.display.flip()
            clock.tick(60)

    finally:
        if pygame.display.get_init():
            pygame.mouse.set_visible(previous_cursor_visibility)
