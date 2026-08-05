"""Create the modular campus-gate Phase 1 blockout and Workbench previews."""

from __future__ import annotations

import math
import time
from pathlib import Path

import bpy
from mathutils import Vector


SOURCE_ROOT = Path(__file__).resolve().parents[1]
BLEND_PATH = SOURCE_ROOT / "blend" / "Campus_Gate_Phase1.blend"
PREVIEW_DIR = SOURCE_ROOT / "exports" / "style_benchmark"
PREVIEW_PATHS = {
    "front": PREVIEW_DIR / "campus_gate_phase1_front.png",
    "45deg": PREVIEW_DIR / "campus_gate_phase1_45deg.png",
    "top": PREVIEW_DIR / "campus_gate_phase1_top.png",
}
PREVIEW_TIMESTAMP_KEY = "CampusGate_Preview_Generated_At"


def clear_scene() -> None:
    """Remove existing scene data without invoking a factory reset."""
    for obj in tuple(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in tuple(bpy.data.collections):
        bpy.data.collections.remove(collection)
    for mesh in tuple(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for material in tuple(bpy.data.materials):
        bpy.data.materials.remove(material)
    for camera in tuple(bpy.data.cameras):
        bpy.data.cameras.remove(camera)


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


def append_tapered_box(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    center_x: float,
    center_y: float,
    bottom_z: float,
    top_z: float,
    bottom_size: tuple[float, float],
    top_size: tuple[float, float],
) -> None:
    start = len(vertices)
    bottom_x, bottom_y = bottom_size
    top_x, top_y = top_size
    vertices.extend(
        [
            (center_x - bottom_x / 2.0, center_y - bottom_y / 2.0, bottom_z),
            (center_x + bottom_x / 2.0, center_y - bottom_y / 2.0, bottom_z),
            (center_x + bottom_x / 2.0, center_y + bottom_y / 2.0, bottom_z),
            (center_x - bottom_x / 2.0, center_y + bottom_y / 2.0, bottom_z),
            (center_x - top_x / 2.0, center_y - top_y / 2.0, top_z),
            (center_x + top_x / 2.0, center_y - top_y / 2.0, top_z),
            (center_x + top_x / 2.0, center_y + top_y / 2.0, top_z),
            (center_x - top_x / 2.0, center_y + top_y / 2.0, top_z),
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


def append_uv_sphere(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    center: tuple[float, float, float],
    radius: float,
    segments: int = 24,
    rings: int = 12,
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
            faces.append(
                (
                    lower + segment,
                    lower + next_segment,
                    upper + next_segment,
                    upper + segment,
                )
            )
    last_ring = ring_starts[-1]
    for segment in range(segments):
        next_segment = (segment + 1) % segments
        faces.append((top_index, last_ring + segment, last_ring + next_segment))


def append_pitched_roof(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    x_range: tuple[float, float],
    y_range: tuple[float, float],
    eave_z: float,
    ridge_z: float,
    thickness: float,
) -> None:
    x0, x1 = x_range
    y0, y1 = y_range
    lower_eave = eave_z - thickness
    lower_ridge = ridge_z - thickness
    start = len(vertices)
    vertices.extend(
        [
            (x0, y0, eave_z),
            (x1, y0, eave_z),
            (x1, 0.0, ridge_z),
            (x0, 0.0, ridge_z),
            (x0, y1, eave_z),
            (x1, y1, eave_z),
            (x0, y0, lower_eave),
            (x1, y0, lower_eave),
            (x1, 0.0, lower_ridge),
            (x0, 0.0, lower_ridge),
            (x0, y1, lower_eave),
            (x1, y1, lower_eave),
        ]
    )
    faces.extend(
        [
            (start, start + 1, start + 2, start + 3),
            (start + 3, start + 2, start + 5, start + 4),
            (start + 6, start + 9, start + 8, start + 7),
            (start + 9, start + 10, start + 11, start + 8),
            (start, start + 6, start + 7, start + 1),
            (start + 4, start + 5, start + 11, start + 10),
            (start, start + 3, start + 9, start + 6),
            (start + 3, start + 4, start + 10, start + 9),
            (start + 1, start + 7, start + 8, start + 2),
            (start + 2, start + 8, start + 11, start + 5),
        ]
    )


def append_xz_strut(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    start_point: tuple[float, float],
    end_point: tuple[float, float],
    width: float,
    depth: float,
) -> None:
    x0, z0 = start_point
    x1, z1 = end_point
    dx, dz = x1 - x0, z1 - z0
    length = math.hypot(dx, dz)
    px, pz = -dz / length * width / 2.0, dx / length * width / 2.0
    start = len(vertices)
    vertices.extend(
        [
            (x0 + px, -depth / 2.0, z0 + pz),
            (x1 + px, -depth / 2.0, z1 + pz),
            (x1 - px, -depth / 2.0, z1 - pz),
            (x0 - px, -depth / 2.0, z0 - pz),
            (x0 + px, depth / 2.0, z0 + pz),
            (x1 + px, depth / 2.0, z1 + pz),
            (x1 - px, depth / 2.0, z1 - pz),
            (x0 - px, depth / 2.0, z0 - pz),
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


def mark_structural_edges_sharp(mesh: bpy.types.Mesh, angle_threshold: float) -> None:
    """Split normals only at structural corners while keeping faces smooth."""
    polygon_normals: dict[tuple[int, int], list[Vector]] = {}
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
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mark_structural_edges_sharp(mesh, math.radians(60.0))
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = parent
    bevel = obj.modifiers.new("Soft_0_05m_Bevel", "BEVEL")
    bevel.width = 0.05
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(60.0)
    return obj


def pillar_geometry(center_x: float) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    append_box(vertices, faces, (center_x, 0.0, 0.225), (1.0, 0.95, 0.45))
    append_tapered_box(vertices, faces, center_x, 0.0, 0.45, 3.97, (0.78, 0.72), (0.66, 0.62))
    append_box(vertices, faces, (center_x, 0.0, 4.145), (0.92, 0.82, 0.35))
    append_uv_sphere(vertices, faces, (center_x, 0.0, 4.70), 0.3)
    return vertices, faces


def build_gate() -> tuple[bpy.types.Collection, dict[str, bpy.types.Object]]:
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 650
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (0.62, 0.62, 0.62)
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.035, 0.045, 0.06)

    asset_collection = bpy.data.collections.new("CampusGate_Asset")
    scene.collection.children.link(asset_collection)
    rig_collection = bpy.data.collections.new("CampusGate_Preview_Rig")
    scene.collection.children.link(rig_collection)

    root = bpy.data.objects.new("Gate_Root", None)
    asset_collection.objects.link(root)
    frame = bpy.data.objects.new("Gate_Main_Frame", None)
    asset_collection.objects.link(frame)
    frame.parent = root

    modules: dict[str, bpy.types.Object] = {}

    for name, center_x in (("Left_Pillar", -4.5), ("Right_Pillar", 2.5)):
        vertices, faces = pillar_geometry(center_x)
        modules[name] = create_mesh_object(asset_collection, name, vertices, faces, frame)

    vertices, faces = [], []
    append_box(vertices, faces, (-1.0, 0.0, 3.55), (6.0, 0.64, 0.48))
    modules["Top_Beam"] = create_mesh_object(asset_collection, "Top_Beam", vertices, faces, frame)

    vertices, faces = [], []
    append_box(vertices, faces, (-1.7, 0.0, 1.6), (4.6, 0.36, 2.6))
    modules["Gate_Name_Board"] = create_mesh_object(asset_collection, "Gate_Name_Board", vertices, faces, root)

    vertices, faces = [], []
    # Roofless booth shell: front frame leaves a recessed doorway and window-region volume readable.
    append_box(vertices, faces, (4.0, 0.0, 0.1), (2.0, 2.0, 0.2))
    append_box(vertices, faces, (4.0, 0.74, 1.3), (1.8, 0.22, 2.4))
    append_box(vertices, faces, (3.2, 0.0, 1.3), (0.2, 1.7, 2.4))
    append_box(vertices, faces, (4.8, 0.0, 1.3), (0.2, 1.7, 2.4))
    append_box(vertices, faces, (4.0, -0.88, 2.33), (1.8, 0.16, 0.34))
    append_box(vertices, faces, (3.98, -0.88, 1.25), (0.12, 0.16, 1.82))
    append_box(vertices, faces, (3.64, -0.70, 1.22), (0.52, 0.16, 1.72))
    append_box(vertices, faces, (4.35, -0.70, 1.46), (0.58, 0.14, 0.78))
    modules["Gate_Security_Booth"] = create_mesh_object(
        asset_collection, "Gate_Security_Booth", vertices, faces, root
    )

    vertices, faces = [], []
    append_pitched_roof(vertices, faces, (3.0, 5.0), (-1.0, 1.0), 2.55, 3.0, 0.13)
    modules["Gate_Roof"] = create_mesh_object(asset_collection, "Gate_Roof", vertices, faces, root)

    vertices, faces = [], []
    append_box(vertices, faces, (0.65, 0.0, 1.25), (0.1, 0.22, 2.1))
    append_box(vertices, faces, (1.95, 0.0, 1.25), (0.1, 0.22, 2.1))
    panel_edges = (0.70, 1.30, 1.90)
    for x0, x1 in zip(panel_edges, panel_edges[1:]):
        append_xz_strut(vertices, faces, (x0, 0.5), (x1, 2.0), 0.075, 0.18)
        append_xz_strut(vertices, faces, (x0, 2.0), (x1, 0.5), 0.075, 0.18)
    modules["Gate_Folding_Barrier"] = create_mesh_object(
        asset_collection, "Gate_Folding_Barrier", vertices, faces, root
    )

    for name, center_x in (("Flower_Bed_Left", -3.15), ("Flower_Bed_Right", -1.25)):
        vertices, faces = [], []
        append_box(vertices, faces, (center_x, -0.7, 0.2), (1.25, 0.48, 0.4))
        modules[name] = create_mesh_object(asset_collection, name, vertices, faces, root)

    vertices, faces = [], []
    append_box(vertices, faces, (2.55, -0.72, 0.75), (0.12, 0.12, 1.5))
    append_box(vertices, faces, (2.55, -0.72, 1.55), (0.62, 0.16, 0.48))
    modules["Sign_Post"] = create_mesh_object(asset_collection, "Sign_Post", vertices, faces, root)

    return rig_collection, modules


def create_preview_camera(
    rig_collection: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float] | None,
    orthographic_scale: float,
) -> bpy.types.Object:
    camera_data = bpy.data.cameras.new(f"{name}_Data")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = orthographic_scale
    camera = bpy.data.objects.new(name, camera_data)
    rig_collection.objects.link(camera)
    camera.location = location
    if target is None:
        camera.rotation_euler = (0.0, 0.0, 0.0)
    else:
        camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    return camera


def render_previews(rig_collection: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    scene = bpy.context.scene
    cameras = {
        "front": create_preview_camera(
            rig_collection,
            "CampusGate_Camera_Front",
            (0.0, -18.0, 3.0),
            (0.0, 0.0, 2.45),
            11.4,
        ),
        "45deg": create_preview_camera(
            rig_collection,
            "CampusGate_Camera_45deg",
            (11.0, -15.0, 8.0),
            (0.0, 0.0, 2.35),
            11.8,
        ),
        "top": create_preview_camera(
            rig_collection,
            "CampusGate_Camera_Top",
            (0.0, 0.0, 18.0),
            None,
            11.8,
        ),
    }
    scene[PREVIEW_TIMESTAMP_KEY] = time.time()
    for label, camera in cameras.items():
        scene.camera = camera
        scene.render.filepath = str(PREVIEW_PATHS[label])
        bpy.ops.render.render(write_still=True)
    scene.camera = cameras["front"]
    scene.render.filepath = str(PREVIEW_PATHS["front"])
    return cameras


def main() -> None:
    BLEND_PATH.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    rig_collection, modules = build_gate()
    cameras = render_previews(rig_collection)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    print(
        "CAMPUS_GATE_PHASE1_CREATED "
        f"blend={BLEND_PATH} "
        f"modules={','.join(sorted(modules))} "
        f"previews={','.join(PREVIEW_PATHS)} "
        f"cameras={','.join(camera.name for camera in cameras.values())}"
    )


if __name__ == "__main__":
    main()
