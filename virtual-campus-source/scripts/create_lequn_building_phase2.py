"""Create the warm stylized Lequn Building Phase 2 asset and five previews."""

from __future__ import annotations

from datetime import datetime, timezone
from math import atan
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Vector


SCRIPT_DIR = Path(__file__).resolve().parent
ASSET_ROOT = SCRIPT_DIR.parent
BLEND_PATH = ASSET_ROOT / "blend" / "Lequn_Building_Phase2.blend"
PREVIEW_DIR = ASSET_ROOT / "exports" / "style_benchmark"
PREVIEWS = {
    "front": "lequn_phase2_front.png",
    "45deg": "lequn_phase2_45deg.png",
    "left": "lequn_phase2_left.png",
    "rear_45deg": "lequn_phase2_rear_45deg.png",
    "top": "lequn_phase2_top.png",
}

sys.path.insert(0, str(SCRIPT_DIR))
import create_lequn_building_phase1 as phase1  # noqa: E402


def linear_channel(channel: int) -> float:
    value = channel / 255.0
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def linear_rgba(hex_value: str) -> tuple[float, float, float, float]:
    return tuple(linear_channel(int(hex_value[index : index + 2], 16)) for index in (1, 3, 5)) + (1.0,)


def make_material(name: str, hex_value: str, roughness: float) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    rgba = linear_rgba(hex_value)
    material.diffuse_color = rgba
    principled = material.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = rgba
    principled.inputs["Roughness"].default_value = roughness
    principled.inputs["Metallic"].default_value = 0.0
    return material


def append_oriented_box(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    start = len(vertices)
    phase1.append_box(vertices, faces, (0.0, 0.0, 0.0), size)
    transform = Euler(rotation).to_matrix()
    origin = Vector(center)
    for index in range(start, len(vertices)):
        point = origin + transform @ Vector(vertices[index])
        vertices[index] = tuple(point)


def create_mesh_object(
    collection: bpy.types.Collection,
    root: bpy.types.Object,
    name: str,
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    material: bpy.types.Material,
    *,
    bevel_width: float | None = None,
    bevel_segments: int = 1,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = root
    if bevel_width is not None:
        bevel = obj.modifiers.new("Lequn_Subtle_Bevel", "BEVEL")
        bevel.width = bevel_width
        bevel.segments = bevel_segments
        bevel.limit_method = "ANGLE"
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    return obj


def replace_material(
    obj: bpy.types.Object,
    material: bpy.types.Material,
    bevel_width: float,
    bevel_segments: int = 2,
) -> None:
    obj.data.materials.clear()
    obj.data.materials.append(material)
    for modifier in tuple(obj.modifiers):
        obj.modifiers.remove(modifier)
    bevel = obj.modifiers.new("Lequn_Subtle_Bevel", "BEVEL")
    bevel.width = bevel_width
    bevel.segments = bevel_segments
    bevel.limit_method = "ANGLE"


def rebuild_entrance_with_door_aperture(obj: bpy.types.Object) -> None:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    for center, size in (
        ((-1.73, -5.5, 2.0), (0.74, 1.0, 4.0)),
        ((1.73, -5.5, 2.0), (0.74, 1.0, 4.0)),
        ((0.0, -5.5, 3.25), (2.72, 1.0, 1.5)),
        ((0.0, -5.72, 3.55), (5.0, 0.56, 0.26)),
    ):
        phase1.append_box(vertices, faces, center, size)
    for z, depth, width in ((0.09, 0.82, 4.8), (0.20, 0.58, 4.5), (0.31, 0.34, 4.2)):
        phase1.append_box(vertices, faces, (0.0, phase1.FRONT_Y + depth / 2.0, z), (width, depth, 0.18))
    old_mesh = obj.data
    mesh = bpy.data.meshes.new("Lequn_Entrance_Block_mesh_phase2")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj.data = mesh
    bpy.data.meshes.remove(old_mesh)


SIDE_WINDOW_Y = (-3.25, -2.10, -0.95, 0.20, 1.35, 2.50)
SIDE_DOOR_Y = (-2.10, 1.35)


def replace_mesh(obj: bpy.types.Object, vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]]) -> None:
    old_mesh = obj.data
    mesh = bpy.data.meshes.new(f"{obj.name}_mesh_phase2_1")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj.data = mesh
    bpy.data.meshes.remove(old_mesh)


