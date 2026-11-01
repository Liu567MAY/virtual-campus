import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { Player } from '../src/three/player/Player.ts'

const asset = new URL('../public/models/characters/campus_boy_v2_animated.glb', import.meta.url)

class InputWindow extends EventTarget {
  readonly listeners = new Map<string, Set<EventListenerOrEventListenerObject>>()

  override addEventListener(type: string, listener: EventListenerOrEventListenerObject | null, options?: AddEventListenerOptions | boolean): void {
    if (listener) {
      const set = this.listeners.get(type) ?? new Set()
      set.add(listener)
      this.listeners.set(type, set)
    }
    super.addEventListener(type, listener, options)
  }

  override removeEventListener(type: string, listener: EventListenerOrEventListenerObject | null, options?: EventListenerOptions | boolean): void {
    if (listener) this.listeners.get(type)?.delete(listener)
    super.removeEventListener(type, listener, options)
  }

  key(code: string, type = 'keydown', target?: object, repeat = false): Event {
    const event = new Event(type, { cancelable: true })
    Object.defineProperties(event, { code: { value: code }, repeat: { value: repeat } })
    if (target) Object.defineProperty(event, 'target', { value: target })
    this.dispatchEvent(event)
    return event
  }
}

async function fixture() {
  // Each fixture owns its parsed geometries and materials: disposing one player
  // must not invalidate another fixture's avatar or leave global input handlers.
  const bytes = await readFile(asset)
  const gltf = await new GLTFLoader().parseAsync(
    bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '',
  )
  const previousWindow = Object.getOwnPropertyDescriptor(globalThis, 'window')
  const input = new InputWindow()
  Object.defineProperty(globalThis, 'window', { configurable: true, value: input })
  const player = new Player()
  const camera = new THREE.PerspectiveCamera()
  camera.lookAt(0, 0, -1)
  camera.updateMatrixWorld(true)
  const bones: THREE.Bone[] = []
  const skins: THREE.SkinnedMesh[] = []
  gltf.scene.traverse(node => {
    if ((node as THREE.Bone).isBone) bones.push(node as THREE.Bone)
    if ((node as THREE.SkinnedMesh).isSkinnedMesh) skins.push(node as THREE.SkinnedMesh)
  })
  const root = bones.find(bone => bone.name === 'Root')!
  const foot = bones.find(bone => bone.name.replaceAll('.', '') === 'FootL')!
  let disposed = false
  const dispose = () => {
    if (!disposed) player.dispose()
    disposed = true
  }
  return {
    player, camera, input, gltf, bones, skins, root, foot,
    attach: () => player.setAvatar(gltf.scene, gltf.animations),
    advance(seconds: number, allowMove: (from: THREE.Vector3, to: THREE.Vector3) => boolean = () => true) {
      const steps = Math.max(1, Math.ceil(seconds * 60))
      for (let i = 0; i < steps; i++) player.update(seconds / steps, camera, allowMove)
      player.object.updateMatrixWorld(true)
    },
    dispose,
    close() {
      dispose()
      if (previousWindow) Object.defineProperty(globalThis, 'window', previousWindow)
      else Reflect.deleteProperty(globalThis, 'window')
    },
  }
}

test('campus player attaches the real v2 GLB at its authored scale with 22 bones and four clips', async () => {
  const f = await fixture()
  try {
    assert.equal(f.player.object.children.length, 0, 'no placeholder mesh before the avatar is loaded')
    f.attach()
    assert.equal(f.bones.length, 22)
    assert.equal(f.skins.length, 173)
    assert.deepEqual(f.gltf.animations.map(clip => clip.name).sort(), ['idle', 'jump', 'run', 'walk'])
    assert.ok(f.root && f.foot, 'exported Root and left-foot bones exist')
    assert.deepEqual(f.player.object.scale.toArray(), [1, 1, 1])
    assert.deepEqual(f.gltf.scene.scale.toArray(), [1, 1, 1])
    // No renderer runs in Node; refresh the whole armature before asking a
    // SkinnedMesh for its posed bounds (meshes precede bones in the hierarchy).
    f.player.object.updateMatrixWorld(true)
    const size = new THREE.Box3().setFromObject(f.player.object).getSize(new THREE.Vector3())
    assert.ok(size.y > 1.90 && size.y < 2.02, `authored height preserved: ${size.y}`)
    assert.equal(f.player.animationState, 'idle')
  } finally { f.close() }
})

