<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import UserPanel from '../components/UserPanel.vue'
import { useAuthStore } from '../stores/auth'
import { CAMPUS_ROUTES, createScene, type CampusScene } from '../three/scene/createScene'
import type { NavigationData, Point3 } from '../three/player/navigation'
import type { PlayerAnimation } from '../three/player/Player'

const canvas = ref<HTMLCanvasElement>()
const modelState = ref<'loading' | 'loaded' | 'error'>('loading')
const modelStatus = ref('正在展开校园地图…')
const progress = ref<number | null>(null)
const meshCount = ref(0)
const landmarks = ref<NavigationData['landmarks']>([])
const overview = ref(false)
const northHeading = ref(0)
const position = ref<Point3>([0, 0, 0])
const playerAnimation = ref<PlayerAnimation>('idle')
const currentPlace = ref('南门')
const notice = ref('')
const accountNotice = ref('')
const sessionNotice = ref('')
const profileOpen = ref(false)
const loggingOut = ref(false)
const activeRoute = ref<{ id: string; label: string; length: number } | null>(null)
const snapshotUrl = ref<string | null>(null)
const query = new URLSearchParams(window.location.search)
const legacy = query.get('layout') === 'legacy'
const panelOpen = ref(!(window.matchMedia('(max-width: 760px)').matches && ['macro', 'four-buildings'].includes(query.get('review') ?? '')))
let campus: CampusScene | undefined
const router = useRouter()
const auth = useAuthStore()
let checkingSession = false
let lastSessionCheck = 0

watch(profileOpen, open => campus?.setInputPaused(open), { flush: 'sync' })

async function verifySession() {
  if (checkingSession || loggingOut.value || document.visibilityState !== 'visible') return
  if (Date.now() - lastSessionCheck < 1000) return
  checkingSession = true
  lastSessionCheck = Date.now()
  try {
    await auth.fetchMe()
    sessionNotice.value = ''
  } catch (error) {
    if (error && typeof error === 'object' && 'code' in error && error.code === 'UNAUTHORIZED') {
      await router.replace({ path: '/login', query: { redirect: router.currentRoute.value.fullPath } })
    } else {
      sessionNotice.value = '暂时无法验证登录状态，请稍后再试。'
    }
  } finally {
    checkingSession = false
  }
}

function onResume() {
  void verifySession()
}

async function logout() {
  if (loggingOut.value) return
  loggingOut.value = true
  accountNotice.value = ''
  try {
    await auth.logout()
    await router.replace('/login')
  } catch {
    accountNotice.value = '退出登录失败，请稍后再试。'
  } finally {
    loggingOut.value = false
  }
}

function showError(error: Error) {
  modelState.value = 'error'
  modelStatus.value = error.message
}

function teleport(name: string) {
  if (campus?.teleport(name)) {
    currentPlace.value = name
    modelStatus.value = `已抵达${name} · 沿路慢慢走`
    notice.value = ''
  } else {
    notice.value = '这个落脚点暂时无法安全抵达，请选择其他地点。'
  }
}

function setOverview() {
  campus?.setOverview(!overview.value)
}

function previewRoute(id: string) {
  const displayed = campus?.previewRoute(id)
  notice.value = displayed ? '' : '这条路线暂时无法连通，请选择其他路线。'
  if (displayed && window.matchMedia('(max-width: 760px)').matches) panelOpen.value = false
}

function captureTopView() {
  snapshotUrl.value = campus?.captureTopView() ?? null
  notice.value = snapshotUrl.value ? '' : '俯视图片暂时生成失败，请稍后重试。'
}

function retry() {
  window.location.reload()
}

