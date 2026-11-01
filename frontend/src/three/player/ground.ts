import * as THREE from 'three'

export class GroundSampler {
  private readonly surfaces: { mesh: THREE.Mesh; bounds: THREE.Box3 }[] = []
  private readonly raycaster = new THREE.Raycaster()
  private readonly origin = new THREE.Vector3()
  private readonly downward = new THREE.Vector3(0, -1, 0)

  constructor(root: THREE.Object3D) {
    root.updateWorldMatrix(true, true)
    root.traverseVisible(object => {
      if (object instanceof THREE.Mesh && (object.userData.walkable === true || /^(terrain|road|path|bridge)(?:[_\s.-]|$)/i.test(object.name))) {
        this.surfaces.push({ mesh: object, bounds: new THREE.Box3().setFromObject(object) })
      }
    })
  }

  heightAt(x: number, z: number, referenceY: number): number | null {
    // Broad-phase bounds avoid raycasting every campus mesh. Called only while moving/teleporting.
    const candidates = this.surfaces.filter(({ bounds }) => x >= bounds.min.x && x <= bounds.max.x && z >= bounds.min.z && z <= bounds.max.z).map(({ mesh }) => mesh)
    this.origin.set(x, referenceY + 0.85, z)
    this.raycaster.set(this.origin, this.downward)
    this.raycaster.near = 0
    this.raycaster.far = 2.5
    const hit = this.raycaster.intersectObjects(candidates, false)[0]
    return hit ? hit.point.y : null
  }
}
