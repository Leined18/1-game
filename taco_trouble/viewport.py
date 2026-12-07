import pygame


class Viewport:
    def __init__(
        self,
        window_size: tuple[int, int],
        logical_size: tuple[int, int],
    ) -> None:
        self.window_size = window_size
        self.logical_size = logical_size
        self.scale = min(
            window_size[0] / logical_size[0],
            window_size[1] / logical_size[1],
        )
        width = round(logical_size[0] * self.scale)
        height = round(logical_size[1] * self.scale)
        self.rect = pygame.Rect(
            (window_size[0] - width) // 2,
            (window_size[1] - height) // 2,
            width,
            height,
        )

    def to_logical(self, position: tuple[int, int]) -> tuple[int, int]:
        if not self.rect.collidepoint(position):
            return -1, -1
        return (
            round((position[0] - self.rect.left) / self.scale),
            round((position[1] - self.rect.top) / self.scale),
        )
