import tempfile
import unittest
from pathlib import Path

from taco_trouble.profile import PlayerProfile, ProfileStorageError, ProfileStore


class PlayerProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.store = ProfileStore(Path(self._directory.name) / "nested" / "profile.json")

    def tearDown(self) -> None:
        self._directory.cleanup()

    def test_missing_profile_starts_with_only_the_classic_recipe(self) -> None:
        profile = self.store.load()

        self.assertEqual(profile.completed_runs, 0)
        self.assertEqual(profile.unlocked_recipes, {"classic"})
        self.assertFalse(profile.select_recipe(1))

    def test_run_records_unlock_recipes_and_survive_a_round_trip(self) -> None:
        profile = PlayerProfile()

        unlocked = profile.record_run(score=420, wave=4, elite_kills=1)

        self.assertEqual(
            {recipe.key for recipe in unlocked},
            {"salsa_furia", "maiz_magnetico"},
        )
        self.assertTrue(profile.select_recipe(1))
        self.store.save(profile)

        loaded = self.store.load()

        self.assertEqual(loaded.to_dict(), profile.to_dict())
        self.assertEqual(loaded.selected_recipe, "salsa_furia")
        self.assertEqual(loaded.best_score, 420)
        self.assertEqual(loaded.total_elite_kills, 1)

    def test_corrupt_profile_is_reported_instead_of_silently_reset(self) -> None:
        self.store.path.parent.mkdir(parents=True)
        self.store.path.write_text("{broken", encoding="utf-8")

        with self.assertRaises(ProfileStorageError):
            self.store.load()

    def test_negative_run_results_are_rejected(self) -> None:
        profile = PlayerProfile()

        with self.assertRaises(ValueError):
            profile.record_run(score=-1, wave=1, elite_kills=0)


if __name__ == "__main__":
    unittest.main()
