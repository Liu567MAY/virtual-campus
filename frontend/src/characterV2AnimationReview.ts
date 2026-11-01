import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import './characterV2AnimationReview.css'

const MODEL_URL = '/models/characters/campus_boy_v2_animated.glb'
const CLIP_NAMES = ['idle', 'walk', 'run', 'jump'] as const
type ClipName = typeof CLIP_NAMES[number]
type ViewName = 'front' | 'side' | 'back'

const root = document.querySelector<HTMLElement>('#character-review')!
root.innerHTML = `
  <div class="review-shell">
    <header class="review-header">
      <div><p class="eyebrow">Virtual Campus · Character Studio</p><h1>校园男生 · 动作预览</h1></div>
      <p class="header-note">独立预览 · 拖动旋转，滚轮缩放</p>
    </header>
    <section class="stage" aria-label="三维角色动作预览">
      <div class="stage-badge"><span class="status-dot"></span><span id="status-text">正在读取角色</span></div>
      <div class="loading-panel"><div class="loading-card"><strong id="loading-title">角色正在准备中</strong><p id="loading-detail">读取带骨骼与动作的 GLB…</p></div></div>
      <p class="stage-help">左键旋转 · 右键平移 · 滚轮缩放</p><p class="stage-timing">—</p>
    </section>
    <aside class="controls" aria-label="动作控制">
      <section><h2 class="section-title">选择动作</h2><div class="action-grid">
        <button class="action" data-clip="idle" aria-pressed="false" disabled><strong>待机</strong><small>Idle · 自然呼吸</small></button>
        <button class="action" data-clip="walk" aria-pressed="false" disabled><strong>行走</strong><small>Walk · 原地循环</small></button>
        <button class="action" data-clip="run" aria-pressed="false" disabled><strong>跑步</strong><small>Run · 原地循环</small></button>
        <button class="action" data-clip="jump" aria-pressed="false" disabled><strong>跳跃</strong><small>Jump · 单次播放</small></button>
      </div></section>
      <section class="playback"><h2 class="section-title" style="margin-bottom:0">播放控制</h2>
        <button class="pause" id="pause" aria-pressed="false" disabled>暂停播放</button>
        <label class="slider-label" for="speed"><span>播放速度</span><output id="speed-output">1.00×</output></label>
        <input id="speed" type="range" min="0.25" max="1.75" step="0.05" value="1" disabled />
      </section>
      <section><h2 class="section-title">查看角度</h2><div class="views">
        <button data-view="front">正面</button><button data-view="side">侧面</button><button data-view="back">背面</button>
      </div><div class="checks"><label><input id="skeleton" type="checkbox" disabled />骨骼</label><label><input id="grid" type="checkbox" />地面网格</label></div></section>
      <dl class="asset-facts"><dt>当前动作</dt><dd id="current-action">—</dd><dt>动作长度</dt><dd id="duration">—</dd><dt>骨骼数量</dt><dd id="bone-count">—</dd><dt>蒙皮网格</dt><dd id="skin-count">—</dd></dl>
      <p class="review-note">跳跃结束后返回之前的动作。<br />动作效果供你确认，校园中的玩家暂未替换。</p>
    </aside>
  </div>`

function el<T extends HTMLElement = HTMLElement>(selector: string): T { return root.querySelector<T>(selector)! }
const stage = el('.stage')
const statusBadge = el('.stage-badge')
const pauseButton = el<HTMLButtonElement>('#pause')
const speedInput = el<HTMLInputElement>('#speed')
const skeletonInput = el<HTMLInputElement>('#skeleton')
const actionButtons = [...root.querySelectorAll<HTMLButtonElement>('[data-clip]')]

const state = {
  status: 'loading' as 'loading' | 'ready' | 'error',
  modelUrl: MODEL_URL,
  modelLoaded: false,
  clips: [] as { name: string; duration: number; tracks: number }[],
  boneCount: 0,
  skinnedMeshCount: 0,
  meshCount: 0,
  currentAction: null as ClipName | null,
  currentTime: 0,
  paused: false,
  timeScale: 1,
  skeletonVisible: false,
  error: null as string | null,
  play: (name: ClipName) => play(name),
  setPaused: (value: boolean) => setPaused(value),
  setTimeScale: (value: number) => setTimeScale(value),
  setView: (name: ViewName) => setView(name),
  seek: (seconds: number) => {
    if (!currentAction || !mixer) return
    currentAction.time = THREE.MathUtils.clamp(seconds, 0, currentAction.getClip().duration)
    mixer.update(0)
    state.currentTime = currentAction.time
  },
}
declare global { interface Window { __characterV2Review: typeof state } }
window.__characterV2Review = state

