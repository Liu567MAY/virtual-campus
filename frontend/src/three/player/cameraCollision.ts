import * as THREE from 'three'

export class CameraCollision {
  private readonly blockers: { mesh: THREE.Mesh; bounds: THREE.Box3 }[] = []
  private readonly raycaster = new THREE.Raycaster()
  private readonly direction = new THREE.Vector3()
  private readonly boundsHit = new THREE.Vector3()

  constructor(root: THREE.Object3D) {
    root.updateWorldMatrix(true, true)
    root.traverseVisible(object => {
      if (!(object instanceof THREE.Mesh) || object.userData.walkable === true || /^(terrain|road|path|water)(?:[_\s.-]|$)/i.test(object.name)) return
      // Campus geometry is static: cache each mesh's own world bounds once.
      object.geometry.computeBoundingBox()
      const bounds = object.geometry.boundingBox!.clone().applyMatrix4(object.matrixWorld)
      if (!bounds.isEmpty()) this.blockers.push({ mesh: object, bounds })
    })
  }

  resolve(target: THREE.Vector3, desired: THREE.Vector3): THREE.Vector3 {
    this.direction.subVectors(desired, target)
    const distance = this.direction.length()
    if (distance === 0) return desired.clone()
    this.direction.divideScalar(distance)
    this.raycaster.set(target, this.direction)
    this.raycaster.near = 0
    this.raycaster.far = distance

    // Only meshes whose bounds touch this finite segment need triangle tests.
    const candidates = this.blockers.filter(({ bounds }) =>
      bounds.containsPoint(target) || (
        this.raycaster.ray.intersectBox(bounds, this.boundsHit) !== null &&
        target.distanceToSquared(this.boundsHit) <= distance * distance
      )
    ).map(({ mesh }) => mesh)
    const hit = this.raycaster.intersectObjects(candidates, false)[0]
    return hit
      ? target.clone().addScaledVector(this.direction, Math.max(0, hit.distance - 0.4))
      : desired.clone()
  }
}
