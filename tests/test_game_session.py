import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from taco_trouble.assets import AssetStore
from taco_trouble.audio import AudioService
from taco_trouble.config import CONFIG
from taco_trouble.game.entities import Projectile
from taco_trouble.game.session import GameSession
from taco_trouble.input import PlayerInput
from taco_trouble.modes import GameMode, SessionStatus
from taco_trouble.scenes.game import GameScene
from taco_trouble.app import GameApp


class GameSessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        pygame.display.set_mode((1000, 800))
        cls.assets = AssetStore()
        cls.audio = AudioService(cls.assets)

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_modes_create_their_expected_players_and_gameplay(self) -> None:
        solo = GameSession(GameMode.SOLO, self.assets, self.audio)
        coop = GameSession(GameMode.COOP, self.assets, self.audio)
        versus = GameSession(GameMode.VERSUS, self.assets, self.audio)

        self.assertEqual(len(solo.players), 1)
        self.assertEqual(len(coop.players), 2)
        self.assertEqual(len(versus.players), 2)
        self.assertEqual(len(solo.enemies), 6)
        self.assertEqual(len(coop.enemies), 6)
        self.assertEqual(solo.players[0].rect.centery, 550)
        self.assertFalse(versus.enemies)
        self.assertLess(versus.players[0].shot_direction, 0)
        self.assertGreater(versus.players[1].shot_direction, 0)

    def test_clearing_a_wave_offers_upgrade_and_advances_progression(self) -> None:
        session = GameSession(GameMode.COOP, self.assets, self.audio)
        original_cooldown = session.players[0].fire_cooldown
        session.enemies.empty()

        session.update({}, 0.0, pygame.time.get_ticks())

        self.assertIs(session.status, SessionStatus.UPGRADE)
        session.choose_upgrade(0)
        self.assertIs(session.status, SessionStatus.PLAYING)
        self.assertEqual(session.wave, 2)
        self.assertLess(session.players[0].fire_cooldown, original_cooldown)
        self.assertEqual(len(session.enemies), 8)

    def test_pve_enemy_collision_costs_a_life(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        player = session.players[0]
        enemy = next(iter(session.enemies))
        enemy.rect.center = player.rect.center

        session.update({}, 0.0, pygame.time.get_ticks())

        self.assertEqual(player.lives, 2)

    def test_invalid_upgrade_choice_is_reported(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        session.enemies.empty()
        session.update({}, 0.0, pygame.time.get_ticks())

        with self.assertRaises(IndexError):
            session.choose_upgrade(len(session.upgrades))

    def test_local_versus_ends_with_the_remaining_player_as_winner(self) -> None:
        session = GameSession(GameMode.VERSUS, self.assets, self.audio)
        target = session.players[1]

        for now in (1000, 2000, 3000):
            projectile = Projectile(
                self.assets.image(CONFIG.projectile),
                owner_id=1,
                center=target.rect.center,
                direction=-1,
                speed=0,
            )
            session.projectiles.add(projectile)
            session.update({}, 0.0, now)

        self.assertIs(session.status, SessionStatus.GAME_OVER)
        self.assertEqual(session.winner_id, 1)

    def test_menu_starts_each_local_mode(self) -> None:
        for key, expected_mode in (
            (pygame.K_1, GameMode.SOLO),
            (pygame.K_2, GameMode.COOP),
            (pygame.K_3, GameMode.VERSUS),
        ):
            app = GameApp()
            app.scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key))
            self.assertIsInstance(app.scene, GameScene)
            self.assertIs(app.scene.mode, expected_mode)
            pygame.quit()


if __name__ == "__main__":
    unittest.main()
