from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from taco_trouble.modes import GameMode
from taco_trouble.scenes.base import Scene
from taco_trouble.ui import CREAM, GOLD, MUTED, PANEL, TOMATO, draw_panel, draw_text

if TYPE_CHECKING:
    from taco_trouble.app import GameApp


class MenuScene(Scene):
    OPTIONS = (
        (GameMode.SOLO, "SOLO", "Una piloto, oleadas y mejoras"),
        (GameMode.COOP, "COOPERATIVO LOCAL", "Dos pilotos contra las oleadas"),
        (GameMode.VERSUS, "VERSUS LOCAL", "Dos pilotos. Tres vidas. Un ganador."),
    )

    def __init__(self, app: GameApp) -> None:
        super().__init__(app)
        self.selected = 0
        self.background = pygame.transform.scale(
            app.assets.image("space1.webp"), app.screen.get_size()
        )
        self.shade = pygame.Surface(app.screen.get_size(), pygame.SRCALPHA)
        self.shade.fill((9, 10, 23, 174))

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(self.OPTIONS)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(self.OPTIONS)
        elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.selected = event.key - pygame.K_1
            self._start_game()
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self._start_game()
        elif event.key == pygame.K_ESCAPE:
            self.app.quit()

    def update(self, delta_time: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.background, (0, 0))
        surface.blit(self.shade, (0, 0))

        width, height = surface.get_size()
        draw_text(surface, "TACO", (width // 2, 105), 92, GOLD, center=True)
        draw_text(surface, "TROUBLE", (width // 2, 175), 62, CREAM, center=True)
        draw_text(
            surface,
            "UNA AVENTURA ESPACIAL CON SABOR A CAOS",
            (width // 2, 221),
            25,
            MUTED,
            center=True,
        )
        draw_text(
            surface,
            "ELIGE TU MODO",
            (width // 2, 284),
            27,
            TOMATO,
            center=True,
        )

        card_width = min(660, width - 48)
        card_x = (width - card_width) // 2
        for index, (_, title, description) in enumerate(self.OPTIONS):
            card = pygame.Rect(card_x, 314 + index * 100, card_width, 82)
            selected = index == self.selected
            draw_panel(
                surface,
                card,
                fill=(57, 42, 44) if selected else PANEL,
                border=GOLD if selected else (74, 73, 91),
            )
            draw_text(surface, f"{index + 1}", (card.x + 23, card.y + 25), 34, GOLD)
            draw_text(surface, title, (card.x + 69, card.y + 14), 30, CREAM)
            draw_text(surface, description, (card.x + 70, card.y + 48), 22, MUTED)

        draw_text(
            surface,
            "Flechas / W-S para elegir   ·   ENTER para jugar   ·   ESC para salir",
            (width // 2, height - 46),
            22,
            MUTED,
            center=True,
        )

    def on_display_changed(self) -> None:
        size = self.app.screen.get_size()
        self.background = pygame.transform.scale(self.app.assets.image("space1.webp"), size)
        self.shade = pygame.Surface(size, pygame.SRCALPHA)
        self.shade.fill((9, 10, 23, 174))

    def _start_game(self) -> None:
        from taco_trouble.scenes.game import GameScene

        mode = self.OPTIONS[self.selected][0]
        self.app.change_scene(GameScene(self.app, mode))
