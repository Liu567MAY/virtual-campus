"""Refine the approved campus-gate Phase 1 blockout into the Phase 2 asset."""

from __future__ import annotations

import math
import time
from pathlib import Path

import bpy


SOURCE_ROOT = Path(__file__).resolve().parents[1]
PHASE1_PATH = SOURCE_ROOT / "blend" / "Campus_Gate_Phase1.blend"
PHASE2_PATH = SOURCE_ROOT / "blend" / "Campus_Gate_Phase2.blend"
PREVIEW_DIR = SOURCE_ROOT / "exports" / "style_benchmark"
PREVIEW_PATHS = {
    "front": PREVIEW_DIR / "campus_gate_phase2_front.png",
    "45deg": PREVIEW_DIR / "campus_gate_phase2_45deg.png",
    "top": PREVIEW_DIR / "campus_gate_phase2_top.png",
}
PREVIEW_TIMESTAMP_KEY = "CampusGate_Phase2_Preview_Generated_At"


def srgb_channel(channel: int) -> float:
    value = channel / 255.0
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def hex_color(value: str) -> tuple[float, float, float, float]:
    return tuple(srgb_channel(int(value[index : index + 2], 16)) for index in (1, 3, 5)) + (1.0,)


def material(name: str, value: str, roughness: float) -> bpy.types.Material:
    item = bpy.data.materials.new(name)
    color = hex_color(value)
    item.diffuse_color = color
    principled = item.node_tree.nodes.get("Principled BSDF")
    if principled is None:
        raise RuntimeError(f"{name} is missing Principled BSDF")
    principled.inputs["Base Color"].default_value = color
    principled.inputs["Roughness"].default_value = roughness
    principled.inputs["Metallic"].default_value = 0.0
    specular = principled.inputs.get("Specular IOR Level")
    if specular is not None:
        specular.default_value = 0.22
    return item


def assign_material(obj: bpy.types.Object, item: bpy.types.Material) -> None:
    obj.data.materials.clear()
    obj.data.materials.append(item)
    for polygon in obj.data.polygons:
        polygon.material_index = 0


def set_bevel(obj: bpy.types.Object, width: float) -> None:
    for modifier in tuple(obj.modifiers):
        if modifier.type == "BEVEL":
            obj.modifiers.remove(modifier)
    bevel = obj.modifiers.new(f"Soft_{width:.2f}m_Bevel", "BEVEL")
    bevel.width = width
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(50.0)
    bevel.profile = 0.5


def append_box(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    center: tuple[float, float, float],
    size: tuple[float, float, float],
) -> None:
    cx, cy, cz = center
    sx, sy, sz = size
    x0, x1 = cx - sx / 2.0, cx + sx / 2.0
    y0, y1 = cy - sy / 2.0, cy + sy / 2.0
    z0, z1 = cz - sz / 2.0, cz + sz / 2.0
    start = len(vertices)
    vertices.extend(
        [
            (x0, y0, z0),
            (x1, y0, z0),
            (x1, y1, z0),
            (x0, y1, z0),
            (x0, y0, z1),
            (x1, y0, z1),
            (x1, y1, z1),
            (x0, y1, z1),
        ]
    )
    faces.extend(
        [
            (start, start + 3, start + 2, start + 1),
            (start + 4, start + 5, start + 6, start + 7),
            (start, start + 1, start + 5, start + 4),
            (start + 1, start + 2, start + 6, start + 5),
            (start + 2, start + 3, start + 7, start + 6),
            (start + 3, start, start + 4, start + 7),
        ]
    )


def append_cylinder_y(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    center: tuple[float, float, float],
    radius: float,
    depth: float,
    sides: int = 32,
) -> None:
    cx, cy, cz = center
    start = len(vertices)
    for y in (cy - depth / 2.0, cy + depth / 2.0):
        for side in range(sides):
            angle = math.tau * side / sides
            vertices.append((cx + radius * math.cos(angle), y, cz + radius * math.sin(angle)))
    front_center = len(vertices)
    vertices.append((cx, cy - depth / 2.0, cz))
    back_center = len(vertices)
    vertices.append((cx, cy + depth / 2.0, cz))
    for side in range(sides):
        next_side = (side + 1) % sides
        faces.append((start + side, start + next_side, start + sides + next_side, start + sides + side))
        faces.append((front_center, start + next_side, start + side))
        faces.append((back_center, start + sides + side, start + sides + next_side))


