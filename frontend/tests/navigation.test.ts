import assert from 'node:assert/strict'
import test from 'node:test'
import { canMove, isPositionSafe, validateNavigation, type NavigationData } from '../src/three/player/navigation.ts'

const campus = (overrides: Partial<NavigationData> = {}): NavigationData => ({
  boundary: [[-20, -20], [20, -20], [20, 20], [-20, 20]],
  groundHeight: 0, spawn: [0, 0, 10], landmarks: [], water: [], roads: [], colliders: [],
  ...overrides,
})

test('navigation rejects malformed or non-finite coordinates before movement starts', () => {
  assert.throws(() => validateNavigation({}), /导航/)
  assert.throws(() => validateNavigation(campus({ spawn: [NaN, 0, 0] })), /导航/)
  assert.deepEqual(validateNavigation(campus()), campus())
})

test('campus boundary keeps the whole avatar inside', () => {
  assert.equal(isPositionSafe([21, 0, 0], campus()), false)
  assert.equal(isPositionSafe([19.8, 0, 0], campus()), false)
  assert.equal(isPositionSafe([19, 0, 0], campus()), true)
})

test('visible building bounds block body movement, not overhead geometry', () => {
  const nav = campus({ colliders: [{ name: 'building', min: [1, 0, -2], max: [3, 8, 2] }] })
  assert.equal(isPositionSafe([2, 0, 0], nav), false)
  assert.equal(isPositionSafe([0.8, 0, 0], nav), false)
  assert.equal(isPositionSafe([0, 0, 3], nav), true)
  const overhead = campus({ colliders: [{ name: 'gate_beam', min: [-2, 5, -2], max: [2, 8, 2] }] })
  assert.equal(isPositionSafe([0, 0, 0], overhead), true)
})

test('movement segment cannot tunnel through a thin building collider', () => {
  const nav = campus({ colliders: [{ name: 'thin_wall', min: [0.99, 0, -5], max: [1.01, 3, 5] }] })
  assert.equal(canMove([-8, 0, 0], [8, 0, 0], nav), false)
  assert.equal(canMove([-8, 0, 8], [8, 0, 8], nav), true)
})

test('concave boundary cannot be crossed even when both endpoints are inside', () => {
  const nav = campus({ boundary: [[-10, -10], [10, -10], [10, 10], [3, 10], [3, -3], [-3, -3], [-3, 10], [-10, 10]] })
  assert.equal(canMove([-6, 0, 3], [6, 0, 3], nav), false)
})

const lake = { name: 'lake', points: [[-4, -4], [4, -4], [4, 4], [-4, 4]] as [number, number][] }
test('water and its bank margin block walking and long movement segments', () => {
  const nav = campus({ water: [lake] })
  assert.equal(isPositionSafe([0, 0, 0], nav), false)
  assert.equal(isPositionSafe([4.2, 0, 0], nav), false)
  assert.equal(canMove([-10, 0, 0], [10, 0, 0], nav), false)
})

test('only explicitly traversable road decks allow water crossing', () => {
  const road = { name: 'bridge', width: 3, points: [[-8, 0], [8, 0]] as [number, number][] }
  assert.equal(canMove([-10, 0, 0], [10, 0, 0], campus({ water: [lake], roads: [road] })), false)
  const nav = campus({ water: [lake], roads: [{ ...road, traversableWater: true }] })
  assert.equal(canMove([-10, 0, 0], [10, 0, 0], nav), true)
  assert.equal(isPositionSafe([0, 0, 1.4], nav), false)
  assert.equal(canMove([0, 0, 0], [0, 0, 8], nav), false)
})

test('very narrow water strips cannot be skipped between movement samples', () => {
  const strip = { name: 'ditch', points: [[0.991, -8], [0.999, -8], [0.999, 8], [0.991, 8]] as [number, number][] }
  assert.equal(canMove([-10, 0, 0], [10, 0, 0], campus({ water: [strip] }), 0), false)
})
