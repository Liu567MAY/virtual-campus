"""Pure-Python, Three.js Y-up low-poly building plans."""

from dataclasses import dataclass
import math
from numbers import Real

from asset_types import Color, MeshPrimitive, Vec3, ensure_snake_case, parse_hex_color


SUPPORTED_ROOF_TYPES = frozenset(("flat", "pitched"))


@dataclass(frozen=True)
class BuildingPrimitive:
    """An immutable building composite with local mesh geometry."""

    name: str
    dimensions: Vec3
    position: Vec3
    color: Color
    roof_type: str
    body: MeshPrimitive
    roof: MeshPrimitive


def _finite_number(label: str, value: Real) -> float:
    if not isinstance(value, Real) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite real number")
    try:
        normalized = float(value)
    except OverflowError as error:
        raise ValueError(f"{label} must be a finite real number") from error
    if not math.isfinite(normalized):
        raise ValueError(f"{label} must be a finite real number")
    return normalized


def _positive_finite(label: str, value: Real) -> float:
    normalized = _finite_number(label, value)
    if normalized <= 0.0:
        raise ValueError(f"{label} must be a positive finite real number")
    return normalized


def _position(value: tuple[Real, Real, Real]) -> Vec3:
    if not isinstance(value, tuple) or len(value) != 3:
        raise ValueError("position must be an (x, y, z) tuple")
    return tuple(_finite_number("position", component) for component in value)  # type: ignore[return-value]


def _validate_mesh(vertices: tuple[Vec3, ...], faces: tuple[tuple[int, ...], ...], position: Vec3) -> None:
    for vertex in vertices:
        if not all(math.isfinite(component) for component in vertex):
            raise ValueError("building mesh vertices must be finite")
        if not all(math.isfinite(component + offset) for component, offset in zip(vertex, position)):
            raise ValueError("building world-space vertices must be finite")
    for face in faces:
        if len(face) < 3 or any(index < 0 or index >= len(vertices) for index in face):
            raise ValueError("building mesh faces must reference existing vertices")


def _mesh(name: str, vertices: tuple[Vec3, ...], faces: tuple[tuple[int, ...], ...], position: Vec3, color: Color) -> MeshPrimitive:
    _validate_mesh(vertices, faces, position)
    return MeshPrimitive(name=name, vertices=vertices, faces=faces, location=position, color=color)


def generate_building(
    name: str,
    width: Real,
    length: Real,
    height: Real,
    position: tuple[Real, Real, Real] = (0.0, 0.0, 0.0),
    color: str = "#e7d7b7",
    roof_type: str = "flat",
) -> BuildingPrimitive:
    """Return an immutable, locally-modelled rectangular building composite."""
    ensure_snake_case(name)
    normalized_width = _positive_finite("width", width)
    normalized_length = _positive_finite("length", length)
    normalized_height = _positive_finite("height", height)
    normalized_position = _position(position)
    material_color = parse_hex_color(color)
    if not isinstance(roof_type, str) or roof_type not in SUPPORTED_ROOF_TYPES:
        raise ValueError("roof_type must be either 'flat' or 'pitched'")

    half_width = normalized_width / 2.0
    half_length = normalized_length / 2.0
    body_vertices: tuple[Vec3, ...] = (
        (-half_width, 0.0, -half_length), (half_width, 0.0, -half_length),
        (half_width, 0.0, half_length), (-half_width, 0.0, half_length),
        (-half_width, normalized_height, -half_length), (half_width, normalized_height, -half_length),
        (half_width, normalized_height, half_length), (-half_width, normalized_height, half_length),
    )
    body = _mesh(
        f"geo_{name}_body",
        body_vertices,
        ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)),
        normalized_position,
        material_color,
    )

    eaves: tuple[Vec3, ...] = (
        (-half_width, normalized_height, -half_length),
        (half_width, normalized_height, -half_length),
        (half_width, normalized_height, half_length),
        (-half_width, normalized_height, half_length),
    )
    if roof_type == "flat":
        roof = _mesh(
            f"roof_{name}", eaves, ((0, 1, 2, 3),), normalized_position, material_color
        )
    else:
        rise = min(normalized_width, normalized_length) * 0.25
        ridge_height = normalized_height + rise
        roof_vertices = eaves + (
            (0.0, ridge_height, -half_length), (0.0, ridge_height, half_length),
        )
        roof = _mesh(
            f"roof_{name}",
            roof_vertices,
            ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)),
            normalized_position,
            material_color,
        )

    return BuildingPrimitive(
        name=name,
        dimensions=(normalized_width, normalized_height, normalized_length),
        position=normalized_position,
        color=material_color,
        roof_type=roof_type,
        body=body,
        roof=roof,
    )
