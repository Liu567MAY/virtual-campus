import assert from 'node:assert/strict'
import test from 'node:test'
import * as THREE from 'three'
import { GroundSampler } from '../src/three/player/ground.ts'

test('ground raycast selects visible walkable surfaces and ignores building roofs', () => {
  const root = new THREE.Group()
  const mesh = (name: string, y: number) => {
    const object = new THREE.Mesh(new THREE.BoxGeometry(20, 0.1, 20))
    object.name = name
    object.position.y = y - 0.05
    root.add(object)
    return object
  }
  mesh('terrain_base', 0)
  mesh('road_bridge', 0.12)
  mesh('building_roof', 0.5)
  const ground = new GroundSampler(root)
  assert.ok(Math.abs(ground.heightAt(0, 0, 0)! - 0.12) < 0.001)
  assert.equal(ground.heightAt(100, 100, 0), null)
})

test('explicit mesh walkable metadata is honored without a naming convention', () => {
  const root = new THREE.Group()
  const path = new THREE.Mesh(new THREE.BoxGeometry(2, 0.1, 2))
  path.userData.walkable = true
  path.position.y = 0.55
  root.add(path)
  const ground = new GroundSampler(root)
  assert.ok(Math.abs(ground.heightAt(0, 0, 0)! - 0.6) < 0.001)
})

test('hidden surfaces are excluded and overhead walkable geometry cannot lift the avatar', () => {
  const root = new THREE.Group()
  const hidden = new THREE.Mesh(new THREE.BoxGeometry(2, 0.1, 2))
  hidden.name = 'path_hidden'
  hidden.visible = false
  root.add(hidden)
  const overhead = new THREE.Mesh(new THREE.BoxGeometry(2, 0.1, 2))
  overhead.name = 'bridge_overhead'
  overhead.position.y = 6
  root.add(overhead)
  assert.equal(new GroundSampler(root).heightAt(0, 0, 0), null)
})
