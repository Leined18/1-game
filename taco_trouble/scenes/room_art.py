from __future__ import annotations

import pygame

from taco_trouble.game.world import RoomTheme
from taco_trouble.ui import GOLD, MUTED, draw_panel, draw_text


def build_room_background(
    size: tuple[int, int],
    room: RoomTheme,
    rooms_completed: int,
    rooms_total: int,
) -> pygame.Surface:
    surface = pygame.Surface(size)
    _draw_hull(surface, room)
    _draw_floor(surface, room)
    _draw_room_feature(surface, room)
    _draw_route_map(surface, rooms_completed, rooms_total)
    return surface


def _draw_hull(surface: pygame.Surface, room: RoomTheme) -> None:
    width, height = surface.get_size()
    floor_top = height - 110
    surface.fill(room.wall_color)
    band_height = 28
    for y in range(0, floor_top, band_height):
        shade = 0.18 * y / floor_top
        color = tuple(round(channel * (1 - shade)) for channel in room.wall_color)
        pygame.draw.rect(
            surface,
            color,
            pygame.Rect(0, y, width, min(band_height, floor_top - y)),
        )

    pygame.draw.rect(surface, (8, 13, 22), pygame.Rect(0, 0, width, 34))
    pygame.draw.line(surface, room.accent_color, (0, 36), (width, 36), 3)
    panel_color = tuple(min(255, channel + 11) for channel in room.wall_color)
    for panel_x in range(28, width - 94, 120):
        panel = pygame.Rect(panel_x, 68, 96, 92)
        pygame.draw.rect(surface, panel_color, panel, border_radius=9)
        pygame.draw.rect(surface, (75, 88, 98), panel, 2, border_radius=9)
        pygame.draw.line(
            surface,
            room.accent_color,
            (panel.left + 12, panel.top + 13),
            (panel.left + 36, panel.top + 13),
            3,
        )
        pygame.draw.circle(surface, room.accent_color, (panel.right - 13, panel.top + 14), 3)

    for rib_x in (12, width - 16):
        pygame.draw.rect(surface, (12, 20, 29), pygame.Rect(rib_x, 40, 5, floor_top - 45))
        pygame.draw.line(surface, (78, 91, 101), (rib_x, 40), (rib_x, floor_top - 5), 2)

    _draw_wall_panels(surface, room)