def rebuild_main_body_with_side_door_apertures(obj: bpy.types.Object) -> None:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    phase1.append_box(vertices, faces, (0.0, -0.5, 5.6), (25.4, 7.0, 11.2))
    door_width = 0.88
    door_height = 2.35
    intervals = [(-4.0, SIDE_DOOR_Y[0] - door_width / 2.0)]
    intervals.append((SIDE_DOOR_Y[0] + door_width / 2.0, SIDE_DOOR_Y[1] - door_width / 2.0))
    intervals.append((SIDE_DOOR_Y[1] + door_width / 2.0, 3.0))
    for outward_sign in (-1.0, 1.0):
        outer_x = outward_sign * 12.85
        for y_min, y_max in intervals:
            phase1.append_box(
                vertices, faces,
                (outer_x, (y_min + y_max) / 2.0, 5.6),
                (0.3, y_max - y_min, 11.2),
            )
        for door_y in SIDE_DOOR_Y:
            phase1.append_box(
                vertices, faces,
                (outer_x, door_y, (door_height + 11.2) / 2.0),
                (0.3, door_width, 11.2 - door_height),
            )
    replace_mesh(obj, vertices, faces)


def rebuild_front_wing(obj: bpy.types.Object, outward_sign: float) -> None:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    center_x = outward_sign * 7.75
    phase1.append_box(vertices, faces, (center_x, -4.9, 3.7), (10.5, 2.2, 7.4))
    replace_mesh(obj, vertices, faces)


def rebuild_roofs() -> None:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    phase1.append_gable_along_y(vertices, faces, -13.25, 13.25, -4.25, 3.25, 11.0, 11.45, 15.0)
    replace_mesh(bpy.data.objects["Lequn_Roof_Main"], vertices, faces)

    for name, x_min, x_max in (
        ("Lequn_Roof_LeftWing", -13.15, -2.35),
        ("Lequn_Roof_RightWing", 2.35, 13.15),
    ):
        vertices, faces = [], []
        phase1.append_gable_along_y(vertices, faces, x_min, x_max, -6.15, -3.65, 7.25, 7.65, 9.45)
        replace_mesh(bpy.data.objects[name], vertices, faces)


def remove_object(name: str) -> None:
    obj = bpy.data.objects.get(name)
    if obj is not None:
        bpy.data.objects.remove(obj, do_unlink=True)


