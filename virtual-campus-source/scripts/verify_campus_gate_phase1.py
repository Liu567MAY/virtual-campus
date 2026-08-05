"""Read-only validation for the modular campus-gate Phase 1 blockout."""

from __future__ import annotations

import json
import math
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
PREVIEW_TIMESTAMP_KEY = "CampusGate_Preview_Generated_At"
MIN_PREVIEW_BYTES = 10_000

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


def bounds_for(points: list[Vector]) -> list[float]:
    return [
        min(point[axis] for point in points) for axis in range(3)
    ] + [
        max(point[axis] for point in points) for axis in range(3)
    ]


def dimensions_for(bounds: list[float]) -> list[float]:
    return [bounds[axis + 3] - bounds[axis] for axis in range(3)]


def evaluated_component_bounds(
    obj: bpy.types.Object, depsgraph: bpy.types.Depsgraph
) -> list[list[float]]:
    """Return world bounds for each disconnected evaluated mesh component."""
    evaluated = obj.evaluated_get(depsgraph)
    evaluated_mesh = evaluated.to_mesh()
    try:
        neighbours = [set() for _ in evaluated_mesh.vertices]
        for edge in evaluated_mesh.edges:
            first, second = edge.vertices
            neighbours[first].add(second)
            neighbours[second].add(first)
        unseen = set(range(len(evaluated_mesh.vertices)))
        component_bounds: list[list[float]] = []
        while unseen:
            pending = [unseen.pop()]
            component: list[int] = []
            while pending:
                index = pending.pop()
                component.append(index)
                connected = neighbours[index] & unseen
                unseen.difference_update(connected)
                pending.extend(connected)
            component_bounds.append(
                bounds_for([evaluated.matrix_world @ evaluated_mesh.vertices[index].co for index in component])
            )
        return component_bounds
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
bounds = rounded(bounds_for(points))
evaluated_asset_max_z = max(point.z for point in points)
if (
    bounds[:5] != [-5.0, -1.0, 0.0, 5.0, 1.0]
    or not math.isclose(evaluated_asset_max_z, 5.0, abs_tol=0.0005)
):
    fail(
        "asset envelope must be exactly 10m x 2m with an evaluated 5.0m maximum height: "
        f"{bounds} (raw max Z={evaluated_asset_max_z:.6f})"
    )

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
booth_bounds = bounds_for(booth_points)
booth_dimensions = rounded(dimensions_for(booth_bounds))
if booth_dimensions[:2] != [2.0, 2.0] or not 2.4 <= booth_dimensions[2] <= 3.0:
    fail(f"roofless security booth must stay within its 2m x 2m x 3m envelope: {booth_dimensions}")

gate_roof = bpy.data.objects["Gate_Roof"]
gate_roof_points = evaluated_world_points(gate_roof, depsgraph)
gate_roof_bounds = rounded(bounds_for(gate_roof_points))
if (
    gate_roof_bounds[0:2] != [3.0, -1.0]
    or gate_roof_bounds[3:5] != [5.0, 1.0]
    or not 2.35 <= gate_roof_bounds[2] < 3.0
    or not 2.9 <= gate_roof_bounds[5] <= 3.0
):
    fail(f"Gate_Roof must be the pitched booth roof over X=3..5: {gate_roof_bounds}")
if not any(abs(point.y) < 0.08 and point.z >= gate_roof_bounds[5] - 0.05 for point in gate_roof_points):
    fail("Gate_Roof must retain a readable centered pitched ridge")

combined_booth_roof_bounds = bounds_for(booth_points + gate_roof_points)
combined_booth_roof_dimensions = rounded(dimensions_for(combined_booth_roof_bounds))
if combined_booth_roof_dimensions != [2.0, 2.0, 3.0]:
    fail(
        "Gate_Security_Booth plus Gate_Roof must occupy the exact 2m x 2m x 3m booth envelope: "
        f"{combined_booth_roof_dimensions}"
    )

