import pygame


CREAM = (255, 242, 216)
MUTED = (188, 185, 176)
GOLD = (255, 185, 85)
TOMATO = (248, 103, 90)
PANEL = (22, 24, 39)


def draw_text(
    surface: pygame.Surface,
    text: str,
    position: tuple[int, int],
    size: int,
    color: tuple[int, int, int] = CREAM,
    *,
    center: bool = False,
) -> pygame.Rect:
    font = pygame.font.Font(None, size)
    rendered = font.render(text, True, color)
    rect = rendered.get_rect()
    if center:
        rect.center = position
    else:
        rect.topleft = position
    surface.blit(rendered, rect)
    return rect


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    *,
    fill: tuple[int, int, int] = PANEL,
    border: tuple[int, int, int] = (91, 83, 87),
    radius: int = 18,
) -> None:
    pygame.draw.rect(surface, fill, rect, border_radius=radius)
    pygame.draw.rect(surface, border, rect, width=2, border_radius=radius)