def append_window_module(
    groups: dict[str, tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]],
    center: tuple[float, float, float],
    width: float,
    height: float,
    normal_axis: str,
    outward_sign: float,
    inset: bool = False,
) -> None:
    cx, cy, cz = center
    frame = 0.12
    mullion = 0.045
    if normal_axis == "Y":
        surface = cy
        recess_y = surface + outward_sign * 0.025
        glass_y = surface + outward_sign * 0.045
        frame_y = surface + outward_sign * 0.075
        append_oriented_box(*groups["recess"], (cx, recess_y, cz), (width, 0.05, height))
        append_oriented_box(*groups["glass"], (cx, glass_y, cz), (width - 0.22, 0.045, height - 0.22))
        for x in (cx - width / 2 + frame / 2, cx + width / 2 - frame / 2):
            append_oriented_box(*groups["frame"], (x, frame_y, cz), (frame, 0.08, height))
        for z in (cz - height / 2 + frame / 2, cz + height / 2 - frame / 2):
            append_oriented_box(*groups["frame"], (cx, frame_y, z), (width - 2 * frame, 0.08, frame))
        append_oriented_box(*groups["mullion"], (cx, frame_y + outward_sign * 0.005, cz), (mullion, 0.09, height - 0.24))
        append_oriented_box(*groups["mullion"], (cx, frame_y + outward_sign * 0.005, cz), (width - 0.24, 0.09, mullion))
    else:
        surface = cx
        if inset:
            recess_x = surface - outward_sign * 0.16
            glass_x = surface - outward_sign * 0.11
            frame_x = surface - outward_sign * 0.075
            recess_depth, glass_depth, frame_depth, mullion_depth = 0.04, 0.035, 0.05, 0.05
        else:
            recess_x = surface + outward_sign * 0.025
            glass_x = surface + outward_sign * 0.045
            frame_x = surface + outward_sign * 0.075
            recess_depth, glass_depth, frame_depth, mullion_depth = 0.05, 0.045, 0.08, 0.07
        append_oriented_box(*groups["recess"], (recess_x, cy, cz), (recess_depth, width, height))
        append_oriented_box(*groups["glass"], (glass_x, cy, cz), (glass_depth, width - 0.22, height - 0.22))
        for y in (cy - width / 2 + frame / 2, cy + width / 2 - frame / 2):
            append_oriented_box(*groups["frame"], (frame_x, y, cz), (frame_depth, frame, height))
        for z in (cz - height / 2 + frame / 2, cz + height / 2 - frame / 2):
            append_oriented_box(*groups["frame"], (frame_x, cy, z), (frame_depth, width - 2 * frame, frame))
        mullion_x = frame_x if inset else frame_x + outward_sign * 0.005
        append_oriented_box(*groups["mullion"], (mullion_x, cy, cz), (mullion_depth, mullion, height - 0.24))
        append_oriented_box(*groups["mullion"], (mullion_x, cy, cz), (mullion_depth, width - 0.24, mullion))


def build_windows(
    collection: bpy.types.Collection,
    root: bpy.types.Object,
    materials: dict[str, bpy.types.Material],
) -> None:
    groups = {key: ([], []) for key in ("recess", "frame", "glass", "mullion")}
    levels = (1.8, 5.1, 8.4)
    for z in levels[:2]:
        for x in (-11.0, -8.0, -5.0, 5.0, 8.0, 11.0):
            append_window_module(groups, (x, -6.0, z), 1.32, 1.45, "Y", -1.0)
    for x in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
        append_window_module(groups, (x, -4.0, levels[2]), 1.38, 1.45, "Y", -1.0)
    for z in levels:
        for x in (-10.5, -7.0, 7.0, 10.5):
            append_window_module(groups, (x, 3.0, z), 1.38, 1.45, "Y", 1.0)

    for z in levels:
        side_positions = SIDE_WINDOW_Y if z != levels[0] else tuple(
            y for y in SIDE_WINDOW_Y if y not in SIDE_DOOR_Y
        )
        for x, outward in ((-13.0, -1.0), (13.0, 1.0)):
            for y in side_positions:
                append_window_module(groups, (x, y, z), 0.72, 1.45, "X", outward)

    specs = (
        ("recess", "Lequn_Window_Recesses", "deep_blue", None),
        ("frame", "Lequn_Window_Frames", "warm_beige", None),
        ("glass", "Lequn_Window_Glass", "glass_cyan", None),
        ("mullion", "Lequn_Window_Mullions", "roof_blue", None),
    )
    for key, name, material, bevel in specs:
        create_mesh_object(collection, root, name, *groups[key], materials[material], bevel_width=bevel)


