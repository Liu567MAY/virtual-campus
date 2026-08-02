import json
import math
from pathlib import Path
import re
import sys


ROOT_SECTIONS = {
    "campus_boundary",
    "terrain",
    "water",
    "roads",
    "buildings",
    "gates",
}
SNAKE_CASE = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
EPSILON = 1e-9
# Current Alpha gate markers are approximate landmarks; 60 m keeps the west
# marker on its boundary approach while rejecting interior gate placements.
GATE_BOUNDARY_TOLERANCE_METRES = 60.0
GATE_NODE_DISTANCE_METRES = 10.0
REQUIRED_BUILDING_NAMES = frozenset(
    {
        "library",
        "jingye_building",
        "lequn_building",
        "teaching_building_01",
        "teaching_building_02",
        "teaching_building_03",
        "teaching_building_04",
        "teaching_building_05",
        "teaching_building_06",
        "dormitory_zone_01",
        "dormitory_zone_02",
        "dormitory_zone_03",
        "dormitory_zone_04",
        "dormitory_zone_05",
        "north_canteen",
        "central_canteen",
        "teacher_canteen_marker",
        "old_sports_field",
        "new_sports_field",
    }
)
BUILDING_SEMANTIC_FAMILIES = (
    {
        "names": frozenset({"library"}),
        "type": "library",
        "archetype": "jingye_building",
        "floors": frozenset({5}),
        "height": 20,
        "importance": "p0",
    },
    {
        "names": frozenset({"jingye_building"}),
        "type": "teaching_building",
        "archetype": "jingye_building",
        "floors": frozenset({5}),
        "height": 20,
        "importance": "p0",
    },
    {
        "names": frozenset(
            {
                "teaching_building_01",
                "teaching_building_02",
                "teaching_building_03",
                "teaching_building_04",
                "teaching_building_05",
                "teaching_building_06",
            }
        ),
        "type": "teaching_building",
        "archetype": "jingye_building",
        "floors": frozenset({5}),
        "height": 20,
        "importance": "p1",
    },
    {
        "names": frozenset({"lequn_building"}),
        "type": "teaching_building",
        "archetype": "lequn_building",
        "floors": frozenset({5}),
        "height": 20,
        "importance": "p0",
    },
    {
        "names": frozenset(
            {
                "dormitory_zone_01",
                "dormitory_zone_02",
                "dormitory_zone_03",
                "dormitory_zone_04",
                "dormitory_zone_05",
            }
        ),
        "type": "dormitory",
        "archetype": "dormitory_block",
        "floors": frozenset({6}),
        "height": 19.8,
        "importance": "p0",
    },
    {
        "names": frozenset({"north_canteen"}),
        "type": "canteen",
        "archetype": "canteen_block",
        "floors": frozenset({3}),
        "height": 12,
        "importance": "p0",
    },
    {
        "names": frozenset({"central_canteen"}),
        "type": "canteen",
        "archetype": "canteen_block",
        "floors": frozenset({2}),
        "height": 8,
        "importance": "p0",
    },
    {
        "names": frozenset({"old_sports_field", "new_sports_field"}),
        "type": "sports_field",
        "archetype": "sports_field",
        "floors": frozenset({0}),
        "height": None,
        "importance": "p1",
    },
    {
        "names": frozenset({"teacher_canteen_marker"}),
        "type": "generic_building",
        "archetype": "teacher_canteen_marker",
        "floors": frozenset({0, 1}),
        "height": None,
        "importance": "p0",
    },
)


def load_greybox_config(path: Path) -> dict:
    with Path(path).open(encoding="utf-8") as source:
        config = json.load(source)
    if not isinstance(config, dict):
        raise ValueError("config must be a JSON object")
    return config


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _fields(record, expected, label):
    _require(isinstance(record, dict), f"{label} must be an object")
    _require(set(record) == set(expected), f"{label} required fields are {sorted(expected)}")


def _name(value, label):
    _require(isinstance(value, str) and SNAKE_CASE.fullmatch(value), f"{label} must be snake_case")


def _vector(value, label, *, y_zero=False, positive=False):
    _require(isinstance(value, list) and len(value) == 3, f"{label} must be a 3-vector")
    _require(all(_number(component) for component in value), f"{label} must be finite")
    if y_zero:
        _require(value[1] == 0, f"{label} must use Y=0")
    if positive:
        _require(all(component > 0 for component in value), f"{label} must be positive")


