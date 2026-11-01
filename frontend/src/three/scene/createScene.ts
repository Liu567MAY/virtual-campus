import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { disposeCampusModel, type CampusModelReport } from '../models/loadCampusModel.ts'
import { loadIntegratedCampus } from '../models/loadIntegratedCampus.ts'
import { loadMacroCampus } from '../layout/loadMacroCampus.ts'
import { findRoadRoute, type RoadGraph } from '../layout/roadGraph.ts'
import { Player, type PlayerAnimation } from '../player/Player.ts'
import { GroundSampler } from '../player/ground.ts'
import { CameraCollision } from '../player/cameraCollision.ts'
import { canMove, isPositionSafe, validateNavigation, type NavigationData, type Point3 } from '../player/navigation.ts'
import { worldConfig } from './worldConfig.ts'
import { updateRenderCamera } from './cameraRig.ts'

export const CAMPUS_ROUTES = [
  { id: 'gate-jingye', label: '南门 → 敬业楼', start: 'SouthGate_Entrance', end: 'JingYeBuilding_Entrance' },
  { id: 'gate-library', label: '南门 → 图书馆', start: 'SouthGate_Entrance', end: 'Library_Entrance' },
  { id: 'gate-sports', label: '南门 → 体育馆', start: 'SouthGate_Entrance', end: 'SportsBuilding_Entrance' },
  { id: 'jingye-sports', label: '敬业楼 → 体育馆', start: 'JingYeBuilding_Entrance', end: 'SportsBuilding_Entrance' },
  { id: 'dormitory-dining', label: '宿舍区 → 食堂区', start: 'DormitoryArea_Entrance', end: 'DiningArea_Entrance' },
  { id: 'southgate-dining', label: '南门 → 1918 美食广场', start: 'SouthGate_Entrance', end: 'DiningArea_Entrance' },
] as const

export interface SceneCallbacks {
  onModelLoaded?: (report: CampusModelReport, landmarks: NavigationData['landmarks']) => void
  onModelProgress?: (percent: number | null) => void
  onModelError?: (error: Error) => void
  onOverviewChange?: (overview: boolean) => void
  onPositionChange?: (position: Point3) => void
  onAnimationChange?: (animation: PlayerAnimation) => void
  onHeadingChange?: (degrees: number) => void
  onRouteChange?: (route: { id: string; label: string; length: number } | null) => void
}

export interface CampusScene {
  destroy: () => void
  setInputPaused: (paused: boolean) => void
  teleport: (name: string) => boolean
  setOverview: (overview: boolean) => void
  setTopView: () => void
  previewRoute: (id: string) => boolean
  clearRoute: () => void
  captureTopView: () => string | null
}

export function updateCameraNearPlane(camera: THREE.PerspectiveCamera, overview: boolean, targetDistance: number): void {
  // A distant map view needs more depth precision to separate 12 cm paving
  // from the terrain. Ground-level camera collision still needs the 10 cm near plane.
  const near = overview ? Math.max(1, targetDistance / 100) : 0.1
  if (camera.near !== near) {
    camera.near = near
    camera.updateProjectionMatrix()
  }
}