const scene = new THREE.Scene()
scene.background = new THREE.Color('#f3f2e9')
const camera = new THREE.PerspectiveCamera(32, 1, 0.02, 50)
camera.position.set(0, 1.18, 5)
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false })
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
renderer.outputColorSpace = THREE.SRGBColorSpace
renderer.toneMapping = THREE.NoToneMapping
renderer.shadowMap.enabled = true
renderer.shadowMap.type = THREE.PCFSoftShadowMap
renderer.domElement.setAttribute('aria-label', '可旋转的男生角色三维视图')
stage.prepend(renderer.domElement)
const controls = new OrbitControls(camera, renderer.domElement)
controls.target.set(0, 1.14, 0)
controls.enableDamping = true
controls.dampingFactor = 0.08
controls.minDistance = 1.8
controls.maxDistance = 9
controls.maxPolarAngle = Math.PI * 0.54
controls.update()

scene.add(new THREE.HemisphereLight('#fffaf0', '#d1d8be', 1.65))
const key = new THREE.DirectionalLight('#fffaf3', 2.2)
key.position.set(-3, 6, 4)
key.castShadow = true
key.shadow.mapSize.set(2048, 2048)
key.shadow.camera.left = -2.5
key.shadow.camera.right = 2.5
key.shadow.camera.top = 3
key.shadow.camera.bottom = -2.5
key.shadow.camera.near = 0.1
key.shadow.camera.far = 15
key.shadow.normalBias = 0.015
key.shadow.bias = -0.0001
key.shadow.radius = 3
scene.add(key)
const fill = new THREE.DirectionalLight('#f4f8ff', 0.65)
fill.position.set(3, 3, -2)
scene.add(fill)
const ground = new THREE.Mesh(new THREE.CircleGeometry(12, 96), new THREE.MeshStandardMaterial({ color: '#f3f2e9', roughness: 1 }))
ground.rotation.x = -Math.PI / 2
ground.position.y = -0.012
ground.receiveShadow = true
scene.add(ground)
const grid = new THREE.GridHelper(6, 24, '#bac8b1', '#d4ddc9')
grid.position.y = -0.01
grid.visible = false
scene.add(grid)

let mixer: THREE.AnimationMixer | undefined
let currentAction: THREE.AnimationAction | undefined
let helper: THREE.SkeletonHelper | undefined
let previousBase: Exclude<ClipName, 'jump'> = 'idle'
const actions = new Map<ClipName, THREE.AnimationAction>()
const clock = new THREE.Clock()

function play(name: ClipName): void {
  const next = actions.get(name)
  if (!next || !mixer) return
  if (name !== 'jump') previousBase = name
  if (next === currentAction && name !== 'jump') return
  const previous = currentAction
  next.reset().setEffectiveTimeScale(1).setEffectiveWeight(1)
  next.setLoop(name === 'jump' ? THREE.LoopOnce : THREE.LoopRepeat, name === 'jump' ? 1 : Infinity)
  next.clampWhenFinished = name === 'jump'
  next.play()
  if (previous && previous !== next) next.crossFadeFrom(previous, 0.16, false)
  currentAction = next
  state.currentAction = name
  state.currentTime = 0
  actionButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.clip === name)))
  el('#current-action').textContent = name
  el('#duration').textContent = `${next.getClip().duration.toFixed(2)} 秒`
}

function setPaused(value: boolean): void {
  state.paused = value
  pauseButton.textContent = value ? '继续播放' : '暂停播放'
  pauseButton.setAttribute('aria-pressed', String(value))
}
function setTimeScale(value: number): void {
  if (!Number.isFinite(value)) return
  state.timeScale = THREE.MathUtils.clamp(value, 0.25, 1.75)
  if (mixer) mixer.timeScale = state.timeScale
  speedInput.value = String(state.timeScale)
  el<HTMLOutputElement>('#speed-output').value = `${state.timeScale.toFixed(2)}×`
}
function setView(name: ViewName): void {
  const distance = 5
  controls.target.set(0, 1.14, 0)
  if (name === 'front') camera.position.set(0, 1.18, distance)
  else if (name === 'back') camera.position.set(0, 1.18, -distance)
  else camera.position.set(distance, 1.18, 0)
  controls.update()
}
function fail(message: string): void {
  state.status = 'error'
  state.error = message
  statusBadge.classList.add('failed')
  el('#status-text').textContent = '角色加载未完成'
  el('.loading-panel').hidden = false
  el('#loading-title').textContent = '暂时无法预览'
  el('#loading-detail').textContent = `${message} 请确认 ${MODEL_URL} 已导出，再刷新页面。`
  actionButtons.forEach(button => { button.disabled = true })
  pauseButton.disabled = true
  speedInput.disabled = true
  skeletonInput.disabled = true
}

