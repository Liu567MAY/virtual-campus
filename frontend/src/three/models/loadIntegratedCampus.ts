import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { disposeCampusModel, inspectCampusModel, type CampusModelReport, type CampusModelResult } from './loadCampusModel.ts'

export function validateCampusModel(root: THREE.Object3D): CampusModelReport {
  const report = inspectCampusModel(root)
  if (!report.meshCount || report.bounds.isEmpty()) throw new Error('校园模型未包含有效网格')
  if ([...report.bounds.min, ...report.bounds.max].some(value => !Number.isFinite(value))) {
    throw new Error('校园模型坐标必须为有限数值')
  }
  return report
}

function result(root: THREE.Group): CampusModelResult {
  try {
    const report = validateCampusModel(root)
    root.traverseVisible(object => {
      if (object instanceof THREE.Mesh) {
        object.castShadow = object.userData.walkable !== true && !/^(terrain|road|path|water)/i.test(object.name)
        object.receiveShadow = true
      }
    })
    return { root, report }
  } catch (error) {
    disposeCampusModel(root)
    throw error
  }
}

export async function loadIntegratedCampus(url: string, onProgress?: (event: ProgressEvent) => void): Promise<CampusModelResult> {
  return result((await new GLTFLoader().loadAsync(url, onProgress)).scene)
}

export async function parseCampusGlb(data: ArrayBuffer): Promise<CampusModelResult> {
  return result((await new GLTFLoader().parseAsync(data, '')).scene)
}
