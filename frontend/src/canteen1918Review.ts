import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import './canteen1918Review.css'

const MODEL_BASE = `${import.meta.env.BASE_URL}models/`
const PREVIEW_URL = `${MODEL_BASE}canteen_1918_preview.glb`
const BUILDING_URL = `${MODEL_BASE}canteen_1918_ac_v1.glb`
type ViewName = 'entrance' | 'aerial' | 'game' | 'stairs' | 'top'
const views: Record<ViewName, { position: [number, number, number]; target: [number, number, number] }> = {
  entrance: { position: [0, 10, 65], target: [0, 7, -1] },
  aerial: { position: [-92, 86, 116], target: [0, 5, 0] },
  game: { position: [93, 74, 116], target: [0, 5, -1] },
  stairs: { position: [12, 21, 29], target: [0, 5, 3] },
  top: { position: [0, 147, .1], target: [0, 0, 0] },
}
const requestedView = new URLSearchParams(location.search).get('view')
const initialView: ViewName = requestedView && Object.prototype.hasOwnProperty.call(views, requestedView)
  ? requestedView as ViewName : 'aerial'

const root = document.querySelector<HTMLElement>('#canteen-review')!
root.innerHTML = `
  <div class="canteen-shell">
    <aside class="canteen-sidebar">
      <p class="canteen-eyebrow">校园建筑 · 独立预览</p>
      <h1><span>1918</span>美食广场</h1>
      <p class="canteen-intro">柔和蓝屋顶、暖灰墙面与 1918 招牌，保留三层楼体和中央双扶梯的校园微缩建筑。</p>
      <div class="canteen-status" role="status" aria-live="polite" data-state="loading">
        <span class="canteen-dot"></span><span id="load-status">正在准备建筑…</span>
      </div>
      <nav class="canteen-views" aria-label="选择观察视角">
        <button data-view="stairs" aria-pressed="false" disabled><strong>楼梯连接</strong><small>二楼侧廊 · 三楼室内平台</small></button>
        <button data-view="entrance" aria-pressed="false" disabled><strong>入口正面</strong><small>招牌 · 双扶梯</small></button>
        <button data-view="aerial" aria-pressed="false" disabled><strong>斜俯视</strong><small>建筑组合 · 屋顶层次</small></button>
        <button data-view="game" aria-pressed="false" disabled><strong>游戏视角</strong><small>晴日校园 · 微缩视角</small></button>
        <button data-view="top" aria-pressed="false" disabled><strong>顶部总览</strong><small>屋顶轮廓 · 周边绿化</small></button>
      </nav>
      <label class="canteen-toggle"><input id="environment" type="checkbox" checked disabled />显示周边环境</label>
      <p id="environment-note" class="canteen-note">广场与绿化可以单独隐藏。</p>
      <p id="dimensions" class="canteen-dimensions"></p>
      <button id="retry" class="canteen-retry" hidden>重新加载</button>
      <p class="canteen-help">拖动旋转 · 右键平移 · 滚轮缩放<br />触屏可双指缩放与平移</p>
    </aside>
    <section class="canteen-stage" aria-label="1918 美食广场三维预览">
      <div id="canteen-viewer"></div>
      <div class="canteen-caption"><span id="view-label">斜俯视</span><span>建筑独立预览</span></div>
    </section>
  </div>`

function el<T extends HTMLElement = HTMLElement>(selector: string): T { return root.querySelector<T>(selector)! }
const viewer = el('#canteen-viewer')
const status = el('#load-status')
const statusContainer = el('.canteen-status')
const environmentToggle = el<HTMLInputElement>('#environment')
const viewButtons = [...root.querySelectorAll<HTMLButtonElement>('[data-view]')]
const retryButton = el<HTMLButtonElement>('#retry')
retryButton.addEventListener('click', () => window.location.reload())

function fail(message: string, error: unknown): void {
  status.textContent = message
  statusContainer.dataset.state = 'error'
  retryButton.hidden = false
  console.error('1918 食堂预览：', error)
}

