"""Export validated Blender mesh scenes and logical assets as binary glTF."""

from collections.abc import Sequence
import json
from pathlib import Path
import re
import struct
from typing import Any


_SNAKE_CASE = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
_JSON_CHUNK_TYPE = 0x4E4F534A
_EXPORT_OPTIONS = {
    "export_format": "GLB",
    "export_yup": True,
    "export_animations": False,
    "export_cameras": False,
    "export_lights": False,
    "export_materials": "EXPORT",
    "export_normals": True,
    "export_draco_mesh_compression_enable": False,
    "use_active_scene": True,
}


def _load_bpy() -> Any:
    try:
        import bpy
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "Blender runtime is required; run this command through Blender."
        ) from error
    return bpy


def _output_path(value: str | Path) -> Path:
    path = Path(value)
    if path.suffix != ".glb":
        raise ValueError("GLB output path must have a .glb suffix")
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _scene_objects(bpy_module: Any) -> tuple[Any, ...]:
    return tuple(bpy_module.context.scene.objects)


def _ensure_metric_units(bpy_module: Any) -> None:
    units = bpy_module.context.scene.unit_settings
    if units.system != "METRIC":
        raise ValueError("scene units must be metric before GLB export")
    if units.scale_length != 1.0:
        raise ValueError("scene unit scale must be 1.0 before GLB export")


def _ensure_snake_case(name: object) -> str:
    if not isinstance(name, str) or _SNAKE_CASE.fullmatch(name) is None:
        raise ValueError(f"object name must be lowercase snake_case: {name!r}")
    return name


def _scene_meshes(bpy_module: Any) -> tuple[Any, ...]:
    objects = _scene_objects(bpy_module)
    for obj in objects:
        _ensure_snake_case(obj.name)
    meshes = tuple(obj for obj in objects if obj.type == "MESH")
    if not meshes:
        raise ValueError("scene must contain at least one mesh object")
    return meshes


def _export(bpy_module: Any, output_path: Path, *, use_selection: bool) -> Path:
    result = bpy_module.ops.export_scene.gltf(
        filepath=str(output_path), use_selection=use_selection, **_EXPORT_OPTIONS
    )
    if result != {"FINISHED"}:
        raise RuntimeError(f"Blender glTF export failed with result: {result!r}")
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError("Blender glTF export did not create a non-empty GLB")
    validate_glb(output_path)
    return output_path


def export_scene(
    output_path: str | Path,
    *,
    bpy_module: object | None = None,
) -> Path:
    """Export every mesh in the current Blender scene to one GLB file."""
    bpy = bpy_module if bpy_module is not None else _load_bpy()
    path = _output_path(output_path)
    _ensure_metric_units(bpy)
    meshes = _scene_meshes(bpy)
    view_objects = bpy.context.view_layer.objects
    objects = tuple(view_objects)
    if any(mesh not in objects for mesh in meshes):
        raise ValueError("scene meshes must be in the active view layer before GLB export")
    selected = {obj: obj.select_get() for obj in objects}
    active = view_objects.active
    try:
        for obj in objects:
            obj.select_set(False)
        for obj in meshes:
            obj.select_set(True)
        view_objects.active = meshes[0]
        return _export(bpy, path, use_selection=True)
    finally:
        for obj, was_selected in selected.items():
            obj.select_set(was_selected)
        view_objects.active = active


def _asset_meshes(bpy_module: Any, object_names: Sequence[str]) -> tuple[Any, ...]:
    if isinstance(object_names, str) or not isinstance(object_names, Sequence) or not object_names:
        raise ValueError("asset object names must be a non-empty sequence")
    if any(not isinstance(name, str) for name in object_names):
        raise ValueError("asset object names must be strings")
    if len(set(object_names)) != len(object_names):
        raise ValueError("asset object names must not contain duplicates")
    by_name = {obj.name: obj for obj in _scene_objects(bpy_module)}
    meshes = []
    for name in object_names:
        _ensure_snake_case(name)
        obj = by_name.get(name)
        if obj is None:
            raise ValueError(f"asset object does not exist: {name}")
        if obj.type != "MESH":
            raise ValueError(f"asset object must be a mesh: {name}")
        meshes.append(obj)
    return tuple(meshes)


def export_asset(
    output_path: str | Path,
    object_names: Sequence[str],
    *,
    bpy_module: object | None = None,
) -> Path:
    """Export the exact named mesh objects, restoring Blender selection afterward."""
    bpy = bpy_module if bpy_module is not None else _load_bpy()
    path = _output_path(output_path)
    _ensure_metric_units(bpy)
    meshes = _asset_meshes(bpy, object_names)
    view_objects = bpy.context.view_layer.objects
    objects = tuple(view_objects)
    if any(mesh not in objects for mesh in meshes):
        raise ValueError("asset meshes must be in the active view layer before GLB export")
    selected = {obj: obj.select_get() for obj in objects}
    active = view_objects.active
    try:
        for obj in objects:
            obj.select_set(False)
        for obj in meshes:
            obj.select_set(True)
        view_objects.active = meshes[0]
        return _export(bpy, path, use_selection=True)
    finally:
        for obj, was_selected in selected.items():
            obj.select_set(was_selected)
        view_objects.active = active


def validate_glb(path: str | Path) -> dict[str, object]:
    """Decode and validate the required structural parts of a glTF 2.0 GLB."""
    file_path = Path(path)
    if file_path.suffix != ".glb":
        raise ValueError("GLB path must have a .glb suffix")
    try:
        payload = file_path.read_bytes()
    except OSError as error:
        raise ValueError(f"unable to read GLB file: {file_path}") from error
    if len(payload) < 20:
        raise ValueError("GLB is too short for a header and JSON chunk header")
    magic, version, declared_length = struct.unpack_from("<4sII", payload)
    if magic != b"glTF":
        raise ValueError("GLB has invalid magic")
    if version != 2:
        raise ValueError(f"GLB container version must be 2, got {version}")
    if declared_length != len(payload):
        raise ValueError("GLB declared length does not match file length")
    chunk_length, chunk_type = struct.unpack_from("<II", payload, 12)
    if chunk_type != _JSON_CHUNK_TYPE:
        raise ValueError("first GLB chunk must be a JSON chunk")
    chunk_end = 20 + chunk_length
    if chunk_end > len(payload):
        raise ValueError("GLB JSON chunk is truncated")
    try:
        document = json.loads(payload[20:chunk_end].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("GLB JSON chunk is malformed") from error
    if not isinstance(document, dict):
        raise ValueError("GLB JSON document must be an object")
    asset = document.get("asset")
    if not isinstance(asset, dict) or not isinstance(asset.get("version"), str) or not asset["version"].startswith("2"):
        raise ValueError("GLB asset.version must begin with '2'")
    if not isinstance(document.get("scenes"), list) or not document["scenes"]:
        raise ValueError("GLB document must contain a scene")
    if not isinstance(document.get("nodes"), list) or not document["nodes"]:
        raise ValueError("GLB document must contain nodes")
    if not isinstance(document.get("meshes"), list) or not document["meshes"]:
        raise ValueError("GLB document must contain meshes")
    return document
