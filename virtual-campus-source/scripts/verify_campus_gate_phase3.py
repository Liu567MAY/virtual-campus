"""Read-only validation for the final stylized campus-gate Phase 3 asset."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import struct

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


SOURCE_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_BLEND_PATH = SOURCE_ROOT / "blend" / "Campus_Gate_Phase3.blend"
GLB_PATH = SOURCE_ROOT / "exports" / "Campus_Gate_Module.glb"
PREVIEW_PATHS = {
    "front": SOURCE_ROOT / "exports" / "style_benchmark" / "campus_gate_phase3_front.png",
    "45deg": SOURCE_ROOT / "exports" / "style_benchmark" / "campus_gate_phase3_45deg.png",
}
PREVIEW_TIMESTAMP_KEY = "CampusGate_Phase3_Preview_Generated_At"
MIN_PREVIEW_BYTES = 10_000
ASSET_SIGNATURE_KEY = "phase3_asset_scene_signature"
ASSET_SIGNATURE_VERSION_KEY = "phase3_asset_scene_signature_version"
ASSET_SIGNATURE_VERSION = 1
SCHOOL_NAME = "南京工业职业技术大学"
DIRECTION_LABELS = ("教学楼", "图书馆", "食堂")
ALLOWED_FONT_NAMES = ("STXINGKA.TTF", "STKAITI.TTF", "simkai.ttf", "msyh.ttc")

LOCKED_DIGESTS = {
    "Flower_Bed_Left": "4a89a82245cbd7fd8ca96073819ab77f88032c5bcf009fc30f57b3c23cffff08",
    "Flower_Bed_Right": "ecb2e7c373b8ff171c2922c931bd1683941456c0a88760ed2dd915e6c2c85b69",
    "Gate_Booth_Glass": "bd0a5923606ee5d21b8cc23b15d47edd980bbabb29d43b45d16092fb71992bd8",
    "Gate_Folding_Barrier": "22a435128ed5f6502a50eb59dde9499fa40dd968d0a45df02b8171c9103c84ee",
    "Gate_Logo_Placeholder": "8f2006a5becb274392179b6a1f6915539c387edc20351da0cca8bd5a812a3762",
    "Gate_Main_Frame": "b8a24a62ed9f65ea566e4439ac1e90cb118308c1cae97dfad14f308a30fe73bb",
    "Gate_Metal_Details": "798532b9c481bea74a06d737ccb8f5de52da1c8ea2945b794e2e7fa777a50efe",
    "Gate_Name_Board": "cc22d501e97e7cc21517a7b5e9ce44032a5ab14914e6b866d89b215d0f4cb95e",
    "Gate_Pillar_Stone_Courses": "f6b8bd7a5c509a1d2b5fbdcdefa11a9261051356fe6bb4bdb4a76b1e270c6fbc",
    "Gate_Roof": "cca8c1f8d7af857001261b1880eb24909801ea95786f11f480849efd066ce1e5",
    "Gate_Roof_Tile_Layers": "49a6139c38679613d3e2e0a9aa59f4593946e2af0ebbc1344e2302c16aaaa521",
    "Gate_Root": "b33a98af38253bafd390a6f6e0294233762c470fe1560284395887fc0fe70c38",
    "Gate_Security_Booth": "ca92623907362088f9e6b65571e1d7fedadfe52f3c75236472294026b661fb0f",
    "Gate_Sign_Frame": "4c6c476710bc60d28fb8b7627839ff5eea176ebc42ee564a896a7fd3373f9b7d",
    "Gate_Sign_Panel": "1a3cc11bb0e1f7e03164338184e23c8b58fb3cb65445bbfcda8948ca12757baf",
    "Gate_Wood_Sign_Details": "85a5b3147a4f2c5d6d10ddf32bfcc4b4a07e9e68832c6397087b7ba5fc671d3e",
    "Left_Pillar": "d4d91d170b94fce445fc3f565064af9b253a1ce483b7b92d5a7cfdb86cee01ba",
    "Right_Pillar": "587715567dec08b1825e38e53605975cf869aa41fe68c3828bae1c990e6b2a61",
    "Sign_Post": "71eaafdd74afb9231e3ce048356b262f6f0f5b5708370f9c4148c469d912dcb0",
    "Top_Beam": "9b908257a24c26160d621a96f729e420295d4826f9cec00a418a4b991522b71a",
}

PHASE3_OBJECTS = {
    "Gate_School_Name_Text",
    "Gate_Logo_Ring",
    "Gate_Booth_Interior_Shadow",
    "Gate_Direction_Boards",
    "Gate_Direction_Text",
    "Gate_Environment_Base",
    "Gate_Brick_Pavement",
    "Gate_Brick_Lines",
    "Gate_Entrance_Road",
    "Gate_Environment_Bushes",
    "Gate_Environment_Flowers",
    "Gate_Environment_Lamp_Posts",
    "Gate_Environment_Bollards",
}

EXPECTED_X_RANGES = {
    "Left_Pillar": [-5.0, -4.0],
    "Gate_Name_Board": [-4.0, 0.6],
    "Gate_Folding_Barrier": [0.6, 2.0],
    "Right_Pillar": [2.0, 3.0],
    "Gate_Security_Booth": [3.0, 5.0],
}

MATERIAL_SPECS = {
    "Gate_Warm_Cream": ("#F1DBB8", (0.75, 0.85)),
    "Gate_Roof_Blue": ("#5576AF", (0.60, 0.75)),
    "Gate_Glass_Cyan": ("#A7D8F0", (0.25, 0.50)),
    "Gate_School_Name_Blue": ("#315C9B", (0.65, 0.80)),
}

EXPECTED_MATERIAL_BINDINGS = {
    "Flower_Bed_Left": ("Gate_Warm_Beige",),
    "Flower_Bed_Right": ("Gate_Warm_Beige",),
    "Gate_Booth_Glass": ("Gate_Glass_Cyan",),
    "Gate_Folding_Barrier": ("Gate_Roof_Blue",),
    "Gate_Logo_Placeholder": ("Gate_Roof_Highlight",),
    "Gate_Metal_Details": ("Gate_Roof_Highlight",),
    "Gate_Name_Board": ("Gate_Warm_Cream",),
    "Gate_Pillar_Stone_Courses": ("Gate_Warm_Beige",),
    "Gate_Roof": ("Gate_Roof_Blue",),
    "Gate_Roof_Tile_Layers": ("Gate_Roof_Highlight",),
    "Gate_Security_Booth": ("Gate_Warm_Cream",),
    "Gate_Sign_Frame": ("Gate_Warm_Beige",),
    "Gate_Sign_Panel": ("Gate_Warm_Cream",),
    "Gate_Wood_Sign_Details": ("Gate_Warm_Wood",),
    "Left_Pillar": ("Gate_Warm_Cream",),
    "Right_Pillar": ("Gate_Warm_Cream",),
    "Sign_Post": ("Gate_Warm_Wood",),
    "Top_Beam": ("Gate_Warm_Beige",),
    "Gate_School_Name_Text": ("Gate_School_Name_Blue",),
    "Gate_Logo_Ring": ("Gate_Text_Cream",),
    "Gate_Booth_Interior_Shadow": ("Gate_Interior_Shadow",),
    "Gate_Direction_Boards": ("Gate_Warm_Wood",),
    "Gate_Direction_Text": ("Gate_Text_Cream",),
    "Gate_Environment_Base": ("Gate_Environment_Soil",),
    "Gate_Brick_Pavement": ("Gate_Brick",),
    "Gate_Brick_Lines": ("Gate_Brick_Line",),
    "Gate_Entrance_Road": ("Gate_Road",),
    "Gate_Environment_Bushes": (
        "Gate_Bush_Dark",
        "Gate_Bush_Mid",
        "Gate_Bush_Light",
    ),
    "Gate_Environment_Flowers": (
        "Gate_Bush_Dark",
        "Gate_Flower_Pink",
        "Gate_Text_Cream",
        "Gate_Flower_Yellow",
    ),
    "Gate_Environment_Lamp_Posts": ("Gate_Lamp_Metal", "Gate_Lamp_Glow"),
    "Gate_Environment_Bollards": ("Gate_Bollard_Cream", "Gate_Roof_Blue"),
}

WORLD_COLOR = "#F6E4C5"
WORLD_STRENGTH = 0.48
SUN_COLOR = (1.0, 0.78, 0.54)
SUN_ENERGY = 2.4
SUN_ANGLE = math.radians(18.0)
AREA_COLOR = (0.68, 0.82, 1.0)
AREA_ENERGY = 520.0
AREA_SIZE = 7.0

PRESENTATION_OBJECTS = {
    "CampusGate_Phase3_Camera_Front",
    "CampusGate_Phase3_Camera_45deg",
    "CampusGate_Phase3_Key_Sun",
    "CampusGate_Phase3_Fill_Area",
}


def fail(message: str) -> None:
    raise RuntimeError(message)


def rounded(values: list[float] | tuple[float, ...]) -> list[float]:
    return [round(float(value), 3) for value in values]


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


def locked_signature(obj: bpy.types.Object) -> dict[str, object]:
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
        payload = {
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
                json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
            ).hexdigest(),
        ]
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(depsgraph)
        evaluated_mesh = evaluated.to_mesh()
        try:
            points = [evaluated.matrix_world @ vertex.co for vertex in evaluated_mesh.vertices]
            item["evaluated_world_bounds"] = [
                signature_round(min(point[axis] for point in points)) for axis in range(3)
            ] + [
                signature_round(max(point[axis] for point in points)) for axis in range(3)
            ]
            evaluated_payload = {
                "vertices": [
                    [signature_round(component) for component in point] for point in points
                ],
                "edges": [list(edge.vertices) for edge in evaluated_mesh.edges],
                "polygons": [list(polygon.vertices) for polygon in evaluated_mesh.polygons],
            }
            item["evaluated_world_mesh_sha256"] = hashlib.sha256(
                json.dumps(
                    evaluated_payload, separators=(",", ":"), sort_keys=True
                ).encode("utf-8")
            ).hexdigest()
        finally:
            evaluated.to_mesh_clear()
    return item


def signature_digest(obj: bpy.types.Object) -> str:
    return hashlib.sha256(
        json.dumps(locked_signature(obj), separators=(",", ":"), sort_keys=True).encode("utf-8")
    ).hexdigest()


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


def srgb_channel(channel: int) -> float:
    value = channel / 255.0
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def linear_rgb(value: str) -> tuple[float, float, float]:
    return tuple(srgb_channel(int(value[index : index + 2], 16)) for index in (1, 3, 5))


def evaluated_world_points(
    obj: bpy.types.Object, depsgraph: bpy.types.Depsgraph
) -> list[Vector]:
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        return [evaluated.matrix_world @ vertex.co.copy() for vertex in mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


def bounds_for(points: list[Vector]) -> list[float]:
    if not points:
        fail("cannot measure empty mesh geometry")
    return [min(point[axis] for point in points) for axis in range(3)] + [
        max(point[axis] for point in points) for axis in range(3)
    ]


def dimensions_for(bounds: list[float]) -> list[float]:
    return [bounds[axis + 3] - bounds[axis] for axis in range(3)]


def component_count(obj: bpy.types.Object, depsgraph: bpy.types.Depsgraph) -> int:
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        neighbours = [set() for _ in mesh.vertices]
        for edge in mesh.edges:
            first, second = edge.vertices
            neighbours[first].add(second)
            neighbours[second].add(first)
        unseen = set(range(len(mesh.vertices)))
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


def component_world_bounds(
    obj: bpy.types.Object, depsgraph: bpy.types.Depsgraph
) -> list[list[float]]:
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        neighbours = [set() for _ in mesh.vertices]
        for edge in mesh.edges:
            first, second = edge.vertices
            neighbours[first].add(second)
            neighbours[second].add(first)
        unseen = set(range(len(mesh.vertices)))
        components: list[list[float]] = []
        while unseen:
            seed = unseen.pop()
            indices = {seed}
            pending = [seed]
            while pending:
                connected = neighbours[pending.pop()] & unseen
                unseen.difference_update(connected)
                indices.update(connected)
                pending.extend(connected)
            points = [evaluated.matrix_world @ mesh.vertices[index].co for index in indices]
            components.append(bounds_for(points))
        return components
    finally:
        evaluated.to_mesh_clear()


def x_cluster_count(obj: bpy.types.Object, depsgraph: bpy.types.Depsgraph, gap: float) -> int:
    x_values = sorted(point.x for point in evaluated_world_points(obj, depsgraph))
    if not x_values:
        return 0
    return 1 + sum(second - first > gap for first, second in zip(x_values, x_values[1:]))


def evaluated_triangle_count(
    objects: list[bpy.types.Object], depsgraph: bpy.types.Depsgraph
) -> int:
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


def read_png_dimensions(path: Path) -> tuple[int, int]:
    payload = path.read_bytes()[:24]
    if len(payload) != 24 or payload[:8] != b"\x89PNG\r\n\x1a\n" or payload[12:16] != b"IHDR":
        fail(f"invalid PNG preview: {path}")
    return struct.unpack(">II", payload[16:24])


COMPONENT_FORMATS = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
TYPE_COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def read_glb(path: Path) -> tuple[dict[str, object], int, bytes]:
    payload = path.read_bytes()
    if len(payload) < 20:
        fail(f"GLB is empty or truncated: {path}")
    magic, version, declared_length = struct.unpack_from("<4sII", payload)
    if magic != b"glTF" or version != 2 or declared_length != len(payload):
        fail(
            f"invalid GLB header: magic={magic!r}, version={version}, "
            f"declared={declared_length}, actual={len(payload)}"
        )
    chunks: list[tuple[int, bytes]] = []
    offset = 12
    while offset < len(payload):
        if offset + 8 > len(payload):
            fail("GLB chunk header is truncated")
        chunk_length, chunk_type = struct.unpack_from("<II", payload, offset)
        offset += 8
        chunk_end = offset + chunk_length
        if chunk_length % 4 or chunk_end > len(payload):
            fail("GLB chunk length is unaligned or truncated")
        chunks.append((chunk_type, payload[offset:chunk_end]))
        offset = chunk_end
    if len(chunks) != 2 or chunks[0][0] != 0x4E4F534A or chunks[1][0] != 0x004E4942:
        fail("GLB must contain exactly one JSON chunk followed by one BIN chunk")
    try:
        document = json.loads(chunks[0][1].rstrip(b" \x00").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"malformed GLB JSON: {error}")
    if not isinstance(document, dict):
        fail("GLB JSON root must be an object")
    binary = chunks[1][1]
    buffers = document.get("buffers")
    if not isinstance(buffers, list) or len(buffers) != 1:
        fail("GLB must declare exactly one embedded buffer")
    declared_buffer_length = buffers[0].get("byteLength") if isinstance(buffers[0], dict) else None
    if (
        not isinstance(declared_buffer_length, int)
        or declared_buffer_length <= 0
        or declared_buffer_length > len(binary)
        or len(binary) - declared_buffer_length > 3
    ):
        fail("GLB BIN chunk does not match buffers[0].byteLength")

    buffer_views = document.get("bufferViews")
    accessors = document.get("accessors")
    if not isinstance(buffer_views, list) or not isinstance(accessors, list):
        fail("GLB must contain bufferViews and accessors")
    for index, view in enumerate(buffer_views):
        if not isinstance(view, dict) or view.get("buffer") != 0:
            fail(f"GLB bufferView {index} must reference embedded buffer 0")
        view_offset = view.get("byteOffset", 0)
        view_length = view.get("byteLength")
        stride = view.get("byteStride")
        if (
            not isinstance(view_offset, int)
            or not isinstance(view_length, int)
            or view_offset < 0
            or view_length <= 0
            or view_offset + view_length > declared_buffer_length
            or (
                stride is not None
                and (not isinstance(stride, int) or stride < 4 or stride > 252 or stride % 4)
            )
        ):
            fail(f"GLB bufferView {index} is outside the BIN chunk")
    for index, accessor in enumerate(accessors):
        if not isinstance(accessor, dict) or "sparse" in accessor:
            fail(f"GLB accessor {index} must be a non-sparse object")
        view_index = accessor.get("bufferView")
        count = accessor.get("count")
        component_type = accessor.get("componentType")
        accessor_type = accessor.get("type")
        accessor_offset = accessor.get("byteOffset", 0)
        if (
            not isinstance(view_index, int)
            or not 0 <= view_index < len(buffer_views)
            or not isinstance(count, int)
            or count <= 0
            or component_type not in COMPONENT_FORMATS
            or accessor_type not in TYPE_COMPONENTS
            or not isinstance(accessor_offset, int)
            or accessor_offset < 0
        ):
            fail(f"GLB accessor {index} has invalid layout metadata")
        view = buffer_views[view_index]
        component_size = struct.calcsize("<" + COMPONENT_FORMATS[component_type])
        element_size = component_size * TYPE_COMPONENTS[accessor_type]
        stride = view.get("byteStride", element_size)
        if stride < element_size or accessor_offset + (count - 1) * stride + element_size > view["byteLength"]:
            fail(f"GLB accessor {index} exceeds its bufferView")
    return document, len(payload), binary


def accessor_values(
    document: dict[str, object], binary: bytes, accessor_index: int
) -> list[int | float | tuple[int | float, ...]]:
    accessors = document["accessors"]
    buffer_views = document["bufferViews"]
    if not isinstance(accessor_index, int) or not 0 <= accessor_index < len(accessors):
        fail(f"invalid GLB accessor reference: {accessor_index}")
    accessor = accessors[accessor_index]
    view = buffer_views[accessor["bufferView"]]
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
    accessors = document.get("accessors")
    meshes = document.get("meshes")
    if not isinstance(accessors, list) or not isinstance(meshes, list) or not meshes:
        fail("GLB must contain accessors and meshes")
    total = 0
    for mesh in meshes:
        if not isinstance(mesh, dict) or not mesh.get("name"):
            fail("every GLB mesh must have a non-empty name")
        primitives = mesh.get("primitives")
        if not isinstance(primitives, list) or not primitives:
            fail(f"GLB mesh has no primitives: {mesh.get('name')}")
        for primitive in primitives:
            if not isinstance(primitive, dict) or primitive.get("mode", 4) != 4:
                fail("GLB asset must use triangle-list primitives")
            if "material" not in primitive:
                fail(f"GLB primitive is missing a material: {mesh.get('name')}")
            accessor_index = primitive.get("indices")
            if not isinstance(accessor_index, int) or not 0 <= accessor_index < len(accessors):
                fail(f"GLB primitive is missing valid triangle indices: {mesh.get('name')}")
            accessor = accessors[accessor_index]
            if accessor.get("type") != "SCALAR" or accessor.get("componentType") not in {5121, 5123, 5125}:
                fail("GLB index accessor must contain unsigned scalar indices")
            indices = accessor_values(document, binary, accessor_index)
            index_count = len(indices)
            if index_count <= 0 or index_count % 3:
                fail(f"GLB triangle index count is invalid: {index_count}")
            attributes = primitive.get("attributes")
            if not isinstance(attributes, dict):
                fail(f"GLB primitive is missing vertex attributes: {mesh.get('name')}")
            position_index = attributes.get("POSITION")
            if not isinstance(position_index, int) or not 0 <= position_index < len(accessors):
                fail(f"GLB primitive is missing POSITION data: {mesh.get('name')}")
            position_count = accessors[position_index].get("count")
            if not isinstance(position_count, int) or min(indices) < 0 or max(indices) >= position_count:
                fail(f"GLB primitive index payload exceeds POSITION data: {mesh.get('name')}")
            normal_index = attributes.get("NORMAL")
            if not isinstance(normal_index, int) or not 0 <= normal_index < len(accessors):
                fail(f"GLB primitive is missing NORMAL data: {mesh.get('name')}")
            normal_accessor = accessors[normal_index]
            if (
                normal_accessor.get("type") != "VEC3"
                or normal_accessor.get("componentType") != 5126
                or normal_accessor.get("count") != position_count
            ):
                fail(f"GLB primitive NORMAL data is invalid: {mesh.get('name')}")
            total += index_count // 3
    return total


asset = bpy.data.collections.get("CampusGate_Asset")
if asset is None:
    fail("CampusGate_Asset collection is missing")
asset_objects = set(asset.all_objects)
asset_names = {obj.name for obj in asset_objects}
expected_asset_names = set(LOCKED_DIGESTS) | PHASE3_OBJECTS
missing_phase3 = PHASE3_OBJECTS - asset_names
if missing_phase3:
    fail(f"missing Phase 3 identity/environment objects: {sorted(missing_phase3)}")
if asset_names != expected_asset_names:
    fail(f"unexpected CampusGate_Asset object set: {sorted(asset_names)}")

for name, expected_digest in LOCKED_DIGESTS.items():
    actual_digest = signature_digest(bpy.data.objects[name])
    if actual_digest != expected_digest:
        fail(f"locked Phase 2 object changed: {name} ({actual_digest})")

root = bpy.data.objects["Gate_Root"]
for name in PHASE3_OBJECTS:
    obj = bpy.data.objects[name]
    if obj.type != "MESH" or obj.parent != root:
        fail(f"{name} must be an independent mesh directly parented to Gate_Root")
    if not obj.data.vertices or not obj.data.polygons:
        fail(f"{name} must contain visible mesh geometry")
    if obj.get("asset_category") != name:
        fail(f"{name} must retain asset_category metadata for GLB extras")

asset_meshes = sorted(
    (obj for obj in asset_objects if obj.type == "MESH"), key=lambda obj: obj.name
)
if {obj.name for obj in asset_meshes} != set(EXPECTED_MATERIAL_BINDINGS):
    fail("material-binding contract must cover every CampusGate_Asset mesh")
for name, expected_slots in EXPECTED_MATERIAL_BINDINGS.items():
    obj = bpy.data.objects[name]
    actual_slots = tuple(
        slot.material.name if slot.material is not None else None for slot in obj.material_slots
    )
    if actual_slots != expected_slots:
        fail(f"{name} material slots must be {expected_slots}, got {actual_slots}")
    used_indices = {polygon.material_index for polygon in obj.data.polygons}
    if used_indices != set(range(len(expected_slots))):
        fail(f"{name} polygons must use every declared material slot, got {sorted(used_indices)}")

asset_materials = {
    slot.material.name: slot.material
    for obj in asset_meshes
    for slot in obj.material_slots
    if slot.material is not None
}
for name, item in sorted(asset_materials.items()):
    if not item.use_nodes or item.node_tree is None:
        fail(f"asset material must use nodes: {name}")
    if any(node.type == "TEX_IMAGE" for node in item.node_tree.nodes):
        fail(f"asset material must not use image textures: {name}")
    principled = item.node_tree.nodes.get("Principled BSDF")
    if principled is None:
        fail(f"asset material is missing Principled BSDF: {name}")
    expected_metallic = 0.12 if name == "Gate_Lamp_Metal" else 0.0
    actual_metallic = float(principled.inputs["Metallic"].default_value)
    if not math.isclose(actual_metallic, expected_metallic, abs_tol=0.0005):
        fail(
            f"asset material {name} metallic must be {expected_metallic:.2f}, "
            f"got {actual_metallic:.4f}"
        )

scene_signature = asset_scene_signature(asset_meshes)
if root.get(ASSET_SIGNATURE_VERSION_KEY) != ASSET_SIGNATURE_VERSION:
    fail("Gate_Root is missing the Phase 3 asset-scene signature version")
if root.get(ASSET_SIGNATURE_KEY) != scene_signature:
    fail("Gate_Root asset-scene signature does not match the current Blend scene")

scene = bpy.context.scene
depsgraph = bpy.context.evaluated_depsgraph_get()
if (
    scene.unit_settings.system != "METRIC"
    or scene.unit_settings.scale_length != 1.0
    or scene.unit_settings.length_unit != "METERS"
):
    fail("scene units must remain metric metres at scale 1.0")
if not scene.render.engine.startswith("BLENDER_EEVEE"):
    fail(f"Phase 3 previews must use Eevee, got {scene.render.engine}")
if any(obj.type == "FONT" for obj in scene.objects):
    fail("Phase 3 must contain no live font objects")
if bpy.data.actions or any(obj.animation_data is not None for obj in scene.objects):
    fail("Phase 3 must contain no animations")

module_x_ranges: dict[str, list[float]] = {}
for name, expected in EXPECTED_X_RANGES.items():
    points = evaluated_world_points(bpy.data.objects[name], depsgraph)
    actual = rounded([min(point.x for point in points), max(point.x for point in points)])
    module_x_ranges[name] = actual
    if actual != expected:
        fail(f"{name} x range must remain {expected}, got {actual}")
if round(module_x_ranges["Gate_Folding_Barrier"][1] - module_x_ranges["Gate_Folding_Barrier"][0], 3) != 1.4:
    fail("the approved gate opening must remain exactly 1.4m")

locked_meshes = [
    bpy.data.objects[name] for name in LOCKED_DIGESTS if bpy.data.objects[name].type == "MESH"
]
locked_bounds = rounded(
    bounds_for([point for obj in locked_meshes for point in evaluated_world_points(obj, depsgraph)])
)
if locked_bounds != [-5.0, -1.0, 0.0, 5.0, 1.0, 5.0]:
    fail(f"locked gate envelope changed: {locked_bounds}")

material_report: dict[str, dict[str, object]] = {}
for name, (expected_hex, roughness_range) in MATERIAL_SPECS.items():
    item = bpy.data.materials.get(name)
    if item is None or not item.use_nodes or item.node_tree is None:
        fail(f"required node material is missing: {name}")
    if any(node.type == "TEX_IMAGE" for node in item.node_tree.nodes):
        fail(f"{name} must not use image textures")
    principled = item.node_tree.nodes.get("Principled BSDF")
    if principled is None:
        fail(f"{name} is missing Principled BSDF")
    actual_rgb = tuple(principled.inputs["Base Color"].default_value[:3])
    expected_rgb = linear_rgb(expected_hex)
    if max(abs(actual - expected) for actual, expected in zip(actual_rgb, expected_rgb)) > 0.0001:
        fail(f"{name} must use exact palette color {expected_hex}: {rounded(actual_rgb)}")
    roughness = float(principled.inputs["Roughness"].default_value)
    if not roughness_range[0] <= roughness <= roughness_range[1]:
        fail(f"{name} roughness is outside {roughness_range}: {roughness:.4f}")
    if not math.isclose(float(principled.inputs["Metallic"].default_value), 0.0, abs_tol=0.0005):
        fail(f"{name} must be non-metallic")
    material_report[name] = {"hex": expected_hex, "roughness": round(roughness, 3)}

glass = bpy.data.materials["Gate_Glass_Cyan"]
glass_principled = glass.node_tree.nodes["Principled BSDF"]
glass_alpha = float(glass_principled.inputs["Alpha"].default_value)
transmission_input = glass_principled.inputs.get("Transmission Weight")
glass_transmission = float(transmission_input.default_value) if transmission_input else 0.0
if (
    not 0.35 <= glass_alpha <= 0.70
    or not math.isclose(float(glass.diffuse_color[3]), glass_alpha, abs_tol=0.0005)
    or glass_transmission <= 0.0
    or getattr(glass, "surface_render_method", None) != "DITHERED"
):
    fail(f"Gate_Glass_Cyan must be visibly transparent, got alpha={glass_alpha:.4f}")
glass_object = bpy.data.objects["Gate_Booth_Glass"]
glass_slot_names = [
    slot.material.name for slot in glass_object.material_slots if slot.material is not None
]
if glass_slot_names != ["Gate_Glass_Cyan"] or any(
    polygon.material_index != 0 for polygon in glass_object.data.polygons
):
    fail("every Gate_Booth_Glass source polygon must use only Gate_Glass_Cyan")

school_text = bpy.data.objects["Gate_School_Name_Text"]
direction_text = bpy.data.objects["Gate_Direction_Text"]
if school_text.get("display_text") != SCHOOL_NAME:
    fail("school-name mesh is missing exact display_text metadata")
try:
    stored_labels = tuple(json.loads(direction_text.get("display_text", "")))
except (TypeError, json.JSONDecodeError):
    stored_labels = ()
if stored_labels != DIRECTION_LABELS:
    fail(f"direction mesh must store exact labels {DIRECTION_LABELS}, got {stored_labels}")
for obj in (school_text, direction_text):
    if obj.get("source_font") not in ALLOWED_FONT_NAMES:
        fail(
            f"{obj.name} source_font must be one of {ALLOWED_FONT_NAMES}, "
            f"got {obj.get('source_font')!r}"
        )
    if obj.get("text_converted_to_mesh") is not True:
        fail(f"{obj.name} must retain source-font and mesh-conversion metadata")
    if not obj.data.materials:
        fail(f"{obj.name} must have a text material")
school_dimensions = rounded(
    dimensions_for(bounds_for(evaluated_world_points(school_text, depsgraph)))
)
direction_dimensions = rounded(
    dimensions_for(bounds_for(evaluated_world_points(direction_text, depsgraph)))
)
if not (1.8 <= school_dimensions[0] <= 3.2 and school_dimensions[1] <= 0.12 and 0.25 <= school_dimensions[2] <= 0.65):
    fail(f"school-name text must remain readable inside the sign panel: {school_dimensions}")
if not (0.45 <= direction_dimensions[0] <= 1.7 and direction_dimensions[1] <= 0.12 and 0.7 <= direction_dimensions[2] <= 1.5):
    fail(f"direction text must remain readable across three boards: {direction_dimensions}")

glass_components = component_world_bounds(bpy.data.objects["Gate_Booth_Glass"], depsgraph)
shadow_components = component_world_bounds(
    bpy.data.objects["Gate_Booth_Interior_Shadow"], depsgraph
)
front_glass_components = [bounds for bounds in glass_components if bounds[4] < -0.5]
if len(front_glass_components) != 2 or len(shadow_components) != 2:
    fail(
        "booth transparency must contain two front glass panels and two matching shadow panels"
    )
for shadow in shadow_components:
    shadow_center_x = (shadow[0] + shadow[3]) / 2.0
    glass_panel = min(
        front_glass_components,
        key=lambda bounds: abs((bounds[0] + bounds[3]) / 2.0 - shadow_center_x),
    )
    if not (
        glass_panel[0] <= shadow[0] < shadow[3] <= glass_panel[3]
        and glass_panel[2] <= shadow[2] < shadow[5] <= glass_panel[5]
    ):
        fail("each booth interior-shadow panel must fit behind its corresponding front glass")
    surface_gap = shadow[1] - glass_panel[4]
    if not 0.02 <= surface_gap <= 0.08:
        fail(
            "booth shadow front surface must sit 0.02-0.08m behind the glass back surface: "
            f"gap={surface_gap:.4f}"
        )

base = bpy.data.objects["Gate_Environment_Base"]
base_bounds = rounded(bounds_for([base.matrix_world @ vertex.co for vertex in base.data.vertices]))
base_dimensions = rounded(dimensions_for(base_bounds))
if base_dimensions[:2] != [12.0, 6.5] or base_bounds[:2] != [-6.0, -4.0] or base_bounds[3:5] != [6.0, 2.5]:
    fail(f"environment base footprint must be X=-6..6, Y=-4..2.5: {base_bounds}")
if base_bounds[5] != 0.0 or base_bounds[2] >= 0.0:
    fail(f"environment base must extend downward from Z=0: {base_bounds}")

component_report = {
    name: component_count(bpy.data.objects[name], depsgraph)
    for name in (
        "Gate_Direction_Boards",
        "Gate_Environment_Bushes",
        "Gate_Environment_Flowers",
        "Gate_Environment_Lamp_Posts",
        "Gate_Environment_Bollards",
    )
}
if component_report["Gate_Direction_Boards"] < 3:
    fail("Gate_Direction_Boards must contain three spatial boards")
if component_report["Gate_Environment_Bushes"] < 4:
    fail("Gate_Environment_Bushes must contain multiple rounded plant forms")
if component_report["Gate_Environment_Flowers"] < 12:
    fail("Gate_Environment_Flowers must contain stems, centres, and organic petals")
for name in ("Gate_Environment_Bushes", "Gate_Environment_Flowers"):
    obj = bpy.data.objects[name]
    if obj.get("shape_language") != "organic_lobed" or len(obj.data.vertices) < 60:
        fail(f"{name} must use explicit low-poly organic lobed geometry")

lamp_assemblies = x_cluster_count(
    bpy.data.objects["Gate_Environment_Lamp_Posts"], depsgraph, 1.0
)
bollard_assemblies = x_cluster_count(
    bpy.data.objects["Gate_Environment_Bollards"], depsgraph, 0.75
)
if lamp_assemblies != 2:
    fail(f"lamp-post mesh must resolve to two spatial assemblies, got {lamp_assemblies}")
if bollard_assemblies != 4:
    fail(f"bollard mesh must resolve to four spatial assemblies, got {bollard_assemblies}")

presentation = bpy.data.collections.get("CampusGate_Presentation")
if presentation is None:
    fail("CampusGate_Presentation collection is missing")
presentation_objects = set(presentation.all_objects)
if {obj.name for obj in presentation_objects} != PRESENTATION_OBJECTS:
    fail(f"unexpected presentation object set: {sorted(obj.name for obj in presentation_objects)}")
if presentation_objects & asset_objects:
    fail("presentation cameras/lights must remain outside CampusGate_Asset")
scene_cameras = {obj.name for obj in scene.objects if obj.type == "CAMERA"}
scene_lights = {obj.name for obj in scene.objects if obj.type == "LIGHT"}
if scene_cameras != {name for name in PRESENTATION_OBJECTS if "Camera" in name}:
    fail(f"scene must contain only the two Phase 3 cameras: {sorted(scene_cameras)}")
if scene_lights != {name for name in PRESENTATION_OBJECTS if "Sun" in name or "Area" in name}:
    fail(f"scene must contain only the Phase 3 Sun and Area lights: {sorted(scene_lights)}")
if {bpy.data.objects[name].data.type for name in scene_lights} != {"SUN", "AREA"}:
    fail("presentation lighting must combine one Sun and one Area light")
world = scene.world
if world is None or not world.use_nodes or world.node_tree.nodes.get("Background") is None:
    fail("presentation requires a warm node-based world background")
background = world.node_tree.nodes["Background"]
world_rgb = tuple(float(value) for value in background.inputs["Color"].default_value[:3])
if (
    max(abs(actual - expected) for actual, expected in zip(world_rgb, linear_rgb(WORLD_COLOR)))
    > 0.0001
    or not math.isclose(
        float(background.inputs["Strength"].default_value), WORLD_STRENGTH, abs_tol=0.0005
    )
):
    fail("presentation world must retain the designed warm color and strength")

sun_data = bpy.data.objects["CampusGate_Phase3_Key_Sun"].data
if (
    max(abs(float(actual) - expected) for actual, expected in zip(sun_data.color, SUN_COLOR))
    > 0.0001
    or not math.isclose(float(sun_data.energy), SUN_ENERGY, abs_tol=0.0005)
    or not math.isclose(float(sun_data.angle), SUN_ANGLE, abs_tol=0.0005)
    or not sun_data.use_shadow
):
    fail("presentation Sun must retain its designed warm energy and soft-shadow angle")
area_data = bpy.data.objects["CampusGate_Phase3_Fill_Area"].data
if (
    max(abs(float(actual) - expected) for actual, expected in zip(area_data.color, AREA_COLOR))
    > 0.0001
    or not math.isclose(float(area_data.energy), AREA_ENERGY, abs_tol=0.0005)
    or area_data.shape != "DISK"
    or not math.isclose(float(area_data.size), AREA_SIZE, abs_tol=0.0005)
    or not area_data.use_shadow
):
    fail("presentation Area light must retain its designed fill energy and soft size")

framing_report: dict[str, list[float]] = {}
cropped_cameras: list[str] = []
asset_points = [
    point for obj in asset_meshes for point in evaluated_world_points(obj, depsgraph)
]
for label, camera_name in (
    ("front", "CampusGate_Phase3_Camera_Front"),
    ("45deg", "CampusGate_Phase3_Camera_45deg"),
):
    camera = bpy.data.objects[camera_name]
    projected = [world_to_camera_view(scene, camera, point) for point in asset_points]
    frame = rounded(
        [
            min(point.x for point in projected),
            min(point.y for point in projected),
            max(point.x for point in projected),
            max(point.y for point in projected),
        ]
    )
    framing_report[label] = frame
    frame_width = frame[2] - frame[0]
    frame_height = frame[3] - frame[1]
    if (
        any(point.z <= 0.0 for point in projected)
        or frame[0] < 0.01
        or frame[1] < 0.01
        or frame[2] > 0.99
        or frame[3] > 0.99
        or frame_width < 0.65
        or frame_height < 0.55
    ):
        cropped_cameras.append(label)
if cropped_cameras:
    fail(
        "presentation cameras crop the complete campus-gate diorama: "
        f"{cropped_cameras} {framing_report}"
    )
evaluated_triangles = evaluated_triangle_count(asset_meshes, depsgraph)
if not 10_000 <= evaluated_triangles <= 18_000:
    fail(f"evaluated asset triangle count must be 10000-18000, got {evaluated_triangles}")

if Path(bpy.data.filepath).resolve() != EXPECTED_BLEND_PATH.resolve():
    fail(f"unexpected blend path: {bpy.data.filepath}")
preview_timestamp = scene.get(PREVIEW_TIMESTAMP_KEY)
if isinstance(preview_timestamp, bool) or not isinstance(preview_timestamp, (int, float)) or preview_timestamp <= 0:
    fail(f"scene is missing current {PREVIEW_TIMESTAMP_KEY} metadata")
preview_report: dict[str, dict[str, object]] = {}
for label, path in PREVIEW_PATHS.items():
    if not path.is_file() or path.stat().st_size < MIN_PREVIEW_BYTES:
        fail(f"missing or trivially small Phase 3 preview: {path}")
    if path.stat().st_mtime < preview_timestamp:
        fail(f"preview is older than Phase 3 generation metadata: {path}")
    dimensions = read_png_dimensions(path)
    if dimensions[0] < 900 or dimensions[1] < 600:
        fail(f"preview resolution is too small: {path} ({dimensions})")
    preview_report[label] = {"bytes": path.stat().st_size, "dimensions": dimensions}

if not GLB_PATH.is_file():
    fail(f"GLB output is missing: {GLB_PATH}")
glb, glb_bytes, glb_binary = read_glb(GLB_PATH)
if glb.get("asset", {}).get("version") != "2.0":
    fail("GLB asset.version must be exactly 2.0")
if "cameras" in glb or "animations" in glb:
    fail("GLB must not contain cameras or animations")
if "KHR_lights_punctual" in glb.get("extensionsUsed", []):
    fail("GLB must not use KHR_lights_punctual")
nodes = glb.get("nodes")
if not isinstance(nodes, list) or not nodes or any(not isinstance(node, dict) or not node.get("name") for node in nodes):
    fail("every GLB node must have a non-empty name")
node_names = {node["name"] for node in nodes}
expected_mesh_node_names = {obj.name for obj in asset_meshes}
expected_node_names = expected_mesh_node_names | {"Gate_Root"}
if node_names != expected_node_names:
    fail(
        "GLB node set must contain only Gate_Root and CampusGate_Asset meshes: "
        f"missing={sorted(expected_node_names - node_names)}, "
        f"extra={sorted(node_names - expected_node_names)}"
    )
mesh_nodes = [node for node in nodes if "mesh" in node]
mesh_node_names = {node["name"] for node in mesh_nodes}
if mesh_node_names != expected_mesh_node_names or len(mesh_nodes) != len(expected_mesh_node_names):
    fail(
        "GLB mesh-node set differs from CampusGate_Asset meshes: "
        f"missing={sorted(expected_mesh_node_names - mesh_node_names)}, "
        f"extra={sorted(mesh_node_names - expected_mesh_node_names)}"
    )
if node_names & PRESENTATION_OBJECTS:
    fail(f"GLB contains presentation nodes: {sorted(node_names & PRESENTATION_OBJECTS)}")
nodes_by_name = {node["name"]: node for node in nodes}
if len(nodes_by_name) != len(nodes):
    fail("GLB node names must be unique")
root_node = nodes_by_name["Gate_Root"]
if "mesh" in root_node:
    fail("GLB Gate_Root must remain a metadata-only hierarchy node")
root_extras = root_node.get("extras")
if (
    not isinstance(root_extras, dict)
    or root_extras.get(ASSET_SIGNATURE_VERSION_KEY) != ASSET_SIGNATURE_VERSION
    or root_extras.get(ASSET_SIGNATURE_KEY) != scene_signature
):
    fail("GLB Gate_Root asset-scene signature does not match the current Blend scene")
referenced_meshes: set[int] = set()
for node in mesh_nodes:
    mesh_index = node.get("mesh")
    if not isinstance(mesh_index, int) or not 0 <= mesh_index < len(glb["meshes"]):
        fail(f"GLB node has an invalid mesh reference: {node['name']}")
    referenced_meshes.add(mesh_index)
if referenced_meshes != set(range(len(glb["meshes"]))):
    fail("GLB must contain exactly the meshes referenced by CampusGate_Asset nodes")
for name in PHASE3_OBJECTS:
    extras = nodes_by_name[name].get("extras")
    if not isinstance(extras, dict) or extras.get("asset_category") != name:
        fail(f"GLB node is missing Phase 3 asset_category extras: {name}")
school_extras = nodes_by_name["Gate_School_Name_Text"]["extras"]
direction_extras = nodes_by_name["Gate_Direction_Text"]["extras"]
if school_extras.get("display_text") != SCHOOL_NAME:
    fail("GLB school-name node lost exact UTF-8 display_text extras")
for name, extras in (
    ("Gate_School_Name_Text", school_extras),
    ("Gate_Direction_Text", direction_extras),
):
    if extras.get("source_font") not in ALLOWED_FONT_NAMES:
        fail(f"GLB {name} lost its approved source-font metadata")
try:
    exported_labels = tuple(json.loads(direction_extras.get("display_text", "")))
except (TypeError, json.JSONDecodeError):
    exported_labels = ()
if exported_labels != DIRECTION_LABELS:
    fail(f"GLB direction node lost exact UTF-8 labels: {exported_labels}")
base_node = nodes_by_name["Gate_Environment_Base"]
base_mesh_index = base_node.get("mesh")
if not isinstance(base_mesh_index, int) or not 0 <= base_mesh_index < len(glb["meshes"]):
    fail("GLB environment base node is missing its mesh")
base_primitives = glb["meshes"][base_mesh_index].get("primitives", [])
if len(base_primitives) != 1:
    fail("GLB environment base must export as one primitive")
position_index = base_primitives[0].get("attributes", {}).get("POSITION")
if not isinstance(position_index, int) or not 0 <= position_index < len(glb["accessors"]):
    fail("GLB environment base is missing a POSITION accessor")
exported_base_positions = accessor_values(glb, glb_binary, position_index)
if not exported_base_positions or any(
    not isinstance(position, tuple) or len(position) != 3 for position in exported_base_positions
):
    fail("GLB environment base POSITION payload is invalid")
exported_base_min = rounded(
    [min(position[axis] for position in exported_base_positions) for axis in range(3)]
)
exported_base_max = rounded(
    [max(position[axis] for position in exported_base_positions) for axis in range(3)]
)
if exported_base_min != [-6.0, -0.28, -2.5] or exported_base_max != [6.0, 0.0, 4.0]:
    fail(
        "GLB environment base coordinates must use Y-up conversion "
        f"([x,z,-y]), got min={exported_base_min}, max={exported_base_max}"
    )
if not isinstance(glb.get("materials"), list) or not glb["materials"]:
    fail("GLB must export materials")
glb_materials = {
    material.get("name"): (index, material)
    for index, material in enumerate(glb["materials"])
    if isinstance(material, dict) and material.get("name")
}
glb_material_names_by_index = {
    index: name for name, (index, _material) in glb_materials.items()
}
for name, expected_materials in EXPECTED_MATERIAL_BINDINGS.items():
    node = nodes_by_name[name]
    primitives = glb["meshes"][node["mesh"]].get("primitives", [])
    exported_materials = {
        glb_material_names_by_index.get(primitive.get("material")) for primitive in primitives
    }
    if exported_materials != set(expected_materials):
        fail(
            f"GLB {name} materials must be {expected_materials}, "
            f"got {sorted(str(item) for item in exported_materials)}"
        )
glb_glass_entry = glb_materials.get("Gate_Glass_Cyan")
if glb_glass_entry is None or glb_glass_entry[1].get("alphaMode") != "BLEND":
    fail("GLB Gate_Glass_Cyan must export with alphaMode=BLEND")
glass_material_index, glb_glass = glb_glass_entry
base_color_factor = glb_glass.get("pbrMetallicRoughness", {}).get("baseColorFactor")
if (
    not isinstance(base_color_factor, list)
    or len(base_color_factor) != 4
    or not 0.0 < float(base_color_factor[3]) < 1.0
):
    fail(f"GLB Gate_Glass_Cyan must retain translucent baseColorFactor: {base_color_factor}")
exported_glass_node = nodes_by_name["Gate_Booth_Glass"]
exported_glass_primitives = glb["meshes"][exported_glass_node["mesh"]].get("primitives", [])
if not exported_glass_primitives or any(
    primitive.get("material") != glass_material_index for primitive in exported_glass_primitives
):
    fail("every exported Gate_Booth_Glass primitive must use Gate_Glass_Cyan")
glb_triangles = glb_triangle_count(glb, glb_binary)
if not 10_000 <= glb_triangles <= 18_000:
    fail(f"exported GLB triangle count must be 10000-18000, got {glb_triangles}")
if glb_triangles != evaluated_triangles:
    fail(
        f"GLB and evaluated triangle counts differ: glb={glb_triangles}, "
        f"evaluated={evaluated_triangles}"
    )

result = {
    "blend": str(EXPECTED_BLEND_PATH),
    "locked_bounds_m": locked_bounds,
    "module_x_ranges_m": module_x_ranges,
    "school_text_dimensions_m": school_dimensions,
    "direction_text_dimensions_m": direction_dimensions,
    "environment_base_bounds_m": base_bounds,
    "components": component_report,
    "lamp_assemblies": lamp_assemblies,
    "bollard_assemblies": bollard_assemblies,
    "materials": material_report,
    "glass_alpha": round(glass_alpha, 3),
    "glass_transmission": round(glass_transmission, 3),
    "asset_scene_signature": scene_signature,
    "evaluated_triangles": evaluated_triangles,
    "glb": {
        "bytes": glb_bytes,
        "triangles": glb_triangles,
        "nodes": len(nodes),
        "meshes": len(glb["meshes"]),
        "materials": len(glb["materials"]),
        "environment_base_y_up_min": exported_base_min,
        "environment_base_y_up_max": exported_base_max,
    },
    "previews": preview_report,
    "camera_frames": framing_report,
}
print("CAMPUS_GATE_PHASE3_VERIFIED " + json.dumps(result, ensure_ascii=False, sort_keys=True))
