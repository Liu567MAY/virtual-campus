"""Read-only acceptance checks for the Lequn Building Phase 2 asset."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import struct

import bpy
from mathutils import Vector


ASSET_ROOT = Path(__file__).resolve().parents[1]
BLEND_PATH = ASSET_ROOT / "blend" / "Lequn_Building_Phase2.blend"
PREVIEW_DIR = ASSET_ROOT / "exports" / "style_benchmark"
ASSET_COLLECTION = "Lequn_Building_Asset"
PREVIEW_COLLECTION = "Lequn_Building_Preview_Rig"
PREVIEWS = {
    "front": "lequn_phase2_front.png",
    "45deg": "lequn_phase2_45deg.png",
    "left": "lequn_phase2_left.png",
    "rear_45deg": "lequn_phase2_rear_45deg.png",
    "top": "lequn_phase2_top.png",
}
SIDE_WINDOW_LAYOUT = {
    1.8: (-3.25, -0.95, 0.20, 2.50),
    5.1: (-3.25, -2.10, -0.95, 0.20, 1.35, 2.50),
    8.4: (-3.25, -2.10, -0.95, 0.20, 1.35, 2.50),
}
SIDE_DOOR_Y = (-2.10, 1.35)
SIDE_WALL_FACE_SIGNATURE = (
    (-4.0, -2.54, 0.0, 11.2, 16.352),
    (-2.54, -1.66, 2.35, 11.2, 7.788),
    (-1.66, 0.91, 0.0, 11.2, 28.784),
    (0.91, 1.79, 2.35, 11.2, 7.788),
    (1.79, 3.0, 0.0, 11.2, 13.552),
)
REQUIRED_OBJECTS = {
    "Lequn_Root", "Lequn_MainBody", "Lequn_Entrance_Block", "Lequn_LeftWing",
    "Lequn_RightWing", "Lequn_Roof_Main", "Lequn_Roof_LeftWing",
    "Lequn_Roof_RightWing", "Lequn_Roof_Rhythm", "Lequn_Foundation_Trim",
    "Lequn_Window_Recesses", "Lequn_Window_Frames", "Lequn_Window_Glass",
    "Lequn_Window_Mullions", "Lequn_Door_Panels", "Lequn_Door_Glass",
    "Lequn_Door_Frames", "Lequn_Door_Hardware", "Lequn_Conservatory_Body",
    "Lequn_Conservatory_Frame", "Lequn_Conservatory_Glass", "Lequn_Ground_Base",
    "Lequn_Scale_Shrubs", "Lequn_Side_Door_Awnings",
}
MATERIAL_SPECS = {
    "Lequn_Wall_Cream": ("#F3E6CF", 0.82),
    "Lequn_Warm_Beige": ("#D7B987", 0.80),
    "Lequn_Foundation": ("#B8AEA0", 0.84),
    "Lequn_Roof_Blue": ("#2D79D6", 0.66),
    "Lequn_Roof_Deep_Blue": ("#1F58A8", 0.70),
    "Lequn_Glass_Cyan": ("#67C8D8", 0.42),
    "Lequn_Ground_Sage": ("#92AE7D", 0.90),
    "Lequn_Shrub_Green": ("#4F8A5B", 0.88),
}
EXPECTED_MATERIALS = {
    "Lequn_MainBody": "Lequn_Wall_Cream",
    "Lequn_Entrance_Block": "Lequn_Warm_Beige",
    "Lequn_LeftWing": "Lequn_Wall_Cream",
    "Lequn_RightWing": "Lequn_Wall_Cream",
    "Lequn_Roof_Main": "Lequn_Roof_Blue",
    "Lequn_Roof_LeftWing": "Lequn_Roof_Blue",
    "Lequn_Roof_RightWing": "Lequn_Roof_Blue",
    "Lequn_Roof_Rhythm": "Lequn_Roof_Deep_Blue",
    "Lequn_Foundation_Trim": "Lequn_Foundation",
    "Lequn_Window_Recesses": "Lequn_Roof_Deep_Blue",
    "Lequn_Window_Frames": "Lequn_Warm_Beige",
    "Lequn_Window_Glass": "Lequn_Glass_Cyan",
    "Lequn_Window_Mullions": "Lequn_Roof_Blue",
    "Lequn_Door_Panels": "Lequn_Roof_Blue",
    "Lequn_Door_Glass": "Lequn_Glass_Cyan",
    "Lequn_Door_Frames": "Lequn_Roof_Deep_Blue",
    "Lequn_Door_Hardware": "Lequn_Warm_Beige",
    "Lequn_Side_Door_Awnings": "Lequn_Roof_Blue",
    "Lequn_Conservatory_Body": "Lequn_Foundation",
    "Lequn_Conservatory_Frame": "Lequn_Roof_Blue",
    "Lequn_Conservatory_Glass": "Lequn_Glass_Cyan",
    "Lequn_Ground_Base": "Lequn_Ground_Sage",
    "Lequn_Scale_Shrubs": "Lequn_Shrub_Green",
}
EXPECTED_BEVELS = {
    "Lequn_MainBody": 0.05, "Lequn_Entrance_Block": 0.035,
    "Lequn_LeftWing": 0.05, "Lequn_RightWing": 0.05,
    "Lequn_Roof_Main": 0.04, "Lequn_Roof_LeftWing": 0.04,
    "Lequn_Roof_RightWing": 0.04, "Lequn_Foundation_Trim": 0.025,
    "Lequn_Door_Frames": 0.015,
    "Lequn_Side_Door_Awnings": 0.018,
    "Lequn_Conservatory_Body": 0.025, "Lequn_Conservatory_Frame": 0.018,
    "Lequn_Ground_Base": 0.04,
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def srgb_channel(channel: int) -> float:
    value = channel / 255.0
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def linear_rgba(hex_value: str) -> tuple[float, float, float, float]:
    return tuple(srgb_channel(int(hex_value[index:index + 2], 16)) for index in (1, 3, 5)) + (1.0,)


def world_points(obj: bpy.types.Object) -> list[Vector]:
    return [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]


def bounds_for(objects: list[bpy.types.Object]) -> tuple[float, float, float, float, float, float]:
    points = [point for obj in objects for point in world_points(obj)]
    require(bool(points), "bounds require mesh vertices")
    return tuple(round(value, 3) for value in (
        min(point.x for point in points), min(point.y for point in points), min(point.z for point in points),
        max(point.x for point in points), max(point.y for point in points), max(point.z for point in points),
    ))


def world_bounds(obj: bpy.types.Object) -> tuple[float, float, float, float, float, float]:
    return bounds_for([obj])


def dimensions(bounds: tuple[float, ...]) -> tuple[float, float, float]:
    return tuple(round(bounds[index + 3] - bounds[index], 3) for index in range(3))


def face_signature(obj: bpy.types.Object, *, mirror_x: bool = False) -> Counter:
    points = []
    for point in world_points(obj):
        points.append((round(-point.x if mirror_x else point.x, 4), round(point.y, 4), round(point.z, 4)))
    return Counter(tuple(sorted(points[index] for index in polygon.vertices)) for polygon in obj.data.polygons)


def are_x_mirrored_meshes(left: bpy.types.Object, right: bpy.types.Object) -> bool:
    return (len(left.data.vertices) == len(right.data.vertices)
            and len(left.data.polygons) == len(right.data.polygons)
            and face_signature(left, mirror_x=True) == face_signature(right))


def has_x_mirrored_geometry(obj: bpy.types.Object) -> bool:
    points = {(round(point.x, 4), round(point.y, 4), round(point.z, 4)) for point in world_points(obj)}
    return all((-x, y, z) in points for x, y, z in points)


def component_centers(obj: bpy.types.Object) -> list[tuple[float, float, float]]:
    mesh = obj.data
    adjacent = {vertex.index: set() for vertex in mesh.vertices}
    for edge in mesh.edges:
        first, second = edge.vertices
        adjacent[first].add(second)
        adjacent[second].add(first)
    unseen = set(adjacent)
    centers = []
    while unseen:
        pending = [unseen.pop()]
        component = []
        while pending:
            current = pending.pop()
            component.append(current)
            neighbours = adjacent[current] & unseen
            unseen.difference_update(neighbours)
            pending.extend(neighbours)
        points = [obj.matrix_world @ mesh.vertices[index].co for index in component]
        centers.append(tuple(round(sum(point[axis] for point in points) / len(points), 3) for axis in range(3)))
    return centers


def polygon_area(points: list[Vector]) -> float:
    if len(points) < 3:
        return 0.0
    origin = points[0]
    return sum((points[index] - origin).cross(points[index + 1] - origin).length / 2.0
               for index in range(1, len(points) - 1))


def side_wall_coverage(
    obj: bpy.types.Object,
    outward_sign: float,
) -> tuple[tuple[tuple[float, ...], ...], float, int]:
    outer_x = world_bounds(obj)[0 if outward_sign < 0.0 else 3]
    signature = []
    area_total = 0.0
    degenerate = 0
    for polygon in obj.data.polygons:
        points = [obj.matrix_world @ obj.data.vertices[index].co for index in polygon.vertices]
        if not all(abs(point.x - outer_x) <= 0.001 for point in points):
            continue
        area = polygon_area(points)
        if area <= 0.001:
            degenerate += 1
            continue
        y_min, y_max = min(point.y for point in points), max(point.y for point in points)
        z_min, z_max = min(point.z for point in points), max(point.z for point in points)
        signature.append(tuple(round(value, 3) for value in (y_min, y_max, z_min, z_max, area)))
        area_total += area
    return tuple(sorted(signature)), round(area_total, 3), degenerate


def side_aperture_signature(obj: bpy.types.Object, outward_sign: float) -> tuple[tuple[float, float], ...]:
    outer_x = world_bounds(obj)[0 if outward_sign < 0.0 else 3]
    intervals = []
    for polygon in obj.data.polygons:
        points = [obj.matrix_world @ obj.data.vertices[index].co for index in polygon.vertices]
        if not all(abs(point.x - outer_x) <= 0.001 for point in points) or polygon_area(points) <= 0.001:
            continue
        z_min, z_max = min(point.z for point in points), max(point.z for point in points)
        if z_min <= 0.001 and z_max >= 2.20:
            intervals.append((min(point.y for point in points), max(point.y for point in points)))
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1] + 0.001:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    gaps = []
    cursor = world_bounds(obj)[1]
    for start, end in merged:
        if start - cursor > 0.05:
            gaps.append((round((cursor + start) / 2.0, 3), round(start - cursor, 3)))
        cursor = max(cursor, end)
    y_max = world_bounds(obj)[4]
    if y_max - cursor > 0.05:
        gaps.append((round((cursor + y_max) / 2.0, 3), round(y_max - cursor, 3)))
    return tuple(gaps)


def side_floor_y_multiset(obj: bpy.types.Object, outward_sign: float) -> Counter:
    result = Counter()
    levels = tuple(SIDE_WINDOW_LAYOUT)
    for x, y, z in component_centers(obj):
        if outward_sign * x <= 12.5:
            continue
        level = min(levels, key=lambda candidate: abs(z - candidate))
        if abs(z - level) <= 0.80:
            result[(level, round(y, 3))] += 1
    return result


def expected_side_window_multiset(y_offsets: tuple[float, ...]) -> Counter:
    result = Counter()
    for level, positions in SIDE_WINDOW_LAYOUT.items():
        for y in positions:
            for offset in y_offsets:
                result[(level, round(y + offset, 3))] += 1
    return result


def side_y_multiset(obj: bpy.types.Object, outward_sign: float) -> Counter:
    return Counter(round(y, 3) for x, y, _z in component_centers(obj) if outward_sign * x > 12.5)


def side_elevation_violations() -> list[str]:
    """Return every structural reason the asset cannot read as a true long X-side elevation."""
    violations = []
    main_body = bpy.data.objects.get("Lequn_MainBody")
    main_roof = bpy.data.objects.get("Lequn_Roof_Main")
    recesses = bpy.data.objects.get("Lequn_Window_Recesses")
    door_panels = bpy.data.objects.get("Lequn_Door_Panels")
    awnings = bpy.data.objects.get("Lequn_Side_Door_Awnings")

    if main_body is None:
        violations.append("missing main body")
    else:
        bounds = world_bounds(main_body)
        if bounds[0] > -12.95 or bounds[3] < 12.95 or bounds[4] - bounds[1] < 6.5 or bounds[5] < 11.0:
            violations.append(f"outer X sides are not continuous three-storey main facades: {bounds}")
        for side in (-1.0, 1.0):
            coverage, area, degenerate = side_wall_coverage(main_body, side)
            if coverage != SIDE_WALL_FACE_SIGNATURE or not math.isclose(area, 74.264, abs_tol=0.001) or degenerate:
                violations.append(
                    f"X side {int(side):+d} needs 74.264m2 of non-degenerate wall coverage, "
                    f"got area={area}, degenerate={degenerate}, faces={coverage}"
                )

    if main_roof is None:
        violations.append("missing main roof")
    else:
        points = world_points(main_roof)
        peak_z = max(point.z for point in points)
        ridge = [point for point in points if abs(point.z - peak_z) <= 0.01]
        ridge_x_span = max(point.x for point in ridge) - min(point.x for point in ridge)
        ridge_y_span = max(point.y for point in ridge) - min(point.y for point in ridge)
        if ridge_y_span < 6.0 or ridge_x_span > 0.1:
            violations.append(
                f"main roof ridge must run along Y, got X span {ridge_x_span:.2f}m and Y span {ridge_y_span:.2f}m"
            )

    if recesses is None:
        violations.append("missing window recesses")
    else:
        centers = component_centers(recesses)
        for side in (-1.0, 1.0):
            counts = {
                level: sum(
                    1 for x, _y, z in centers
                    if side * x > 12.5 and abs(z - level) <= 0.05
                )
                for level in (1.8, 5.1, 8.4)
            }
            if counts != {1.8: 4, 5.1: 6, 8.4: 6}:
                violations.append(f"X side {int(side):+d} needs 4/6/6 long-facade windows, got {counts}")
        window_components = {
            "recesses": ("Lequn_Window_Recesses", (0.0,)),
            "frames": ("Lequn_Window_Frames", (-0.30, 0.0, 0.0, 0.30)),
            "glass": ("Lequn_Window_Glass", (0.0,)),
            "mullions": ("Lequn_Window_Mullions", (0.0, 0.0)),
        }
        for side in (-1.0, 1.0):
            for label, (name, y_offsets) in window_components.items():
                obj = bpy.data.objects.get(name)
                if obj is None:
                    violations.append(f"missing window {label}")
                    continue
                actual = side_floor_y_multiset(obj, side)
                expected = expected_side_window_multiset(y_offsets)
                if actual != expected:
                    violations.append(
                        f"X side {int(side):+d} {label} must preserve the complete floor/Y multiset: {actual}"
                    )

    if door_panels is None:
        violations.append("missing door panels")
    else:
        centers = component_centers(door_panels)
        for side in (-1.0, 1.0):
            count = sum(1 for x, _y, _z in centers if side * x > 12.5)
            if count != 2:
                violations.append(f"X side {int(side):+d} needs two ground-floor side doors, got {count}")

    if awnings is None:
        violations.append("missing mirrored blue side-door awnings")
    else:
        centers = component_centers(awnings)
        if len(centers) != 4 or not has_x_mirrored_geometry(awnings):
            violations.append(f"side-door awnings must be four X-mirrored modules, got {len(centers)}")
    door_objects = {
        "panels": door_panels,
        "glass": bpy.data.objects.get("Lequn_Door_Glass"),
        "frames": bpy.data.objects.get("Lequn_Door_Frames"),
        "hardware": bpy.data.objects.get("Lequn_Door_Hardware"),
        "awnings": awnings,
    }
    missing_door_modules = [label for label, obj in door_objects.items() if obj is None]
    if missing_door_modules:
        violations.append(f"missing door modules: {missing_door_modules}")
    if main_body is not None and not missing_door_modules:
        expected_door_centers = Counter(round(y, 3) for y in SIDE_DOOR_Y)
        expected_door_modules = {
            "panels": expected_door_centers,
            "glass": expected_door_centers,
            "frames": Counter((-2.485, -2.10, -2.10, -1.715, 0.965, 1.35, 1.35, 1.735)),
            "hardware": Counter((-1.854, 1.596)),
            "awnings": expected_door_centers,
        }
        for side in (-1.0, 1.0):
            apertures = side_aperture_signature(main_body, side)
            aperture_centers = Counter(center for center, _width in apertures)
            if apertures != ((-2.10, 0.88), (1.35, 0.88)):
                violations.append(f"X side {int(side):+d} door apertures changed: {apertures}")
            for label, expected in expected_door_modules.items():
                actual = side_y_multiset(door_objects[label], side)
                if actual != expected:
                    violations.append(f"X side {int(side):+d} door {label} Y multiset changed: {actual}")
            if side_y_multiset(door_panels, side) != aperture_centers or side_y_multiset(awnings, side) != aperture_centers:
                violations.append(
                    f"X side {int(side):+d} door panels, apertures, and awnings must match one-to-one"
                )
    return violations


def front_door_aperture_is_open(obj: bpy.types.Object) -> bool:
    front_y = world_bounds(obj)[1]
    for polygon in obj.data.polygons:
        points = [obj.matrix_world @ obj.data.vertices[index].co for index in polygon.vertices]
        if not all(abs(point.y - front_y) <= 0.001 for point in points):
            continue
        x_min, x_max = min(point.x for point in points), max(point.x for point in points)
        z_min, z_max = min(point.z for point in points), max(point.z for point in points)
        if x_max > -1.30 and x_min < 1.30 and z_max > 0.45 and z_min < 2.45:
            return False
    return True


def side_door_aperture_is_open(obj: bpy.types.Object, outward_sign: float) -> bool:
    outer_x = world_bounds(obj)[0 if outward_sign < 0.0 else 3]
    for door_y in (-2.10, 1.35):
        for polygon in obj.data.polygons:
            points = [obj.matrix_world @ obj.data.vertices[index].co for index in polygon.vertices]
            if not all(abs(point.x - outer_x) <= 0.001 for point in points):
                continue
            y_min, y_max = min(point.y for point in points), max(point.y for point in points)
            z_min, z_max = min(point.z for point in points), max(point.z for point in points)
            if y_max > door_y - 0.42 and y_min < door_y + 0.42 and z_max > 0.15 and z_min < 2.20:
                return False
    return True


def camera_faces(camera: bpy.types.Object, target: Vector, minimum_dot: float) -> bool:
    forward = camera.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
    return forward.dot((target - camera.location).normalized()) >= minimum_dot


def evaluated_triangle_counts(objects: list[bpy.types.Object]) -> dict[str, int]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    counts = {}
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            counts[obj.name] = len(mesh.loop_triangles)
        finally:
            evaluated.to_mesh_clear()
    return counts


def png_dimensions(path: Path) -> tuple[int, int]:
    require(path.is_file(), f"preview is missing: {path}")
    require(path.stat().st_size > 10_000, f"preview is empty or trivial: {path}")
    with path.open("rb") as handle:
        header = handle.read(24)
    require(header[:8] == b"\x89PNG\r\n\x1a\n", f"preview is not PNG: {path}")
    return struct.unpack(">II", header[16:24])


def main() -> None:
    collection = bpy.data.collections.get(ASSET_COLLECTION)
    require(collection is not None, f"{ASSET_COLLECTION} collection is missing")
    side_violations = side_elevation_violations()
    require(not side_violations, "side elevation rejected: " + "; ".join(side_violations))
    actual_names = {obj.name for obj in collection.objects}
    require(actual_names == REQUIRED_OBJECTS, f"unexpected asset object set: {sorted(actual_names)}")
    require(not any("Placeholder" in name for name in actual_names), "Phase 2 must not retain graybox placeholders")

    root = bpy.data.objects["Lequn_Root"]
    require(root.type == "EMPTY" and root.parent is None, "Lequn_Root must be an unparented empty")
    require(root.get("lequn_phase") == 2, "Lequn_Root must declare Phase 2")
    require(root.get("spatial_source") == "create_lequn_building_phase1.py", "Phase 2 must declare its Phase 1 source")
    require(root.get("front_direction") == "-Y", "front direction must remain -Y")
    require(root.get("geometry_revision") == "phase2_1_true_side_elevation",
            "Phase 2 must declare the corrected true-side-elevation geometry")
    asset_objects = list(collection.objects)
    mesh_objects = [obj for obj in asset_objects if obj.type == "MESH"]
    require(len(mesh_objects) == len(REQUIRED_OBJECTS) - 1, "every asset object except Lequn_Root must be a mesh")
    require(all(obj.parent == root for obj in mesh_objects), "all asset modules must be direct children of Lequn_Root")
    require(all(tuple(obj.users_collection) == (collection,) for obj in asset_objects), "asset modules must belong only to the asset collection")
    require(not any(obj.type in {"CAMERA", "LIGHT"} for obj in asset_objects), "asset collection contains camera or light")
    require(len({obj.data.as_pointer() for obj in mesh_objects}) == len(mesh_objects), "asset modules need independent mesh data")

    scene = bpy.context.scene
    require(scene.unit_settings.system == "METRIC" and scene.unit_settings.length_unit == "METERS"
            and math.isclose(scene.unit_settings.scale_length, 1.0, abs_tol=1e-6),
            "scene units must be metric metres at scale 1")
    require(not bpy.data.actions and all(obj.animation_data is None for obj in scene.objects), "Phase 2 must not contain animation")

    main_body = bpy.data.objects["Lequn_MainBody"]
    entrance = bpy.data.objects["Lequn_Entrance_Block"]
    left_wing = bpy.data.objects["Lequn_LeftWing"]
    right_wing = bpy.data.objects["Lequn_RightWing"]
    main_roof = bpy.data.objects["Lequn_Roof_Main"]
    left_roof = bpy.data.objects["Lequn_Roof_LeftWing"]
    right_roof = bpy.data.objects["Lequn_Roof_RightWing"]
    require(world_bounds(main_body) == (-13.0, -4.0, 0.0, 13.0, 3.0, 11.2),
            "main body must form the continuous three-storey X-side facades")
    require(world_bounds(left_wing) == (-13.0, -6.0, 0.0, -2.5, -3.8, 7.4),
            "left low wing must remain at the -Y front")
    require(world_bounds(right_wing) == (2.5, -6.0, 0.0, 13.0, -3.8, 7.4),
            "right low wing must remain at the -Y front")
    require(are_x_mirrored_meshes(left_wing, right_wing), "wing meshes are not true X mirrors")
    require(are_x_mirrored_meshes(left_roof, right_roof), "independent wing roofs are not true X mirrors")
    require(left_roof.data != right_roof.data, "wing roofs must own independent meshes")
    require(math.isclose(world_bounds(main_roof)[5], 15.0, abs_tol=0.01), "main roof peak must remain 15m")
    require(world_bounds(left_roof)[5] < world_bounds(main_roof)[5], "wing roofs must stay below the main roof")
    require(world_bounds(main_roof) == (-13.25, -4.25, 11.0, 13.25, 3.25, 15.0),
            "main roof must keep its long Y ridge and side eaves")
    require(world_bounds(left_roof) == (-13.15, -6.15, 7.25, -2.35, -3.65, 9.45),
            "left tiered front roof position changed")
    require(world_bounds(right_roof) == (2.35, -6.15, 7.25, 13.15, -3.65, 9.45),
            "right tiered front roof position changed")
    require(world_bounds(entrance)[1] == -6.0 and abs(world_bounds(entrance)[0] + world_bounds(entrance)[3]) <= 0.01,
            "entrance must remain centred on the -Y front")
    require(world_bounds(entrance) == (-2.5, -6.0, 0.0, 2.5, -5.0, 4.0),
            "entrance coverage must remain X=-2.5..2.5, Y=-6..-5, Z=0..4m")

    rhythm = bpy.data.objects["Lequn_Roof_Rhythm"]
    rhythm_components = len(component_centers(rhythm))
    require(10 <= rhythm_components <= 24, f"roof rhythm must stay low-density: {rhythm_components}")
    require(has_x_mirrored_geometry(rhythm), "roof rhythm must preserve X symmetry")

    window_counts = {
        "recesses": len(component_centers(bpy.data.objects["Lequn_Window_Recesses"])),
        "frames": len(component_centers(bpy.data.objects["Lequn_Window_Frames"])),
        "glass": len(component_centers(bpy.data.objects["Lequn_Window_Glass"])),
        "mullions": len(component_centers(bpy.data.objects["Lequn_Window_Mullions"])),
    }
    require(window_counts == {"recesses": 62, "frames": 248, "glass": 62, "mullions": 124},
            f"window module counts changed: {window_counts}")
    floor_levels = sorted({round(center[2], 2) for center in component_centers(bpy.data.objects["Lequn_Window_Recesses"])})
    require(floor_levels == [1.8, 5.1, 8.4], f"window floors changed: {floor_levels}")
    require([round(floor_levels[index + 1] - floor_levels[index], 2) for index in range(2)] == [3.3, 3.3],
            "window floor spacing changed")
    require(has_x_mirrored_geometry(bpy.data.objects["Lequn_Window_Recesses"]), "window positions must be X mirrored")
    window_bounds = {
        "Lequn_Window_Recesses": (-13.05, -6.05, 1.075, 13.05, 3.05, 9.125),
        "Lequn_Window_Frames": (-13.115, -6.115, 1.075, 13.115, 3.115, 9.125),
        "Lequn_Window_Glass": (-13.068, -6.068, 1.185, 13.068, 3.068, 9.015),
        "Lequn_Window_Mullions": (-13.115, -6.125, 1.195, 13.115, 3.125, 9.005),
    }
    for name, expected in window_bounds.items():
        obj = bpy.data.objects[name]
        require(has_x_mirrored_geometry(obj), f"{name} must retain actual X-mirrored geometry")
        actual = world_bounds(obj)
        require(all(abs(value - target) <= 0.001 for value, target in zip(actual, expected)),
                f"{name} no longer aligns with the locked window openings: {actual}")

    door_counts = {
        "panels": len(component_centers(bpy.data.objects["Lequn_Door_Panels"])),
        "glass": len(component_centers(bpy.data.objects["Lequn_Door_Glass"])),
        "frames": len(component_centers(bpy.data.objects["Lequn_Door_Frames"])),
        "hardware": len(component_centers(bpy.data.objects["Lequn_Door_Hardware"])),
    }
    require(door_counts == {"panels": 6, "glass": 6, "frames": 24, "hardware": 6},
            f"door module counts changed: {door_counts}")
    require(has_x_mirrored_geometry(bpy.data.objects["Lequn_Door_Panels"]), "doors must remain X mirrored")
    door_bounds = {
        "Lequn_Door_Panels": (-12.98, -5.96, 0.0, 12.98, 1.79, 2.5),
        "Lequn_Door_Glass": (-12.99, -5.983, 1.069, 12.99, 1.66, 2.263),
        "Lequn_Door_Frames": (-13.0, -6.015, 0.0, 13.0, 1.79, 2.5),
        "Lequn_Door_Hardware": (-13.0, -6.035, 0.915, 13.0, 1.631, 1.15),
    }
    for name, expected in door_bounds.items():
        obj = bpy.data.objects[name]
        require(has_x_mirrored_geometry(obj), f"{name} must retain actual X-mirrored geometry")
        actual = world_bounds(obj)
        require(all(abs(value - target) <= 0.001 for value, target in zip(actual, expected)),
                f"{name} no longer aligns with the locked door openings: {actual}")
    require(front_door_aperture_is_open(entrance),
            "front entrance must have a real aperture so the blue double-door panels remain visible")
    require(side_door_aperture_is_open(main_body, -1.0), "left main facade must have two real side-door apertures")
    require(side_door_aperture_is_open(main_body, 1.0), "right main facade must have two real side-door apertures")
    awnings = bpy.data.objects["Lequn_Side_Door_Awnings"]
    require(len(component_centers(awnings)) == 4 and has_x_mirrored_geometry(awnings),
            "side doors need four actual X-mirrored blue awnings")
    require(world_bounds(awnings) == (-13.3, -2.71, 2.66, 13.3, 1.96, 2.78),
            f"side-door awnings no longer cover both door pairs: {world_bounds(awnings)}")

    conservatory_objects = [bpy.data.objects[name] for name in (
        "Lequn_Conservatory_Body", "Lequn_Conservatory_Frame", "Lequn_Conservatory_Glass")]
    conservatory_bounds = bounds_for(conservatory_objects)
    require(all(abs(actual - expected) <= tolerance for actual, expected, tolerance in zip(
        conservatory_bounds, (-3.0, 3.0, 0.0, 3.0, 6.0, 8.0),
        (0.01, 0.01, 0.01, 0.01, 0.01, 0.08))),
        f"conservatory must remain rear-centred, connected, and about 6x3x8m: {conservatory_bounds}")
    require(all(has_x_mirrored_geometry(obj) for obj in conservatory_objects), "conservatory modules must be X symmetric")
    require(len(component_centers(bpy.data.objects["Lequn_Conservatory_Frame"])) >= 20, "conservatory frame is too sparse")
    require(len(component_centers(bpy.data.objects["Lequn_Conservatory_Glass"])) >= 14, "conservatory glass is too sparse")

    building_names = REQUIRED_OBJECTS - {"Lequn_Root", "Lequn_Ground_Base", "Lequn_Scale_Shrubs"}
    building_bounds = bounds_for([bpy.data.objects[name] for name in building_names])
    require(all(abs(actual - expected) <= tolerance for actual, expected, tolerance in zip(
        building_bounds, (-13.3, -6.15, 0.0, 13.3, 6.0, 15.0),
        (0.01, 0.01, 0.01, 0.01, 0.01, 0.01))),
        f"building bounds must remain approximately 26x12x15m: {building_bounds}")

    actual_materials = set(bpy.data.materials.keys())
    require(actual_materials == set(MATERIAL_SPECS), f"unexpected material set: {sorted(actual_materials)}")
    material_report = {}
    for name, (hex_value, roughness) in MATERIAL_SPECS.items():
        material = bpy.data.materials[name]
        require(material.node_tree is not None, f"{name} must use a node material")
        require(not any(node.type == "TEX_IMAGE" for node in material.node_tree.nodes), f"{name} must not use image textures")
        principled = material.node_tree.nodes.get("Principled BSDF")
        require(principled is not None, f"{name} is missing Principled BSDF")
        output_nodes = [node for node in material.node_tree.nodes if node.type == "OUTPUT_MATERIAL" and node.is_active_output]
        require(len(output_nodes) == 1, f"{name} must have exactly one active Material Output")
        surface_links = list(output_nodes[0].inputs["Surface"].links)
        require(len(surface_links) == 1 and surface_links[0].from_node == principled,
                f"{name} Principled BSDF must directly drive the active Material Output")
        require(len(material.node_tree.nodes) == 2,
                f"{name} must contain only the controlled Principled BSDF and Material Output nodes")
        require(not any(principled.inputs[socket].is_linked for socket in ("Base Color", "Roughness", "Metallic", "Alpha")),
                f"{name} controlled PBR inputs must not be overridden by node links")
        require(max(abs(actual - expected) for actual, expected in zip(
            tuple(principled.inputs["Base Color"].default_value), linear_rgba(hex_value))) <= 0.0001,
            f"{name} must use exact palette colour {hex_value}")
        require(math.isclose(float(principled.inputs["Roughness"].default_value), roughness, abs_tol=0.0005),
                f"{name} roughness changed")
        require(math.isclose(float(principled.inputs["Metallic"].default_value), 0.0, abs_tol=0.0005),
                f"{name} must remain non-metallic")
        material_report[name] = {"hex": hex_value, "roughness": roughness}
    glass = bpy.data.materials["Lequn_Glass_Cyan"].node_tree.nodes["Principled BSDF"]
    require(float(glass.inputs["Alpha"].default_value) == 1.0, "glass must remain opaque and stylized")

    for obj in mesh_objects:
        assigned = {slot.material.name for slot in obj.material_slots if slot.material is not None}
        require(assigned == {EXPECTED_MATERIALS[obj.name]}, f"{obj.name} material changed: {assigned}")
        bevels = [modifier for modifier in obj.modifiers if modifier.type == "BEVEL"]
        if obj.name in EXPECTED_BEVELS:
            expected = EXPECTED_BEVELS[obj.name]
            require(len(bevels) == 1 and math.isclose(bevels[0].width, expected, abs_tol=0.0005),
                    f"{obj.name} must use {expected:.3f}m bevel")
            require(0.0095 <= bevels[0].width <= 0.0505, f"{obj.name} bevel is outside approved range")
        else:
            require(not bevels, f"{obj.name} must not carry an unbounded bevel")

    forbidden = ("tree", "flower", "bench", "lamp", "road", "sign", "character", "vehicle")
    forbidden_objects = sorted(obj.name for obj in scene.objects if any(word in obj.name.lower() for word in forbidden))
    require(not forbidden_objects, f"Phase 3 environment dressing is forbidden: {forbidden_objects}")
    require(not list(ASSET_ROOT.rglob("*Lequn*.glb")), "Phase 2 must not export a Lequn GLB")

    rig = bpy.data.collections.get(PREVIEW_COLLECTION)
    require(rig is not None, f"{PREVIEW_COLLECTION} collection is missing")
    rig_objects = list(rig.objects)
    camera_names = {f"Lequn_Phase2_Camera_{view}" for view in PREVIEWS}
    light_names = {f"Lequn_Phase2_{name}" for name in ("Key", "Fill", "Rear")}
    require({obj.name for obj in rig_objects} == camera_names | light_names, "preview rig object set changed")
    require(len([obj for obj in rig_objects if obj.type == "CAMERA"]) == 5, "preview rig needs exactly five cameras")
    require(len([obj for obj in rig_objects if obj.type == "LIGHT"]) == 3, "preview rig needs exactly three lights")
    require(all(obj.type in {"CAMERA", "LIGHT"} for obj in rig_objects), "preview rig must not contain environment geometry")
    require(set(scene.objects) == set(asset_objects) | set(rig_objects), "scene contains Phase 3 or unowned extra objects")
    require(set(bpy.data.collections.keys()) == {ASSET_COLLECTION, PREVIEW_COLLECTION},
            "Phase 2 scene must not contain a third environment collection")
    target = Vector((0.0, 0.0, 6.0))
    front_camera = bpy.data.objects["Lequn_Phase2_Camera_front"]
    angle_camera = bpy.data.objects["Lequn_Phase2_Camera_45deg"]
    left_camera = bpy.data.objects["Lequn_Phase2_Camera_left"]
    rear_camera = bpy.data.objects["Lequn_Phase2_Camera_rear_45deg"]
    top_camera = bpy.data.objects["Lequn_Phase2_Camera_top"]
    require(front_camera.location.y < 0.0 and abs(front_camera.location.x) < 0.01 and camera_faces(front_camera, target, 0.98),
            "front camera must face the asset from -Y")
    require(angle_camera.location.x > 0.0 and angle_camera.location.y < 0.0 and camera_faces(angle_camera, target, 0.95),
            "45-degree camera must face the asset from front-right")
    require(left_camera.location.x < 0.0 and abs(left_camera.location.y) < 0.01 and camera_faces(left_camera, target, 0.98),
            "left camera must face the asset from -X")
    require(left_camera.data.type == "ORTHO" and left_camera.data.ortho_scale >= 22.5,
            "left camera must leave visible margin around the complete long roof and side elevation")
    require(rear_camera.location.x < 0.0 and rear_camera.location.y > 0.0 and camera_faces(rear_camera, target, 0.95),
            "rear 45-degree camera must face the asset from rear-left")
    require(top_camera.location.z >= 40.0 and camera_faces(top_camera, Vector((0.0, 0.0, 0.0)), 0.99),
            "top camera must face straight down")

    generated_at = scene.get("Lequn_Phase2_Preview_Generated_At")
    require(isinstance(generated_at, (int, float)) and not isinstance(generated_at, bool), "preview timestamp is missing")
    preview_report = {}
    preview_hashes = set()
    for view, filename in PREVIEWS.items():
        path = PREVIEW_DIR / filename
        size = png_dimensions(path)
        require(size[0] >= 800 and size[1] >= 600, f"preview is below 800x600: {path} {size}")
        require(path.stat().st_mtime >= generated_at, f"preview is older than generated metadata: {path}")
        preview_report[view] = size
        preview_hashes.add(hashlib.sha256(path.read_bytes()).hexdigest())
    require(len(preview_hashes) == 5, "the five previews must contain five distinct rendered views")

    require(Path(bpy.data.filepath).resolve() == BLEND_PATH.resolve(), f"unexpected blend path: {bpy.data.filepath}")
    triangle_counts = evaluated_triangle_counts(mesh_objects)
    triangles = sum(triangle_counts.values())
    print("LEQUN_PHASE2_TRIANGLE_BREAKDOWN " + json.dumps(triangle_counts, sort_keys=True))
    require(8_000 <= triangles <= 15_000, f"evaluated triangle count must be 8000-15000, got {triangles}")
    result = {
        "building_bounds_m": building_bounds,
        "conservatory_bounds_m": conservatory_bounds,
        "door_components": door_counts,
        "evaluated_triangles": triangles,
        "floor_levels_m": floor_levels,
        "front_direction": "-Y",
        "materials": material_report,
        "previews": preview_report,
        "roof_rhythm_components": rhythm_components,
        "window_components": window_counts,
    }
    print("LEQUN_BUILDING_PHASE2_VERIFIED " + json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
