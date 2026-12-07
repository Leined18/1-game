from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol


class TreasurePlayer(Protocol):
    @property
    def is_alive(self) -> bool: ...

    lives: int
    projectile_damage: int


@dataclass(frozen=True)
class TreasureReward:
    message: str
    score_bonus: int = 60
    magnet_radius_bonus: float = 0.0


def apply_treasure_reward(
    players: Iterable[TreasurePlayer],
    rng: random.Random,
) -> TreasureReward:
    reward = rng.choice(("repair", "plasma", "magnet"))
    if reward == "repair":
        healed = False
        for player in players:
            if player.is_alive and player.lives < 5:
                player.lives += 1
                healed = True
        message = (
            "Suministros médicos: todo el equipo recupera una vida."
            if healed
            else "Suministros médicos: el equipo ya tiene todas sus vidas."
        )
        return TreasureReward(message)

    if reward == "plasma":
        for player in players:
            player.projectile_damage += 1
        return TreasureReward("Núcleo de plasma: tus disparos hacen +1 daño.")

    return TreasureReward(
        "Maíz magnético: atraes experiencia desde más lejos.",
        magnet_radius_bonus=100,
    )
