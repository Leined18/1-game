from __future__ import annotations

from dataclasses import dataclass


INITIAL_EXPERIENCE_THRESHOLD = 7
EXPERIENCE_THRESHOLD_GROWTH = 4


@dataclass(frozen=True)
class ExperienceProgress:
    level: int
    experience: int
    experience_to_next: int
    levels_gained: int


def advance_experience(
    level: int,
    experience: int,
    experience_to_next: int,
    amount: int,
) -> ExperienceProgress:
    experience += amount
    levels_gained = 0
    while experience >= experience_to_next:
        experience -= experience_to_next
        level += 1
        experience_to_next += EXPERIENCE_THRESHOLD_GROWTH
        levels_gained += 1
    return ExperienceProgress(level, experience, experience_to_next, levels_gained)
