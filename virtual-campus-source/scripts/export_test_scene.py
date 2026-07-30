"""Validate and export the generated Blender test scene as task-specific GLBs."""

from pathlib import Path
import sys


SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from export_glb import export_asset, export_scene, validate_glb


EXPECTED_OBJECTS = frozenset((
    "geo_campus_base",
    "geo_campus_base_grass",
    "geo_campus_base_water",
    "geo_teaching_building_body",
    "roof_teaching_building",
    "geo_west_to_library",
))
EXPORTS = {
    "test_scene": EXPECTED_OBJECTS,
    "terrain": frozenset((
        "geo_campus_base",
        "geo_campus_base_grass",
        "geo_campus_base_water",
    )),
    "teaching_building": frozenset((
        "geo_teaching_building_body",
        "roof_teaching_building",
    )),
    "road": frozenset(("geo_west_to_library",)),
}


def _mesh_node_names(document: dict[str, object]) -> set[str]:
    nodes = document["nodes"]
    assert isinstance(nodes, list)
    return {
        node["name"]
        for node in nodes
        if isinstance(node, dict) and "mesh" in node and isinstance(node.get("name"), str)
    }


def _assert_test_scene(bpy_module) -> None:
    mesh_names = {obj.name for obj in bpy_module.context.scene.objects if obj.type == "MESH"}
    assert mesh_names == EXPECTED_OBJECTS
    assert bpy_module.context.scene.unit_settings.system == "METRIC"
    assert bpy_module.context.scene.unit_settings.scale_length == 1.0


def _validate_names(path: Path, expected_names: frozenset[str]) -> None:
    document = validate_glb(path)
    assert _mesh_node_names(document) == expected_names


def main() -> None:
    import bpy

    _assert_test_scene(bpy)
    exports_dir = SCRIPTS_DIR.parent / "exports"
    scene_path = export_scene(exports_dir / "test_scene.glb", bpy_module=bpy)
    _validate_names(scene_path, EXPORTS["test_scene"])
    for asset_name in ("terrain", "teaching_building", "road"):
        output_path = export_asset(
            exports_dir / f"{asset_name}.glb",
            sorted(EXPORTS[asset_name]),
            bpy_module=bpy,
        )
        _validate_names(output_path, EXPORTS[asset_name])
    print("GLB_TEST_EXPORT_OK")


if __name__ == "__main__":
    main()