booth_components = evaluated_component_bounds(booth, depsgraph)
if any(
    component[3] - component[0] >= 1.8
    and component[4] - component[1] >= 1.8
    and component[5] - component[2] >= 0.3
    and component[5] > 2.35
    for component in booth_components
):
    fail("Gate_Security_Booth must not own a roof-sized mesh component")

upright_components = [component for component in booth_components if component[5] - component[2] > 0.5]
front_shell_y = min(component[1] for component in upright_components)

def is_recessed_front_region(component: list[float]) -> bool:
    return component[1] > front_shell_y + 0.06 and component[1] < -0.65


door_regions = [
    component
    for component in booth_components
    if is_recessed_front_region(component)
    and 0.4 <= component[3] - component[0] <= 0.9
    and 0.08 <= component[4] - component[1] <= 0.35
    and component[5] - component[2] >= 1.4
]
window_regions = [
    component
    for component in booth_components
    if is_recessed_front_region(component)
    and 0.35 <= component[3] - component[0] <= 1.05
    and 0.08 <= component[4] - component[1] <= 0.35
    and 0.4 <= component[5] - component[2] <= 1.2
]
if not door_regions or not window_regions:
    fail("Gate_Security_Booth must contain separate readable recessed doorway and window-region volumes")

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

asset_target = Vector((0.0, 0.0, min(bounds[5], 2.5)))


def camera_faces(camera: bpy.types.Object, target: Vector, minimum_dot: float) -> bool:
    forward = camera.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
    return forward.dot((target - camera.location).normalized()) >= minimum_dot


front_camera = bpy.data.objects["CampusGate_Camera_Front"]
angle_camera = bpy.data.objects["CampusGate_Camera_45deg"]
top_camera = bpy.data.objects["CampusGate_Camera_Top"]
if front_camera.location.y >= 0.0 or not camera_faces(front_camera, asset_target, 0.95):
    fail("front preview camera must sit at negative Y and face the asset")
if (
    abs(angle_camera.location.x) < 0.1
    or angle_camera.location.y >= 0.0
    or not camera_faces(angle_camera, asset_target, 0.9)
):
    fail("45-degree preview camera must sit at non-zero X, negative Y, and face the asset")
if (
    top_camera.location.z < bounds[5] + 8.0
    or (top_camera.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))).z > -0.9
):
    fail("top preview camera must sit substantially above the asset and face downward")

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
preview_timestamp = scene.get(PREVIEW_TIMESTAMP_KEY)
if isinstance(preview_timestamp, bool) or not isinstance(preview_timestamp, (int, float)) or preview_timestamp <= 0:
    fail(f"scene is missing current {PREVIEW_TIMESTAMP_KEY} metadata")
for preview_path in EXPECTED_PREVIEWS:
    preview_stat = preview_path.stat()
    if preview_stat.st_size < MIN_PREVIEW_BYTES:
        fail(f"preview render is empty or trivially tiny: {preview_path} ({preview_stat.st_size} bytes)")
    if preview_stat.st_mtime < preview_timestamp:
        fail(f"preview render is older than scene generation metadata: {preview_path}")

result = {
    "asset_bounds_m": bounds,
    "barrier_base_polygons": len(barrier.data.polygons),
    "booth_dimensions_m": booth_dimensions,
    "booth_plus_roof_dimensions_m": combined_booth_roof_dimensions,
    "evaluated_triangles": triangle_count,
    "gate_roof_bounds_m": gate_roof_bounds,
    "module_x_ranges_m": module_x_ranges,
    "preview_cameras": sorted(expected_cameras),
    "preview_files": [path.name for path in EXPECTED_PREVIEWS],
    "preview_generated_at": preview_timestamp,
    "units": scene.unit_settings.system,
    "length_unit": scene.unit_settings.length_unit,
    "workbench_single_color": single_color,
}
print("CAMPUS_GATE_PHASE1_VERIFIED " + json.dumps(result, ensure_ascii=False, sort_keys=True))
