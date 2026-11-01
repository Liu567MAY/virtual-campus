import { canMove, isPositionSafe, type NavigationData, type Point2, type Point3 } from '../player/navigation.ts'

export interface RoadNode {
  id: string
  /** Three.js X, Z coordinates. */
  position: Point2
  label?: string
}

export interface RoadEdge {
  id: string
  from: string
  to: string
  kind: 'MainRoad' | 'WalkPath'
  width: number
}

export interface RoadGraph {
  nodes: RoadNode[]
  edges: RoadEdge[]
}

export interface RoadRoute {
  nodeIds: string[]
  edgeIds: string[]
  points: Point3[]
  length: number
}

export interface RoadGraphReport {
  /** Structural validity and avatar clearance along every centerline. */
  passed: boolean
  issues: string[]
  components: string[][]
  /** Separate from centerline safety, including road margins near entrance walls. */
  roadWidthIssues: string[]
  fullWidthPassed: boolean
  nodeCount: number
  edgeCount: number
}

export interface GreenArea {
  name: string
  points: Point2[]
}

const EPSILON = 1e-7
const NODE_MERGE_DISTANCE = 0.01
const AVATAR_RADIUS = 0.35
const ROAD_SURFACE = 0.12
const distance = (a: Point2, b: Point2): number => Math.hypot(b[0] - a[0], b[1] - a[1])
const toPoint3 = (point: Point2, height: number): Point3 => [point[0], height, point[1]]

function pointSegmentDistance(p: Point2, a: Point2, b: Point2): number {
  const dx = b[0] - a[0], dz = b[1] - a[1]
  const lengthSquared = dx * dx + dz * dz
  const t = lengthSquared ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / lengthSquared)) : 0
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz)
}

function onSegment(p: Point2, a: Point2, b: Point2): boolean {
  return pointSegmentDistance(p, a, b) <= EPSILON
}

function segmentsIntersect(a: Point2, b: Point2, c: Point2, d: Point2): boolean {
  const orient = (p: Point2, q: Point2, r: Point2): number => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
  const abC = orient(a, b, c), abD = orient(a, b, d)
  const cdA = orient(c, d, a), cdB = orient(c, d, b)
  if (((abC > 0 && abD < 0) || (abC < 0 && abD > 0)) && ((cdA > 0 && cdB < 0) || (cdA < 0 && cdB > 0))) return true
  return onSegment(a, c, d) || onSegment(b, c, d) || onSegment(c, a, b) || onSegment(d, a, b)
}

function segmentDistance(a: Point2, b: Point2, c: Point2, d: Point2): number {
  return segmentsIntersect(a, b, c, d) ? 0 : Math.min(pointSegmentDistance(a, c, d), pointSegmentDistance(b, c, d), pointSegmentDistance(c, a, b), pointSegmentDistance(d, a, b))
}

function inside(point: Point2, polygon: Point2[]): boolean {
  let result = false
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const a = polygon[i], b = polygon[j]
    if (onSegment(point, a, b)) return true
    if ((a[1] > point[1]) !== (b[1] > point[1]) && point[0] < (b[0] - a[0]) * (point[1] - a[1]) / (b[1] - a[1]) + a[0]) result = !result
  }
  return result
}

function segmentTouchesPolygon(a: Point2, b: Point2, polygon: Point2[], radius = 0): boolean {
  return inside(a, polygon) || inside(b, polygon) || polygon.some((p, i) => segmentDistance(a, b, p, polygon[(i + 1) % polygon.length]) <= radius + EPSILON)
}

function polygonsTouch(a: Point2[], b: Point2[]): boolean {
  return a.some((p, i) => segmentTouchesPolygon(p, a[(i + 1) % a.length], b)) || b.some(p => inside(p, a))
}