onMounted(() => {
  window.addEventListener('focus', onResume)
  document.addEventListener('visibilitychange', onResume)
  if (!canvas.value) return
  try {
    campus = createScene(canvas.value, {
      onModelLoaded(report, locations) {
        modelState.value = 'loaded'
        meshCount.value = report.meshCount
        landmarks.value = locations
        modelStatus.value = '校园已就绪 · 从南门出发，沿路慢慢走'
      },
      onModelProgress(value) {
        progress.value = value
        modelStatus.value = value === null ? '正在载入校园建筑…' : `正在载入校园建筑 · ${Math.floor(value)}%`
      },
      onModelError: showError,
      onOverviewChange(value) { overview.value = value },
      onHeadingChange(value) { northHeading.value = value },
      onPositionChange(value) { position.value = value },
      onAnimationChange(value) { playerAnimation.value = value },
      onRouteChange(value) { activeRoute.value = value },
    })
    campus.setInputPaused(profileOpen.value)
  } catch (error) {
    showError(error instanceof Error ? error : new Error(String(error)))
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('focus', onResume)
  document.removeEventListener('visibilitychange', onResume)
  campus?.destroy()
})
</script>

<template>
  <main class="scene-shell">
    <canvas ref="canvas" aria-label="仙林校园三维漫游场景" tabindex="0"></canvas>
    <header class="campus-heading">
      <span class="eyebrow">VIRTUAL CAMPUS / ALPHA</span>
      <h1>在仙林，走一走<span>校园漫游</span></h1>
      <p>羊山湖畔 · 日光正好</p>
      <div class="layout-context">
        <span class="layout-tag">{{ legacy ? '旧版校园 · 保留回退' : '宏观布局 · 路线预览' }}</span>
        <a :href="legacy ? '/?review=macro' : '/?layout=legacy&review=macro'">{{ legacy ? '查看新布局 ↗' : '对照旧版 ↗' }}</a>
      </div>
      <div class="account-actions">
        <button type="button" @click="profileOpen = true">我的资料</button>
        <button type="button" :disabled="loggingOut" @click="logout">{{ loggingOut ? '正在退出…' : '退出登录' }}</button>
      </div>
      <p v-if="accountNotice" class="account-notice" role="alert">{{ accountNotice }}</p>
      <p v-if="sessionNotice" class="account-notice" role="alert">{{ sessionNotice }}</p>
    </header>

    <UserPanel v-if="profileOpen" @close="profileOpen = false" />

    <button v-if="modelState === 'loaded'" class="north-compass" aria-label="北向指示，点击恢复北向俯视" title="点击恢复北向俯视" @click="campus?.setTopView()">
      <span class="compass-arrow" :style="{ transform: `rotate(${northHeading}deg)` }" aria-hidden="true">↑</span><span>北 N</span>
    </button>

    <section v-if="modelState !== 'loaded'" class="loading-panel" aria-live="polite">
      <span class="loading-mark">{{ modelState === 'error' ? '!' : '◌' }}</span>
      <h2>{{ modelState === 'error' ? '校园暂时未能打开' : '校园正在你眼前展开' }}</h2>
      <p>{{ modelStatus }}</p>
      <progress v-if="modelState === 'loading'" :value="progress ?? undefined" max="100" aria-label="校园加载进度"></progress>
      <button v-else class="primary-button" @click="retry">重新加载</button>
    </section>

    <button v-if="modelState === 'loaded'" class="panel-toggle" :aria-expanded="panelOpen" aria-controls="campus-landmarks" @click="panelOpen = !panelOpen">{{ panelOpen ? '收起面板 ↑' : '路线与地点 ↓' }}</button>

    <nav v-if="modelState === 'loaded' && panelOpen" id="campus-landmarks" class="landmark-panel" aria-label="校园地点">
      <div class="panel-label">去哪里看看？</div>
      <div class="landmark-list">
        <button v-for="landmark in landmarks" :key="landmark.name" :aria-pressed="currentPlace === landmark.name && !overview" @click="teleport(landmark.name)">
          {{ landmark.name }}<span aria-hidden="true">↗</span>
        </button>
      </div>
      <div class="view-actions">
        <button :aria-pressed="overview" @click="setOverview">{{ overview ? '回到地面' : '全校总览' }}</button>
        <button @click="campus?.setTopView()">↑ 北向俯视</button>
      </div>
      <div class="snapshot-actions">
        <button @click="captureTopView">生成俯视图</button>
        <a v-if="snapshotUrl" :href="snapshotUrl" download="campus-macro-overview.png">下载俯视图片</a>
      </div>
      <details v-if="!legacy" class="route-panel" open>
        <summary>道路路线预览</summary>
        <div class="route-list">
          <button v-for="route in CAMPUS_ROUTES" :key="route.id" :aria-pressed="activeRoute?.id === route.id" @click="previewRoute(route.id)">{{ route.label }}</button>
        </div>
        <template v-if="activeRoute">
          <p class="route-distance" role="status">{{ activeRoute.label }} · 约 {{ Math.round(activeRoute.length) }} 米</p>
          <div class="route-legend"><span><i class="route-start"></i>起点</span><span><i class="route-end"></i>入口终点</span><button @click="campus?.clearRoute()">收起</button></div>
        </template>
      </details>
      <p v-if="notice" class="notice" role="alert">{{ notice }}</p>
    </nav>

    <footer class="scene-footer">
      <p id="model-status" class="model-status" :data-state="modelState" :data-layout="legacy ? 'legacy' : 'macro'" :data-mesh-count="meshCount" :data-mode="overview ? 'overview' : 'walk'" :data-avatar="modelState === 'loaded' ? 'campus-boy-v2' : ''" :data-animation="playerAnimation" :data-route="activeRoute?.id ?? ''" :data-x="position[0].toFixed(3)" :data-y="position[1].toFixed(3)" :data-z="position[2].toFixed(3)" role="status">
        <span class="status-dot" :class="modelState"></span>{{ overview ? (activeRoute ? `${activeRoute.label} · 约 ${Math.round(activeRoute.length)} 米` : legacy ? '旧版总览 · 供布局对照' : '新布局总览 · 南门入校，沿湖分流') : modelStatus }}
      </p>
      <p class="controls-hint"><span v-if="!overview"><kbd>WASD</kbd> 行走</span><span v-if="!overview"><kbd>Shift</kbd> 奔跑</span><span v-if="!overview"><kbd>Space</kbd> 跳跃</span><span>左键拖动 · 环顾</span><span v-if="overview">右键拖动 · 平移</span><span>滚轮 · 远近</span></p>
    </footer>
  </main>
</template>

<style scoped>
button { font: inherit; cursor: pointer; }
button:focus-visible, a:focus-visible, canvas:focus-visible { outline: 2px solid #a7753c; outline-offset: 4px; }
.scene-shell, canvas { display: block; width: 100%; height: 100%; }
.scene-shell { position: relative; min-height: 100dvh; overflow: hidden; }
canvas { touch-action: none; }
.campus-heading { position: absolute; top: 30px; left: 34px; pointer-events: none; text-shadow: 0 1px 14px #fff9; }
.account-actions { display: flex; gap: 7px; margin-top: 13px; pointer-events: auto; }
.account-actions button { padding: 7px 10px; border: 1px solid #d9dece; border-radius: 7px; background: #fffdf3e8; color: #4d6654; font-size: 11px; box-shadow: 0 3px 16px #3d574210; }
.account-actions button:hover { background: #f4f2e7; }
.account-actions button:disabled { cursor: wait; opacity: 0.65; }
.account-notice { width: max-content; max-width: min(300px, calc(100vw - 42px)); margin-top: 7px !important; padding: 6px 9px; border-radius: 6px; background: #fffdf3; color: #976644 !important; font-size: 11px !important; letter-spacing: 0 !important; pointer-events: auto; }
.eyebrow { color: #607365; font-size: 10px; font-weight: 700; letter-spacing: 0.22em; }
h1 { margin: 10px 0 7px; font-size: 27px; font-weight: 500; letter-spacing: 0.08em; }
h1 span { margin-left: 13px; padding-left: 13px; border-left: 1px solid #74827275; font-size: 12px; letter-spacing: 0.13em; vertical-align: middle; }
.campus-heading p { margin: 0; color: #697c6d; font-size: 12px; letter-spacing: 0.18em; }
.layout-context { display: flex; align-items: center; gap: 12px; margin-top: 13px; font-size: 11px; }
.layout-tag { padding: 6px 9px; border-radius: 6px; background: #fffdf3e8; color: #4d6654; }
.layout-context a { pointer-events: auto; color: #61745b; text-underline-offset: 3px; }
.north-compass { position: absolute; top: 207px; left: 34px; display: grid; justify-items: center; gap: 1px; width: 44px; padding: 7px 5px; border: 1px solid #fffaf1; border-radius: 12px; background: #fffdf3e8; color: #405d4b; box-shadow: 0 3px 16px #3d574210; font-size: 10px; }
.compass-arrow { display: block; width: 24px; height: 29px; font-size: 26px; line-height: 27px; transform-origin: 50% 55%; }
.panel-toggle { position: absolute; top: 32px; right: 28px; padding: 10px 14px; border: 1px solid #fffaf1; border-radius: 10px; background: #fffdf3ed; color: #4d6654; box-shadow: 0 3px 16px #3d574210; font-size: 11px; }
.panel-toggle:hover { background: #f4f2e7; }
.landmark-panel { position: absolute; top: 76px; right: 28px; width: 208px; max-height: min(650px, calc(100dvh - 164px)); overflow-y: auto; padding: 15px; background: #fffdf3e8; border: 1px solid #fffaf1; border-radius: 16px; box-shadow: 0 6px 28px #3d574216; backdrop-filter: blur(12px); scrollbar-width: thin; }
.panel-label { margin-bottom: 12px; color: #7d8875; font-size: 11px; letter-spacing: 0.12em; }
.landmark-list { display: grid; gap: 3px; max-height: 235px; overflow-y: auto; scrollbar-width: thin; }
.landmark-list button { display: flex; justify-content: space-between; padding: 10px 11px; border: 0; border-radius: 7px; color: #44564a; background: transparent; text-align: left; font-size: 12px; }
.landmark-list button span { color: #8e9a83; }
.landmark-list button:hover { background: #e7ebdf; }
.landmark-list button[aria-pressed="true"] { color: #fffef3; background: #657d68; }
.landmark-list button[aria-pressed="true"] span { color: #e2dbc1; }
.view-actions { display: flex; gap: 5px; margin-top: 12px; padding-top: 11px; border-top: 1px solid #d9dece; }
.view-actions button { flex: 1; padding: 8px 2px; border: 0; border-radius: 6px; color: #786141; background: #f0eadb; font-size: 11px; }
.view-actions button:hover { background: #e9dfca; }
.snapshot-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 9px; font-size: 11px; }
.snapshot-actions button { padding: 7px 9px; border: 1px solid #d9dece; border-radius: 6px; background: #f6f5eb; color: #546b58; font-size: 11px; }
.snapshot-actions a { color: #526d58; text-underline-offset: 3px; }
.route-panel { margin-top: 15px; padding-top: 12px; border-top: 1px solid #d9dece; }
.route-panel summary { color: #7d8875; font-size: 11px; cursor: pointer; }
.route-list { display: grid; gap: 4px; margin-top: 9px; }
.route-list button { padding: 7px 9px; border: 1px solid #dfdfce; border-radius: 6px; background: transparent; color: #655c46; font-size: 11px; text-align: left; }
.route-list button:hover, .route-list button[aria-pressed="true"] { border-color: #c39352; background: #f3e4c9; }
.route-distance { margin: 10px 0 0; color: #996524; font-size: 11px; line-height: 1.6; }
.route-legend { display: flex; align-items: center; gap: 9px; margin-top: 8px; font-size: 10px; color: #697465; }
.route-legend span { display: flex; align-items: center; gap: 4px; }
.route-legend i { display: inline-block; width: 6px; height: 6px; border-radius: 50%; }
.route-start { background: #237b69; }
.route-end { background: #be4742; }
.route-legend button { margin-left: auto; padding: 2px 0; border: 0; background: transparent; color: #7b715f; font-size: 10px; text-decoration: underline; }
.scene-footer { position: absolute; left: 28px; right: 28px; bottom: 22px; display: flex; align-items: center; justify-content: space-between; gap: 14px; pointer-events: none; }
.model-status, .controls-hint { margin: 0; padding: 11px 15px; border-radius: 9px; background: #fffdf3e8; box-shadow: 0 4px 20px #3d57420c; font-size: 11px; }
.model-status { display: flex; align-items: center; gap: 8px; }
.status-dot { display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: #bba675; flex: 0 0 auto; }
.status-dot.loaded { background: #6e916d; }
.status-dot.error { background: #b76143; }
.controls-hint { display: flex; gap: 17px; color: #687765; }
kbd { margin-right: 3px; color: #3c5543; font-family: inherit; font-size: 11px; }
.loading-panel { position: absolute; top: 50%; left: 50%; width: min(400px, calc(100% - 40px)); transform: translate(-50%, -50%); padding: 34px; text-align: center; background: #fffdf3f0; border-radius: 18px; box-shadow: 0 15px 65px #48635615; }
.loading-mark { font-size: 40px; color: #9aa781; }
.loading-panel h2 { margin: 16px 0 10px; font-size: 18px; font-weight: 500; }
.loading-panel p { color: #7a8473; font-size: 12px; line-height: 1.7; overflow-wrap: anywhere; }
progress { width: 100%; height: 4px; margin-top: 12px; accent-color: #748b6d; }
.primary-button { margin-top: 15px; padding: 10px 22px; border: 0; border-radius: 7px; background: #657d68; color: #fffdf3; }
.notice { font-size: 11px; line-height: 1.7; color: #976644; }
@media (max-width: 760px) {
  .campus-heading { top: 21px; left: 21px; }
  h1 { font-size: 21px; }
  h1 span { display: none; }
  .layout-context { gap: 8px; margin-top: 9px; font-size: 10px; }
  .north-compass { top: 194px; left: 21px; }
  .panel-toggle { top: 148px; right: 15px; }
  .landmark-panel { top: 190px; right: 15px; width: 184px; max-height: calc(100dvh - 310px); padding: 12px; }
  .landmark-list { max-height: 150px; }
  .landmark-list button { padding: 8px; }
  .scene-footer { left: 15px; right: 15px; bottom: 15px; flex-direction: column; align-items: flex-start; gap: 7px; }
  .controls-hint { flex-wrap: wrap; gap: 10px; }
}
</style>
