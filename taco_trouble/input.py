from dataclasses import dataclass
from typing import Protocol

import pygame


@dataclass(frozen=True)
class PlayerInput:
    horizontal: int = 0
    vertical: int = 0
    shoot: bool = False


@dataclass(frozen=True)
class InputBindings:
    left: int
    right: int
    up: int
    down: int
    shoot: int

    @classmethod
    def for_player(cls, player_id: int) -> "InputBindings":
        if player_id == 1:
            return cls(pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s, pygame.K_r)
        if player_id == 2:
            return cls(
                pygame.K_LEFT,
                pygame.K_RIGHT,
                pygame.K_UP,
                pygame.K_DOWN,
                pygame.K_p,
            )
        raise ValueError(f"Unsupported local player id: {player_id}")


class InputSource(Protocol):
    def read(self) -> dict[int, PlayerInput]:
        """Return the latest command for each locally controlled player."""


class LocalKeyboardInput:
    def read(self) -> dict[int, PlayerInput]:
        keys = pygame.key.get_pressed()
        commands = {}
        for player_id in (1, 2):
            bindings = InputBindings.for_player(player_id)
            commands[player_id] = PlayerInput(
                horizontal=int(keys[bindings.right]) - int(keys[bindings.left]),
                vertical=int(keys[bindings.down]) - int(keys[bindings.up]),
                shoot=keys[bindings.shoot],
            )
        return commands
