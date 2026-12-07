import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from platform import system
from typing import Any

from taco_trouble.game.progression import RECIPES, RECIPES_BY_KEY, StartingRecipe


PROFILE_VERSION = 1


class ProfileStorageError(RuntimeError):
    """Raised when a player profile cannot be read or written safely."""


def default_profile_path() -> Path:
    operating_system = system()
    if operating_system == "Windows":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif operating_system == "Darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return root / "TacoTrouble" / "profile.json"


@dataclass
class PlayerProfile:
    completed_runs: int = 0
    best_score: int = 0
    best_wave: int = 0
    total_elite_kills: int = 0
    unlocked_recipes: set[str] = field(default_factory=lambda: {"classic"})
    selected_recipe: str = "classic"

    @property
    def available_recipes(self) -> tuple[StartingRecipe, ...]:
        return tuple(recipe for recipe in RECIPES if recipe.key in self.unlocked_recipes)

    @property
    def recipe(self) -> StartingRecipe:
        return RECIPES_BY_KEY[self.selected_recipe]

    def select_recipe(self, direction: int) -> bool:
        if direction not in (-1, 1):
            raise ValueError("Recipe selection direction must be -1 or 1.")
        recipes = self.available_recipes
        if len(recipes) < 2:
            return False
        current_index = next(
            index
            for index, recipe in enumerate(recipes)
            if recipe.key == self.selected_recipe
        )
        self.selected_recipe = recipes[(current_index + direction) % len(recipes)].key
        return True

    def record_run(
        self,
        *,
        score: int,
        wave: int,
        elite_kills: int,
    ) -> tuple[StartingRecipe, ...]:
        if min(score, wave, elite_kills) < 0:
            raise ValueError("Run results cannot contain negative values.")

        self.completed_runs += 1
        self.best_score = max(self.best_score, score)
        self.best_wave = max(self.best_wave, wave)
        self.total_elite_kills += elite_kills

        newly_unlocked = []
        for recipe in RECIPES:
            if recipe.key in self.unlocked_recipes:
                continue
            if (
                self.best_wave >= recipe.unlock_wave
                and self.total_elite_kills >= recipe.unlock_elite_kills
            ):
                self.unlocked_recipes.add(recipe.key)
                newly_unlocked.append(recipe)
        return tuple(newly_unlocked)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": PROFILE_VERSION,
            "completed_runs": self.completed_runs,
            "best_score": self.best_score,
            "best_wave": self.best_wave,
            "total_elite_kills": self.total_elite_kills,
            "unlocked_recipes": sorted(self.unlocked_recipes),
            "selected_recipe": self.selected_recipe,
        }

    @classmethod
    def from_dict(cls, data: Any) -> "PlayerProfile":
        if not isinstance(data, dict):
            raise ValueError("Profile data must be a JSON object.")
        if type(data.get("version")) is not int or data["version"] != PROFILE_VERSION:
            raise ValueError("Unsupported player profile version.")

        numeric_fields = ("completed_runs", "best_score", "best_wave", "total_elite_kills")
        for field_name in numeric_fields:
            value = data.get(field_name)
            if type(value) is not int or value < 0:
                raise ValueError(f"Invalid profile field: {field_name}.")

        unlocked = data.get("unlocked_recipes")
        if not isinstance(unlocked, list) or any(not isinstance(key, str) for key in unlocked):
            raise ValueError("Invalid unlocked recipe list.")
        unlocked_keys = set(unlocked)
        if "classic" not in unlocked_keys or not unlocked_keys.issubset(RECIPES_BY_KEY):
            raise ValueError("Profile contains an unknown or missing recipe unlock.")

        selected = data.get("selected_recipe")
        if not isinstance(selected, str) or selected not in unlocked_keys:
            raise ValueError("Selected recipe must be unlocked.")

        return cls(
            completed_runs=data["completed_runs"],
            best_score=data["best_score"],
            best_wave=data["best_wave"],
            total_elite_kills=data["total_elite_kills"],
            unlocked_recipes=unlocked_keys,
            selected_recipe=selected,
        )


class ProfileStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_profile_path()

    def load(self) -> PlayerProfile:
        try:
            contents = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return PlayerProfile()
        except UnicodeDecodeError as error:
            raise ProfileStorageError(f"Player profile is not valid UTF-8: {self.path}") from error
        except OSError as error:
            raise ProfileStorageError(f"Could not read player profile: {self.path}") from error

        try:
            data = json.loads(contents)
            return PlayerProfile.from_dict(data)
        except (json.JSONDecodeError, ValueError) as error:
            raise ProfileStorageError(f"Player profile is invalid: {self.path}") from error

    def save(self, profile: PlayerProfile) -> None:
        temporary_path: Path | None = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary_path = Path(file.name)
                json.dump(profile.to_dict(), file, ensure_ascii=False, indent=2)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary_path, self.path)
            temporary_path = None
        except OSError as error:
            raise ProfileStorageError(f"Could not save player profile: {self.path}") from error
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()
