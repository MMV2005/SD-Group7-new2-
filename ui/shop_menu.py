# Skin shop screen and its interactive image controls.
from functools import lru_cache

import pygame
from ui.coin_counter import draw_coin_counter
from support.shop_settings import SKINS, skin_folder
from settings import ASSETS
from support.sprite_assets import load_frames, load_image

@lru_cache(maxsize=5)
def portrait(skin):
    # Load and cache the portrait for the requested skin.
    filename = SKINS[skin].get("portrait", "portrait.png")
    return load_frames([skin_folder(skin) / filename], (198, 172))[0]

class Arrow:
    # Draw a brass-trimmed wooden arrow whose transparent pixels ignore clicks.
    def __init__(self, center, left=False):
        # Build the arrow from layered polygons so it matches the wooden UI.
        image = pygame.Surface((68, 50), pygame.SRCALPHA)
        for color, points in (
            ("#382212", [(2,13),(35,13),(35,1),(66,24),(66,28),(35,49),(35,38),(2,38)]),
            ("#d59a40", [(4,15),(38,15),(38,6),(62,25),(38,43),(38,35),(4,35)]),
            ("#784016", [(7,18),(41,18),(41,12),(56,25),(41,37),(41,32),(7,32)]),
        ):
            pygame.draw.polygon(image, color, points)
        pygame.draw.line(image, "#f4cf87", (7,16), (38,16), 2)
        pygame.draw.line(image, "#9e6029", (14,24), (44,24), 2)
        pygame.draw.circle(image, "#eac477", (10,25), 2)
        self.image = pygame.transform.flip(image, left, False)
        self.mask = pygame.mask.from_surface(self.image)
        self.rect = self.image.get_rect(center=center)
        self.highlight = self.image.copy()
        self.highlight.fill((30, 24, 12), special_flags=pygame.BLEND_RGB_ADD)

    def hit(self, pos):
        # Ignore transparent pixels so clicks match the visible arrow shape.
        return self.rect.collidepoint(pos) and self.mask.get_at((pos[0] - self.rect.x, pos[1] - self.rect.y))

    def draw(self, window):
        # Highlight the arrow only while the pointer is over an opaque pixel.
        image = self.highlight if self.hit(pygame.mouse.get_pos()) else self.image
        window.blit(image, self.rect)