function startViewer(): void {
  const scene = new THREE.Scene()
  scene.background = new THREE.Color('#d9eaf0')
  const camera = new THREE.PerspectiveCamera(38, 1, .1, 900)
  const renderer = new THREE.WebGLRenderer({ antialias: true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.03
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap
  renderer.domElement.setAttribute('aria-label', '可拖动旋转的食堂建筑模型')
  viewer.appendChild(renderer.domElement)

  const controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.minDistance = 3
  controls.maxDistance = 350
  controls.maxPolarAngle = Math.PI / 2 - .015
  // A broad sky fill keeps recesses readable without flattening the sun shadows.
  scene.add(new THREE.HemisphereLight(0xeaf5ff, 0xb4bd9c, 2.25))
  const fill = new THREE.DirectionalLight(0xf0f5ff, .6)
  fill.position.set(65, 55, 35)
  scene.add(fill)
  const sun = new THREE.DirectionalLight(0xfff7ea, 2.2)
  sun.position.set(-65, 110, 85)
  sun.target.position.set(0, 0, 0)
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.camera.left = -85
  sun.shadow.camera.right = 85
  sun.shadow.camera.top = 85
  sun.shadow.camera.bottom = -85
  sun.shadow.camera.near = 1
  sun.shadow.camera.far = 300
  sun.shadow.bias = -.0001
  sun.shadow.normalBias = .05
  scene.add(sun, sun.target)

  let activeView: ViewName | null = initialView
  let environmentObjects: THREE.Object3D[] = []
  let model: THREE.Group | undefined
  let disposed = false
  let animationFrame = 0

  function setView(name: ViewName): void {
    activeView = name
    const view = views[name]
    camera.position.fromArray(view.position)
    controls.target.fromArray(view.target)
    // Preserve the supplied viewpoints; widen only the vertical lens on
    // narrow screens so a portrait viewport does not crop the building sides.
    const baseFov = name === 'game' ? 34 : 38
    const verticalFov = camera.aspect < 1 ? THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(baseFov / 2)) / camera.aspect)) : baseFov
    camera.fov = Math.min(verticalFov, 85)
    camera.updateProjectionMatrix()
    camera.lookAt(controls.target)
    controls.update()
    viewButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.view === name)))
    el('#view-label').textContent = { entrance: '入口正面', aerial: '斜俯视', game: '游戏视角', stairs: '楼梯连接', top: '顶部总览' }[name]
  }
  viewButtons.forEach(button => button.addEventListener('click', () => setView(button.dataset.view as ViewName)))
  controls.addEventListener('start', () => {
    activeView = null
    viewButtons.forEach(button => button.setAttribute('aria-pressed', 'false'))
    el('#view-label').textContent = '自由观察'
  })
  environmentToggle.addEventListener('change', () => {
    environmentObjects.forEach(object => { object.visible = environmentToggle.checked })
  })
  const resizeObserver = new ResizeObserver(() => {
    const width = Math.max(1, viewer.clientWidth)
    const height = Math.max(1, viewer.clientHeight)
    renderer.setSize(width, height)
    camera.aspect = width / height
    camera.updateProjectionMatrix()
    if (activeView) setView(activeView)
  })
  resizeObserver.observe(viewer)
  setView(initialView)

  renderer.domElement.addEventListener('webglcontextlost', event => {
    event.preventDefault()
    fail('画面暂时中断，请重新加载。', 'WebGL context lost')
  })
  function animate(): void {
    if (disposed) return
    animationFrame = requestAnimationFrame(animate)
    controls.update()
    renderer.render(scene, camera)
  }
  animate()

  const loader = new GLTFLoader()
  const progress = (event: ProgressEvent<EventTarget>) => {
    status.textContent = event.lengthComputable && event.total > 0
      ? `正在读取建筑… ${Math.round(event.loaded / event.total * 100)}%`
      : '正在读取建筑…'
  }
  async function load(): Promise<void> {
    let fallback = false
    let gltf
    try {
      gltf = await loader.loadAsync(PREVIEW_URL, progress)
    } catch {
      fallback = true
      status.textContent = '正在读取建筑本体…'
      gltf = await loader.loadAsync(BUILDING_URL, progress)
    }
    if (disposed) return
    model = gltf.scene
    const building = model.getObjectByName('CANTEEN_ROOT')
    if (!building) throw new Error('模型缺少 CANTEEN_ROOT 建筑根节点')
    model.traverse(object => {
      if (object.name.startsWith('ENV_')) environmentObjects.push(object)
      if (object instanceof THREE.Mesh) {
        object.castShadow = !/ENV_(?:Ground|Plaza|Road|Sidewalk|Grass)/i.test(object.name)
        object.receiveShadow = true
      }
    })
    scene.add(model)
    model.updateWorldMatrix(true, true)
    const buildingBounds = new THREE.Box3()
    building.traverse(object => {
      if (!(object instanceof THREE.Mesh)) return
      for (let ancestor: THREE.Object3D | null = object; ancestor; ancestor = ancestor.parent) {
        if (ancestor.name.startsWith('ENV_')) return
      }
      buildingBounds.expandByObject(object)
    })
    const size = buildingBounds.getSize(new THREE.Vector3())
    if (!buildingBounds.isEmpty()) el('#dimensions').textContent = `建筑包络约 ${size.x.toFixed(1)} × ${size.z.toFixed(1)} × ${size.y.toFixed(1)} 米`
    const hasEnvironment = environmentObjects.length > 0
    environmentToggle.disabled = !hasEnvironment
    environmentToggle.checked = hasEnvironment
    if (!hasEnvironment) el('#environment-note').textContent = '当前显示建筑本体。'
    viewButtons.forEach(button => { button.disabled = false })
    status.textContent = fallback ? '建筑已就绪 · 本体预览' : '建筑已就绪'
    statusContainer.dataset.state = 'ready'
    renderer.domElement.dataset.modelUrl = fallback ? BUILDING_URL : PREVIEW_URL
    setView(initialView)
  }
  load().catch(error => fail('建筑未能加载，请重新加载。', error))
  window.addEventListener('beforeunload', () => {
    disposed = true
    cancelAnimationFrame(animationFrame)
    resizeObserver.disconnect()
    controls.dispose()
    renderer.dispose()
  }, { once: true })
}

try { startViewer() } catch (error) { fail('三维画面无法启动，请检查浏览器图形支持。', error) }
