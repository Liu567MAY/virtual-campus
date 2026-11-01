import assert from 'node:assert/strict'
import test from 'node:test'
import * as THREE from 'three'
import { calculateMovement } from '../src/three/player/movement.ts'

const idleInput = {
  forward: false,
  backward: false,
  left: false,
  right: false,
}

test('W 键沿摄像机朝向移动', () => {
  const camera = new THREE.PerspectiveCamera()
  camera.lookAt(1, 0, 0)
  camera.updateMatrixWorld()

  const movement = calculateMovement(camera, {
    ...idleInput,
    forward: true,
  })

  assert.ok(movement.distanceTo(new THREE.Vector3(1, 0, 0)) < 0.000001)
})

test('斜向移动速度保持一致', () => {
  const camera = new THREE.PerspectiveCamera()
  camera.lookAt(0, 0, -1)
  camera.updateMatrixWorld()

  const movement = calculateMovement(camera, {
    ...idleInput,
    forward: true,
    right: true,
  })

  assert.ok(Math.abs(movement.length() - 1) < 0.000001)
})

test('A 和 D 对应摄像机左右方向', () => {
  const camera = new THREE.PerspectiveCamera()
  camera.lookAt(0, 0, -1)
  camera.updateMatrixWorld()

  const right = calculateMovement(camera, {
    ...idleInput,
    right: true,
  })
  const left = calculateMovement(camera, {
    ...idleInput,
    left: true,
  })

  assert.ok(right.distanceTo(new THREE.Vector3(1, 0, 0)) < 0.000001)
  assert.ok(left.distanceTo(new THREE.Vector3(-1, 0, 0)) < 0.000001)
})

test('没有按键时不移动', () => {
  const camera = new THREE.PerspectiveCamera()

  const movement = calculateMovement(camera, idleInput)

  assert.equal(movement.length(), 0)
})
