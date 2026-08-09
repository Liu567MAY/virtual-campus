"""Create the Lequn Building Phase 1 approval graybox and four previews."""

from __future__ import annotations

from pathlib import Path

import bpy
from mathutils import Vector


ASSET_ROOT = Path(__file__).resolve().parents[1]
BLEND_PATH = ASSET_ROOT / "blend" / "Lequn_Building_Phase1.blend"
PREVIEW_DIR = ASSET_ROOT / "exports" / "style_benchmark"
PREVIEWS = {
    "front": "lequn_phase1_front.png",
    "45deg": "lequn_phase1_45deg.png",
    "left": "lequn_phase1_left.png",
    "top": "lequn_phase1_top.png",
}

FRONT_Y = -6.0
MAIN_REAR_Y = 3.0
MAIN_SIZE = (16.0, 8.0, 11.2)
WING_SIZE = (5.0, 8.0, 7.4)
CONSERVATORY_SIZE = (6.0, 3.0, 8.0)
CONSERVATORY_CENTER_Y = 4.5
TOTAL_BOUNDS = (-13.0, -6.0, 0.0, 13.0, 6.0, 15.0)


def clear_scene() -> None:
    for obj in tuple(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in tuple(bpy.data.collections):
        bpy.data.collections.remove(collection)
    for datablocks in (bpy.data.meshes, bpy.data.cameras, bpy.data.lights, bpy.data.materials):
        for datablock in tuple(datablocks):
            datablocks.remove(datablock)


def make_material(name: str, color: tuple[float, float, float]) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    rgba = (*color, 1.0)
    material.diffuse_color = rgba
    shader = material.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = rgba
        shader.inputs["Roughness"].default_value = 0.82
    return material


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
            (start, start + 1, start + 2, start + 3),
            (start + 4, start + 7, start + 6, start + 5),
            (start, start + 4, start + 5, start + 1),
            (start + 1, start + 5, start + 6, start + 2),
            (start + 2, start + 6, start + 7, start + 3),
            (start + 3, start + 7, start + 4, start),
        ]
    )


def append_gable_along_x(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    bottom_z: float,
    eave_z: float,
    peak_z: float,
) -> None:
    center_y = (y_min + y_max) / 2.0
    profile = [
        (y_min, bottom_z),
        (y_min, eave_z),
        (center_y, peak_z),
        (y_max, eave_z),
        (y_max, bottom_z),
    ]
    start = len(vertices)
    vertices.extend((x_min, y, z) for y, z in profile)
    vertices.extend((x_max, y, z) for y, z in profile)
    faces.append(tuple(start + index for index in range(4, -1, -1)))
    faces.append(tuple(start + 5 + index for index in range(5)))
    for index in range(5):
        next_index = (index + 1) % 5
        faces.append((start + index, start + next_index, start + 5 + next_index, start + 5 + index))


def append_gable_along_y(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    bottom_z: float,
    eave_z: float,
    peak_z: float,
) -> None:
    center_x = (x_min + x_max) / 2.0
    profile = [
        (x_min, bottom_z),
        (x_min, eave_z),
        (center_x, peak_z),
        (x_max, eave_z),
        (x_max, bottom_z),
    ]
    start = len(vertices)
    vertices.extend((x, y_min, z) for x, z in profile)
    vertices.extend((x, y_max, z) for x, z in profile)
    faces.append(tuple(start + index for index in range(5)))
    faces.append(tuple(start + 5 + index for index in range(4, -1, -1)))
    for index in range(5):
        next_index = (index + 1) % 5
        faces.append((start + index, start + 5 + index, start + 5 + next_index, start + next_index))


