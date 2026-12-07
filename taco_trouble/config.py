from dataclasses import dataclass


@dataclass(frozen=True)
class GameConfig:
    width: int = 1000
    height: int = 800
    fps: int = 60
    title: str = "Taco Trouble"
    background: str = "space1.webp"
    player_ship: str = "nave_espacial.png"
    enemy_ships: tuple[str, str] = ("enemy1.png", "enemy2.png")
    projectile: str = "disparo.png"
    ambient_sound: str = "ambiental.mp3"
    shoot_sound: str = "disparo.wav"
    hit_sound: str = "Muerte.wav"
    score_sound: str = "Puntos.wav"


CONFIG = GameConfig()
