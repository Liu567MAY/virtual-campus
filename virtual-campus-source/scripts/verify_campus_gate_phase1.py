"""Read-only validation for the modular campus-gate Phase 1 blockout."""

from __future__ import annotations

import json
from pathlib import Path

import bpy
from mathutils import Vector


SOURCE_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_BLEND_PATH = SOURCE_ROOT / "blend" / "Campus_Gate_Phase1.blend"
EXPECTED_PREVIEWS = (
    SOURCE_ROOT / "exports" / "style_benchmark" / "campus_gate_phase1_front.png",
    SOURCE_ROOT / "exports" / "style_benchmark" / "campus_gate_phase1_45deg.png",
    SOURCE_ROOT / "exports" / "style_benchmark" / "campus_gate_phase1_top.png",
)

REQUIRED_OBJECTS = {
    "Gate_Root",
    "Gate_Main_Frame",
    "Left_Pillar",
    "Right_Pillar",
    "Top_Beam",
    "Gate_Roof",
    "Gate_Name_Board",
    "Gate_Security_Booth",
    "Gate_Folding_Barrier",
    "Flower_Bed_Left",
    "Flower_Bed_Right",
    "Sign_Post",
}
MESH_OBJECTS = REQUIRED_OBJECTS - {"Gate_Root", "Gate_Main_Frame"}


def fail(message: str) -> None:
    raise RuntimeError(message)


def rounded(values: tuple[float, ...] | list[float]) -> list[float]:
    return [round(value, 3) for value in values]