def append_uv_sphere(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    center: tuple[float, float, float],
    radius: float,
    segments: int = 12,
    rings: int = 6,
) -> None:
    cx, cy, cz = center
    bottom_index = len(vertices)
    vertices.append((cx, cy, cz - radius))
    ring_starts: list[int] = []
    for ring in range(1, rings):
        phi = -math.pi / 2.0 + math.pi * ring / rings
        ring_radius = radius * math.cos(phi)
        ring_starts.append(len(vertices))
        for segment in range(segments):
            theta = math.tau * segment / segments
            vertices.append(
                (
                    cx + ring_radius * math.cos(theta),
                    cy + ring_radius * math.sin(theta),
                    cz + radius * math.sin(phi),
                )
            )
    top_index = len(vertices)
    vertices.append((cx, cy, cz + radius))
    first_ring = ring_starts[0]
    for segment in range(segments):
        next_segment = (segment + 1) % segments
        faces.append((bottom_index, first_ring + next_segment, first_ring + segment))
    for ring_index in range(len(ring_starts) - 1):
        lower = ring_starts[ring_index]
        upper = ring_starts[ring_index + 1]
        for segment in range(segments):
            next_segment = (segment + 1) % segments
            faces.append((lower + segment, lower + next_segment, upper + next_segment, upper + segment))
    last_ring = ring_starts[-1]
    for segment in range(segments):
        next_segment = (segment + 1) % segments
        faces.append((top_index, last_ring + segment, last_ring + next_segment))


def mark_structural_edges_sharp(mesh: bpy.types.Mesh, angle_threshold: float) -> None:
    polygon_normals = {}
    for polygon in mesh.polygons:
        for edge_key in polygon.edge_keys:
            polygon_normals.setdefault(edge_key, []).append(polygon.normal.copy())
    for edge in mesh.edges:
        normals = polygon_normals.get(edge.key, [])
        edge.use_edge_sharp = len(normals) == 1 or (
            len(normals) == 2 and normals[0].angle(normals[1]) >= angle_threshold
        )


