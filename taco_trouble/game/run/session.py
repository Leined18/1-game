from __future__ import annotations

import random
from collections.abc import Mapping

import pygame

from taco_trouble.assets import AssetStore
from taco_trouble.audio import AudioService
from taco_trouble.config import CONFIG
from taco_trouble.game.combat import (
    Enemy,
    ExperienceOrb,
    Player,
    Projectile,
    resolve_enemy_projectiles,
    resolve_pve_combat,
    resolve_versus_combat,
    spawn_players,
)
from taco_trouble.game.progression import (
    INITIAL_EXPERIENCE_THRESHOLD,
    Upgrade,
    advance_experience,
    draft_upgrades,
    recipe_by_key,
)
from taco_trouble.game.run.treasure import apply_treasure_reward
from taco_trouble.game.world import (
    SPACE_ROOM,
    SHIP_ROOMS,
    TREASURE_ROOM,
    DoorKind,
    DoorOption,
    RoomTheme,
    RunStage,
    WaveDirector,
    choose_combat_room,
    door_options as create_door_options,
)
from taco_trouble.input import PlayerInput
from taco_trouble.modes import GameMode, SessionStatus


DOOR_OPEN_DURATION = 0.36
ENEMY_PROJECTILE_COLOR = (255, 78, 89)
ENEMY_PROJECTILE_HIGHLIGHT = (255, 219, 194)


