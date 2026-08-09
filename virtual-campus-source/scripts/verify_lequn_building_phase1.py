"""Read-only acceptance checks for the Lequn Building Phase 1 graybox."""

from __future__ import annotations

from collections import Counter
import json
import struct
from pathlib import Path

import bpy
from mathutils import Vector


ASSET_ROOT = Path(__file__).resolve().parents[1]
PREVIEW_DIR = ASSET_ROOT / "exports" / "style_benchmark"
GENERATOR_PATH = ASSET_ROOT / "scripts" / "create_lequn_building_phase1.py"
ASSET_COLLECTION = "Lequn_Building_Asset"
PREVIEW_COLLECTION = "Lequn_Building_Preview_Rig"
REQUIRED_OBJECTS = {
    "Lequn_Root",
    "Lequn_MainBody",
    "Lequn_Entrance_Block",
    "Lequn_LeftWing",
    "Lequn_RightWing",
    "Lequn_Roof_Main",
    "Lequn_Roof_LeftWing",
    "Lequn_Roof_RightWing",
    "Lequn_Window_Placeholder",
    "Lequn_Door_Placeholder",
    "Lequn_Conservatory_Block",
    "Lequn_Ground_Base",
    "Lequn_Shrub_Placeholder",
}
PREVIEWS = {
    "front": "lequn_phase1_front.png",
    "45deg": "lequn_phase1_45deg.png",
    "left": "lequn_phase1_left.png",
    "top": "lequn_phase1_top.png",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def world_bounds(obj: bpy.types.Object) -> tuple[float, float, float, float, float, float]:
    points = [obj.matrix_world @ Vector(vertex.co) for vertex in obj.data.vertices]
    require(bool(points), f"{obj.name} has no mesh vertices")
    return tuple(
        round(value, 3)
        for value in (
            min(point.x for point in points),
            min(point.y for point in points),
            min(point.z for point in points),
            max(point.x for point in points),
            max(point.y for point in points),
            max(point.z for point in points),
        )
    )


def dimensions(bounds: tuple[float, ...]) -> tuple[float, float, float]:
    return tuple(round(bounds[index + 3] - bounds[index], 3) for index in range(3))


def face_signature(
    obj: bpy.types.Object, *, mirror_x: bool = False, digits: int = 4
) -> Counter[tuple[tuple[float, float, float], ...]]:
    points = []
    for vertex in obj.data.vertices:
        point = obj.matrix_world @ vertex.co
        x = -point.x if mirror_x else point.x
        points.append(tuple(round(value, digits) for value in (x, point.y, point.z)))
    return Counter(
        tuple(sorted(points[index] for index in polygon.vertices)) for polygon in obj.data.polygons
    )


def are_x_mirrored_meshes(left: bpy.types.Object, right: bpy.types.Object) -> bool:
    return (
        len(left.data.vertices) == len(right.data.vertices)
        and len(left.data.polygons) == len(right.data.polygons)
        and face_signature(left, mirror_x=True) == face_signature(right)
    )


def has_x_mirrored_geometry(obj: bpy.types.Object, digits: int = 4) -> bool:
    points = {
        tuple(round(value, digits) for value in (point.x, point.y, point.z))
        for point in (obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
    }
    return all((-x, y, z) in points for x, y, z in points)


def component_centers(obj: bpy.types.Object) -> list[tuple[float, float, float]]:
    mesh = obj.data
    adjacency = {vertex.index: set() for vertex in mesh.vertices}
    for edge in mesh.edges:
        first, second = edge.vertices
        adjacency[first].add(second)
        adjacency[second].add(first)

    unvisited = set(adjacency)
    centers: list[tuple[float, float, float]] = []
    while unvisited:
        pending = [unvisited.pop()]
        component: list[int] = []
        while pending:
            current = pending.pop()
            component.append(current)
            neighbors = adjacency[current] & unvisited
            unvisited.difference_update(neighbors)
            pending.extend(neighbors)
        points = [obj.matrix_world @ mesh.vertices[index].co for index in component]
        centers.append(
            tuple(round(sum(point[axis] for point in points) / len(points), 3) for axis in range(3))
        )
    return centers


def evaluated_triangle_counts(objects: list[bpy.types.Object]) -> dict[str, int]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    counts: dict[str, int] = {}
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
    require(path.stat().st_size > 1_024, f"preview is empty or truncated: {path}")
    with path.open("rb") as handle:
        header = handle.read(24)
    require(header[:8] == b"\x89PNG\r\n\x1a\n", f"preview is not PNG: {path}")
    return struct.unpack(">II", header[16:24])


def main() -> None:
    collection = bpy.data.collections.get(ASSET_COLLECTION)
    require(collection is not None, f"{ASSET_COLLECTION} collection is missing")

    actual_names = {obj.name for obj in collection.objects}
    require(actual_names == REQUIRED_OBJECTS, f"unexpected asset object set: {sorted(actual_names)}")
    root = bpy.data.objects["Lequn_Root"]
    require(root.type == "EMPTY" and root.parent is None, "Lequn_Root must be an unparented empty")

    asset_objects = list(collection.objects)
    mesh_objects = [obj for obj in asset_objects if obj.type == "MESH"]
    require(len(mesh_objects) == 12, f"expected 12 mesh assets, found {len(mesh_objects)}")
    require(
        all(obj.parent == root for obj in mesh_objects),
        "all mesh assets must be direct children of Lequn_Root",
    )
    require(
        all(tuple(obj.users_collection) == (collection,) for obj in asset_objects),
        "asset objects must belong only to Lequn_Building_Asset",
    )
    require(
        not any(obj.type in {"CAMERA", "LIGHT"} for obj in asset_objects),
        "asset collection contains a camera or light",
    )

    scene = bpy.context.scene
    require(
        scene.unit_settings.system == "METRIC"
        and scene.unit_settings.length_unit == "METERS"
        and abs(scene.unit_settings.scale_length - 1.0) < 1e-6,
        "scene units must be metric metres at 1 unit = 1m",
    )

    main_body = bpy.data.objects["Lequn_MainBody"]
    entrance = bpy.data.objects["Lequn_Entrance_Block"]
    left_wing = bpy.data.objects["Lequn_LeftWing"]
    right_wing = bpy.data.objects["Lequn_RightWing"]
    main_roof = bpy.data.objects["Lequn_Roof_Main"]
    left_roof = bpy.data.objects["Lequn_Roof_LeftWing"]
    right_roof = bpy.data.objects["Lequn_Roof_RightWing"]
    windows = bpy.data.objects["Lequn_Window_Placeholder"]
    doors = bpy.data.objects["Lequn_Door_Placeholder"]
    conservatory = bpy.data.objects["Lequn_Conservatory_Block"]

    main_bounds = world_bounds(main_body)
    require(dimensions(main_bounds) == (16.0, 8.0, 11.2), f"main body dimensions differ: {dimensions(main_bounds)}")
    require(abs((main_bounds[1] + main_bounds[4]) / 2.0 + 1.0) <= 0.01, "main body Y centre must be -1m")
    left_wing_bounds = world_bounds(left_wing)
    right_wing_bounds = world_bounds(right_wing)
    require(dimensions(left_wing_bounds) == (5.0, 8.0, 7.4), "left wing dimensions differ")
    require(dimensions(right_wing_bounds) == (5.0, 8.0, 7.4), "right wing dimensions differ")
    require(
        are_x_mirrored_meshes(left_wing, right_wing),
        "left/right wing meshes are not true X-mirrors",
    )
    require(
        are_x_mirrored_meshes(left_roof, right_roof),
        "left/right wing roof meshes are not true X-mirrors",
    )

    main_roof_bounds = world_bounds(main_roof)
    left_roof_bounds = world_bounds(left_roof)
    right_roof_bounds = world_bounds(right_roof)
    require(abs(main_roof_bounds[5] - 15.0) <= 0.01, f"main roof peak must reach 15m: {main_roof_bounds[5]}")
    require(
        left_roof_bounds[5] < main_roof_bounds[5] and right_roof_bounds[5] < main_roof_bounds[5],
        "wing roofs must be lower than the main roof",
    )

    entrance_bounds = world_bounds(entrance)
    require(abs(entrance_bounds[0] + entrance_bounds[3]) <= 0.01, "front entrance must be X-centred")
    require(entrance_bounds[1] <= -5.9 and entrance_bounds[4] <= -4.85, "entrance must protrude on the -Y front")

    conservatory_bounds = world_bounds(conservatory)
    require(
        dimensions(conservatory_bounds) == (6.0, 3.0, 8.0),
        f"conservatory dimensions differ: {dimensions(conservatory_bounds)}",
    )
    require(
        abs(conservatory_bounds[0] + conservatory_bounds[3]) <= 0.01
        and abs(conservatory_bounds[1] - 3.0) <= 0.01
        and abs(conservatory_bounds[4] - 6.0) <= 0.01,
        "conservatory must be rear-centred and connect at Y=+3m",
    )

    require(has_x_mirrored_geometry(windows), "window placeholder geometry is not X-symmetric")
    require(has_x_mirrored_geometry(doors), "door placeholder geometry is not X-symmetric")
    window_centers = component_centers(windows)
    floor_levels = sorted({round(center[2], 2) for center in window_centers})
    require(len(floor_levels) == 3, f"window rhythm must show exactly three floors: {floor_levels}")
    floor_ranges = ((1.2, 2.5), (4.3, 6.2), (7.5, 9.5))
    require(
        all(lower <= level <= upper for level, (lower, upper) in zip(floor_levels, floor_ranges)),
        f"window floor levels fall outside reasonable three-storey Z ranges: {floor_levels}",
    )
    floor_gaps = [round(floor_levels[index + 1] - floor_levels[index], 2) for index in range(2)]
    require(
        all(2.8 <= gap <= 3.8 for gap in floor_gaps) and abs(floor_gaps[0] - floor_gaps[1]) <= 0.25,
        f"window floor spacing is not a regular three-storey rhythm: {floor_gaps}",
    )
    require(
        all(any(abs(other[0] + center[0]) <= 0.01 and other[1:] == center[1:] for other in window_centers) for center in window_centers),
        "window components do not form symmetric left/right pairs",
    )
    door_centers = component_centers(doors)
    require(len(door_centers) >= 3, "door placeholder must include the front and paired side doors")
    front_doors = [center for center in door_centers if abs(center[0]) < 2.0 and center[1] <= -5.8]
    left_side_doors = [center for center in door_centers if center[0] < -8.0]
    right_side_doors = [center for center in door_centers if center[0] > 8.0]
    require(len(front_doors) >= 1, "door placeholder has no centred -Y front entrance")
    require(
        len(left_side_doors) == 1 and len(right_side_doors) == 1,
        "door placeholder must have one side door on each wing",
    )
    require(
        left_wing_bounds[0] <= left_side_doors[0][0] <= left_wing_bounds[3]
        and left_wing_bounds[1] <= left_side_doors[0][1] <= left_wing_bounds[4]
        and right_wing_bounds[0] <= right_side_doors[0][0] <= right_wing_bounds[3]
        and right_wing_bounds[1] <= right_side_doors[0][1] <= right_wing_bounds[4],
        "side doors must lie on the left and right wing footprints",
    )
    require(
        all(
            abs(actual - expected) <= 0.01
            for actual, expected in zip(
                right_side_doors[0],
                (-left_side_doors[0][0], left_side_doors[0][1], left_side_doors[0][2]),
            )
        ),
        "left/right side doors are not X-mirrored",
    )

    all_points = [obj.matrix_world @ vertex.co for obj in mesh_objects for vertex in obj.data.vertices]
    asset_bounds = tuple(
        round(value, 3)
        for value in (
            min(point.x for point in all_points),
            min(point.y for point in all_points),
            min(point.z for point in all_points),
            max(point.x for point in all_points),
            max(point.y for point in all_points),
            max(point.z for point in all_points),
        )
    )
    building_objects = [
        obj
        for obj in mesh_objects
        if obj.name not in {"Lequn_Ground_Base", "Lequn_Shrub_Placeholder"}
    ]
    building_points = [
        obj.matrix_world @ vertex.co for obj in building_objects for vertex in obj.data.vertices
    ]
    building_bounds = tuple(
        round(value, 3)
        for value in (
            min(point.x for point in building_points),
            min(point.y for point in building_points),
            min(point.z for point in building_points),
            max(point.x for point in building_points),
            max(point.y for point in building_points),
            max(point.z for point in building_points),
        )
    )
    expected_building_bounds = (-13.0, -6.0, 0.0, 13.0, 6.0, 15.0)
    building_tolerances = (0.1, 0.05, 0.01, 0.1, 0.05, 0.01)
    require(
        all(
            abs(actual - expected) <= tolerance
            for actual, expected, tolerance in zip(
                building_bounds, expected_building_bounds, building_tolerances
            )
        ),
        f"building-only bounds differ from approximately 26x12x15m: {building_bounds}",
    )

    triangle_counts = evaluated_triangle_counts(mesh_objects)
    triangles = sum(triangle_counts.values())
    print("LEQUN_TRIANGLE_BREAKDOWN " + json.dumps(triangle_counts, sort_keys=True))
    require(3_000 <= triangles <= 8_000, f"evaluated triangle count out of range: {triangles}")

    rig = bpy.data.collections.get(PREVIEW_COLLECTION)
    require(rig is not None, f"{PREVIEW_COLLECTION} collection is missing")
    rig_objects = list(rig.objects)
    preview_types = {obj.type for obj in rig_objects}
    require("CAMERA" in preview_types and "LIGHT" in preview_types, "preview rig needs cameras and lights")
    require(
        all(tuple(obj.users_collection) == (rig,) for obj in rig_objects),
        "preview-rig objects must belong only to Lequn_Building_Preview_Rig",
    )
    camera_lights = [obj for obj in bpy.data.objects if obj.type in {"CAMERA", "LIGHT"}]
    require(
        bool(camera_lights) and all(tuple(obj.users_collection) == (rig,) for obj in camera_lights),
        "all scene cameras and lights must exist only in Lequn_Building_Preview_Rig",
    )
    preview_ground = bpy.data.objects.get("Lequn_Preview_Ground")
    require(
        preview_ground is not None and tuple(preview_ground.users_collection) == (rig,),
        "preview ground must exist only in Lequn_Building_Preview_Rig",
    )

    generator_source = GENERATOR_PATH.read_text(encoding="utf-8") if GENERATOR_PATH.is_file() else ""
    forbidden_export_calls = ("bpy.ops.export_scene.gltf", "bpy.ops.wm.gltf", "bpy.ops.export_scene.fbx")
    require(
        not any(token in generator_source for token in forbidden_export_calls),
        "generator contains an asset export call",
    )
    glb_outputs = sorted(path for path in ASSET_ROOT.rglob("*.glb") if "lequn" in path.name.lower())
    require(not glb_outputs, f"unexpected Lequn GLB output(s): {glb_outputs}")

    preview_dimensions = {
        view: png_dimensions(PREVIEW_DIR / filename) for view, filename in PREVIEWS.items()
    }
    require(
        len(set(preview_dimensions.values())) == 1
        and next(iter(preview_dimensions.values()))[0] >= 640
        and next(iter(preview_dimensions.values()))[1] >= 480,
        f"preview dimensions are inconsistent or too small: {preview_dimensions}",
    )

    result = {
        "units": "metric_metres",
        "floors": 3,
        "front_direction": "-Y",
        "conservatory": "rear_centered",
        "main_dimensions_m": dimensions(main_bounds),
        "building_bounds_m": building_bounds,
        "asset_bounds_m": asset_bounds,
        "floor_levels_m": floor_levels,
        "floor_gaps_m": floor_gaps,
        "window_components": len(window_centers),
        "door_components": len(door_centers),
        "triangles": triangles,
        "triangle_breakdown": triangle_counts,
        "previews": preview_dimensions,
    }
    print("LEQUN_BUILDING_PHASE1_VERIFIED " + json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