actionButtons.forEach(button => button.addEventListener('click', () => play(button.dataset.clip as ClipName)))
root.querySelectorAll<HTMLButtonElement>('[data-view]').forEach(button => button.addEventListener('click', () => setView(button.dataset.view as ViewName)))
pauseButton.addEventListener('click', () => setPaused(!state.paused))
speedInput.addEventListener('input', () => setTimeScale(Number(speedInput.value)))
skeletonInput.addEventListener('change', () => {
  state.skeletonVisible = skeletonInput.checked
  if (helper) helper.visible = state.skeletonVisible
})
el<HTMLInputElement>('#grid').addEventListener('change', event => { grid.visible = (event.target as HTMLInputElement).checked })

new GLTFLoader().load(MODEL_URL, gltf => {
  try {
    const model = gltf.scene
    const bones = new Set<string>()
    model.traverse(object => {
      if (object instanceof THREE.Bone) bones.add(object.uuid)
      if (object instanceof THREE.Mesh) {
        state.meshCount++
        object.castShadow = true
        object.receiveShadow = false
      }
      if (object instanceof THREE.SkinnedMesh) {
        state.skinnedMeshCount++
        object.frustumCulled = false
        object.skeleton.bones.forEach(bone => bones.add(bone.uuid))
      }
    })
    state.modelLoaded = true
    state.boneCount = bones.size
    state.clips = gltf.animations.map(clip => ({ name: clip.name, duration: clip.duration, tracks: clip.tracks.length }))
    const missing = CLIP_NAMES.filter(name => !gltf.animations.some(clip => clip.name === name))
    if (missing.length) throw new Error(`GLB 缺少动作：${missing.join('、')}。`)
    if (!state.boneCount || !state.skinnedMeshCount) throw new Error('GLB 尚未包含可用骨骼与蒙皮。')
    scene.add(model)
    helper = new THREE.SkeletonHelper(model)
    helper.visible = false
    helper.renderOrder = 10
    const helperMaterial = helper.material as THREE.LineBasicMaterial
    helperMaterial.depthTest = false
    helperMaterial.transparent = true
    helperMaterial.opacity = 0.8
    scene.add(helper)
    mixer = new THREE.AnimationMixer(model)
    CLIP_NAMES.forEach(name => actions.set(name, mixer!.clipAction(gltf.animations.find(clip => clip.name === name)!)))
    mixer.addEventListener('finished', event => {
      if (event.action === currentAction && state.currentAction === 'jump') play(previousBase)
    })
    state.status = 'ready'
    el('#bone-count').textContent = String(state.boneCount)
    el('#skin-count').textContent = String(state.skinnedMeshCount)
    el('#status-text').textContent = '校园男生 v2 · 四组动作'
    statusBadge.classList.add('ready')
    el('.loading-panel').hidden = true
    actionButtons.forEach(button => { button.disabled = false })
    pauseButton.disabled = false
    speedInput.disabled = false
    skeletonInput.disabled = false
    play('idle')
  } catch (error) { fail(error instanceof Error ? error.message : String(error)) }
}, progress => {
  if (progress.total > 0) el('#loading-detail').textContent = `正在读取模型与动作 · ${Math.round(progress.loaded / progress.total * 100)}%`
}, error => fail(error instanceof Error ? error.message : 'GLB 读取失败。'))

const resize = new ResizeObserver(() => {
  const width = stage.clientWidth
  const height = stage.clientHeight
  if (!width || !height) return
  renderer.setSize(width, height, false)
  camera.aspect = width / height
  camera.updateProjectionMatrix()
})
resize.observe(stage)
renderer.setAnimationLoop(() => {
  const delta = Math.min(clock.getDelta(), 0.05)
  if (mixer && !state.paused) mixer.update(delta)
  if (currentAction) {
    state.currentTime = currentAction.time
    el('.stage-timing').textContent = `${currentAction.time.toFixed(2)} / ${currentAction.getClip().duration.toFixed(2)} s`
  }
  controls.update()
  renderer.render(scene, camera)
})
window.addEventListener('pagehide', () => {
  renderer.setAnimationLoop(null)
  resize.disconnect()
  controls.dispose()
  renderer.dispose()
}, { once: true })