def evaluated_world_points(
    obj: bpy.types.Object, depsgraph: bpy.types.Depsgraph
) -> list[Vector]:
    """Return world-space points after applying the object's modifiers."""
    evaluated = obj.evaluated_get(depsgraph)
    evaluated_mesh = evaluated.to_mesh()
    try:
        return [evaluated.matrix_world @ vertex.co.copy() for vertex in evaluated_mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


asset_collection = bpy.data.collections.get("CampusGate_Asset")
if asset_collection is None:
    fail("CampusGate_Asset collection is missing")

asset_objects = set(asset_collection.all_objects)
asset_names = {obj.name for obj in asset_objects}
if asset_names != REQUIRED_OBJECTS:
    fail(f"unexpected asset object set: {sorted(asset_names)}")

root = bpy.data.objects["Gate_Root"]
frame = bpy.data.objects["Gate_Main_Frame"]
if root.type != "EMPTY" or frame.type != "EMPTY":
    fail("Gate_Root and Gate_Main_Frame must be empties")
if root.parent is not None or frame.parent != root:
    fail("Gate_Main_Frame must be a direct child of Gate_Root")

expected_frame_children = {"Left_Pillar", "Right_Pillar", "Top_Beam"}
if {child.name for child in frame.children} != expected_frame_children:
    fail("Gate_Main_Frame must contain only the two pillars and Top_Beam")
for name in MESH_OBJECTS - expected_frame_children:
    if bpy.data.objects[name].parent != root:
        fail(f"{name} must be a direct child of Gate_Root")

mesh_objects = [bpy.data.objects[name] for name in sorted(MESH_OBJECTS)]
if any(obj.type != "MESH" for obj in mesh_objects):
    fail("all named gate modules other than the two empties must be meshes")
if len({obj.data.as_pointer() for obj in mesh_objects}) != len(mesh_objects):
    fail("every gate module must own independent mesh data")

scene = bpy.context.scene
depsgraph = bpy.context.evaluated_depsgraph_get()
if (
    scene.unit_settings.system != "METRIC"
    or scene.unit_settings.scale_length != 1.0
    or scene.unit_settings.length_unit != "METERS"
):
    fail("scene unit system must be metric metres at scale 1.0")
if scene.render.engine != "BLENDER_WORKBENCH":
    fail("preview rendering must use Blender Workbench")
if scene.display.shading.color_type != "SINGLE":
    fail("Phase 1 previews must use one neutral Workbench single color")
single_color = rounded(tuple(scene.display.shading.single_color))
if max(single_color) - min(single_color) > 0.001 or not 0.35 <= single_color[0] <= 0.85:
    fail(f"Workbench single color must be neutral gray: {single_color}")
if scene.display.shading.show_shadows:
    fail("Workbench cast shadows must be disabled to avoid false planar artifacts")
if any(obj.type == "LIGHT" for obj in scene.objects):
    fail("the scene must not contain light objects")
if bpy.data.materials:
    fail("Phase 1 must not create materials")

points = [point for obj in mesh_objects for point in evaluated_world_points(obj, depsgraph)]
bounds = rounded(
    tuple(min(point[axis] for point in points) for axis in range(3))
    + tuple(max(point[axis] for point in points) for axis in range(3))
)
if bounds != [-5.0, -1.0, 0.0, 5.0, 1.0, 5.0]:
    fail(f"asset envelope must be exactly 10m x 2m x 5m: {bounds}")

expected_x_ranges = {
    "Left_Pillar": [-5.0, -4.0],
    "Gate_Name_Board": [-4.0, 0.6],
    "Gate_Folding_Barrier": [0.6, 2.0],
    "Right_Pillar": [2.0, 3.0],
    "Gate_Security_Booth": [3.0, 5.0],
}
module_x_ranges: dict[str, list[float]] = {}
for name, expected in expected_x_ranges.items():
    obj = bpy.data.objects[name]
    world_points = evaluated_world_points(obj, depsgraph)
    actual = rounded([min(point.x for point in world_points), max(point.x for point in world_points)])
    module_x_ranges[name] = actual
    if actual != expected:
        fail(f"{name} x range must be {expected}, got {actual}")

booth = bpy.data.objects["Gate_Security_Booth"]
booth_points = evaluated_world_points(booth, depsgraph)
booth_dimensions = rounded(
    [
        max(point[axis] for point in booth_points) - min(point[axis] for point in booth_points)
        for axis in range(3)
    ]
)
if booth_dimensions != [2.0, 2.0, 3.0]:
    fail(f"security booth must be exactly 2m x 2m x 3m: {booth_dimensions}")

for obj in mesh_objects:
    bevels = [modifier for modifier in obj.modifiers if modifier.type == "BEVEL"]
    if not bevels or round(bevels[0].width, 3) != 0.05:
        fail(f"{obj.name} must have a 0.05m bevel")
    if not obj.data.polygons or any(not polygon.use_smooth for polygon in obj.data.polygons):
        fail(f"{obj.name} must use smooth shading")
    if not any(edge.use_edge_sharp for edge in obj.data.edges):
        fail(f"{obj.name} must mark structural edges sharp for clean planar shading")
    if rounded(tuple(obj.color)) != [1.0, 1.0, 1.0, 1.0]:
        fail(f"{obj.name} must not carry deliberate object color")

barrier = bpy.data.objects["Gate_Folding_Barrier"]
if len(barrier.data.polygons) != 36:
    fail(
        "Gate_Folding_Barrier must be exactly two simple X bays plus two end posts; "
        f"got {len(barrier.data.polygons)} base polygons"
    )

preview_rig = bpy.data.collections.get("CampusGate_Preview_Rig")
if preview_rig is None:
    fail("CampusGate_Preview_Rig collection is missing")
preview_objects = list(preview_rig.all_objects)
preview_names = {obj.name for obj in preview_objects}
expected_cameras = {
    "CampusGate_Camera_Front",
    "CampusGate_Camera_45deg",
    "CampusGate_Camera_Top",
}
if preview_names != expected_cameras or any(obj.type != "CAMERA" for obj in preview_objects):
    fail(f"preview rig must contain exactly three cameras: {sorted(preview_names)}")
if bpy.data.objects["CampusGate_Camera_Front"].location.y >= 0.0:
    fail("front preview camera must view the asset from -Y")

triangle_count = 0
for obj in mesh_objects:
    evaluated = obj.evaluated_get(depsgraph)
    evaluated_mesh = evaluated.to_mesh()
    try:
        evaluated_mesh.calc_loop_triangles()
        triangle_count += len(evaluated_mesh.loop_triangles)
    finally:
        evaluated.to_mesh_clear()
if not 3000 <= triangle_count <= 8000:
    fail(f"evaluated asset triangle count must be 3000-8000, got {triangle_count}")

if Path(bpy.data.filepath).resolve() != EXPECTED_BLEND_PATH.resolve():
    fail(f"unexpected blend path: {bpy.data.filepath}")
missing_previews = [str(path) for path in EXPECTED_PREVIEWS if not path.is_file()]
if missing_previews:
    fail(f"missing preview renders: {missing_previews}")

result = {
    "asset_bounds_m": bounds,
    "barrier_base_polygons": len(barrier.data.polygons),
    "booth_dimensions_m": booth_dimensions,
    "evaluated_triangles": triangle_count,
    "module_x_ranges_m": module_x_ranges,
    "preview_cameras": sorted(expected_cameras),
    "preview_files": [path.name for path in EXPECTED_PREVIEWS],
    "units": scene.unit_settings.system,
    "length_unit": scene.unit_settings.length_unit,
    "workbench_single_color": single_color,
}
print("CAMPUS_GATE_PHASE1_VERIFIED " + json.dumps(result, ensure_ascii=False, sort_keys=True))
