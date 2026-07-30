# Blender Automated Asset Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a repeatable Blender Python pipeline that generates a low-poly terrain, grass, water, road, and parameterized teaching building; saves a `.blend`; exports a GLB; and proves Three.js can parse the generated GLB.

**Architecture:** Keep scene planning deterministic and testable outside Blender by representing generated geometry as immutable primitive descriptions. Blender-only code translates those descriptions into meshes, saves the source file, and exports GLB. A Node test uses the project's installed Three.js `GLTFLoader` to parse the generated binary and verify expected node names.

**Tech Stack:** Python 3.10 standard library, Blender Python API (`bpy`), Blender glTF 2.0 exporter, Node.js 24 test runner, Three.js 0.160.

## Global Constraints

- Scope is infrastructure only: no complete campus, interiors, complex textures, animation, NPC models, advanced lighting, or high-detail modeling.
- Required source root is `virtual-campus-source/`.
- Required scripts are `create_terrain.py`, `create_road.py`, `create_building.py`, and `export_glb.py`.
- Blender uses meters and its native Z-up authoring coordinates; Blender's glTF exporter converts the GLB to Three.js Y-up coordinates.
- One GLB unit equals one meter.
- Runtime asset format is binary glTF 2.0 `.glb`.
- Files, nodes, meshes, materials, and generated asset names use lowercase `snake_case`.
- Generated `.blend` and `.glb` artifacts stay local and are ignored by Git; placeholder files preserve required directories.
- Python generator contracts must be testable without Blender or third-party Python packages.
- Current environment does not have Blender installed. Pure Python tasks can run immediately; end-to-end `.blend` and GLB generation requires Blender installation before Task 6 can pass.
- Preserve unrelated user changes in the dirty worktree. Stage and commit only files named by each task.

---

## File Map

### New source files

- `virtual-campus-source/.gitignore`: ignores generated `.blend` and GLB binaries while retaining directory placeholders.
- `virtual-campus-source/README.md`: documents prerequisites, commands, outputs, parameters, and troubleshooting.
- `virtual-campus-source/scripts/asset_types.py`: shared immutable primitive types, color parsing, and naming validation.
- `virtual-campus-source/scripts/create_terrain.py`: terrain, grass, and water parameters plus deterministic primitive planning.
- `virtual-campus-source/scripts/create_road.py`: road parameters plus deterministic primitive planning.
- `virtual-campus-source/scripts/create_building.py`: building parameter validation and flat/gable low-poly building planning.
- `virtual-campus-source/scripts/blender_helpers.py`: the only direct adapter around `bpy`.
- `virtual-campus-source/scripts/export_glb.py`: command-line entry point that generates scenes, saves `.blend`, and exports GLB.
- `virtual-campus-source/tests/test_asset_types.py`: shared contract tests.
- `virtual-campus-source/tests/test_terrain_and_road.py`: terrain and road plan tests.
- `virtual-campus-source/tests/test_building.py`: building input and geometry plan tests.
- `virtual-campus-source/tests/test_export_pipeline.py`: orchestration tests using a recording builder.
- `virtual-campus-source/blend/.gitkeep`: preserves the source-output directory.
- `virtual-campus-source/exports/.gitkeep`: preserves the GLB-output directory.
- `virtual-campus-source/references/.gitkeep`: preserves the reference directory.
- `virtual-campus-source/textures/.gitkeep`: preserves the texture directory.
- `frontend/tests/generatedAsset.test.ts`: validates the generated GLB with the actual Three.js loader.

### Existing files intentionally not modified

- `frontend/package.json`: the generated-asset test runs directly, avoiding overlap with the user's current package edits.
- `frontend/src/three/loader/loadModel.ts`: the existing loader remains unchanged; verification uses `GLTFLoader` directly.
- `frontend/src/three/scene/ThreeWorld.ts`: displaying the generated model in the app belongs to the next stage.

---

### Task 1: Scaffold the source package and shared primitive contracts

**Files:**

- Create: `virtual-campus-source/.gitignore`
- Create: `virtual-campus-source/blend/.gitkeep`
- Create: `virtual-campus-source/exports/.gitkeep`
- Create: `virtual-campus-source/references/.gitkeep`
- Create: `virtual-campus-source/textures/.gitkeep`
- Create: `virtual-campus-source/scripts/asset_types.py`
- Create: `virtual-campus-source/tests/test_asset_types.py`

**Interfaces:**

- Produces: `Color`, `Vec3`, `BoxPrimitive`, `MeshPrimitive`, `Primitive`, `ensure_snake_case(value)`, and `parse_hex_color(value)`.
- Consumes: Python 3.10 standard library only.

- [ ] **Step 1: Create the required empty-directory placeholders and ignore generated binaries**

`virtual-campus-source/.gitignore`:

```gitignore
blend/*
!blend/.gitkeep
exports/*
!exports/.gitkeep
```

Create empty `.gitkeep` files in `blend/`, `exports/`, `references/`, and `textures/`.

- [ ] **Step 2: Write the failing shared-contract test**

`virtual-campus-source/tests/test_asset_types.py`:

```python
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
```

- [ ] **Step 3: Run the test to verify it fails**

Run:

```powershell
python -m unittest virtual-campus-source/tests/test_asset_types.py -v
```

Expected: `ModuleNotFoundError: No module named 'asset_types'`.

- [ ] **Step 4: Implement the shared primitive contracts**

`virtual-campus-source/scripts/asset_types.py`:

