from dataclasses import dataclass
from typing import Callable

from taco_trouble.game.entities import Player


@dataclass(frozen=True)
class Upgrade:
    name: str
    description: str
    apply: Callable[[list[Player]], None]


def _rapid_fire(players: list[Player]) -> None:
    for player in players:
        player.fire_cooldown = max(0.16, player.fire_cooldown * 0.82)


def _faster_ship(players: list[Player]) -> None:
    for player in players:
        player.speed = min(520.0, player.speed + 36.0)


def _team_repair(players: list[Player]) -> None:
    for player in players:
        if player.is_alive:
            player.lives = min(5, player.lives + 1)


UPGRADES = (
    Upgrade("SALSA RÁPIDA", "Dispara con más frecuencia", _rapid_fire),
    Upgrade("TURBO DE MAÍZ", "Aumenta la velocidad de la nave", _faster_ship),
    Upgrade("EXTRA DE VIDA", "Recupera una vida de equipo", _team_repair),
)
