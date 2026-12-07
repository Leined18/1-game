from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum


class RunStage(Enum):
    SHIP = "ship"
    SPACE = "space"


class DoorKind(Enum):
    COMBAT = "combat"
    BOSS = "boss"
    ABILITY = "ability"
    DRAFT = "draft"
    TREASURE = "treasure"


@dataclass(frozen=True)
class RoomTheme:
    key: str
    name: str
    detail: str
    wall_color: tuple[int, int, int]
    floor_color: tuple[int, int, int]
    accent_color: tuple[int, int, int]


@dataclass(frozen=True)
class DoorOption:
    kind: DoorKind
    room: RoomTheme
    description: str


SHIP_ROOMS = (
    RoomTheme("bridge", "PUENTE DE MANDO", "Luces de alerta parpadean", (23, 45, 59), (15, 28, 38), (74, 226, 190)),
    RoomTheme("galley", "COCINA ESTELAR", "Huele a salsa... y peligro", (59, 39, 43), (35, 25, 34), (248, 103, 90)),
    RoomTheme("engine", "SALA DE MÁQUINAS", "El reactor vibra bajo tus pies", (49, 42, 67), (27, 24, 44), (255, 185, 85)),
    RoomTheme("cargo", "BODEGA DE CARGA", "Cajas flotando por todas partes", (42, 54, 57), (24, 34, 39), (168, 205, 161)),
    RoomTheme("medbay", "ENFERMERÍA", "Suministros médicos dispersos", (37, 57, 61), (20, 36, 43), (125, 210, 220)),
)

TREASURE_ROOM = RoomTheme(
    "vault",
    "BÓVEDA DE SUMINISTROS",
    "Una caja de provisiones sigue intacta",
    (68, 51, 35),
    (39, 30, 26),
    (255, 205, 105),
)

BOSS_ROOM = RoomTheme(
    "boss",
    "CÁMARA DEL MOLE TITÁN",
    "Un olor oscuro y picante llena la cámara",
    (58, 31, 39),
    (31, 18, 27),
    (244, 91, 87),
)

ABILITY_ROOM = RoomTheme(
    "ability",
    "LABORATORIO DE SABORES",
    "Los ingredientes reaccionan a tu build",
    (30, 48, 65),
    (17, 29, 42),
    (87, 181, 255),
)

DRAFT_ROOM = RoomTheme(
    "draft",
    "CENTRO TÁCTICO",
    "Tres mejoras esperan a tu elección",
    (47, 36, 67),
    (26, 21, 43),
    (176, 120, 255),
)

SPACE_ROOM = RoomTheme(
    "space",
    "TRAVESÍA ESPACIAL",
    "La siguiente formación se aproxima",
    (12, 17, 38),
    (7, 10, 25),
    (130, 178, 255),
)


def choose_combat_room(rng: random.Random, current_key: str) -> RoomTheme:
    candidates = tuple(room for room in SHIP_ROOMS if room.key != current_key)
    return rng.choice(candidates)


def door_options(
    rng: random.Random,
    current_key: str,
) -> tuple[DoorOption, DoorOption, DoorOption]:
    kinds = rng.sample(tuple(DoorKind), 3)
    options = tuple(_door_option(kind, rng, current_key) for kind in kinds)
    return options[0], options[1], options[2]


def _door_option(kind: DoorKind, rng: random.Random, current_key: str) -> DoorOption:
    if kind is DoorKind.COMBAT:
        return DoorOption(
            kind,
            choose_combat_room(rng, current_key),
            "Riesgo: +1 enemigo. Ventaja: más XP y puntos.",
        )
    if kind is DoorKind.BOSS:
        return DoorOption(
            kind,
            BOSS_ROOM,
            "Enfrenta al Mole Titán: difícil, pero da mucha XP y puntos.",
        )
    if kind is DoorKind.ABILITY:
        return DoorOption(
            kind,
            ABILITY_ROOM,
            "Recibe una mejora aleatoria para una habilidad de tu build.",
        )
    if kind is DoorKind.DRAFT:
        return DoorOption(
            kind,
            DRAFT_ROOM,
            "Elige una de tres mejoras para personalizar tu build.",
        )
    return DoorOption(
        kind,
        TREASURE_ROOM,
        "Sin enemigos ni XP; gana un suministro de efecto aleatorio.",
    )
