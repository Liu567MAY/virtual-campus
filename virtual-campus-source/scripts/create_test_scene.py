"""Build and verify a representative Z-up Blender test scene."""

from pathlib import Path
import re
import sys


SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from blender_helpers import BlenderSceneBuilder, y_up_dimensions_to_z_up
from building_generator import generate_building
from road_generator import RoadNetwork, RoadNode, RoadSegment, road_primitives
from terrain_generator import TerrainConfig, terrain_primitives


SNAKE_CASE = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")


def _same_rgba(left, right) -> bool:
    return all(abs(left[index] - right[index]) < 1e-6 for index in range(4))


def _assert_scene(
    builder: BlenderSceneBuilder,
    expected_names: set[str],
    expected_colors: dict[str, tuple[float, float, float, float]],
    terrain_dimensions: tuple[float, float, float],
) -> None:
    bpy = builder.bpy
    scene = bpy.context.scene
    assert scene.unit_settings.system == "METRIC"
    assert scene.unit_settings.scale_length == 1.0
    assert scene.unit_settings.length_unit == "METERS"
    assert set(bpy.data.objects.keys()) == expected_names
    assert {collection.name for collection in bpy.data.collections} == {"terrain", "roads", "buildings"}

    terrain = bpy.data.objects["geo_campus_base"]
    assert tuple(round(value, 6) for value in terrain.dimensions) == terrain_dimensions
    for obj in bpy.data.objects:
        assert obj.type == "MESH"
        assert obj["asset_name"] == obj.name
        assert SNAKE_CASE.fullmatch(obj.name)
        assert len(obj.data.materials) == 1
        material = obj.data.materials[0]
        nodes = tuple(material.node_tree.nodes)
        assert len(nodes) == 2
        assert {node.type for node in nodes} == {"BSDF_PRINCIPLED", "OUTPUT_MATERIAL"}
        principled = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
        output = next(node for node in nodes if node.type == "OUTPUT_MATERIAL")
        assert len(material.node_tree.links) == 1
        assert material.node_tree.links[0].from_node == principled
        assert material.node_tree.links[0].to_node == output
        assert _same_rgba(material.diffuse_color, expected_colors[obj.name])
        assert _same_rgba(principled.inputs["Base Color"].default_value, expected_colors[obj.name])


def main() -> None:
    builder = BlenderSceneBuilder()
    builder.initialize_scene()

    terrain = terrain_primitives(TerrainConfig())
    for primitive in terrain:
        builder.add_primitive(primitive, "terrain")

    network = RoadNetwork(
        name="campus_roads",
        nodes=(
            RoadNode("west_gate", (-20.0, 0.0, 0.0)),
            RoadNode("library", (20.0, 0.0, 0.0)),
        ),
        segments=(RoadSegment("west_to_library", "west_gate", "library", width=5.0),),
    )
    for primitive in road_primitives(network):
        builder.add_primitive(primitive, "roads")

    teaching_building = generate_building(
        "teaching_building", 30.0, 50.0, 18.0, position=(15.0, 0.1, -20.0), roof_type="pitched"
    )
    for primitive in (teaching_building.body, teaching_building.roof):
        builder.add_primitive(primitive, "buildings")

    expected_names = {
        "geo_campus_base",
        "geo_campus_base_grass",
        "geo_campus_base_water",
        "geo_west_to_library",
        "geo_teaching_building_body",
        "roof_teaching_building",
    }
    expected_colors = {
        primitive.name: primitive.color
        for primitive in (*terrain, *road_primitives(network), teaching_building.body, teaching_building.roof)
    }
    _assert_scene(
        builder,
        expected_names,
        expected_colors,
        y_up_dimensions_to_z_up(terrain[0].dimensions),
    )
    builder.save_blend(SCRIPTS_DIR.parent / "blend" / "test_scene.blend")
    print("BLENDER_TEST_SCENE_OK")


if __name__ == "__main__":
    main()