def create_mesh_object(
    collection: bpy.types.Collection,
    name: str,
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    parent: bpy.types.Object,
    item: bpy.types.Material,
    bevel_width: float,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(item)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mark_structural_edges_sharp(mesh, math.radians(50.0))
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = parent
    set_bevel(obj, bevel_width)
    return obj


def create_details(
    asset: bpy.types.Collection, materials: dict[str, bpy.types.Material]
) -> list[bpy.types.Object]:
    root = bpy.data.objects["Gate_Root"]
    name_board = bpy.data.objects["Gate_Name_Board"]
    roof = bpy.data.objects["Gate_Roof"]
    booth = bpy.data.objects["Gate_Security_Booth"]
    barrier = bpy.data.objects["Gate_Folding_Barrier"]
    sign_post = bpy.data.objects["Sign_Post"]
    details: list[bpy.types.Object] = []

    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    course_heights = (0.68, 1.04, 1.40, 1.76, 2.12, 2.48, 2.84, 3.20)
    course_widths = (0.66, 0.72, 0.64, 0.70, 0.65, 0.71, 0.63, 0.68)
    course_offsets = (-0.02, 0.02, 0.00, -0.015, 0.018, -0.01, 0.012, 0.00)
    for pillar_x in (-4.5, 2.5):
        for z, width, offset in zip(course_heights, course_widths, course_offsets):
            append_box(vertices, faces, (pillar_x + offset, -0.39, z), (width, 0.10, 0.10))
    details.append(
        create_mesh_object(
            asset,
            "Gate_Pillar_Stone_Courses",
            vertices,
            faces,
            root,
            materials["Gate_Warm_Beige"],
            0.08,
        )
    )

    vertices, faces = [], []
    append_box(vertices, faces, (-1.70, -0.24, 2.60), (4.20, 0.10, 0.18))
    append_box(vertices, faces, (-1.70, -0.24, 0.60), (4.20, 0.10, 0.18))
    append_box(vertices, faces, (-3.80, -0.24, 1.60), (0.18, 0.10, 2.18))
    append_box(vertices, faces, (0.40, -0.24, 1.60), (0.18, 0.10, 2.18))
    details.append(
        create_mesh_object(
            asset, "Gate_Sign_Frame", vertices, faces, name_board, materials["Gate_Warm_Beige"], 0.08
        )
    )

    vertices, faces = [], []
    append_box(vertices, faces, (-1.70, -0.20, 1.60), (3.98, 0.04, 1.82))
    details.append(
        create_mesh_object(
            asset, "Gate_Sign_Panel", vertices, faces, name_board, materials["Gate_Warm_Cream"], 0.08
        )
    )

    vertices, faces = [], []
    append_cylinder_y(vertices, faces, (-3.35, -0.31, 1.60), 0.28, 0.08)
    details.append(
        create_mesh_object(
            asset,
            "Gate_Logo_Placeholder",
            vertices,
            faces,
            name_board,
            materials["Gate_Roof_Highlight"],
            0.03,
        )
    )

    vertices, faces = [], []
    for y in (-0.82, -0.55, -0.28, 0.28, 0.55, 0.82):
        surface_z = 3.0 - 0.45 * abs(y)
        append_box(vertices, faces, (4.0, y, surface_z + 0.012), (1.84, 0.10, 0.055))
    append_box(vertices, faces, (4.0, 0.0, 2.965), (1.84, 0.12, 0.07))
    details.append(
        create_mesh_object(
            asset,
            "Gate_Roof_Tile_Layers",
            vertices,
            faces,
            roof,
            materials["Gate_Roof_Highlight"],
            0.05,
        )
    )

    vertices, faces = [], []
    append_box(vertices, faces, (3.64, -0.80, 1.25), (0.42, 0.045, 1.50))
    append_box(vertices, faces, (4.35, -0.79, 1.46), (0.48, 0.045, 0.66))
    append_box(vertices, faces, (4.915, 0.18, 1.48), (0.045, 0.88, 0.72))
    details.append(
        create_mesh_object(
            asset, "Gate_Booth_Glass", vertices, faces, booth, materials["Gate_Glass_Cyan"], 0.03
        )
    )

    vertices, faces = [], []
    metal_points = (
        (0.67, -0.145, 2.30),
        (1.93, -0.145, 2.30),
        (0.82, -0.145, 1.25),
        (1.14, -0.145, 1.25),
        (1.46, -0.145, 1.25),
        (1.78, -0.145, 1.25),
        (0.67, -0.145, 0.20),
        (1.93, -0.145, 0.20),
    )
    for point in metal_points:
        append_uv_sphere(vertices, faces, point, 0.07)
    details.append(
        create_mesh_object(
            asset,
            "Gate_Metal_Details",
            vertices,
            faces,
            barrier,
            materials["Gate_Roof_Highlight"],
            0.03,
        )
    )

    vertices, faces = [], []
    append_box(vertices, faces, (2.55, -0.825, 1.72), (0.50, 0.05, 0.07))
    append_box(vertices, faces, (2.55, -0.825, 1.38), (0.50, 0.05, 0.07))
    append_box(vertices, faces, (2.55, -0.825, 0.70), (0.18, 0.05, 0.09))
    details.append(
        create_mesh_object(
            asset,
            "Gate_Wood_Sign_Details",
            vertices,
            faces,
            sign_post,
            materials["Gate_Warm_Wood"],
            0.03,
        )
    )

    return details


def configure_and_render() -> None:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 650
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "paint.sl"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.display.shading.curvature_ridge_factor = 1.35
    scene.display.shading.curvature_valley_factor = 1.10
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.035, 0.055, 0.085)
    scene.display.shading.show_specular_highlight = True

    cameras = {
        "front": bpy.data.objects["CampusGate_Camera_Front"],
        "45deg": bpy.data.objects["CampusGate_Camera_45deg"],
        "top": bpy.data.objects["CampusGate_Camera_Top"],
    }
    cameras["front"].data.ortho_scale = 11.2
    cameras["45deg"].data.ortho_scale = 11.6
    cameras["top"].data.ortho_scale = 11.6
    scene[PREVIEW_TIMESTAMP_KEY] = time.time()
    for label, camera in cameras.items():
        scene.camera = camera
        scene.render.filepath = str(PREVIEW_PATHS[label])
        bpy.ops.render.render(write_still=True)
    scene.camera = cameras["front"]
    scene.render.filepath = str(PREVIEW_PATHS["front"])


