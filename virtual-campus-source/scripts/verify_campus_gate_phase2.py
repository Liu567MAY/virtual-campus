"""Read-only validation for the stylized campus-gate Phase 2 asset."""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


SOURCE_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_BLEND_PATH = SOURCE_ROOT / "blend" / "Campus_Gate_Phase2.blend"
EXPECTED_PREVIEWS = (
    SOURCE_ROOT / "exports" / "style_benchmark" / "campus_gate_phase2_front.png",
    SOURCE_ROOT / "exports" / "style_benchmark" / "campus_gate_phase2_45deg.png",
    SOURCE_ROOT / "exports" / "style_benchmark" / "campus_gate_phase2_top.png",
)
PREVIEW_TIMESTAMP_KEY = "CampusGate_Phase2_Preview_Generated_At"
MIN_PREVIEW_BYTES = 10_000

PRIMARY_OBJECTS = {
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
DETAIL_OBJECTS = {
    "Gate_Pillar_Stone_Courses",
    "Gate_Sign_Frame",
    "Gate_Sign_Panel",
    "Gate_Logo_Placeholder",
    "Gate_Roof_Tile_Layers",
    "Gate_Booth_Glass",
    "Gate_Metal_Details",
    "Gate_Wood_Sign_Details",
}
EXPECTED_OBJECTS = PRIMARY_OBJECTS | DETAIL_OBJECTS
MESH_OBJECTS = EXPECTED_OBJECTS - {"Gate_Root", "Gate_Main_Frame"}

MATERIAL_SPECS = {
    "Gate_Warm_Cream": ("#F1DBB8", 0.82),
    "Gate_Warm_Beige": ("#E4C985", 0.80),
    "Gate_Roof_Blue": ("#5576AF", 0.68),
    "Gate_Roof_Highlight": ("#6B8CC7", 0.64),
    "Gate_Glass_Cyan": ("#A7D8F0", 0.36),
    "Gate_Warm_Wood": ("#A96B35", 0.82),
}

EXPECTED_MATERIALS = {
    "Left_Pillar": {"Gate_Warm_Cream"},
    "Right_Pillar": {"Gate_Warm_Cream"},
    "Top_Beam": {"Gate_Warm_Beige"},
    "Gate_Roof": {"Gate_Roof_Blue"},
    "Gate_Name_Board": {"Gate_Warm_Cream"},
    "Gate_Security_Booth": {"Gate_Warm_Cream"},
    "Gate_Folding_Barrier": {"Gate_Roof_Blue"},
    "Flower_Bed_Left": {"Gate_Warm_Beige"},
    "Flower_Bed_Right": {"Gate_Warm_Beige"},
    "Sign_Post": {"Gate_Warm_Wood"},
    "Gate_Pillar_Stone_Courses": {"Gate_Warm_Beige"},
    "Gate_Sign_Frame": {"Gate_Warm_Beige"},
    "Gate_Sign_Panel": {"Gate_Warm_Cream"},
    "Gate_Logo_Placeholder": {"Gate_Roof_Highlight"},
    "Gate_Roof_Tile_Layers": {"Gate_Roof_Highlight"},
    "Gate_Booth_Glass": {"Gate_Glass_Cyan"},
    "Gate_Metal_Details": {"Gate_Roof_Highlight"},
    "Gate_Wood_Sign_Details": {"Gate_Warm_Wood"},
}

EXPECTED_BEVELS = {
    "Left_Pillar": 0.08,
    "Right_Pillar": 0.08,
    "Top_Beam": 0.08,
    "Gate_Name_Board": 0.08,
    "Gate_Security_Booth": 0.08,
    "Flower_Bed_Left": 0.08,
    "Flower_Bed_Right": 0.08,
    "Gate_Pillar_Stone_Courses": 0.08,
    "Gate_Sign_Frame": 0.08,
    "Gate_Sign_Panel": 0.08,
    "Gate_Roof": 0.05,
    "Gate_Roof_Tile_Layers": 0.05,
    "Gate_Folding_Barrier": 0.03,
    "Sign_Post": 0.03,
    "Gate_Logo_Placeholder": 0.03,
    "Gate_Booth_Glass": 0.03,
    "Gate_Metal_Details": 0.03,
    "Gate_Wood_Sign_Details": 0.03,
}

EXPECTED_DETAIL_PARENTS = {
    "Gate_Pillar_Stone_Courses": "Gate_Root",
    "Gate_Sign_Frame": "Gate_Name_Board",
    "Gate_Sign_Panel": "Gate_Name_Board",
    "Gate_Logo_Placeholder": "Gate_Name_Board",
    "Gate_Roof_Tile_Layers": "Gate_Roof",
    "Gate_Booth_Glass": "Gate_Security_Booth",
    "Gate_Metal_Details": "Gate_Folding_Barrier",
    "Gate_Wood_Sign_Details": "Sign_Post",
}


def fail(message: str) -> None:
    raise RuntimeError(message)


def rounded(values: tuple[float, ...] | list[float]) -> list[float]:
    return [round(value, 3) for value in values]


def srgb_channel(channel: int) -> float:
    value = channel / 255.0
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def linear_rgba(value: str) -> tuple[float, float, float, float]:
    return tuple(srgb_channel(int(value[index : index + 2], 16)) for index in (1, 3, 5)) + (1.0,)


def evaluated_world_points(
    obj: bpy.types.Object, depsgraph: bpy.types.Depsgraph
) -> list[Vector]:
    evaluated = obj.evaluated_get(depsgraph)
    evaluated_mesh = evaluated.to_mesh()
    try:
        return [evaluated.matrix_world @ vertex.co.copy() for vertex in evaluated_mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


def bounds_for(points: list[Vector]) -> list[float]:
    return [min(point[axis] for point in points) for axis in range(3)] + [
        max(point[axis] for point in points) for axis in range(3)
    ]


def dimensions_for(bounds: list[float]) -> list[float]:
    return [bounds[axis + 3] - bounds[axis] for axis in range(3)]


def component_count(obj: bpy.types.Object, depsgraph: bpy.types.Depsgraph) -> int:
    evaluated = obj.evaluated_get(depsgraph)
    evaluated_mesh = evaluated.to_mesh()
    try:
        neighbours = [set() for _ in evaluated_mesh.vertices]
        for edge in evaluated_mesh.edges:
            first, second = edge.vertices
            neighbours[first].add(second)
            neighbours[second].add(first)
        unseen = set(range(len(evaluated_mesh.vertices)))
        count = 0
        while unseen:
            count += 1
            pending = [unseen.pop()]
            while pending:
                connected = neighbours[pending.pop()] & unseen
                unseen.difference_update(connected)
                pending.extend(connected)
        return count
    finally:
        evaluated.to_mesh_clear()


asset_collection = bpy.data.collections.get("CampusGate_Asset")
if asset_collection is None:
    fail("CampusGate_Asset collection is missing")

asset_objects = set(asset_collection.all_objects)
asset_names = {obj.name for obj in asset_objects}
missing_primary = PRIMARY_OBJECTS - asset_names
if missing_primary:
    fail(f"missing Phase 1 primary objects: {sorted(missing_primary)}")
missing_details = DETAIL_OBJECTS - asset_names
if missing_details:
    fail(f"missing Phase 2 detail objects: {sorted(missing_details)}")
if asset_names != EXPECTED_OBJECTS:
    fail(f"unexpected asset object set: {sorted(asset_names)}")

root = bpy.data.objects["Gate_Root"]
frame = bpy.data.objects["Gate_Main_Frame"]
if root.type != "EMPTY" or frame.type != "EMPTY":
    fail("Gate_Root and Gate_Main_Frame must remain empties")
if root.parent is not None or frame.parent != root:
    fail("Gate_Main_Frame must remain a direct child of Gate_Root")

expected_frame_children = {"Left_Pillar", "Right_Pillar", "Top_Beam"}
if {child.name for child in frame.children} != expected_frame_children:
    fail("Gate_Main_Frame must contain only the two pillars and Top_Beam")
for name in (PRIMARY_OBJECTS - expected_frame_children - {"Gate_Root", "Gate_Main_Frame"}):
    if bpy.data.objects[name].parent != root:
        fail(f"{name} must remain a direct child of Gate_Root")
for name, parent_name in EXPECTED_DETAIL_PARENTS.items():
    if bpy.data.objects[name].parent != bpy.data.objects[parent_name]:
        fail(f"{name} must be parented to {parent_name}")

mesh_objects = [bpy.data.objects[name] for name in sorted(MESH_OBJECTS)]
if any(obj.type != "MESH" for obj in mesh_objects):
    fail("all primary modules and detail objects other than the two roots must be meshes")
if len({obj.data.as_pointer() for obj in mesh_objects}) != len(mesh_objects):
    fail("every primary module and detail object must own independent mesh data")

scene = bpy.context.scene
depsgraph = bpy.context.evaluated_depsgraph_get()
if (
    scene.unit_settings.system != "METRIC"
    or scene.unit_settings.scale_length != 1.0
    or scene.unit_settings.length_unit != "METERS"
):
    fail("scene unit system must be metric metres at scale 1.0")
if scene.render.engine != "BLENDER_WORKBENCH":
    fail("Phase 2 preview rendering must use Blender Workbench")
if scene.display.shading.color_type != "MATERIAL":
    fail("Phase 2 previews must use Workbench material color")
if scene.display.shading.show_shadows:
    fail("Workbench cast shadows must remain disabled")
if any(obj.type == "LIGHT" for obj in scene.objects):
    fail("the scene must not contain light objects")
if any(obj.type == "FONT" for obj in scene.objects):
    fail("Phase 2 must not contain text objects")
if bpy.data.actions or any(obj.animation_data is not None for obj in scene.objects):
    fail("Phase 2 must not contain animation")

points = [point for obj in mesh_objects for point in evaluated_world_points(obj, depsgraph)]
bounds = rounded(bounds_for(points))
if bounds != [-5.0, -1.0, 0.0, 5.0, 1.0, 5.0]:
    fail(f"asset envelope must remain exactly X=-5..5, Y=-1..1, Z=0..5: {bounds}")

expected_x_ranges = {
    "Left_Pillar": [-5.0, -4.0],
    "Gate_Name_Board": [-4.0, 0.6],
    "Gate_Folding_Barrier": [0.6, 2.0],
    "Right_Pillar": [2.0, 3.0],
    "Gate_Security_Booth": [3.0, 5.0],
}
module_x_ranges: dict[str, list[float]] = {}
for name, expected in expected_x_ranges.items():
    world_points = evaluated_world_points(bpy.data.objects[name], depsgraph)
    actual = rounded([min(point.x for point in world_points), max(point.x for point in world_points)])
    module_x_ranges[name] = actual
    if actual != expected:
        fail(f"{name} x range must remain {expected}, got {actual}")

for name, center_x in (("Left_Pillar", -4.5), ("Right_Pillar", 2.5)):
    pillar_bounds = bounds_for(evaluated_world_points(bpy.data.objects[name], depsgraph))
    center = ((pillar_bounds[0] + pillar_bounds[3]) / 2.0, (pillar_bounds[1] + pillar_bounds[4]) / 2.0)
    if not math.isclose(center[0], center_x, abs_tol=0.0005) or not math.isclose(
        center[1], 0.0, abs_tol=0.0005
    ):
        fail(f"{name} position changed: {rounded(list(center))}")

booth = bpy.data.objects["Gate_Security_Booth"]
roof = bpy.data.objects["Gate_Roof"]
booth_points = evaluated_world_points(booth, depsgraph)
roof_points = evaluated_world_points(roof, depsgraph)
booth_dimensions = rounded(dimensions_for(bounds_for(booth_points)))
combined_booth_roof_bounds = rounded(bounds_for(booth_points + roof_points))
combined_booth_roof_dimensions = rounded(dimensions_for(combined_booth_roof_bounds))
if booth_dimensions[:2] != [2.0, 2.0] or not 2.4 <= booth_dimensions[2] <= 3.0:
    fail(f"roofless booth must remain inside its 2m x 2m x 3m envelope: {booth_dimensions}")
if combined_booth_roof_bounds != [3.0, -1.0, 0.0, 5.0, 1.0, 3.0]:
    fail(f"booth plus roof bounds changed: {combined_booth_roof_bounds}")
if combined_booth_roof_dimensions != [2.0, 2.0, 3.0]:
    fail(f"booth plus roof must remain exactly 2m x 2m x 3m: {combined_booth_roof_dimensions}")
if round(module_x_ranges["Gate_Folding_Barrier"][1] - module_x_ranges["Gate_Folding_Barrier"][0], 3) != 1.4:
    fail("gate opening and barrier width must remain exactly 1.4m")

if set(bpy.data.materials.keys()) != set(MATERIAL_SPECS):
    fail(f"unexpected material set: {sorted(bpy.data.materials.keys())}")
material_roughness: dict[str, float] = {}
material_colors: dict[str, str] = {}
for name, (hex_value, expected_roughness) in MATERIAL_SPECS.items():
    item = bpy.data.materials[name]
    if item.node_tree is None:
        fail(f"{name} must use a Principled node material")
    if any(node.type == "TEX_IMAGE" for node in item.node_tree.nodes):
        fail(f"{name} must not use image textures")
    principled = item.node_tree.nodes.get("Principled BSDF")
    if principled is None:
        fail(f"{name} is missing Principled BSDF")
    base_color = tuple(principled.inputs["Base Color"].default_value)
    expected_color = linear_rgba(hex_value)
    if max(abs(actual - expected) for actual, expected in zip(base_color, expected_color)) > 0.0001:
        fail(f"{name} must use exact palette color {hex_value}: {rounded(base_color)}")
    roughness = float(principled.inputs["Roughness"].default_value)
    metallic = float(principled.inputs["Metallic"].default_value)
    if not math.isclose(roughness, expected_roughness, abs_tol=0.0005):
        fail(f"{name} roughness must be {expected_roughness}, got {roughness:.4f}")
    if not math.isclose(metallic, 0.0, abs_tol=0.0005):
        fail(f"{name} must remain non-metallic")
    material_roughness[name] = round(roughness, 2)
    material_colors[name] = hex_value

for obj in mesh_objects:
    assigned = {slot.material.name for slot in obj.material_slots if slot.material is not None}
    if assigned != EXPECTED_MATERIALS[obj.name]:
        fail(f"{obj.name} material assignment must be {sorted(EXPECTED_MATERIALS[obj.name])}: {sorted(assigned)}")
    if not obj.data.polygons or any(not polygon.use_smooth for polygon in obj.data.polygons):
        fail(f"{obj.name} must use smooth shading")
    if obj.name != "Gate_Metal_Details" and not any(edge.use_edge_sharp for edge in obj.data.edges):
        fail(f"{obj.name} must deliberately mark structural edges sharp")
    bevels = [modifier for modifier in obj.modifiers if modifier.type == "BEVEL"]
    expected_width = EXPECTED_BEVELS[obj.name]
    if len(bevels) != 1 or not math.isclose(bevels[0].width, expected_width, abs_tol=0.0005):
        fail(f"{obj.name} must have one {expected_width:.2f}m bevel")

minimum_components = {
    "Gate_Pillar_Stone_Courses": 16,
    "Gate_Sign_Frame": 4,
    "Gate_Roof_Tile_Layers": 7,
    "Gate_Booth_Glass": 3,
    "Gate_Metal_Details": 8,
    "Gate_Wood_Sign_Details": 3,
}
detail_components: dict[str, int] = {}
for name in sorted(DETAIL_OBJECTS):
    count = component_count(bpy.data.objects[name], depsgraph)
    detail_components[name] = count
    minimum = minimum_components.get(name, 1)
    if count < minimum:
        fail(f"{name} needs at least {minimum} independent readable components, got {count}")

frame_bounds = bounds_for(evaluated_world_points(bpy.data.objects["Gate_Sign_Frame"], depsgraph))
panel_bounds = bounds_for(evaluated_world_points(bpy.data.objects["Gate_Sign_Panel"], depsgraph))
if panel_bounds[1] <= frame_bounds[1] + 0.02:
    fail("Gate_Sign_Panel must be visibly recessed behind the front sign frame")
logo_dimensions = rounded(
    dimensions_for(bounds_for(evaluated_world_points(bpy.data.objects["Gate_Logo_Placeholder"], depsgraph)))
)
if not (0.45 <= logo_dimensions[0] <= 0.7 and logo_dimensions[1] <= 0.14 and 0.45 <= logo_dimensions[2] <= 0.7):
    fail(f"Gate_Logo_Placeholder must remain a shallow blank medallion: {logo_dimensions}")

for name in DETAIL_OBJECTS:
    detail_bounds = bounds_for(evaluated_world_points(bpy.data.objects[name], depsgraph))
    if any(detail_bounds[axis] < (-5.0, -1.0, 0.0)[axis] - 0.0005 for axis in range(3)) or any(
        detail_bounds[axis + 3] > (5.0, 1.0, 5.0)[axis] + 0.0005 for axis in range(3)
    ):
        fail(f"{name} escapes the locked asset envelope: {rounded(detail_bounds)}")

forbidden_words = ("tree", "bush", "plant", "grass", "road", "pavement", "ground", "platform", "lamp", "interior")
forbidden_names = sorted(
    obj.name for obj in scene.objects if any(word in obj.name.lower() for word in forbidden_words)
)
if forbidden_names:
    fail(f"forbidden Phase 3 or environment objects found: {forbidden_names}")

preview_rig = bpy.data.collections.get("CampusGate_Preview_Rig")
if preview_rig is None:
    fail("CampusGate_Preview_Rig collection is missing")
preview_objects = list(preview_rig.all_objects)
expected_cameras = {
    "CampusGate_Camera_Front",
    "CampusGate_Camera_45deg",
    "CampusGate_Camera_Top",
}
if {obj.name for obj in preview_objects} != expected_cameras or any(
    obj.type != "CAMERA" for obj in preview_objects
):
    fail("preview rig must contain exactly the three Phase 1 cameras")

asset_target = Vector((0.0, 0.0, 2.5))


def camera_faces(camera: bpy.types.Object, target: Vector, minimum_dot: float) -> bool:
    forward = camera.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
    return forward.dot((target - camera.location).normalized()) >= minimum_dot


front_camera = bpy.data.objects["CampusGate_Camera_Front"]
angle_camera = bpy.data.objects["CampusGate_Camera_45deg"]
top_camera = bpy.data.objects["CampusGate_Camera_Top"]
if front_camera.location.y >= 0.0 or not camera_faces(front_camera, asset_target, 0.95):
    fail("front preview camera must remain in front of and face the asset")
if angle_camera.location.y >= 0.0 or abs(angle_camera.location.x) < 0.1 or not camera_faces(
    angle_camera, asset_target, 0.9
):
    fail("45-degree preview camera must remain angled in front of the asset")
if top_camera.location.z < 13.0 or (
    top_camera.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
).z > -0.9:
    fail("top preview camera must remain substantially above the asset and face downward")

triangle_count = 0
for obj in mesh_objects:
    evaluated = obj.evaluated_get(depsgraph)
    evaluated_mesh = evaluated.to_mesh()
    try:
        evaluated_mesh.calc_loop_triangles()
        triangle_count += len(evaluated_mesh.loop_triangles)
    finally:
        evaluated.to_mesh_clear()
if not 8_000 <= triangle_count <= 15_000:
    fail(f"evaluated asset triangle count must be 8000-15000, got {triangle_count}")

if Path(bpy.data.filepath).resolve() != EXPECTED_BLEND_PATH.resolve():
    fail(f"unexpected blend path: {bpy.data.filepath}")
missing_previews = [str(path) for path in EXPECTED_PREVIEWS if not path.is_file()]
if missing_previews:
    fail(f"missing Phase 2 preview renders: {missing_previews}")
preview_timestamp = scene.get(PREVIEW_TIMESTAMP_KEY)
if isinstance(preview_timestamp, bool) or not isinstance(preview_timestamp, (int, float)) or preview_timestamp <= 0:
    fail(f"scene is missing current {PREVIEW_TIMESTAMP_KEY} metadata")
for preview_path in EXPECTED_PREVIEWS:
    preview_stat = preview_path.stat()
    if preview_stat.st_size < MIN_PREVIEW_BYTES:
        fail(f"preview render is empty or trivially tiny: {preview_path} ({preview_stat.st_size} bytes)")
    if preview_stat.st_mtime < preview_timestamp:
        fail(f"preview render is older than Phase 2 generation metadata: {preview_path}")

result = {
    "asset_bounds_m": bounds,
    "booth_dimensions_m": booth_dimensions,
    "booth_plus_roof_bounds_m": combined_booth_roof_bounds,
    "booth_plus_roof_dimensions_m": combined_booth_roof_dimensions,
    "detail_components": detail_components,
    "evaluated_triangles": triangle_count,
    "length_unit": scene.unit_settings.length_unit,
    "material_colors": material_colors,
    "material_roughness": material_roughness,
    "module_x_ranges_m": module_x_ranges,
    "preview_files": [path.name for path in EXPECTED_PREVIEWS],
    "preview_generated_at": preview_timestamp,
    "units": scene.unit_settings.system,
    "workbench_color_type": scene.display.shading.color_type,
}
print("CAMPUS_GATE_PHASE2_VERIFIED " + json.dumps(result, ensure_ascii=False, sort_keys=True))
