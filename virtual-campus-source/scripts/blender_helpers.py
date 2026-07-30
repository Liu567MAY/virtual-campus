"""Convert Y-up asset plans into Blender's Z-up mesh data."""

from dataclasses import dataclass
import base64
import math
from numbers import Real
from pathlib import Path
import struct
from typing import Any

from asset_types import BoxPrimitive, Color, MeshPrimitive, Primitive, Vec3, ensure_snake_case


@dataclass(frozen=True)
class BlenderMeshData:
    """Validated Blender-ready local mesh data."""

    name: str
    vertices: tuple[Vec3, ...]
    faces: tuple[tuple[int, ...], ...]
    location: Vec3
    color: Color


def _finite_number(label: str, value: object) -> float:
    if not isinstance(value, Real) or isinstance(value, bool):
        raise ValueError(f"{label} must contain finite numbers")
    normalized = float(value)
    if not math.isfinite(normalized):
        raise ValueError(f"{label} must contain finite numbers")
    return normalized


def _vec3(label: str, value: object) -> Vec3:
    if not isinstance(value, tuple) or len(value) != 3:
        raise ValueError(f"{label} must be an (x, y, z) tuple")
    return tuple(_finite_number(label, component) for component in value)  # type: ignore[return-value]


def _color(value: object) -> Color:
    if not isinstance(value, tuple) or len(value) != 4:
        raise ValueError("color must be an RGBA tuple")
    normalized = tuple(_finite_number("color", channel) for channel in value)
    if any(channel < 0.0 or channel > 1.0 for channel in normalized):
        raise ValueError("color channels must be in [0, 1]")
    return normalized  # type: ignore[return-value]


def _material_name(color: Color) -> str:
    """Encode every normalized RGBA double without quantizing color identity."""
    normalized = tuple(0.0 if channel == 0.0 else channel for channel in _color(color))
    encoded = base64.b32encode(struct.pack("!4d", *normalized)).decode("ascii")
    return f"mat_{encoded.rstrip('=').lower()}"


def y_up_to_z_up(vector: Vec3) -> Vec3:
    """Rotate one Three.js Y-up vector into Blender's Z-up coordinates."""
    x, y, z = _vec3("vector", vector)
    return (x, -z, y)


def y_up_dimensions_to_z_up(dimensions: Vec3) -> Vec3:
    """Reorder Y-up box dimensions for Blender's Z-up axes."""
    x, y, z = _vec3("dimensions", dimensions)
    return (x, z, y)


def _validate_box(primitive: BoxPrimitive) -> tuple[Vec3, Vec3, Color]:
    ensure_snake_case(primitive.name)
    dimensions = _vec3("box dimensions", primitive.dimensions)
    if any(component <= 0.0 for component in dimensions):
        raise ValueError("box dimensions must be positive finite numbers")
    location = _vec3("box location", primitive.location)
    color = _color(primitive.color)
    rotation = _finite_number("rotation_z_degrees", primitive.rotation_z_degrees)
    if rotation != 0.0:
        raise ValueError("legacy BoxPrimitive rotation_z_degrees must be zero")
    return dimensions, location, color


def _validate_mesh(primitive: MeshPrimitive) -> tuple[tuple[Vec3, ...], Vec3, Color]:
    ensure_snake_case(primitive.name)
    if not isinstance(primitive.vertices, tuple) or not primitive.vertices:
        raise ValueError("mesh vertices must be a non-empty tuple")
    vertices = tuple(_vec3("mesh vertex", vertex) for vertex in primitive.vertices)
    if not isinstance(primitive.faces, tuple) or not primitive.faces:
        raise ValueError("mesh faces must be a non-empty tuple")
    for face in primitive.faces:
        if not isinstance(face, tuple) or len(face) < 3:
            raise ValueError("mesh faces must have at least three indices")
        if any(not isinstance(index, int) or isinstance(index, bool) for index in face):
            raise ValueError("mesh face indices must be integers")
        if any(index < 0 or index >= len(vertices) for index in face):
            raise ValueError("mesh face indices must reference existing vertices")
    return vertices, _vec3("mesh location", primitive.location), _color(primitive.color)


