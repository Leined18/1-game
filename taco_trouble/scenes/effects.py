from dataclasses import dataclass
import math
import random

import pygame


SALSA_PALETTE = ((255, 190, 88), (255, 110, 82), (255, 241, 210))


@dataclass
class Particle:
    position: pygame.Vector2
    velocity: pygame.Vector2
    color: tuple[int, int, int]
    lifetime: float
    radius: int
    age: float = 0.0

    @property
    def alive(self) -> bool:
        return self.age < self.lifetime


class ParticleSystem:
    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng or random.Random()
        self._particles: list[Particle] = []

    def burst(
        self,
        center: tuple[int, int],
        palette: tuple[tuple[int, int, int], ...] = SALSA_PALETTE,
        count: int = 14,
    ) -> None:
        for _ in range(count):
            angle = self._rng.uniform(0, math.tau)
            speed = self._rng.uniform(55, 230)
            self._particles.append(
                Particle(
                    position=pygame.Vector2(center),
                    velocity=pygame.Vector2(math.cos(angle), math.sin(angle)) * speed,
                    color=self._rng.choice(palette),
                    lifetime=self._rng.uniform(0.24, 0.58),
                    radius=self._rng.randint(2, 5),
                )
            )

    def update(self, delta_time: float) -> None:
        for particle in self._particles:
            particle.position += particle.velocity * delta_time
            particle.velocity *= max(0.0, 1.0 - 2.8 * delta_time)
            particle.age += delta_time
        self._particles = [particle for particle in self._particles if particle.alive]

    def draw(self, surface: pygame.Surface) -> None:
        for particle in self._particles:
            remaining = 1.0 - particle.age / particle.lifetime
            color = tuple(round(channel * remaining) for channel in particle.color)
            radius = max(1, round(particle.radius * remaining))
            pygame.draw.circle(
                surface,
                color,
                (round(particle.position.x), round(particle.position.y)),
                radius,
            )

    @property
    def particle_count(self) -> int:
        return len(self._particles)