def append_door_module(
    groups: dict[str, tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]],
    center: tuple[float, float, float],
    width: float,
    height: float,
    normal_axis: str,
    outward_sign: float,
    hardware_tangent_sign: float = 1.0,
) -> None:
    cx, cy, cz = center
    frame = 0.11
    if normal_axis == "Y":
        panel_y = cy + outward_sign * 0.015
        glass_y = cy + outward_sign * 0.035
        frame_y = cy + outward_sign * 0.055
        append_oriented_box(*groups["panel"], (cx, panel_y, cz), (width, 0.03, height))
        append_oriented_box(*groups["glass"], (cx, glass_y, cz + height * 0.18), (width - 0.26, 0.035, height * 0.45))
        for x in (cx - width / 2 + frame / 2, cx + width / 2 - frame / 2):
            append_oriented_box(*groups["frame"], (x, frame_y, cz), (frame, 0.06, height))
        for z in (cz - height / 2 + frame / 2, cz + height / 2 - frame / 2):
            append_oriented_box(*groups["frame"], (cx, frame_y, z), (width - 2 * frame, 0.06, frame))
        append_oriented_box(*groups["hardware"], (cx + hardware_tangent_sign * width * 0.28, frame_y + outward_sign * 0.01, cz - 0.18), (0.07, 0.08, 0.16))
    else:
        surface = outward_sign * 13.0
        panel_x = surface - outward_sign * 0.0325
        glass_x = surface - outward_sign * 0.02
        frame_x = surface - outward_sign * 0.01
        append_oriented_box(*groups["panel"], (panel_x, cy, cz), (0.025, width, height))
        append_oriented_box(*groups["glass"], (glass_x, cy, cz + height * 0.18), (0.02, width - 0.26, height * 0.45))
        for y in (cy - width / 2 + frame / 2, cy + width / 2 - frame / 2):
            append_oriented_box(*groups["frame"], (frame_x, y, cz), (0.02, frame, height))
        for z in (cz - height / 2 + frame / 2, cz + height / 2 - frame / 2):
            append_oriented_box(*groups["frame"], (frame_x, cy, z), (0.02, width - 2 * frame, frame))
        append_oriented_box(*groups["hardware"], (surface - outward_sign * 0.005, cy + hardware_tangent_sign * width * 0.28, cz - 0.18), (0.01, 0.07, 0.16))


def build_doors(
    collection: bpy.types.Collection,
    root: bpy.types.Object,
    materials: dict[str, bpy.types.Material],
) -> None:
    groups = {key: ([], []) for key in ("panel", "glass", "frame", "hardware")}
    for x, handle_sign in ((-0.72, 1.0), (0.72, -1.0)):
        append_door_module(groups, (x, -5.93, 1.25), 1.28, 2.5, "Y", -1.0, handle_sign)
    for door_y in SIDE_DOOR_Y:
        append_door_module(groups, (-12.93, door_y, 1.175), 0.88, 2.35, "X", -1.0)
        append_door_module(groups, (12.93, door_y, 1.175), 0.88, 2.35, "X", 1.0)
    specs = (
        ("panel", "Lequn_Door_Panels", "roof_blue", None),
        ("glass", "Lequn_Door_Glass", "glass_cyan", None),
        ("frame", "Lequn_Door_Frames", "deep_blue", 0.015),
        ("hardware", "Lequn_Door_Hardware", "warm_beige", None),
    )
    for key, name, material, bevel in specs:
        create_mesh_object(collection, root, name, *groups[key], materials[material], bevel_width=bevel)


def build_side_door_awnings(
    collection: bpy.types.Collection,
    root: bpy.types.Object,
    material: bpy.types.Material,
) -> None:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    for outward_sign in (-1.0, 1.0):
        for door_y in SIDE_DOOR_Y:
            phase1.append_box(
                vertices, faces,
                (outward_sign * 13.05, door_y, 2.72),
                (0.50, 1.22, 0.12),
            )
    create_mesh_object(collection, root, "Lequn_Side_Door_Awnings", vertices, faces, material, bevel_width=0.018)