def _color(value, label):
    _require(isinstance(value, list) and len(value) == 4, f"{label} must be RGBA")
    _require(all(_number(component) and 0 <= component <= 1 for component in value), f"{label} must be finite RGBA")


def _xz(vector):
    return (float(vector[0]), float(vector[2]))


def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _point_on_segment(point, start, end):
    return (
        abs(_orient(start, end, point)) <= EPSILON
        and min(start[0], end[0]) - EPSILON <= point[0] <= max(start[0], end[0]) + EPSILON
        and min(start[1], end[1]) - EPSILON <= point[1] <= max(start[1], end[1]) + EPSILON
    )


def _distance_to_segment(point, start, end):
    delta_x = end[0] - start[0]
    delta_z = end[1] - start[1]
    length_squared = delta_x * delta_x + delta_z * delta_z
    if length_squared <= EPSILON:
        return math.dist(point, start)
    projection = ((point[0] - start[0]) * delta_x + (point[1] - start[1]) * delta_z) / length_squared
    projection = min(1.0, max(0.0, projection))
    nearest = (start[0] + projection * delta_x, start[1] + projection * delta_z)
    return math.dist(point, nearest)


def _point_near_polygon_boundary(point, polygon, tolerance):
    return any(
        _distance_to_segment(point, start, end) <= tolerance
        for start, end in _polygon_edges(polygon)
    )


def _segments_intersect(a, b, c, d):
    ab_c = _orient(a, b, c)
    ab_d = _orient(a, b, d)
    cd_a = _orient(c, d, a)
    cd_b = _orient(c, d, b)
    if ((ab_c > EPSILON and ab_d < -EPSILON) or (ab_c < -EPSILON and ab_d > EPSILON)) and (
        (cd_a > EPSILON and cd_b < -EPSILON) or (cd_a < -EPSILON and cd_b > EPSILON)
    ):
        return True
    return (
        _point_on_segment(c, a, b)
        or _point_on_segment(d, a, b)
        or _point_on_segment(a, c, d)
        or _point_on_segment(b, c, d)
    )


def _polygon_edges(polygon):
    return [(polygon[index - 1], polygon[index]) for index in range(len(polygon))]


def _valid_polygon(polygon):
    if len(polygon) < 3 or len(set(polygon)) != len(polygon):
        return False
    area = sum(
        polygon[index - 1][0] * polygon[index][1]
        - polygon[index][0] * polygon[index - 1][1]
        for index in range(len(polygon))
    )
    if abs(area) <= EPSILON:
        return False
    edges = _polygon_edges(polygon)
    for first_index, first in enumerate(edges):
        for second_index in range(first_index + 1, len(edges)):
            if second_index in {first_index, first_index + 1}:
                continue
            if first_index == 0 and second_index == len(edges) - 1:
                continue
            if _segments_intersect(*first, *edges[second_index]):
                return False
    return True


def _point_in_polygon(point, polygon, *, strict):
    if any(_point_on_segment(point, start, end) for start, end in _polygon_edges(polygon)):
        return not strict
    x, z = point
    inside = False
    previous = len(polygon) - 1
    for index, (current_x, current_z) in enumerate(polygon):
        previous_x, previous_z = polygon[previous]
        if ((current_z > z) != (previous_z > z)) and x < (
            (previous_x - current_x) * (z - current_z) / (previous_z - current_z) + current_x
        ):
            inside = not inside
        previous = index
    return inside


def _polygons_disjoint(first, second):
    if any(
        _segments_intersect(first_start, first_end, second_start, second_end)
        for first_start, first_end in _polygon_edges(first)
        for second_start, second_end in _polygon_edges(second)
    ):
        return False
    return not _point_in_polygon(first[0], second, strict=False) and not _point_in_polygon(
        second[0], first, strict=False
    )


def _polygon_strictly_inside(inner, outer):
    if not all(_point_in_polygon(point, outer, strict=True) for point in inner):
        return False
    return not any(
        _segments_intersect(inner_start, inner_end, outer_start, outer_end)
        for inner_start, inner_end in _polygon_edges(inner)
        for outer_start, outer_end in _polygon_edges(outer)
    )


