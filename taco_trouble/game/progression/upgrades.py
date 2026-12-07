from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from taco_trouble.game.run.session import GameSession


class UpgradeRarity(Enum):
    RARE = "Raro"
    EPIC = "Épico"
    LEGENDARY = "Legendario"
    MYTHIC = "Mítico"


RARITY_WEIGHTS = {
    UpgradeRarity.RARE: 55,
    UpgradeRarity.EPIC: 28,
    UpgradeRarity.LEGENDARY: 14,
    UpgradeRarity.MYTHIC: 3,
}


@dataclass(frozen=True)
class Upgrade:
    key: str
    name: str
    description: str
    max_rank: int | None
    apply: Callable[[GameSession], None]
    requires: tuple[str, ...] = ()
    life_cost: int = 0
    rarity: UpgradeRarity = UpgradeRarity.RARE


def _rapid_fire(session: GameSession) -> None:
    for player in session.players:
        player.fire_cooldown = max(0.16, player.fire_cooldown * 0.82)


def _double_tortilla(session: GameSession) -> None:
    for player in session.players:
        player.projectiles_per_shot += 1


def _magnetic_corn(session: GameSession) -> None:
    session.magnet_radius += 70


def _nacho_turbo(session: GameSession) -> None:
    for player in session.players:
        player.speed = min(520.0, player.speed + 36.0)


def _double_cheese(session: GameSession) -> None:
    for player in session.players:
        player.projectile_damage += 1


def _team_repair(session: GameSession) -> None:
    for player in session.players:
        if player.is_alive:
            player.lives = min(5, player.lives + 1)


def _taco_tempestad(session: GameSession) -> None:
    for player in session.players:
        player.projectiles_per_shot += 1
        player.fire_cooldown = max(0.16, player.fire_cooldown * 0.85)


def _infernal_salsa(session: GameSession) -> None:
    for player in session.players:
        if player.is_alive:
            player.lives -= 1
        player.projectile_damage += 2
        player.fire_cooldown = max(0.16, player.fire_cooldown * 0.75)


def _house_special(session: GameSession) -> None:
    for player in session.players:
        if player.is_alive:
            if player.lives < 5:
                player.lives += 1
            else:
                player.projectile_damage += 1


UPGRADES = (
    Upgrade("rapid_fire", "SALSA FURIOSA", "Dispara más rápido", 3, _rapid_fire),
    Upgrade(
        "double_tortilla",
        "DOBLE TORTILLA",
        "Añade un proyectil por disparo",
        2,
        _double_tortilla,
    ),
    Upgrade(
        "magnetic_corn",
        "MAÍZ MAGNÉTICO",
        "Atrae chispas de experiencia",
        2,
        _magnetic_corn,
    ),
    Upgrade("nacho_turbo", "NACHO TURBO", "Aumenta tu velocidad", 3, _nacho_turbo),
    Upgrade(
        "double_cheese",
        "QUESO CONCENTRADO",
        "Tus disparos hacen más daño",
        2,
        _double_cheese,
        rarity=UpgradeRarity.EPIC,
    ),
    Upgrade("team_repair", "AGUACATE EXTRA", "Recupera una vida", 2, _team_repair),
    Upgrade(
        "taco_tempestad",
        "TACO TEMPESTAD",
        "Sinergia: más proyectiles y cadencia",
        1,
        _taco_tempestad,
        requires=("rapid_fire", "double_tortilla"),
        rarity=UpgradeRarity.MYTHIC,
    ),
    Upgrade(
        "infernal_salsa",
        "SALSA INFERNAL",
        "+2 daño y más cadencia; pierdes una vida",
        3,
        _infernal_salsa,
        life_cost=1,
        rarity=UpgradeRarity.LEGENDARY,
    ),
    Upgrade(
        "house_special",
        "SABOR DE LA CASA",
        "Cura una vida o potencia el daño",
        None,
        _house_special,
        rarity=UpgradeRarity.LEGENDARY,
    ),
)


def available_upgrades(session: GameSession) -> tuple[Upgrade, ...]:
    alive_players = [player for player in session.players if player.is_alive]
    return tuple(
        upgrade
        for upgrade in UPGRADES
        if (
            upgrade.max_rank is None
            or session.upgrade_ranks.get(upgrade.key, 0) < upgrade.max_rank
        )
        and all(session.upgrade_ranks.get(required, 0) > 0 for required in upgrade.requires)
        and all(player.lives > upgrade.life_cost for player in alive_players)
    )


def draft_upgrades(
    session: GameSession,
    rng: random.Random,
) -> tuple[Upgrade, ...]:
    candidates = list(available_upgrades(session))
    if not candidates:
        raise RuntimeError("No upgrades are available for this reward.")
    count = min(3, len(candidates))
    drafted: list[Upgrade] = []
    for _ in range(count):
        total_weight = sum(RARITY_WEIGHTS[upgrade.rarity] for upgrade in candidates)
        ticket = rng.random() * total_weight
        for upgrade in candidates:
            ticket -= RARITY_WEIGHTS[upgrade.rarity]
            if ticket < 0:
                drafted.append(upgrade)
                candidates.remove(upgrade)
                break
    return tuple(drafted)
