from enum import Enum


class GameMode(Enum):
    SOLO = "solo"
    COOP = "coop"
    VERSUS = "versus"

    @property
    def player_count(self) -> int:
        return 1 if self is GameMode.SOLO else 2

    @property
    def is_roguelite(self) -> bool:
        return self is not GameMode.VERSUS


class SessionStatus(Enum):
    PLAYING = "playing"
    UPGRADE = "upgrade"
    GAME_OVER = "game_over"