def _draw_wall_panels(surface: pygame.Surface, room: RoomTheme) -> None:
    width, _ = surface.get_size()
    panel_fill = tuple(max(0, channel - 5) for channel in room.wall_color)
    accent_glow = tuple(channel // 2 for channel in room.accent_color)
    for index, panel_x in enumerate(range(38, width - 130, 180)):
        panel = pygame.Rect(panel_x, 192, 142, 128)
        pygame.draw.rect(surface, panel_fill, panel, border_radius=12)
        pygame.draw.rect(surface, (67, 82, 91), panel, 2, border_radius=12)
        pygame.draw.line(
            surface,
            accent_glow,
            (panel.left + 12, panel.top + 14),
            (panel.right - 12, panel.top + 14),
            2,
        )
        for vent in range(3):
            vent_y = panel.top + 36 + vent * 19
            pygame.draw.line(
                surface,
                (49, 66, 75),
                (panel.left + 14, vent_y),
                (panel.right - 14, vent_y),
                3,
            )
        if index % 2 == 0:
            pygame.draw.circle(surface, room.accent_color, (panel.right - 16, panel.bottom - 15), 3)


def _draw_floor(surface: pygame.Surface, room: RoomTheme) -> None:
    width, height = surface.get_size()
    floor_top = height - 110
    pygame.draw.rect(surface, room.floor_color, pygame.Rect(0, floor_top, width, 110))
    pygame.draw.line(surface, (96, 106, 112), (0, floor_top), (width, floor_top), 3)

    seam_color = tuple(min(255, channel + 18) for channel in room.floor_color)
    for x in range(0, width, 100):
        pygame.draw.line(surface, seam_color, (x, floor_top + 2), (x - 72, height), 2)
    for row in range(1, 4):
        y = floor_top + row * 25
        pygame.draw.line(surface, seam_color, (0, y), (width, y), 1)

    lane_color = tuple(min(255, channel + 12) for channel in room.floor_color)
    pygame.draw.line(surface, lane_color, (width // 2, floor_top), (width // 2, height), 2)
    pygame.draw.line(surface, lane_color, (width // 2 - 120, floor_top), (width // 2 - 180, height), 1)
    pygame.draw.line(surface, lane_color, (width // 2 + 120, floor_top), (width // 2 + 180, height), 1)


def _draw_room_feature(surface: pygame.Surface, room: RoomTheme) -> None:
    features = {
        "bridge": _draw_bridge,
        "galley": _draw_galley,
        "engine": _draw_engine,
        "cargo": _draw_cargo,
        "medbay": _draw_medbay,
        "vault": _draw_vault,
        "boss": _draw_boss_room,
        "ability": _draw_ability_lab,
        "draft": _draw_tactical_room,
    }
    feature = features.get(room.key)
    if feature is not None:
        feature(surface, room.accent_color)


def _draw_bridge(surface: pygame.Surface, accent: tuple[int, int, int]) -> None:
    width, _ = surface.get_size()
    window = pygame.Rect(width // 2 - 208, 52, 416, 106)
    pygame.draw.rect(surface, (8, 17, 34), window, border_radius=18)
    pygame.draw.rect(surface, (93, 139, 173), window, 3, border_radius=18)
    pygame.draw.line(surface, accent, (window.left + 12, window.bottom - 13), (window.right - 12, window.bottom - 13), 2)
    for index in range(22):
        x = window.left + 18 + index * 17
        y = window.top + 14 + (index * 29 % 68)
        pygame.draw.circle(surface, (190, 218, 255), (x, y), 1 + index % 2)
    _draw_console(surface, pygame.Rect(65, 274, 205, 56), accent)
    _draw_console(surface, pygame.Rect(width - 270, 274, 205, 56), accent)


def _draw_console(surface: pygame.Surface, rect: pygame.Rect, accent: tuple[int, int, int]) -> None:
    pygame.draw.rect(surface, (13, 24, 34), rect, border_radius=12)
    pygame.draw.rect(surface, (85, 104, 112), rect, 2, border_radius=12)
    pygame.draw.line(surface, accent, (rect.left + 14, rect.top + 14), (rect.right - 14, rect.top + 14), 3)
    for index in range(4):
        pygame.draw.circle(surface, accent, (rect.left + 24 + index * 18, rect.bottom - 14), 3)


def _draw_galley(surface: pygame.Surface, accent: tuple[int, int, int]) -> None:
    width, _ = surface.get_size()
    for shelf_x in (42, width - 250):
        shelf = pygame.Rect(shelf_x, 215, 208, 118)
        pygame.draw.rect(surface, (24, 22, 30), shelf, border_radius=10)
        pygame.draw.rect(surface, (104, 78, 67), shelf, 3, border_radius=10)
        for shelf_y in (shelf.top + 39, shelf.top + 78):
            pygame.draw.line(surface, (157, 111, 77), (shelf.left + 8, shelf_y), (shelf.right - 8, shelf_y), 4)
        for index, color in enumerate(((226, 105, 78), (241, 185, 87), accent, (225, 214, 181))):
            x = shelf.left + 28 + index * 43
            pygame.draw.ellipse(surface, color, pygame.Rect(x, shelf.top + 14, 23, 16))
            pygame.draw.rect(surface, (86, 59, 49), pygame.Rect(x + 7, shelf.top + 24, 10, 13))

    _draw_counter(surface, pygame.Rect(40, 360, 232, 46), accent)
    _draw_counter(surface, pygame.Rect(width - 272, 360, 232, 46), accent)


def _draw_counter(surface: pygame.Surface, rect: pygame.Rect, accent: tuple[int, int, int]) -> None:
    pygame.draw.rect(surface, (28, 27, 35), rect, border_radius=8)
    pygame.draw.rect(surface, (127, 91, 68), rect, 3, border_radius=8)
    pygame.draw.line(surface, accent, (rect.left + 12, rect.top + 10), (rect.right - 12, rect.top + 10), 2)


def _draw_engine(surface: pygame.Surface, accent: tuple[int, int, int]) -> None:
    width, _ = surface.get_size()
    center = (width // 2, 340)
    pygame.draw.line(surface, (85, 68, 76), (center[0], 38), (center[0], 244), 16)
    pygame.draw.circle(surface, (14, 20, 32), center, 92)
    pygame.draw.circle(surface, accent, center, 76, 5)
    pygame.draw.circle(surface, (255, 227, 158), center, 49, 2)
    pygame.draw.circle(surface, (255, 166, 72), center, 29)
    pygame.draw.circle(surface, (255, 224, 153), center, 13)
    for pipe_x in (82, width - 82):
        pygame.draw.line(surface, (108, 89, 84), (pipe_x, 175), (pipe_x, 426), 12)
        pygame.draw.line(surface, accent, (pipe_x, 210), (pipe_x, 270), 3)


def _draw_cargo(surface: pygame.Surface, accent: tuple[int, int, int]) -> None:
    width, _ = surface.get_size()
    crates = (
        pygame.Rect(42, 244, 104, 90),
        pygame.Rect(146, 286, 122, 102),
        pygame.Rect(width - 152, 238, 110, 96),
        pygame.Rect(width - 270, 302, 118, 86),
    )
    for crate in crates:
        pygame.draw.rect(surface, (44, 58, 57), crate, border_radius=7)
        pygame.draw.rect(surface, (126, 145, 119), crate, 3, border_radius=7)
        pygame.draw.line(surface, accent, crate.topleft, crate.bottomright, 3)
        pygame.draw.line(surface, accent, crate.topright, crate.bottomleft, 3)


def _draw_medbay(surface: pygame.Surface, accent: tuple[int, int, int]) -> None:
    width, _ = surface.get_size()
    for pod_x in (55, width - 170):
        pod = pygame.Rect(pod_x, 208, 112, 166)
        pygame.draw.rect(surface, (15, 32, 39), pod, border_radius=28)
        pygame.draw.rect(surface, accent, pod, 3, border_radius=28)
        pygame.draw.ellipse(surface, (40, 84, 89), pygame.Rect(pod.x + 14, pod.y + 16, 84, 96))
        pygame.draw.line(surface, (132, 220, 216), (pod.centerx, pod.y + 42), (pod.centerx, pod.y + 82), 5)
        pygame.draw.line(surface, (132, 220, 216), (pod.centerx - 20, pod.y + 62), (pod.centerx + 20, pod.y + 62), 5)
        pygame.draw.rect(surface, (82, 110, 112), pygame.Rect(pod.x + 24, pod.bottom - 29, 64, 8), border_radius=4)


def _draw_vault(surface: pygame.Surface, accent: tuple[int, int, int]) -> None:
    width, _ = surface.get_size()
    for vault_x in (48, width - 230):
        locker = pygame.Rect(vault_x, 222, 182, 152)
        pygame.draw.rect(surface, (43, 31, 25), locker, border_radius=14)
        pygame.draw.rect(surface, accent, locker, 3, border_radius=14)
        pygame.draw.rect(surface, (91, 60, 35), pygame.Rect(locker.x + 13, locker.y + 15, 156, 17), border_radius=7)
        pygame.draw.circle(surface, (255, 225, 150), locker.center, 13, 3)
        pygame.draw.line(surface, accent, (locker.left + 18, locker.bottom - 22), (locker.right - 18, locker.bottom - 22), 3)


def _draw_boss_room(surface: pygame.Surface, accent: tuple[int, int, int]) -> None:
    width, _ = surface.get_size()
    altar = pygame.Rect(width // 2 - 150, 265, 300, 112)
    pygame.draw.ellipse(surface, (27, 16, 24), altar)
    pygame.draw.ellipse(surface, accent, altar, 5)
    pygame.draw.ellipse(surface, (110, 50, 45), pygame.Rect(altar.x + 52, altar.y + 16, 196, 74))
    pygame.draw.ellipse(surface, (191, 91, 61), pygame.Rect(altar.x + 82, altar.y + 30, 136, 45), 3)
    for side in (-1, 1):
        torch = (width // 2 + side * 235, 285)
        pygame.draw.circle(surface, (255, 164, 83), torch, 16)
        pygame.draw.circle(surface, accent, torch, 28, 3)


def _draw_ability_lab(surface: pygame.Surface, accent: tuple[int, int, int]) -> None:
    width, _ = surface.get_size()
    center = (width // 2, 302)
    pygame.draw.circle(surface, (12, 24, 39), center, 92)
    pygame.draw.circle(surface, accent, center, 76, 4)
    pygame.draw.circle(surface, (170, 224, 255), center, 50, 2)
    for index in range(6):
        angle = index * 60
        point = pygame.Vector2(center) + pygame.Vector2(0, -62).rotate(angle)
        pygame.draw.circle(surface, accent, (round(point.x), round(point.y)), 7)
    pygame.draw.circle(surface, (255, 232, 164), center, 18)


def _draw_tactical_room(surface: pygame.Surface, accent: tuple[int, int, int]) -> None:
    width, _ = surface.get_size()
    for index, offset in enumerate((-180, 0, 180)):
        card = pygame.Rect(width // 2 + offset - 54, 248, 108, 146)
        pygame.draw.rect(surface, (17, 22, 38), card, border_radius=12)
        pygame.draw.rect(surface, accent, card, 3, border_radius=12)
        pygame.draw.circle(surface, accent, (card.centerx, card.y + 42), 18, 3)
        pygame.draw.line(
            surface,
            (205, 198, 226),
            (card.x + 20, card.y + 84),
            (card.right - 20, card.y + 84),
            3,
        )
        pygame.draw.line(
            surface,
            (112, 103, 140),
            (card.x + 25, card.y + 103),
            (card.right - 25, card.y + 103),
            2,
        )
        draw_text(surface, str(index + 1), (card.centerx, card.bottom - 17), 15, accent, center=True)


def _draw_route_map(surface: pygame.Surface, rooms_completed: int, rooms_total: int) -> None:
    width, _ = surface.get_size()
    panel = pygame.Rect(width - 278, 158, 260, 82)
    draw_panel(surface, panel, fill=(9, 17, 27), border=(79, 104, 113), radius=12)
    draw_text(surface, "RUTA DE LA NAVE", (panel.centerx, panel.y + 16), 15, MUTED, center=True)
    if rooms_total <= 0:
        return

    node_y = panel.y + 55
    first_x = panel.x + 30
    step = (panel.width - 60) / max(rooms_total - 1, 1)
    pygame.draw.line(
        surface,
        (66, 83, 91),
        (round(first_x), node_y),
        (round(first_x + step * (rooms_total - 1)), node_y),
        3,
    )
    for index in range(rooms_total):
        center = (round(first_x + step * index), node_y)
        completed = index < rooms_completed
        active = index == rooms_completed and rooms_completed < rooms_total
        color = (74, 226, 190) if completed else GOLD if active else (89, 103, 113)
        pygame.draw.circle(surface, (12, 22, 32), center, 12)
        pygame.draw.circle(surface, color, center, 10, 2 if not active else 3)
        if completed:
            pygame.draw.circle(surface, color, center, 4)
        else:
            draw_text(surface, str(index + 1), center, 13, color, center=True)