def show_shop(window, profile, image_menu):
    # Build the shop layout and reusable images before processing input.
    fonts = ASSETS / "fonts"
    font = pygame.font.Font(str(fonts / "tiny5_duo.ttf"), 22)
    title_font = pygame.font.Font(str(fonts / "tiny5_duo.ttf"), 20)
    question_font = pygame.font.Font(str(fonts / "tiny5_duo.ttf"), 72)
    skin_name_font = pygame.font.Font(str(fonts / "tiny5_duo.ttf"), 16)
    small = pygame.font.Font(str(fonts / "tiny5_duo.ttf"), 18)

    # Prepare the shop background, balance display, skin frame, and navigation controls.
    background = load_image(ASSETS / "menu" / "shop_background.png").convert()
    background = pygame.transform.scale(background, window.get_size())
    veil = pygame.Surface(window.get_size(), pygame.SRCALPHA)
    veil.fill((15, 9, 3, 40))
    background.blit(veil, (0, 0))

    coin_source = load_image(ASSETS / "bonus" / "gold_coin.png").convert_alpha()
    coin_icon = pygame.transform.smoothscale(coin_source, (30, 30))
    sign = image_menu("title", (292, 92))
    frame = pygame.Rect(361, 94, 238, 244)
    display = pygame.Rect(371, 103, 218, 182)
    left = Arrow((308, 209), left=True)
    right = Arrow((652, 209))
    buy = pygame.Rect(355, 350, 250, 49)
    equip = pygame.Rect(355, 403, 250, 49)
    back = pygame.Rect(386, 462, 188, 46)
    balance = pygame.Rect(15, 10, 240, 54)
    field = pygame.Rect(704, 476, 168, 42)
    field.midright = (940, 497)
    coin_font = pygame.font.Font(str(fonts / "tiny5_duo.ttf"), 24)
    clock = pygame.time.Clock()
    skins = list(SKINS)
    # Start on the skin currently equipped for the active profile.
    index = skins.index(profile.active_skin)
    code = message = ""
    editing = False

    def label(value, center, face=font, color=(255, 245, 217)):
        # Draw one centered shop label.
        image = face.render(value, True, color)
        window.blit(image, image.get_rect(center=center))

    @lru_cache(maxsize=32)
    def plate(name, size, enabled=True):
        # Cache button art and dim unavailable actions.
        image = image_menu(name, size).copy()
        if not enabled:
            image.fill((145, 145, 145, 255), special_flags=pygame.BLEND_RGBA_MULT)
        return image

    def button(rect, value, enabled=True, green=False, face=font):
        # Draw a shop button with its enabled state and label.
        name = "green_button" if green else "wooden_button"
        window.blit(plate(name, rect.size, enabled), rect)
        label(value, rect.center, face, (255, 245, 217) if enabled else (196, 187, 165))

    while True:
        # Derive the visible shop state from the selected skin and profile.
        skin = skins[index]
        info = SKINS[skin]
        owned = profile.is_skin_available(skin)
        equipped = skin == profile.active_skin
        hidden = info.get("mystery", False) and not owned
        # Redraw the full shop frame so skin changes never leave stale pixels.
        window.blit(background, (0, 0))
        window.blit(sign, sign.get_rect(midtop=(480, 0)))
        # Center the sign optically below the hat.
        heading = title_font.render("SKINS", True, (255, 245, 217))
        ink = heading.get_bounding_rect()
        window.blit(heading, (480 - ink.centerx, 54 - ink.centery))
        window.blit(plate("wooden_button", balance.size), balance)
        # Show the current wallet independently from the selected skin's price.
        draw_coin_counter(window, profile.wallet, balance.center, coin_font, coin_icon)

        # Show either the unlocked portrait or a mystery marker in the preview.
        pygame.draw.rect(window, (48, 26, 18), frame.inflate(8, 8))
        pygame.draw.rect(window, (235, 176, 65), frame)
        pygame.draw.rect(window, (63, 40, 27), frame.inflate(-6, -6))
        legendary = info.get("rarity") == "legendary"
        mystery_background = (166, 119, 43) if legendary else (153, 155, 151)
        pygame.draw.rect(window, mystery_background if hidden else (28, 64, 49), display)
        if hidden:
            mark_color = (255, 221, 130) if legendary else (72, 76, 73)
            label("?", display.center, question_font, mark_color)
        else:
            image = portrait(skin)
            window.blit(image, image.get_rect(center=display.center))
        label("Mystery skin" if hidden else info["name"], (480, 307), skin_name_font)
        label(f"{index + 1} / {len(skins)}", (480, 327), small, (229, 193, 123))
        left.draw(window)
        right.draw(window)
        # Derive purchase labels and enabled states from the profile and skin rules.
        unlock_distance = info.get("unlock_distance")
        can_buy = not owned and unlock_distance is None
        if owned:
            buy_label = "OWNED"
        elif unlock_distance is not None:
            buy_label = f"REACH {unlock_distance:,} M".replace(",", "'")
        else:
            buy_label = f"BUY  {info['price']:,}".replace(",", "'")
        button(buy, buy_label, can_buy, can_buy)
        button(equip, "EQUIPPED" if equipped else "EQUIP", owned and not equipped, owned and not equipped)
        button(back, "MENU")
        admin_label = "Exit admin" if profile.admin else "Admin code"
        if editing:
            # Mask code entry on screen while retaining the actual value for validation.
            admin_label = "*" * len(code) or "Code + Enter"
        button(field, admin_label, green=editing or profile.admin, face=small)
        if message:
            image = font.render(message, True, (255, 244, 212))
            rect = image.get_rect(midbottom=(480, 538))
            pygame.draw.rect(window, (40, 30, 20), rect.inflate(18, 3))
            window.blit(image, rect)
        pygame.display.flip()

        # Route input to navigation, purchases, equipment, and admin-code entry.
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            direction = 0
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Route clicks to admin controls, navigation, equipment, and purchases.
                editing = field.collidepoint(event.pos) and not profile.admin
                if field.collidepoint(event.pos) and profile.admin:
                    profile.disable_admin_mode()
                    index = skins.index(profile.active_skin)
                    message = "Player mode"
                    continue
                if back.collidepoint(event.pos):
                    return
                if left.hit(event.pos):
                    direction = -1
                elif right.hit(event.pos):
                    direction = 1
                elif equip.collidepoint(event.pos):
                    profile.equip_skin(skins[index])
                    message = ""
                elif buy.collidepoint(event.pos):
                    message = profile.buy_skin(skins[index])
            elif event.type == pygame.KEYDOWN:
                # Escape cancels code entry first; otherwise it returns to the menu.
                if event.key == pygame.K_ESCAPE:
                    if editing:
                        code = ""
                        editing = False
                        continue
                    return
                if editing:
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        # Validate the completed code through the profile's persistence layer.
                        message = profile.unlock_admin_mode(code)
                        editing = False
                        code = ""
                    elif event.key == pygame.K_BACKSPACE:
                        code = code[:-1]
                    elif event.unicode.isprintable() and len(code) < 16:
                        # Restrict the input to printable characters and a fixed maximum length.
                        code += event.unicode
                elif event.key == pygame.K_a and not profile.admin:
                    editing = True
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    direction = -1 if event.key == pygame.K_LEFT else 1
            if direction:
                # Wrap around at either end of the skin catalog.
                index = (index + direction) % len(skins)
                message = ""
        clock.tick(60)