def _rotated_rectangle(position, size, rotation):
    centre_x, centre_z = _xz(position)
    half_width = size[0] / 2
    half_length = size[2] / 2
    angle = math.radians(rotation)
    cosine = math.cos(angle)
    sine = math.sin(angle)
    return [
        (
            centre_x + local_x * cosine + local_z * sine,
            centre_z - local_x * sine + local_z * cosine,
        )
        for local_x, local_z in (
            (-half_width, -half_length),
            (half_width, -half_length),
            (half_width, half_length),
            (-half_width, half_length),
        )
    ]


def _road_rectangle(start, end, width):
    delta_x = end[0] - start[0]
    delta_z = end[1] - start[1]
    length = math.hypot(delta_x, delta_z)
    _require(length > EPSILON, "road segment endpoints must differ")
    offset_x = -delta_z / length * width / 2
    offset_z = delta_x / length * width / 2
    return [
        (start[0] + offset_x, start[1] + offset_z),
        (end[0] + offset_x, end[1] + offset_z),
        (end[0] - offset_x, end[1] - offset_z),
        (start[0] - offset_x, start[1] - offset_z),
    ]


def _validate_network(segments, road_type):
    selected = [segment for segment in segments if segment["road_type"] == road_type]
    _require(selected, f"{road_type} network must not be empty")
    used = {segment[key] for segment in selected for key in ("from", "to")}
    adjacency = {name: set() for name in used}
    for segment in selected:
        adjacency[segment["from"]].add(segment["to"])
        adjacency[segment["to"]].add(segment["from"])
    seen = set()
    pending = [next(iter(used))]
    while pending:
        current = pending.pop()
        if current not in seen:
            seen.add(current)
            pending.extend(adjacency[current] - seen)
    _require(seen == used, f"{road_type} network must be connected")


def _validate_building_semantics(building):
    name = building["name"]
    floors = building["floors"]
    height = building["size"][1]
    _require(isinstance(floors, int) and not isinstance(floors, bool) and floors >= 0, f"{name} floors must be a non-negative integer")
    family = next(
        (family for family in BUILDING_SEMANTIC_FAMILIES if name in family["names"]),
        None,
    )
    _require(family is not None, f"unrecognized building name: {name}")
    _require(building["type"] == family["type"], f"{name} functional type is invalid")
    _require(building["archetype"] == family["archetype"], f"{name} archetype is invalid")
    _require(floors in family["floors"], f"{name} floors are invalid")
    if family["height"] is not None:
        _require(math.isclose(height, family["height"]), f"{name} height is invalid")
    _require(building["importance"] == family["importance"], f"{name} importance is invalid")


