from pathlib import Path
import sys
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from asset_types import BoxPrimitive, MeshPrimitive, ensure_snake_case, parse_hex_color


class AssetTypesTest(unittest.TestCase):
    def test_accepts_lowercase_snake_case(self):
        self.assertEqual(ensure_snake_case("teaching_building"), "teaching_building")

    def test_rejects_invalid_asset_names(self):
        for value in ("TeachingBuilding", "teaching building", "教学楼", "building-01"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ensure_snake_case(value)

    def test_parses_hex_color_to_rgba(self):
        self.assertEqual(parse_hex_color("#6699cc"), (0.4, 0.6, 0.8, 1.0))

    def test_rejects_invalid_hex_color(self):
        with self.assertRaises(ValueError):
            parse_hex_color("blue")

    def test_primitive_contracts_are_immutable(self):
        box = BoxPrimitive(
            name="geo_ground",
            dimensions=(10.0, 20.0, 0.2),
            location=(0.0, 0.0, -0.1),
            color=(0.4, 0.6, 0.3, 1.0),
        )
        mesh = MeshPrimitive(
            name="roof_building",
            vertices=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
            faces=((0, 1, 2),),
            location=(0.0, 0.0, 2.0),
            color=(0.2, 0.3, 0.4, 1.0),
        )
        self.assertEqual(box.rotation_z_degrees, 0.0)
        self.assertEqual(mesh.faces, ((0, 1, 2),))
        with self.assertRaises(AttributeError):
            box.name = "changed"


if __name__ == "__main__":
    unittest.main()