export function createScene(canvas: HTMLCanvasElement, callbacks: SceneCallbacks = {}): CampusScene {
  const query = new URLSearchParams(window.location.search)
  const legacy = query.get('layout') === 'legacy'
  const scene = new THREE.Scene()
  scene.background = new THREE.Color(0xdce8e7)
  const walkFog = new THREE.Fog(0xdce8e7, 1300, 3300)
  scene.fog = walkFog
  const camera = new THREE.PerspectiveCamera(48, 1, 0.1, worldConfig.cameraFar)
  const orbitCamera = camera.clone()
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75))
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.15
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap

  scene.add(new THREE.HemisphereLight(0xfff7df, 0x6b8066, 2.1))
  const sunlight = new THREE.DirectionalLight(0xffefd3, 3)
  sunlight.castShadow = true
  sunlight.shadow.mapSize.set(2048, 2048)
  sunlight.shadow.camera.left = -65
  sunlight.shadow.camera.right = 65
  sunlight.shadow.camera.top = 65
  sunlight.shadow.camera.bottom = -65
  sunlight.shadow.camera.near = 1
  sunlight.shadow.camera.far = 220
  sunlight.shadow.normalBias = 0.06
  sunlight.shadow.bias = -0.0001
  scene.add(sunlight, sunlight.target)

  const controls = new OrbitControls(orbitCamera, canvas)
  controls.enableDamping = true
  controls.dampingFactor = 0.09
  controls.enablePan = false
  controls.maxPolarAngle = Math.PI / 2 - 0.08
  controls.minDistance = 2.5
  controls.maxDistance = 28
  controls.enabled = false
  const player = new Player()
  player.setEnabled(false)
  player.object.visible = false
  scene.add(player.object)

  let campusRoot: THREE.Group | undefined
  let report: CampusModelReport | undefined
  let navigation: NavigationData | undefined
  let ground: GroundSampler | undefined
  let cameraCollision: CameraCollision | undefined
  let graph: RoadGraph | undefined
  let routeOverlay: THREE.Group | undefined
  let disposed = false
  let ready = false
  let inputPaused = false
  let overview = false
  let animationFrame = 0
  let previousTime = performance.now()
  let lastPositionReport = 0
  const abort = new AbortController()
  const walkOffset = new THREE.Vector3(0, 5.2, 9)

  const setInputPaused = (paused: boolean) => {
    inputPaused = paused
    player.setInputPaused(paused)
    controls.enabled = ready && !paused
  }

  const setOverview = (active: boolean) => {
    if (!ready || !report || overview === active) return
    if (active) walkOffset.subVectors(orbitCamera.position, controls.target)
    overview = active
    scene.fog = active ? null : walkFog
    player.setEnabled(!active)
    controls.enablePan = active
    controls.screenSpacePanning = false
    controls.minDistance = active ? 70 : 2.5
    controls.maxDistance = active ? Math.max(report.size.x, report.size.z) * 3.5 : 28
    controls.maxPolarAngle = active ? Math.PI / 2 - 0.12 : Math.PI / 2 - 0.08
    if (active) {
      const labels = campusRoot?.getObjectByName('Labels')
      if (labels) labels.visible = true
      controls.target.copy(report.center)
      const span = Math.max(report.size.x, report.size.z)
      orbitCamera.position.copy(report.center).add(new THREE.Vector3(span * 0.5, span * 0.92, span * 0.66))
    } else {
      player.getCameraTarget(controls.target)
      orbitCamera.position.copy(controls.target).add(walkOffset)
    }
    controls.update()
    callbacks.onOverviewChange?.(overview)
  }

  const setTopView = () => {
    if (!ready || !report) return
    setOverview(true)
    const labels = campusRoot?.getObjectByName('Labels')
    if (labels) labels.visible = true
    const aspect = Math.max(canvas.clientWidth, 1) / Math.max(canvas.clientHeight, 1)
    const halfField = Math.tan(THREE.MathUtils.degToRad(orbitCamera.fov / 2))
    const height = Math.max(report.size.z, report.size.x / aspect) / (2 * halfField) * 1.15 + report.size.y
    controls.maxDistance = Math.max(controls.maxDistance, height * 1.2)
    controls.target.copy(report.center)
    // Campus north is -Z. A tiny south offset keeps OrbitControls well-defined
    // while presenting a nearly vertical map with north at the top.
    orbitCamera.position.copy(report.center).add(new THREE.Vector3(0, height, height * 0.001))
    controls.update()
  }

  const captureTopView = (): string | null => {
    if (!ready || !report || disposed) return null
    const width = 1600, height = 1100
    const previousSize = renderer.getSize(new THREE.Vector2())
    const previousPixelRatio = renderer.getPixelRatio()
    const previousFog = scene.fog
    const captureCamera = camera.clone()
    captureCamera.aspect = width / height
    const halfField = Math.tan(THREE.MathUtils.degToRad(captureCamera.fov / 2))
    const altitude = Math.max(report.size.z, report.size.x / captureCamera.aspect) / (2 * halfField) * 1.12 + report.size.y
    captureCamera.position.copy(report.center).add(new THREE.Vector3(0, altitude, altitude * 0.001))
    captureCamera.lookAt(report.center)
    updateCameraNearPlane(captureCamera, true, altitude)
    captureCamera.updateProjectionMatrix()
    try {
      scene.fog = null
      renderer.setPixelRatio(1)
      renderer.setSize(width, height, false)
      // Capture the live Three.js scene, including any selected route, without
      // moving the user's camera or resizing the browser viewport.
      renderer.render(scene, captureCamera)
      return canvas.toDataURL('image/png')
    } catch {
      return null
    } finally {
      scene.fog = previousFog
      renderer.setPixelRatio(previousPixelRatio)
      renderer.setSize(previousSize.x, previousSize.y, false)
      renderer.render(scene, camera)
    }
  }

  const clearRoute = () => {
    if (routeOverlay) {
      scene.remove(routeOverlay)
      disposeCampusModel(routeOverlay)
      routeOverlay = undefined
    }
    callbacks.onRouteChange?.(null)
  }

  const previewRoute = (id: string): boolean => {
    if (!ready || !graph || !navigation) return false
    const definition = CAMPUS_ROUTES.find(route => route.id === id)
    if (!definition) return false
    const route = findRoadRoute(graph, definition.start, definition.end)
    if (!route || route.points.length < 2) return false
    clearRoute()
    routeOverlay = new THREE.Group()
    routeOverlay.name = `RoutePreview_${id}`
    const vertices: number[] = []
    const edgeWidths = new Map(graph.edges.map(edge => [edge.id, edge.width]))
    const segmentWidths = route.edgeIds.map(edgeId => Math.min(2.4, (edgeWidths.get(edgeId) ?? 1) * 0.75))
    for (let i = 1; i < route.points.length; i++) {
      const a = route.points[i - 1], b = route.points[i]
      const distance = Math.hypot(b[0] - a[0], b[2] - a[2])
      if (!distance) continue
      const halfWidth = segmentWidths[i - 1] / 2
      const x = -(b[2] - a[2]) / distance * halfWidth
      const z = (b[0] - a[0]) / distance * halfWidth
      const leftA = [a[0] + x, a[1] + 0.03, a[2] + z]
      const rightA = [a[0] - x, a[1] + 0.03, a[2] - z]
      const leftB = [b[0] + x, b[1] + 0.03, b[2] + z]
      const rightB = [b[0] - x, b[1] + 0.03, b[2] - z]
      vertices.push(...leftA, ...rightA, ...leftB, ...rightA, ...rightB, ...leftB)
    }
    const geometry = new THREE.BufferGeometry()
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3))
    // Keep depth testing: the preview follows the road surface and must not
    // imply that a route can pass through a building hidden below an overlay.
    const material = new THREE.MeshBasicMaterial({ color: 0xe36f2b, side: THREE.DoubleSide, toneMapped: false, depthWrite: false })
    routeOverlay.add(new THREE.Mesh(geometry, material))
    const markerGeometry = new THREE.CircleGeometry(1, 12)
    const startMaterial = new THREE.MeshBasicMaterial({ color: 0x237b69, side: THREE.DoubleSide, toneMapped: false, depthWrite: false })
    const endMaterial = new THREE.MeshBasicMaterial({ color: 0xbe4742, side: THREE.DoubleSide, toneMapped: false, depthWrite: false })
    for (let i = 0; i < route.points.length; i++) {
      const point = route.points[i]
      const marker = new THREE.Mesh(markerGeometry, i === 0 ? startMaterial : i === route.points.length - 1 ? endMaterial : material)
      marker.rotation.x = -Math.PI / 2
      marker.position.set(point[0], point[1] + 0.035, point[2])
      marker.scale.setScalar(Math.max(segmentWidths[i - 1] ?? 0, segmentWidths[i] ?? 0) / 2)
      routeOverlay.add(marker)
    }
    scene.add(routeOverlay)
    setTopView()
    callbacks.onRouteChange?.({ id, label: definition.label, length: route.length })
    return true
  }

  const placePlayer = (position: Point3): boolean => {
    if (!navigation || !ground) return false
    const height = ground.heightAt(position[0], position[2], position[1])
    if (height === null) return false
    const grounded: Point3 = [position[0], height, position[2]]
    if (!isPositionSafe(grounded, navigation)) return false
    player.object.position.fromArray(grounded)
    player.object.rotation.y = Math.PI
    setOverview(false)
    player.setEnabled(true)
    player.getCameraTarget(controls.target)
    orbitCamera.position.copy(controls.target).add(walkOffset)
    controls.update()
    callbacks.onPositionChange?.(grounded)
    return true
  }

  const teleport = (name: string): boolean => {
    if (!ready || !navigation) return false
    const destination = navigation.landmarks.find(landmark => landmark.name === name)
    if (!destination || !placePlayer(destination.position)) return false
    clearRoute()
    return true
  }

  const initialize = async () => {
    const onProgress = (event: ProgressEvent) => {
      if (!disposed) callbacks.onModelProgress?.(event.lengthComputable ? event.loaded / event.total * 100 : null)
    }
    let loaded: { root: THREE.Group; report: CampusModelReport }
    if (legacy) {
      const response = await fetch(worldConfig.navigationUrl, { signal: abort.signal })
      if (!response.ok) throw new Error(`导航数据读取失败（${response.status}）`)
      navigation = validateNavigation(await response.json())
      if (disposed) return
      loaded = await loadIntegratedCampus(worldConfig.modelUrl, onProgress)
    } else {
      const macro = await loadMacroCampus(onProgress)
      loaded = macro
      navigation = validateNavigation(macro.navigation)
      graph = macro.graph
    }
    if (disposed) {
      disposeCampusModel(loaded.root)
      return
    }
    campusRoot = loaded.root
    report = loaded.report
    const avatar = await new GLTFLoader().loadAsync(worldConfig.playerUrl)
    if (disposed) {
      disposeCampusModel(avatar.scene)
      return
    }
    try {
      player.setAvatar(avatar.scene, avatar.animations)
    } catch (error) {
      disposeCampusModel(avatar.scene)
      throw error
    }
    ground = new GroundSampler(campusRoot)
    cameraCollision = new CameraCollision(campusRoot)
    if (!placePlayer(navigation.spawn)) throw new Error('南门出生点没有安全地面，已暂停漫游')
    scene.add(campusRoot)
    ready = true
    player.object.visible = true
    controls.enabled = !inputPaused
    callbacks.onModelLoaded?.(report, navigation.landmarks)
    if (query.get('review') === 'macro' || query.get('review') === 'four-buildings') setTopView()
    if (!legacy && query.get('review') === 'canteen') {
      const entrance = navigation.landmarks.find(point => point.name === '1918 美食广场')
      if (entrance && !placePlayer(entrance.position)) throw new Error('食堂入口没有安全地面')
      const building = campusRoot.getObjectByName('BLDG_DiningArea')
      if (building) {
        setOverview(true)
        const bounds = new THREE.Box3().setFromObject(building)
        controls.target.copy(bounds.getCenter(new THREE.Vector3()))
        orbitCamera.position.copy(controls.target).add(new THREE.Vector3(68, 65, 95))
        // Map labels are scaled for the whole campus and obscure a close review.
        const labels = campusRoot.getObjectByName('Labels')
        if (labels) labels.visible = false
        controls.update()
      }
    }
  }
  void initialize().catch((cause: unknown) => {
    if (disposed) return
    ready = false
    player.setEnabled(false)
    controls.enabled = false
    callbacks.onModelError?.(cause instanceof Error ? cause : new Error(String(cause)))
  })

  const render = (now: number) => {
    if (disposed) return
    const delta = Math.min((now - previousTime) / 1000, 0.05)
    previousTime = now
    const width = Math.max(canvas.clientWidth, 1)
    const height = Math.max(canvas.clientHeight, 1)
    const pixelRatio = renderer.getPixelRatio()
    if (canvas.width !== Math.floor(width * pixelRatio) || canvas.height !== Math.floor(height * pixelRatio)) {
      renderer.setSize(width, height, false)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
      orbitCamera.aspect = camera.aspect
      orbitCamera.updateProjectionMatrix()
    }
    if (ready && navigation && ground) {
      if (!overview) {
        const displacement = player.update(delta, orbitCamera, (from, to) => {
          const groundY = ground!.heightAt(to.x, to.z, from.y)
          if (groundY === null || Math.abs(groundY - from.y) > 0.65) return false
          to.y = groundY
          return canMove(from.toArray() as Point3, to.toArray() as Point3, navigation!)
        })
        orbitCamera.position.add(displacement)
        player.getCameraTarget(controls.target)
      } else {
        player.update(delta, orbitCamera)
      }
      if (!inputPaused) controls.update()
      updateRenderCamera(camera, orbitCamera, controls.target, overview ? undefined : cameraCollision)
      updateCameraNearPlane(camera, overview, orbitCamera.position.distanceTo(controls.target))
      sunlight.target.position.copy(player.object.position)
      sunlight.position.copy(player.object.position).add(new THREE.Vector3(-55, 100, 45))
      if (now - lastPositionReport > 200) {
        callbacks.onPositionChange?.(player.object.position.toArray() as Point3)
        callbacks.onAnimationChange?.(player.animationState)
        callbacks.onHeadingChange?.(THREE.MathUtils.radToDeg(controls.getAzimuthalAngle()))
        lastPositionReport = now
      }
    }
    renderer.render(scene, camera)
    animationFrame = requestAnimationFrame(render)
  }
  animationFrame = requestAnimationFrame(render)

  return {
    setInputPaused,
    teleport,
    setOverview,
    setTopView,
    previewRoute,
    clearRoute,
    captureTopView,
    destroy() {
      disposed = true
      abort.abort()
      cancelAnimationFrame(animationFrame)
      controls.dispose()
      player.dispose()
      clearRoute()
      if (campusRoot) disposeCampusModel(campusRoot)
      sunlight.shadow.dispose()
      renderer.dispose()
    },
  }
}
