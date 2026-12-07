import unittest

from taco_trouble.game.progression import (
    INITIAL_EXPERIENCE_THRESHOLD,
    advance_experience,
)


class ExperienceProgressionTests(unittest.TestCase):
    def test_partial_experience_does_not_change_level_threshold(self) -> None:
        progress = advance_experience(
            level=1,
            experience=0,
            experience_to_next=INITIAL_EXPERIENCE_THRESHOLD,
            amount=6,
        )

        self.assertEqual(progress.level, 1)
        self.assertEqual(progress.experience, 6)
        self.assertEqual(progress.experience_to_next, 7)
        self.assertEqual(progress.levels_gained, 0)

    def test_multiple_thresholds_are_applied_in_order(self) -> None:
        progress = advance_experience(
            level=1,
            experience=6,
            experience_to_next=INITIAL_EXPERIENCE_THRESHOLD,
            amount=21,
        )

        self.assertEqual(progress.level, 3)
        self.assertEqual(progress.experience, 9)
        self.assertEqual(progress.experience_to_next, 15)
        self.assertEqual(progress.levels_gained, 2)


if __name__ == "__main__":
    unittest.main()
