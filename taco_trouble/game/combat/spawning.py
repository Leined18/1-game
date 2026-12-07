import pygame

from taco_trouble.assets import AssetStore
from taco_trouble.audio import AudioService
from taco_trouble.config import CONFIG
from taco_trouble.game.combat.entities import Player
from taco_trouble.modes import GameMode


def spawn_players(
    mode: GameMode,
    assets: AssetStore,
    projectiles: pygame.sprite.Group,
    audio: AudioService,
) -> list[Player]:
    players = []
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

        players.append(
            Player(
                player_id,
                assets,
                projectiles,
                audio,
                position,
                bounds,
                shot_direction,
                tinted=player_id == 2,
            )
        )
    return players
