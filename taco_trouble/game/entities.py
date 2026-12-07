import random

import pygame

from taco_trouble.assets import AssetStore
from taco_trouble.audio import AudioService
from taco_trouble.config import CONFIG
from taco_trouble.input import InputBindings, PlayerInput


class Projectile(pygame.sprite.Sprite):
    def __init__(
        self,
        image: pygame.Surface,
        owner_id: int,
        center: tuple[int, int],
        direction: int,
        speed: float = 560,
    ) -> None:
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(center=center)
        self.owner_id = owner_id
        self.velocity_y = direction * speed

    def update(self, delta_time: float) -> None:
        self.rect.y += round(self.velocity_y * delta_time)
        if self.rect.bottom < 0 or self.rect.top > CONFIG.height:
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
        self.lives = 3
        self.invulnerable_until = 0
        self._shot_timer = 0.0
        self._projectile_image = assets.image(CONFIG.projectile)

    @property
    def is_alive(self) -> bool:
        return self.lives > 0

    def update(self, command: PlayerInput, delta_time: float) -> None:
        if not self.is_alive:
            return

        self._shot_timer = max(0.0, self._shot_timer - delta_time)
        movement = pygame.Vector2(command.horizontal, command.vertical)
        if movement.length_squared():
            movement = movement.normalize()
            self.rect.x += round(movement.x * self.speed * delta_time)
            self.rect.y += round(movement.y * self.speed * delta_time)
        self.rect.clamp_ip(self.bounds)

        if command.shoot and self._shot_timer == 0:
            y = self.rect.top if self.shot_direction < 0 else self.rect.bottom
            self.projectiles.add(
                Projectile(
                    self._projectile_image,
                    self.player_id,
                    (self.rect.centerx, y),
                    self.shot_direction,
                )
            )
            self._shot_timer = self.fire_cooldown
            self.audio.play(CONFIG.shoot_sound)

    def take_hit(self, now: int) -> bool:
        if not self.is_alive or now < self.invulnerable_until:
            return False
        self.lives -= 1
        self.invulnerable_until = now + 800
        if not self.is_alive:
            self.kill()
        return True


class Enemy(pygame.sprite.Sprite):
    def __init__(
        self,
        assets: AssetStore,
        position: tuple[int, int],
        variant: int,
        rng: random.Random,
    ) -> None:
        super().__init__()
        self.image = assets.image(CONFIG.enemy_ships[variant % len(CONFIG.enemy_ships)])
        self.rect = self.image.get_rect(center=position)
        self.velocity_x = rng.choice((-1, 1)) * rng.uniform(75, 190)
        self.velocity_y = rng.uniform(55, 125)

    def update(self, delta_time: float) -> None:
        self.rect.x += round(self.velocity_x * delta_time)
        self.rect.y += round(self.velocity_y * delta_time)
        if self.rect.left < 0 or self.rect.right > CONFIG.width:
            self.velocity_x *= -1
            self.rect.clamp_ip(pygame.Rect(0, 0, CONFIG.width, CONFIG.height))
        if self.rect.top < 36 or self.rect.bottom > CONFIG.height - 155:
            self.velocity_y *= -1
            self.rect.clamp_ip(pygame.Rect(0, 36, CONFIG.width, CONFIG.height - 191))
