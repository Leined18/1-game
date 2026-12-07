import sys
from pathlib import Path

import pygame


def asset_path(filename: str) -> Path:
    bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return bundle_dir / "assets" / filename


class AssetStore:
    def __init__(self) -> None:
        self._images: dict[str, pygame.Surface] = {}
        self._sounds: dict[str, pygame.mixer.Sound] = {}

    def image(self, filename: str) -> pygame.Surface:
        if filename not in self._images:
            self._images[filename] = pygame.image.load(str(asset_path(filename))).convert_alpha()
        return self._images[filename]

    def sound(self, filename: str) -> pygame.mixer.Sound | None:
        if pygame.mixer.get_init() is None:
            return None
        if filename not in self._sounds:
            self._sounds[filename] = pygame.mixer.Sound(str(asset_path(filename)))
        return self._sounds[filename]
