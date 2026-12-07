from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StartingRecipe:
    key: str
    name: str
    description: str
    unlock_wave: int = 0
    unlock_elite_kills: int = 0
    fire_cooldown_multiplier: float = 1.0
    magnet_radius_bonus: float = 0.0


RECIPES = (
    StartingRecipe(
        "classic",
        "RECETA CLÁSICA",
        "Tu partida empieza sin ventajas ni desventajas.",
    ),
    StartingRecipe(
        "salsa_furia",
        "SALSA FURIOSA",
        "Empiezas con un 10% más de cadencia. Se desbloquea al llegar a la oleada 4.",
        unlock_wave=4,
        fire_cooldown_multiplier=0.9,
    ),
    StartingRecipe(
        "maiz_magnetico",
        "MAÍZ MAGNÉTICO",
        "Atraes experiencia desde más lejos. Se desbloquea al vencer a un élite.",
        unlock_elite_kills=1,
        magnet_radius_bonus=75.0,
    ),
)

RECIPES_BY_KEY = {recipe.key: recipe for recipe in RECIPES}


def recipe_by_key(key: str) -> StartingRecipe:
    try:
        return RECIPES_BY_KEY[key]
    except KeyError as error:
        raise ValueError(f"Unknown starting recipe: {key}") from error
