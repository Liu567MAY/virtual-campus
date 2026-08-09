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
REQUIRED_OBJECTS = {
    "Lequn_Root", "Lequn_MainBody", "Lequn_Entrance_Block", "Lequn_LeftWing",
    "Lequn_RightWing", "Lequn_Roof_Main", "Lequn_Roof_LeftWing",
    "Lequn_Roof_RightWing", "Lequn_Roof_Rhythm", "Lequn_Foundation_Trim",
    "Lequn_Window_Recesses", "Lequn_Window_Frames", "Lequn_Window_Glass",
    "Lequn_Window_Mullions", "Lequn_Door_Panels", "Lequn_Door_Glass",
    "Lequn_Door_Frames", "Lequn_Door_Hardware", "Lequn_Conservatory_Body",
    "Lequn_Conservatory_Frame", "Lequn_Conservatory_Glass", "Lequn_Ground_Base",
    "Lequn_Scale_Shrubs",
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
    "Lequn_Window_Frames": 0.015,
    "Lequn_Door_Frames": 0.015,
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
    for polygon in obj.data.polygons:
        points = [obj.matrix_world @ obj.data.vertices[index].co for index in polygon.vertices]
        if not all(abs(point.x - outer_x) <= 0.001 for point in points):
            continue
        y_min, y_max = min(point.y for point in points), max(point.y for point in points)
        z_min, z_max = min(point.z for point in points), max(point.z for point in points)
        if y_max > 0.10 and y_min < 1.70 and z_max > 0.15 and z_min < 2.20:
            return False
    return True


def camera_faces(camera: bpy.types.Object, target: Vector, minimum_dot: float) -> bool:
    forward = camera.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
    return forward.dot((target - camera.location).normalized()) >= minimum_dot


def side_window_door_depths(outward_sign: float) -> tuple[float, float]:
    window_points = []
    for name in ("Lequn_Window_Recesses", "Lequn_Window_Frames", "Lequn_Window_Glass", "Lequn_Window_Mullions"):
        for point in world_points(bpy.data.objects[name]):
            if outward_sign * point.x > 12.5 and -0.70 <= point.y <= 0.70 and 1.0 <= point.z <= 2.6:
                window_points.append(point)
    door_points = []
    for name in ("Lequn_Door_Panels", "Lequn_Door_Frames", "Lequn_Door_Glass", "Lequn_Door_Hardware"):
        for point in world_points(bpy.data.objects[name]):
            if outward_sign * point.x > 12.5 and 0.05 <= point.y <= 1.75 and 0.0 <= point.z <= 2.5:
                door_points.append(point)
    require(bool(window_points) and bool(door_points), "side-window/door depth samples are missing")
    return (
        max(outward_sign * point.x for point in window_points),
        min(outward_sign * point.x for point in door_points),
    )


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
    actual_names = {obj.name for obj in collection.objects}
    require(actual_names == REQUIRED_OBJECTS, f"unexpected asset object set: {sorted(actual_names)}")
    require(not any("Placeholder" in name for name in actual_names), "Phase 2 must not retain graybox placeholders")

    root = bpy.data.objects["Lequn_Root"]
    require(root.type == "EMPTY" and root.parent is None, "Lequn_Root must be an unparented empty")
    require(root.get("lequn_phase") == 2, "Lequn_Root must declare Phase 2")
    require(root.get("spatial_source") == "create_lequn_building_phase1.py", "Phase 2 must declare its Phase 1 source")
    require(root.get("front_direction") == "-Y", "front direction must remain -Y")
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
    require(world_bounds(main_body) == (-8.0, -5.0, 0.0, 8.0, 3.0, 11.2), "main body position or size changed")
    require(world_bounds(left_wing) == (-13.0, -5.0, 0.0, -8.0, 3.0, 7.4), "left wing position or size changed")
    require(world_bounds(right_wing) == (8.0, -5.0, 0.0, 13.0, 3.0, 7.4), "right wing position or size changed")
    require(are_x_mirrored_meshes(left_wing, right_wing), "wing meshes are not true X mirrors")
    require(are_x_mirrored_meshes(left_roof, right_roof), "independent wing roofs are not true X mirrors")
    require(left_roof.data != right_roof.data, "wing roofs must own independent meshes")
    require(math.isclose(world_bounds(main_roof)[5], 15.0, abs_tol=0.01), "main roof peak must remain 15m")
    require(world_bounds(left_roof)[5] < world_bounds(main_roof)[5], "wing roofs must stay below the main roof")
    require(world_bounds(main_roof) == (-8.25, -5.25, 11.0, 8.25, 3.25, 15.0), "main roof position changed")
    require(world_bounds(left_roof) == (-13.0, -5.0, 7.25, -8.0, 3.0, 9.45), "left roof position changed")
    require(world_bounds(right_roof) == (8.0, -5.0, 7.25, 13.0, 3.0, 9.45), "right roof position changed")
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
    require(window_counts == {"recesses": 42, "frames": 168, "glass": 42, "mullions": 84},
            f"window module counts changed: {window_counts}")
    floor_levels = sorted({round(center[2], 2) for center in component_centers(bpy.data.objects["Lequn_Window_Recesses"])})
    require(floor_levels == [1.8, 5.1, 8.4], f"window floors changed: {floor_levels}")
    require([round(floor_levels[index + 1] - floor_levels[index], 2) for index in range(2)] == [3.3, 3.3],
            "window floor spacing changed")
    require(has_x_mirrored_geometry(bpy.data.objects["Lequn_Window_Recesses"]), "window positions must be X mirrored")
    window_bounds = {
        "Lequn_Window_Recesses": (-13.05, -5.05, 1.075, 13.05, 3.05, 9.125),
        "Lequn_Window_Frames": (-13.115, -5.115, 1.075, 13.115, 3.115, 9.125),
        "Lequn_Window_Glass": (-13.068, -5.068, 1.185, 13.068, 3.068, 9.015),
        "Lequn_Window_Mullions": (-13.115, -5.125, 1.195, 13.115, 3.125, 9.005),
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
    require(door_counts == {"panels": 4, "glass": 4, "frames": 16, "hardware": 4},
            f"door module counts changed: {door_counts}")
    require(has_x_mirrored_geometry(bpy.data.objects["Lequn_Door_Panels"]), "doors must remain X mirrored")
    door_bounds = {
        "Lequn_Door_Panels": (-12.98, -5.96, 0.0, 12.98, 1.725, 2.5),
        "Lequn_Door_Glass": (-12.99, -5.983, 1.046, 12.99, 1.595, 2.263),
        "Lequn_Door_Frames": (-13.0, -6.015, 0.0, 13.0, 1.725, 2.5),
        "Lequn_Door_Hardware": (-13.0, -6.035, 0.89, 13.0, 1.397, 1.15),
    }
    for name, expected in door_bounds.items():
        obj = bpy.data.objects[name]
        require(has_x_mirrored_geometry(obj), f"{name} must retain actual X-mirrored geometry")
        actual = world_bounds(obj)
        require(all(abs(value - target) <= 0.001 for value, target in zip(actual, expected)),
                f"{name} no longer aligns with the locked door openings: {actual}")
    require(front_door_aperture_is_open(entrance),
            "front entrance must have a real aperture so the blue double-door panels remain visible")
    require(side_door_aperture_is_open(left_wing, -1.0), "left wing must have a real side-door aperture")
    require(side_door_aperture_is_open(right_wing, 1.0), "right wing must have a real side-door aperture")
    for side in (-1.0, 1.0):
        window_depth, door_depth = side_window_door_depths(side)
        require(window_depth + 0.004 <= door_depth,
                f"side window and door must be depth-partitioned without intersection: {window_depth:.3f}, {door_depth:.3f}")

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
        building_bounds, (-13.0, -6.0, 0.0, 13.0, 6.0, 15.0),
        (0.12, 0.08, 0.01, 0.12, 0.01, 0.01))),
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
