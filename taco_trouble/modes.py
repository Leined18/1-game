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
    ROOM_CHOICE = "room_choice"
    DOOR_OPENING = "door_opening"
    TREASURE = "treasure"
    STAGE_TRANSITION = "stage_transition"
    GAME_OVER = "game_over"
