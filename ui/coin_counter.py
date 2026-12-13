# Helpers for formatting and drawing a compact coin balance.
import pygame

def format_coin_count(amount):
    # Format totals with the game's apostrophe thousands separator.
    return f"{amount:,}".replace(",", "'")

def draw_coin_counter(surface, amount, center, font, icon, color=(255, 245, 217), spacing=6, max_width=None, shadow_color=None,):
    # Draw the icon and amount as one centered group, scaling to fit if needed.
    # Render text before calculating the combined width of the counter.
    text = font.render(format_coin_count(amount), True, color)
    # Keep a matching shadow surface so it can be resized with the text.
    shadow = (font.render(format_coin_count(amount), True, shadow_color) if shadow_color is not None else None)
    if max_width is not None:
        # Scale the icon first, then reserve the remaining space for the amount.
        max_icon_width = max(1, max_width // 3)
        if icon.get_width() > max_icon_width:
            scale = max_icon_width / icon.get_width()
            icon = pygame.transform.smoothscale(icon, (max_icon_width, max(1, round(icon.get_height() * scale))),)
        spacing = min(spacing, max(0, max_width - icon.get_width() - 1))
        max_text_width = max(1, max_width - icon.get_width() - spacing)
        if text.get_width() > max_text_width:
            # Scale both text layers together to preserve the outline alignment.
            scale = max_text_width / text.get_width()
            size = (max_text_width, max(1, round(text.get_height() * scale)),)
            text = pygame.transform.smoothscale(text, size)
            # Draw the shadow first, then the foreground text and coin icon.
            if shadow is not None:
                shadow = pygame.transform.smoothscale(shadow, size)

    # Position text, optional shadow, and icon around the requested center point.
    group_width = text.get_width() + spacing + icon.get_width()
    left = center[0] - group_width // 2
    text_top = center[1] - text.get_height() // 2
    icon_rect = icon.get_rect(midleft=(left + text.get_width() + spacing, center[1]))
    if shadow is not None:
        surface.blit(shadow, (left + 1, text_top + 1))
    surface.blit(text, (left, text_top))
    surface.blit(icon, icon_rect)
