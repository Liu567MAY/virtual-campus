from dataclasses import FrozenInstanceError
import math
from pathlib import Path
import sys
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from asset_types import MeshPrimitive, parse_hex_color
from road_generator import (
    RoadConnection,
    RoadNetwork,
    RoadNode,
    RoadSegment,
    road_connections,
    road_primitives,
)
from terrain_generator import TerrainConfig, terrain_primitives


class TerrainAndRoadTest(unittest.TestCase):
    def test_terrain_output_has_y_up_dimensions_elevations_and_colors(self):
        config = TerrainConfig(
            name="campus_base",
            width=120.0,
            length=100.0,
            water_width=24.0,
            water_length=18.0,
            water_position=(-30.0, 22.0),
            ground_color="#8a6f4d",
            grass_color="#5f9f55",
            water_color="#55a9c9",
        )

        base, grass, water = terrain_primitives(config)

        self.assertEqual(
            [primitive.name for primitive in (base, grass, water)],
            ["geo_campus_base", "geo_campus_base_grass", "geo_campus_base_water"],
        )
        self.assertEqual(base.dimensions, (120.0, 0.2, 100.0))
        self.assertEqual(base.location, (0.0, -0.1, 0.0))
        self.assertEqual(grass.dimensions, (120.0, 0.04, 100.0))
        self.assertEqual(grass.location, (0.0, 0.02, 0.0))
        self.assertEqual(water.dimensions, (24.0, 0.05, 18.0))
        self.assertEqual(water.location, (-30.0, 0.055, 22.0))
        self.assertEqual(base.color, parse_hex_color("#8a6f4d"))
        self.assertEqual(grass.color, parse_hex_color("#5f9f55"))
        self.assertEqual(water.color, parse_hex_color("#55a9c9"))

    def test_terrain_accepts_water_touching_terrain_boundary(self):
        config = TerrainConfig(
            name="campus_base",
            width=100.0,
            length=80.0,
            water_width=20.0,
            water_length=10.0,
            water_position=(40.0, -35.0),
        )

        self.assertEqual(terrain_primitives(config)[2].location, (40.0, 0.055, -35.0))

    def test_terrain_rejects_invalid_names_dimensions_colors_and_water_bounds(self):
        invalid_dimensions = (
            {"width": 0.0},
            {"length": -1.0},
            {"water_width": math.inf},
            {"water_length": math.nan},
        )
        for values in invalid_dimensions:
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    TerrainConfig(**values)
        for values in (
            {"name": "Campus Base"},
            {"ground_color": "brown"},
            {"water_position": (math.inf, 0.0)},
            {"water_position": (0.0, math.nan)},
            {"water_width": 30.0, "water_position": (50.0, 0.0)},
        ):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    TerrainConfig(**values)

    def test_terrain_config_is_immutable(self):
        config = TerrainConfig()
        with self.assertRaises(FrozenInstanceError):
            config.width = 1.0

    def test_road_primitives_follow_segment_order_and_build_y_up_meshes(self):
        network = RoadNetwork(
            name="campus_roads",
            nodes=(
                RoadNode("west_gate", (-10.0, 0.0, 0.0)),
                RoadNode("library", (10.0, 0.0, 0.0)),
                RoadNode("north_gate", (10.0, 0.0, 20.0)),
            ),
            segments=(
                RoadSegment("west_to_library", "west_gate", "library", width=4.0),
                RoadSegment(
                    "library_to_north",
                    "library",
                    "north_gate",
                    width=6.0,
                    thickness=0.2,
                    elevation=0.3,
                    color="#112233",
                ),
            ),
        )

        primitives = road_primitives(network)

        self.assertTrue(all(isinstance(primitive, MeshPrimitive) for primitive in primitives))
        self.assertEqual(
            [primitive.name for primitive in primitives],
            ["geo_west_to_library", "geo_library_to_north"],
        )
        first, second = primitives
        self.assertEqual(first.location, (0.0, 0.0, 0.0))
        self.assertEqual(first.vertices[:4], (
            (-10.0, 0.1, 2.0), (-10.0, 0.1, -2.0),
            (10.0, 0.1, -2.0), (10.0, 0.1, 2.0),
        ))
        self.assertEqual(first.vertices[4:], (
            (-10.0, 0.22, 2.0), (-10.0, 0.22, -2.0),
            (10.0, 0.22, -2.0), (10.0, 0.22, 2.0),
        ))
        self.assertEqual(second.vertices[:4], (
            (7.0, 0.3, 0.0), (13.0, 0.3, 0.0),
            (13.0, 0.3, 20.0), (7.0, 0.3, 20.0),
        ))
        self.assertEqual(second.vertices[4:], (
            (7.0, 0.5, 0.0), (13.0, 0.5, 0.0),
            (13.0, 0.5, 20.0), (7.0, 0.5, 20.0),
        ))
        self.assertEqual(len(first.faces), 6)
        for primitive in primitives:
            prism_center = tuple(
                sum(vertex[axis] for vertex in primitive.vertices) / len(primitive.vertices)
                for axis in range(3)
            )
            for face in primitive.faces:
                face_center = tuple(
                    sum(primitive.vertices[index][axis] for index in face) / len(face)
                    for axis in range(3)
                )
                first_vertex, second_vertex, third_vertex = (
                    primitive.vertices[index] for index in face[:3]
                )
                first_edge = tuple(
                    second_vertex[axis] - first_vertex[axis] for axis in range(3)
                )
                second_edge = tuple(
                    third_vertex[axis] - first_vertex[axis] for axis in range(3)
                )
                face_normal = (
                    first_edge[1] * second_edge[2] - first_edge[2] * second_edge[1],
                    first_edge[2] * second_edge[0] - first_edge[0] * second_edge[2],
                    first_edge[0] * second_edge[1] - first_edge[1] * second_edge[0],
                )
                center_to_face = tuple(
                    face_center[axis] - prism_center[axis] for axis in range(3)
                )
                self.assertGreater(
                    sum(
                        face_normal[axis] * center_to_face[axis]
                        for axis in range(3)
                    ),
                    0.0,
                )
        self.assertEqual(second.color, parse_hex_color("#112233"))

    def test_road_rejects_finite_inputs_that_overflow_derived_geometry(self):
        overflow_length_nodes = (
            RoadNode("west", (-1e308, 0.0, 0.0)),
            RoadNode("east", (1e308, 0.0, 0.0)),
        )
        with self.assertRaises(ValueError):
            RoadNetwork(
                "overflow_length",
                overflow_length_nodes,
                (RoadSegment("west_to_east", "west", "east", 1.0),),
            )

        normal_nodes = (
            RoadNode("low", (0.0, 0.0, 0.0)),
            RoadNode("high", (10.0, 0.0, 0.0)),
        )
        with self.assertRaises(ValueError):
            RoadNetwork(
                "overflow_height",
                normal_nodes,
                (RoadSegment("low_to_high", "low", "high", 1.0, 1e308, 1e308),),
            )

        normal_network = RoadNetwork(
            "finite_geometry",
            normal_nodes,
            (RoadSegment("finite_road", "low", "high", 1.0),),
        )
        self.assertTrue(
            all(math.isfinite(value) for primitive in road_primitives(normal_network) for vertex in primitive.vertices for value in vertex)
        )

    def test_road_connections_preserve_nodes_and_sort_neighbours(self):
        network = RoadNetwork(
            name="connections",
            nodes=(
                RoadNode("center", (0.0, 0.0, 0.0)),
                RoadNode("zebra", (10.0, 0.0, 0.0)),
                RoadNode("alpha", (0.0, 0.0, 10.0)),
                RoadNode("isolated", (20.0, 0.0, 20.0)),
            ),
            segments=(
                RoadSegment("center_to_zebra", "center", "zebra", 4.0),
                RoadSegment("alpha_to_center", "alpha", "center", 4.0),
            ),
        )

        connections = road_connections(network)

        self.assertEqual(
            connections,
            (
                RoadConnection("center", ("alpha", "zebra")),
                RoadConnection("zebra", ("center",)),
                RoadConnection("alpha", ("center",)),
                RoadConnection("isolated", ()),
            ),
        )

    def test_road_data_classes_are_immutable(self):
        node = RoadNode("node", (0.0, 0.0, 0.0))
        segment = RoadSegment("segment", "node", "other", 1.0)
        network = RoadNetwork(
            "network",
            (node, RoadNode("other", (1.0, 0.0, 0.0))),
            (segment,),
        )
        connection = road_connections(network)[0]
        for value, attribute in (
            (node, "name"), (segment, "width"), (network, "nodes"), (connection, "node_name"),
        ):
            with self.subTest(value=value):
                with self.assertRaises(FrozenInstanceError):
                    setattr(value, attribute, None)

    def test_road_connection_requires_snake_case_sorted_tuple_neighbours(self):
        for node_name, neighbours in (
            ("Bad Node", ()),
            ("node", ["alpha"]),
            ("node", ("zebra", "alpha")),
            ("node", ("alpha", "alpha")),
            ("node", ("node",)),
        ):
            with self.subTest(node_name=node_name, neighbours=neighbours):
                with self.assertRaises(ValueError):
                    RoadConnection(node_name, neighbours)

    def test_road_rejects_invalid_nodes_segments_and_networks(self):
        invalid_node_positions = ((math.inf, 0.0, 0.0), (0.0, math.nan, 0.0))
        for position in invalid_node_positions:
            with self.subTest(position=position):
                with self.assertRaises(ValueError):
                    RoadNode("node", position)
        with self.assertRaises(ValueError):
            RoadNode("Bad Node", (0.0, 0.0, 0.0))
        for values in (
            {"name": "bad name", "start_node": "a", "end_node": "b", "width": 1.0},
            {"name": "road", "start_node": "a", "end_node": "b", "width": 0.0},
            {"name": "road", "start_node": "a", "end_node": "b", "width": math.inf},
            {"name": "road", "start_node": "a", "end_node": "b", "width": 1.0, "thickness": -0.1},
            {"name": "road", "start_node": "a", "end_node": "b", "width": 1.0, "elevation": math.nan},
            {"name": "road", "start_node": "a", "end_node": "b", "width": 1.0, "color": "grey"},
        ):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    RoadSegment(**values)

        nodes = (RoadNode("a", (0.0, 0.0, 0.0)), RoadNode("b", (1.0, 0.0, 0.0)))
        invalid_networks = (
            ((), ()),
            (nodes, ()),
            ((nodes[0], nodes[0]), ()),
            (nodes, (RoadSegment("missing", "a", "missing", 1.0),)),
            (nodes, (RoadSegment("self", "a", "a", 1.0),)),
            ((nodes[0], RoadNode("b", (0.0, 1.0, 0.0))), (RoadSegment("vertical", "a", "b", 1.0),)),
            (nodes, (
                RoadSegment("first", "a", "b", 1.0),
                RoadSegment("reverse", "b", "a", 1.0),
            )),
            (nodes, (RoadSegment("same", "a", "b", 1.0), RoadSegment("same", "a", "b", 1.0))),
        )
        for network_nodes, segments in invalid_networks:
            with self.subTest(nodes=network_nodes, segments=segments):
                with self.assertRaises(ValueError):
                    RoadNetwork("network", network_nodes, segments)
        with self.assertRaises(ValueError):
            RoadNetwork("Bad Network", nodes, (RoadSegment("road", "a", "b", 1.0),))


if __name__ == "__main__":
    unittest.main()
