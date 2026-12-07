from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from taco_trouble.game.progression import RECIPES
from taco_trouble.modes import GameMode
from taco_trouble.scenes.base import Scene
from taco_trouble.ui import CREAM, GOLD, MUTED, PANEL, TOMATO, draw_panel, draw_text

if TYPE_CHECKING:
    from taco_trouble.app import GameApp


class MenuScene(Scene):
    OPTIONS = (
        (GameMode.SOLO, "SOLO", "Explora la nave, abre puertas y sobrevive"),
        (GameMode.COOP, "COOPERATIVO LOCAL", "Dos pilotos y una aventura compartida"),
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
        if event.type == pygame.MOUSEMOTION:
            for index, rect in enumerate(self._option_rects()):
                if rect.collidepoint(event.pos):
                    self.selected = index
                    break
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            left_recipe, right_recipe = self._recipe_button_rects()
            if left_recipe.collidepoint(event.pos):
                self._cycle_recipe(-1)
                return
            if right_recipe.collidepoint(event.pos):
                self._cycle_recipe(1)
                return
            for index, rect in enumerate(self._option_rects()):
                if rect.collidepoint(event.pos):
                    self.selected = index
                    self._start_game()
                    break
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(self.OPTIONS)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(self.OPTIONS)
        elif event.key in (pygame.K_LEFT, pygame.K_a):
            self._cycle_recipe(-1)
        elif event.key in (pygame.K_RIGHT, pygame.K_d):
            self._cycle_recipe(1)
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
            (
                f"PARTIDAS {self.app.profile.completed_runs}   ·   "
                f"RÉCORD OLEADA {self.app.profile.best_wave}   ·   "
                f"RÉCORD PUNTOS {self.app.profile.best_score}   ·   "
                f"RECETAS {len(self.app.profile.available_recipes)}/{len(RECIPES)}"
            ),
            (width // 2, 252),
            19,
            MUTED,
            center=True,
        )
        draw_text(
            surface,
            "RECETA INICIAL · SOLO Y COOPERATIVO",
            (width // 2, 279),
            22,
            TOMATO,
            center=True,
        )
        left_recipe, right_recipe = self._recipe_button_rects()
        for rect, label in ((left_recipe, "<"), (right_recipe, ">")):
            draw_panel(surface, rect, fill=PANEL, border=GOLD)
            draw_text(surface, label, rect.center, 30, GOLD, center=True)
        recipe = self.app.profile.recipe
        draw_text(surface, recipe.name, (width // 2, 302), 27, CREAM, center=True)
        draw_text(
            surface,
            recipe.description,
            (width // 2, 329),
            18,
            MUTED,
            center=True,
        )
        draw_text(
            surface,
            "ELIGE TU MODO",
            (width // 2, 367),
            27,
            TOMATO,
            center=True,
        )

        for index, ((_, title, description), card) in enumerate(
            zip(self.OPTIONS, self._option_rects())
        ):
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

        if self.app.profile_warning:
            draw_text(
                surface,
                self.app.profile_warning,
                (width // 2, height - 101),
                16,
                TOMATO,
                center=True,
            )
        draw_text(
            surface,
            "A/D o flechas laterales: receta",
            (width // 2, height - 72),
            19,
            MUTED,
            center=True,
        )
        draw_text(
            surface,
            "Clic o flechas para elegir modo   ·   ENTER jugar   ·   ESC salir",
            (width // 2, height - 38),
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
        mode = self.OPTIONS[self.selected][0]
        self.app.start_game(
            mode,
            recipe_key=self.app.profile.selected_recipe,
        )

    def _option_rects(self) -> list[pygame.Rect]:
        width = self.app.screen.get_width()
        card_width = min(660, width - 48)
        card_x = (width - card_width) // 2
        return [
            pygame.Rect(card_x, 392 + index * 100, card_width, 82)
            for index in range(len(self.OPTIONS))
        ]

    def _recipe_button_rects(self) -> tuple[pygame.Rect, pygame.Rect]:
        center = self.app.screen.get_width() // 2
        return (
            pygame.Rect(center - 230, 282, 44, 44),
            pygame.Rect(center + 186, 282, 44, 44),
        )

    def _cycle_recipe(self, direction: int) -> None:
        if self.app.profile.select_recipe(direction):
            self.app.save_profile()
