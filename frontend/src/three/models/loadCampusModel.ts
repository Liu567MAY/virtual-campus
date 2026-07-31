import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

export interface CampusModelReport {
  nodeCount: number
  meshCount: number
  materialCount: number
  materialSlotCount: number
  meshNames: string[]
  bounds: THREE.Box3
  size: THREE.Vector3
  center: THREE.Vector3
}

export interface CampusModelResult {
  root: THREE.Group
  report: CampusModelReport
}

const EXPECTED_MESH_NAMES = [
  'geo_campus_base',
  'geo_campus_base_grass',
  'geo_campus_base_water',
  'geo_teaching_building_body',
  'geo_west_to_library',
  'roof_teaching_building',
]

const EXPECTED_SIZE = new THREE.Vector3(120, 25.8, 100)
const SIZE_TOLERANCE = 0.05
const DEFAULT_MODEL_URL = '/models/test_scene.glb'

function meshMaterials(mesh: THREE.Mesh): THREE.Material[] {
  return Array.isArray(mesh.material) ? mesh.material : [mesh.material]
}

function assertApprox(actual: number, expected: number, label: string): void {
  if (Math.abs(actual - expected) > SIZE_TOLERANCE) {
    throw new Error(
      `${label} 尺寸应为 ${expected}±${SIZE_TOLERANCE} m，实际为 ${actual} m`,
    )
  }
}

export function inspectCampusModel(root: THREE.Object3D): CampusModelReport {
  let nodeCount = 0
  let meshCount = 0
  let materialSlotCount = 0
  const meshNames: string[] = []
  const materials = new Set<THREE.Material>()

  root.updateWorldMatrix(true, true)
  root.traverse((object) => {
    if (object !== root) {
      nodeCount += 1
    }
    if (!(object instanceof THREE.Mesh)) {
      return
    }

    meshCount += 1
    meshNames.push(object.name)
    const slots = meshMaterials(object)
    materialSlotCount += slots.length
    for (const material of slots) {
      materials.add(material)
    }
  })

  const bounds = new THREE.Box3().setFromObject(root)
  return {
    nodeCount,
    meshCount,
    materialCount: materials.size,
    materialSlotCount,
    meshNames,
    bounds,
    size: bounds.getSize(new THREE.Vector3()),
    center: bounds.getCenter(new THREE.Vector3()),
  }
}

export function validateTestCampusModel(
  root: THREE.Object3D,
): CampusModelReport {
  const report = inspectCampusModel(root)

  if (report.nodeCount !== 6 || report.meshCount !== 6) {
    throw new Error(
      `校园模型应包含 6 个节点和 6 个网格，实际为 ${report.nodeCount} 个节点、${report.meshCount} 个网格`,
    )
  }
  if (
    [...report.meshNames].sort().join('\n') !==
    [...EXPECTED_MESH_NAMES].sort().join('\n')
  ) {
    throw new Error(`校园模型网格名称不符合预期：${report.meshNames.join(', ')}`)
  }

  root.traverse((object) => {
    if (!(object instanceof THREE.Mesh)) {
      return
    }
    const materials = meshMaterials(object)
    if (
      materials.length === 0 ||
      materials.some((material) => !(material instanceof THREE.Material))
    ) {
      throw new Error(`网格 ${object.name} 未加载有效 Three.js 材质`)
    }
  })
  if (report.materialSlotCount !== 6 || report.materialCount !== 5) {
    throw new Error(
      `校园模型应包含 6 个材质槽和 5 个唯一材质，实际为 ${report.materialSlotCount} 个材质槽、${report.materialCount} 个唯一材质`,
    )
  }
  if (!root.up.equals(new THREE.Vector3(0, 1, 0))) {
    throw new Error('校园模型必须使用 Y-up 坐标系')
  }
  if (
    report.bounds.isEmpty() ||
    [...report.bounds.min, ...report.bounds.max].some(
      (value) => !Number.isFinite(value),
    )
  ) {
    throw new Error('校园模型包围盒必须非空且数值有限')
  }

  assertApprox(report.size.x, EXPECTED_SIZE.x, 'X')
  assertApprox(report.size.y, EXPECTED_SIZE.y, 'Y')
  assertApprox(report.size.z, EXPECTED_SIZE.z, 'Z')

  const campusBase = root.getObjectByName('geo_campus_base')
  const roof = root.getObjectByName('roof_teaching_building')
  if (!campusBase || !roof) {
    throw new Error('校园模型缺少地基或教学楼屋顶')
  }
  const baseBounds = new THREE.Box3().setFromObject(campusBase)
  const roofBounds = new THREE.Box3().setFromObject(roof)
  if (
    Math.abs(baseBounds.max.y) > SIZE_TOLERANCE ||
    roofBounds.min.y <= baseBounds.max.y
  ) {
    throw new Error('校园模型上下方向颠倒：屋顶必须位于近地面的校园地基上方')
  }

  return report
}

export async function parseTestCampusGlb(
  data: ArrayBuffer,
): Promise<CampusModelResult> {
  const gltf = await new Promise<Awaited<ReturnType<GLTFLoader['loadAsync']>>>(
    (resolve, reject) => {
      new GLTFLoader().parse(data, '', resolve, reject)
    },
  )
  const root = gltf.scene
  return createCampusModelResult(root)
}

export async function loadTestCampusModel(
  url = DEFAULT_MODEL_URL,
): Promise<CampusModelResult> {
  const gltf = await new GLTFLoader().loadAsync(url)
  const root = gltf.scene
  return createCampusModelResult(root)
}

function createCampusModelResult(root: THREE.Group): CampusModelResult {
  try {
    return { root, report: validateTestCampusModel(root) }
  } catch (error) {
    disposeCampusModel(root)
    throw error
  }
}

export function disposeCampusModel(root: THREE.Object3D): void {
  const geometries = new Set<THREE.BufferGeometry>()
  const materials = new Set<THREE.Material>()

  root.traverse((object) => {
    if (!(object instanceof THREE.Mesh)) {
      return
    }
    geometries.add(object.geometry)
    for (const material of meshMaterials(object)) {
      materials.add(material)
    }
  })

  for (const geometry of geometries) {
    geometry.dispose()
  }
  for (const material of materials) {
    material.dispose()
  }
}