def point_at(obj: bpy.types.Object, target: tuple[float, float, float]) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def build_phase_one() -> dict[str, bpy.types.Object]:
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "METERS"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False

    world = scene.world or bpy.data.worlds.new("Lequn_Preview_World")
    scene.world = world
    background = world.node_tree.nodes.get("Background")
    if background:
        background.inputs["Color"].default_value = (0.055, 0.075, 0.105, 1.0)
        background.inputs["Strength"].default_value = 0.35

    asset_collection = bpy.data.collections.new("Lequn_Building_Asset")
    scene.collection.children.link(asset_collection)
    rig_collection = bpy.data.collections.new("Lequn_Building_Preview_Rig")
    scene.collection.children.link(rig_collection)

    root = bpy.data.objects.new("Lequn_Root", None)
    asset_collection.objects.link(root)

    wall_material = make_material("lequn_blockout_wall", (0.68, 0.61, 0.50))
    roof_material = make_material("lequn_blockout_roof", (0.20, 0.35, 0.52))
    opening_material = make_material("lequn_blockout_opening", (0.18, 0.28, 0.36))
    conservatory_material = make_material("lequn_blockout_conservatory", (0.38, 0.57, 0.58))
    ground_material = make_material("lequn_blockout_ground", (0.34, 0.38, 0.34))
    shrub_material = make_material("lequn_blockout_shrub", (0.26, 0.43, 0.29))

    def create_mesh_object(
        name: str,
        vertices: list[tuple[float, float, float]],
        faces: list[tuple[int, ...]],
        material: bpy.types.Material,
        bevel_width: float,
        bevel_segments: int = 2,
    ) -> bpy.types.Object:
        mesh = bpy.data.meshes.new(f"{name}_mesh")
        mesh.from_pydata(vertices, [], faces)
        mesh.materials.append(material)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        asset_collection.objects.link(obj)
        obj.parent = root
        bevel = obj.modifiers.new("Lequn_Subtle_Bevel", "BEVEL")
        bevel.width = bevel_width
        bevel.segments = bevel_segments
        bevel.limit_method = "ANGLE"
        for polygon in mesh.polygons:
            polygon.use_smooth = True
        return obj

    objects: dict[str, bpy.types.Object] = {"root": root}

    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    append_box(vertices, faces, (0.0, -1.0, 5.6), MAIN_SIZE)
    objects["main"] = create_mesh_object("Lequn_MainBody", vertices, faces, wall_material, 0.05)

    for side, x in (("left", -10.5), ("right", 10.5)):
        vertices, faces = [], []
        append_box(vertices, faces, (x, -1.0, 3.7), WING_SIZE)
        name = "Lequn_LeftWing" if side == "left" else "Lequn_RightWing"
        objects[side] = create_mesh_object(name, vertices, faces, wall_material, 0.05)

    vertices, faces = [], []
    append_box(vertices, faces, (0.0, -5.5, 2.0), (4.2, 1.0, 4.0))
    append_box(vertices, faces, (0.0, -5.72, 3.55), (5.0, 0.56, 0.26))
    for z, depth, width in ((0.09, 0.82, 4.8), (0.20, 0.58, 4.5), (0.31, 0.34, 4.2)):
        append_box(vertices, faces, (0.0, FRONT_Y + depth / 2.0, z), (width, depth, 0.18))
    objects["entrance"] = create_mesh_object(
        "Lequn_Entrance_Block", vertices, faces, wall_material, 0.03
    )

    vertices, faces = [], []
    append_gable_along_x(vertices, faces, -8.25, 8.25, -5.25, 3.25, 11.0, 11.45, 15.0)
    objects["main_roof"] = create_mesh_object(
        "Lequn_Roof_Main", vertices, faces, roof_material, 0.04
    )

    for side, x_min, x_max in (("left_roof", -13.0, -8.0), ("right_roof", 8.0, 13.0)):
        vertices, faces = [], []
        append_gable_along_y(vertices, faces, x_min, x_max, -5.0, 3.0, 7.25, 7.65, 9.45)
        name = "Lequn_Roof_LeftWing" if side == "left_roof" else "Lequn_Roof_RightWing"
        objects[side] = create_mesh_object(name, vertices, faces, roof_material, 0.04)

    vertices, faces = [], []
    floor_levels = (1.8, 5.1, 8.4)
    for z in floor_levels:
        for x in (-5.4, -2.2, 2.2, 5.4):
            append_box(vertices, faces, (x, -5.0, z), (1.38, 0.12, 1.45))
        for x in (-5.4, 5.4):
            append_box(vertices, faces, (x, MAIN_REAR_Y, z), (1.38, 0.12, 1.45))
    for z in floor_levels[:2]:
        for x in (-11.5, -9.5, 9.5, 11.5):
            append_box(vertices, faces, (x, -5.0, z), (1.32, 0.12, 1.45))
            append_box(vertices, faces, (x, MAIN_REAR_Y, z), (1.32, 0.12, 1.45))
        for x in (-13.0, 13.0):
            for y in (-3.0, 0.0):
                append_box(vertices, faces, (x, y, z), (0.12, 1.34, 1.45))
    objects["windows"] = create_mesh_object(
        "Lequn_Window_Placeholder", vertices, faces, opening_material, 0.025, bevel_segments=1
    )

    vertices, faces = [], []
    for x in (-0.72, 0.72):
        append_box(vertices, faces, (x, -5.94, 1.25), (1.28, 0.12, 2.5))
    for x in (-12.94, 12.94):
        append_box(vertices, faces, (x, 0.9, 1.15), (0.12, 1.65, 2.3))
    objects["doors"] = create_mesh_object(
        "Lequn_Door_Placeholder", vertices, faces, opening_material, 0.025
    )

    vertices, faces = [], []
    append_box(vertices, faces, (0.0, CONSERVATORY_CENTER_Y, 0.15), (6.0, 3.0, 0.3))
    for x in (-2.92, 0.0, 2.92):
        for y in (3.08, 5.92):
            append_box(vertices, faces, (x, y, 3.3), (0.16, 0.16, 6.3))
    for z in (2.2, 4.25, 6.3):
        for y in (3.08, 5.92):
            append_box(vertices, faces, (0.0, y, z), (6.0, 0.16, 0.16))
    for x in (-2.92, 2.92):
        append_box(vertices, faces, (x, CONSERVATORY_CENTER_Y, 6.3), (0.16, 3.0, 0.16))
    append_gable_along_y(vertices, faces, -3.0, 3.0, 3.0, 6.0, 6.2, 6.5, 8.0)
    objects["conservatory"] = create_mesh_object(
        "Lequn_Conservatory_Block", vertices, faces, conservatory_material, 0.035
    )

    vertices, faces = [], []
    append_box(vertices, faces, (0.0, 0.0, -0.12), (26.0, 12.0, 0.24))
    objects["ground"] = create_mesh_object(
        "Lequn_Ground_Base", vertices, faces, ground_material, 0.04
    )

    vertices, faces = [], []
    for x in (-8.7, 8.7):
        append_box(vertices, faces, (x, -5.55, 0.36), (5.2, 0.62, 0.72))
    objects["shrubs"] = create_mesh_object(
        "Lequn_Shrub_Placeholder", vertices, faces, shrub_material, 0.04
    )

    preview_ground_vertices: list[tuple[float, float, float]] = []
    preview_ground_faces: list[tuple[int, ...]] = []
    append_box(preview_ground_vertices, preview_ground_faces, (0.0, 0.0, -0.32), (38.0, 30.0, 0.16))
    preview_ground_mesh = bpy.data.meshes.new("Lequn_Preview_Ground_mesh")
    preview_ground_mesh.from_pydata(preview_ground_vertices, [], preview_ground_faces)
    preview_ground_mesh.materials.append(make_material("lequn_preview_ground", (0.12, 0.16, 0.16)))
    preview_ground_mesh.update()
    preview_ground = bpy.data.objects.new("Lequn_Preview_Ground", preview_ground_mesh)
    rig_collection.objects.link(preview_ground)

    cameras = {
        "front": ((0.0, -35.0, 7.5), (0.0, 0.0, 7.5), 21.0),
        "45deg": ((28.0, 32.0, 24.0), (0.0, 0.0, 6.0), 27.0),
        "left": ((-35.0, 0.0, 7.5), (0.0, 0.0, 7.5), 21.0),
        "top": ((0.0, 0.0, 45.0), (0.0, 0.0, 0.0), 21.0),
    }
    for view, (location, target, ortho_scale) in cameras.items():
        camera_data = bpy.data.cameras.new(f"Lequn_Preview_Camera_{view}_Data")
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = ortho_scale
        camera = bpy.data.objects.new(f"Lequn_Preview_Camera_{view}", camera_data)
        rig_collection.objects.link(camera)
        camera.location = location
        point_at(camera, target)
        objects[f"camera_{view}"] = camera

    for name, location, energy, size in (
        ("Key", (-12.0, -15.0, 24.0), 1_450.0, 8.0),
        ("Fill", (14.0, 8.0, 16.0), 850.0, 7.0),
        ("Rim", (0.0, 13.0, 20.0), 1_050.0, 6.0),
    ):
        light_data = bpy.data.lights.new(f"Lequn_Preview_{name}_Data", "AREA")
        light_data.energy = energy
        light_data.shape = "DISK"
        light_data.size = size
        light = bpy.data.objects.new(f"Lequn_Preview_{name}", light_data)
        rig_collection.objects.link(light)
        light.location = location
        point_at(light, (0.0, 0.0, 5.0))

    bpy.context.view_layer.update()
    return objects


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_PATH.parent.mkdir(parents=True, exist_ok=True)
    objects = build_phase_one()
    for view, filename in PREVIEWS.items():
        bpy.context.scene.camera = objects[f"camera_{view}"]
        bpy.context.scene.render.filepath = str(PREVIEW_DIR / filename)
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    print(
        "LEQUN_BUILDING_PHASE1_CREATED "
        f"blend={BLEND_PATH} previews={len(PREVIEWS)} "
        "bounds_m=26x12x15 floors=3 front=-Y conservatory=rear_centered"
    )


if __name__ == "__main__":
    main()
