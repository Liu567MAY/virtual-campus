import assert from 'node:assert/strict'
import test from 'node:test'
import { findRoadRoute, validateRoadGraph, type RoadGraph, type RoadNode, type RoadEdge } from '../src/three/layout/roadGraph.ts'
import type { NavigationData, Point2 } from '../src/three/player/navigation.ts'

const campus = (overrides: Partial<NavigationData> = {}): NavigationData => ({
  boundary: [[-30, -30], [30, -30], [30, 30], [-30, 30]],
  groundHeight: 0, spawn: [-10, 0, 0], landmarks: [], water: [], roads: [], colliders: [],
  ...overrides,
})
const node = (id: string, x: number, z: number): RoadNode => ({ id, position: [x, z] })
const edge = (id: string, from: string, to: string, width = 2): RoadEdge => ({ id, from, to, kind: 'WalkPath', width })
const line = (width = 2): RoadGraph => ({ nodes: [node('west', -10, 0), node('east', 10, 0)], edges: [edge('crossing', 'west', 'east', width)] })
const rectangle = (x1: number, z1: number, x2: number, z2: number): Point2[] => [[x1, z1], [x2, z1], [x2, z2], [x1, z2]]

test('shortest routes minimize distance rather than number of edges, preserve junctions, and work in reverse', () => {
  const graph: RoadGraph = {
    nodes: [node('start', 0, 0), node('detour', 0, 10), node('one', 2, 0), node('two', 4, 0), node('end', 6, 0)],
    edges: [edge('long_a', 'start', 'detour'), edge('long_b', 'detour', 'end'), edge('short_a', 'start', 'one'), edge('short_b', 'one', 'two'), edge('short_c', 'two', 'end')],
  }
  const before = structuredClone(graph)
  assert.deepEqual(findRoadRoute(graph, 'start', 'end'), {
    nodeIds: ['start', 'one', 'two', 'end'], edgeIds: ['short_a', 'short_b', 'short_c'],
    points: [[0, 0.12, 0], [2, 0.12, 0], [4, 0.12, 0], [6, 0.12, 0]], length: 6,
  })
  const reverse = findRoadRoute(graph, 'end', 'start', 0.25)!
  assert.deepEqual(reverse.nodeIds, ['end', 'two', 'one', 'start'])
  assert.deepEqual(reverse.edgeIds, ['short_c', 'short_b', 'short_a'])
  assert.ok(reverse.points.every(p => p[1] === 0.25))
  assert.deepEqual(graph, before)
})

test('missing and unreachable destinations return null, while staying at a valid node is a zero-length route', () => {
  const graph = line()
  graph.nodes.push(node('island', 12, 12))
  assert.equal(findRoadRoute(graph, 'west', 'island'), null)
  assert.equal(findRoadRoute(graph, 'missing', 'east'), null)
  assert.equal(findRoadRoute(graph, 'west', 'east', NaN), null)
  assert.deepEqual(findRoadRoute(graph, 'west', 'west'), { nodeIds: ['west'], edgeIds: [], points: [[-10, 0.12, 0]], length: 0 })
})

test('a four-way junction shared by all road segments is connected and fully safe', () => {
  const graph: RoadGraph = {
    nodes: [node('center', 0, 0), node('west', -10, 0), node('east', 10, 0), node('north', 0, -10), node('south', 0, 10)],
    edges: ['west', 'east', 'north', 'south'].map(id => edge(id, 'center', id)),
  }
  const report = validateRoadGraph(graph, campus())
  assert.deepEqual(report.issues, [])
  assert.deepEqual(report.roadWidthIssues, [])
  assert.equal(report.passed, true)
  assert.equal(report.fullWidthPassed, true)
  assert.equal(report.components.length, 1)
  assert.deepEqual(findRoadRoute(graph, 'west', 'north')!.nodeIds, ['west', 'center', 'north'])
})

test('visual X crossings cannot stand in for graph junctions', () => {
  const graph = line()
  graph.nodes.push(node('north', 0, -10), node('south', 0, 10))
  graph.edges.push(edge('vertical', 'north', 'south'))
  const report = validateRoadGraph(graph, campus())
  assert.equal(report.passed, false)
  assert.equal(report.components.length, 2)
  assert.ok(report.issues.some(issue => /intersect without a shared junction/.test(issue)))
  assert.equal(findRoadRoute(graph, 'west', 'north'), null)
})

test('T junctions and overlapping collinear edges must split the underlying road', () => {
  const graph = line()
  graph.nodes.push(node('junction', 0, 0), node('north', 0, -10))
  graph.edges.push(edge('stem', 'north', 'junction'))
  assert.ok(validateRoadGraph(graph, campus()).issues.some(issue => /split at junction node junction/.test(issue)))
  const overlap = line()
  overlap.nodes.push(node('middle', 0, 0))
  overlap.edges.push(edge('overlap', 'west', 'middle'))
  assert.ok(validateRoadGraph(overlap, campus()).issues.some(issue => /split at junction node middle/.test(issue)))
})

