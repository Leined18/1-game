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
from taco_trouble.game.combat.enemies import health_bonus
from taco_trouble.game.progression import (
    UPGRADES,
    UpgradeRarity,
    available_upgrades,
    draft_upgrades,
)
from taco_trouble.game.run import GameSession
from taco_trouble.game.world import DoorKind, RunStage, door_options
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

    def create_session_with_door_kind(
        self,
        kind: DoorKind,
        *,
        mode: GameMode = GameMode.SOLO,
        door_index: int | None = None,
    ) -> GameSession:
        for seed in range(100):
            session = GameSession(mode, self.assets, self.audio, seed=seed)
            session.enemies.empty()
            session.update({}, 0.0, pygame.time.get_ticks())
            has_route = (
                session.door_options[door_index].kind is kind
                if door_index is not None
                else any(option.kind is kind for option in session.door_options)
            )
            if has_route:
                return session
        self.fail(f"No route generated for {kind.value}.")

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
        session = self.create_session_with_door_kind(DoorKind.COMBAT, mode=GameMode.COOP)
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
        enemy = max(session.enemies, key=lambda candidate: candidate.experience_value)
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
        self.assertEqual(session.score, enemy.score_value * session.wave)
        self.assertEqual(len(session.experience_orbs), 1)
        orb = next(iter(session.experience_orbs))
        self.assertEqual(orb.value, max(1, enemy.experience_value - 1))

    def test_pve_auto_fire_requires_standing_still(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)

        session.update({1: PlayerInput(horizontal=1)}, 0.0, pygame.time.get_ticks())

        self.assertFalse(session.projectiles)
        session.update({}, 0.0, pygame.time.get_ticks())
        self.assertTrue(session.projectiles)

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

        session._gain_experience(7)
        self.assertEqual(session.level, 1)
        self.assertEqual(session.experience, 7)
        session._gain_experience(1)

        self.assertEqual(session.level, 2)
        self.assertEqual(session.experience, 0)
        self.assertEqual(session.experience_to_next, 13)

    def test_upgrade_draft_unlocks_synergy_and_hides_risky_card_at_low_health(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        session.upgrade_ranks.update(rapid_fire=1, double_tortilla=1)
        session.players[0].lives = 1

        available = {upgrade.key for upgrade in available_upgrades(session)}

        self.assertIn("taco_tempestad", available)
        self.assertNotIn("infernal_salsa", available)

    def test_upgrades_use_all_four_rarities_and_drafts_remain_unique(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio, seed=18)
        rarities = {upgrade.rarity for upgrade in UPGRADES}

        self.assertEqual(rarities, set(UpgradeRarity))
        drafted = draft_upgrades(session, random.Random(13))
        self.assertEqual(len(drafted), 3)
        self.assertEqual(len({upgrade.key for upgrade in drafted}), 3)

    def test_every_third_wave_has_an_elite_with_extra_health_and_xp(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio)
        session.wave = 3
        session._spawn_wave()

        elite = next(enemy for enemy in session.enemies if enemy.is_elite)

        self.assertGreaterEqual(elite.health, 4)
        self.assertGreaterEqual(elite.experience_value, 4)

    def test_enemy_health_scales_with_run_progress(self) -> None:
        self.assertEqual(health_bonus(RunStage.SHIP, 1), 0)
        self.assertEqual(health_bonus(RunStage.SHIP, 4), 1)
        self.assertGreater(health_bonus(RunStage.SPACE, 7), health_bonus(RunStage.SPACE, 5))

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
        session = self.create_session_with_door_kind(DoorKind.TREASURE)
        score_before = session.score

        treasure_door = next(
            index
            for index, option in enumerate(session.door_options)
            if option.kind is DoorKind.TREASURE
        )
        session.choose_door(treasure_door)

        self.assertIs(session.status, SessionStatus.TREASURE)
        self.assertGreaterEqual(session.score, score_before)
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
            if session.status not in (
                SessionStatus.ROOM_CHOICE,
                SessionStatus.DOOR_OPENING,
            ):
                break
            session.update(
                {1: PlayerInput(horizontal=-1)},
                0.05,
                pygame.time.get_ticks(),
            )

        self.assertIsNot(session.status, SessionStatus.ROOM_CHOICE)
        for _ in range(10):
            if session.status is not SessionStatus.DOOR_OPENING:
                break
            session.update({}, 0.05, pygame.time.get_ticks())
        if left_door.kind is DoorKind.TREASURE:
            self.assertIs(session.status, SessionStatus.TREASURE)
        elif left_door.kind in (DoorKind.ABILITY, DoorKind.DRAFT):
            self.assertIs(session.status, SessionStatus.UPGRADE)
            self.assertEqual(session.upgrade_reason, left_door.kind.value)
            self.assertEqual(
                len(session.upgrades),
                1 if left_door.kind is DoorKind.ABILITY else 3,
            )
        else:
            self.assertIs(session.status, SessionStatus.PLAYING)
            self.assertEqual(session.wave, 2)
            if left_door.kind is DoorKind.BOSS:
                self.assertEqual(len(session.enemies), 1)
                self.assertTrue(next(iter(session.enemies)).is_boss)
            else:
                self.assertEqual(session.room, left_door.room)

    def test_automatic_door_opens_before_entering_the_next_room(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio, seed=18)
        session.enemies.empty()
        session.update({}, 0.0, pygame.time.get_ticks())
        player = session.players[0]
        player.rect.center = session.door_rects[0].center

        session.update({}, 0.0, pygame.time.get_ticks())

        self.assertIs(session.status, SessionStatus.DOOR_OPENING)
        self.assertEqual(session.door_opening_index, 0)
        self.assertEqual(session.door_open_progress, 0.0)
        session.update({}, 0.2, pygame.time.get_ticks())
        self.assertIs(session.status, SessionStatus.DOOR_OPENING)
        self.assertGreater(session.door_open_progress, 0.0)
        session.update({}, 0.2, pygame.time.get_ticks())
        self.assertIsNot(session.status, SessionStatus.DOOR_OPENING)
        self.assertIsNone(session.door_opening_index)

    def test_front_door_uses_the_same_automatic_opening_flow(self) -> None:
        session = self.create_session_with_door_kind(DoorKind.COMBAT, door_index=2)
        session.players[0].rect.center = session.door_rects[2].center

        session.update({}, 0.0, pygame.time.get_ticks())

        self.assertIs(session.status, SessionStatus.DOOR_OPENING)
        self.assertEqual(session.door_opening_index, 2)
        session.update({}, 0.4, pygame.time.get_ticks())
        self.assertIs(session.status, SessionStatus.PLAYING)
        self.assertEqual(session.wave, 2)

    def test_ship_doors_are_visible_before_the_room_is_cleared(self) -> None:
        app = self.create_app(seed=18)
        scene = GameScene(app, GameMode.SOLO, seed=18)
        scene.session.enemies.empty()
        for player in scene.session.players:
            player.rect.center = (CONFIG.width // 2, CONFIG.height // 2)
        surface = pygame.Surface((CONFIG.width, CONFIG.height))

        scene.draw(surface)

        self.assertEqual(len(scene.session.door_rects), 3)
        for trigger in scene.session.door_rects:
            frame = trigger.inflate(-30, -18)
            self.assertEqual(
                surface.get_at((frame.left + 1, frame.centery))[:3],
                (80, 99, 112),
            )

    def test_four_ship_rooms_lead_to_a_tougher_ordered_space_journey(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio, seed=30)
        for room_index in range(session.ship_rooms_total):
            session.enemies.empty()
            session.update({}, 0.0, pygame.time.get_ticks())
            while session.status is SessionStatus.UPGRADE:
                session.choose_upgrade(0)
            if room_index < session.ship_rooms_total - 1:
                self.assertIs(session.status, SessionStatus.ROOM_CHOICE)
                session.choose_door(0)
                if session.status is SessionStatus.TREASURE:
                    session.continue_from_treasure()
                elif session.status is SessionStatus.UPGRADE:
                    session.choose_upgrade(0)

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

    def test_room_choices_show_three_distinct_random_routes(self) -> None:
        encountered_kinds: set[DoorKind] = set()
        for seed in range(30):
            options = door_options(random.Random(seed), "bridge")
            self.assertEqual(len(options), 3)
            self.assertEqual(len({option.kind for option in options}), 3)
            encountered_kinds.update(option.kind for option in options)

        self.assertEqual(encountered_kinds, set(DoorKind))

    def test_boss_door_creates_a_single_powerful_boss(self) -> None:
        session = self.create_session_with_door_kind(DoorKind.BOSS)
        boss_door = next(
            index
            for index, option in enumerate(session.door_options)
            if option.kind is DoorKind.BOSS
        )

        session.choose_door(boss_door)

        self.assertEqual(len(session.enemies), 1)
        boss = next(iter(session.enemies))
        self.assertTrue(boss.is_boss)
        self.assertTrue(boss.is_elite)
        self.assertGreaterEqual(boss.max_health, 15)
        self.assertIsNotNone(boss.shot_cooldown)

    def test_ability_and_draft_rooms_apply_their_reward_then_resume_combat(self) -> None:
        for kind, expected_count in ((DoorKind.ABILITY, 1), (DoorKind.DRAFT, 3)):
            with self.subTest(kind=kind):
                session = self.create_session_with_door_kind(kind)
                door_index = next(
                    index
                    for index, option in enumerate(session.door_options)
                    if option.kind is kind
                )

                session.choose_door(door_index)

                self.assertIs(session.status, SessionStatus.UPGRADE)
                self.assertEqual(len(session.upgrades), expected_count)
                session.choose_upgrade(0)

                self.assertIs(session.status, SessionStatus.PLAYING)
                self.assertTrue(session.enemies)

    def test_enemy_shooter_fires_a_colored_projectile(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio, seed=18)
        shooter = next(enemy for enemy in session.enemies if enemy.shot_cooldown is not None)
        shooter._shot_timer = 0.0

        session.update({1: PlayerInput(vertical=1)}, 0.0, pygame.time.get_ticks())

        self.assertEqual(len(session.enemy_projectiles), 1)
        projectile = next(iter(session.enemy_projectiles))
        self.assertGreater(projectile.velocity.length(), 0)
        self.assertIs(projectile.image, session._enemy_projectile_image)

    def test_enemy_projectile_damages_a_player_once(self) -> None:
        session = GameSession(GameMode.SOLO, self.assets, self.audio, seed=18)
        player = session.players[0]
        enemy = next(iter(session.enemies))
        enemy.rect.center = (100, 160)
        projectile = Projectile(
            session._enemy_projectile_image,
            owner_id=0,
            center=player.rect.center,
            direction=pygame.Vector2(0, 1),
            speed=0,
        )
        session.enemy_projectiles.add(projectile)
        starting_lives = player.lives

        session.update({}, 0.0, pygame.time.get_ticks() + 2000)

        self.assertEqual(player.lives, starting_lives - 1)
        self.assertFalse(session.enemy_projectiles)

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
