from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from taco_trouble.audio import AudioService
from taco_trouble.game.session import GameSession
from taco_trouble.modes import GameMode, SessionStatus
from taco_trouble.scenes.base import Scene
from taco_trouble.scenes.menu import MenuScene
from taco_trouble.ui import CREAM, GOLD, MUTED, PANEL, TOMATO, draw_panel, draw_text

if TYPE_CHECKING:
    from taco_trouble.app import GameApp


class GameScene(Scene):
    def __init__(self, app: GameApp, mode: GameMode) -> None:
        super().__init__(app)
        self.mode = mode
        self.session = GameSession(mode, app.assets, app.audio)
        self.background = pygame.transform.scale(
            app.assets.image("space1.webp"), app.screen.get_size()
        )
        self.shade = pygame.Surface(app.screen.get_size(), pygame.SRCALPHA)
        self.shade.fill((8, 10, 22, 100))
        self.selected_upgrade = 0
        self.app.audio.play_ambient("ambiental.mp3")

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self.app.change_scene(MenuScene(self.app))
        elif event.key == pygame.K_F11:
            self.app.toggle_fullscreen()
        elif self.session.status is SessionStatus.UPGRADE:
            if event.key in (pygame.K_LEFT, pygame.K_a):
                self.selected_upgrade = (self.selected_upgrade - 1) % len(self.session.upgrades)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.selected_upgrade = (self.selected_upgrade + 1) % len(self.session.upgrades)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.session.choose_upgrade(self.selected_upgrade)
                self.selected_upgrade = 0
        elif self.session.status is SessionStatus.GAME_OVER and event.key in (
            pygame.K_RETURN,
            pygame.K_SPACE,
        ):
            self.app.change_scene(GameScene(self.app, self.mode))

    def update(self, delta_time: float) -> None:
        commands = self.app.input_source.read()
        self.session.update(commands, delta_time, pygame.time.get_ticks())

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.background, (0, 0))
        surface.blit(self.shade, (0, 0))
        self.session.enemies.draw(surface)
        self.session.projectiles.draw(surface)
        self.session.players_group.draw(surface)
        self._draw_hud(surface)

        if self.session.status is SessionStatus.UPGRADE:
            self._draw_upgrade(surface)
        elif self.session.status is SessionStatus.GAME_OVER:
            self._draw_game_over(surface)

    def on_display_changed(self) -> None:
        size = self.app.screen.get_size()
        self.background = pygame.transform.scale(self.app.assets.image("space1.webp"), size)
        self.shade = pygame.Surface(size, pygame.SRCALPHA)
        self.shade.fill((8, 10, 22, 100))

    def _draw_hud(self, surface: pygame.Surface) -> None:
        width, _ = surface.get_size()
        if self.mode.is_roguelite:
            draw_text(surface, f"OLEADA {self.session.wave:02}", (28, 22), 32, GOLD)
            draw_text(surface, f"PUNTOS  {self.session.score:05}", (28, 58), 26)
        else:
            draw_text(surface, "VERSUS LOCAL", (28, 24), 30, GOLD)

        for player in self.session.players:
            x = 28 if player.player_id == 1 else width - 206
            color = GOLD if player.player_id == 1 else (117, 176, 255)
            draw_text(surface, f"JUGADOR {player.player_id}", (x, 101), 24, color)
            draw_text(surface, "VIDAS", (x, 130), 18, MUTED)
            for life_index in range(5):
                life_color = color if life_index < player.lives else (66, 68, 82)
                pygame.draw.circle(
                    surface,
                    life_color,
                    (x + 62 + life_index * 18, 139),
                    6,
                )

        if self.mode is GameMode.SOLO:
            controls = "Mover: WASD     Disparar: R"
        else:
            controls = "P1: WASD + R      P2: FLECHAS + P"
        draw_text(surface, controls, (width // 2, 24), 21, MUTED, center=True)
        draw_text(surface, "ESC  ·  MENÚ", (width - 164, 24), 20, MUTED)

    def _draw_upgrade(self, surface: pygame.Surface) -> None:
        width, height = surface.get_size()
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((8, 10, 22, 210))
        surface.blit(overlay, (0, 0))
        draw_text(surface, "¡OLEADA SUPERADA!", (width // 2, 190), 48, GOLD, center=True)
        draw_text(
            surface,
            "Elige una mejora para el equipo",
            (width // 2, 237),
            27,
            CREAM,
            center=True,
        )

        gap = 18
        card_width = min(270, (width - 70 - gap * 2) // 3)
        total_width = card_width * 3 + gap * 2
        start_x = (width - total_width) // 2
        for index, upgrade in enumerate(self.session.upgrades):
            rect = pygame.Rect(
                start_x + index * (card_width + gap),
                300,
                card_width,
                190,
            )
            selected = index == self.selected_upgrade
            draw_panel(
                surface,
                rect,
                fill=(67, 46, 43) if selected else PANEL,
                border=GOLD if selected else (74, 73, 91),
            )
            draw_text(surface, f"0{index + 1}", (rect.centerx, rect.y + 35), 25, TOMATO, center=True)
            draw_text(
                surface,
                upgrade.name,
                (rect.centerx, rect.y + 82),
                27,
                CREAM,
                center=True,
            )
            draw_text(
                surface,
                upgrade.description,
                (rect.centerx, rect.y + 128),
                21,
                MUTED,
                center=True,
            )

        draw_text(
            surface,
            "A-D / FLECHAS para elegir   ·   ENTER para continuar",
            (width // 2, height - 94),
            23,
            MUTED,
            center=True,
        )

    def _draw_game_over(self, surface: pygame.Surface) -> None:
        width, height = surface.get_size()
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((8, 10, 22, 218))
        surface.blit(overlay, (0, 0))
        if self.mode is GameMode.VERSUS and self.session.winner_id is not None:
            heading = f"¡GANA EL JUGADOR {self.session.winner_id}!"
        else:
            heading = "FIN DE LA PARTIDA"
        draw_text(surface, heading, (width // 2, height // 2 - 48), 50, GOLD, center=True)
        if self.mode.is_roguelite:
            draw_text(
                surface,
                f"OLEADA {self.session.wave}   ·   PUNTUACIÓN {self.session.score}",
                (width // 2, height // 2 + 5),
                28,
                CREAM,
                center=True,
            )
        draw_panel(
            surface,
            pygame.Rect(width // 2 - 225, height // 2 + 56, 450, 62),
            fill=PANEL,
            border=TOMATO,
        )
        draw_text(
            surface,
            "ENTER  ·  VOLVER A JUGAR        ESC  ·  MENÚ",
            (width // 2, height // 2 + 87),
            22,
            CREAM,
            center=True,
        )