def build_conservatory(
    collection: bpy.types.Collection,
    root: bpy.types.Object,
    materials: dict[str, bpy.types.Material],
) -> None:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    phase1.append_box(vertices, faces, (0.0, 4.5, 0.15), (6.0, 3.0, 0.3))
    for y in (3.1, 5.9):
        phase1.append_box(vertices, faces, (0.0, y, 0.62), (6.0, 0.18, 0.64))
    create_mesh_object(
        collection, root, "Lequn_Conservatory_Body", vertices, faces, materials["foundation"], bevel_width=0.025
    )

    vertices, faces = [], []
    for x in (-2.92, 0.0, 2.92):
        for y in (3.08, 5.92):
            phase1.append_box(vertices, faces, (x, y, 3.3), (0.16, 0.16, 6.3))
    for z in (2.2, 4.25, 6.3):
        for y in (3.08, 5.92):
            phase1.append_box(vertices, faces, (0.0, y, z), (6.0, 0.16, 0.16))
    for x in (-2.92, 2.92):
        for z in (2.2, 4.25, 6.3):
            phase1.append_box(vertices, faces, (x, 4.5, z), (0.16, 3.0, 0.16))
    roof_angle = atan(1.7 / 3.0)
    for y in (3.12, 4.5, 5.88):
        append_oriented_box(vertices, faces, (-1.48, y, 7.12), (3.42, 0.12, 0.12), (0.0, -roof_angle, 0.0))
        append_oriented_box(vertices, faces, (1.48, y, 7.12), (3.42, 0.12, 0.12), (0.0, roof_angle, 0.0))
    phase1.append_box(vertices, faces, (0.0, 4.5, 7.92), (0.14, 2.84, 0.14))
    create_mesh_object(
        collection, root, "Lequn_Conservatory_Frame", vertices, faces, materials["roof_blue"], bevel_width=0.018
    )

    vertices, faces = [], []
    for x in (-1.46, 1.46):
        for z in (1.18, 3.23, 5.27):
            phase1.append_box(vertices, faces, (x, 5.955, z), (2.68, 0.05, 1.72))
    for x in (-2.955, 2.955):
        for y in (3.82, 5.18):
            for z in (1.18, 3.23, 5.27):
                phase1.append_box(vertices, faces, (x, y, z), (0.05, 1.18, 1.72))
    append_oriented_box(vertices, faces, (-1.48, 4.5, 7.09), (3.38, 2.68, 0.045), (0.0, -roof_angle, 0.0))
    append_oriented_box(vertices, faces, (1.48, 4.5, 7.09), (3.38, 2.68, 0.045), (0.0, roof_angle, 0.0))
    create_mesh_object(collection, root, "Lequn_Conservatory_Glass", vertices, faces, materials["glass_cyan"])


def build_foundation_and_roof_rhythm(
    collection: bpy.types.Collection,
    root: bpy.types.Object,
    materials: dict[str, bpy.types.Material],
) -> None:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    for center, size in (
        ((0.0, -0.5, 0.34), (26.0, 7.0, 0.68)),
        ((-7.75, -4.9, 0.34), (10.5, 2.2, 0.68)),
        ((7.75, -4.9, 0.34), (10.5, 2.2, 0.68)),
    ):
        phase1.append_box(vertices, faces, center, size)
    create_mesh_object(
        collection, root, "Lequn_Foundation_Trim", vertices, faces, materials["foundation"], bevel_width=0.025
    )

    vertices, faces = [], []
    main_angle = atan(3.55 / 13.25)
    for x in (-10.5, -7.0, -3.5, 3.5, 7.0, 10.5):
        z = 15.0 - abs(x) * (3.55 / 13.25) - 0.025
        angle = -main_angle if x < 0.0 else main_angle
        append_oriented_box(vertices, faces, (x, -0.5, z), (0.11, 7.4, 0.045), (0.0, angle, 0.0))
    phase1.append_box(vertices, faces, (0.0, -0.5, 14.91), (0.12, 7.4, 0.12))
    wing_angle = atan(1.8 / 5.4)
    for center_x in (-7.75, 7.75):
        for offset in (-3.6, 0.0, 3.6):
            x = center_x + offset
            z = 9.45 - abs(offset) * (1.8 / 5.4) - 0.025
            angle = -wing_angle if offset < 0.0 else wing_angle if offset > 0.0 else 0.0
            append_oriented_box(vertices, faces, (x, -4.9, z), (0.1, 2.35, 0.045), (0.0, angle, 0.0))
        phase1.append_box(vertices, faces, (center_x, -4.9, 9.37), (0.12, 2.35, 0.12))
    create_mesh_object(collection, root, "Lequn_Roof_Rhythm", vertices, faces, materials["deep_blue"])