```python
from dataclasses import dataclass
import re
from typing import TypeAlias, Union

Color: TypeAlias = tuple[float, float, float, float]
Vec3: TypeAlias = tuple[float, float, float]

_SNAKE_CASE_PATTERN = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
_HEX_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


def ensure_snake_case(value: str) -> str:
    if not isinstance(value, str) or not _SNAKE_CASE_PATTERN.fullmatch(value):
        raise ValueError(f"asset name must be lowercase snake_case: {value!r}")
    return value


def parse_hex_color(value: str) -> Color:
    if not isinstance(value, str) or not _HEX_COLOR_PATTERN.fullmatch(value):
        raise ValueError(f"color must use #rrggbb format: {value!r}")
    return tuple(int(value[index:index + 2], 16) / 255 for index in (1, 3, 5)) + (1.0,)


@dataclass(frozen=True)
class BoxPrimitive:
    name: str
    dimensions: Vec3
    location: Vec3
    color: Color
    rotation_z_degrees: float = 0.0


@dataclass(frozen=True)
class MeshPrimitive:
    name: str
    vertices: tuple[Vec3, ...]
    faces: tuple[tuple[int, ...], ...]
    location: Vec3
    color: Color


Primitive: TypeAlias = Union[BoxPrimitive, MeshPrimitive]
```

- [ ] **Step 5: Run the contract test**

Run:

```powershell
python -m unittest virtual-campus-source/tests/test_asset_types.py -v
```

Expected: five tests pass.

- [ ] **Step 6: Commit Task 1**

```powershell
git add -- virtual-campus-source/.gitignore virtual-campus-source/blend/.gitkeep virtual-campus-source/exports/.gitkeep virtual-campus-source/references/.gitkeep virtual-campus-source/textures/.gitkeep virtual-campus-source/scripts/asset_types.py virtual-campus-source/tests/test_asset_types.py
git commit -m "test: define Blender asset contracts"
```

---

### Task 2: Plan low-poly terrain, grass, water, and roads

**Files:**

- Create: `virtual-campus-source/scripts/create_terrain.py`
- Create: `virtual-campus-source/scripts/create_road.py`
- Create: `virtual-campus-source/tests/test_terrain_and_road.py`

**Interfaces:**

- Consumes: `BoxPrimitive`, `parse_hex_color`, and `ensure_snake_case` from Task 1.
- Produces: `TerrainConfig`, `terrain_primitives(config)`, `create_terrain(config, builder)`, `RoadConfig`, `road_primitives(config)`, and `create_road(config, builder)`.
- `builder` must implement `add_primitive(primitive, collection_name)`.

- [ ] **Step 1: Write the failing terrain and road tests**

`virtual-campus-source/tests/test_terrain_and_road.py`:

```python
from pathlib import Path
import sys
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from create_road import RoadConfig, road_primitives
from create_terrain import TerrainConfig, terrain_primitives


class TerrainAndRoadTest(unittest.TestCase):
    def test_terrain_plan_contains_ground_grass_and_water(self):
        config = TerrainConfig(
            name="terrain",
            width=120.0,
            length=100.0,
            water_width=24.0,
            water_length=18.0,
            water_position=(-30.0, 22.0),
        )
        primitives = terrain_primitives(config)
        self.assertEqual(
            [primitive.name for primitive in primitives],
            ["geo_terrain_base", "geo_terrain_grass", "geo_terrain_water"],
        )
        self.assertEqual(primitives[0].dimensions, (120.0, 100.0, 0.2))
        self.assertGreater(primitives[1].location[2], primitives[0].location[2])
        self.assertEqual(primitives[2].location[:2], (-30.0, 22.0))

    def test_terrain_rejects_non_positive_dimensions(self):
        with self.assertRaises(ValueError):
            TerrainConfig(name="terrain", width=0.0, length=100.0)

    def test_road_plan_preserves_dimensions_position_and_rotation(self):
        config = RoadConfig(
            name="main_road",
            width=8.0,
            length=90.0,
            position=(4.0, -10.0),
            rotation_z_degrees=90.0,
        )
        primitive = road_primitives(config)[0]
        self.assertEqual(primitive.name, "geo_main_road")
        self.assertEqual(primitive.dimensions, (8.0, 90.0, 0.12))
        self.assertEqual(primitive.location[:2], (4.0, -10.0))
        self.assertEqual(primitive.rotation_z_degrees, 90.0)

    def test_road_rejects_invalid_name(self):
        with self.assertRaises(ValueError):
            RoadConfig(name="Main Road", width=8.0, length=90.0)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests to verify they fail**

Run:

```powershell
python -m unittest virtual-campus-source/tests/test_terrain_and_road.py -v
```

Expected: imports fail because `create_terrain` and `create_road` do not exist.

- [ ] **Step 3: Implement deterministic terrain planning**

`virtual-campus-source/scripts/create_terrain.py`:

```python
from dataclasses import dataclass
from typing import Protocol

from asset_types import BoxPrimitive, Primitive, ensure_snake_case, parse_hex_color


class PrimitiveBuilder(Protocol):
    def add_primitive(self, primitive: Primitive, collection_name: str) -> None:
        ...


