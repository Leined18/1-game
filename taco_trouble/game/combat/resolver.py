from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import pygame

from taco_trouble.game.combat.entities import Enemy, Player


PVE_INVULNERABILITY_MS = 1200


@dataclass(frozen=True)
class CombatResolution:
    hit_players: tuple[Player, ...]
    defeated_enemies: tuple[Enemy, ...]


def resolve_pve_combat(
    players: Iterable[Player],
    enemies: pygame.sprite.Group,
    projectiles: pygame.sprite.Group,
    now: int,
) -> CombatResolution:
    hit_players: list[Player] = []
    for player in players:
        if not player.is_alive:
            continue
        collisions = pygame.sprite.spritecollide(player, enemies, False)
        if collisions and player.take_hit(now, invulnerability_ms=PVE_INVULNERABILITY_MS):
            offset = pygame.Vector2(player.rect.center) - pygame.Vector2(
                collisions[0].rect.center
            )
            if offset.length_squared():
                player.rect.center += offset.normalize() * 18
                player.rect.clamp_ip(player.bounds)
            hit_players.append(player)

    defeated: list[Enemy] = []
    for projectile in list(projectiles):
        for enemy in list(enemies):
            if projectile.rect.colliderect(enemy.rect):
                enemy.health -= projectile.damage
                projectile.kill()
                if enemy.health <= 0:
                    enemy.kill()
                    defeated.append(enemy)
                break

    return CombatResolution(tuple(hit_players), tuple(defeated))


def resolve_versus_combat(
    players: Sequence[Player],
    projectiles: pygame.sprite.Group,
    now: int,
) -> tuple[Player, ...]:
    hit_players: list[Player] = []
    for projectile in list(projectiles):
        for player in players:
            if (
                player.player_id != projectile.owner_id
                and player.is_alive
                and projectile.rect.colliderect(player.rect)
            ):
                if player.take_hit(now):
                    hit_players.append(player)
                projectile.kill()
                break
    return tuple(hit_players)


def resolve_enemy_projectiles(
    players: Iterable[Player],
    projectiles: pygame.sprite.Group,
    now: int,
) -> tuple[Player, ...]:
    hit_players: list[Player] = []
    for projectile in list(projectiles):
        for player in players:
            if player.is_alive and projectile.rect.colliderect(player.rect):
                if player.take_hit(now, invulnerability_ms=PVE_INVULNERABILITY_MS):
                    hit_players.append(player)
                projectile.kill()
                break
    return tuple(hit_players)
