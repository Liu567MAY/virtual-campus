"""Finalize the approved Phase 2 campus gate and export the Phase 3 WebGL asset."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import struct
import time

import bpy
from mathutils import Vector


SOURCE_ROOT = Path(__file__).resolve().parents[1]
PHASE2_PATH = SOURCE_ROOT / "blend" / "Campus_Gate_Phase2.blend"
PHASE3_PATH = SOURCE_ROOT / "blend" / "Campus_Gate_Phase3.blend"
GLB_PATH = SOURCE_ROOT / "exports" / "Campus_Gate_Module.glb"
PREVIEW_DIR = SOURCE_ROOT / "exports" / "style_benchmark"
PREVIEW_PATHS = {
    "front": PREVIEW_DIR / "campus_gate_phase3_front.png",
    "45deg": PREVIEW_DIR / "campus_gate_phase3_45deg.png",
}
PREVIEW_TIMESTAMP_KEY = "CampusGate_Phase3_Preview_Generated_At"
ASSET_SIGNATURE_KEY = "phase3_asset_scene_signature"
ASSET_SIGNATURE_VERSION_KEY = "phase3_asset_scene_signature_version"
ASSET_SIGNATURE_VERSION = 1
SCHOOL_NAME = "南京工业职业技术大学"
DIRECTION_LABELS = ("教学楼", "图书馆", "食堂")
FONT_CANDIDATES = (
    Path(r"C:\Windows\Fonts\STXINGKA.TTF"),
    Path(r"C:\Windows\Fonts\STKAITI.TTF"),
    Path(r"C:\Windows\Fonts\simkai.ttf"),
    Path(r"C:\Windows\Fonts\msyh.ttc"),
)

LOCKED_OBJECT_NAMES = (
    "Flower_Bed_Left",
    "Flower_Bed_Right",
    "Gate_Booth_Glass",
    "Gate_Folding_Barrier",
    "Gate_Logo_Placeholder",
    "Gate_Main_Frame",
    "Gate_Metal_Details",
    "Gate_Name_Board",
    "Gate_Pillar_Stone_Courses",
    "Gate_Roof",
    "Gate_Roof_Tile_Layers",
    "Gate_Root",
    "Gate_Security_Booth",
    "Gate_Sign_Frame",
    "Gate_Sign_Panel",
    "Gate_Wood_Sign_Details",
    "Left_Pillar",
    "Right_Pillar",
    "Sign_Post",
    "Top_Beam",
)


def srgb_channel(channel: int) -> float:
    value = channel / 255.0
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def hex_color(value: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    return tuple(srgb_channel(int(value[index : index + 2], 16)) for index in (1, 3, 5)) + (
        alpha,
    )


def material(
    name: str,
    value: str,
    roughness: float,
    *,
    alpha: float = 1.0,
    metallic: float = 0.0,
    transmission: float = 0.0,
) -> bpy.types.Material:
    item = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    item.use_nodes = True
    color = hex_color(value, alpha)
    item.diffuse_color = color
    principled = item.node_tree.nodes.get("Principled BSDF")
    if principled is None:
        raise RuntimeError(f"unable to configure Principled material: {name}")
    principled.inputs["Base Color"].default_value = color
    principled.inputs["Roughness"].default_value = roughness
    principled.inputs["Metallic"].default_value = metallic
    principled.inputs["Alpha"].default_value = alpha
    transmission_input = principled.inputs.get("Transmission Weight")
    if transmission_input is not None:
        transmission_input.default_value = transmission
    specular_input = principled.inputs.get("Specular IOR Level")
    if specular_input is not None:
        specular_input.default_value = 0.28 if alpha < 1.0 else 0.20
    if alpha < 1.0:
        item.surface_render_method = "DITHERED"
    return item


def create_final_materials() -> dict[str, bpy.types.Material]:
    materials = {
        "Gate_Warm_Cream": material("Gate_Warm_Cream", "#F1DBB8", 0.82),
        "Gate_Roof_Blue": material("Gate_Roof_Blue", "#5576AF", 0.68),
        "Gate_Glass_Cyan": material(
            "Gate_Glass_Cyan", "#A7D8F0", 0.36, alpha=0.52, transmission=0.08
        ),
        "Gate_School_Name_Blue": material("Gate_School_Name_Blue", "#315C9B", 0.72),
        "Gate_Text_Cream": material("Gate_Text_Cream", "#FFF1D1", 0.78),
        "Gate_Interior_Shadow": material("Gate_Interior_Shadow", "#26364B", 0.90),
        "Gate_Environment_Soil": material("Gate_Environment_Soil", "#C9955A", 0.90),
        "Gate_Brick": material("Gate_Brick", "#D79A72", 0.84),
        "Gate_Brick_Line": material("Gate_Brick_Line", "#F1D7BC", 0.88),
        "Gate_Road": material("Gate_Road", "#6E7785", 0.92),
        "Gate_Bush_Dark": material("Gate_Bush_Dark", "#4F8A35", 0.88),
        "Gate_Bush_Mid": material("Gate_Bush_Mid", "#75B84A", 0.86),
        "Gate_Bush_Light": material("Gate_Bush_Light", "#A4D66E", 0.86),
        "Gate_Flower_Pink": material("Gate_Flower_Pink", "#F29BB2", 0.80),
        "Gate_Flower_Yellow": material("Gate_Flower_Yellow", "#F7D76D", 0.78),
        "Gate_Lamp_Metal": material("Gate_Lamp_Metal", "#4A5870", 0.62, metallic=0.12),
        "Gate_Lamp_Glow": material("Gate_Lamp_Glow", "#FFE4A3", 0.42),
        "Gate_Bollard_Cream": material("Gate_Bollard_Cream", "#E8D3AD", 0.80),
    }
    glass = bpy.data.objects["Gate_Booth_Glass"]
    glass_slots = [slot.material for slot in glass.material_slots if slot.material is not None]
    if glass_slots != [materials["Gate_Glass_Cyan"]] or any(
        polygon.material_index != 0 for polygon in glass.data.polygons
    ):
        raise RuntimeError("every Phase 2 booth-glass polygon must use Gate_Glass_Cyan")
    return materials


def signature_round(value: float) -> float:
    return round(float(value), 6)


def modifier_signature(modifier: bpy.types.Modifier) -> list[object]:
    parameters: dict[str, object] = {}
    for prop in modifier.bl_rna.properties:
        if prop.identifier in {"rna_type", "name", "type"} or prop.is_readonly:
            continue
        if prop.type == "POINTER":
            value = getattr(modifier, prop.identifier)
            if value is None:
                parameters[prop.identifier] = None
            elif hasattr(value, "name"):
                parameters[prop.identifier] = value.name
            elif hasattr(value, "points"):
                parameters[prop.identifier] = [
                    [
                        [signature_round(component) for component in point.location],
                        getattr(point, "handle_type_1", None),
                        getattr(point, "handle_type_2", None),
                    ]
                    for point in value.points
                ]
            continue
        if prop.type not in {"BOOLEAN", "INT", "FLOAT", "STRING", "ENUM"}:
            continue
        value = getattr(modifier, prop.identifier)
        if getattr(prop, "is_array", False):
            parameters[prop.identifier] = [
                signature_round(item) if isinstance(item, float) else item for item in value
            ]
        elif isinstance(value, float):
            parameters[prop.identifier] = signature_round(value)
        elif isinstance(value, (bool, int, str)):
            parameters[prop.identifier] = value
    return [modifier.name, modifier.type, parameters]


def object_signature(obj: bpy.types.Object) -> dict[str, object]:
    item: dict[str, object] = {
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "location": [signature_round(value) for value in obj.location],
        "rotation": [signature_round(value) for value in obj.rotation_euler],
        "scale": [signature_round(value) for value in obj.scale],
        "matrix_world": [
            signature_round(value) for row in obj.matrix_world for value in row
        ],
        "modifiers": [modifier_signature(modifier) for modifier in obj.modifiers],
    }
    if obj.type == "MESH":
        mesh_payload = {
            "vertices": [
                [signature_round(component) for component in vertex.co]
                for vertex in obj.data.vertices
            ],
            "edges": [list(edge.vertices) for edge in obj.data.edges],
            "polygons": [list(polygon.vertices) for polygon in obj.data.polygons],
        }
        item["mesh"] = [
            len(obj.data.vertices),
            len(obj.data.edges),
            len(obj.data.polygons),
            hashlib.sha256(
                json.dumps(mesh_payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
            ).hexdigest(),
        ]
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
            item["evaluated_world_bounds"] = [
                signature_round(min(point[axis] for point in points)) for axis in range(3)
            ] + [
                signature_round(max(point[axis] for point in points)) for axis in range(3)
            ]
            evaluated_payload = {
                "vertices": [
                    [signature_round(component) for component in point] for point in points
                ],
                "edges": [list(edge.vertices) for edge in mesh.edges],
                "polygons": [list(polygon.vertices) for polygon in mesh.polygons],
            }
            item["evaluated_world_mesh_sha256"] = hashlib.sha256(
                json.dumps(
                    evaluated_payload, separators=(",", ":"), sort_keys=True
                ).encode("utf-8")
            ).hexdigest()
        finally:
            evaluated.to_mesh_clear()
    return item


def locked_gate_signature() -> dict[str, object]:
    missing = [name for name in LOCKED_OBJECT_NAMES if bpy.data.objects.get(name) is None]
    if missing:
        raise RuntimeError(f"Phase 2 locked objects are missing: {missing}")
    return {name: object_signature(bpy.data.objects[name]) for name in LOCKED_OBJECT_NAMES}


def signature_socket_value(value: object) -> object:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return signature_round(value)
    if isinstance(value, str):
        return value
    try:
        return [signature_round(component) for component in value]
    except TypeError:
        return str(value)


def asset_material_signature(item: bpy.types.Material) -> dict[str, object]:
    result: dict[str, object] = {
        "name": item.name,
        "diffuse_color": [signature_round(component) for component in item.diffuse_color],
        "surface_render_method": getattr(item, "surface_render_method", None),
        "use_nodes": bool(item.use_nodes),
    }
    if not item.use_nodes or item.node_tree is None:
        result["principled"] = None
        result["image_textures"] = []
        return result
    principled = item.node_tree.nodes.get("Principled BSDF")
    input_names = (
        "Base Color",
        "Metallic",
        "Roughness",
        "IOR",
        "Alpha",
        "Transmission Weight",
        "Emission Color",
        "Emission Strength",
    )
    result["principled"] = (
        {
            name: signature_socket_value(principled.inputs[name].default_value)
            for name in input_names
            if principled.inputs.get(name) is not None
        }
        if principled is not None
        else None
    )
    result["image_textures"] = sorted(
        [node.name, node.image.name if node.image is not None else None]
        for node in item.node_tree.nodes
        if node.type == "TEX_IMAGE"
    )
    return result


def asset_scene_signature(objects: list[bpy.types.Object]) -> str:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    object_payload: list[dict[str, object]] = []
    used_materials: dict[str, bpy.types.Material] = {}
    for obj in sorted(objects, key=lambda item: item.name):
        slot_names = [
            slot.material.name if slot.material is not None else None
            for slot in obj.material_slots
        ]
        for slot in obj.material_slots:
            if slot.material is not None:
                used_materials[slot.material.name] = slot.material
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            evaluated_mesh_payload = {
                "vertices": [
                    [signature_round(component) for component in evaluated.matrix_world @ vertex.co]
                    for vertex in mesh.vertices
                ],
                "triangles": [list(triangle.vertices) for triangle in mesh.loop_triangles],
            }
            object_payload.append(
                {
                    "name": obj.name,
                    "parent": obj.parent.name if obj.parent else None,
                    "location": [signature_round(value) for value in obj.location],
                    "rotation": [signature_round(value) for value in obj.rotation_euler],
                    "scale": [signature_round(value) for value in obj.scale],
                    "matrix_world": [
                        signature_round(value) for row in obj.matrix_world for value in row
                    ],
                    "evaluated_vertices": len(mesh.vertices),
                    "evaluated_polygons": len(mesh.polygons),
                    "evaluated_triangles": len(mesh.loop_triangles),
                    "evaluated_mesh_sha256": hashlib.sha256(
                        json.dumps(
                            evaluated_mesh_payload, separators=(",", ":"), sort_keys=True
                        ).encode("utf-8")
                    ).hexdigest(),
                    "material_slots": slot_names,
                    "face_material_indices": [
                        polygon.material_index for polygon in mesh.polygons
                    ],
                }
            )
        finally:
            evaluated.to_mesh_clear()
    payload = {
        "version": ASSET_SIGNATURE_VERSION,
        "objects": object_payload,
        "materials": [
            asset_material_signature(used_materials[name]) for name in sorted(used_materials)
        ],
    }
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode(
            "utf-8"
        )
    ).hexdigest()


def open_phase2_scene() -> None:
    if not PHASE2_PATH.is_file():
        raise RuntimeError(f"Phase 2 source is missing: {PHASE2_PATH}")
    bpy.ops.wm.open_mainfile(filepath=str(PHASE2_PATH))
    scene = bpy.context.scene
    if (
        scene.unit_settings.system != "METRIC"
        or scene.unit_settings.scale_length != 1.0
        or scene.unit_settings.length_unit != "METERS"
    ):
        raise RuntimeError("Phase 2 source must use metric metres at scale 1.0")
    asset = bpy.data.collections.get("CampusGate_Asset")
    if asset is None or {obj.name for obj in asset.all_objects} != set(LOCKED_OBJECT_NAMES):
        raise RuntimeError("Phase 2 CampusGate_Asset object set does not match the locked contract")


def append_box(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    indices: list[int],
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    material_index: int = 0,
) -> None:
    cx, cy, cz = center
    sx, sy, sz = size
    x0, x1 = cx - sx / 2.0, cx + sx / 2.0
    y0, y1 = cy - sy / 2.0, cy + sy / 2.0
    z0, z1 = cz - sz / 2.0, cz + sz / 2.0
    start = len(vertices)
    vertices.extend(
        (
            (x0, y0, z0),
            (x1, y0, z0),
            (x1, y1, z0),
            (x0, y1, z0),
            (x0, y0, z1),
            (x1, y0, z1),
            (x1, y1, z1),
            (x0, y1, z1),
        )
    )
    faces.extend(
        (
            (start, start + 3, start + 2, start + 1),
            (start + 4, start + 5, start + 6, start + 7),
            (start, start + 1, start + 5, start + 4),
            (start + 1, start + 2, start + 6, start + 5),
            (start + 2, start + 3, start + 7, start + 6),
            (start + 3, start, start + 4, start + 7),
        )
    )
    indices.extend([material_index] * 6)


def append_cylinder_z(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    indices: list[int],
    center: tuple[float, float, float],
    radius: float,
    height: float,
    material_index: int = 0,
    sides: int = 8,
) -> None:
    cx, cy, cz = center
    start = len(vertices)
    for z in (cz - height / 2.0, cz + height / 2.0):
        for side in range(sides):
            angle = math.tau * side / sides
            vertices.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle), z))
    faces.append(tuple(start + side for side in reversed(range(sides))))
    indices.append(material_index)
    faces.append(tuple(start + sides + side for side in range(sides)))
    indices.append(material_index)
    for side in range(sides):
        next_side = (side + 1) % sides
        faces.append(
            (start + side, start + next_side, start + sides + next_side, start + sides + side)
        )
        indices.append(material_index)


def append_octahedron(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    indices: list[int],
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    material_index: int,
) -> None:
    cx, cy, cz = center
    rx, ry, rz = radii
    start = len(vertices)
    vertices.extend(
        (
            (cx + rx, cy, cz),
            (cx - rx, cy, cz),
            (cx, cy + ry, cz),
            (cx, cy - ry, cz),
            (cx, cy, cz + rz),
            (cx, cy, cz - rz),
        )
    )
    faces.extend(
        (
            (start + 4, start, start + 2),
            (start + 4, start + 2, start + 1),
            (start + 4, start + 1, start + 3),
            (start + 4, start + 3, start),
            (start + 5, start + 2, start),
            (start + 5, start + 1, start + 2),
            (start + 5, start + 3, start + 1),
            (start + 5, start, start + 3),
        )
    )
    indices.extend([material_index] * 8)


def append_torus_y(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    indices: list[int],
    center: tuple[float, float, float],
    major_radius: float,
    minor_radius: float,
    material_index: int = 0,
    major_segments: int = 16,
    minor_segments: int = 4,
) -> None:
    cx, cy, cz = center
    start = len(vertices)
    for major in range(major_segments):
        major_angle = math.tau * major / major_segments
        for minor in range(minor_segments):
            minor_angle = math.tau * minor / minor_segments
            radius = major_radius + minor_radius * math.cos(minor_angle)
            vertices.append(
                (
                    cx + radius * math.cos(major_angle),
                    cy + minor_radius * math.sin(minor_angle),
                    cz + radius * math.sin(major_angle),
                )
            )
    for major in range(major_segments):
        next_major = (major + 1) % major_segments
        for minor in range(minor_segments):
            next_minor = (minor + 1) % minor_segments
            faces.append(
                (
                    start + major * minor_segments + minor,
                    start + next_major * minor_segments + minor,
                    start + next_major * minor_segments + next_minor,
                    start + major * minor_segments + next_minor,
                )
            )
            indices.append(material_index)


def append_extruded_xz_polygon(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    indices: list[int],
    points: tuple[tuple[float, float], ...],
    center_y: float,
    depth: float,
    material_index: int = 0,
) -> None:
    start = len(vertices)
    front_y, back_y = center_y - depth / 2.0, center_y + depth / 2.0
    vertices.extend((x, front_y, z) for x, z in points)
    vertices.extend((x, back_y, z) for x, z in points)
    count = len(points)
    faces.append(tuple(start + index for index in reversed(range(count))))
    indices.append(material_index)
    faces.append(tuple(start + count + index for index in range(count)))
    indices.append(material_index)
    for index in range(count):
        next_index = (index + 1) % count
        faces.append(
            (start + index, start + next_index, start + count + next_index, start + count + index)
        )
        indices.append(material_index)


def create_mesh_object(
    name: str,
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    materials: list[bpy.types.Material],
    indices: list[int],
    *,
    smooth: bool = False,
    bevel_width: float = 0.0,
    bevel_segments: int = 1,
) -> bpy.types.Object:
    asset = bpy.data.collections["CampusGate_Asset"]
    root = bpy.data.objects["Gate_Root"]
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    for item in materials:
        mesh.materials.append(item)
    mesh.update()
    if len(indices) != len(mesh.polygons):
        raise RuntimeError(f"material-index mismatch for {name}")
    for polygon, material_index in zip(mesh.polygons, indices):
        polygon.material_index = material_index
        polygon.use_smooth = smooth
    obj = bpy.data.objects.new(name, mesh)
    asset.objects.link(obj)
    obj.parent = root
    obj["asset_category"] = name
    if bevel_width > 0.0:
        bevel = obj.modifiers.new("Phase3_Soft_Bevel", "BEVEL")
        bevel.width = bevel_width
        bevel.segments = bevel_segments
        bevel.limit_method = "ANGLE"
        bevel.angle_limit = math.radians(45.0)
    return obj


def selected_only(obj: bpy.types.Object) -> None:
    for scene_obj in bpy.context.view_layer.objects:
        scene_obj.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def chosen_font_path() -> Path:
    for path in FONT_CANDIDATES:
        if path.is_file():
            return path
    raise RuntimeError(f"no required Chinese font is installed: {FONT_CANDIDATES}")


def create_text_mesh(
    name: str,
    text: str,
    center: tuple[float, float, float],
    max_width: float,
    max_height: float,
    material_item: bpy.types.Material,
) -> bpy.types.Object:
    font_path = chosen_font_path()
    font = bpy.data.fonts.load(str(font_path), check_existing=True)
    curve = bpy.data.curves.new(f"{name}_FontCurve", "FONT")
    curve.body = text
    curve.font = font
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = 1.0
    curve.space_line = 0.88
    curve.resolution_u = 1
    curve.fill_mode = "FRONT"
    curve.extrude = 0.0005
    curve.bevel_depth = 0.0
    curve.bevel_resolution = 0
    obj = bpy.data.objects.new(name, curve)
    bpy.data.collections["CampusGate_Asset"].objects.link(obj)
    obj.parent = bpy.data.objects["Gate_Root"]
    obj.location = center
    obj.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    selected_only(obj)
    bpy.ops.object.convert(target="MESH")
    bpy.context.view_layer.update()
    width, height = float(obj.dimensions.x), float(obj.dimensions.z)
    if width <= 0.0 or height <= 0.0:
        raise RuntimeError(f"font conversion produced empty text bounds: {name}")
    scale = min(max_width / width, max_height / height)
    obj.scale = (scale, scale, scale)
    selected_only(obj)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    decimate = obj.modifiers.new("Low_Resolution_Text", "DECIMATE")
    decimate.decimate_type = "COLLAPSE"
    decimate.ratio = 0.29
    decimate.use_collapse_triangulate = True
    selected_only(obj)
    bpy.ops.object.modifier_apply(modifier=decimate.name)
    obj.data.materials.append(material_item)
    obj["display_text"] = text
    obj["source_font"] = font_path.name
    obj["text_converted_to_mesh"] = True
    obj["asset_category"] = name
    return obj


def finish_gate_identity(materials: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    school_text = create_text_mesh(
        "Gate_School_Name_Text",
        SCHOOL_NAME,
        (-1.38, -0.292, 1.60),
        3.0,
        0.48,
        materials["Gate_School_Name_Blue"],
    )
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    indices: list[int] = []
    append_torus_y(vertices, faces, indices, (-3.35, -0.37, 1.60), 0.205, 0.035)
    logo_ring = create_mesh_object(
        "Gate_Logo_Ring", vertices, faces, [materials["Gate_Text_Cream"]], indices, smooth=True
    )

    vertices, faces, indices = [], [], []
    for z, direction in ((1.86, -1.0), (1.49, 1.0), (1.12, -1.0)):
        cx, half_width, half_height, tip = 2.55, 0.74, 0.145, 0.18
        if direction < 0:
            points = (
                (cx - half_width - tip, z),
                (cx - half_width, z - half_height),
                (cx + half_width, z - half_height),
                (cx + half_width, z + half_height),
                (cx - half_width, z + half_height),
            )
        else:
            points = (
                (cx - half_width, z - half_height),
                (cx + half_width, z - half_height),
                (cx + half_width + tip, z),
                (cx + half_width, z + half_height),
                (cx - half_width, z + half_height),
            )
        append_extruded_xz_polygon(vertices, faces, indices, points, -0.88, 0.09)
    boards = create_mesh_object(
        "Gate_Direction_Boards",
        vertices,
        faces,
        [bpy.data.materials["Gate_Warm_Wood"]],
        indices,
        bevel_width=0.025,
        bevel_segments=1,
    )
    direction_text = create_text_mesh(
        "Gate_Direction_Text",
        "\n".join(DIRECTION_LABELS),
        (2.55, -0.942, 1.49),
        1.05,
        1.03,
        materials["Gate_Text_Cream"],
    )
    direction_text["display_text"] = json.dumps(DIRECTION_LABELS, ensure_ascii=False)
    return [school_text, logo_ring, boards, direction_text]


def finish_booth(materials: dict[str, bpy.types.Material]) -> bpy.types.Object:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    indices: list[int] = []
    append_box(vertices, faces, indices, (3.64, -0.735, 1.25), (0.35, 0.025, 1.40))
    append_box(vertices, faces, indices, (4.35, -0.725, 1.46), (0.41, 0.025, 0.57))
    return create_mesh_object(
        "Gate_Booth_Interior_Shadow",
        vertices,
        faces,
        [materials["Gate_Interior_Shadow"]],
        indices,
    )


def append_lobed_shrub(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    indices: list[int],
    center: tuple[float, float, float],
    radius: float,
    height: float,
    phase: float,
) -> None:
    cx, cy, bottom_z = center
    sides = 10
    start = len(vertices)
    vertices.append((cx, cy, bottom_z))
    rings = ((0.78, 0.14), (1.02, 0.48), (0.70, 0.82))
    for ring_index, (ring_radius, height_factor) in enumerate(rings):
        for side in range(sides):
            angle = math.tau * side / sides
            lobe = 1.0 + 0.13 * math.sin(3.0 * angle + phase) + 0.05 * math.sin(
                5.0 * angle - phase
            )
            vertices.append(
                (
                    cx + radius * ring_radius * lobe * math.cos(angle),
                    cy + radius * ring_radius * (0.78 + 0.04 * ring_index) * lobe * math.sin(angle),
                    bottom_z + height * height_factor,
                )
            )
    top = len(vertices)
    vertices.append((cx + 0.04 * radius * math.sin(phase), cy, bottom_z + height))
    first_ring = start + 1
    for side in range(sides):
        next_side = (side + 1) % sides
        faces.append((start, first_ring + next_side, first_ring + side))
        indices.append(0)
    for ring in range(len(rings) - 1):
        lower = first_ring + ring * sides
        upper = lower + sides
        for side in range(sides):
            next_side = (side + 1) % sides
            faces.append((lower + side, lower + next_side, upper + next_side, upper + side))
            indices.append(1 if ring == 0 else 2)
    last_ring = first_ring + (len(rings) - 1) * sides
    for side in range(sides):
        next_side = (side + 1) % sides
        faces.append((top, last_ring + side, last_ring + next_side))
        indices.append(2)


def create_entrance_environment(
    materials: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    created: list[bpy.types.Object] = []

    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    indices: list[int] = []
    append_box(vertices, faces, indices, (0.0, -0.75, -0.14), (12.0, 6.5, 0.28))
    created.append(
        create_mesh_object(
            "Gate_Environment_Base",
            vertices,
            faces,
            [materials["Gate_Environment_Soil"]],
            indices,
            bevel_width=0.10,
            bevel_segments=2,
        )
    )

    vertices, faces, indices = [], [], []
    append_box(vertices, faces, indices, (-0.25, -1.30, 0.035), (9.80, 2.35, 0.07))
    created.append(
        create_mesh_object(
            "Gate_Brick_Pavement",
            vertices,
            faces,
            [materials["Gate_Brick"]],
            indices,
            bevel_width=0.025,
            bevel_segments=1,
        )
    )

    vertices, faces, indices = [], [], []
    for y in (-0.48, -0.88, -1.28, -1.68, -2.08):
        append_box(vertices, faces, indices, (-0.25, y, 0.076), (9.68, 0.018, 0.012))
    for row, y in enumerate((-0.68, -1.08, -1.48, -1.88, -2.28)):
        offset = 0.34 if row % 2 else 0.0
        for x in (-3.65 + offset, -1.85 + offset, -0.05 + offset, 1.75 + offset, 3.55 + offset):
            append_box(vertices, faces, indices, (x, y, 0.077), (0.018, 0.38, 0.014))
    created.append(
        create_mesh_object(
            "Gate_Brick_Lines", vertices, faces, [materials["Gate_Brick_Line"]], indices
        )
    )

    vertices, faces, indices = [], [], []
    append_box(vertices, faces, indices, (1.30, -3.22, 0.025), (3.20, 1.50, 0.05))
    created.append(
        create_mesh_object(
            "Gate_Entrance_Road",
            vertices,
            faces,
            [materials["Gate_Road"]],
            indices,
            bevel_width=0.04,
            bevel_segments=1,
        )
    )

    vertices, faces, indices = [], [], []
    shrub_specs = (
        (-3.55, -0.70, 0.40, 0.31, 0.46, 0.1),
        (-3.08, -0.71, 0.40, 0.30, 0.43, 0.8),
        (-2.60, -0.69, 0.40, 0.29, 0.44, 1.5),
        (-1.72, -0.70, 0.40, 0.30, 0.45, 2.1),
        (-1.25, -0.71, 0.40, 0.31, 0.46, 2.8),
        (-0.78, -0.69, 0.40, 0.28, 0.42, 3.4),
    )
    for cx, cy, bottom, radius, height, phase in shrub_specs:
        append_lobed_shrub(vertices, faces, indices, (cx, cy, bottom), radius, height, phase)
    bushes = create_mesh_object(
        "Gate_Environment_Bushes",
        vertices,
        faces,
        [materials["Gate_Bush_Dark"], materials["Gate_Bush_Mid"], materials["Gate_Bush_Light"]],
        indices,
        smooth=True,
    )
    bushes["shape_language"] = "organic_lobed"
    created.append(bushes)

    vertices, faces, indices = [], [], []
    for flower_index, (cx, cy, height, color_index) in enumerate(
        (
            (-3.45, -0.92, 0.34, 1),
            (-3.00, -0.91, 0.30, 2),
            (-2.55, -0.92, 0.33, 1),
            (-1.62, -0.92, 0.32, 2),
            (-1.18, -0.91, 0.35, 1),
            (-0.76, -0.92, 0.31, 2),
        )
    ):
        base_z = 0.42
        append_cylinder_z(
            vertices,
            faces,
            indices,
            (cx, cy, base_z + height / 2.0),
            0.018,
            height,
            0,
            6,
        )
        blossom_z = base_z + height
        append_octahedron(vertices, faces, indices, (cx, cy, blossom_z), (0.055, 0.04, 0.055), 3)
        for petal in range(5):
            angle = math.tau * petal / 5.0 + flower_index * 0.22
            append_octahedron(
                vertices,
                faces,
                indices,
                (cx + 0.10 * math.cos(angle), cy + 0.065 * math.sin(angle), blossom_z),
                (0.075, 0.045, 0.045),
                color_index,
            )
    flowers = create_mesh_object(
        "Gate_Environment_Flowers",
        vertices,
        faces,
        [
            materials["Gate_Bush_Dark"],
            materials["Gate_Flower_Pink"],
            materials["Gate_Text_Cream"],
            materials["Gate_Flower_Yellow"],
        ],
        indices,
        smooth=True,
    )
    flowers["shape_language"] = "organic_lobed"
    created.append(flowers)

    vertices, faces, indices = [], [], []
    for x in (-5.05, 5.05):
        append_cylinder_z(vertices, faces, indices, (x, -2.48, 0.13), 0.22, 0.26, 0, 8)
        append_cylinder_z(vertices, faces, indices, (x, -2.48, 1.30), 0.07, 2.20, 0, 8)
        append_box(vertices, faces, indices, (x, -2.48, 2.39), (0.48, 0.34, 0.12), 0)
        append_box(vertices, faces, indices, (x, -2.48, 2.20), (0.34, 0.26, 0.34), 1)
        append_extruded_xz_polygon(
            vertices,
            faces,
            indices,
            ((x - 0.28, 2.43), (x, 2.62), (x + 0.28, 2.43)),
            -2.48,
            0.36,
            0,
        )
    created.append(
        create_mesh_object(
            "Gate_Environment_Lamp_Posts",
            vertices,
            faces,
            [materials["Gate_Lamp_Metal"], materials["Gate_Lamp_Glow"]],
            indices,
            smooth=True,
        )
    )

    vertices, faces, indices = [], [], []
    for x in (-4.35, -2.75, 3.25, 4.85):
        append_cylinder_z(vertices, faces, indices, (x, -3.48, 0.30), 0.13, 0.60, 0, 8)
        append_octahedron(vertices, faces, indices, (x, -3.48, 0.64), (0.15, 0.15, 0.13), 1)
    created.append(
        create_mesh_object(
            "Gate_Environment_Bollards",
            vertices,
            faces,
            [materials["Gate_Bollard_Cream"], materials["Gate_Roof_Blue"]],
            indices,
            smooth=True,
        )
    )
    return created


def create_camera(
    collection: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    ortho_scale: float,
) -> bpy.types.Object:
    data = bpy.data.cameras.new(f"{name}_Data")
    data.type = "ORTHO"
    data.ortho_scale = ortho_scale
    camera = bpy.data.objects.new(name, data)
    collection.objects.link(camera)
    camera.location = location
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    return camera


def configure_presentation() -> None:
    scene = bpy.context.scene
    for obj in tuple(scene.objects):
        if obj.type in {"CAMERA", "LIGHT"}:
            bpy.data.objects.remove(obj, do_unlink=True)
    for collection in tuple(bpy.data.collections):
        if collection.name in {"CampusGate_Preview_Rig", "CampusGate_Presentation"}:
            bpy.data.collections.remove(collection)

    presentation = bpy.data.collections.new("CampusGate_Presentation")
    scene.collection.children.link(presentation)
    create_camera(
        presentation,
        "CampusGate_Phase3_Camera_Front",
        (0.0, -17.0, 4.4),
        (0.0, -0.85, 1.95),
        12.8,
    )
    create_camera(
        presentation,
        "CampusGate_Phase3_Camera_45deg",
        (11.5, -14.5, 8.2),
        (0.0, -0.65, 1.75),
        14.5,
    )

    sun_data = bpy.data.lights.new("CampusGate_Phase3_Key_Sun_Data", "SUN")
    sun_data.energy = 2.4
    sun_data.color = (1.0, 0.78, 0.54)
    sun_data.angle = math.radians(18.0)
    sun_data.use_shadow = True
    sun = bpy.data.objects.new("CampusGate_Phase3_Key_Sun", sun_data)
    presentation.objects.link(sun)
    sun.rotation_euler = (math.radians(28.0), math.radians(-22.0), math.radians(-32.0))

    area_data = bpy.data.lights.new("CampusGate_Phase3_Fill_Area_Data", "AREA")
    area_data.energy = 520.0
    area_data.color = (0.68, 0.82, 1.0)
    area_data.shape = "DISK"
    area_data.size = 7.0
    area_data.use_shadow = True
    area = bpy.data.objects.new("CampusGate_Phase3_Fill_Area", area_data)
    presentation.objects.link(area)
    area.location = (7.0, -5.0, 10.0)
    area.rotation_euler = (Vector((0.0, -0.8, 2.0)) - area.location).to_track_quat("-Z", "Y").to_euler()

    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 700
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    world = scene.world or bpy.data.worlds.new("CampusGate_Phase3_World")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background is not None:
        background.inputs["Color"].default_value = hex_color("#F6E4C5")
        background.inputs["Strength"].default_value = 0.48
    try:
        scene.view_settings.look = "AgX - Medium Low Contrast"
    except TypeError:
        pass


def render_previews() -> None:
    scene = bpy.context.scene
    scene[PREVIEW_TIMESTAMP_KEY] = time.time()
    for label, camera_name in (
        ("front", "CampusGate_Phase3_Camera_Front"),
        ("45deg", "CampusGate_Phase3_Camera_45deg"),
    ):
        scene.camera = bpy.data.objects[camera_name]
        scene.render.filepath = str(PREVIEW_PATHS[label])
        bpy.ops.render.render(write_still=True)
    scene.camera = bpy.data.objects["CampusGate_Phase3_Camera_Front"]
    scene.render.filepath = str(PREVIEW_PATHS["front"])


def evaluated_triangle_count(objects: list[bpy.types.Object]) -> int:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            total += len(mesh.loop_triangles)
        finally:
            evaluated.to_mesh_clear()
    return total


COMPONENT_FORMATS = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
TYPE_COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def read_glb(path: Path) -> tuple[dict[str, object], int, bytes]:
    payload = path.read_bytes()
    if len(payload) < 20:
        raise RuntimeError("exported GLB is empty or truncated")
    magic, version, declared_length = struct.unpack_from("<4sII", payload)
    if magic != b"glTF" or version != 2 or declared_length != len(payload):
        raise RuntimeError("exported GLB header is invalid")
    chunks: list[tuple[int, bytes]] = []
    offset = 12
    while offset < len(payload):
        if offset + 8 > len(payload):
            raise RuntimeError("exported GLB chunk header is truncated")
        chunk_length, chunk_type = struct.unpack_from("<II", payload, offset)
        offset += 8
        chunk_end = offset + chunk_length
        if chunk_length % 4 or chunk_end > len(payload):
            raise RuntimeError("exported GLB chunk is unaligned or truncated")
        chunks.append((chunk_type, payload[offset:chunk_end]))
        offset = chunk_end
    if len(chunks) != 2 or chunks[0][0] != 0x4E4F534A or chunks[1][0] != 0x004E4942:
        raise RuntimeError("exported GLB must contain JSON and BIN chunks")
    document = json.loads(chunks[0][1].rstrip(b" \x00").decode("utf-8"))
    binary = chunks[1][1]
    buffers = document.get("buffers")
    if not isinstance(buffers, list) or len(buffers) != 1:
        raise RuntimeError("exported GLB must declare one embedded buffer")
    declared_length = buffers[0].get("byteLength") if isinstance(buffers[0], dict) else None
    if (
        not isinstance(declared_length, int)
        or declared_length <= 0
        or declared_length > len(binary)
        or len(binary) - declared_length > 3
    ):
        raise RuntimeError("exported GLB BIN chunk length is invalid")
    views = document.get("bufferViews")
    accessors = document.get("accessors")
    if not isinstance(views, list) or not isinstance(accessors, list):
        raise RuntimeError("exported GLB is missing bufferViews/accessors")
    for index, view in enumerate(views):
        view_offset = view.get("byteOffset", 0) if isinstance(view, dict) else None
        view_length = view.get("byteLength") if isinstance(view, dict) else None
        stride = view.get("byteStride") if isinstance(view, dict) else None
        if (
            not isinstance(view, dict)
            or view.get("buffer") != 0
            or not isinstance(view_offset, int)
            or not isinstance(view_length, int)
            or view_offset < 0
            or view_length <= 0
            or view_offset + view_length > declared_length
            or (
                stride is not None
                and (not isinstance(stride, int) or stride < 4 or stride > 252 or stride % 4)
            )
        ):
            raise RuntimeError(f"exported GLB bufferView {index} is invalid")
    for index, accessor in enumerate(accessors):
        if not isinstance(accessor, dict) or "sparse" in accessor:
            raise RuntimeError(f"exported GLB accessor {index} is invalid")
        view_index = accessor.get("bufferView")
        count = accessor.get("count")
        component_type = accessor.get("componentType")
        accessor_type = accessor.get("type")
        accessor_offset = accessor.get("byteOffset", 0)
        if (
            not isinstance(view_index, int)
            or not 0 <= view_index < len(views)
            or not isinstance(count, int)
            or count <= 0
            or component_type not in COMPONENT_FORMATS
            or accessor_type not in TYPE_COMPONENTS
            or not isinstance(accessor_offset, int)
            or accessor_offset < 0
        ):
            raise RuntimeError(f"exported GLB accessor {index} metadata is invalid")
        view = views[view_index]
        component_size = struct.calcsize("<" + COMPONENT_FORMATS[component_type])
        element_size = component_size * TYPE_COMPONENTS[accessor_type]
        stride = view.get("byteStride", element_size)
        if stride < element_size or accessor_offset + (count - 1) * stride + element_size > view["byteLength"]:
            raise RuntimeError(f"exported GLB accessor {index} exceeds its bufferView")
    return document, len(payload), binary


def accessor_values(
    document: dict[str, object], binary: bytes, accessor_index: int
) -> list[int | float | tuple[int | float, ...]]:
    accessors = document["accessors"]
    views = document["bufferViews"]
    if not isinstance(accessor_index, int) or not 0 <= accessor_index < len(accessors):
        raise RuntimeError(f"invalid exported GLB accessor reference: {accessor_index}")
    accessor = accessors[accessor_index]
    view = views[accessor["bufferView"]]
    component_format = COMPONENT_FORMATS[accessor["componentType"]]
    component_count = TYPE_COMPONENTS[accessor["type"]]
    element_format = "<" + component_format * component_count
    element_size = struct.calcsize(element_format)
    stride = view.get("byteStride", element_size)
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    values: list[int | float | tuple[int | float, ...]] = []
    for item_index in range(accessor["count"]):
        item = struct.unpack_from(element_format, binary, start + item_index * stride)
        values.append(item[0] if component_count == 1 else item)
    return values


def glb_triangle_count(document: dict[str, object], binary: bytes) -> int:
    accessors = document["accessors"]
    total = 0
    for mesh in document["meshes"]:
        for primitive in mesh["primitives"]:
            if primitive.get("mode", 4) != 4 or "indices" not in primitive:
                raise RuntimeError("GLB export must use indexed triangle primitives")
            index_accessor = accessors[primitive["indices"]]
            if index_accessor.get("type") != "SCALAR" or index_accessor.get("componentType") not in {
                5121,
                5123,
                5125,
            }:
                raise RuntimeError("GLB export index accessor is invalid")
            indices = accessor_values(document, binary, primitive["indices"])
            if len(indices) % 3:
                raise RuntimeError("GLB export triangle indices are incomplete")
            attributes = primitive.get("attributes")
            if not isinstance(attributes, dict):
                raise RuntimeError("GLB export primitive is missing vertex attributes")
            position_index = attributes.get("POSITION")
            if not isinstance(position_index, int) or not 0 <= position_index < len(accessors):
                raise RuntimeError("GLB export primitive is missing POSITION data")
            if min(indices) < 0 or max(indices) >= accessors[position_index]["count"]:
                raise RuntimeError("GLB export index payload exceeds POSITION data")
            normal_index = attributes.get("NORMAL")
            if not isinstance(normal_index, int) or not 0 <= normal_index < len(accessors):
                raise RuntimeError("GLB export primitive is missing NORMAL data")
            normal_accessor = accessors[normal_index]
            if (
                normal_accessor.get("type") != "VEC3"
                or normal_accessor.get("componentType") != 5126
                or normal_accessor.get("count") != accessors[position_index]["count"]
            ):
                raise RuntimeError("GLB export primitive NORMAL data is invalid")
            total += len(indices) // 3
    return total


def export_asset_glb() -> dict[str, object]:
    asset = bpy.data.collections["CampusGate_Asset"]
    root = bpy.data.objects["Gate_Root"]
    meshes = sorted((obj for obj in asset.all_objects if obj.type == "MESH"), key=lambda obj: obj.name)
    for obj in bpy.context.view_layer.objects:
        obj.select_set(False)
    root.select_set(True)
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = root
    if GLB_PATH.exists():
        GLB_PATH.unlink()
    result = bpy.ops.export_scene.gltf(
        filepath=str(GLB_PATH),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_normals=True,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_extras=True,
    )
    if result != {"FINISHED"} or not GLB_PATH.is_file() or GLB_PATH.stat().st_size == 0:
        raise RuntimeError(f"GLB export failed: {result}")
    document, byte_count, binary = read_glb(GLB_PATH)
    nodes = document.get("nodes", [])
    node_names = {node.get("name") for node in nodes}
    expected_node_names = {obj.name for obj in meshes} | {root.name}
    mesh_nodes = [node for node in nodes if "mesh" in node]
    if node_names != expected_node_names or {node.get("name") for node in mesh_nodes} != {
        obj.name for obj in meshes
    }:
        raise RuntimeError("GLB export mesh-node set differs from selected CampusGate_Asset meshes")
    referenced_meshes = {node.get("mesh") for node in mesh_nodes}
    if referenced_meshes != set(range(len(document.get("meshes", [])))):
        raise RuntimeError("GLB export contains missing, invalid, or unreferenced meshes")
    school_node = next(node for node in document["nodes"] if node.get("name") == "Gate_School_Name_Text")
    if school_node.get("extras", {}).get("display_text") != SCHOOL_NAME:
        raise RuntimeError("GLB export lost exact UTF-8 school-name extras")
    root_node = next(node for node in document["nodes"] if node.get("name") == root.name)
    root_extras = root_node.get("extras", {})
    if (
        root_extras.get(ASSET_SIGNATURE_KEY) != root.get(ASSET_SIGNATURE_KEY)
        or root_extras.get(ASSET_SIGNATURE_VERSION_KEY) != ASSET_SIGNATURE_VERSION
    ):
        raise RuntimeError("GLB export lost the deterministic Phase 3 asset-scene signature")
    materials_by_name = {
        item.get("name"): index
        for index, item in enumerate(document.get("materials", []))
        if isinstance(item, dict) and item.get("name")
    }
    glass_material_index = materials_by_name.get("Gate_Glass_Cyan")
    glass_node = next(node for node in nodes if node.get("name") == "Gate_Booth_Glass")
    glass_primitives = document["meshes"][glass_node["mesh"]].get("primitives", [])
    if glass_material_index is None or not glass_primitives or any(
        primitive.get("material") != glass_material_index for primitive in glass_primitives
    ):
        raise RuntimeError("GLB export lost Gate_Glass_Cyan from booth-glass primitives")
    return {
        "bytes": byte_count,
        "nodes": len(document.get("nodes", [])),
        "meshes": len(document.get("meshes", [])),
        "materials": len(document.get("materials", [])),
        "triangles": glb_triangle_count(document, binary),
    }


def cleanup_unused_data() -> None:
    for curve in tuple(bpy.data.curves):
        if curve.users == 0:
            bpy.data.curves.remove(curve)
    for font in tuple(bpy.data.fonts):
        if font.users == 0:
            bpy.data.fonts.remove(font)
    for mesh in tuple(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    for item in tuple(bpy.data.materials):
        if item.users == 0:
            bpy.data.materials.remove(item)


def main() -> None:
    for path in (PHASE3_PATH, GLB_PATH, *PREVIEW_PATHS.values()):
        path.parent.mkdir(parents=True, exist_ok=True)
    open_phase2_scene()
    locked_before = locked_gate_signature()
    materials = create_final_materials()
    identity = finish_gate_identity(materials)
    booth_shadow = finish_booth(materials)
    environment = create_entrance_environment(materials)
    configure_presentation()
    cleanup_unused_data()
    bpy.context.view_layer.update()

    locked_after = locked_gate_signature()
    if locked_after != locked_before:
        changed = [
            name for name in LOCKED_OBJECT_NAMES if locked_after[name] != locked_before[name]
        ]
        raise RuntimeError(f"locked Phase 2 object signatures changed: {changed}")

    asset = bpy.data.collections["CampusGate_Asset"]
    asset_meshes = sorted((obj for obj in asset.all_objects if obj.type == "MESH"), key=lambda obj: obj.name)
    triangle_count = evaluated_triangle_count(asset_meshes)
    triangle_breakdown = {obj.name: evaluated_triangle_count([obj]) for obj in asset_meshes}
    print("PHASE3_TRIANGLE_BREAKDOWN " + json.dumps(triangle_breakdown, sort_keys=True))
    if not 10_000 <= triangle_count <= 18_000:
        raise RuntimeError(
            f"Phase 3 evaluated triangle target is 10000-18000, got {triangle_count}"
        )

    root = bpy.data.objects["Gate_Root"]
    scene_signature = asset_scene_signature(asset_meshes)
    root[ASSET_SIGNATURE_KEY] = scene_signature
    root[ASSET_SIGNATURE_VERSION_KEY] = ASSET_SIGNATURE_VERSION
    render_previews()
    bpy.ops.wm.save_as_mainfile(filepath=str(PHASE3_PATH))
    glb = export_asset_glb()
    if glb["triangles"] != triangle_count or not 10_000 <= glb["triangles"] <= 18_000:
        raise RuntimeError(
            f"GLB triangle count mismatch/out of target: evaluated={triangle_count}, glb={glb['triangles']}"
        )
    print(
        "CAMPUS_GATE_PHASE3_FINALIZED "
        + json.dumps(
            {
                "blend": str(PHASE3_PATH),
                "identity_objects": [obj.name for obj in identity],
                "booth_shadow": booth_shadow.name,
                "environment_objects": [obj.name for obj in environment],
                "locked_signature_equal": True,
                "asset_scene_signature": scene_signature,
                "evaluated_triangles": triangle_count,
                "glb": glb,
                "previews": {label: str(path) for label, path in PREVIEW_PATHS.items()},
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