class GameSession:
    def __init__(
        self,
        mode: GameMode,
        assets: AssetStore,
        audio: AudioService,
        wave_director: WaveDirector | None = None,
        seed: int | None = None,
        recipe_key: str = "classic",
    ) -> None:
        self.mode = mode
        self.starting_recipe = recipe_by_key(recipe_key)
        self.players_group = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()
        self.projectiles = pygame.sprite.Group()
        self.enemy_projectiles = pygame.sprite.Group()
        self._enemy_projectile_image = pygame.Surface((18, 18), pygame.SRCALPHA)
        pygame.draw.circle(self._enemy_projectile_image, ENEMY_PROJECTILE_COLOR, (9, 9), 8)
        pygame.draw.circle(
            self._enemy_projectile_image,
            ENEMY_PROJECTILE_HIGHLIGHT,
            (6, 6),
            3,
        )
        self.experience_orbs = pygame.sprite.Group()
        self.players: list[Player] = spawn_players(
            mode,
            assets,
            self.projectiles,
            audio,
        )
        self.players_group.add(*self.players)
        self.seed = seed if seed is not None else random.SystemRandom().getrandbits(32)
        self._rng = random.Random(self.seed ^ 0x9E3779B9)
        self._world_rng = random.Random(self.seed ^ 0xD1B54A35)
        self.wave_director = wave_director or WaveDirector(random.Random(self.seed))
        self.score = 0
        self.elite_kills = 0
        self.wave = 1
        self.stage = RunStage.SHIP
        self.room: RoomTheme = SHIP_ROOMS[0]
        self.ship_room_number = 1
        self.door_rects = (
            pygame.Rect(0, CONFIG.height - 285, 125, 180),
            pygame.Rect(CONFIG.width - 125, CONFIG.height - 285, 125, 180),
            pygame.Rect(CONFIG.width // 2 - 86, 140, 172, 130),
        )
        self.ship_rooms_completed = 0
        self.ship_rooms_total = 4
        self.space_segment = 0
        self.door_options: tuple[DoorOption, ...] = ()
        self.door_opening_index: int | None = None
        self._door_open_elapsed = 0.0
        self.treasure_message: str | None = None
        self._next_room: RoomTheme | None = None
        self._encounter_pressure = 0
        self.level = 1
        self.experience = 0
        self.experience_to_next = INITIAL_EXPERIENCE_THRESHOLD
        self.magnet_radius = 145.0
        self.upgrade_ranks: dict[str, int] = {}
        self.status = SessionStatus.PLAYING
        self.winner_id: int | None = None
        self.upgrades: tuple[Upgrade, ...] = ()
        self.upgrade_reason: str | None = None
        self._pending_upgrade_reasons: list[str] = []
        self._wave_cleared = False
        self._audio = audio

        if mode.is_roguelite:
            self.magnet_radius += self.starting_recipe.magnet_radius_bonus
            for player in self.players:
                player.fire_cooldown *= self.starting_recipe.fire_cooldown_multiplier

        if mode.is_roguelite:
            self._spawn_wave()

    def update(
        self,
        commands: Mapping[int, PlayerInput],
        delta_time: float,
        now: int,
    ) -> None:
        if self.status is SessionStatus.ROOM_CHOICE:
            self._update_door_choice(commands, delta_time)
            return
        if self.status is SessionStatus.DOOR_OPENING:
            self._advance_door_opening(delta_time)
            return
        if self.status is not SessionStatus.PLAYING:
            return

        for player in self.players:
            command = commands.get(player.player_id, PlayerInput())
            is_moving = bool(command.horizontal or command.vertical)
            if self.mode.is_roguelite and is_moving:
                command = PlayerInput(command.horizontal, command.vertical)
            target = self._nearest_enemy(player) if self.mode.is_roguelite else None
            player.update(
                command,
                delta_time,
                target,
                auto_fire=self.mode.is_roguelite and not is_moving,
            )
        self.enemies.update(delta_time)
        if self.mode.is_roguelite:
            self._update_enemy_fire(delta_time)
        self.projectiles.update(delta_time)
        self.enemy_projectiles.update(delta_time)

        if self.mode is GameMode.VERSUS:
            self._resolve_versus_hits(now)
            self._check_versus_result()
        else:
            self._resolve_pve_hits(now)
            self._collect_experience(delta_time)
            self._check_pve_result()
            if self.status is not SessionStatus.GAME_OVER and not self.enemies and not self._wave_cleared:
                self._wave_cleared = True
                if self.stage is RunStage.SHIP:
                    self.ship_rooms_completed += 1
                if self.wave % 2 == 0:
                    self._queue_upgrade("wave")
                elif self.status is SessionStatus.PLAYING:
                    self._continue_after_wave()

    def choose_upgrade(self, index: int) -> None:
        if self.status is not SessionStatus.UPGRADE:
            raise RuntimeError("An upgrade can only be chosen when a reward is pending.")
        if not 0 <= index < len(self.upgrades):
            raise IndexError(f"Upgrade index out of range: {index}")

        upgrade = self.upgrades[index]
        is_room_reward = self.upgrade_reason in ("ability", "draft")
        upgrade.apply(self)
        self.upgrade_ranks[upgrade.key] = self.upgrade_ranks.get(upgrade.key, 0) + 1
        self.upgrades = ()
        self.upgrade_reason = None
        self.status = SessionStatus.PLAYING

        if self._pending_upgrade_reasons:
            self._show_next_upgrade()
        elif is_room_reward:
            self._continue_from_reward_room()
        elif self._wave_cleared:
            self._continue_after_wave()

    def choose_door(self, index: int) -> None:
        if self.status is not SessionStatus.ROOM_CHOICE:
            raise RuntimeError("A door can only be chosen after clearing a ship room.")
        if not 0 <= index < len(self.door_options):
            raise IndexError(f"Door index out of range: {index}")

        option = self.door_options[index]
        self.door_options = ()
        if option.kind is DoorKind.TREASURE:
            self._next_room = choose_combat_room(self._world_rng, self.room.key)
            self.room = TREASURE_ROOM
            self._collect_treasure()
            self.status = SessionStatus.TREASURE
            return

        if option.kind is DoorKind.BOSS:
            self._enter_boss_room(option.room)
            return

        if option.kind in (DoorKind.ABILITY, DoorKind.DRAFT):
            self.room = option.room
            self.upgrade_reason = option.kind.value
            self.upgrades = draft_upgrades(self, self._rng)
            if option.kind is DoorKind.ABILITY:
                self.upgrades = self.upgrades[:1]
            self.status = SessionStatus.UPGRADE
            return

        self._enter_ship_room(option.room, extra_enemies=1)

    def continue_from_treasure(self) -> None:
        if self.status is not SessionStatus.TREASURE or self._next_room is None:
            raise RuntimeError("There is no treasure room to leave.")
        next_room = self._next_room
        self._next_room = None
        self.treasure_message = None
        self._enter_ship_room(next_room, extra_enemies=0)

    def begin_space_journey(self) -> None:
        if self.status is not SessionStatus.STAGE_TRANSITION:
            raise RuntimeError("The space journey is not ready to begin.")
        self.stage = RunStage.SPACE
        self.room = SPACE_ROOM
        self.space_segment = 1
        self.wave += 1
        self._wave_cleared = False
        self.status = SessionStatus.PLAYING
        self._spawn_wave()

    def _spawn_wave(self) -> None:
        self.enemy_projectiles.empty()
        self.enemies = self.wave_director.create_wave(
            self.wave,
            stage=self.stage,
            extra_enemies=self._encounter_pressure,
        )
        self._encounter_pressure = 0

    def _continue_after_wave(self) -> None:
        self.enemy_projectiles.empty()
        self._wave_cleared = False
        if self.stage is RunStage.SPACE:
            self.wave += 1
            self.space_segment += 1
            self.room = SPACE_ROOM
            self._spawn_wave()
        elif self.ship_rooms_completed >= self.ship_rooms_total:
            self.status = SessionStatus.STAGE_TRANSITION
        else:
            self.door_options = create_door_options(self._world_rng, self.room.key)
            self.status = SessionStatus.ROOM_CHOICE

    def _update_door_choice(
        self,
        commands: Mapping[int, PlayerInput],
        delta_time: float,
    ) -> None:
        for player in self.players:
            if not player.is_alive:
                continue
            command = commands.get(player.player_id, PlayerInput())
            player.update(
                PlayerInput(command.horizontal, command.vertical),
                delta_time,
            )
            for door_index, door_rect in enumerate(self.door_rects):
                if player.rect.colliderect(door_rect):
                    self.door_opening_index = door_index
                    self._door_open_elapsed = 0.0
                    self.status = SessionStatus.DOOR_OPENING
                    return

    @property
    def door_open_progress(self) -> float:
        return min(self._door_open_elapsed / DOOR_OPEN_DURATION, 1.0)

    def _advance_door_opening(self, delta_time: float) -> None:
        if self.door_opening_index is None:
            raise RuntimeError("A door opening must have a selected door.")
        self._door_open_elapsed = min(
            self._door_open_elapsed + max(0.0, delta_time),
            DOOR_OPEN_DURATION,
        )
        if self._door_open_elapsed < DOOR_OPEN_DURATION:
            return

        door_index = self.door_opening_index
        self.door_opening_index = None
        self._door_open_elapsed = 0.0
        self.status = SessionStatus.ROOM_CHOICE
        self.choose_door(door_index)

    def _enter_ship_room(self, room: RoomTheme, *, extra_enemies: int) -> None:
        self.stage = RunStage.SHIP
        self.ship_room_number += 1
        self.room = room
        self.wave += 1
        self._encounter_pressure = extra_enemies
        self._wave_cleared = False
        self.status = SessionStatus.PLAYING
        self._spawn_wave()

    def _enter_boss_room(self, room: RoomTheme) -> None:
        self.stage = RunStage.SHIP
        self.ship_room_number += 1
        self.wave += 1
        self.room = room
        self._wave_cleared = False
        self.status = SessionStatus.PLAYING
        self.enemy_projectiles.empty()
        self.enemies = self.wave_director.create_boss(self.wave, stage=self.stage)

    def _continue_from_reward_room(self) -> None:
        next_room = choose_combat_room(self._world_rng, self.room.key)
        self._enter_ship_room(next_room, extra_enemies=0)

    def _collect_treasure(self) -> None:
        reward = apply_treasure_reward(self.players, self._world_rng)
        self.score += reward.score_bonus
        self.magnet_radius += reward.magnet_radius_bonus
        self.treasure_message = reward.message

    def _nearest_enemy(self, player: Player) -> tuple[int, int] | None:
        if not self.enemies:
            return None
        nearest = min(
            self.enemies,
            key=lambda enemy: pygame.Vector2(player.rect.center).distance_squared_to(
                enemy.rect.center
            ),
        )
        return nearest.rect.center

    def _update_enemy_fire(self, delta_time: float) -> None:
        living_players = [player for player in self.players if player.is_alive]
        if not living_players:
            return
        for enemy in self.enemies:
            if not enemy.ready_to_shoot(delta_time):
                continue
            target = min(
                living_players,
                key=lambda player: pygame.Vector2(enemy.rect.center).distance_squared_to(
                    player.rect.center
                ),
            )
            direction = pygame.Vector2(target.rect.center) - pygame.Vector2(enemy.rect.center)
            if not direction.length_squared():
                direction = pygame.Vector2(0, 1)
            self.enemy_projectiles.add(
                Projectile(
                    self._enemy_projectile_image,
                    owner_id=0,
                    center=enemy.rect.center,
                    direction=direction.normalize(),
                    speed=enemy.projectile_speed,
                )
            )

    def _resolve_pve_hits(self, now: int) -> None:
        projectile_hits = resolve_enemy_projectiles(
            self.players,
            self.enemy_projectiles,
            now,
        )
        result = resolve_pve_combat(
            self.players,
            self.enemies,
            self.projectiles,
            now,
        )
        for _ in (*projectile_hits, *result.hit_players):
            self._audio.play(CONFIG.hit_sound)
        for enemy in result.defeated_enemies:
            self._register_enemy_defeat(enemy, award_score=True)

    def _register_enemy_defeat(self, enemy: Enemy, award_score: bool) -> None:
        experience_value = max(1, enemy.experience_value - 1)
        self.experience_orbs.add(ExperienceOrb(enemy.rect.center, experience_value))
        if enemy.is_elite:
            self.elite_kills += 1
        if award_score:
            self.score += enemy.score_value * self.wave
            self._audio.play(CONFIG.score_sound)

    def _collect_experience(self, delta_time: float) -> None:
        for orb in list(self.experience_orbs):
            orb.update(delta_time, self.players, self.magnet_radius)
            for player in self.players:
                if player.is_alive and orb.rect.colliderect(player.rect):
                    orb.kill()
                    self._gain_experience(orb.value)
                    break

    def _gain_experience(self, amount: int) -> None:
        progress = advance_experience(
            self.level,
            self.experience,
            self.experience_to_next,
            amount,
        )
        self.level = progress.level
        self.experience = progress.experience
        self.experience_to_next = progress.experience_to_next
        for _ in range(progress.levels_gained):
            self._queue_upgrade("level")

    def _queue_upgrade(self, reason: str) -> None:
        self._pending_upgrade_reasons.append(reason)
        if self.status is SessionStatus.PLAYING:
            self._show_next_upgrade()

    def _show_next_upgrade(self) -> None:
        self.upgrade_reason = self._pending_upgrade_reasons.pop(0)
        self.upgrades = draft_upgrades(self, self._rng)
        self.status = SessionStatus.UPGRADE

    def _resolve_versus_hits(self, now: int) -> None:
        hit_players = resolve_versus_combat(self.players, self.projectiles, now)
        for _ in hit_players:
            self._audio.play(CONFIG.hit_sound)

    def _check_pve_result(self) -> None:
        if not any(player.is_alive for player in self.players):
            self.status = SessionStatus.GAME_OVER

    def _check_versus_result(self) -> None:
        defeated = [player for player in self.players if not player.is_alive]
        if defeated:
            self.status = SessionStatus.GAME_OVER
            survivors = [player for player in self.players if player.is_alive]
            self.winner_id = survivors[0].player_id if survivors else None
