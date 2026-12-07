import random
import unittest
from dataclasses import dataclass

from taco_trouble.game.run import apply_treasure_reward


@dataclass
class FakePlayer:
    lives: int
    projectile_damage: int = 1

    @property
    def is_alive(self) -> bool:
        return self.lives > 0


class TreasureRewardTests(unittest.TestCase):
    def test_repair_heals_living_players_up_to_five_lives(self) -> None:
        players = [FakePlayer(lives=4), FakePlayer(lives=5), FakePlayer(lives=0)]

        reward = apply_treasure_reward(players, random.Random(1))

        self.assertEqual([player.lives for player in players], [5, 5, 0])
        self.assertIn("recupera una vida", reward.message)
        self.assertEqual(reward.score_bonus, 60)
        self.assertEqual(reward.magnet_radius_bonus, 0)

    def test_repair_reports_when_no_living_player_can_be_healed(self) -> None:
        players = [FakePlayer(lives=5), FakePlayer(lives=0)]

        reward = apply_treasure_reward(players, random.Random(1))

        self.assertIn("ya tiene todas sus vidas", reward.message)

    def test_plasma_increases_damage_for_every_player(self) -> None:
        players = [FakePlayer(lives=3), FakePlayer(lives=0)]

        reward = apply_treasure_reward(players, random.Random(0))

        self.assertEqual([player.projectile_damage for player in players], [2, 2])
        self.assertIn("+1 daño", reward.message)
        self.assertEqual(reward.magnet_radius_bonus, 0)

    def test_magnet_reward_only_increases_the_magnet_radius(self) -> None:
        players = [FakePlayer(lives=3)]

        reward = apply_treasure_reward(players, random.Random(5))

        self.assertEqual(reward.magnet_radius_bonus, 100)
        self.assertEqual(players[0].lives, 3)
        self.assertEqual(players[0].projectile_damage, 1)


if __name__ == "__main__":
    unittest.main()
