"""Pure-Python planning for low-poly Three.js Y-up road networks."""

from dataclasses import dataclass
import math

from asset_types import MeshPrimitive, Vec3, ensure_snake_case, parse_hex_color


def _finite_number(label: str, value: float) -> None:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")


def _positive_finite(label: str, value: float) -> None:
    _finite_number(label, value)
    if value <= 0:
        raise ValueError(f"{label} must be a positive finite number")


def _vec3(label: str, value: Vec3) -> Vec3:
    if not isinstance(value, tuple) or len(value) != 3:
        raise ValueError(f"{label} must be an (x, y, z) tuple")
    for component in value:
        _finite_number(label, component)
    return value


@dataclass(frozen=True)
class RoadNode:
    name: str
    position: Vec3

    def __post_init__(self) -> None:
        ensure_snake_case(self.name)
        _vec3("position", self.position)


@dataclass(frozen=True)
class RoadSegment:
    name: str
    start_node: str
    end_node: str
    width: float
    thickness: float = 0.12
    elevation: float = 0.1
    color: str = "#777b80"

    def __post_init__(self) -> None:
        ensure_snake_case(self.name)
        ensure_snake_case(self.start_node)
        ensure_snake_case(self.end_node)
        _positive_finite("width", self.width)
        _positive_finite("thickness", self.thickness)
        _finite_number("elevation", self.elevation)
        parse_hex_color(self.color)


@dataclass(frozen=True)
class RoadNetwork:
    name: str
    nodes: tuple[RoadNode, ...]
    segments: tuple[RoadSegment, ...]

    def __post_init__(self) -> None:
        ensure_snake_case(self.name)
        if not isinstance(self.nodes, tuple) or not self.nodes:
            raise ValueError("nodes must be a non-empty tuple")
        if not isinstance(self.segments, tuple) or not self.segments:
            raise ValueError("segments must be a non-empty tuple")
        if not all(isinstance(node, RoadNode) for node in self.nodes):
            raise ValueError("nodes must contain RoadNode values")
        if not all(isinstance(segment, RoadSegment) for segment in self.segments):
            raise ValueError("segments must contain RoadSegment values")

        node_by_name = {node.name: node for node in self.nodes}
        if len(node_by_name) != len(self.nodes):
            raise ValueError("node names must be unique")
        segment_names = {segment.name for segment in self.segments}
        if len(segment_names) != len(self.segments):
            raise ValueError("segment names must be unique")

        connections: set[frozenset[str]] = set()
        for segment in self.segments:
            if segment.start_node not in node_by_name or segment.end_node not in node_by_name:
                raise ValueError("segment endpoints must exist in the network")
            if segment.start_node == segment.end_node:
                raise ValueError("segment endpoints must be distinct")
            start = node_by_name[segment.start_node].position
            end = node_by_name[segment.end_node].position
            horizontal_length = math.hypot(end[0] - start[0], end[2] - start[2])
            if not math.isfinite(horizontal_length) or horizontal_length == 0:
                raise ValueError("segment must have non-zero horizontal length")
            if not all(math.isfinite(height) for height in (segment.elevation, segment.elevation + segment.thickness)):
                raise ValueError("segment elevations must be finite")
            connection = frozenset((segment.start_node, segment.end_node))
            if connection in connections:
                raise ValueError("duplicate undirected node connection")
            connections.add(connection)


@dataclass(frozen=True)
class RoadConnection:
    node_name: str
    connected_node_names: tuple[str, ...]

    def __post_init__(self) -> None:
        ensure_snake_case(self.node_name)
        if not isinstance(self.connected_node_names, tuple):
            raise ValueError("connected node names must be a tuple")
        for node_name in self.connected_node_names:
            ensure_snake_case(node_name)
        if self.node_name in self.connected_node_names:
            raise ValueError("a node cannot connect to itself")
        if (
            len(set(self.connected_node_names)) != len(self.connected_node_names)
            or tuple(sorted(self.connected_node_names)) != self.connected_node_names
        ):
            raise ValueError("connected node names must be sorted and unique")


def _segment_mesh(segment: RoadSegment, start: Vec3, end: Vec3) -> MeshPrimitive:
    dx = end[0] - start[0]
    dz = end[2] - start[2]
    length = math.hypot(dx, dz)
    perpendicular_x = -dz / length * segment.width / 2
    perpendicular_z = dx / length * segment.width / 2
    bottom = segment.elevation
    top = bottom + segment.thickness
    vertices = (
        (start[0] + perpendicular_x, bottom, start[2] + perpendicular_z),
        (start[0] - perpendicular_x, bottom, start[2] - perpendicular_z),
        (end[0] - perpendicular_x, bottom, end[2] - perpendicular_z),
        (end[0] + perpendicular_x, bottom, end[2] + perpendicular_z),
        (start[0] + perpendicular_x, top, start[2] + perpendicular_z),
        (start[0] - perpendicular_x, top, start[2] - perpendicular_z),
        (end[0] - perpendicular_x, top, end[2] - perpendicular_z),
        (end[0] + perpendicular_x, top, end[2] + perpendicular_z),
    )
    if any(not math.isfinite(value) for vertex in vertices for value in vertex):
        raise ValueError("road mesh vertices must be finite")
    return MeshPrimitive(
        name=f"geo_{segment.name}",
        vertices=vertices,
        faces=((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)),
        location=(0.0, 0.0, 0.0),
        color=parse_hex_color(segment.color),
    )


def road_primitives(network: RoadNetwork) -> tuple[MeshPrimitive, ...]:
    """Create a Y-up mesh prism for every road segment, in input order."""
    nodes = {node.name: node.position for node in network.nodes}
    return tuple(_segment_mesh(segment, nodes[segment.start_node], nodes[segment.end_node]) for segment in network.segments)


def road_connections(network: RoadNetwork) -> tuple[RoadConnection, ...]:
    """List each node's directly connected neighbours in node input order."""
    neighbours = {node.name: set() for node in network.nodes}
    for segment in network.segments:
        neighbours[segment.start_node].add(segment.end_node)
        neighbours[segment.end_node].add(segment.start_node)
    return tuple(
        RoadConnection(node.name, tuple(sorted(neighbours[node.name])))
        for node in network.nodes
    )