@dataclass(frozen=True)
class TerrainConfig:
    name: str
    width: float
    length: float
    ground_color: str = "#8a6f4d"
    grass_color: str = "#5f9f55"
    water_width: float = 28.0
    water_length: float = 20.0
    water_position: tuple[float, float] = (-35.0, 25.0)
    water_color: str = "#55a9c9"

    def __post_init__(self) -> None:
        ensure_snake_case(self.name)
        for label, value in (
            ("width", self.width),
            ("length", self.length),
            ("water_width", self.water_width),
            ("water_length", self.water_length),
        ):
            if value <= 0:
                raise ValueError(f"{label} must be greater than zero")
        parse_hex_color(self.ground_color)
        parse_hex_color(self.grass_color)
        parse_hex_color(self.water_color)


def terrain_primitives(config: TerrainConfig) -> tuple[BoxPrimitive, ...]:
    return (
        BoxPrimitive(
            name=f"geo_{config.name}_base",
            dimensions=(config.width, config.length, 0.2),
            location=(0.0, 0.0, -0.1),
            color=parse_hex_color(config.ground_color),
        ),
        BoxPrimitive(
            name=f"geo_{config.name}_grass",
            dimensions=(config.width, config.length, 0.04),
            location=(0.0, 0.0, 0.02),
            color=parse_hex_color(config.grass_color),
        ),
        BoxPrimitive(
            name=f"geo_{config.name}_water",
            dimensions=(config.water_width, config.water_length, 0.05),
            location=(config.water_position[0], config.water_position[1], 0.055),
            color=parse_hex_color(config.water_color),
        ),
    )


def create_terrain(config: TerrainConfig, builder: PrimitiveBuilder) -> None:
    for primitive in terrain_primitives(config):
        builder.add_primitive(primitive, "terrain")
```

- [ ] **Step 4: Implement deterministic road planning**

`virtual-campus-source/scripts/create_road.py`:

```python
from dataclasses import dataclass
from typing import Protocol

from asset_types import BoxPrimitive, Primitive, ensure_snake_case, parse_hex_color


class PrimitiveBuilder(Protocol):
    def add_primitive(self, primitive: Primitive, collection_name: str) -> None:
        ...


@dataclass(frozen=True)
class RoadConfig:
    name: str
    width: float
    length: float
    position: tuple[float, float] = (0.0, 0.0)
    rotation_z_degrees: float = 0.0
    thickness: float = 0.12
    elevation: float = 0.1
    color: str = "#777b80"

    def __post_init__(self) -> None:
        ensure_snake_case(self.name)
        for label, value in (
            ("width", self.width),
            ("length", self.length),
            ("thickness", self.thickness),
        ):
            if value <= 0:
                raise ValueError(f"{label} must be greater than zero")
        parse_hex_color(self.color)


def road_primitives(config: RoadConfig) -> tuple[BoxPrimitive, ...]:
    return (
        BoxPrimitive(
            name=f"geo_{config.name}",
            dimensions=(config.width, config.length, config.thickness),
            location=(
                config.position[0],
                config.position[1],
                config.elevation + config.thickness / 2,
            ),
            color=parse_hex_color(config.color),
            rotation_z_degrees=config.rotation_z_degrees,
        ),
    )


def create_road(config: RoadConfig, builder: PrimitiveBuilder) -> None:
    for primitive in road_primitives(config):
        builder.add_primitive(primitive, "road")
```

- [ ] **Step 5: Run the terrain and road tests**

Run:

```powershell
python -m unittest virtual-campus-source/tests/test_terrain_and_road.py -v
```

Expected: four tests pass.

- [ ] **Step 6: Commit Task 2**

```powershell
git add -- virtual-campus-source/scripts/create_terrain.py virtual-campus-source/scripts/create_road.py virtual-campus-source/tests/test_terrain_and_road.py
git commit -m "feat: plan low-poly terrain and roads"
```

---

### Task 3: Add the parameterized low-poly building generator

**Files:**

- Create: `virtual-campus-source/scripts/create_building.py`
- Create: `virtual-campus-source/tests/test_building.py`

**Interfaces:**

- Consumes: `BoxPrimitive`, `MeshPrimitive`, `Primitive`, `parse_hex_color`, and `ensure_snake_case`.
- Produces: `BuildingConfig.from_mapping(data)`, `building_primitives(config)`, and `create_building(config, builder)`.
- Supported `roof_type` values are exactly `flat` and `gable`.
- A Blender-local front entrance sits on the `-Y` facade so glTF conversion produces the project-facing `+Z` direction in Three.js.

- [ ] **Step 1: Write the failing building tests**

`virtual-campus-source/tests/test_building.py`:

```python
from pathlib import Path
import sys
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from asset_types import BoxPrimitive, MeshPrimitive
from create_building import BuildingConfig, building_primitives


class BuildingTest(unittest.TestCase):
    def test_builds_flat_roof_plan_from_mapping(self):
        config = BuildingConfig.from_mapping(
            {
                "name": "library",
                "width": 50,
                "length": 80,
                "height": 30,
                "color": "#ead9b9",
                "roof_type": "flat",
            }
        )
        primitives = building_primitives(config)
        body = next(item for item in primitives if item.name == "geo_library_body")
        roof = next(item for item in primitives if item.name == "roof_library")
        door = next(item for item in primitives if item.name == "door_library_main")
        self.assertIsInstance(body, BoxPrimitive)
        self.assertEqual(body.dimensions, (50.0, 80.0, 30.0))
        self.assertIsInstance(roof, BoxPrimitive)
        self.assertLess(door.location[1], -40.0)

    def test_builds_gable_roof_mesh(self):
        config = BuildingConfig(
            name="teaching_building",
            width=30.0,
            length=50.0,
            height=18.0,
            color="#e7d7b7",
            roof_type="gable",
        )
        roof = next(
            item for item in building_primitives(config)
            if item.name == "roof_teaching_building"
        )
        self.assertIsInstance(roof, MeshPrimitive)
        self.assertEqual(len(roof.vertices), 6)
        self.assertEqual(len(roof.faces), 5)

    def test_rejects_unsupported_roof_type(self):
        with self.assertRaises(ValueError):
            BuildingConfig(
                name="library",
                width=50.0,
                length=80.0,
                height=30.0,
                color="#ead9b9",
                roof_type="dome",
            )

    def test_rejects_non_positive_dimensions(self):
        with self.assertRaises(ValueError):
            BuildingConfig(
                name="library",
                width=0.0,
                length=80.0,
                height=30.0,
                color="#ead9b9",
                roof_type="flat",
            )


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the building tests to verify they fail**

