import random

import pygame

from taco_trouble.assets import AssetStore
from taco_trouble.audio import AudioService
from taco_trouble.config import CONFIG
from taco_trouble.game.combat.enemies import (
    BOSS_ARCHETYPE,
    archetype_for,
    create_enemy_image,
    enemy_velocity,
    health_bonus,
)
from taco_trouble.input import InputBindings, PlayerInput
from taco_trouble.game.world import RunStage


class Projectile(pygame.sprite.Sprite):
    def __init__(
        self,
        image: pygame.Surface,
        owner_id: int,
        center: tuple[int, int],
        direction: int | pygame.Vector2,
        speed: float = 560,
        damage: int = 1,
    ) -> None:
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(center=center)
        self.owner_id = owner_id
        self.velocity = (
            pygame.Vector2(0, direction * speed)
            if isinstance(direction, int)
            else pygame.Vector2(direction) * speed
        )
        self.damage = damage

    def update(self, delta_time: float) -> None:
        self.rect.x += round(self.velocity.x * delta_time)
        self.rect.y += round(self.velocity.y * delta_time)
        if (
            self.rect.right < 0
            or self.rect.left > CONFIG.width
            or self.rect.bottom < 0
            or self.rect.top > CONFIG.height
        ):
            self.kill()


class Player(pygame.sprite.Sprite):
    def __init__(
        self,
        player_id: int,
        assets: AssetStore,
        projectiles: pygame.sprite.Group,
        audio: AudioService,
        position: tuple[int, int],
        bounds: pygame.Rect,
        shot_direction: int = -1,
        tinted: bool = False,
    ) -> None:
        super().__init__()
        self.image = assets.image(CONFIG.player_ship).copy()
        if tinted:
            self.image.fill((95, 155, 255), special_flags=pygame.BLEND_RGB_MULT)
        if shot_direction > 0:
            self.image = pygame.transform.rotate(self.image, 180)
        self.rect = self.image.get_rect(center=position)
        self.player_id = player_id
        self.bounds = bounds.copy()
        self.bindings = InputBindings.for_player(player_id)
        self.projectiles = projectiles
        self.audio = audio
        self.shot_direction = shot_direction
        self.speed = 320.0
        self.fire_cooldown = 0.48
        self.projectiles_per_shot = 1
        self.projectile_damage = 1
        self.lives = 3
        self.invulnerable_until = 0
        self._shot_timer = 0.0
        self._projectile_image = assets.image(CONFIG.projectile)

    @property
    def is_alive(self) -> bool:
        return self.lives > 0

    def update(
        self,
        command: PlayerInput,
        delta_time: float,
        aim_target: tuple[int, int] | None = None,
        auto_fire: bool = False,
    ) -> None:
        if not self.is_alive:
            return

        self._shot_timer = max(0.0, self._shot_timer - delta_time)
        movement = pygame.Vector2(command.horizontal, command.vertical)
        if movement.length_squared():
            movement = movement.normalize()
            self.rect.x += round(movement.x * self.speed * delta_time)
            self.rect.y += round(movement.y * self.speed * delta_time)
        self.rect.clamp_ip(self.bounds)

        if (command.shoot or (auto_fire and aim_target is not None)) and self._shot_timer == 0:
            y = self.rect.top if self.shot_direction < 0 else self.rect.bottom
            origin = (self.rect.centerx, y)
            direction = pygame.Vector2(0, self.shot_direction)
            if aim_target is not None:
                direction = pygame.Vector2(aim_target) - pygame.Vector2(origin)
                if direction.length_squared():
                    direction = direction.normalize()
                else:
                    direction = pygame.Vector2(0, self.shot_direction)

            for shot_index in range(self.projectiles_per_shot):
                spread = (shot_index - (self.projectiles_per_shot - 1) / 2) * 12
                self.projectiles.add(
                    Projectile(
                        self._projectile_image,
                        self.player_id,
                        origin,
                        direction.rotate(spread),
                        damage=self.projectile_damage,
                    )
                )
            self._shot_timer = self.fire_cooldown
            self.audio.play(CONFIG.shoot_sound)

    def take_hit(self, now: int, invulnerability_ms: int = 800) -> bool:
        if not self.is_alive or now < self.invulnerable_until:
            return False
        self.lives -= 1
        self.invulnerable_until = now + invulnerability_ms
        if not self.is_alive:
            self.kill()
        return True


