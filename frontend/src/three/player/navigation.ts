export type Point2 = [number, number]
export type Point3 = [number, number, number]
export interface NavigationData {
  boundary: Point2[]
  water: { name: string; points: Point2[] }[]
  colliders: { name: string; min: Point3; max: Point3 }[]
  spawn: Point3
  landmarks: { name: string; position: Point3 }[]
  groundHeight: number
  roads: { name: string; width: number; points: Point2[]; traversableWater?: boolean; bridge?: boolean }[]
}

export function validateNavigation(value: unknown): NavigationData {
  const nav = value as NavigationData
  const point = (v: unknown, size: number): boolean => Array.isArray(v) && v.length === size && v.every(Number.isFinite)
  const polygon = (v: unknown, minimum: number): boolean => Array.isArray(v) && v.length >= minimum && v.every(p => point(p, 2))
  if (!nav || !polygon(nav.boundary, 3) || !point(nav.spawn, 3) || !Number.isFinite(nav.groundHeight)
    || !Array.isArray(nav.water) || !nav.water.every(w => typeof w.name === 'string' && polygon(w.points, 3))
    || !Array.isArray(nav.colliders) || !nav.colliders.every(c => typeof c.name === 'string' && point(c.min, 3) && point(c.max, 3) && c.min.every((v, i) => v <= c.max[i]))
    || !Array.isArray(nav.landmarks) || !nav.landmarks.every(l => typeof l.name === 'string' && point(l.position, 3))
    || !Array.isArray(nav.roads) || !nav.roads.every(r => typeof r.name === 'string' && Number.isFinite(r.width) && r.width > 0 && polygon(r.points, 2))) {
    throw new Error('校园导航数据格式无效，无法安全开始漫游')
  }
  return nav
}

const EPSILON = 1e-8
const cross = (a: Point2, b: Point2): number => a[0] * b[1] - a[1] * b[0]
const subtract = (a: Point2, b: Point2): Point2 => [a[0] - b[0], a[1] - b[1]]

function distanceToEdge(p: Point2, a: Point2, b: Point2): number {
  const dx = b[0] - a[0], dz = b[1] - a[1]
  const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz || 1)))
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz)
}

function inside(p: Point2, polygon: Point2[]): boolean {
  let result = false
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const a = polygon[i], b = polygon[j]
    if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) result = !result
  }
  return result
}

function edges(polygon: Point2[]): [Point2, Point2][] {
  return polygon.map((p, i) => [p, polygon[(i + 1) % polygon.length]])
}

function crossing(a: Point2, b: Point2, c: Point2, d: Point2): number | null {
  const r = subtract(b, a), s = subtract(d, c), denominator = cross(r, s)
  if (Math.abs(denominator) < EPSILON) return null
  const t = cross(subtract(c, a), s) / denominator
  const u = cross(subtract(c, a), r) / denominator
  return t >= 0 && t <= 1 && u >= 0 && u <= 1 ? t : null
}

function segmentDistance(a: Point2, b: Point2, c: Point2, d: Point2): number {
  return crossing(a, b, c, d) !== null ? 0 : Math.min(distanceToEdge(a, c, d), distanceToEdge(b, c, d), distanceToEdge(c, a, b), distanceToEdge(d, a, b))
}

function bridgeDecks(navigation: NavigationData, radius: number): Point2[][] {
  const decks: Point2[][] = []
  for (const road of navigation.roads) {
    if (road.traversableWater !== true && road.bridge !== true) continue
    const halfWidth = road.width / 2 - radius
    if (halfWidth <= 0) continue
    for (let i = 1; i < road.points.length; i++) {
      const a = road.points[i - 1], b = road.points[i]
      const length = Math.hypot(b[0] - a[0], b[1] - a[1])
      if (!length) continue
      const x = -(b[1] - a[1]) / length * halfWidth, z = (b[0] - a[0]) / length * halfWidth
      decks.push([[a[0] + x, a[1] + z], [b[0] + x, b[1] + z], [b[0] - x, b[1] - z], [a[0] - x, a[1] - z]])
    }
  }
  return decks
}