Run:

```powershell
python -m unittest virtual-campus-source/tests/test_building.py -v
```

Expected: import fails because `create_building` does not exist.

- [ ] **Step 3: Implement the building parameter and geometry plan**

`virtual-campus-source/scripts/create_building.py`:

```python
from dataclasses import dataclass
from typing import Any, Mapping, Protocol

from asset_types import (
    BoxPrimitive,
    MeshPrimitive,
    Primitive,
    ensure_snake_case,
    parse_hex_color,
)

SUPPORTED_ROOFS = frozenset({"flat", "gable"})


class PrimitiveBuilder(Protocol):
    def add_primitive(self, primitive: Primitive, collection_name: str) -> None:
        ...


@dataclass(frozen=True)
class BuildingConfig:
    name: str
    width: float
    length: float
    height: float
    color: str
    roof_type: str = "flat"
    position: tuple[float, float] = (0.0, 0.0)
    roof_color: str = "#4d7298"

    def __post_init__(self) -> None:
        ensure_snake_case(self.name)
        for label, value in (
            ("width", self.width),
            ("length", self.length),
            ("height", self.height),
        ):
            if value <= 0:
                raise ValueError(f"{label} must be greater than zero")
        if self.roof_type not in SUPPORTED_ROOFS:
            raise ValueError(
                f"roof_type must be one of {sorted(SUPPORTED_ROOFS)}"
            )
        if len(self.position) != 2:
            raise ValueError("position must contain x and y")
        parse_hex_color(self.color)
        parse_hex_color(self.roof_color)

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "BuildingConfig":
        position = data.get("position", (0.0, 0.0))
        if not isinstance(position, (list, tuple)) or len(position) != 2:
            raise ValueError("position must contain x and y")
        return cls(
            name=str(data["name"]),
            width=float(data["width"]),
            length=float(data["length"]),
            height=float(data["height"]),
            color=str(data.get("color", "#e7d7b7")),
            roof_type=str(data.get("roof_type", "flat")),
            position=(float(position[0]), float(position[1])),
            roof_color=str(data.get("roof_color", "#4d7298")),
        )


def _gable_roof(config: BuildingConfig) -> MeshPrimitive:
    half_width = config.width / 2 + 0.4
    half_length = config.length / 2 + 0.4
    rise = max(1.5, min(config.width * 0.18, 5.0))
    vertices = (
        (-half_width, -half_length, 0.0),
        (half_width, -half_length, 0.0),
        (-half_width, half_length, 0.0),
        (half_width, half_length, 0.0),
        (0.0, -half_length, rise),
        (0.0, half_length, rise),
    )
    faces = (
        (0, 1, 4),
        (2, 5, 3),
        (0, 4, 5, 2),
        (1, 3, 5, 4),
        (0, 2, 3, 1),
    )
    return MeshPrimitive(
        name=f"roof_{config.name}",
        vertices=vertices,
        faces=faces,
        location=(config.position[0], config.position[1], config.height),
        color=parse_hex_color(config.roof_color),
    )


def building_primitives(config: BuildingConfig) -> tuple[Primitive, ...]:
    x, y = config.position
    primitives: list[Primitive] = [
        BoxPrimitive(
            name=f"geo_{config.name}_body",
            dimensions=(config.width, config.length, config.height),
            location=(x, y, config.height / 2),
            color=parse_hex_color(config.color),
        )
    ]

    if config.roof_type == "flat":
        primitives.append(
            BoxPrimitive(
                name=f"roof_{config.name}",
                dimensions=(config.width + 0.8, config.length + 0.8, 0.5),
                location=(x, y, config.height + 0.25),
                color=parse_hex_color(config.roof_color),
            )
        )
    else:
        primitives.append(_gable_roof(config))

    door_width = max(1.6, min(3.2, config.width * 0.14))
    primitives.append(
        BoxPrimitive(
            name=f"door_{config.name}_main",
            dimensions=(door_width, 0.12, 2.4),
            location=(x, y - config.length / 2 - 0.06, 1.2),
            color=parse_hex_color("#31516b"),
        )
    )

    floor_count = max(1, int(round(config.height / 3.2)))
    for level in range(1, floor_count):
        z = min(config.height - 1.0, 1.5 + level * 3.0)
        for side, facade_y in (
            ("front", y - config.length / 2 - 0.07),
            ("back", y + config.length / 2 + 0.07),
        ):
            primitives.append(
                BoxPrimitive(
                    name=f"geo_{config.name}_window_{side}_{level:02d}",
                    dimensions=(config.width * 0.72, 0.08, 0.9),
                    location=(x, facade_y, z),
                    color=parse_hex_color("#5f8fab"),
                )
            )

    return tuple(primitives)


def create_building(config: BuildingConfig, builder: PrimitiveBuilder) -> None:
    for primitive in building_primitives(config):
        builder.add_primitive(primitive, "buildings")
```

