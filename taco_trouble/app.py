import secrets

import pygame

from taco_trouble.assets import AssetStore
from taco_trouble.audio import AudioService
from taco_trouble.config import CONFIG
from taco_trouble.input import InputSource, LocalKeyboardInput
from taco_trouble.modes import GameMode
from taco_trouble.profile import PlayerProfile, ProfileStorageError, ProfileStore
from taco_trouble.scenes.base import Scene
from taco_trouble.scenes.menu import MenuScene
from taco_trouble.viewport import Viewport


class GameApp:
    def __init__(
        self,
        input_source: InputSource | None = None,
        *,
        seed: int | None = None,
        profile_store: ProfileStore | None = None,
    ) -> None:
        if seed is not None and not 0 <= seed <= 0xFFFFFFFF:
            raise ValueError("The run seed must be an unsigned 32-bit integer.")
        self.profile_store = profile_store or ProfileStore()
        self.profile_warning: str | None = None
        self._profile_read_only = False
        try:
            self.profile: PlayerProfile = self.profile_store.load()
        except ProfileStorageError:
            self.profile = PlayerProfile()
            self.profile_warning = (
                "Perfil ilegible: se usa uno temporal y no se sobrescribirá el archivo."
            )
            self._profile_read_only = True
        pygame.init()
        self.window = pygame.display.set_mode((CONFIG.width, CONFIG.height))
        self.screen = pygame.Surface((CONFIG.width, CONFIG.height))
        pygame.display.set_caption(CONFIG.title)
        self.assets = AssetStore()
        self.audio = AudioService(self.assets)
        self.audio.play_ambient(CONFIG.ambient_sound)
        self.input_source = input_source or LocalKeyboardInput()
        self._fixed_seed = seed
        self.clock = pygame.time.Clock()
        self.scene: Scene = MenuScene(self)
        self.running = True
        self._fullscreen = False

    def change_scene(self, scene: Scene) -> None:
        self.scene = scene

    def show_menu(self) -> None:
        self.change_scene(MenuScene(self))

    def start_game(
        self,
        mode: GameMode,
        *,
        seed: int | None = None,
        recipe_key: str | None = None,
    ) -> None:
        from taco_trouble.scenes.game import GameScene

        run_seed = self.create_run_seed() if seed is None else seed
        selected_recipe = (
            self.profile.selected_recipe if recipe_key is None else recipe_key
        )
        self.change_scene(GameScene(self, mode, run_seed, selected_recipe))

    def create_run_seed(self) -> int:
        if self._fixed_seed is not None:
            return self._fixed_seed
        return secrets.randbits(32)

    def save_profile(self) -> bool:
        if self._profile_read_only:
            return False
        try:
            self.profile_store.save(self.profile)
        except ProfileStorageError:
            self.profile_warning = (
                "No se pudo guardar el perfil; comprueba el espacio y los permisos."
            )
            return False
        self.profile_warning = None
        return True

    def toggle_fullscreen(self) -> None:
        self._fullscreen = not self._fullscreen
        if self._fullscreen:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.window = pygame.display.set_mode((CONFIG.width, CONFIG.height))
        self.scene.on_display_changed()

    def quit(self) -> None:
        self.running = False

    def run(self) -> None:
        try:
            while self.running:
                delta_time = min(self.clock.tick(CONFIG.fps) / 1000.0, 0.05)
                for event in pygame.event.get():
                    event = self._map_mouse_event(event)
                    if event.type == pygame.QUIT:
                        self.quit()
                    else:
                        self.scene.handle_event(event)

                if not self.running:
                    break
                self.scene.update(delta_time)
                self.scene.draw(self.screen)
                self._present()
                pygame.display.flip()
        finally:
            pygame.quit()

    def _present(self) -> None:
        viewport = Viewport(self.window.get_size(), self.screen.get_size())
        self.window.fill((8, 10, 22))
        if viewport.rect.size == self.screen.get_size():
            self.window.blit(self.screen, viewport.rect)
        else:
            scaled = pygame.transform.smoothscale(self.screen, viewport.rect.size)
            self.window.blit(scaled, viewport.rect)

    def _map_mouse_event(self, event: pygame.event.Event) -> pygame.event.Event:
        if event.type not in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            return event
        viewport = Viewport(self.window.get_size(), self.screen.get_size())
        attributes = event.dict.copy()
        attributes["pos"] = viewport.to_logical(event.pos)
        if event.type == pygame.MOUSEMOTION:
            attributes["rel"] = (
                round(event.rel[0] / viewport.scale),
                round(event.rel[1] / viewport.scale),
            )
        return pygame.event.Event(event.type, attributes)


def main(seed: int | None = None) -> None:
    GameApp(seed=seed).run()