function waterSafe(p: Point2, navigation: NavigationData, radius: number, decks: Point2[][]): boolean {
  const wet = navigation.water.some(w => inside(p, w.points) || edges(w.points).some(([a, b]) => distanceToEdge(p, a, b) <= radius + EPSILON))
  return !wet || decks.some(deck => inside(p, deck))
}

function blocksHeight(min: Point3, max: Point3, fromY: number, toY: number): boolean {
  return max[1] > Math.min(fromY, toY) + 0.15 && min[1] < Math.max(fromY, toY) + 1.78
}

export function isPositionSafe(position: Point3, navigation: NavigationData, radius = 0.35): boolean {
  if (!position.every(Number.isFinite)) return false
  const p: Point2 = [position[0], position[2]]
  if (!inside(p, navigation.boundary) || edges(navigation.boundary).some(([a, b]) => distanceToEdge(p, a, b) <= radius + EPSILON)) return false
  if (!waterSafe(p, navigation, radius, bridgeDecks(navigation, radius))) return false
  return !navigation.colliders.some(({ min, max }) => blocksHeight(min, max, position[1], position[1])
    && p[0] >= min[0] - radius && p[0] <= max[0] + radius && p[1] >= min[2] - radius && p[1] <= max[2] + radius)
}

// Add every intersection with the shoreline's swept-radius boundary, not just frame samples.
function edgeEvents(from: Point2, to: Point2, a: Point2, b: Point2, radius: number, events: number[]): void {
  const t = crossing(from, to, a, b)
  if (t !== null) events.push(t)
  const length = Math.hypot(b[0] - a[0], b[1] - a[1])
  if (!length || !radius) return
  const nx = -(b[1] - a[1]) / length * radius, nz = (b[0] - a[0]) / length * radius
  for (const sign of [-1, 1]) {
    const offset = crossing(from, to, [a[0] + nx * sign, a[1] + nz * sign], [b[0] + nx * sign, b[1] + nz * sign])
    if (offset !== null) events.push(offset)
  }
  const direction = subtract(to, from), aa = direction[0] ** 2 + direction[1] ** 2
  if (aa < EPSILON) return
  for (const endpoint of [a, b]) {
    const local = subtract(from, endpoint)
    const bb = 2 * (local[0] * direction[0] + local[1] * direction[1])
    const cc = local[0] ** 2 + local[1] ** 2 - radius ** 2
    const discriminant = bb * bb - 4 * aa * cc
    if (discriminant < 0) continue
    for (const sign of [-1, 1]) {
      const hit = (-bb + sign * Math.sqrt(discriminant)) / (2 * aa)
      if (hit >= 0 && hit <= 1) events.push(hit)
    }
  }
}

export function canMove(from: Point3, to: Point3, navigation: NavigationData, radius = 0.35): boolean {
  if (!isPositionSafe(from, navigation, radius) || !isPositionSafe(to, navigation, radius)) return false
  const a: Point2 = [from[0], from[2]], b: Point2 = [to[0], to[2]]
  if (edges(navigation.boundary).some(([c, d]) => segmentDistance(a, b, c, d) <= radius + EPSILON)) return false
  for (const { min, max } of navigation.colliders) {
    if (!blocksHeight(min, max, from[1], to[1])) continue
    const rectangle: Point2[] = [[min[0] - radius, min[2] - radius], [max[0] + radius, min[2] - radius], [max[0] + radius, max[2] + radius], [min[0] - radius, max[2] + radius]]
    if (edges(rectangle).some(([c, d]) => segmentDistance(a, b, c, d) < EPSILON)) return false
  }
  if (!navigation.water.length) return true
  const decks = bridgeDecks(navigation, radius)
  const events = [0, 1]
  for (const water of navigation.water) {
    for (const [c, d] of edges(water.points)) edgeEvents(a, b, c, d, radius, events)
  }
  for (const deck of decks) {
    for (const [c, d] of edges(deck)) edgeEvents(a, b, c, d, 0, events)
  }
  events.sort((x, y) => x - y)
  const safeAt = (t: number): boolean => waterSafe([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], navigation, radius, decks)
  return events.every((t, i) => safeAt(t) && (i === 0 || safeAt((t + events[i - 1]) / 2)))
}