def append_icosphere(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    center: tuple[float, float, float],
    radius: float,
) -> None:
    mesh = bpy.data.meshes.new("Lequn_Temp_Icosphere")
    temp = bpy.data.objects.new("Lequn_Temp_Icosphere", mesh)
    bpy.context.scene.collection.objects.link(temp)
    bpy.context.view_layer.objects.active = temp
    temp.select_set(True)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=radius, location=center)
    generated = bpy.context.object
    start = len(vertices)
    vertices.extend(tuple(generated.matrix_world @ vertex.co) for vertex in generated.data.vertices)
    faces.extend(tuple(start + index for index in polygon.vertices) for polygon in generated.data.polygons)
    bpy.data.objects.remove(generated, do_unlink=True)
    bpy.data.objects.remove(temp, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def build_shrubs(
    collection: bpy.types.Collection,
    root: bpy.types.Object,
    material: bpy.types.Material,
) -> None:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    for mirror in (-1.0, 1.0):
        for x, y, z, radius in (
            (8.0, -5.52, 0.48, 0.56),
            (8.75, -5.55, 0.43, 0.51),
            (9.48, -5.50, 0.48, 0.56),
            (10.18, -5.54, 0.42, 0.49),
        ):
            append_icosphere(vertices, faces, (mirror * x, y, z), radius)
    create_mesh_object(collection, root, "Lequn_Scale_Shrubs", vertices, faces, material)


def configure_preview_rig() -> dict[str, bpy.types.Object]:
    old_rig = bpy.data.collections.get("Lequn_Building_Preview_Rig")
    if old_rig is not None:
        for obj in tuple(old_rig.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(old_rig)
    rig = bpy.data.collections.new("Lequn_Building_Preview_Rig")
    bpy.context.scene.collection.children.link(rig)

    cameras: dict[str, bpy.types.Object] = {}
    specs = {
        "front": ((0.0, -35.0, 8.0), (0.0, -0.5, 6.7), 21.0),
        "45deg": ((28.0, -31.0, 22.0), (0.0, -0.5, 6.2), 27.0),
        "left": ((-35.0, 0.0, 7.5), (0.0, 0.0, 7.5), 23.0),
        "rear_45deg": ((-28.0, 31.0, 22.0), (0.0, 0.4, 6.2), 27.0),
        "top": ((0.0, 0.0, 45.0), (0.0, 0.0, 0.0), 30.0),
    }
    for view, (location, target, ortho_scale) in specs.items():
        data = bpy.data.cameras.new(f"Lequn_Phase2_Camera_{view}_Data")
        data.type = "ORTHO"
        data.ortho_scale = ortho_scale
        camera = bpy.data.objects.new(f"Lequn_Phase2_Camera_{view}", data)
        rig.objects.link(camera)
        camera.location = location
        phase1.point_at(camera, target)
        cameras[view] = camera

    for name, location, energy, size in (
        ("Key", (-14.0, -18.0, 24.0), 1_650.0, 9.0),
        ("Fill", (17.0, -2.0, 16.0), 950.0, 8.0),
        ("Rear", (0.0, 17.0, 21.0), 1_200.0, 7.0),
    ):
        data = bpy.data.lights.new(f"Lequn_Phase2_{name}_Data", "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        light = bpy.data.objects.new(f"Lequn_Phase2_{name}", data)
        rig.objects.link(light)
        light.location = location
        phase1.point_at(light, (0.0, 0.0, 5.0))
    return cameras


def build_phase_two() -> dict[str, bpy.types.Object]:
    objects = phase1.build_phase_one()
    collection = bpy.data.collections["Lequn_Building_Asset"]
    root = bpy.data.objects["Lequn_Root"]
    for name in (
        "Lequn_Window_Placeholder",
        "Lequn_Door_Placeholder",
        "Lequn_Conservatory_Block",
        "Lequn_Shrub_Placeholder",
    ):
        remove_object(name)

    for material in tuple(bpy.data.materials):
        bpy.data.materials.remove(material, do_unlink=True)
    materials = {
        "wall_cream": make_material("Lequn_Wall_Cream", "#F3E6CF", 0.82),
        "warm_beige": make_material("Lequn_Warm_Beige", "#D7B987", 0.80),
        "foundation": make_material("Lequn_Foundation", "#B8AEA0", 0.84),
        "roof_blue": make_material("Lequn_Roof_Blue", "#2D79D6", 0.66),
        "deep_blue": make_material("Lequn_Roof_Deep_Blue", "#1F58A8", 0.70),
        "glass_cyan": make_material("Lequn_Glass_Cyan", "#67C8D8", 0.42),
        "ground_sage": make_material("Lequn_Ground_Sage", "#92AE7D", 0.90),
        "shrub_green": make_material("Lequn_Shrub_Green", "#4F8A5B", 0.88),
    }

    rebuild_entrance_with_door_aperture(bpy.data.objects["Lequn_Entrance_Block"])
    rebuild_main_body_with_side_door_apertures(bpy.data.objects["Lequn_MainBody"])
    rebuild_front_wing(bpy.data.objects["Lequn_LeftWing"], -1.0)
    rebuild_front_wing(bpy.data.objects["Lequn_RightWing"], 1.0)
    rebuild_roofs()
    for name in ("Lequn_MainBody", "Lequn_LeftWing", "Lequn_RightWing"):
        replace_material(bpy.data.objects[name], materials["wall_cream"], 0.05)
    replace_material(bpy.data.objects["Lequn_Entrance_Block"], materials["warm_beige"], 0.035, bevel_segments=1)
    for name in ("Lequn_Roof_Main", "Lequn_Roof_LeftWing", "Lequn_Roof_RightWing"):
        replace_material(bpy.data.objects[name], materials["roof_blue"], 0.04)
    replace_material(bpy.data.objects["Lequn_Ground_Base"], materials["ground_sage"], 0.04)

    build_foundation_and_roof_rhythm(collection, root, materials)
    build_windows(collection, root, materials)
    build_doors(collection, root, materials)
    build_side_door_awnings(collection, root, materials["roof_blue"])
    build_conservatory(collection, root, materials)
    build_shrubs(collection, root, materials["shrub_green"])

    root["lequn_phase"] = 2
    root["spatial_source"] = "create_lequn_building_phase1.py"
    root["front_direction"] = "-Y"
    root["floor_levels_m"] = (1.8, 5.1, 8.4)
    root["locked_bounds_m"] = (-13.0, -6.0, 0.0, 13.0, 6.0, 15.0)
    root["geometry_revision"] = "phase2_1_true_side_elevation"

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.look = "AgX - Medium High Contrast"
    world = scene.world or bpy.data.worlds.new("Lequn_Phase2_World")
    scene.world = world
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = linear_rgba("#B9D7E8")
    background.inputs["Strength"].default_value = 0.7
    cameras = configure_preview_rig()
    objects.update({f"camera_{key}": value for key, value in cameras.items()})
    bpy.context.view_layer.update()
    return objects


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_PATH.parent.mkdir(parents=True, exist_ok=True)
    objects = build_phase_two()
    scene = bpy.context.scene
    generated_at = datetime.now(timezone.utc).timestamp()
    scene["Lequn_Phase2_Preview_Generated_At"] = generated_at
    for view, filename in PREVIEWS.items():
        scene.camera = objects[f"camera_{view}"]
        scene.render.filepath = str(PREVIEW_DIR / filename)
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    print(
        "LEQUN_BUILDING_PHASE2_CREATED "
        f"blend={BLEND_PATH} previews={len(PREVIEWS)} "
        "bounds_m=26x12x15 floors=3 front=-Y conservatory=rear_centered"
    )


if __name__ == "__main__":
    main()
