import * as THREE from 'three'

export interface MovementInput {
  forward: boolean
  backward: boolean
  left: boolean
  right: boolean
}

const UP = new THREE.Vector3(0, 1, 0)

export function calculateMovement(
  camera: THREE.Camera,
  input: MovementInput,
): THREE.Vector3 {
  const forward = camera.getWorldDirection(new THREE.Vector3())
  // 移动只发生在地面平面，摄像机俯仰不会改变玩家高度。
  forward.y = 0

  if (forward.lengthSq() === 0) {
    return new THREE.Vector3()
  }

  forward.normalize()
  const right = new THREE.Vector3().crossVectors(forward, UP).normalize()
  const movement = new THREE.Vector3()

  if (input.forward) movement.add(forward)
  if (input.backward) movement.sub(forward)
  if (input.right) movement.add(right)
  if (input.left) movement.sub(right)

  return movement.lengthSq() > 0 ? movement.normalize() : movement
}
