from __future__ import annotations

import textwrap
from typing import TYPE_CHECKING

import pygame

from taco_trouble.game.progression import StartingRecipe
from taco_trouble.game.run import GameSession
from taco_trouble.game.world import DoorKind, RunStage
from taco_trouble.modes import GameMode, SessionStatus
from taco_trouble.scenes.base import Scene
from taco_trouble.scenes.effects import ParticleSystem
from taco_trouble.scenes.room_art import build_room_background
from taco_trouble.ui import CREAM, GOLD, MUTED, PANEL, TOMATO, draw_panel, draw_text

if TYPE_CHECKING:
    from taco_trouble.app import GameApp


class GameScene(Scene):
    def __init__(
        self,
        app: GameApp,
        mode: GameMode,
        seed: int | None = None,
        recipe_key: str = "classic",
    ) -> None:
        super().__init__(app)
        self.mode = mode
        self.session = GameSession(
            mode,
            app.assets,
            app.audio,
            seed=seed,
            recipe_key=recipe_key,
        )
        self.seed = self.session.seed
        self.recipe_key = self.session.starting_recipe.key
        self.newly_unlocked: tuple[StartingRecipe, ...] = ()
        self._run_recorded = False
        self.background = pygame.transform.scale(
            app.assets.image("space1.webp"), app.screen.get_size()
        )
        self.shade = pygame.Surface(app.screen.get_size(), pygame.SRCALPHA)
        self.shade.fill((8, 10, 22, 100))
        self.selected_upgrade = 0
        self.paused = False
        self.selected_pause_option = 0
        self.effects = ParticleSystem()
        self.room_background = pygame.Surface(app.screen.get_size())
        self._room_background_key: tuple[str, int, int] | None = None
        self.app.audio.play_ambient("ambiental.mp3")

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION and self.paused:
            self._select_pause_option(event.pos)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.paused:
            self._select_pause_option(event.pos)
            if any(rect.collidepoint(event.pos) for rect in self._pause_option_rects()):
                self._activate_pause_option()
            return
        if event.type != pygame.KEYDOWN:
            return

        if event.key == pygame.K_F11:
            self.app.toggle_fullscreen()
        elif event.key == pygame.K_ESCAPE:
            if self.session.status is SessionStatus.GAME_OVER:
                self.app.show_menu()
            else:
                self.paused = not self.paused
            return

        if self.paused:
            self._handle_pause_key(event.key)
        elif self.session.status is SessionStatus.UPGRADE:
            if event.key in (pygame.K_LEFT, pygame.K_a):
                self.selected_upgrade = (self.selected_upgrade - 1) % len(self.session.upgrades)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.selected_upgrade = (self.selected_upgrade + 1) % len(self.session.upgrades)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.session.choose_upgrade(self.selected_upgrade)
                self.selected_upgrade = 0
        elif self.session.status is SessionStatus.TREASURE and event.key in (
            pygame.K_RETURN,
            pygame.K_SPACE,
        ):
            self.session.continue_from_treasure()
        elif self.session.status is SessionStatus.STAGE_TRANSITION and event.key in (
            pygame.K_RETURN,
            pygame.K_SPACE,
        ):
            self.session.begin_space_journey()
        elif self.session.status is SessionStatus.GAME_OVER and event.key in (
            pygame.K_RETURN,
            pygame.K_SPACE,
        ):
            self.app.change_scene(
                GameScene(self.app, self.mode, self.seed, self.recipe_key)
            )

    def update(self, delta_time: float) -> None:
        if self.paused:
            return

        enemy_positions = {enemy: enemy.rect.center for enemy in self.session.enemies}
        player_lives = {player: player.lives for player in self.session.players}
        commands = self.app.input_source.read()
        self.session.update(commands, delta_time, pygame.time.get_ticks())
        if (
            self.mode.is_roguelite
            and self.session.status is SessionStatus.GAME_OVER
            and not self._run_recorded
        ):
            self.newly_unlocked = self.app.profile.record_run(
                score=self.session.score,
                wave=self.session.wave,
                elite_kills=self.session.elite_kills,
            )
            self.app.save_profile()
            self._run_recorded = True
        for enemy, position in enemy_positions.items():
            if enemy not in self.session.enemies:
                self.effects.burst(position)
        for player, lives in player_lives.items():
            if player.lives < lives:
                palette = ((255, 205, 105), (255, 112, 90))
                if player.player_id == 2:
                    palette = ((125, 190, 255), (230, 245, 255))
                self.effects.burst(player.rect.center, palette)
        self.effects.update(delta_time)

    def draw(self, surface: pygame.Surface) -> None:
        if self.mode.is_roguelite and self.session.stage is RunStage.SHIP:
            background_key = (
                self.session.room.key,
                self.session.ship_rooms_completed,
                self.session.ship_rooms_total,
            )
            if self._room_background_key != background_key:
                self._build_room_background()
                self._room_background_key = background_key
            surface.blit(self.room_background, (0, 0))
        else:
            surface.blit(self.background, (0, 0))
            surface.blit(self.shade, (0, 0))
        if self.session.status is SessionStatus.ROOM_CHOICE:
            self._draw_open_doors(surface)
        self.session.experience_orbs.draw(surface)
        self.session.enemies.draw(surface)
        self._draw_enemy_health(surface)
        self.session.projectiles.draw(surface)
        self.session.players_group.draw(surface)
        self.effects.draw(surface)
        self._draw_hud(surface)

        if self.paused:
            self._draw_pause(surface)
        elif self.session.status is SessionStatus.UPGRADE:
            self._draw_upgrade(surface)
        elif self.session.status is SessionStatus.TREASURE:
            self._draw_treasure(surface)
        elif self.session.status is SessionStatus.STAGE_TRANSITION:
            self._draw_stage_transition(surface)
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
            stage_label = (
                f"NAVE · HABITACIÓN "
                f"{self.session.ship_room_number}"
                f"/{self.session.ship_rooms_total}"
                if self.session.stage is RunStage.SHIP
                else f"ESPACIO · TRAMO {self.session.space_segment:02}"
            )
            draw_text(
                surface,
                stage_label,
                (28, 22),
                27,
                GOLD,
            )
            draw_text(
                surface,
                f"OLEADA {self.session.wave:02}  ·  NIVEL {self.session.level}",
                (28, 55),
                21,
                CREAM,
            )
            draw_text(surface, f"PUNTOS  {self.session.score:05}", (28, 82), 20)
            xp_bar = pygame.Rect(width // 2 - 135, 64, 270, 12)
            pygame.draw.rect(surface, (48, 55, 67), xp_bar, border_radius=6)
            filled_width = round(
                xp_bar.width * self.session.experience / self.session.experience_to_next
            )
            if filled_width:
                pygame.draw.rect(
                    surface,
                    (74, 226, 190),
                    pygame.Rect(xp_bar.x, xp_bar.y, filled_width, xp_bar.height),
                    border_radius=6,
                )
            draw_text(
                surface,
                f"XP {self.session.experience}/{self.session.experience_to_next}",
                (width // 2, 88),
                17,
                MUTED,
                center=True,
            )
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

        if self.session.status is SessionStatus.ROOM_CHOICE:
            controls = "WASD / FLECHAS: CAMINA HASTA UNA PUERTA"
        elif self.mode.is_roguelite and self.mode is GameMode.SOLO:
            controls = "MOVER: WASD · DISPARO AUTOMÁTICO"
        elif self.mode.is_roguelite:
            controls = "P1 WASD · P2 FLECHAS · DISPARO AUTO"
        else:
            controls = "P1: WASD + R      P2: FLECHAS + P"
        draw_text(surface, controls, (width // 2, 24), 21, MUTED, center=True)
        draw_text(surface, "ESC  ·  PAUSA", (width - 164, 24), 20, MUTED)
        if self.mode.is_roguelite:
            draw_text(
                surface,
                f"SEMILLA {self.seed:08X}",
                (width - 164, 58),
                17,
                MUTED,
            )

    def _draw_enemy_health(self, surface: pygame.Surface) -> None:
        for enemy in self.session.enemies:
            if enemy.max_health <= 1:
                continue
            bar_width = 54 if enemy.is_elite else 34
            bar = pygame.Rect(
                enemy.rect.centerx - bar_width // 2,
                enemy.rect.top - 9,
                bar_width,
                5,
            )
            pygame.draw.rect(surface, (64, 34, 39), bar, border_radius=3)
            fill = round(bar.width * enemy.health / enemy.max_health)
            if fill:
                pygame.draw.rect(
                    surface,
                    GOLD,
                    pygame.Rect(bar.x, bar.y, fill, bar.height),
                    border_radius=3,
                )

    def _build_room_background(self) -> None:
        self.room_background = build_room_background(
            self.room_background.get_size(),
            self.session.room,
            self.session.ship_rooms_completed,
            self.session.ship_rooms_total,
        )

    def _draw_open_doors(self, surface: pygame.Surface) -> None:
        width, _ = surface.get_size()
        draw_text(surface, "PUERTAS ABIERTAS", (width // 2, 184), 35, GOLD, center=True)
        for index, (option, trigger) in enumerate(
            zip(self.session.door_options, self.session.door_rects)
        ):
            color = GOLD if option.kind is DoorKind.TREASURE else TOMATO
            door = trigger.inflate(-30, -22)
            glow = pygame.Surface((door.width + 36, door.height + 24), pygame.SRCALPHA)
            pygame.draw.ellipse(glow, (*color, 36), glow.get_rect())
            surface.blit(glow, (door.x - 18, door.y - 12))
            pygame.draw.ellipse(
                surface,
                (7, 10, 18),
                pygame.Rect(door.x, door.y + 12, door.width, door.height - 12),
            )
            pygame.draw.arc(
                surface,
                color,
                pygame.Rect(door.x, door.y, door.width, door.height),
                0,
                3.14,
                6,
            )
            pygame.draw.arc(
                surface,
                (255, 231, 183) if option.kind is DoorKind.TREASURE else (255, 168, 152),
                pygame.Rect(door.x + 7, door.y + 6, door.width - 14, door.height - 12),
                0,
                3.14,
                2,
            )
            pygame.draw.line(
                surface,
                color,
                (door.left, door.centery),
                (door.left, door.bottom - 12),
                5,
            )
            pygame.draw.line(
                surface,
                color,
                (door.right, door.centery),
                (door.right, door.bottom - 12),
                5,
            )
            label_x = 170 if index == 0 else width - 170
            label = "IZQUIERDA" if index == 0 else "DERECHA"
            draw_panel(
                surface,
                pygame.Rect(label_x - 130, trigger.y - 111, 260, 90),
                fill=(9, 15, 25),
                border=color,
                radius=14,
            )
            draw_text(
                surface,
                f"PUERTA {label}",
                (label_x, trigger.y - 91),
                16,
                color,
                center=True,
            )
            draw_text(
                surface,
                option.room.name,
                (label_x, trigger.y - 65),
                19,
                CREAM,
                center=True,
            )
            draw_text(
                surface,
                "TESORO" if option.kind is DoorKind.TREASURE else "COMBATE",
                (label_x, trigger.y - 39),
                15,
                color,
                center=True,
            )
        prompt = pygame.Rect(width // 2 - 280, surface.get_height() - 57, 560, 46)
        draw_panel(surface, prompt, fill=(9, 14, 23), border=(79, 91, 103), radius=14)
        draw_text(
            surface,
            "CAMINA HASTA LA PUERTA IZQUIERDA O DERECHA",
            prompt.center,
            19,
            CREAM,
            center=True,
        )

    def _draw_treasure(self, surface: pygame.Surface) -> None:
        width, height = surface.get_size()
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((8, 10, 22, 220))
        surface.blit(overlay, (0, 0))
        draw_text(surface, "¡SUMINISTROS ENCONTRADOS!", (width // 2, height // 2 - 105), 42, GOLD, center=True)
        chest = pygame.Rect(width // 2 - 62, height // 2 - 43, 124, 76)
        pygame.draw.rect(surface, (132, 75, 43), chest, border_radius=12)
        pygame.draw.rect(surface, (255, 202, 106), chest, width=4, border_radius=12)
        pygame.draw.rect(surface, (255, 202, 106), pygame.Rect(chest.x, chest.y + 32, chest.width, 7))
        pygame.draw.circle(surface, (255, 228, 163), chest.center, 8)
        draw_text(
            surface,
            self.session.treasure_message or "La tripulación encuentra provisiones.",
            (width // 2, height // 2 + 66),
            24,
            CREAM,
            center=True,
        )
        draw_text(
            surface,
            "ENTER  ·  CONTINUAR A LA SIGUIENTE HABITACIÓN",
            (width // 2, height // 2 + 125),
            21,
            MUTED,
            center=True,
        )

    def _draw_stage_transition(self, surface: pygame.Surface) -> None:
        width, height = surface.get_size()
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((6, 8, 19, 226))
        surface.blit(overlay, (0, 0))
        draw_text(surface, "NAVE SUPERADA", (width // 2, height // 2 - 94), 54, GOLD, center=True)
        draw_text(
            surface,
            "¡Despegue! La travesía espacial comienza.",
            (width // 2, height // 2 - 27),
            29,
            CREAM,
            center=True,
        )
        draw_text(
            surface,
            "Menos enemigos se acercan en formaciones; cada uno será más resistente.",
            (width // 2, height // 2 + 24),
            21,
            MUTED,
            center=True,
        )
        draw_panel(
            surface,
            pygame.Rect(width // 2 - 210, height // 2 + 78, 420, 62),
            fill=PANEL,
            border=GOLD,
        )
        draw_text(surface, "ENTER  ·  INICIAR TRAVESÍA", (width // 2, height // 2 + 109), 22, CREAM, center=True)

    def _draw_pause(self, surface: pygame.Surface) -> None:
        width, height = surface.get_size()
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((8, 10, 22, 220))
        surface.blit(overlay, (0, 0))
        draw_text(surface, "PAUSA", (width // 2, height // 2 - 170), 54, GOLD, center=True)
        draw_text(
            surface,
            "La partida está en pausa",
            (width // 2, height // 2 - 123),
            25,
            MUTED,
            center=True,
        )

        labels = ("CONTINUAR", "REINICIAR PARTIDA", "VOLVER AL MENÚ")
        for index, rect in enumerate(self._pause_option_rects()):
            selected = index == self.selected_pause_option
            draw_panel(
                surface,
                rect,
                fill=(67, 46, 43) if selected else PANEL,
                border=GOLD if selected else (74, 73, 91),
            )
            draw_text(
                surface,
                labels[index],
                rect.center,
                27,
                CREAM,
                center=True,
            )
        draw_text(
            surface,
            "ESC para continuar",
            (width // 2, height // 2 + 180),
            22,
            MUTED,
            center=True,
        )

    def _pause_option_rects(self) -> list[pygame.Rect]:
        width, height = self.app.screen.get_size()
        button_width = min(420, width - 48)
        button_height = 58
        gap = 14
        total_height = button_height * 3 + gap * 2
        left = (width - button_width) // 2
        top = (height - total_height) // 2 + 45
        return [
            pygame.Rect(left, top + index * (button_height + gap), button_width, button_height)
            for index in range(3)
        ]

    def _select_pause_option(self, position: tuple[int, int]) -> None:
        for index, rect in enumerate(self._pause_option_rects()):
            if rect.collidepoint(position):
                self.selected_pause_option = index
                break

    def _handle_pause_key(self, key: int) -> None:
        if key in (pygame.K_UP, pygame.K_w):
            self.selected_pause_option = (self.selected_pause_option - 1) % 3
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.selected_pause_option = (self.selected_pause_option + 1) % 3
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            self._activate_pause_option()
        elif key in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.selected_pause_option = key - pygame.K_1
            self._activate_pause_option()

    def _activate_pause_option(self) -> None:
        if self.selected_pause_option == 0:
            self.paused = False
        elif self.selected_pause_option == 1:
            self.app.start_game(
                self.mode,
                seed=self.seed,
                recipe_key=self.recipe_key,
            )
        else:
            self.app.show_menu()

    def _draw_upgrade(self, surface: pygame.Surface) -> None:
        width, height = surface.get_size()
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((8, 10, 22, 210))
        surface.blit(overlay, (0, 0))
        heading = (
            "¡SUBES DE NIVEL!"
            if self.session.upgrade_reason == "level"
            else (
                "¡HABITACIÓN SUPERADA!"
                if self.session.stage is RunStage.SHIP
                else "¡TRAMO SUPERADO!"
            )
        )
        draw_text(surface, heading, (width // 2, 190), 48, GOLD, center=True)
        draw_text(
            surface,
            "Elige un ingrediente para tu build",
            (width // 2, 237),
            27,
            CREAM,
            center=True,
        )

        gap = 18
        card_count = len(self.session.upgrades)
        card_width = min(270, (width - 70 - gap * (card_count - 1)) // card_count)
        total_width = card_width * card_count + gap * (card_count - 1)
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
            for line_index, line in enumerate(textwrap.wrap(upgrade.description, width=24)):
                draw_text(
                    surface,
                    line,
                    (rect.centerx, rect.y + 123 + line_index * 22),
                    18,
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
        notices: list[tuple[str, tuple[int, int, int], int]] = []
        if self.newly_unlocked:
            unlock_message = (
                f"RECETA DESBLOQUEADA: {self.newly_unlocked[0].name}"
                if len(self.newly_unlocked) == 1
                else "¡NUEVAS RECETAS DESBLOQUEADAS!"
            )
            notices.append((unlock_message, GOLD, 21))
        if self.app.profile_warning:
            notices.append((self.app.profile_warning, TOMATO, 17))
        for index, (message, color, size) in enumerate(notices):
            draw_text(
                surface,
                message,
                (width // 2, height // 2 + 40 + index * 23),
                size,
                color,
                center=True,
            )
        panel_y = height // 2 + 56 + 24 * len(notices)
        draw_panel(
            surface,
            pygame.Rect(width // 2 - 225, panel_y, 450, 62),
            fill=PANEL,
            border=TOMATO,
        )
        draw_text(
            surface,
            "ENTER  ·  REPETIR SEMILLA        ESC  ·  MENÚ",
            (width // 2, panel_y + 31),
            22,
            CREAM,
            center=True,
        )
