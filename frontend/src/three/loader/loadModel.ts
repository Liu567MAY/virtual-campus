import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

const loader = new GLTFLoader()
const supportedModelPattern = /\.(glb|gltf)(?:[?#].*)?$/i

export type ModelLoadStatus = 'loading' | 'success' | 'error'

export interface LoadModelOptions {
  onStateChange?: (status: ModelLoadStatus) => void
  onSuccess?: (model: THREE.Object3D) => void
  onError?: (error: Error) => void
}

export async function loadModel(
  url: string,
  options: LoadModelOptions = {},
): Promise<THREE.Object3D> {
  options.onStateChange?.('loading')

  try {
    if (!supportedModelPattern.test(url)) {
      throw new Error('仅支持 GLB 或 GLTF 模型')
    }

    const gltf = await loader.loadAsync(url)
    options.onStateChange?.('success')
    options.onSuccess?.(gltf.scene)
    return gltf.scene
  } catch (cause) {
    const error = cause instanceof Error ? cause : new Error(String(cause))

    options.onStateChange?.('error')
    options.onError?.(error)
    console.error(`模型加载失败：${url}`, error)
    throw error
  }
}
