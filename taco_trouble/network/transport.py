from typing import Protocol

from taco_trouble.input import PlayerInput


class InputTransport(Protocol):
    """Transport seam for future networked input; local play needs no network."""

    def send(self, player_id: int, command: PlayerInput) -> None: ...

    def receive(self) -> dict[int, PlayerInput]: ...

    def close(self) -> None: ...