test('actual displacement drives idle, walk and run at the matching 3 / 6.5 metre speeds', async () => {
  const f = await fixture()
  try {
    f.attach()
    f.input.key('KeyW')
    const walk = f.player.update(0.1, f.camera)
    assert.equal(f.player.animationState, 'walk')
    assert.ok(Math.abs(walk.length() - 0.3) < 1e-6)
    f.input.key('ShiftLeft')
    const run = f.player.update(0.1, f.camera)
    assert.equal(f.player.animationState, 'run')
    assert.ok(Math.abs(run.length() - 0.65) < 1e-6)
    const blocked = f.player.update(0.1, f.camera, () => false)
    assert.equal(blocked.length(), 0)
    assert.equal(f.player.animationState, 'idle', 'pressing against a wall does not play a running cycle')
    f.input.key('KeyW', 'keyup')
    f.input.key('ShiftLeft', 'keyup')
    f.advance(0.3)
    assert.equal(f.player.animationState, 'idle')
  } finally { f.close() }
})

test('real walk and run bones keep animating through multiple cycles without moving the visual root horizontally', async () => {
  const f = await fixture()
  try {
    f.attach()
    f.input.key('KeyW')
    f.advance(0.4)
    const poseA = f.foot.quaternion.clone().normalize()
    f.advance(0.1)
    assert.ok(poseA.angleTo(f.foot.quaternion.clone().normalize()) > 0.005, 'the loaded walk clip changes a foot bone')
    f.advance(2.0)
    assert.equal(f.player.animationState, 'walk')
    f.input.key('ShiftRight')
    f.advance(0.4)
    const poseB = f.foot.quaternion.clone().normalize()
    f.advance(0.08)
    assert.ok(poseB.angleTo(f.foot.quaternion.clone().normalize()) > 0.005, 'the loaded run clip changes a foot bone')
    f.advance(1.5)
    assert.equal(f.player.animationState, 'run')
    assert.ok(Math.abs(f.root.position.x) < 1e-5 && Math.abs(f.root.position.z) < 1e-5)
  } finally { f.close() }
})

test('Space plays the baked jump once while player ground height and camera target stay stable', async () => {
  const f = await fixture()
  try {
    f.attach()
    f.player.object.position.set(5, 0.12, -8)
    const targetBefore = f.player.getCameraTarget(new THREE.Vector3()).clone()
    const event = f.input.key('Space')
    assert.equal(event.defaultPrevented, true, 'game Space does not scroll the page')
    f.advance(0.55)
    assert.equal(f.player.animationState, 'jump')
    assert.ok(f.root.position.y > 0.20 && f.root.position.y < 0.35, `one baked jump height: ${f.root.position.y}`)
    assert.deepEqual(f.player.object.position.toArray(), [5, 0.12, -8])
    assert.ok(f.player.getCameraTarget(new THREE.Vector3()).distanceTo(targetBefore) < 1e-8)
    f.advance(0.9)
    assert.equal(f.player.animationState, 'idle')
    assert.ok(Math.abs(f.root.position.y) < 1e-5)
    f.input.key('Space', 'keydown', undefined, true)
    f.advance(0.5)
    assert.equal(f.player.animationState, 'idle', 'holding Space cannot repeatedly jump')
    f.input.key('Space', 'keyup')
    f.input.key('Space')
    f.advance(0.1)
    assert.equal(f.player.animationState, 'jump', 'a fresh press can start the next jump')
  } finally { f.close() }
})

test('landing chooses walk, run or idle from current input and accepted movement', async () => {
  const f = await fixture()
  try {
    f.attach()
    f.input.key('KeyW')
    f.input.key('Space')
    f.advance(1.5)
    assert.equal(f.player.animationState, 'walk')
    f.input.key('Space', 'keyup')
    f.input.key('ShiftLeft')
    f.input.key('Space')
    f.advance(1.5)
    assert.equal(f.player.animationState, 'run')
    f.input.key('Space', 'keyup')
    f.input.key('Space')
    f.advance(1.5, () => false)
    assert.equal(f.player.animationState, 'idle', 'blocked landing returns to idle even while movement keys are held')
  } finally { f.close() }
})