- [ ] **Step 4: Run the building tests**

Run:

```powershell
python -m unittest virtual-campus-source/tests/test_building.py -v
```

Expected: four tests pass.

- [ ] **Step 5: Run all pure Python tests**

Run:

```powershell
python -m unittest discover -s virtual-campus-source/tests -v
```

Expected: all Task 1–3 tests pass.

- [ ] **Step 6: Commit Task 3**

```powershell
git add -- virtual-campus-source/scripts/create_building.py virtual-campus-source/tests/test_building.py
git commit -m "feat: add parameterized building plans"
```

---

### Task 4: Translate primitive plans into Blender objects

**Files:**

- Create: `virtual-campus-source/scripts/blender_helpers.py`
- Create: `virtual-campus-source/tests/test_blender_helpers.py`

**Interfaces:**

- Consumes: `BoxPrimitive`, `MeshPrimitive`, and `Primitive`.
- Produces: `BlenderSceneBuilder` with `clear_scene()`, `configure_units()`, `add_primitive(primitive, collection_name)`, `save_blend(path)`, and `export_glb(path)`.
- `bpy` is imported lazily so standard Python can import every generator module without Blender.

- [ ] **Step 1: Write the failing lazy-import test**

`virtual-campus-source/tests/test_blender_helpers.py`:

```python
from pathlib import Path
import sys
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from blender_helpers import BlenderSceneBuilder


class BlenderHelpersTest(unittest.TestCase):
    def test_reports_clear_error_when_bpy_is_unavailable(self):
        with self.assertRaisesRegex(RuntimeError, "Run this command through Blender"):
            BlenderSceneBuilder()


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```powershell
python -m unittest virtual-campus-source/tests/test_blender_helpers.py -v
```

Expected: import fails because `blender_helpers` does not exist.

- [ ] **Step 3: Implement the Blender adapter**

`virtual-campus-source/scripts/blender_helpers.py`:

```python
from math import radians
from pathlib import Path
from typing import Any

from asset_types import BoxPrimitive, Color, MeshPrimitive, Primitive


def _load_bpy() -> Any:
    try:
        import bpy
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "Run this command through Blender: blender --background --python <script>"
        ) from error
    return bpy


