from dataclasses import FrozenInstanceError
import math
from pathlib import Path
import sys
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from asset_types import MeshPrimitive, parse_hex_color
from building_generator import BuildingPrimitive, generate_building


def _subtract(left, right):
    return tuple(left[index] - right[index] for index in range(3))


def _cross(left, right):
    return (
        left[1] * right[2] - left[2] * right[1],
        left[2] * right[0] - left[0] * right[2],
        left[0] * right[1] - left[1] * right[0],
    )


def _dot(left, right):
    return sum(left[index] * right[index] for index in range(3))


def _face_normal(vertices, face):
    base = vertices[face[0]]
    return _cross(_subtract(vertices[face[1]], base), _subtract(vertices[face[2]], base))


class BuildingGeneratorTest(unittest.TestCase):
    def test_flat_building_has_local_y_up_body_and_roof_plane(self):
        building = generate_building(
            "library", 50.0, 80.0, 30.0, (10.0, 2.0, -5.0), "#ead9b9"
        )

        self.assertIsInstance(building, BuildingPrimitive)
        self.assertEqual(building.name, "library")
        self.assertEqual(building.dimensions, (50.0, 30.0, 80.0))
        self.assertEqual(building.position, (10.0, 2.0, -5.0))
        self.assertEqual(building.color, parse_hex_color("#ead9b9"))
        self.assertEqual(building.roof_type, "flat")
        self.assertIsInstance(building.body, MeshPrimitive)
        self.assertEqual(building.body.name, "geo_library_body")
        self.assertEqual(building.body.location, building.position)
        self.assertEqual(building.body.vertices, (
            (-25.0, 0.0, -40.0), (25.0, 0.0, -40.0),
            (25.0, 0.0, 40.0), (-25.0, 0.0, 40.0),
            (-25.0, 30.0, -40.0), (25.0, 30.0, -40.0),
            (25.0, 30.0, 40.0), (-25.0, 30.0, 40.0),
        ))
        self.assertEqual(building.roof.name, "roof_library")
        self.assertEqual(building.roof.location, building.position)
        self.assertEqual(building.roof.vertices, (
            (-25.0, 30.0, -40.0), (25.0, 30.0, -40.0),
            (25.0, 30.0, 40.0), (-25.0, 30.0, 40.0),
        ))
        self.assertEqual(building.roof.faces, ((0, 3, 2, 1),))

    def test_pitched_roof_has_z_direction_ridge_and_deterministic_rise(self):
        building = generate_building("teaching_building", 30.0, 50.0, 18.0, roof_type="pitched")

        self.assertEqual(building.roof.vertices, (
            (-15.0, 18.0, -25.0), (15.0, 18.0, -25.0),
            (15.0, 18.0, 25.0), (-15.0, 18.0, 25.0),
            (0.0, 25.5, -25.0), (0.0, 25.5, 25.0),
        ))
        self.assertEqual(building.roof.faces, (
            (0, 3, 5, 4), (1, 4, 5, 2), (0, 4, 1), (3, 2, 5),
        ))
        self.assertEqual(len(building.roof.vertices), 6)
        self.assertEqual(building.roof.vertices[4][0], building.roof.vertices[5][0])
        self.assertNotEqual(building.roof.vertices[4][2], building.roof.vertices[5][2])
        self.assertEqual(building.roof.vertices[4][1] - 18.0, 7.5)

    def test_body_faces_are_coplanar_and_oriented_outward(self):
        building = generate_building("library", 30.0, 50.0, 18.0)
        body_center = (0.0, 9.0, 0.0)

        for face in building.body.faces:
            normal = _face_normal(building.body.vertices, face)
            base = building.body.vertices[face[0]]
            self.assertNotEqual(normal, (0.0, 0.0, 0.0))
            for index in face[3:]:
                self.assertAlmostEqual(
                    _dot(normal, _subtract(building.body.vertices[index], base)), 0.0
                )
            face_center = tuple(
                sum(building.body.vertices[index][axis] for index in face) / len(face)
                for axis in range(3)
            )
            self.assertGreater(_dot(normal, _subtract(face_center, body_center)), 0.0)

    def test_flat_roof_normal_points_upward(self):
        roof = generate_building("library", 30.0, 50.0, 18.0).roof
        normal = _face_normal(roof.vertices, roof.faces[0])

        self.assertEqual(normal[0], 0.0)
        self.assertGreater(normal[1], 0.0)
        self.assertEqual(normal[2], 0.0)

    def test_pitched_roof_faces_are_coplanar_and_outward(self):
        roof = generate_building("teaching_building", 30.0, 50.0, 18.0, roof_type="pitched").roof

        normals = []
        for face in roof.faces:
            normal = _face_normal(roof.vertices, face)
            base = roof.vertices[face[0]]
            normals.append(normal)
            self.assertNotEqual(normal, (0.0, 0.0, 0.0))
            for index in face[3:]:
                self.assertAlmostEqual(
                    _dot(normal, _subtract(roof.vertices[index], base)), 0.0
                )

        self.assertGreater(normals[0][1], 0.0)
        self.assertGreater(normals[1][1], 0.0)
        self.assertLess(normals[2][2], 0.0)
        self.assertGreater(normals[3][2], 0.0)

    def test_representative_valid_names(self):
        for name in ("library", "teaching_building", "dormitory", "canteen"):
            with self.subTest(name=name):
                self.assertEqual(generate_building(name, 1.0, 2.0, 3.0).name, name)

    def test_rejects_invalid_names_dimensions_colors_and_roofs(self):
        for name in ("Library", "teaching building", "building-01", 1):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    generate_building(name, 1.0, 2.0, 3.0)
        for dimensions in (
            (0.0, 2.0, 3.0), (1.0, -2.0, 3.0), (1.0, 2.0, 0.0),
            (True, 2.0, 3.0), (1.0, math.nan, 3.0), (1.0, 2.0, math.inf),
        ):
            with self.subTest(dimensions=dimensions):
                with self.assertRaises(ValueError):
                    generate_building("library", *dimensions)
        for color in ("blue", "#bad", "#00000000", None):
            with self.subTest(color=color):
                with self.assertRaises(ValueError):
                    generate_building("library", 1.0, 2.0, 3.0, color=color)
        for roof_type in ("gable", "Flat", "", None, []):
            with self.subTest(roof_type=roof_type):
                with self.assertRaises(ValueError):
                    generate_building("library", 1.0, 2.0, 3.0, roof_type=roof_type)

    def test_rejects_malformed_and_non_finite_positions(self):
        for position in (
            [0.0, 0.0, 0.0], (0.0, 0.0), (0.0, 0.0, 0.0, 0.0),
            (True, 0.0, 0.0), (0.0, math.nan, 0.0), (0.0, 0.0, math.inf),
        ):
            with self.subTest(position=position):
                with self.assertRaises(ValueError):
                    generate_building("library", 1.0, 2.0, 3.0, position=position)

    def test_rejects_tiny_and_large_inputs_that_produce_non_finite_geometry(self):
        tiny = generate_building("canteen", 5e-324, 5e-324, 5e-324)
        self.assertEqual(tiny.dimensions, (5e-324, 5e-324, 5e-324))
        for values in (
            (1e308, 1e308, 1.7e308, (0.0, 0.0, 0.0), "pitched"),
            (1.0, 1.0, 1e308, (0.0, 1e308, 0.0), "flat"),
            (1.7e308, 1.0, 1.0, (1.7e308, 0.0, 0.0), "pitched"),
        ):
            width, length, height, position, roof_type = values
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    generate_building("library", width, length, height, position, roof_type=roof_type)

    def test_outputs_are_finite_and_faces_reference_vertices(self):
        building = generate_building("dormitory", 20.0, 30.0, 10.0, (100.0, -4.0, 9.0), roof_type="pitched")

        for mesh in (building.body, building.roof):
            self.assertTrue(all(math.isfinite(value) for vertex in mesh.vertices for value in vertex))
            self.assertTrue(all(math.isfinite(value) for vertex in mesh.vertices for value in vertex))
            self.assertTrue(all(
                0 <= index < len(mesh.vertices)
                for face in mesh.faces for index in face
            ))
            self.assertTrue(all(
                math.isfinite(local + world)
                for vertex in mesh.vertices for local, world in zip(vertex, mesh.location)
            ))

    def test_composite_and_nested_primitives_are_immutable(self):
        building = generate_building("library", 10.0, 20.0, 8.0)

        for value, attribute in (
            (building, "name"), (building.body, "vertices"), (building.roof, "faces"),
        ):
            with self.subTest(value=value, attribute=attribute):
                with self.assertRaises(FrozenInstanceError):
                    setattr(value, attribute, None)


if __name__ == "__main__":
    unittest.main()