test('nearly coincident endpoints require one shared node id', () => {
  const graph = line()
  graph.nodes.push(node('east_copy', 10.005, 0), node('north', 10, 10))
  graph.edges.push(edge('north_arm', 'east_copy', 'north'))
  const report = validateRoadGraph(graph, campus())
  assert.ok(report.issues.some(issue => /Coincident nodes east and east_copy/.test(issue)))
})

test('malformed graph data is reported without allowing a route through it', () => {
  const graph = line()
  graph.nodes.push(node('west', -9, 0), node('bad', NaN, 0), node('island', 15, 15))
  graph.edges.push(edge('crossing', 'west', 'east'), edge('missing', 'east', 'absent'), edge('self', 'east', 'east'), edge('bad_width', 'west', 'east', Infinity))
  const report = validateRoadGraph(graph, campus())
  for (const pattern of [/Duplicate node/, /Duplicate edge/, /non-finite/, /missing or invalid endpoint/, /self-loop/, /invalid width/, /Isolated node: island/]) {
    assert.ok(report.issues.some(issue => pattern.test(issue)), `Missing diagnostic: ${pattern}`)
  }
  assert.equal(report.passed, false)
  assert.equal(findRoadRoute(graph, 'west', 'east'), null)
})

test('empty graphs, reverse duplicate connections, and zero-length edges are invalid', () => {
  assert.equal(validateRoadGraph({ nodes: [], edges: [] }, campus()).passed, false)
  const graph = line()
  graph.edges.push(edge('reverse', 'east', 'west'))
  assert.ok(validateRoadGraph(graph, campus()).issues.some(issue => /duplicates an existing connection/.test(issue)))
  const zero: RoadGraph = { nodes: [node('a', 0, 0), node('b', 0, 0)], edges: [edge('zero', 'a', 'b')] }
  assert.ok(validateRoadGraph(zero, campus()).issues.some(issue => /zero length/.test(issue)))
})

test('continuous obstacle checks detect thin lakes and buildings between safe endpoints', () => {
  for (const nav of [
    campus({ water: [{ name: 'thin_lake', points: rectangle(0.991, -8, 0.999, 8) }] }),
    campus({ colliders: [{ name: 'thin_building', min: [0.991, 0, -8], max: [0.999, 8, 8] }] }),
  ]) {
    const report = validateRoadGraph(line(), nav)
    assert.equal(report.passed, false)
    assert.ok(report.issues.some(issue => /crossing crosses/.test(issue)))
  }
})

test('an avatar needs 0.35m clearance even when the road centerline avoids a wall', () => {
  const nav = campus({ colliders: [{ name: 'wall', min: [-1, 0, 0.2], max: [1, 5, 2] }] })
  assert.equal(validateRoadGraph(line(), nav).passed, false)
})

test('green area intersections are continuous and include tangency and avatar clearance', () => {
  for (const points of [rectangle(0.991, -4, 0.999, 4), rectangle(-2, 0, 2, 4), rectangle(-2, 0.2, 2, 4)]) {
    const report = validateRoadGraph(line(), campus(), [{ name: 'protected_lawn', points }])
    assert.ok(report.issues.some(issue => /crosses green area protected_lawn/.test(issue)))
  }
  const malformed = validateRoadGraph(line(), campus(), [{ name: 'bad', points: [[0, NaN]] }])
  assert.equal(malformed.passed, false)
})

test('full road width catches enclosed water, building and green patches without misreporting centerline safety', () => {
  const graph = line(8)
  const nav = campus({
    water: [{ name: 'pond', points: rectangle(-6, 2, -5, 3) }],
    colliders: [{ name: 'shed', min: [5, 0, 2], max: [6, 4, 3] }],
  })
  const report = validateRoadGraph(graph, nav, [{ name: 'flowerbed', points: rectangle(-1, 2, 1, 3) }])
  assert.equal(report.passed, true)
  assert.equal(report.fullWidthPassed, false)
  for (const name of ['pond', 'shed', 'flowerbed']) assert.ok(report.roadWidthIssues.some(issue => issue.includes(name)))
})

test('boundary protrusions and unsafe nodes are reported, while overhead beams allow walking', () => {
  const graph: RoadGraph = { nodes: [node('near', 29, -5), node('far', 29, 5)], edges: [edge('wide', 'near', 'far', 4)] }
  const report = validateRoadGraph(graph, campus())
  assert.equal(report.passed, true)
  assert.equal(report.fullWidthPassed, false)
  graph.nodes[0].position[0] = 29.8
  assert.ok(validateRoadGraph(graph, campus()).issues.some(issue => /Node near is outside/.test(issue)))
  const overhead = campus({ colliders: [{ name: 'high_beam', min: [-2, 5, -2], max: [2, 8, 2] }] })
  assert.equal(validateRoadGraph(line(), overhead).fullWidthPassed, true)
})
