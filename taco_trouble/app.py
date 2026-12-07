import pygame

from taco_trouble.assets import AssetStore
from taco_trouble.audio import AudioService
from taco_trouble.config import CONFIG
from taco_trouble.input import InputSource, LocalKeyboardInput
from taco_trouble.scenes.menu import MenuScene
from taco_trouble.scenes.base import Scene


class GameApp:
    def __init__(self, input_source: InputSource | None = None) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((CONFIG.width, CONFIG.height))
        pygame.display.set_caption(CONFIG.title)
        self.assets = AssetStore()
        self.audio = AudioService(self.assets)
        self.audio.play_ambient(CONFIG.ambient_sound)
        self.input_source = input_source or LocalKeyboardInput()
        self.clock = pygame.time.Clock()
        self.scene: Scene = MenuScene(self)
        self.running = True
        self._fullscreen = False

    def change_scene(self, scene: Scene) -> None:
        self.scene = scene

    def toggle_fullscreen(self) -> None:
        self._fullscreen = not self._fullscreen
        if self._fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((CONFIG.width, CONFIG.height))
        self.scene.on_display_changed()

    def quit(self) -> None:
        self.running = False

    def run(self) -> None:
        try:
            while self.running:
                delta_time = min(self.clock.tick(CONFIG.fps) / 1000.0, 0.05)
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.quit()
                    else:
                        self.scene.handle_event(event)

                if not self.running:
                    break
                self.scene.update(delta_time)
                self.scene.draw(self.screen)
                pygame.display.flip()
        finally:
            pygame.quit()


def main() -> None:
    GameApp().run()
