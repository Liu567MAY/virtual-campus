import importlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SOURCE_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SOURCE_DIR / "scripts"
CONFIG_PATH = SOURCE_DIR / "references" / "xianlin_greybox.json"
sys.path.insert(0, str(SCRIPTS_DIR))


class XianlinGreyboxConfigTest(unittest.TestCase):
    def validator(self):
        try:
            return importlib.import_module("validate_greybox_config")
        except ModuleNotFoundError:
            self.fail("validate_greybox_config module must exist")

    def config(self):
        return self.validator().load_greybox_config(CONFIG_PATH)

    def assert_value_error(self, operation):
        try:
            operation()
        except ValueError:
            return
        except Exception as error:
            self.fail(f"expected ValueError, got {type(error).__name__}: {error}")
        self.fail("expected ValueError")

    def test_loads_and_validates_current_config(self):
        validator = self.validator()

        config = validator.load_greybox_config(CONFIG_PATH)

        self.assertIsInstance(config, dict)
        self.assertIsNone(validator.validate_greybox_config(config))

    def test_cli_validates_default_config(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "validate_greybox_config.py")],
            cwd=SOURCE_DIR,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "xianlin_greybox.json: valid")

    def test_rejects_duplicate_undirected_road_connections(self):
        for reverse in (False, True):
            with self.subTest(reverse=reverse):
                config = self.config()
                duplicate = dict(config["roads"]["segments"][0])
                duplicate["name"] = f"duplicate_vehicle_{'reverse' if reverse else 'forward'}"
                if reverse:
                    duplicate["from"], duplicate["to"] = duplicate["to"], duplicate["from"]
                config["roads"]["segments"].append(duplicate)

                with self.assertRaisesRegex(ValueError, "duplicate undirected road connection"):
                    self.validator().validate_greybox_config(config)

    def test_rejects_same_endpoints_for_different_road_types(self):
        config = self.config()
        config["roads"]["segments"].extend(
            (
                {
                    "name": "cross_type_duplicate",
                    "from": "pedestrian_south_gate_node",
                    "to": "pedestrian_south_hub",
                    "width": 6,
                    "road_type": "vehicle_road",
                },
                {
                    "name": "cross_type_bridge",
                    "from": "pedestrian_south_gate_node",
                    "to": "vehicle_south_gate_node",
                    "width": 6,
                    "road_type": "vehicle_road",
                },
            )
        )

        with self.assertRaisesRegex(ValueError, "duplicate undirected road connection"):
            self.validator().validate_greybox_config(config)

    def test_rejects_terrain_name_other_than_campus_base(self):
        config = self.config()
        config["terrain"]["name"] = "other_base"

        with self.assertRaisesRegex(ValueError, "terrain.name must be campus_base"):
            self.validator().validate_greybox_config(config)

    def test_rejects_road_name_that_collides_with_terrain_derived_name(self):
        config = self.config()
        config["roads"]["segments"][0]["name"] = "campus_base_grass"

        with self.assertRaisesRegex(ValueError, "derived Blender object names must be unique"):
            self.validator().validate_greybox_config(config)

    def test_rejects_road_name_that_collides_with_building_body_derived_name(self):
        config = self.config()
        config["roads"]["segments"][0]["name"] = "library_body"

        with self.assertRaisesRegex(ValueError, "derived Blender object names must be unique"):
            self.validator().validate_greybox_config(config)

    def test_road_segment_malformed_values_return_value_error_and_clean_cli_result(self):
        for field, value in (("from", []), ("road_type", []), ("width", 1e308)):
            with self.subTest(field=field):
                config = self.config()
                config["roads"]["segments"][0][field] = value

                self.assert_value_error(lambda: self.validator().validate_greybox_config(config))

        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_root = Path(temporary_directory)
            temporary_scripts = temporary_root / "scripts"
            temporary_references = temporary_root / "references"
            temporary_scripts.mkdir()
            temporary_references.mkdir()
            shutil.copyfile(SCRIPTS_DIR / "validate_greybox_config.py", temporary_scripts / "validate_greybox_config.py")

            config = self.config()
            config["roads"]["segments"][0]["road_type"] = []
            (temporary_references / "xianlin_greybox.json").write_text(json.dumps(config), encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(temporary_scripts / "validate_greybox_config.py")],
                cwd=temporary_root,
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("xianlin_greybox.json: invalid:", result.stderr)
        self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_rejects_missing_root_section(self):
        config = self.config()
        del config["gates"]

        with self.assertRaisesRegex(ValueError, "root sections"):
            self.validator().validate_greybox_config(config)

    def test_rejects_nonzero_layout_y(self):
        config = self.config()
        config["roads"]["nodes"][0]["position"][1] = 0.1

        with self.assertRaisesRegex(ValueError, "Y=0"):
            self.validator().validate_greybox_config(config)

    def test_rejects_wrong_south_gate_origin(self):
        config = self.config()
        south_gate = next(gate for gate in config["gates"] if gate["name"] == "south_gate")
        south_gate["position"] = [1, 0, 0]

        with self.assertRaisesRegex(ValueError, "south_gate"):
            self.validator().validate_greybox_config(config)

    def test_rejects_unknown_road_endpoint(self):
        config = self.config()
        config["roads"]["segments"][0]["to"] = "missing_node"

        with self.assertRaisesRegex(ValueError, "endpoint"):
            self.validator().validate_greybox_config(config)

    def test_rejects_road_rectangle_outside_boundary(self):
        config = self.config()
        config["roads"]["nodes"][0]["position"] = [1000, 0, 0]

        with self.assertRaisesRegex(ValueError, "campus boundary"):
            self.validator().validate_greybox_config(config)

    def test_rejects_road_rectangle_touching_building(self):
        config = self.config()
        node = next(node for node in config["roads"]["nodes"] if node["name"] == "pedestrian_lake_south_hub")
        library = next(building for building in config["buildings"] if building["name"] == "library")
        node["position"] = list(library["position"])

        with self.assertRaisesRegex(ValueError, "building"):
            self.validator().validate_greybox_config(config)

    def test_rejects_road_rectangle_touching_songshan_lake(self):
        config = self.config()
        south_gate_node = next(
            node for node in config["roads"]["nodes"] if node["name"] == "pedestrian_south_gate_node"
        )
        south_gate_node["position"] = [0, 0, -245]

        with self.assertRaisesRegex(ValueError, "road.*water"):
            self.validator().validate_greybox_config(config)

    def test_rejects_water_contained_by_building_footprint(self):
        config = self.config()
        config["water"][0]["points"] = [
            [190, 0, -190],
            [210, 0, -190],
            [210, 0, -180],
            [190, 0, -180],
        ]

        with self.assertRaisesRegex(ValueError, "library.*water"):
            self.validator().validate_greybox_config(config)

    def test_rejects_water_touching_building_footprint(self):
        config = self.config()
        config["water"][0]["points"] = [
            [174.384, 0, -190],
            [194, 0, -190],
            [194, 0, -180],
            [174.384, 0, -180],
        ]

        with self.assertRaisesRegex(ValueError, "library.*water"):
            self.validator().validate_greybox_config(config)

    def test_rejects_overlapping_buildings(self):
        config = self.config()
        teaching_building_05 = next(
            building for building in config["buildings"] if building["name"] == "teaching_building_05"
        )
        teaching_building_06 = next(
            building for building in config["buildings"] if building["name"] == "teaching_building_06"
        )
        teaching_building_06["position"] = list(teaching_building_05["position"])

        with self.assertRaisesRegex(ValueError, "overlap"):
            self.validator().validate_greybox_config(config)

    def test_rejects_invalid_building_semantics(self):
        config = self.config()
        library = next(building for building in config["buildings"] if building["name"] == "library")
        library["type"] = "jingye_building"
        library["archetype"] = "library"
        library["floors"] = 4

        with self.assertRaisesRegex(ValueError, "library"):
            self.validator().validate_greybox_config(config)

    def test_rejects_deleted_required_building(self):
        config = self.config()
        config["buildings"] = [
            building for building in config["buildings"] if building["name"] != "library"
        ]

        with self.assertRaisesRegex(ValueError, "required building names"):
            self.validator().validate_greybox_config(config)

    def test_rejects_unknown_building_name_with_legal_library_values(self):
        config = self.config()
        library = next(building for building in config["buildings"] if building["name"] == "library")
        library["name"] = "unrecognized_building"

        with self.assertRaisesRegex(ValueError, "unrecognized building name"):
            self.validator().validate_greybox_config(config)

    def test_accepts_one_floor_teacher_canteen_marker(self):
        config = self.config()
        teacher_canteen_marker = next(
            building for building in config["buildings"] if building["name"] == "teacher_canteen_marker"
        )
        teacher_canteen_marker["floors"] = 1

        self.assertIsNone(self.validator().validate_greybox_config(config))

    def test_rejects_disconnected_vehicle_network(self):
        config = self.config()
        config["roads"]["nodes"].extend(
            [
                {"name": "isolated_vehicle_a", "position": [300, 0, -100]},
                {"name": "isolated_vehicle_b", "position": [320, 0, -100]},
            ]
        )
        config["roads"]["segments"].append(
            {
                "name": "isolated_vehicle_link",
                "from": "isolated_vehicle_a",
                "to": "isolated_vehicle_b",
                "width": 6,
                "road_type": "vehicle_road",
            }
        )

        with self.assertRaisesRegex(ValueError, "vehicle_road.*connected"):
            self.validator().validate_greybox_config(config)

    def test_rejects_disconnected_pedestrian_network(self):
        config = self.config()
        config["roads"]["nodes"].extend(
            [
                {"name": "isolated_pedestrian_a", "position": [300, 0, -100]},
                {"name": "isolated_pedestrian_b", "position": [320, 0, -100]},
            ]
        )
        config["roads"]["segments"].append(
            {
                "name": "isolated_pedestrian_link",
                "from": "isolated_pedestrian_a",
                "to": "isolated_pedestrian_b",
                "width": 3,
                "road_type": "pedestrian_path",
            }
        )

        with self.assertRaisesRegex(ValueError, "pedestrian_path.*connected"):
            self.validator().validate_greybox_config(config)

    def test_rejects_self_intersecting_lake(self):
        config = self.config()
        config["water"][0]["points"] = [
            [-20, 0, -120],
            [20, 0, -160],
            [-20, 0, -160],
            [20, 0, -120],
        ]

        with self.assertRaisesRegex(ValueError, "polygon"):
            self.validator().validate_greybox_config(config)

    def test_rejects_library_importance_downgrade(self):
        config = self.config()
        library = next(building for building in config["buildings"] if building["name"] == "library")
        library["importance"] = "p2"

        with self.assertRaisesRegex(ValueError, "library importance"):
            self.validator().validate_greybox_config(config)

    def test_rejects_renamed_alpha_lake(self):
        config = self.config()
        config["water"][0]["name"] = "renamed_lake"

        with self.assertRaisesRegex(ValueError, "songshan_lake"):
            self.validator().validate_greybox_config(config)

    def test_rejects_second_alpha_water_record(self):
        config = self.config()
        second_water = dict(config["water"][0])
        second_water["name"] = "second_lake"
        config["water"].append(second_water)

        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.validator().validate_greybox_config(config)

    def test_rejects_gate_inside_songshan_lake(self):
        config = self.config()
        west_gate = next(gate for gate in config["gates"] if gate["name"] == "west_gate")
        west_gate["position"] = [0, 0, -300]

        with self.assertRaisesRegex(ValueError, "west_gate.*water"):
            self.validator().validate_greybox_config(config)

    def test_rejects_gate_away_from_campus_boundary(self):
        config = self.config()
        west_gate = next(gate for gate in config["gates"] if gate["name"] == "west_gate")
        west_gate["position"] = [0, 0, -100]

        with self.assertRaisesRegex(ValueError, "west_gate.*boundary"):
            self.validator().validate_greybox_config(config)

    def test_rejects_missing_gate_vehicle_node(self):
        config = self.config()
        for node in config["roads"]["nodes"]:
            if node["name"] == "vehicle_south_gate_node":
                node["name"] = "vehicle_south_entrance_node"
        for segment in config["roads"]["segments"]:
            for endpoint in ("from", "to"):
                if segment[endpoint] == "vehicle_south_gate_node":
                    segment[endpoint] = "vehicle_south_entrance_node"

        with self.assertRaisesRegex(ValueError, "south_gate.*vehicle_south_gate_node"):
            self.validator().validate_greybox_config(config)

    def test_rejects_gate_node_more_than_ten_metres_from_gate(self):
        config = self.config()
        pedestrian_west_gate_node = next(
            node for node in config["roads"]["nodes"] if node["name"] == "pedestrian_west_gate_node"
        )
        pedestrian_west_gate_node["position"] = [-560, 0, -438]

        with self.assertRaisesRegex(ValueError, "pedestrian_west_gate_node.*10 m"):
            self.validator().validate_greybox_config(config)


if __name__ == "__main__":
    unittest.main()
