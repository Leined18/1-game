import os
import random
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from taco_trouble.assets import AssetStore
from taco_trouble.audio import AudioService
from taco_trouble.config import CONFIG
from taco_trouble.game.combat import ExperienceOrb, Projectile
from taco_trouble.game.progression import UPGRADES, available_upgrades
from taco_trouble.game.run import GameSession
from taco_trouble.game.world import DoorKind, RunStage
from taco_trouble.scenes.effects import ParticleSystem
from taco_trouble.input import PlayerInput
from taco_trouble.modes import GameMode, SessionStatus
from taco_trouble.profile import ProfileStore
from taco_trouble.scenes.menu import MenuScene
from taco_trouble.app import GameApp
from taco_trouble.scenes.game import GameScene
from taco_trouble.viewport import Viewport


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

    def setUp(self) -> None:
        self._profile_directory = tempfile.TemporaryDirectory()
        self.profile_store = ProfileStore(
            Path(self._profile_directory.name) / "profile.json"
        )

    def tearDown(self) -> None:
        self._profile_directory.cleanup()

    def create_app(self, *, seed: int | None = None) -> GameApp:
        return GameApp(seed=seed, profile_store=self.profile_store)

    def test_modes_create_their_expected_players_and_gameplay(self) -> None:
        solo = GameSession(GameMode.SOLO, self.assets, self.audio)
        coop = GameSession(GameMode.COOP, self.assets, self.audio)
        versus = GameSession(GameMode.VERSUS, self.assets, self.audio)

        self.assertEqual(len(solo.players), 1)
        self.assertEqual(len(coop.players), 2)
        self.assertEqual(len(versus.players), 2)
        self.assertEqual(len(solo.enemies), 3)
        self.assertEqual(len(coop.enemies), 3)
        self.assertEqual(solo.players[0].rect.centery, 550)
        self.assertFalse(versus.enemies)
        self.assertLess(versus.players[0].shot_direction, 0)
        self.assertGreater(versus.players[1].shot_direction, 0)

    def test_seed_reproduces_wave_layout_and_upgrade_draft(self) -> None:
        first = GameSession(GameMode.SOLO, self.assets, self.audio, seed=1847)
        second = GameSession(GameMode.SOLO, self.assets, self.audio, seed=1847)
        first_wave = [
            (enemy.rect.center, enemy.velocity_x, enemy.velocity_y)
            for enemy in first.enemies
        ]
        second_wave = [
            (enemy.rect.center, enemy.velocity_x, enemy.velocity_y)
            for enemy in second.enemies
        ]
        self.assertEqual(first_wave, second_wave)

        first.wave = second.wave = 2
        first.enemies.empty()
        second.enemies.empty()
        first.update({}, 0.0, 0)
        second.update({}, 0.0, 0)

        self.assertEqual(
            [upgrade.key for upgrade in first.upgrades],
            [upgrade.key for upgrade in second.upgrades],
        )

    def test_starting_recipes_only_modify_roguelite_runs(self) -> None:
        spicy = GameSession(
            GameMode.SOLO,
            self.assets,
            self.audio,
            seed=1,
            recipe_key="salsa_furia",
        )
        versus = GameSession(
            GameMode.VERSUS,
            self.assets,
            self.audio,
            seed=1,
            recipe_key="salsa_furia",
        )

        self.assertAlmostEqual(spicy.players[0].fire_cooldown, 0.48 * 0.9)
        self.assertEqual(versus.players[0].fire_cooldown, 0.48)

    def test_wave_upgrade_is_offered_every_other_room(self) -> None:
        session = GameSession(GameMode.COOP, self.assets, self.audio)
        session.enemies.empty()

        session.update({}, 0.0, pygame.time.get_ticks())

        self.assertIs(session.status, SessionStatus.ROOM_CHOICE)
        combat_door = next(
            index
            for index, option in enumerate(session.door_options)
            if option.kind is DoorKind.COMBAT
        )
        session.choose_door(combat_door)
        self.assertIs(session.status, SessionStatus.PLAYING)
        self.assertEqual(session.wave, 2)
        self.assertEqual(len(session.enemies), 5)
        session.enemies.empty()
        session.update({}, 0.0, pygame.time.get_ticks())
        self.assertIs(session.status, SessionStatus.UPGRADE)
        self.assertEqual(session.upgrade_reason, "wave")
        session.choose_upgrade(0)
        self.assertIs(session.status, SessionStatus.ROOM_CHOICE)

    def test_rapid_fire_upgrade_reduces_the_cooldown(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        original_cooldown = session.players[0].fire_cooldown
        session.upgrades = (next(upgrade for upgrade in UPGRADES if upgrade.key == "rapid_fire"),)
        session.status = SessionStatus.UPGRADE

        session.choose_upgrade(0)

        self.assertLess(session.players[0].fire_cooldown, original_cooldown)

    def test_pve_auto_fires_and_eliminated_enemies_drop_experience(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        enemy = next(iter(session.enemies))
        session.projectiles.add(
            Projectile(
                self.assets.image(CONFIG.projectile),
                owner_id=1,
                center=enemy.rect.center,
                direction=-1,
                speed=0,
                damage=enemy.health,
            )
        )

        session.update({}, 0.0, pygame.time.get_ticks())

        self.assertTrue(session.projectiles)
        self.assertEqual(session.score, 10)
        self.assertEqual(len(session.experience_orbs), 1)

    def test_collecting_experience_opens_a_level_up_draft(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        player = session.players[0]
        orb = ExperienceOrb(player.rect.center, value=session.experience_to_next)
        session.experience_orbs.add(orb)

        session.update({}, 0.0, pygame.time.get_ticks())

        self.assertIs(session.status, SessionStatus.UPGRADE)
        self.assertEqual(session.upgrade_reason, "level")
        self.assertEqual(session.level, 2)
        self.assertEqual(session.experience, 0)
        self.assertEqual(len(session.upgrades), 3)

    def test_level_up_reward_is_followed_by_the_wave_reward(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        session.wave = 2
        session.enemies.empty()
        session.experience_orbs.add(
            ExperienceOrb(
                session.players[0].rect.center,
                value=session.experience_to_next,
            )
        )

        session.update({}, 0.0, pygame.time.get_ticks())

        self.assertEqual(session.upgrade_reason, "level")
        session.choose_upgrade(0)
        self.assertIs(session.status, SessionStatus.UPGRADE)
        self.assertEqual(session.upgrade_reason, "wave")
        self.assertEqual(session.wave, 2)
        session.choose_upgrade(0)
        self.assertIs(session.status, SessionStatus.ROOM_CHOICE)
        self.assertEqual(session.wave, 2)

    def test_level_up_threshold_increases_more_slowly(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)

        session._gain_experience(6)
        self.assertEqual(session.level, 1)
        self.assertEqual(session.experience, 6)
        session._gain_experience(1)

        self.assertEqual(session.level, 2)
        self.assertEqual(session.experience, 0)
        self.assertEqual(session.experience_to_next, 11)

    def test_upgrade_draft_unlocks_synergy_and_hides_risky_card_at_low_health(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        session.upgrade_ranks.update(rapid_fire=1, double_tortilla=1)
        session.players[0].lives = 1

        available = {upgrade.key for upgrade in available_upgrades(session)}

        self.assertIn("taco_tempestad", available)
        self.assertNotIn("infernal_salsa", available)

    def test_every_third_wave_has_an_elite_with_extra_health_and_xp(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        session.wave = 3
        session._spawn_wave()

        elite = next(enemy for enemy in session.enemies if enemy.is_elite)

        self.assertGreaterEqual(elite.health, 4)
        self.assertGreaterEqual(elite.experience_value, 4)

    def test_versus_does_not_use_pve_auto_fire(self) -> None:
        session = GameSession(GameMode.VERSUS, self.assets, self.audio)

        session.update({}, 0.0, pygame.time.get_ticks())

        self.assertFalse(session.projectiles)

    def test_pve_enemy_collision_costs_a_life(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        player = session.players[0]
        enemy = next(iter(session.enemies))
        enemy.health = 99
        enemy.rect.center = player.rect.center

        session.update({}, 0.0, pygame.time.get_ticks())

        self.assertEqual(player.lives, 2)
        self.assertTrue(enemy.alive())

    def test_treasure_door_grants_a_reward_before_entering_the_next_room(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio, seed=18)
        session.enemies.empty()
        session.update({}, 0.0, pygame.time.get_ticks())

        treasure_door = next(
            index
            for index, option in enumerate(session.door_options)
            if option.kind is DoorKind.TREASURE
        )
        session.choose_door(treasure_door)

        self.assertIs(session.status, SessionStatus.TREASURE)
        self.assertEqual(session.score, 60)
        self.assertIsNotNone(session.treasure_message)
        session.continue_from_treasure()
        self.assertIs(session.status, SessionStatus.PLAYING)
        self.assertEqual(session.wave, 2)

    def test_door_choice_requires_walking_into_the_left_or_right_threshold(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio, seed=18)
        session.enemies.empty()
        session.update({}, 0.0, pygame.time.get_ticks())
        self.assertIs(session.status, SessionStatus.ROOM_CHOICE)

        left_door = session.door_options[0]
        for _ in range(60):
            session.update({1: PlayerInput(horizontal=-1)}, 0.05, pygame.time.get_ticks())
            if session.status is not SessionStatus.ROOM_CHOICE:
                break

        self.assertIsNot(session.status, SessionStatus.ROOM_CHOICE)
        if left_door.kind is DoorKind.TREASURE:
            self.assertIs(session.status, SessionStatus.TREASURE)
        else:
            self.assertIs(session.status, SessionStatus.PLAYING)
            self.assertEqual(session.room, left_door.room)
            self.assertEqual(session.wave, 2)

    def test_four_ship_rooms_lead_to_a_tougher_ordered_space_journey(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio, seed=30)
        for room_index in range(session.ship_rooms_total):
            session.enemies.empty()
            session.update({}, 0.0, pygame.time.get_ticks())
            if session.status is SessionStatus.UPGRADE:
                session.choose_upgrade(0)
            if room_index < session.ship_rooms_total - 1:
                self.assertIs(session.status, SessionStatus.ROOM_CHOICE)
                combat_door = next(
                    index
                    for index, option in enumerate(session.door_options)
                    if option.kind is DoorKind.COMBAT
                )
                session.choose_door(combat_door)

        self.assertIs(session.status, SessionStatus.STAGE_TRANSITION)
        session.begin_space_journey()

        self.assertIs(session.stage, RunStage.SPACE)
        self.assertEqual(session.space_segment, 1)
        self.assertEqual(session.wave, 5)
        self.assertEqual(len(session.enemies), 2)
        self.assertTrue(all(enemy.max_health >= 3 for enemy in session.enemies))
        self.assertEqual(
            {enemy.name for enemy in session.enemies},
            {"TORTILLA BLINDADA", "SALSA BRAVA"},
        )
        ordered_positions = sorted(enemy.rect.centerx for enemy in session.enemies)
        self.assertLess(ordered_positions[0], ordered_positions[1])

    def test_invalid_upgrade_choice_is_reported(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        session.wave = 2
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
            app = self.create_app()
            app.scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key))
            self.assertIsInstance(app.scene, GameScene)
            self.assertIs(app.scene.mode, expected_mode)

    def test_fixed_app_seed_is_used_for_a_new_run(self) -> None:
        app = self.create_app(seed=0x5EED)
        app.scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1))

        self.assertIsInstance(app.scene, GameScene)
        self.assertEqual(app.scene.session.seed, 0x5EED)
        app.scene.session.status = SessionStatus.GAME_OVER
        app.scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))

        self.assertIsInstance(app.scene, GameScene)
        self.assertEqual(app.scene.session.seed, 0x5EED)

    def test_unreadable_profile_is_reported_without_overwriting_it(self) -> None:
        self.profile_store.path.parent.mkdir(parents=True, exist_ok=True)
        self.profile_store.path.write_text("invalid", encoding="utf-8")

        app = self.create_app()

        self.assertIsNotNone(app.profile_warning)
        self.assertFalse(app.save_profile())
        self.assertEqual(self.profile_store.path.read_text(encoding="utf-8"), "invalid")

    def test_menu_persists_recipe_choice_and_starts_with_it(self) -> None:
        profile = self.profile_store.load()
        profile.record_run(score=100, wave=4, elite_kills=1)
        self.profile_store.save(profile)
        app = self.create_app()

        app.scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT))
        app.scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1))

        self.assertIsInstance(app.scene, GameScene)
        self.assertEqual(app.scene.session.starting_recipe.key, "salsa_furia")
        self.assertEqual(self.profile_store.load().selected_recipe, "salsa_furia")

    def test_game_over_persists_records_and_new_recipe_unlocks_once(self) -> None:
        app = self.create_app()
        scene = GameScene(app, GameMode.SOLO, seed=7)
        scene.session.score = 800
        scene.session.wave = 4
        scene.session.elite_kills = 1
        scene.session.status = SessionStatus.GAME_OVER

        scene.update(0.0)
        scene.update(0.0)

        self.assertEqual(app.profile.completed_runs, 1)
        self.assertEqual(app.profile.best_score, 800)
        self.assertEqual(
            {recipe.key for recipe in scene.newly_unlocked},
            {"salsa_furia", "maiz_magnetico"},
        )
        self.assertEqual(
            self.profile_store.load().unlocked_recipes,
            {"classic", "salsa_furia", "maiz_magnetico"},
        )

    def test_menu_mouse_click_starts_the_selected_mode(self) -> None:
        app = self.create_app()
        app.scene.handle_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(500, 535))
        )

        self.assertIsInstance(app.scene, GameScene)
        self.assertIs(app.scene.mode, GameMode.COOP)

    def test_escape_opens_pause_and_pause_menu_returns_to_mode_menu(self) -> None:
        app = self.create_app()
        scene = GameScene(app, GameMode.SOLO)
        enemy = next(iter(scene.session.enemies))
        original_position = enemy.rect.center

        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        scene.update(1.0)
        self.assertTrue(scene.paused)
        self.assertEqual(enemy.rect.center, original_position)

        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))

        self.assertIsInstance(app.scene, MenuScene)

    def test_pause_restart_reuses_the_current_seed_and_recipe(self) -> None:
        app = self.create_app()
        scene = GameScene(app, GameMode.SOLO, seed=7, recipe_key="classic")

        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))

        self.assertIsInstance(app.scene, GameScene)
        self.assertEqual(app.scene.seed, 7)
        self.assertEqual(app.scene.recipe_key, "classic")

    def test_combat_particles_expire(self) -> None:
        particles = ParticleSystem(random.Random(0))
        particles.burst((100, 100), count=5)

        self.assertEqual(particles.particle_count, 5)
        particles.update(1.0)
        self.assertEqual(particles.particle_count, 0)

    def test_fullscreen_viewport_preserves_aspect_and_maps_mouse(self) -> None:
        viewport = Viewport((1920, 1080), (1000, 800))

        self.assertEqual(viewport.rect, pygame.Rect(285, 0, 1350, 1080))
        self.assertEqual(viewport.to_logical((960, 540)), (500, 400))
        self.assertEqual(viewport.to_logical((100, 100)), (-1, -1))


if __name__ == "__main__":
    unittest.main()
