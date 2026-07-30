from dataclasses import dataclass
import re
from typing import TypeAlias, Union

Color: TypeAlias = tuple[float, float, float, float]
Vec3: TypeAlias = tuple[float, float, float]

_SNAKE_CASE_PATTERN = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
_HEX_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


def ensure_snake_case(value: str) -> str:
    if not isinstance(value, str) or not _SNAKE_CASE_PATTERN.fullmatch(value):
        raise ValueError(f"asset name must be lowercase snake_case: {value!r}")
    return value


def parse_hex_color(value: str) -> Color:
    if not isinstance(value, str) or not _HEX_COLOR_PATTERN.fullmatch(value):
        raise ValueError(f"color must use #rrggbb format: {value!r}")
    return tuple(int(value[index:index + 2], 16) / 255 for index in (1, 3, 5)) + (1.0,)


@dataclass(frozen=True)
class BoxPrimitive:
    name: str
    dimensions: Vec3
    location: Vec3
    color: Color
    rotation_z_degrees: float = 0.0


@dataclass(frozen=True)
class MeshPrimitive:
    name: str
    vertices: tuple[Vec3, ...]
    faces: tuple[tuple[int, ...], ...]
    location: Vec3
    color: Color


Primitive: TypeAlias = Union[BoxPrimitive, MeshPrimitive]