def main() -> None:
    if not PHASE1_PATH.is_file():
        raise RuntimeError(f"Phase 1 source is missing: {PHASE1_PATH}")
    PHASE2_PATH.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(PHASE1_PATH))

    scene = bpy.context.scene
    if (
        scene.unit_settings.system != "METRIC"
        or scene.unit_settings.scale_length != 1.0
        or scene.unit_settings.length_unit != "METERS"
    ):
        raise RuntimeError("Phase 1 source must use metric metres at scale 1.0")

    for item in tuple(bpy.data.materials):
        bpy.data.materials.remove(item)
    materials = {
        "Gate_Warm_Cream": material("Gate_Warm_Cream", "#F1DBB8", 0.82),
        "Gate_Warm_Beige": material("Gate_Warm_Beige", "#E4C985", 0.80),
        "Gate_Roof_Blue": material("Gate_Roof_Blue", "#5576AF", 0.68),
        "Gate_Roof_Highlight": material("Gate_Roof_Highlight", "#6B8CC7", 0.64),
        "Gate_Glass_Cyan": material("Gate_Glass_Cyan", "#A7D8F0", 0.36),
        "Gate_Warm_Wood": material("Gate_Warm_Wood", "#A96B35", 0.82),
    }

    primary_materials = {
        "Left_Pillar": "Gate_Warm_Cream",
        "Right_Pillar": "Gate_Warm_Cream",
        "Top_Beam": "Gate_Warm_Beige",
        "Gate_Roof": "Gate_Roof_Blue",
        "Gate_Name_Board": "Gate_Warm_Cream",
        "Gate_Security_Booth": "Gate_Warm_Cream",
        "Gate_Folding_Barrier": "Gate_Roof_Blue",
        "Flower_Bed_Left": "Gate_Warm_Beige",
        "Flower_Bed_Right": "Gate_Warm_Beige",
        "Sign_Post": "Gate_Warm_Wood",
    }
    primary_bevels = {
        "Left_Pillar": 0.08,
        "Right_Pillar": 0.08,
        "Top_Beam": 0.08,
        "Gate_Name_Board": 0.08,
        "Gate_Security_Booth": 0.08,
        "Flower_Bed_Left": 0.08,
        "Flower_Bed_Right": 0.08,
        "Gate_Roof": 0.05,
        "Gate_Folding_Barrier": 0.03,
        "Sign_Post": 0.03,
    }
    for name, material_name in primary_materials.items():
        obj = bpy.data.objects[name]
        assign_material(obj, materials[material_name])
        set_bevel(obj, primary_bevels[name])

    asset = bpy.data.collections["CampusGate_Asset"]
    details = create_details(asset, materials)
    bpy.context.view_layer.update()
    configure_and_render()
    bpy.ops.wm.save_as_mainfile(filepath=str(PHASE2_PATH))
    print(
        "CAMPUS_GATE_PHASE2_REFINED "
        f"blend={PHASE2_PATH} "
        f"details={','.join(sorted(obj.name for obj in details))} "
        f"previews={','.join(str(path) for path in PREVIEW_PATHS.values())}"
    )


if __name__ == "__main__":
    main()