function graphStructure(graph: RoadGraph): { nodes: Map<string, RoadNode>; validEdges: RoadEdge[]; issues: string[] } {
  const nodes = new Map<string, RoadNode>()
  const edgeIds = new Set<string>()
  const connections = new Set<string>()
  const validEdges: RoadEdge[] = []
  const issues: string[] = []
  if (!graph.nodes.length) issues.push('Road graph has no nodes')
  for (const node of graph.nodes) {
    if (typeof node.id !== 'string' || !node.id.trim()) {
      issues.push('Road node has an empty or invalid id')
      continue
    }
    if (nodes.has(node.id)) {
      issues.push(`Duplicate node id: ${node.id}`)
      continue
    }
    if (!Array.isArray(node.position) || node.position.length !== 2 || !node.position.every(Number.isFinite)) {
      issues.push(`Node ${node.id} has non-finite or invalid coordinates`)
      continue
    }
    nodes.set(node.id, node)
  }
  for (const edge of graph.edges) {
    let valid = true
    if (typeof edge.id !== 'string' || !edge.id.trim()) {
      issues.push('Road edge has an empty or invalid id')
      valid = false
    }
    if (edgeIds.has(edge.id)) {
      issues.push(`Duplicate edge id: ${edge.id}`)
      valid = false
    }
    edgeIds.add(edge.id)
    if (!nodes.has(edge.from) || !nodes.has(edge.to)) {
      issues.push(`Edge ${edge.id} references a missing or invalid endpoint: ${edge.from}, ${edge.to}`)
      valid = false
    }
    if (edge.from === edge.to) {
      issues.push(`Edge ${edge.id} is a self-loop`)
      valid = false
    }
    if (!Number.isFinite(edge.width) || edge.width <= 0) {
      issues.push(`Edge ${edge.id} has invalid width`)
      valid = false
    }
    if (edge.kind !== 'MainRoad' && edge.kind !== 'WalkPath') {
      issues.push(`Edge ${edge.id} has invalid kind`)
      valid = false
    }
    if (!valid) continue
    const connection = JSON.stringify([edge.from, edge.to].sort())
    if (connections.has(connection)) {
      issues.push(`Edge ${edge.id} duplicates an existing connection`)
      continue
    }
    connections.add(connection)
    if (distance(nodes.get(edge.from)!.position, nodes.get(edge.to)!.position) <= EPSILON) {
      issues.push(`Edge ${edge.id} has zero length`)
      continue
    }
    validEdges.push(edge)
  }
  return { nodes, validEdges, issues }
}

/** Undirected, distance-weighted shortest path. Each consecutive point is one graph edge. */
export function findRoadRoute(graph: RoadGraph, startId: string, endId: string, surfaceHeight = ROAD_SURFACE): RoadRoute | null {
  if (!Number.isFinite(surfaceHeight)) return null
  const { nodes, validEdges, issues } = graphStructure(graph)
  if (issues.length || !nodes.has(startId) || !nodes.has(endId)) return null
  const adjacency = new Map<string, { to: string; edgeId: string; length: number }[]>([...nodes.keys()].map(id => [id, []]))
  for (const edge of validEdges) {
    const length = distance(nodes.get(edge.from)!.position, nodes.get(edge.to)!.position)
    adjacency.get(edge.from)!.push({ to: edge.to, edgeId: edge.id, length })
    adjacency.get(edge.to)!.push({ to: edge.from, edgeId: edge.id, length })
  }
  const distances = new Map<string, number>([[startId, 0]])
  const previous = new Map<string, { nodeId: string; edgeId: string }>()
  const unvisited = new Set(nodes.keys())
  while (unvisited.size) {
    let current: string | undefined
    let shortest = Infinity
    for (const id of unvisited) {
      const candidate = distances.get(id) ?? Infinity
      if (candidate < shortest) {
        current = id
        shortest = candidate
      }
    }
    if (current === undefined) return null
    if (current === endId) {
      const nodeIds = [current], edgeIds: string[] = []
      while (nodeIds[0] !== startId) {
        const step = previous.get(nodeIds[0])!
        nodeIds.unshift(step.nodeId)
        edgeIds.unshift(step.edgeId)
      }
      return { nodeIds, edgeIds, points: nodeIds.map(id => toPoint3(nodes.get(id)!.position, surfaceHeight)), length: shortest }
    }
    unvisited.delete(current)
    for (const neighbor of adjacency.get(current)!) {
      if (!unvisited.has(neighbor.to)) continue
      const candidate = shortest + neighbor.length
      if (candidate < (distances.get(neighbor.to) ?? Infinity)) {
        distances.set(neighbor.to, candidate)
        previous.set(neighbor.to, { nodeId: current, edgeId: neighbor.edgeId })
      }
    }
  }
  return null
}

