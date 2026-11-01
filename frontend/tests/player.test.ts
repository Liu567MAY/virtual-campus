import assert from 'node:assert/strict'
import test from 'node:test'
import * as THREE from 'three'
import { Player } from '../src/three/player/Player.ts'

const fakeWindow = new EventTarget()
Object.defineProperty(globalThis, 'window', {
  configurable: true,
  value: fakeWindow,
})

test('玩家根据键盘输入和摄像机方向更新位置', () => {
  const player = new Player()
  const camera = new THREE.PerspectiveCamera()
  camera.lookAt(1, 0, 0)
  camera.updateMatrixWorld()

  const keyDown = new Event('keydown', { cancelable: true })
  Object.defineProperty(keyDown, 'code', { value: 'KeyW' })
  fakeWindow.dispatchEvent(keyDown)

  const displacement = player.update(1, camera)

  assert.ok(displacement.x > 0)
  assert.ok(player.object.position.x > 0)
  player.dispose()
})

function key(code: string, type = 'keydown'): void {
  const event = new Event(type, { cancelable: true })
  Object.defineProperty(event, 'code', { value: code })
  fakeWindow.dispatchEvent(event)
}

test('Shift runs faster without changing player scale', () => {
  const player = new Player()
  const camera = new THREE.PerspectiveCamera()
  key('KeyW')
  const walk = player.update(0.1, camera).length()
  key('ShiftLeft')
  const run = player.update(0.1, camera).length()
  assert.ok(run > walk * 1.8)
  assert.deepEqual(player.object.scale.toArray(), [1, 1, 1])
  player.dispose()
})

test('blocked movement returns zero displacement to keep follow camera stable', () => {
  const player = new Player()
  const camera = new THREE.PerspectiveCamera()
  key('KeyW')
  const movement = player.update(0.1, camera, () => false)
  assert.equal(movement.length(), 0)
  assert.equal(player.object.position.length(), 0)
  player.dispose()
})

test('window blur clears both movement and sprint', () => {
  const player = new Player()
  const camera = new THREE.PerspectiveCamera()
  key('KeyW')
  key('ShiftLeft')
  fakeWindow.dispatchEvent(new Event('blur'))
  assert.equal(player.update(0.1, camera).length(), 0)
  key('KeyW')
  assert.ok(player.update(0.1, camera).length() < 0.5)
  player.dispose()
})

test('accepted ground height is included in player and follow-camera displacement', () => {
  const player = new Player()
  key('KeyW')
  const movement = player.update(0.1, new THREE.PerspectiveCamera(), (_from, to) => {
    to.y = 0.12
    return true
  })
  assert.equal(player.object.position.y, 0.12)
  assert.equal(movement.y, 0.12)
  player.dispose()
})

test('overview disables movement and clears held keys before returning to walk mode', () => {
  const player = new Player()
  key('KeyW')
  player.setEnabled(false)
  assert.equal(player.update(0.1, new THREE.PerspectiveCamera()).length(), 0)
  key('KeyW')
  player.setEnabled(true)
  assert.equal(player.update(0.1, new THREE.PerspectiveCamera()).length(), 0)
  player.dispose()
})