class BlenderSceneBuilder:
    def __init__(self, bpy_module: Any = None) -> None:
        self.bpy = bpy_module if bpy_module is not None else _load_bpy()
        self._materials: dict[Color, Any] = {}

    def clear_scene(self) -> None:
        self.bpy.ops.object.select_all(action="SELECT")
        self.bpy.ops.object.delete(use_global=False)
        for collection in tuple(self.bpy.data.collections):
            self.bpy.data.collections.remove(collection)
        self._materials.clear()

    def configure_units(self) -> None:
        units = self.bpy.context.scene.unit_settings
        units.system = "METRIC"
        units.scale_length = 1.0
        units.length_unit = "METERS"

    def _collection(self, name: str) -> Any:
        collection = self.bpy.data.collections.get(name)
        if collection is None:
            collection = self.bpy.data.collections.new(name)
            self.bpy.context.scene.collection.children.link(collection)
        return collection

    def _material(self, color: Color) -> Any:
        if color in self._materials:
            return self._materials[color]
        rgb = "".join(f"{round(channel * 255):02x}" for channel in color[:3])
        material = self.bpy.data.materials.new(name=f"mat_{rgb}")
        material.diffuse_color = color
        material.use_nodes = True
        principled = material.node_tree.nodes.get("Principled BSDF")
        principled.inputs["Base Color"].default_value = color
        principled.inputs["Roughness"].default_value = 0.82
        self._materials[color] = material
        return material

    @staticmethod
    def _move_to_collection(obj: Any, collection: Any) -> None:
        for current in tuple(obj.users_collection):
            current.objects.unlink(obj)
        collection.objects.link(obj)

    def _add_box(self, primitive: BoxPrimitive, collection: Any) -> None:
        self.bpy.ops.mesh.primitive_cube_add(size=1.0, location=primitive.location)
        obj = self.bpy.context.active_object
        obj.name = primitive.name
        obj.dimensions = primitive.dimensions
        obj.rotation_euler[2] = radians(primitive.rotation_z_degrees)
        self.bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        self._move_to_collection(obj, collection)
        obj.data.materials.append(self._material(primitive.color))

    def _add_mesh(self, primitive: MeshPrimitive, collection: Any) -> None:
        mesh = self.bpy.data.meshes.new(f"{primitive.name}_mesh")
        mesh.from_pydata(primitive.vertices, [], primitive.faces)
        mesh.update()
        obj = self.bpy.data.objects.new(primitive.name, mesh)
        obj.location = primitive.location
        collection.objects.link(obj)
        obj.data.materials.append(self._material(primitive.color))

    def add_primitive(self, primitive: Primitive, collection_name: str) -> None:
        collection = self._collection(collection_name)
        if isinstance(primitive, BoxPrimitive):
            self._add_box(primitive, collection)
        elif isinstance(primitive, MeshPrimitive):
            self._add_mesh(primitive, collection)
        else:
            raise TypeError(f"unsupported primitive type: {type(primitive).__name__}")

    def save_blend(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()))

    def export_glb(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.bpy.ops.export_scene.gltf(
            filepath=str(path.resolve()),
            export_format="GLB",
            use_selection=False,
            export_yup=True,
        )
```

- [ ] **Step 4: Run the helper test**

Run:

```powershell
python -m unittest virtual-campus-source/tests/test_blender_helpers.py -v
```

Expected: one test passes with the intended non-Blender error path.

- [ ] **Step 5: Run all pure Python tests**

Run:

```powershell
python -m unittest discover -s virtual-campus-source/tests -v
```

Expected: every test passes without importing `bpy`.

- [ ] **Step 6: Commit Task 4**

```powershell
git add -- virtual-campus-source/scripts/blender_helpers.py virtual-campus-source/tests/test_blender_helpers.py
git commit -m "feat: add Blender scene adapter"
```

---

### Task 5: Generate, save, and export the test scene

**Files:**

- Create: `virtual-campus-source/scripts/export_glb.py`
- Create: `virtual-campus-source/tests/test_export_pipeline.py`

**Interfaces:**

- Consumes: `BlenderSceneBuilder`, `TerrainConfig`, `RoadConfig`, `BuildingConfig`, and their `create_*` functions.
- Produces:
  - `build_test_scene(builder)`.
  - `build_single_building(builder, mapping)`.
  - `generate_outputs(builder, blend_output, glb_output)`.
  - CLI presets `test_scene` and `building`.
- Default test outputs:
  - `virtual-campus-source/blend/test_scene.blend`
  - `virtual-campus-source/exports/test_scene.glb`

- [ ] **Step 1: Write the failing orchestration tests**

`virtual-campus-source/tests/test_export_pipeline.py`:

```python
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from export_glb import build_single_building, build_test_scene, generate_outputs


class RecordingBuilder:
    def __init__(self):
        self.cleared = False
        self.units_configured = False
        self.records = []
        self.saved_path = None
        self.exported_path = None
        self.events = []

    def clear_scene(self):
        self.cleared = True

    def configure_units(self):
        self.units_configured = True

    def add_primitive(self, primitive, collection_name):
        self.records.append((collection_name, primitive))

    def save_blend(self, path):
        self.saved_path = Path(path)
        self.events.append(("save", self.saved_path))

    def export_glb(self, path):
        self.exported_path = Path(path)
        self.events.append(("export", self.exported_path))


class ExportPipelineTest(unittest.TestCase):
    def test_test_scene_contains_required_assets(self):
        builder = RecordingBuilder()
        build_test_scene(builder)
        names = {primitive.name for _, primitive in builder.records}
        self.assertTrue(builder.cleared)
        self.assertTrue(builder.units_configured)
        self.assertIn("geo_terrain_grass", names)
        self.assertIn("geo_main_road", names)
        self.assertIn("geo_teaching_building_body", names)
        self.assertIn("roof_teaching_building", names)

    def test_single_building_uses_json_contract(self):
        builder = RecordingBuilder()
        build_single_building(
            builder,
            {
                "name": "library",
                "width": 50,
                "length": 80,
                "height": 30,
                "color": "#ead9b9",
                "roof_type": "flat",
            },
        )
        names = {primitive.name for _, primitive in builder.records}
        self.assertIn("geo_library_body", names)
        self.assertIn("roof_library", names)

    def test_generate_outputs_saves_blend_before_glb(self):
        builder = RecordingBuilder()
        with tempfile.TemporaryDirectory() as temp_dir:
            blend_path = Path(temp_dir) / "scene.blend"
            glb_path = Path(temp_dir) / "scene.glb"
            generate_outputs(builder, blend_path, glb_path)
        self.assertEqual(builder.saved_path, blend_path)
        self.assertEqual(builder.exported_path, glb_path)
        self.assertEqual(
            builder.events,
            [("save", blend_path), ("export", glb_path)],
        )


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the orchestration tests to verify they fail**

Run:

```powershell
python -m unittest virtual-campus-source/tests/test_export_pipeline.py -v
```

Expected: import fails because `export_glb` does not exist.

- [ ] **Step 3: Implement the export entry point**

`virtual-campus-source/scripts/export_glb.py`:

```python
import argparse
import json
from pathlib import Path
import sys
from typing import Any, Mapping, Sequence

SCRIPT_DIR = Path(__file__).resolve().parent
SOURCE_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from blender_helpers import BlenderSceneBuilder
from create_building import BuildingConfig, create_building
from create_road import RoadConfig, create_road
from create_terrain import TerrainConfig, create_terrain


def build_test_scene(builder: Any) -> None:
    builder.clear_scene()
    builder.configure_units()
    create_terrain(
        TerrainConfig(
            name="terrain",
            width=120.0,
            length=100.0,
            water_width=24.0,
            water_length=18.0,
            water_position=(-34.0, 24.0),
        ),
        builder,
    )
    create_road(
        RoadConfig(
            name="main_road",
            width=8.0,
            length=96.0,
            position=(0.0, -8.0),
            rotation_z_degrees=90.0,
        ),
        builder,
    )
    create_building(
        BuildingConfig(
            name="teaching_building",
            width=30.0,
            length=24.0,
            height=18.0,
            color="#e7d7b7",
            roof_type="gable",
            position=(22.0, 14.0),
        ),
        builder,
    )


def build_single_building(builder: Any, mapping: Mapping[str, Any]) -> None:
    builder.clear_scene()
    builder.configure_units()
    create_building(BuildingConfig.from_mapping(mapping), builder)


def generate_outputs(
    builder: Any,
    blend_output: Path,
    glb_output: Path,
) -> None:
    builder.save_blend(blend_output)
    builder.export_glb(glb_output)


def _arguments_after_double_dash(argv: Sequence[str]) -> list[str]:
    if "--" not in argv:
        return []
    return list(argv[argv.index("--") + 1:])


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Blender campus assets")
    parser.add_argument(
        "--preset",
        choices=("test_scene", "building"),
        default="test_scene",
    )
    parser.add_argument("--building-json")
    parser.add_argument("--blend-output")
    parser.add_argument("--glb-output")
    return parser.parse_args(list(argv))


def main(argv: Sequence[str] | None = None) -> int:
    cli_args = _arguments_after_double_dash(sys.argv) if argv is None else list(argv)
    args = parse_args(cli_args)
    builder = BlenderSceneBuilder()

    if args.preset == "test_scene":
        asset_name = "test_scene"
        build_test_scene(builder)
    else:
        if not args.building_json:
            raise ValueError("--building-json is required for the building preset")
        mapping = json.loads(args.building_json)
        build_single_building(builder, mapping)
        asset_name = BuildingConfig.from_mapping(mapping).name

    blend_output = (
        Path(args.blend_output)
        if args.blend_output
        else SOURCE_ROOT / "blend" / f"{asset_name}.blend"
    )
    glb_output = (
        Path(args.glb_output)
        if args.glb_output
        else SOURCE_ROOT / "exports" / f"{asset_name}.glb"
    )
    generate_outputs(builder, blend_output, glb_output)
    print(f"blend={blend_output.resolve()}")
    print(f"glb={glb_output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run all pure Python tests**

Run:

```powershell
python -m unittest discover -s virtual-campus-source/tests -v
```

Expected: every test passes without Blender.

- [ ] **Step 5: Run the Blender test-scene command**

After Blender is installed and available as `blender`:

```powershell
blender --background --factory-startup --python virtual-campus-source/scripts/export_glb.py -- --preset test_scene
```

Expected output includes:

```text
blend=E:\project\virtual-campus\virtual-campus-source\blend\test_scene.blend
glb=E:\project\virtual-campus\virtual-campus-source\exports\test_scene.glb
Blender quit
```

Verify:

```powershell
Get-Item virtual-campus-source/blend/test_scene.blend
Get-Item virtual-campus-source/exports/test_scene.glb
```

Expected: both files exist and have non-zero lengths.

- [ ] **Step 6: Generate a parameterized library asset**

```powershell
$libraryJson = '{"name":"library","width":50,"length":80,"height":30,"color":"#ead9b9","roof_type":"flat"}'
blender --background --factory-startup --python virtual-campus-source/scripts/export_glb.py -- --preset building --building-json $libraryJson
```

Expected:

```text
virtual-campus-source/blend/library.blend
virtual-campus-source/exports/library.glb
```

- [ ] **Step 7: Commit Task 5**

Do not stage generated `.blend` or `.glb` files.

```powershell
git add -- virtual-campus-source/scripts/export_glb.py virtual-campus-source/tests/test_export_pipeline.py
git commit -m "feat: export generated Blender scenes as GLB"
```

---

### Task 6: Verify Three.js loading and document the workflow

**Files:**

- Create: `frontend/tests/generatedAsset.test.ts`
- Create: `virtual-campus-source/README.md`

**Interfaces:**

- Consumes: `virtual-campus-source/exports/test_scene.glb` from Task 5 and the existing Three.js dependency.
- Produces: a strict opt-in generated-asset test controlled by `REQUIRE_GENERATED_GLB=1`.
- The test verifies the GLB header, Three.js parsing, and expected node names.

- [ ] **Step 1: Write the Three.js loading test before generating the artifact**

`frontend/tests/generatedAsset.test.ts`:

```typescript
import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import test from 'node:test'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

const assetUrl = new URL(
  '../../virtual-campus-source/exports/test_scene.glb',
  import.meta.url,
)
const assetExists = existsSync(assetUrl)
const assetRequired = process.env.REQUIRE_GENERATED_GLB === '1'

test(
  'Blender 生成的 GLB 可被 Three.js 加载',
  { skip: !assetExists && !assetRequired },
  async () => {
    assert.ok(
      assetExists,
      '缺少 test_scene.glb；请先运行 Blender 资产生成命令',
    )

    const bytes = readFileSync(assetUrl)
    assert.equal(bytes.toString('ascii', 0, 4), 'glTF')

    const arrayBuffer = bytes.buffer.slice(
      bytes.byteOffset,
      bytes.byteOffset + bytes.byteLength,
    ) as ArrayBuffer

    const gltf = await new Promise<Awaited<ReturnType<GLTFLoader['parseAsync']>>>(
      (resolve, reject) => {
        new GLTFLoader().parse(arrayBuffer, '', resolve, reject)
      },
    )

    assert.ok(gltf.scene.getObjectByName('geo_terrain_grass'))
    assert.ok(gltf.scene.getObjectByName('geo_main_road'))
    assert.ok(gltf.scene.getObjectByName('geo_teaching_building_body'))
  },
)
```

- [ ] **Step 2: Run strict verification before generating the GLB**

```powershell
Push-Location frontend
$env:REQUIRE_GENERATED_GLB = '1'
node --test tests/generatedAsset.test.ts
Remove-Item Env:REQUIRE_GENERATED_GLB
Pop-Location
```

Expected: FAIL with `缺少 test_scene.glb`.

- [ ] **Step 3: Generate the Blender scene and rerun strict verification**

```powershell
blender --background --factory-startup --python virtual-campus-source/scripts/export_glb.py -- --preset test_scene
Push-Location frontend
$env:REQUIRE_GENERATED_GLB = '1'
node --test tests/generatedAsset.test.ts
Remove-Item Env:REQUIRE_GENERATED_GLB
Pop-Location
```

Expected: one Three.js generated-asset test passes.

- [ ] **Step 4: Write the operator README**

`virtual-campus-source/README.md` must contain the following operational content:

````markdown
# Blender 自动化资产生成流水线

本目录用于参数化生成低多边形校园资产，保存 Blender 源文件，并导出 Three.js 可加载的 GLB。

## 目录

- `scripts/create_terrain.py`：地形、草地和水面。
- `scripts/create_road.py`：低模道路。
- `scripts/create_building.py`：参数化通用建筑。
- `scripts/export_glb.py`：生成测试场景、保存 `.blend`、导出 GLB。
- `blend/`：本地生成的 Blender 文件，不提交 Git。
- `exports/`：本地生成的 GLB，不提交 Git。
- `references/`：参考图。
- `textures/`：后续轻量标识贴图。

## 环境要求

- Python 3.10 或更高版本，用于运行纯参数测试。
- Blender，必须包含 glTF 2.0 导出器。
- Node.js 22.18 或更高版本，用于 Three.js 加载验证。

## 运行纯 Python 测试

```powershell
python -m unittest discover -s virtual-campus-source/tests -v
```

## 定位 Blender

```powershell
$blenderExe = (Get-Command blender -ErrorAction SilentlyContinue).Source
if (-not $blenderExe) {
  $blenderExe = Get-ChildItem 'C:\Program Files\Blender Foundation\Blender *\blender.exe' |
    Sort-Object FullName |
    Select-Object -Last 1 -ExpandProperty FullName
}
if (-not $blenderExe) {
  throw '未找到 Blender，请先安装并重新打开终端。'
}
```

## 生成验收测试场景

```powershell
& $blenderExe --background --factory-startup `
  --python virtual-campus-source/scripts/export_glb.py `
  -- --preset test_scene
```

输出：

- `blend/test_scene.blend`
- `exports/test_scene.glb`

测试场景包含一块草地、简单水面、一条道路和一栋教学楼。

## 生成参数化建筑

```powershell
$buildingJson = '{"name":"library","width":50,"length":80,"height":30,"color":"#ead9b9","roof_type":"flat"}'
& $blenderExe --background --factory-startup `
  --python virtual-campus-source/scripts/export_glb.py `
  -- --preset building --building-json $buildingJson
```

支持的屋顶类型：

- `flat`
- `gable`

建筑名称必须使用小写 `snake_case`，尺寸单位全部为米。

## 验证 Three.js 加载

```powershell
Push-Location frontend
$env:REQUIRE_GENERATED_GLB = '1'
node --test tests/generatedAsset.test.ts
Remove-Item Env:REQUIRE_GENERATED_GLB
Pop-Location
```

## 坐标说明

Blender 内部使用 Z 轴向上。导出时启用 glTF `+Y Up` 转换，Three.js 中结果为 Y 轴向上。建筑正门建在 Blender 的 `-Y` 面，导出后朝 Three.js 本地 `+Z`。

## 故障排查

- `blender` 找不到：使用上面的 PowerShell 片段定位 `blender.exe`。
- `No module named bpy`：不要用普通 Python 运行导出脚本，必须通过 Blender 执行。
- GLB 测试提示文件缺失：先运行测试场景生成命令。
- JSON 参数报错：确认名称为小写 `snake_case`，尺寸为正数，颜色为 `#rrggbb`。
````

- [ ] **Step 5: Run all verification commands**

Pure Python:

```powershell
python -m unittest discover -s virtual-campus-source/tests -v
```

Expected: all tests pass.

Three.js generated asset:

```powershell
Push-Location frontend
$env:REQUIRE_GENERATED_GLB = '1'
node --test tests/generatedAsset.test.ts
Remove-Item Env:REQUIRE_GENERATED_GLB
Pop-Location
```

Expected: one test passes after Blender generation.

Existing frontend suite:

```powershell
npm test
npm run build
```

Run from `frontend/`. Expected: all existing tests pass and the production build exits with code 0.

Repository checks:

```powershell
git diff --check
git status --short
```

Expected: generated `blend/*.blend` and `exports/*.glb` do not appear in Git status; only intentional source, test, and documentation files are staged.

- [ ] **Step 6: Commit Task 6**

```powershell
git add -- frontend/tests/generatedAsset.test.ts virtual-campus-source/README.md
git commit -m "test: verify Blender GLB loading in Three.js"
```

---

## Final Acceptance Checklist

- [ ] `virtual-campus-source/` contains every required directory.
- [ ] All four required Python scripts exist.
- [ ] Building input supports name, width, length, height, color, and roof type.
- [ ] Repeating the same input creates the same node names and dimensions.
- [ ] Blender scene units are metric with scale 1.0.
- [ ] Blender generates `blend/test_scene.blend`.
- [ ] Blender exports `exports/test_scene.glb`.
- [ ] The test scene contains terrain, grass, water, one road, and one teaching building.
- [ ] The generated GLB uses Y-up coordinates when parsed by Three.js.
- [ ] The actual Three.js `GLTFLoader` parses the GLB and finds the expected nodes.
- [ ] Pure Python tests, existing frontend tests, and frontend build all pass.
- [ ] Generated binaries remain ignored by Git.
- [ ] README explains generation, export, verification, parameters, and errors.
