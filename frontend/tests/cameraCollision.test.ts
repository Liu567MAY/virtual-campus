import assert from 'node:assert/strict'
import test from 'node:test'
import * as THREE from 'three'

const modulePath = '../src/three/player/cameraCollision.ts'

function wall(root: THREE.Object3D, z: number, name = 'building_wall'): THREE.Mesh {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(2, 2, 2))
  mesh.name = name
  mesh.position.z = z
  root.add(mesh)
  return mesh
}

test('camera stops 0.4 metres before a cube wall without mutating its inputs', async () => {
  const { CameraCollision } = await import(modulePath)
  const root = new THREE.Group()
  wall(root, 5)
  const target = new THREE.Vector3()
  const desired = new THREE.Vector3(0, 0, 10)
  const resolved = new CameraCollision(root).resolve(target, desired)
  assert.ok(Math.abs(resolved.z - 3.6) < 1e-6)
  assert.deepEqual(resolved.toArray().slice(0, 2), [0, 0])
  assert.deepEqual(target.toArray(), [0, 0, 0])
  assert.deepEqual(desired.toArray(), [0, 0, 10])
})

test('a clear segment preserves the full desired distance', async () => {
  const { CameraCollision } = await import(modulePath)
  const root = new THREE.Group()
  wall(root, 15)
  wall(root, -5)
  const desired = new THREE.Vector3(0, 0, 10)
  const resolved = new CameraCollision(root).resolve(new THREE.Vector3(), desired)
  assert.deepEqual(resolved.toArray(), desired.toArray())
  assert.notEqual(resolved, desired)
})

test('the nearest blocker wins regardless of traversal order', async () => {
  const { CameraCollision } = await import(modulePath)
  const root = new THREE.Group()
  wall(root, 8)
  wall(root, 4)
  const resolved = new CameraCollision(root).resolve(new THREE.Vector3(), new THREE.Vector3(0, 0, 10))
  assert.ok(Math.abs(resolved.z - 2.6) < 1e-6)
})

test('hidden meshes and descendants of hidden groups are nonblocking', async () => {
  const { CameraCollision } = await import(modulePath)
  const root = new THREE.Group()
  wall(root, 3).visible = false
  const hiddenGroup = new THREE.Group()
  hiddenGroup.visible = false
  root.add(hiddenGroup)
  wall(hiddenGroup, 5)
  const desired = new THREE.Vector3(0, 0, 10)
  assert.deepEqual(new CameraCollision(root).resolve(new THREE.Vector3(), desired).toArray(), desired.toArray())
})

test('terrain, road, path, water and explicitly walkable meshes are excluded', async () => {
  const { CameraCollision } = await import(modulePath)
  for (const name of ['terrain_base', 'ROAD-main', 'path.deck', 'water lake', 'custom_deck']) {
    const root = new THREE.Group()
    const mesh = wall(root, 5, name)
    if (name === 'custom_deck') mesh.userData.walkable = true
    const desired = new THREE.Vector3(0, 0, 10)
    assert.deepEqual(new CameraCollision(root).resolve(new THREE.Vector3(), desired).toArray(), desired.toArray(), name)
  }
})

test('mesh bounds are only a broad phase and do not block an opening', async () => {
  const { CameraCollision } = await import(modulePath)
  const root = new THREE.Group()
  const arch = new THREE.Mesh(new THREE.TorusGeometry(2, 0.25, 8, 16))
  arch.position.z = 5
  root.add(arch)
  const desired = new THREE.Vector3(0, 0, 10)
  assert.deepEqual(new CameraCollision(root).resolve(new THREE.Vector3(), desired).toArray(), desired.toArray())
})

test('bounds outside the camera segment skip detailed mesh raycasting', async () => {
  const { CameraCollision } = await import(modulePath)
  const root = new THREE.Group()
  const distant = wall(root, 5)
  distant.position.x = 10
  const beyond = wall(root, 20)
  let raycastCount = 0
  for (const mesh of [distant, beyond]) {
    const original = mesh.raycast.bind(mesh)
    mesh.raycast = (raycaster, hits) => {
      raycastCount++
      original(raycaster, hits)
    }
  }
  new CameraCollision(root).resolve(new THREE.Vector3(), new THREE.Vector3(0, 0, 10))
  assert.equal(raycastCount, 0)
})

test('world transforms are included when caching mesh bounds', async () => {
  const { CameraCollision } = await import(modulePath)
  const root = new THREE.Group()
  root.position.set(10, 3, 20)
  wall(root, 5)
  const resolved = new CameraCollision(root).resolve(new THREE.Vector3(10, 3, 20), new THREE.Vector3(10, 3, 30))
  assert.ok(resolved.distanceTo(new THREE.Vector3(10, 3, 23.6)) < 1e-6)
})

test('a zero-length segment stays finite and an immediate blocker never moves behind the target', async () => {
  const { CameraCollision } = await import(modulePath)
  const root = new THREE.Group()
  wall(root, 1.2)
  const collision = new CameraCollision(root)
  const target = new THREE.Vector3()
  assert.deepEqual(collision.resolve(target, target).toArray(), [0, 0, 0])
  assert.deepEqual(collision.resolve(target, new THREE.Vector3(0, 0, 10)).toArray(), [0, 0, 0])
})
