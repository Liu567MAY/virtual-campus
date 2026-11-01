import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import * as THREE from 'three'
import { updateCameraNearPlane } from '../src/three/scene/createScene.ts'

test('browser scene uses macro navigation and retains an isolated legacy loading branch', async () => {
  const scene = await readFile(new URL('../src/three/scene/createScene.ts', import.meta.url), 'utf8')
  for (const required of ['loadMacroCampus', "query.get('layout') === 'legacy'", 'loadIntegratedCampus', 'worldConfig.modelUrl', 'worldConfig.navigationUrl', 'validateNavigation(macro.navigation)', 'GroundSampler(campusRoot)', 'CameraCollision(campusRoot)', 'canMove', 'isPositionSafe', 'OrbitControls']) {
    assert.ok(scene.includes(required), `runtime must connect ${required}`)
  }
  assert.doesNotMatch(scene, /loadTestCampusModel|TEST_CAMPUS_MODEL_URL/)
})

test('review links enter north-up overview and route previews use the shared road graph', async () => {
  const scene = await readFile(new URL('../src/three/scene/createScene.ts', import.meta.url), 'utf8')
  assert.match(scene, /query\.get\('review'\) === 'macro'.*query\.get\('review'\) === 'four-buildings'\) setTopView\(\)/)
  assert.match(scene, /controls\.enablePan = active/)
  assert.match(scene, /findRoadRoute\(graph, definition\.start, definition\.end\)/)
  for (const [start, end] of [
    ['SouthGate_Entrance', 'JingYeBuilding_Entrance'],
    ['SouthGate_Entrance', 'Library_Entrance'],
    ['SouthGate_Entrance', 'SportsBuilding_Entrance'],
    ['JingYeBuilding_Entrance', 'SportsBuilding_Entrance'],
    ['DormitoryArea_Entrance', 'DiningArea_Entrance'],
  ]) {
    assert.ok(scene.includes(`start: '${start}', end: '${end}'`), `route ${start} → ${end} must be available`)
  }
})

test('campus interface exposes loading status, scrollable landmarks, route previews and north-up view', async () => {
  const app = await readFile(new URL('../src/views/CampusView.vue', import.meta.url), 'utf8')
  for (const required of ['landmarks', 'teleport', 'setOverview', 'setTopView', 'previewRoute', 'clearRoute', 'activeRoute.length', 'overflow-y: auto', 'WASD', 'Shift', 'role="status"', 'northHeading', '对照旧版', 'data-layout', 'data-route']) {
    assert.ok(app.includes(required), `interface must expose ${required}`)
  }
  assert.doesNotMatch(app, /校园测试场景|已保留占位场景/)
})

test('north indicator follows orbit heading and route overlays retain real scene depth', async () => {
  const scene = await readFile(new URL('../src/three/scene/createScene.ts', import.meta.url), 'utf8')
  assert.match(scene, /onHeadingChange\?\.\(THREE\.MathUtils\.radToDeg\(controls\.getAzimuthalAngle\(\)\)\)/)
  assert.match(scene, /startMaterial/)
  assert.match(scene, /endMaterial/)
  assert.doesNotMatch(scene, /depthTest:\s*false/)
})

test('distant overview resolves a 12 cm road above terrain and restores walking near plane', () => {
  const camera = new THREE.PerspectiveCamera(48, 414 / 645, 0.1, 4000)
  updateCameraNearPlane(camera, true, 2000)
  assert.equal(camera.near, 20)
  const terrainDepth = new THREE.Vector3(0, 0, -2000).project(camera).z
  const roadDepth = new THREE.Vector3(0, 0, -1999.88).project(camera).z
  assert.ok((terrainDepth - roadDepth) / 2 > 1 / (2 ** 24), 'road and terrain must occupy distinct 24-bit depth values')
  updateCameraNearPlane(camera, true, 70)
  assert.equal(camera.near, 1)
  updateCameraNearPlane(camera, false, 2000)
  assert.equal(camera.near, 0.1, 'walking must restore close wall/collision visibility')
})

test('overview export uses the live scene and restores the interactive renderer', async () => {
  const scene = await readFile(new URL('../src/three/scene/createScene.ts', import.meta.url), 'utf8')
  const app = await readFile(new URL('../src/views/CampusView.vue', import.meta.url), 'utf8')
  for (const required of ['const width = 1600, height = 1100', 'const captureCamera = camera.clone()', 'renderer.render(scene, captureCamera)', "canvas.toDataURL('image/png')", 'scene.fog = previousFog', 'renderer.setPixelRatio(previousPixelRatio)', 'renderer.setSize(previousSize.x, previousSize.y, false)']) {
    assert.ok(scene.includes(required), `capture must preserve ${required}`)
  }
  assert.match(app, /生成俯视图/)
  assert.match(app, /:href="snapshotUrl" download="campus-macro-overview\.png"/)
  assert.match(app, /下载俯视图片/)
})
