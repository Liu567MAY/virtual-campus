import type * as THREE from 'three'
import type { CameraCollision } from '../player/cameraCollision.ts'

export function updateRenderCamera(camera: THREE.Camera, orbitCamera: THREE.Camera, target: THREE.Vector3, collision?: CameraCollision): void {
  // A wall may squeeze the view all the way to the target. Keep that correction
  // out of OrbitControls so its next update retains the user's angle and zoom.
  camera.position.copy(collision ? collision.resolve(target, orbitCamera.position) : orbitCamera.position)
  camera.quaternion.copy(orbitCamera.quaternion)
}
