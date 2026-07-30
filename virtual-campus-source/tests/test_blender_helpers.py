from dataclasses import FrozenInstanceError
import math
from pathlib import Path
import sys
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from asset_types import BoxPrimitive, MeshPrimitive
from blender_helpers import (
    BlenderMeshData,
    BlenderSceneBuilder,
    _material_name,
    primitive_to_blender_mesh_data,
    y_up_dimensions_to_z_up,
    y_up_to_z_up,
)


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


class BlenderHelpersTest(unittest.TestCase):
    def test_reports_clear_error_when_bpy_is_unavailable(self):
        with self.assertRaisesRegex(RuntimeError, "Run this command through Blender"):
            BlenderSceneBuilder()

    def test_maps_y_up_vectors_and_dimensions_to_z_up(self):
        self.assertEqual(y_up_to_z_up((3.0, 4.0, 5.0)), (3.0, -5.0, 4.0))
        self.assertEqual(y_up_dimensions_to_z_up((3.0, 4.0, 5.0)), (3.0, 5.0, 4.0))

    def test_box_conversion_has_expected_geometry_position_color_and_name(self):
        primitive = BoxPrimitive(
            name="geo_campus_base",
            dimensions=(8.0, 2.0, 6.0),
            location=(10.0, 3.0, -4.0),
            color=(0.1, 0.2, 0.3, 1.0),
        )

        result = primitive_to_blender_mesh_data(primitive)

        self.assertEqual(result.name, primitive.name)
        self.assertEqual(result.location, (10.0, 4.0, 3.0))
        self.assertEqual(result.color, primitive.color)
        self.assertEqual(result.vertices, (
            (-4.0, 3.0, -1.0), (4.0, 3.0, -1.0),
            (4.0, -3.0, -1.0), (-4.0, -3.0, -1.0),
            (-4.0, 3.0, 1.0), (4.0, 3.0, 1.0),
            (4.0, -3.0, 1.0), (-4.0, -3.0, 1.0),
        ))
        self.assertEqual(result.faces, (
            (0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
            (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0),
        ))
        self.assertEqual(
            tuple(max(vertex[axis] for vertex in result.vertices) - min(vertex[axis] for vertex in result.vertices) for axis in range(3)),
            (8.0, 6.0, 2.0),
        )
        for face in result.faces:
            normal = _cross(
                _subtract(result.vertices[face[1]], result.vertices[face[0]]),
                _subtract(result.vertices[face[2]], result.vertices[face[0]]),
            )
            face_center = tuple(
                sum(result.vertices[index][axis] for index in face) / len(face)
                for axis in range(3)
            )
            self.assertGreater(_dot(normal, face_center), 0.0)

    def test_mesh_conversion_transforms_vertices_and_location_without_changing_faces(self):
        primitive = MeshPrimitive(
            name="geo_upward_triangle",
            vertices=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, -1.0)),
            faces=((0, 1, 2),),
            location=(1.0, 2.0, 3.0),
            color=(0.0, 0.5, 1.0, 1.0),
        )

        result = primitive_to_blender_mesh_data(primitive)

        self.assertEqual(result.vertices, ((0.0, -0.0, 0.0), (1.0, -0.0, 0.0), (0.0, 1.0, 0.0)))
        self.assertEqual(result.location, (1.0, -3.0, 2.0))
        self.assertEqual(result.faces, primitive.faces)
        normal = _cross(_subtract(result.vertices[1], result.vertices[0]), _subtract(result.vertices[2], result.vertices[0]))
        self.assertGreater(normal[2], 0.0)

    def test_rejects_invalid_primitive_data(self):
        valid_color = (0.1, 0.2, 0.3, 1.0)
        invalid_boxes = (
            BoxPrimitive("Bad Name", (1.0, 1.0, 1.0), (0.0, 0.0, 0.0), valid_color),
            BoxPrimitive("box", (0.0, 1.0, 1.0), (0.0, 0.0, 0.0), valid_color),
            BoxPrimitive("box", (1.0, math.inf, 1.0), (0.0, 0.0, 0.0), valid_color),
            BoxPrimitive("box", (1.0, 1.0, 1.0), (0.0, math.nan, 0.0), valid_color),
            BoxPrimitive("box", (1.0, 1.0, 1.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 2.0)),
            BoxPrimitive("box", (1.0, 1.0, 1.0), (0.0, 0.0, 0.0), valid_color, 15.0),
        )
        for primitive in invalid_boxes:
            with self.subTest(primitive=primitive):
                with self.assertRaises(ValueError):
                    primitive_to_blender_mesh_data(primitive)

        invalid_meshes = (
            MeshPrimitive("Bad Name", ((0.0, 0.0, 0.0),) * 3, ((0, 1, 2),), (0.0, 0.0, 0.0), valid_color),
            MeshPrimitive("mesh", ((0.0, 0.0, math.nan),) * 3, ((0, 1, 2),), (0.0, 0.0, 0.0), valid_color),
            MeshPrimitive("mesh", ((0.0, 0.0, 0.0),) * 3, ((0, 1),), (0.0, 0.0, 0.0), valid_color),
            MeshPrimitive("mesh", ((0.0, 0.0, 0.0),) * 3, ((0, 1, 3),), (0.0, 0.0, 0.0), valid_color),
            MeshPrimitive("mesh", ((0.0, 0.0, 0.0),) * 3, ((0, 1, True),), (0.0, 0.0, 0.0), valid_color),
        )
        for primitive in invalid_meshes:
            with self.subTest(primitive=primitive):
                with self.assertRaises(ValueError):
                    primitive_to_blender_mesh_data(primitive)

        with self.assertRaisesRegex(TypeError, "unsupported primitive type"):
            primitive_to_blender_mesh_data(object())

    def test_mesh_data_is_immutable(self):
        mesh_data = BlenderMeshData("mesh", (), (), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))
        with self.assertRaises(FrozenInstanceError):
            mesh_data.name = "changed"

    def test_material_names_distinguish_nearby_colors_deterministically(self):
        first = (0.5, 0.5, 0.5, 1.0)
        second = (0.5001, 0.5, 0.5, 1.0)

        first_name = _material_name(first)
        second_name = _material_name(second)

        self.assertEqual(first_name, _material_name(first))
        self.assertNotEqual(first_name, second_name)
        self.assertRegex(first_name, r"^mat_[a-z0-9_]+$")
        self.assertRegex(second_name, r"^mat_[a-z0-9_]+$")
        self.assertLessEqual(len(first_name), 63)
        self.assertLessEqual(len(second_name), 63)


if __name__ == "__main__":
    unittest.main()
