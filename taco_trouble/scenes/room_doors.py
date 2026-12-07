from __future__ import annotations

import textwrap
from collections.abc import Sequence

import pygame

from taco_trouble.game.world import DoorKind, DoorOption
from taco_trouble.ui import CREAM, GOLD, MUTED, TOMATO, draw_panel, draw_text

DOOR_FRAME = (80, 99, 112)
DOOR_PANEL = (27, 38, 49)
DOOR_OPENING = (5, 9, 17)
DOOR_COLORS = {
    DoorKind.COMBAT: TOMATO,
    DoorKind.BOSS: (246, 85, 100),
    DoorKind.ABILITY: (87, 181, 255),
    DoorKind.DRAFT: (176, 120, 255),
    DoorKind.TREASURE: GOLD,
}


def draw_room_doors(
    surface: pygame.Surface,
    door_rects: tuple[pygame.Rect, ...],
    accent_color: tuple[int, int, int],
    options: Sequence[DoorOption] = (),
    opening_index: int | None = None,
    opening_progress: float = 0.0,
) -> None:
    width, height = surface.get_size()
    if options:
        heading_y = max(184, door_rects[2].bottom + 16)
        draw_text(surface, "RUTAS DISPONIBLES", (width // 2, heading_y), 32, GOLD, center=True)

    for index, trigger in enumerate(door_rects):
        option = options[index] if index < len(options) else None
        color = _option_color(option, accent_color)
        progress = opening_progress if index == opening_index else 0.0
        _draw_door(
            surface,
            trigger,
            color,
            option is not None,
            progress,
            vertical=index == 2,
        )
        if option is not None:
            _draw_option_card(surface, trigger, index, option, color, width)

    if options:
        prompt = pygame.Rect(width // 2 - 280, height - 57, 560, 46)
        draw_panel(surface, prompt, fill=(9, 14, 23), border=(79, 91, 103), radius=14)
        message = (
            "PUERTA ABRIÉNDOSE..."
            if opening_index is not None
            else "CAMINA HASTA UNA DE LAS TRES PUERTAS"
        )
        draw_text(surface, message, prompt.center, 19, CREAM, center=True)


def _option_color(
    option: DoorOption | None,
    accent_color: tuple[int, int, int],
) -> tuple[int, int, int]:
    return DOOR_COLORS[option.kind] if option is not None else accent_color


def _draw_door(
    surface: pygame.Surface,
    trigger: pygame.Rect,
    color: tuple[int, int, int],
    unlocked: bool,
    progress: float,
    *,
    vertical: bool,
) -> None:
    door = trigger.inflate(-30, -18)
    pygame.draw.rect(surface, DOOR_FRAME, door, border_radius=12)
    inner = door.inflate(-8, -8)
    pygame.draw.rect(surface, DOOR_OPENING, inner, border_radius=8)
    _draw_sliding_panels(surface, inner, color, unlocked, progress, vertical=vertical)
    indicator = color if unlocked else (222, 91, 83)
    for offset in (-12, 0, 12):
        pygame.draw.circle(
            surface,
            indicator if offset == 0 else DOOR_FRAME,
            (door.centerx + offset, door.top + 10),
            3,
        )


def _draw_sliding_panels(
    surface: pygame.Surface,
    inner: pygame.Rect,
    color: tuple[int, int, int],
    unlocked: bool,
    progress: float,
    *,
    vertical: bool,
) -> None:
    if vertical:
        half_height = inner.height // 2
        slide = round(half_height * progress) if unlocked else 0
        panels = (
            pygame.Rect(inner.x, inner.y, inner.width, max(0, half_height - slide)),
            pygame.Rect(
                inner.x,
                inner.centery + slide,
                inner.width,
                max(0, inner.bottom - inner.centery - slide),
            ),
        )
    else:
        half_width = inner.width // 2
        slide = round(half_width * progress) if unlocked else 0
        panels = (
            pygame.Rect(inner.x, inner.y, max(0, half_width - slide), inner.height),
            pygame.Rect(
                inner.centerx + slide,
                inner.y,
                max(0, inner.right - inner.centerx - slide),
                inner.height,
            ),
        )
    for panel in panels:
        if panel.width == 0:
            continue
        pygame.draw.rect(surface, DOOR_PANEL, panel, border_radius=4)
        pygame.draw.rect(surface, color if unlocked else DOOR_FRAME, panel, 2, border_radius=4)
        pygame.draw.line(
            surface,
            DOOR_FRAME,
            (panel.centerx, panel.y + 12),
            (panel.centerx, panel.bottom - 12),
            2,
        )


def _draw_option_card(
    surface: pygame.Surface,
    trigger: pygame.Rect,
    index: int,
    option: DoorOption,
    color: tuple[int, int, int],
    width: int,
) -> None:
    if index == 2:
        label_x = width // 2
        card = pygame.Rect(label_x - 142, trigger.bottom + 58, 284, 112)
        label = "FRENTE"
    else:
        label_x = 170 if index == 0 else width - 170
        card = pygame.Rect(label_x - 142, trigger.top - 126, 284, 112)
        label = "IZQUIERDA" if index == 0 else "DERECHA"
    draw_panel(surface, card, fill=(9, 15, 25), border=color, radius=14)
    draw_text(surface, f"PUERTA {label}", (label_x, card.y + 17), 15, color, center=True)
    draw_text(surface, option.room.name, (label_x, card.y + 40), 18, CREAM, center=True)
    category = {
        DoorKind.COMBAT: "COMBATE",
        DoorKind.BOSS: "JEFE",
        DoorKind.ABILITY: "MEJORA",
        DoorKind.DRAFT: "ELIGE 1 DE 3",
        DoorKind.TREASURE: "TESORO",
    }[option.kind]
    draw_text(surface, category, (label_x, card.y + 61), 14, color, center=True)
    for line_index, line in enumerate(textwrap.wrap(option.description, width=38)[:2]):
        draw_text(
            surface,
            line,
            (label_x, card.y + 82 + line_index * 15),
            13,
            MUTED,
            center=True,
        )
