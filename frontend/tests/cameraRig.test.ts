import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import * as THREE from 'three'
import { CameraCollision } from '../src/three/player/cameraCollision.ts'

test('collision clamp does not overwrite the camera used by orbit controls', async () => {
  const source = await readFile(new URL('../src/three/scene/createScene.ts', import.meta.url), 'utf8')
  assert.match(source, /new OrbitControls\(orbitCamera, canvas\)/)
  const { updateRenderCamera } = await import('../src/three/scene/cameraRig.ts')
  const wall = new THREE.Mesh(new THREE.BoxGeometry(2, 2, 2))
  wall.position.z = 1.351
  const collision = new CameraCollision(wall)
  const camera = new THREE.PerspectiveCamera()
  const orbitCamera = new THREE.PerspectiveCamera()
  const target = new THREE.Vector3()
  orbitCamera.position.set(0, 0, 9)
  orbitCamera.lookAt(target)
  updateRenderCamera(camera, orbitCamera, target, collision)
  assert.equal(camera.position.length(), 0, 'reproduces the close-wall zero-distance clamp')
  assert.deepEqual(orbitCamera.position.toArray(), [0, 0, 9], 'control camera retains its orbit direction')
  updateRenderCamera(camera, orbitCamera, target, collision)
  assert.deepEqual(orbitCamera.position.toArray(), [0, 0, 9], 'the following frame cannot inherit a collapsed orbit')
  assert.ok(camera.quaternion.equals(orbitCamera.quaternion))
  updateRenderCamera(camera, orbitCamera, target)
  assert.deepEqual(camera.position.toArray(), [0, 0, 9], 'overview uses the unclamped orbit')
})
