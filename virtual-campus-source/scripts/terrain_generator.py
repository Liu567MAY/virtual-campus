"""Pure-Python planning for a low-poly Three.js Y-up terrain."""

from dataclasses import dataclass
import math

from asset_types import BoxPrimitive, ensure_snake_case, parse_hex_color


def _positive_finite(label: str, value: float) -> None:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{label} must be a positive finite number")


def _finite_pair(label: str, value: tuple[float, float]) -> tuple[float, float]:
    if not isinstance(value, tuple) or len(value) != 2:
        raise ValueError(f"{label} must be an (x, z) pair")
    if any(not isinstance(component, (int, float)) or isinstance(component, bool) or not math.isfinite(component) for component in value):
        raise ValueError(f"{label} must contain finite numbers")
    return value


@dataclass(frozen=True)
class TerrainConfig:
    """Dimensions and palette for a rectangular campus terrain, in metres."""

    name: str = "campus_base"
    width: float = 120.0
    length: float = 100.0
    ground_color: str = "#8a6f4d"
    grass_color: str = "#5f9f55"
    water_width: float = 28.0
    water_length: float = 20.0
    water_position: tuple[float, float] = (-35.0, 25.0)
    water_color: str = "#55a9c9"

    def __post_init__(self) -> None:
        ensure_snake_case(self.name)
        for label in ("width", "length", "water_width", "water_length"):
            _positive_finite(label, getattr(self, label))
        water_x, water_z = _finite_pair("water_position", self.water_position)
        parse_hex_color(self.ground_color)
        parse_hex_color(self.grass_color)
        parse_hex_color(self.water_color)
        if (
            abs(water_x) + self.water_width / 2 > self.width / 2
            or abs(water_z) + self.water_length / 2 > self.length / 2
        ):
            raise ValueError("water rectangle must remain inside the terrain rectangle")


def terrain_primitives(config: TerrainConfig) -> tuple[BoxPrimitive, ...]:
    """Return base, grass, and water boxes in deterministic render order."""
    water_x, water_z = config.water_position
    return (
        BoxPrimitive(
            name=f"geo_{config.name}",
            dimensions=(config.width, 0.2, config.length),
            location=(0.0, -0.1, 0.0),
            color=parse_hex_color(config.ground_color),
        ),
        BoxPrimitive(
            name=f"geo_{config.name}_grass",
            dimensions=(config.width, 0.04, config.length),
            location=(0.0, 0.02, 0.0),
            color=parse_hex_color(config.grass_color),
        ),
        BoxPrimitive(
            name=f"geo_{config.name}_water",
            dimensions=(config.water_width, 0.05, config.water_length),
            location=(water_x, 0.055, water_z),
            color=parse_hex_color(config.water_color),
        ),
    )
