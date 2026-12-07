from collections.abc import Mapping

import pygame

from taco_trouble.assets import AssetStore
from taco_trouble.audio import AudioService
from taco_trouble.config import CONFIG
from taco_trouble.game.entities import Player
from taco_trouble.game.upgrades import UPGRADES, Upgrade
from taco_trouble.game.waves import WaveDirector
from taco_trouble.input import PlayerInput
from taco_trouble.modes import GameMode, SessionStatus


class GameSession:
    def __init__(
        self,
        mode: GameMode,
        assets: AssetStore,
        audio: AudioService,
        wave_director: WaveDirector | None = None,
    ) -> None:
        self.mode = mode
        self.players_group = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()
        self.projectiles = pygame.sprite.Group()
        self.players: list[Player] = []
        self.wave_director = wave_director or WaveDirector()
        self.score = 0
        self.wave = 1
        self.status = SessionStatus.PLAYING
        self.winner_id: int | None = None
        self.upgrades: tuple[Upgrade, ...] = ()
        self._assets = assets
        self._audio = audio

        for player_id in range(1, mode.player_count + 1):
            versus = mode is GameMode.VERSUS
            if versus:
                position = (CONFIG.width // 2, CONFIG.height - 82) if player_id == 1 else (
                    CONFIG.width // 2,
                    82,
                )
                bounds = pygame.Rect(
                    0,
                    CONFIG.height // 2 if player_id == 1 else 0,
                    CONFIG.width,
                    CONFIG.height // 2,
                )
                shot_direction = -1 if player_id == 1 else 1
            else:
                position = (
                    CONFIG.width // 2 + (player_id - 1) * 100,
                    CONFIG.height - 250,
                )
                bounds = pygame.Rect(0, 40, CONFIG.width, CONFIG.height - 80)
                shot_direction = -1

            player = Player(
                player_id,
                assets,
                self.projectiles,
                audio,
                position,
                bounds,
                shot_direction,
                tinted=player_id == 2,
            )
            self.players.append(player)
            self.players_group.add(player)

        if mode.is_roguelite:
            self._spawn_wave()

    def update(
        self,
        commands: Mapping[int, PlayerInput],
        delta_time: float,
        now: int,
    ) -> None:
        if self.status is not SessionStatus.PLAYING:
            return

        for player in self.players:
            player.update(commands.get(player.player_id, PlayerInput()), delta_time)
        self.enemies.update(delta_time)
        self.projectiles.update(delta_time)

        if self.mode is GameMode.VERSUS:
            self._resolve_versus_hits(now)
            self._check_versus_result()
        else:
            self._resolve_pve_hits(now)
            self._check_pve_result()

    def choose_upgrade(self, index: int) -> None:
        if self.status is not SessionStatus.UPGRADE:
            raise RuntimeError("An upgrade can only be chosen between waves.")
        if not 0 <= index < len(self.upgrades):
            raise IndexError(f"Upgrade index out of range: {index}")

        self.upgrades[index].apply(self.players)
        self.wave += 1
        self.upgrades = ()
        self.status = SessionStatus.PLAYING
        self._spawn_wave()

    def _spawn_wave(self) -> None:
        self.enemies = self.wave_director.create_wave(self.wave, self._assets)

    def _resolve_pve_hits(self, now: int) -> None:
        hits = pygame.sprite.groupcollide(self.enemies, self.projectiles, True, True)
        if hits:
            defeated = len(hits)
            self.score += defeated * 10 * self.wave
            self._audio.play(CONFIG.score_sound)

        for player in self.players:
            if player.is_alive and pygame.sprite.spritecollide(player, self.enemies, True):
                if player.take_hit(now):
                    self._audio.play(CONFIG.hit_sound)

        if not self.enemies:
            self.status = SessionStatus.UPGRADE
            self.upgrades = UPGRADES

    def _resolve_versus_hits(self, now: int) -> None:
        for projectile in list(self.projectiles):
            for player in self.players:
                if (
                    player.player_id != projectile.owner_id
                    and player.is_alive
                    and projectile.rect.colliderect(player.rect)
                ):
                    if player.take_hit(now):
                        self._audio.play(CONFIG.hit_sound)
                    projectile.kill()
                    break

    def _check_pve_result(self) -> None:
        if not any(player.is_alive for player in self.players):
            self.status = SessionStatus.GAME_OVER

    def _check_versus_result(self) -> None:
        defeated = [player for player in self.players if not player.is_alive]
        if defeated:
            self.status = SessionStatus.GAME_OVER
            survivors = [player for player in self.players if player.is_alive]
            self.winner_id = survivors[0].player_id if survivors else None
