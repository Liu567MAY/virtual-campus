import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from export_glb import export_asset, export_scene, validate_glb
from export_test_scene import EXPECTED_OBJECTS, _assert_test_scene


def _glb_bytes(document=None):
    document = document or {
        "asset": {"version": "2.0"},
        "scenes": [{"nodes": [0]}],
        "scene": 0,
        "nodes": [{"name": "geo_mesh", "mesh": 0}],
        "meshes": [{}],
    }
    payload = json.dumps(document, separators=(",", ":")).encode("utf-8")
    payload += b" " * (-len(payload) % 4)
    total_length = 12 + 8 + len(payload)
    return b"glTF" + struct.pack("<II", 2, total_length) + struct.pack("<II", len(payload), 0x4E4F534A) + payload


class _Object:
    def __init__(self, name, object_type="MESH", selected=False):
        self.name = name
        self.type = object_type
        self._selected = selected
        self.selection_changes = []

    def select_get(self):
        return self._selected

    def select_set(self, selected):
        self.selection_changes.append(selected)
        self._selected = selected


class _Exporter:
    def __init__(self, result={"FINISHED"}, objects=()):
        self.result = result
        self.objects = tuple(objects)
        self.calls = []
        self.selected_at_export = []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        self.selected_at_export.append({obj.name for obj in self.objects if obj.select_get()})
        if self.result == {"FINISHED"}:
            Path(kwargs["filepath"]).write_bytes(_glb_bytes())
        return self.result


class _ObjectStore(dict):
    def __iter__(self):
        return iter(self.values())


class _ViewObjects:
    def __init__(self, objects):
        self._objects = tuple(objects)
        self.active = self._objects[0] if self._objects else None

    def __iter__(self):
        return iter(self._objects)


class _Bpy:
    def __init__(
        self,
        objects,
        result={"FINISHED"},
        unit_system="METRIC",
        scale_length=1.0,
        scene_objects=None,
        view_layer_objects=None,
    ):
        scene_objects = objects if scene_objects is None else scene_objects
        view_layer_objects = scene_objects if view_layer_objects is None else view_layer_objects
        self.data = type("Data", (), {"objects": _ObjectStore({obj.name: obj for obj in objects})})()
        self.context = type("Context", (), {
            "scene": type("Scene", (), {"unit_settings": type("Units", (), {
                "system": unit_system, "scale_length": scale_length,
            })(), "objects": scene_objects})(),
            "view_layer": type("ViewLayer", (), {"objects": _ViewObjects(view_layer_objects)})(),
        })()
        self.exporter = _Exporter(result, objects)
        self.ops = type("Ops", (), {"export_scene": type("ExportScene", (), {"gltf": self.exporter})()})()


