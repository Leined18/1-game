from __future__ import annotations

from dataclasses import dataclass
import random

import pygame

from taco_trouble.game.world import RunStage


@dataclass(frozen=True)
class EnemyArchetype:
    key: str
    name: str
    color: tuple[int, int, int]
    health: int
    horizontal_speed: tuple[float, float]
    vertical_speed: tuple[float, float]
    experience: int
    score: int
    motif: str


ENEMIES = (
    EnemyArchetype("masa", "MASA SALTARINA", (241, 207, 151), 1, (65, 110), (45, 78), 1, 10, "dough"),
    EnemyArchetype("chile", "CHILE COHETE", (231, 82, 68), 2, (115, 165), (65, 108), 2, 15, "chili"),
    EnemyArchetype("cebolla", "CEBOLLA NINJA", (171, 117, 207), 2, (88, 132), (52, 94), 2, 16, "onion"),
    EnemyArchetype("batidor", "BATIDOR LOCO", (177, 205, 215), 3, (120, 170), (70, 120), 3, 22, "whisk"),
    EnemyArchetype("tortilla", "TORTILLA BLINDADA", (228, 172, 81), 4, (42, 72), (32, 58), 3, 24, "tortilla"),
    EnemyArchetype("salsa", "SALSA BRAVA", (207, 54, 74), 3, (70, 112), (54, 88), 3, 21, "sauce"),
)


def archetype_for(variant: int, stage: RunStage, wave: int) -> EnemyArchetype:
    if stage is RunStage.SHIP:
        available_count = min(len(ENEMIES), 2 + max(0, wave // 2))
    else:
        available_count = len(ENEMIES)
    return ENEMIES[variant % available_count]


def create_enemy_image(archetype: EnemyArchetype, elite: bool) -> pygame.Surface:
    image = pygame.Surface((56, 52), pygame.SRCALPHA)
    pygame.draw.ellipse(image, (8, 11, 19, 110), pygame.Rect(7, 40, 42, 9))
    color = archetype.color

    if archetype.motif == "dough":
        pygame.draw.ellipse(image, (194, 154, 105), pygame.Rect(11, 11, 36, 34))
        pygame.draw.ellipse(image, color, pygame.Rect(9, 8, 36, 34))
        for crumb in ((19, 18), (36, 16), (26, 34), (39, 31)):
            pygame.draw.circle(image, (255, 239, 199), crumb, 2)
        pygame.draw.ellipse(image, (255, 233, 185), pygame.Rect(16, 11, 11, 5))
    elif archetype.motif == "chili":
        pygame.draw.ellipse(image, color, pygame.Rect(14, 12, 27, 33))
        pygame.draw.ellipse(image, (244, 115, 82), pygame.Rect(16, 13, 14, 24))
        pygame.draw.polygon(image, color, [(17, 26), (24, 10), (40, 14), (44, 25), (33, 39)])
        pygame.draw.polygon(image, (102, 171, 91), [(24, 15), (22, 7), (29, 11), (35, 5), (34, 16)])
        pygame.draw.line(image, (106, 165, 84), (29, 10), (31, 3), 4)
    elif archetype.motif == "onion":
        pygame.draw.ellipse(image, (93, 61, 136), pygame.Rect(8, 12, 40, 34))
        pygame.draw.ellipse(image, color, pygame.Rect(11, 9, 34, 34))
        pygame.draw.ellipse(image, (211, 166, 229), pygame.Rect(17, 14, 22, 23), 3)
        pygame.draw.polygon(image, (109, 176, 93), [(21, 12), (24, 3), (29, 12)])
        pygame.draw.polygon(image, (119, 190, 96), [(28, 12), (37, 5), (34, 15)])
    elif archetype.motif == "whisk":
        pygame.draw.ellipse(image, (226, 242, 242), pygame.Rect(13, 4, 30, 29), 3)
        pygame.draw.arc(image, (107, 138, 150), pygame.Rect(18, 8, 20, 23), 0, 3.14, 2)
        pygame.draw.line(image, (190, 218, 223), (21, 9), (34, 30), 2)
        pygame.draw.line(image, (190, 218, 223), (35, 9), (22, 30), 2)
        pygame.draw.line(image, (107, 138, 150), (28, 29), (28, 47), 8)
        pygame.draw.line(image, (226, 242, 242), (28, 31), (28, 45), 3)
    elif archetype.motif == "tortilla":
        pygame.draw.ellipse(image, (142, 93, 47), pygame.Rect(7, 8, 42, 38))
        pygame.draw.ellipse(image, color, pygame.Rect(9, 7, 39, 36))
        pygame.draw.ellipse(image, (247, 211, 135), pygame.Rect(14, 12, 29, 25), 2)
        for spot in ((17, 19), (36, 16), (30, 32), (21, 28), (39, 28)):
            pygame.draw.circle(image, (181, 119, 56), spot, 2)
    else:
        pygame.draw.circle(image, color, (18, 27), 12)
        pygame.draw.ellipse(image, color, pygame.Rect(15, 13, 28, 29))
        pygame.draw.circle(image, (238, 94, 103), (40, 26), 9)
        pygame.draw.circle(image, (255, 153, 139), (16, 14), 5)
        pygame.draw.circle(image, (255, 153, 139), (39, 11), 4)
        pygame.draw.ellipse(image, (255, 151, 148), pygame.Rect(23, 12, 9, 5))

    if archetype.motif != "whisk":
        pygame.draw.circle(image, (47, 35, 38), (22, 25), 2)
        pygame.draw.circle(image, (47, 35, 38), (34, 25), 2)
        pygame.draw.arc(image, (106, 51, 45), pygame.Rect(22, 26, 12, 8), 3.14, 6.28, 2)
    else:
        pygame.draw.circle(image, (47, 35, 38), (23, 20), 2)
        pygame.draw.circle(image, (47, 35, 38), (33, 20), 2)

    if elite:
        pygame.draw.circle(image, (255, 210, 112), (28, 27), 25, 2)
        for point in ((28, 1), (52, 26), (28, 50), (4, 26)):
            pygame.draw.circle(image, (255, 225, 134), point, 2)
    return image


def health_bonus(stage: RunStage, wave: int) -> int:
    if stage is RunStage.SPACE:
        return 2 + max(0, (wave - 5) // 2)
    return max(0, (wave - 3) // 3)


def enemy_velocity(
    archetype: EnemyArchetype,
    rng: random.Random,
    *,
    stage: RunStage,
    elite: bool,
) -> tuple[float, float]:
    horizontal = rng.uniform(*archetype.horizontal_speed)
    vertical = rng.uniform(*archetype.vertical_speed)
    if stage is RunStage.SPACE:
        horizontal *= 0.82
        vertical *= 0.82
    if elite:
        horizontal *= 1.18
        vertical *= 1.18
    return rng.choice((-1, 1)) * horizontal, vertical
