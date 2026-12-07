from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum


class RunStage(Enum):
    SHIP = "ship"
    SPACE = "space"


class DoorKind(Enum):
    COMBAT = "combat"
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


def door_options(rng: random.Random, current_key: str) -> tuple[DoorOption, DoorOption]:
    combat_room = choose_combat_room(rng, current_key)
    options = [
        DoorOption(
            DoorKind.COMBAT,
            combat_room,
            "Una sala infestada; más enemigos y más experiencia.",
        ),
        DoorOption(
            DoorKind.TREASURE,
            TREASURE_ROOM,
            "Sin combate: encuentra suministros para reforzar la build.",
        ),
    ]
    rng.shuffle(options)
    return options[0], options[1]