def _box_mesh_data(primitive: BoxPrimitive) -> BlenderMeshData:
    dimensions, location, color = _validate_box(primitive)
    half_x, half_y, half_z = (component / 2.0 for component in dimensions)
    source_vertices = (
        (-half_x, -half_y, -half_z), (half_x, -half_y, -half_z),
        (half_x, -half_y, half_z), (-half_x, -half_y, half_z),
        (-half_x, half_y, -half_z), (half_x, half_y, -half_z),
        (half_x, half_y, half_z), (-half_x, half_y, half_z),
    )
    return BlenderMeshData(
        name=primitive.name,
        vertices=tuple(y_up_to_z_up(vertex) for vertex in source_vertices),
        faces=(
            (0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
            (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0),
        ),
        location=y_up_to_z_up(location),
        color=color,
    )


def _mesh_mesh_data(primitive: MeshPrimitive) -> BlenderMeshData:
    vertices, location, color = _validate_mesh(primitive)
    return BlenderMeshData(
        name=primitive.name,
        vertices=tuple(y_up_to_z_up(vertex) for vertex in vertices),
        faces=primitive.faces,
        location=y_up_to_z_up(location),
        color=color,
    )


def primitive_to_blender_mesh_data(primitive: Primitive) -> BlenderMeshData:
    """Validate and convert a supported Y-up primitive to Blender mesh data."""
    if isinstance(primitive, BoxPrimitive):
        return _box_mesh_data(primitive)
    if isinstance(primitive, MeshPrimitive):
        return _mesh_mesh_data(primitive)
    raise TypeError(f"unsupported primitive type: {type(primitive).__name__}")


def _load_bpy() -> Any:
    try:
        import bpy
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "Run this command through Blender: blender --background --python <script>"
        ) from error
    return bpy


class BlenderSceneBuilder:
    """Build a clean metric Blender scene without interactive operators."""

    def __init__(self, bpy_module: Any = None) -> None:
        self.bpy = bpy_module if bpy_module is not None else _load_bpy()
        self._materials: dict[Color, Any] = {}

    def clear_scene(self) -> None:
        for obj in tuple(self.bpy.data.objects):
            self.bpy.data.objects.remove(obj, do_unlink=True)
        for collection in tuple(self.bpy.data.collections):
            self.bpy.data.collections.remove(collection)
        for mesh in tuple(self.bpy.data.meshes):
            self.bpy.data.meshes.remove(mesh)
        for material in tuple(self.bpy.data.materials):
            self.bpy.data.materials.remove(material)
        self._materials.clear()

    def configure_units(self) -> None:
        units = self.bpy.context.scene.unit_settings
        units.system = "METRIC"
        units.scale_length = 1.0
        units.length_unit = "METERS"

    def initialize_scene(self) -> None:
        self.clear_scene()
        self.configure_units()

    def _collection(self, name: str) -> Any:
        ensure_snake_case(name)
        collection = self.bpy.data.collections.get(name)
        if collection is None:
            collection = self.bpy.data.collections.new(name)
            self.bpy.context.scene.collection.children.link(collection)
        return collection

    def material_for_color(self, color: Color) -> Any:
        normalized_color = _color(color)
        if normalized_color in self._materials:
            return self._materials[normalized_color]
        name = _material_name(normalized_color)
        material = self.bpy.data.materials.get(name)
        if material is None:
            material = self.bpy.data.materials.new(name=name)
        material.diffuse_color = normalized_color
        principled = material.node_tree.nodes.get("Principled BSDF")
        if principled is None:
            raise RuntimeError("Blender default material is missing its Principled BSDF node")
        principled.inputs["Base Color"].default_value = normalized_color
        self._materials[normalized_color] = material
        return material

    def add_primitive(self, primitive: Primitive, collection_name: str) -> Any:
        data = primitive_to_blender_mesh_data(primitive)
        if self.bpy.data.objects.get(data.name) is not None:
            raise ValueError(f"duplicate object name: {data.name}")
        collection = self._collection(collection_name)
        mesh = self.bpy.data.meshes.new(name=f"mesh_{data.name}")
        mesh.from_pydata(data.vertices, [], data.faces)
        mesh.update()
        obj = self.bpy.data.objects.new(name=data.name, object_data=mesh)
        obj.location = data.location
        obj["asset_name"] = data.name
        collection.objects.link(obj)
        obj.data.materials.append(self.material_for_color(data.color))
        return obj

    def save_blend(self, path: Path) -> None:
        output_path = Path(path)
        if output_path.suffix.lower() != ".blend":
            raise ValueError("blend output path must have a .blend suffix")
        output_path = output_path.resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.bpy.ops.wm.save_as_mainfile(filepath=str(output_path))
