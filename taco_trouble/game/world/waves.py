import random

import pygame

from taco_trouble.config import CONFIG
from taco_trouble.game.world import RunStage


class WaveDirector:
    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng or random.Random()

    @staticmethod
    def enemy_count(wave: int, stage: RunStage = RunStage.SHIP) -> int:
        if stage is RunStage.SPACE:
            return min(5, 2 + max(0, (wave - 5) // 2))
        return min(2 + wave, 8)

    def create_wave(
        self,
        wave: int,
        *,
        stage: RunStage = RunStage.SHIP,
        extra_enemies: int = 0,
    ) -> pygame.sprite.Group:
        from taco_trouble.game.combat import Enemy

        enemies = pygame.sprite.Group()
        count = min(self.enemy_count(wave, stage) + extra_enemies, 10)
        for index in range(count):
            if stage is RunStage.SPACE:
                position = (
                    round(CONFIG.width * (index + 1) / (count + 1)),
                    170 + (index % 2) * 92,
                )
            else:
                margin = 55
                position = (
                    self._rng.randint(margin, CONFIG.width - margin),
                    self._rng.randint(160, 340),
                )
            elite = wave % 3 == 0 and index == 0
            enemies.add(
                Enemy(
                    position,
                    index + wave - 1,
                    self._rng,
                    elite=elite,
                    stage=stage,
                    wave=wave,
                )
            )
        return enemies

    def create_boss(
        self,
        wave: int,
        *,
        stage: RunStage = RunStage.SHIP,
    ) -> pygame.sprite.Group:
        from taco_trouble.game.combat import Enemy

        boss = Enemy(
            (CONFIG.width // 2, 230),
            0,
            self._rng,
            elite=True,
            stage=stage,
            wave=wave,
            boss=True,
        )
        return pygame.sprite.Group(boss)
