import random

import pygame

from taco_trouble.assets import AssetStore
from taco_trouble.config import CONFIG
from taco_trouble.game.entities import Enemy


class WaveDirector:
    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng or random.Random()

    @staticmethod
    def enemy_count(wave: int) -> int:
        return min(4 + wave * 2, 18)

    def create_wave(self, wave: int, assets: AssetStore) -> pygame.sprite.Group:
        enemies = pygame.sprite.Group()
        count = self.enemy_count(wave)
        for index in range(count):
            margin = 55
            position = (
                self._rng.randint(margin, CONFIG.width - margin),
                self._rng.randint(160, 340),
            )
            enemies.add(Enemy(assets, position, index + wave, self._rng))
        return enemies