test('text editing keeps Space and WASD instead of triggering the character', async () => {
  const f = await fixture()
  try {
    f.attach()
    for (const target of [{ tagName: 'INPUT' }, { tagName: 'TEXTAREA' }, { tagName: 'SELECT' }, { isContentEditable: true }]) {
      const space = f.input.key('Space', 'keydown', target)
      const move = f.input.key('KeyW', 'keydown', target)
      f.advance(0.1)
      assert.equal(space.defaultPrevented, false)
      assert.equal(move.defaultPrevented, false)
      assert.equal(f.player.animationState, 'idle')
      assert.equal(f.player.object.position.length(), 0)
    }
    f.input.key('Space')
    f.advance(0.1)
    assert.equal(f.player.animationState, 'jump', 'typing Space did not latch the gameplay jump key')
  } finally { f.close() }
})

test('window blur releases sprint and movement, including keys held during a jump', async () => {
  const f = await fixture()
  try {
    f.attach()
    f.input.key('KeyW')
    f.input.key('ShiftLeft')
    f.input.key('Space')
    f.advance(0.3)
    f.input.dispatchEvent(new Event('blur'))
    const position = f.player.object.position.clone()
    f.advance(1.5)
    assert.equal(f.player.animationState, 'idle')
    assert.ok(f.player.object.position.distanceTo(position) < 1e-8)
    f.input.key('KeyW')
    assert.ok(Math.abs(f.player.update(0.1, f.camera).length() - 0.3) < 1e-6, 'sprint is not stuck after blur')
    f.input.key('Space')
    f.advance(0.1)
    assert.equal(f.player.animationState, 'jump', 'Space is not stuck after blur')
  } finally { f.close() }
})

test('overview immediately resets the jump and does not replay held input when walking resumes', async () => {
  const f = await fixture()
  try {
    f.attach()
    f.input.key('KeyW')
    f.input.key('ShiftLeft')
    f.input.key('Space')
    f.advance(0.55)
    assert.ok(f.root.position.y > 0.2)
    f.player.setEnabled(false)
    assert.equal(f.player.animationState, 'idle')
    assert.ok(Math.abs(f.root.position.y) < 1e-5, 'jump elevation resets immediately')
    const position = f.player.object.position.clone()
    f.input.key('KeyW')
    f.input.key('Space')
    f.advance(0.5)
    assert.ok(f.player.object.position.distanceTo(position) < 1e-8)
    f.player.setEnabled(true)
    f.advance(0.2)
    assert.equal(f.player.animationState, 'idle')
    assert.ok(f.player.object.position.distanceTo(position) < 1e-8)
    f.input.key('KeyW')
    assert.ok(Math.abs(f.player.update(0.1, f.camera).length() - 0.3) < 1e-6)
  } finally { f.close() }
})

test('disposing the player releases avatar geometries, materials and all keyboard handlers', async () => {
  const f = await fixture()
  try {
    f.attach()
    const geometry = new Set(f.skins.map(mesh => mesh.geometry))
    const material = new Set(f.skins.flatMap(mesh => Array.isArray(mesh.material) ? mesh.material : [mesh.material]))
    const disposedGeometry = new Set<THREE.BufferGeometry>()
    const disposedMaterial = new Set<THREE.Material>()
    geometry.forEach(item => item.addEventListener('dispose', () => disposedGeometry.add(item)))
    material.forEach(item => item.addEventListener('dispose', () => disposedMaterial.add(item)))
    assert.ok([...f.input.listeners.values()].some(set => set.size > 0))
    f.dispose()
    assert.equal(disposedGeometry.size, geometry.size)
    assert.equal(disposedMaterial.size, material.size)
    assert.ok([...f.input.listeners.values()].every(set => set.size === 0))
  } finally { f.close() }
})