class ExperienceOrb(pygame.sprite.Sprite):
    def __init__(self, center: tuple[int, int], value: int = 1) -> None:
        super().__init__()
        self.image = pygame.Surface((18, 18), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (74, 226, 190), (9, 9), 8)
        pygame.draw.circle(self.image, (212, 255, 232), (7, 7), 3)
        self.rect = self.image.get_rect(center=center)
        self.position = pygame.Vector2(center)
        self.value = value

    def update(
        self,
        delta_time: float,
        players: list[Player],
        magnet_radius: float,
    ) -> None:
        nearby_players = [player for player in players if player.is_alive]
        if not nearby_players:
            return

        target = min(
            nearby_players,
            key=lambda player: self.position.distance_squared_to(player.rect.center),
        )
        offset = pygame.Vector2(target.rect.center) - self.position
        if 0 < offset.length_squared() <= magnet_radius * magnet_radius:
            self.position += offset.normalize() * 360 * delta_time
            self.rect.center = round(self.position.x), round(self.position.y)


class Enemy(pygame.sprite.Sprite):
    def __init__(
        self,
        position: tuple[int, int],
        variant: int,
        rng: random.Random,
        elite: bool = False,
        stage: RunStage = RunStage.SHIP,
        wave: int = 1,
        boss: bool = False,
    ) -> None:
        super().__init__()
        archetype = BOSS_ARCHETYPE if boss else archetype_for(variant, stage, wave)
        self.is_boss = boss
        self.is_elite = elite or boss
        self.image = create_enemy_image(archetype, self.is_elite)
        if boss:
            self.image = pygame.transform.scale_by(self.image, 1.65)
            self.image.fill((255, 127, 105), special_flags=pygame.BLEND_RGB_MULT)
        self.name = archetype.name
        self.health = (
            archetype.health
            + health_bonus(stage, wave)
            + (3 if self.is_elite else 0)
            + (4 if boss else 0)
        )
        self.max_health = self.health
        self.experience_value = archetype.experience + (3 if self.is_elite else 0)
        self.score_value = archetype.score + (20 if self.is_elite else 0) + (50 if boss else 0)
        self.shot_cooldown = archetype.shot_cooldown
        self.projectile_speed = archetype.projectile_speed
        self._shot_timer = (
            rng.uniform(1.6, archetype.shot_cooldown)
            if archetype.shot_cooldown is not None
            else 0.0
        )
        if self.is_elite and not boss:
            self.image = pygame.transform.scale_by(self.image, 1.2)
            self.image.fill((255, 196, 92), special_flags=pygame.BLEND_RGB_MULT)
        self.rect = self.image.get_rect(center=position)
        self.velocity_x, self.velocity_y = enemy_velocity(
            archetype, rng, stage=stage, elite=self.is_elite
        )

    def ready_to_shoot(self, delta_time: float) -> bool:
        if self.shot_cooldown is None:
            return False
        self._shot_timer = max(0.0, self._shot_timer - delta_time)
        if self._shot_timer:
            return False
        self._shot_timer = self.shot_cooldown
        return True

    def update(self, delta_time: float) -> None:
        self.rect.x += round(self.velocity_x * delta_time)
        self.rect.y += round(self.velocity_y * delta_time)
        if self.rect.left < 0 or self.rect.right > CONFIG.width:
            self.velocity_x *= -1
            self.rect.clamp_ip(pygame.Rect(0, 0, CONFIG.width, CONFIG.height))
        if self.rect.top < 36 or self.rect.bottom > CONFIG.height - 155:
            self.velocity_y *= -1
            self.rect.clamp_ip(pygame.Rect(0, 36, CONFIG.width, CONFIG.height - 191))
