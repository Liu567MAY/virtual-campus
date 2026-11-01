import * as THREE from 'three'
import type { NavigationData } from '../player/navigation.ts'

/** Clone the finished building; preserve its authored geometry and materials. */
export function placeCanteen(scene: THREE.Group, wrapper: THREE.Group): {
  entrance: THREE.Vector3
  colliders: NavigationData['colliders']
} {
  const source = scene.getObjectByName('CANTEEN_ROOT')
  if (!source) throw new Error('1918 食堂资产缺少 CANTEEN_ROOT')
  const asset = source.clone(true)
  wrapper.add(asset)
  wrapper.updateWorldMatrix(true, true)
  const inverse = wrapper.matrixWorld.clone().invert()
  const marker = asset.getObjectByName('DiningArea_EntrancePoint')
  if (!marker) throw new Error('1918 食堂资产缺少真实入口点')
  const entrance = marker.getWorldPosition(new THREE.Vector3()).applyMatrix4(inverse)
  const colliders: NavigationData['colliders'] = []
  const add = (name: string, local: THREE.Box3) => {
    const box = local.clone().applyMatrix4(wrapper.matrixWorld)
    colliders.push({ name: 'DiningArea_' + name, min: box.min.toArray(), max: box.max.toArray() })
  }

  // Mirrored wings are two disconnected shells inside ONE mesh. A whole-mesh
  // AABB would fill the recessed entrance court, so bound each half separately.
  for (const name of ['LeftHigh_Core', 'CentralHall_Core', 'FrontCommercial_Core',
    'LowCornerShop_Core', 'LowCornerShop_ReturnCore', 'CornerGlass_Core', 'RearHall_Core']) {
    const object = asset.getObjectByName('Canteen_' + name)
    if (!(object instanceof THREE.Mesh)) throw new Error('食堂碰撞结构缺失：' + name)
    const mirrored = name !== 'RearHall_Core'
    const boxes = mirrored ? [new THREE.Box3(), new THREE.Box3()] : [new THREE.Box3()]
    const transform = inverse.clone().multiply(object.matrixWorld)
    const position = object.geometry.getAttribute('position')
    const point = new THREE.Vector3()
    for (let i = 0; i < position.count; i++) {
      point.fromBufferAttribute(position, i).applyMatrix4(transform)
      boxes[mirrored && point.x >= 0 ? 1 : 0].expandByPoint(point)
    }
    boxes.forEach((box, side) => {
      if (box.isEmpty()) throw new Error('食堂碰撞体为空：' + name)
      // Include the facade depth outside the opaque architectural core.
      box.min.x -= .6; box.max.x += .6; box.min.z -= .6; box.max.z += .6
      add(name + '_' + side, box)
    })
  }
  // This campus integration ends at the outdoor approach. Stair/escalator
  // interiors do not yet have a multi-storey navigation mesh or moving steps.
  add('VerticalCirculation', new THREE.Box3(new THREE.Vector3(-6.2, 0, -15.9), new THREE.Vector3(6.2, 8.4, 13)))
  asset.traverse(object => {
    if (/^Canteen_Entrance_Column_/.test(object.name)) {
      add(object.name, new THREE.Box3().setFromObject(object).applyMatrix4(inverse))
    }
  })
  wrapper.userData.entranceSource = 'DiningArea_EntrancePoint'
  wrapper.userData.assetVersion = 'soft-campus-2026-10-09'
  return { entrance, colliders }
}