def validate_greybox_config(config: dict) -> None:
    _require(isinstance(config, dict) and set(config) == ROOT_SECTIONS, "config must contain exactly six root sections")

    boundary_record = config["campus_boundary"]
    _fields(boundary_record, {"name", "points"}, "campus_boundary")
    _name(boundary_record["name"], "campus_boundary.name")
    _require(isinstance(boundary_record["points"], list), "campus boundary points must be a list")
    for index, point in enumerate(boundary_record["points"]):
        _vector(point, f"campus_boundary.points[{index}]", y_zero=True)
    boundary = [_xz(point) for point in boundary_record["points"]]
    _require(_valid_polygon(boundary), "campus boundary polygon is invalid")

    terrain = config["terrain"]
    _fields(terrain, {"name", "position", "size", "color"}, "terrain")
    _name(terrain["name"], "terrain.name")
    _require(terrain["name"] == "campus_base", "terrain.name must be campus_base")
    _vector(terrain["position"], "terrain.position", y_zero=True)
    _vector(terrain["size"], "terrain.size", positive=True)
    _color(terrain["color"], "terrain.color")
    terrain_x, terrain_z = _xz(terrain["position"])
    half_width = terrain["size"][0] / 2
    half_length = terrain["size"][2] / 2
    _require(
        all(
            terrain_x - half_width <= x <= terrain_x + half_width
            and terrain_z - half_length <= z <= terrain_z + half_length
            for x, z in boundary
        ),
        "terrain must contain every campus boundary point",
    )

    water = config["water"]
    _require(isinstance(water, list) and len(water) == 1, "water must contain exactly one element")
    water_polygons = []
    for water_index, body in enumerate(water):
        _fields(body, {"name", "points", "color"}, f"water[{water_index}]")
        _name(body["name"], f"water[{water_index}].name")
        _require(body["name"] == "songshan_lake", "water must contain exactly one element named songshan_lake")
        _require(isinstance(body["points"], list), f"water[{water_index}] points must be a list")
        for point_index, point in enumerate(body["points"]):
            _vector(point, f"water[{water_index}].points[{point_index}]", y_zero=True)
        polygon = [_xz(point) for point in body["points"]]
        _require(_valid_polygon(polygon), f"water[{water_index}] polygon is invalid")
        _require(_polygon_strictly_inside(polygon, boundary), f"water[{water_index}] polygon must lie inside campus")
        _color(body["color"], f"water[{water_index}].color")
        water_polygons.append(polygon)

    roads = config["roads"]
    _fields(roads, {"nodes", "segments"}, "roads")
    _require(isinstance(roads["nodes"], list) and roads["nodes"], "road nodes must not be empty")
    _require(isinstance(roads["segments"], list) and roads["segments"], "road segments must not be empty")
    nodes = {}
    for index, node in enumerate(roads["nodes"]):
        _fields(node, {"name", "position"}, f"roads.nodes[{index}]")
        _name(node["name"], f"roads.nodes[{index}].name")
        _vector(node["position"], f"roads.nodes[{index}].position", y_zero=True)
        nodes[node["name"]] = _xz(node["position"])
    connections = set()
    for index, segment in enumerate(roads["segments"]):
        _fields(segment, {"name", "from", "to", "width", "road_type"}, f"roads.segments[{index}]")
        _name(segment["name"], f"roads.segments[{index}].name")
        _name(segment["from"], f"roads.segments[{index}].from")
        _name(segment["to"], f"roads.segments[{index}].to")
        _require(segment["from"] in nodes and segment["to"] in nodes, f"roads.segments[{index}] has unknown endpoint")
        _require(_number(segment["width"]) and segment["width"] > 0, f"roads.segments[{index}] width must be positive")
        _require(
            isinstance(segment["road_type"], str) and segment["road_type"] in {"vehicle_road", "pedestrian_path"},
            f"roads.segments[{index}] road_type is invalid",
        )
        expected_width = 6 if segment["road_type"] == "vehicle_road" else 3
        _require(segment["width"] == expected_width, f"roads.segments[{index}] width must be {expected_width}")
        connection = frozenset((segment["from"], segment["to"]))
        _require(
            connection not in connections,
            f"roads.segments[{index}] has duplicate undirected road connection",
        )
        connections.add(connection)

    buildings = config["buildings"]
    _require(isinstance(buildings, list) and buildings, "buildings must not be empty")
    building_polygons = []
    building_names = []
    for index, building in enumerate(buildings):
        _fields(
            building,
            {"name", "type", "archetype", "floors", "position", "size", "rotation", "importance", "color"},
            f"buildings[{index}]",
        )
        _name(building["name"], f"buildings[{index}].name")
        _vector(building["position"], f"buildings[{index}].position", y_zero=True)
        _vector(building["size"], f"buildings[{index}].size", positive=True)
        _require(_number(building["rotation"]), f"buildings[{index}].rotation must be finite")
        _require(building["importance"] in {"p0", "p1", "p2"}, f"buildings[{index}].importance is invalid")
        _color(building["color"], f"buildings[{index}].color")
        _validate_building_semantics(building)
        footprint = _rotated_rectangle(building["position"], building["size"], building["rotation"])
        _require(_polygon_strictly_inside(footprint, boundary), f"{building['name']} footprint must lie inside campus")
        building_names.append(building["name"])
        building_polygons.append((building["name"], footprint))
    _require(set(building_names) == REQUIRED_BUILDING_NAMES, "required building names are invalid")
    for first_index, (first_name, first) in enumerate(building_polygons):
        for second_name, second in building_polygons[first_index + 1 :]:
            _require(_polygons_disjoint(first, second), f"building footprints overlap or touch: {first_name}, {second_name}")
    for building_name, building_polygon in building_polygons:
        for water_index, water_polygon in enumerate(water_polygons):
            _require(
                _polygons_disjoint(building_polygon, water_polygon),
                f"{building_name} footprint must not touch water[{water_index}]",
            )

    gates = config["gates"]
    _require(isinstance(gates, list) and gates, "gates must not be empty")
    gate_positions = {}
    for index, gate in enumerate(gates):
        _fields(gate, {"name", "position", "rotation", "type"}, f"gates[{index}]")
        _name(gate["name"], f"gates[{index}].name")
        _vector(gate["position"], f"gates[{index}].position", y_zero=True)
        _require(_number(gate["rotation"]), f"gates[{index}].rotation must be finite")
        _require(gate["type"] == "campus_gate_marker", f"gates[{index}].type is invalid")
        gate_point = _xz(gate["position"])
        _require(
            not any(_point_in_polygon(gate_point, water_polygon, strict=False) for water_polygon in water_polygons),
            f"{gate['name']} must not lie inside or touch water",
        )
        _require(
            not any(_point_in_polygon(gate_point, building_polygon, strict=False) for _, building_polygon in building_polygons),
            f"{gate['name']} must not lie inside or touch a building footprint",
        )
        _require(
            _point_near_polygon_boundary(gate_point, boundary, GATE_BOUNDARY_TOLERANCE_METRES),
            f"{gate['name']} must lie within {GATE_BOUNDARY_TOLERANCE_METRES:g} m of the campus boundary",
        )
        gate_positions[gate["name"]] = gate["position"]
    _require(set(gate_positions) == {"north_gate", "south_gate", "west_gate"}, "gate names are invalid")
    _require(gate_positions["south_gate"] == [0, 0, 0], "south_gate must be exactly [0, 0, 0]")
    distance = math.dist(gate_positions["north_gate"], gate_positions["south_gate"])
    _require(abs(distance - 810) <= 40.5, "north/south gate distance must be within 5% of 810 m")
    named_records = [boundary_record, terrain, *water, *roads["nodes"], *roads["segments"], *buildings, *gates]
    names = [record["name"] for record in named_records]
    _require(len(names) == len(set(names)), "all names must be unique")

    derived_object_names = [
        f"geo_{terrain['name']}",
        f"geo_{terrain['name']}_grass",
        f"geo_{terrain['name']}_water",
        *(f"geo_{segment['name']}" for segment in roads["segments"]),
        *(f"geo_{building['name']}_body" for building in buildings),
        *(f"roof_{building['name']}" for building in buildings),
    ]
    _require(
        len(derived_object_names) == len(set(derived_object_names)),
        "derived Blender object names must be unique",
    )

    _validate_network(roads["segments"], "vehicle_road")
    _validate_network(roads["segments"], "pedestrian_path")
    for segment in roads["segments"]:
        road = _road_rectangle(nodes[segment["from"]], nodes[segment["to"]], segment["width"])
        _require(_polygon_strictly_inside(road, boundary), f"road {segment['name']} rectangle must lie strictly inside campus boundary")
        for water_index, water_polygon in enumerate(water_polygons):
            _require(_polygons_disjoint(road, water_polygon), f"road {segment['name']} must not touch water[{water_index}]")
        for building_name, building_polygon in building_polygons:
            _require(_polygons_disjoint(road, building_polygon), f"road {segment['name']} must not touch building {building_name}")

    for gate_name, gate_position in gate_positions.items():
        for node_prefix, road_type in (("vehicle", "vehicle_road"), ("pedestrian", "pedestrian_path")):
            node_name = f"{node_prefix}_{gate_name}_node"
            _require(node_name in nodes, f"{gate_name} must have {node_name}")
            _require(
                any(
                    segment["road_type"] == road_type and node_name in {segment["from"], segment["to"]}
                    for segment in roads["segments"]
                ),
                f"{node_name} must belong to a {road_type}",
            )
            _require(
                math.dist(_xz(gate_position), nodes[node_name]) <= GATE_NODE_DISTANCE_METRES,
                f"{node_name} must be within {GATE_NODE_DISTANCE_METRES:g} m of {gate_name}",
            )


def _default_config_path():
    return Path(__file__).resolve().parents[1] / "references" / "xianlin_greybox.json"


def main():
    path = _default_config_path()
    try:
        validate_greybox_config(load_greybox_config(path))
    except (OSError, json.JSONDecodeError, TypeError, OverflowError, ValueError) as error:
        print(f"{path.name}: invalid: {error}", file=sys.stderr)
        return 1
    print(f"{path.name}: valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