class ExportPipelineTest(unittest.TestCase):
    def setUp(self):
        self.mesh_one = _Object("geo_campus_base", selected=True)
        self.mesh_two = _Object("roof_teaching_building")
        self.camera = _Object("camera", "CAMERA")
        self.helper = _Object("helper_empty", "EMPTY", selected=True)
        self.bpy = _Bpy([self.mesh_one, self.mesh_two, self.camera, self.helper])
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)

    def test_module_imports_without_bpy(self):
        self.assertTrue(callable(export_scene))

    def test_scene_export_selects_current_scene_meshes_and_restores_state(self):
        output = Path(self.tempdir.name) / "nested" / "scene.glb"
        original_active = self.bpy.context.view_layer.objects.active
        result = export_scene(output, bpy_module=self.bpy)
        self.assertEqual(result, output.resolve())
        self.assertTrue(result.is_file())
        self.assertEqual(
            self.bpy.exporter.selected_at_export,
            [{"geo_campus_base", "roof_teaching_building"}],
        )
        self.assertTrue(self.mesh_one.select_get())
        self.assertFalse(self.mesh_two.select_get())
        self.assertFalse(self.camera.select_get())
        self.assertTrue(self.helper.select_get())
        self.assertIs(self.bpy.context.view_layer.objects.active, original_active)
        self.assertEqual(self.bpy.exporter.calls, [{
            "filepath": str(result), "export_format": "GLB", "export_yup": True,
            "use_selection": True, "export_animations": False, "export_cameras": False,
            "export_lights": False, "export_materials": "EXPORT", "export_normals": True,
            "export_draco_mesh_compression_enable": False, "use_active_scene": True,
        }])

    def test_scene_export_restores_state_when_exporter_fails(self):
        bpy = _Bpy([self.mesh_one, self.mesh_two, self.helper], result={"CANCELLED"})

        with self.assertRaisesRegex(RuntimeError, "CANCELLED"):
            export_scene(Path(self.tempdir.name) / "failed-scene.glb", bpy_module=bpy)

        self.assertEqual(
            bpy.exporter.selected_at_export,
            [{"geo_campus_base", "roof_teaching_building"}],
        )
        self.assertTrue(self.mesh_one.select_get())
        self.assertFalse(self.mesh_two.select_get())
        self.assertTrue(self.helper.select_get())
        self.assertIs(bpy.context.view_layer.objects.active, self.mesh_one)

    def test_scene_export_rejects_mesh_excluded_from_active_view_layer(self):
        current_mesh = _Object("geo_current", selected=True)
        excluded_mesh = _Object("geo_excluded")
        helper = _Object("helper_empty", "EMPTY", selected=True)
        bpy = _Bpy(
            [current_mesh, excluded_mesh, helper],
            scene_objects=[current_mesh, excluded_mesh, helper],
            view_layer_objects=[current_mesh, helper],
        )

        with self.assertRaisesRegex(ValueError, "active view layer"):
            export_scene(Path(self.tempdir.name) / "excluded.glb", bpy_module=bpy)

        self.assertEqual(bpy.exporter.calls, [])
        self.assertTrue(current_mesh.select_get())
        self.assertFalse(excluded_mesh.select_get())
        self.assertTrue(helper.select_get())
        self.assertIs(bpy.context.view_layer.objects.active, current_mesh)

    def test_asset_export_selects_exact_meshes_and_restores_state(self):
        output = Path(self.tempdir.name) / "asset.glb"
        original_active = self.bpy.context.view_layer.objects.active
        result = export_asset(output, ["roof_teaching_building"], bpy_module=self.bpy)
        self.assertEqual(result, output.resolve())
        self.assertEqual(self.bpy.exporter.selected_at_export, [{"roof_teaching_building"}])
        self.assertTrue(self.mesh_one.select_get())
        self.assertFalse(self.mesh_two.select_get())
        self.assertIs(self.bpy.context.view_layer.objects.active, original_active)
        self.assertEqual(self.bpy.exporter.calls, [{
            "filepath": str(result), "export_format": "GLB", "export_yup": True,
            "use_selection": True, "export_animations": False, "export_cameras": False,
            "export_lights": False, "export_materials": "EXPORT", "export_normals": True,
            "export_draco_mesh_compression_enable": False, "use_active_scene": True,
        }])

    def test_asset_export_restores_state_when_exporter_fails(self):
        bpy = _Bpy([self.mesh_one, self.mesh_two], result={"CANCELLED"})
        with self.assertRaisesRegex(RuntimeError, "CANCELLED"):
            export_asset(Path(self.tempdir.name) / "failed.glb", ["roof_teaching_building"], bpy_module=bpy)
        self.assertTrue(self.mesh_one.select_get())
        self.assertFalse(self.mesh_two.select_get())
        self.assertIs(bpy.context.view_layer.objects.active, self.mesh_one)

    def test_asset_export_rejects_target_excluded_from_active_view_layer_before_selection_changes(self):
        current_mesh = _Object("geo_current", selected=True)
        excluded_mesh = _Object("geo_excluded")
        helper = _Object("helper_empty", "EMPTY", selected=True)
        bpy = _Bpy(
            [current_mesh, excluded_mesh, helper],
            scene_objects=[current_mesh, excluded_mesh, helper],
            view_layer_objects=[current_mesh, helper],
        )

        with self.assertRaisesRegex(ValueError, "active view layer"):
            export_asset(Path(self.tempdir.name) / "excluded-asset.glb", ["geo_excluded"], bpy_module=bpy)

        self.assertEqual(bpy.exporter.calls, [])
        self.assertTrue(current_mesh.select_get())
        self.assertFalse(excluded_mesh.select_get())
        self.assertTrue(helper.select_get())
        self.assertEqual(excluded_mesh.selection_changes, [])
        self.assertIs(bpy.context.view_layer.objects.active, current_mesh)

    def test_rejects_invalid_paths_runtime_and_scene_configuration(self):
        with self.assertRaisesRegex(RuntimeError, "Blender"):
            export_scene(Path(self.tempdir.name) / "scene.glb")
        with self.assertRaisesRegex(ValueError, "\.glb"):
            export_scene(Path(self.tempdir.name) / "scene.gltf", bpy_module=self.bpy)
        with self.assertRaisesRegex(ValueError, "\.glb"):
            export_scene(Path(self.tempdir.name) / "scene.GLB", bpy_module=self.bpy)
        with self.assertRaisesRegex(ValueError, "metric"):
            export_scene(Path(self.tempdir.name) / "scene.glb", bpy_module=_Bpy([self.mesh_one], unit_system="NONE"))
        with self.assertRaisesRegex(ValueError, "scale"):
            export_scene(Path(self.tempdir.name) / "scene.glb", bpy_module=_Bpy([self.mesh_one], scale_length=2.0))

    def test_asset_rejects_invalid_names_and_targets_before_export(self):
        invalid_selections = ([], ["geo_campus_base", "geo_campus_base"], ["Bad Name"], ["missing"], ["camera"])
        for names in invalid_selections:
            with self.subTest(names=names):
                with self.assertRaises(ValueError):
                    export_asset(Path(self.tempdir.name) / "asset.glb", names, bpy_module=self.bpy)
        with self.assertRaisesRegex(ValueError, "snake_case"):
            export_scene(Path(self.tempdir.name) / "scene.glb", bpy_module=_Bpy([_Object("Bad Name")]))

    def test_scene_export_uses_only_current_scene_objects(self):
        current_mesh = _Object("geo_current")
        global_bad_name = _Object("Bad Name")
        bpy = _Bpy([current_mesh, global_bad_name], scene_objects=[current_mesh])

        export_scene(Path(self.tempdir.name) / "current.glb", bpy_module=bpy)

        self.assertEqual(len(bpy.exporter.calls), 1)
        empty_scene = _Bpy([current_mesh], scene_objects=[])
        with self.assertRaisesRegex(ValueError, "at least one mesh"):
            export_scene(Path(self.tempdir.name) / "empty.glb", bpy_module=empty_scene)

    def test_scene_export_rejects_bad_name_in_current_scene(self):
        current_mesh = _Object("geo_current")
        current_bad_name = _Object("Bad Name", "EMPTY")
        bpy = _Bpy([current_mesh, current_bad_name])

        with self.assertRaisesRegex(ValueError, "snake_case"):
            export_scene(Path(self.tempdir.name) / "bad-name.glb", bpy_module=bpy)

    def test_asset_export_rejects_global_object_not_linked_to_current_scene(self):
        current_mesh = _Object("geo_current", selected=True)
        global_mesh = _Object("geo_global")
        bpy = _Bpy([current_mesh, global_mesh], scene_objects=[current_mesh])

        with self.assertRaisesRegex(ValueError, "does not exist"):
            export_asset(Path(self.tempdir.name) / "global.glb", ["geo_global"], bpy_module=bpy)

        self.assertEqual(bpy.exporter.calls, [])
        self.assertTrue(current_mesh.select_get())
        self.assertFalse(global_mesh.select_get())

    def test_test_scene_assertion_ignores_global_mesh_outside_current_scene(self):
        current_objects = [_Object(name) for name in sorted(EXPECTED_OBJECTS)]
        unlinked_mesh = _Object("geo_unlinked")
        bpy = _Bpy([*current_objects, unlinked_mesh], scene_objects=current_objects)

        _assert_test_scene(bpy)

    def test_test_scene_assertion_requires_exact_current_scene_mesh_set(self):
        current_objects = [_Object(name) for name in sorted(EXPECTED_OBJECTS)]
        missing = _Bpy(current_objects[:-1], scene_objects=current_objects[:-1])
        extra_object = _Object("geo_extra")
        extra = _Bpy([*current_objects, extra_object], scene_objects=[*current_objects, extra_object])

        with self.assertRaises(AssertionError):
            _assert_test_scene(missing)
        with self.assertRaises(AssertionError):
            _assert_test_scene(extra)

    def test_validate_glb_decodes_document_and_rejects_malformed_containers(self):
        valid = Path(self.tempdir.name) / "valid.glb"
        valid.write_bytes(_glb_bytes())
        self.assertEqual(validate_glb(valid)["asset"]["version"], "2.0")
        malformed = {
            "bad_suffix.gltf": _glb_bytes(),
            "short.glb": b"glTF",
            "magic.glb": b"BAD!" + _glb_bytes()[4:],
            "version.glb": b"glTF" + struct.pack("<I", 1) + _glb_bytes()[8:],
            "length.glb": b"glTF" + struct.pack("<II", 2, 99) + _glb_bytes()[12:],
            "chunk.glb": b"glTF" + struct.pack("<II", 2, len(_glb_bytes())) + struct.pack("<II", len(_glb_bytes()) - 20, 0) + _glb_bytes()[20:],
        }
        for name, content in malformed.items():
            path = Path(self.tempdir.name) / name
            path.write_bytes(content)
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    validate_glb(path)

    def test_validate_glb_requires_gltf_scene_nodes_and_meshes(self):
        document = {"asset": {"version": "2.0"}, "scenes": [], "nodes": [], "meshes": []}
        path = Path(self.tempdir.name) / "empty.glb"
        path.write_bytes(_glb_bytes(document))
        with self.assertRaisesRegex(ValueError, "scene"):
            validate_glb(path)


if __name__ == "__main__":
    unittest.main()
