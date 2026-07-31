import * as THREE from 'three'

import {
  disposeCampusModel,
  loadTestCampusModel,
  TEST_CAMPUS_MODEL_URL,
} from '../models'
import type { CampusModelReport } from '../models'

export interface SceneCallbacks {
  onModelLoaded?: (report: CampusModelReport) => void
  onModelError?: (error: Error) => void
}

export function createScene(
  canvas: HTMLCanvasElement,
  callbacks?: SceneCallbacks,
): () => void {
  const scene = new THREE.Scene()
  scene.background = new THREE.Color(0x9ed7e8)

  const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100)
  camera.position.set(4, 3, 6)
  camera.lookAt(0, 0.5, 0)

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.shadowMap.enabled = true

  const cube = new THREE.Mesh(
    new THREE.BoxGeometry(1.5, 1.5, 1.5),
    new THREE.MeshStandardMaterial({ color: 0xf4b942 }),
  )
  cube.position.y = 0.75
  cube.castShadow = true
  scene.add(cube)

  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(20, 20),
    new THREE.MeshStandardMaterial({ color: 0x4f8b62 }),
  )
  ground.rotation.x = -Math.PI / 2
  ground.receiveShadow = true
  scene.add(ground)

  scene.add(new THREE.HemisphereLight(0xffffff, 0x36563d, 2))

  const sunlight = new THREE.DirectionalLight(0xffffff, 2.5)
  sunlight.position.set(4, 8, 3)
  sunlight.castShadow = true
  scene.add(sunlight)

  let animationFrame = 0
  let disposed = false
  let placeholderVisible = true
  let campusRoot: THREE.Group | undefined

  const disposePlaceholder = () => {
    if (!placeholderVisible) {
      return
    }
    placeholderVisible = false
    scene.remove(cube, ground)
    cube.geometry.dispose()
    ;(cube.material as THREE.Material).dispose()
    ground.geometry.dispose()
    ;(ground.material as THREE.Material).dispose()
  }

  const frameCampus = (report: CampusModelReport) => {
    const largestDimension = Math.max(
      report.size.x,
      report.size.y,
      report.size.z,
    )
    const distance =
      (largestDimension / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)))) *
      1.25
    const viewDirection = new THREE.Vector3(1, 0.75, 1).normalize()

    camera.position.copy(report.center).addScaledVector(viewDirection, distance)
    camera.far = Math.max(camera.far, distance * 4)
    camera.lookAt(report.center)
    camera.updateProjectionMatrix()
  }

  void loadTestCampusModel(TEST_CAMPUS_MODEL_URL)
    .then(({ root, report }) => {
      if (disposed) {
        disposeCampusModel(root)
        return
      }
      campusRoot = root
      scene.add(root)
      disposePlaceholder()
      frameCampus(report)
      callbacks?.onModelLoaded?.(report)
    })
    .catch((reason: unknown) => {
      if (disposed) {
        return
      }
      const error =
        reason instanceof Error ? reason : new Error(String(reason))
      callbacks?.onModelError?.(error)
    })

  const render = () => {
    const width = canvas.clientWidth
    const height = canvas.clientHeight
    const pixelRatio = renderer.getPixelRatio()

    if (
      canvas.width !== Math.floor(width * pixelRatio) ||
      canvas.height !== Math.floor(height * pixelRatio)
    ) {
      renderer.setSize(width, height, false)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
    }

    if (placeholderVisible) {
      cube.rotation.y += 0.01
    }
    renderer.render(scene, camera)
    animationFrame = requestAnimationFrame(render)
  }

  render()

  return () => {
    disposed = true
    cancelAnimationFrame(animationFrame)
    disposePlaceholder()
    if (campusRoot) {
      scene.remove(campusRoot)
      disposeCampusModel(campusRoot)
      campusRoot = undefined
    }
    renderer.dispose()
  }
}