/** Checks topology, full movement segments, and the entire rendered road footprint. */
export function validateRoadGraph(graph: RoadGraph, navigation: NavigationData, greenAreas: GreenArea[] = []): RoadGraphReport {
  const { nodes, validEdges, issues } = graphStructure(graph)
  const roadWidthIssues: string[] = []
  const adjacency = new Map<string, string[]>([...nodes.keys()].map(id => [id, []]))
  for (const edge of validEdges) {
    adjacency.get(edge.from)!.push(edge.to)
    adjacency.get(edge.to)!.push(edge.from)
  }
  const components: string[][] = []
  const unseen = new Set(nodes.keys())
  while (unseen.size) {
    const queue = [unseen.values().next().value!]
    unseen.delete(queue[0])
    for (let i = 0; i < queue.length; i++) {
      for (const neighbor of adjacency.get(queue[i])!) {
        if (unseen.delete(neighbor)) queue.push(neighbor)
      }
    }
    components.push(queue)
  }
  if (components.length > 1) issues.push(`Road graph is disconnected: ${components.length} components`)
  for (const [id, neighbors] of adjacency) {
    if (!neighbors.length) issues.push(`Isolated node: ${id}`)
  }
  const nodeList = [...nodes.values()]
  for (let i = 0; i < nodeList.length; i++) {
    const node = nodeList[i]
    if (!isPositionSafe(toPoint3(node.position, ROAD_SURFACE), navigation, AVATAR_RADIUS)) issues.push(`Node ${node.id} is outside safe navigable space`)
    for (let j = i + 1; j < nodeList.length; j++) {
      if (distance(node.position, nodeList[j].position) <= NODE_MERGE_DISTANCE) issues.push(`Coincident nodes ${node.id} and ${nodeList[j].id} must use one shared id`)
    }
  }
  const validGreenAreas = greenAreas.filter(area => {
    const valid = Array.isArray(area.points) && area.points.length >= 3 && area.points.every(p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite))
    if (!valid) issues.push(`Green area ${area.name} has invalid polygon coordinates`)
    return valid
  })
  for (let i = 0; i < validEdges.length; i++) {
    const edge = validEdges[i]
    const a = nodes.get(edge.from)!.position, b = nodes.get(edge.to)!.position
    for (const node of nodeList) {
      if (node.id !== edge.from && node.id !== edge.to && onSegment(node.position, a, b)) issues.push(`Edge ${edge.id} must be split at junction node ${node.id}`)
    }
    for (let j = i + 1; j < validEdges.length; j++) {
      const other = validEdges[j]
      const sharedNode = edge.from === other.from || edge.from === other.to || edge.to === other.from || edge.to === other.to
      if (!sharedNode && segmentsIntersect(a, b, nodes.get(other.from)!.position, nodes.get(other.to)!.position)) issues.push(`Edges ${edge.id} and ${other.id} intersect without a shared junction node`)
    }
    if (!canMove(toPoint3(a, ROAD_SURFACE), toPoint3(b, ROAD_SURFACE), navigation, AVATAR_RADIUS)) issues.push(`Edge ${edge.id} crosses water, a building, or the campus boundary with ${AVATAR_RADIUS}m avatar clearance`)
    for (const area of validGreenAreas) {
      if (segmentTouchesPolygon(a, b, area.points, AVATAR_RADIUS)) issues.push(`Edge ${edge.id} crosses green area ${area.name} or its avatar clearance`)
    }
    const length = distance(a, b)
    const nx = -(b[1] - a[1]) / length * edge.width / 2
    const nz = (b[0] - a[0]) / length * edge.width / 2
    const footprint: Point2[] = [[a[0] + nx, a[1] + nz], [b[0] + nx, b[1] + nz], [b[0] - nx, b[1] - nz], [a[0] - nx, a[1] - nz]]
    if (footprint.some((p, index) => !canMove(toPoint3(p, ROAD_SURFACE), toPoint3(footprint[(index + 1) % footprint.length], ROAD_SURFACE), navigation, 0))) roadWidthIssues.push(`Edge ${edge.id} road margin touches unsafe navigable space`)
    // Polygon overlap also catches small obstacles enclosed entirely by a wide road.
    for (const water of navigation.water) {
      if (polygonsTouch(footprint, water.points)) roadWidthIssues.push(`Edge ${edge.id} road footprint touches water ${water.name}`)
    }
    for (const area of validGreenAreas) {
      if (polygonsTouch(footprint, area.points)) roadWidthIssues.push(`Edge ${edge.id} road footprint touches green area ${area.name}`)
    }
    for (const collider of navigation.colliders) {
      const { min, max } = collider
      if (max[1] <= ROAD_SURFACE + 0.15 || min[1] >= ROAD_SURFACE + 1.78) continue
      const rectangle: Point2[] = [[min[0], min[2]], [max[0], min[2]], [max[0], max[2]], [min[0], max[2]]]
      if (polygonsTouch(footprint, rectangle)) roadWidthIssues.push(`Edge ${edge.id} road footprint touches building ${collider.name}`)
    }
  }
  return { passed: issues.length === 0, issues, components, roadWidthIssues, fullWidthPassed: issues.length === 0 && roadWidthIssues.length === 0, nodeCount: graph.nodes.length, edgeCount: graph.edges.length }
}
