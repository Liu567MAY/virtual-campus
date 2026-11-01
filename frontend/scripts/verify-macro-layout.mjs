import { createHash } from 'node:crypto'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { dirname, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { BUILDINGS, GREEN_AREAS, LAYOUT_VERSION, ROAD_HEIGHT, SPORTS_FIELDS, SQUARES } from '../src/three/layout/campusLayout.ts'
import { assembleMacroCampus } from '../src/three/layout/loadMacroCampus.ts'
import { findRoadRoute, validateRoadGraph } from '../src/three/layout/roadGraph.ts'
import { SPORTS_COURTS } from '../src/three/layout/sportsCourts.ts'
import { canMove, isPositionSafe, validateNavigation } from '../src/three/player/navigation.ts'

const frontend = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const project = resolve(frontend, '..')
const output = resolve(project, 'docs/campus-macro-layout-report.json')
const routes = [
  ['南门 → 敬业楼', 'SouthGate_Entrance', 'JingYeBuilding_Entrance'],
  ['南门 → 图书馆', 'SouthGate_Entrance', 'Library_Entrance'],
  ['南门 → 体育馆', 'SouthGate_Entrance', 'SportsBuilding_Entrance'],
  ['敬业楼 → 体育馆', 'JingYeBuilding_Entrance', 'SportsBuilding_Entrance'],
  ['宿舍区 → 食堂区', 'DormitoryArea_Entrance', 'DiningArea_Entrance'],
  ['南门 → 1918 美食广场', 'SouthGate_Entrance', 'DiningArea_Entrance'],
]
const report = {
  generatedAt: new Date().toISOString(),
  layoutVersion: LAYOUT_VERSION,
  passed: false,
  coordinateSystem: { units: 'metres', east: '+X', north: '-Z', groundRoadHeight: ROAD_HEIGHT },
  scope: '真实 GLB 几何、入口、碰撞与道路拓扑检查；纹理用 CPU 占位解码器，不属于美术审核。坐标为参考图拓扑推定，非测绘。',
  sources: [],
  issues: [],
}
const digest = bytes => createHash('sha256').update(bytes).digest('hex')
const relativePath = path => relative(project, path).replaceAll('\\', '/')

async function parseAsset(path) {
  const absolute = resolve(frontend, path)
  const bytes = await readFile(absolute)
  if (bytes.subarray(0, 4).toString('ascii') !== 'glTF' || bytes.readUInt32LE(4) !== 2 || bytes.readUInt32LE(8) !== bytes.length) {
    throw new Error(`GLB 头部或长度无效：${relativePath(absolute)}`)
  }
  report.sources.push({ path: relativePath(absolute), bytes: bytes.length, sha256: digest(bytes) })
  const loader = new GLTFLoader()
  // Identical to macroCampus.test.ts: parse real meshes/transforms/materials while
  // substituting only the unavailable Node image decoder.
  loader.register(() => ({ name: 'CPU_TEST_TEXTURE_DECODER', loadTexture: async () => new THREE.Texture() }))
  return (await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '')).scene
}

function objectSummary(object) {
  if (!object) return null
  const bounds = new THREE.Box3().setFromObject(object)
  let meshes = 0
  object.traverse(child => { if (child instanceof THREE.Mesh) meshes++ })
  return {
    objectName: object.name,
    position: object.position.toArray(),
    rotationRadians: object.rotation.toArray().slice(0, 3),
    rotationDegrees: object.rotation.toArray().slice(0, 3).map(THREE.MathUtils.radToDeg),
    scale: object.scale.toArray(),
    worldPosition: object.getWorldPosition(new THREE.Vector3()).toArray(),
    bounds: { min: bounds.min.toArray(), max: bounds.max.toArray() },
    meshCount: meshes,
  }
}

try {
  const [legacy, jingye, canteen] = await Promise.all([
    parseAsset('public/models/campus/Campus_Alpha_Integrated.glb'),
    parseAsset('public/models/teaching_building_ac_v1.glb'),
    parseAsset('public/models/canteen_1918_ac_v1.glb'),
  ])
  const { root, graph, navigation: rawNavigation, entrances, report: sceneReport } = assembleMacroCampus(legacy, jingye, { labels: false, canteen })
  const navigation = validateNavigation(rawNavigation)
  root.updateWorldMatrix(true, true)
  const nodes = new Map(graph.nodes.map(node => [node.id, node]))
  const edges = new Map(graph.edges.map(edge => [edge.id, edge]))
  const entryMap = new Map(entrances.map(entry => [entry.id, entry]))
  const graphCheck = validateRoadGraph(graph, navigation, GREEN_AREAS)
  report.graphValidation = graphCheck
  report.issues.push(...graphCheck.issues, ...graphCheck.roadWidthIssues)

  const roadMeshes = new Map()
  root.traverse(object => {
    if (object instanceof THREE.Mesh && object.userData.edgeId) {
      roadMeshes.set(object.userData.edgeId, [...(roadMeshes.get(object.userData.edgeId) ?? []), object])
    }
  })
  const edgeChecks = graph.edges.map(edge => {
    const a = nodes.get(edge.from), b = nodes.get(edge.to)
    const passable = !!a && !!b && canMove([a.position[0], ROAD_HEIGHT, a.position[1]], [b.position[0], ROAD_HEIGHT, b.position[1]], navigation)
    const meshes = roadMeshes.get(edge.id) ?? []
    const meshMatches = meshes.length > 0 && meshes.every(mesh => ['from', 'to', 'width', 'kind'].every(key => mesh.userData[key] === edge[key]))
    if (!passable) report.issues.push(`道路不可连续通行：${edge.id}`)
    if (!meshMatches) report.issues.push(`道路 Mesh 与 Graph 不一致：${edge.id}`)
    return { id: edge.id, from: edge.from, to: edge.to, kind: edge.kind, width: edge.width, passable, meshMatches, meshCount: meshes.length }
  })
  for (const id of roadMeshes.keys()) if (!edges.has(id)) report.issues.push(`道路 Mesh 没有对应 Edge：${id}`)
  report.edgeChecks = edgeChecks
  report.entrances = entrances.map(entry => {
    const connectedEdges = graph.edges.filter(edge => edge.from === entry.nodeId || edge.to === entry.nodeId)
    const node = nodes.get(entry.nodeId)
    const valid = !!node && node.position[0] === entry.position[0] && node.position[1] === entry.position[2] && connectedEdges.length > 0 && isPositionSafe(entry.position, navigation)
    if (!valid) report.issues.push(`入口没有安全连接：${entry.id}`)
    return {
      ...entry, valid,
      connections: connectedEdges.map(edge => {
        const otherId = edge.from === entry.nodeId ? edge.to : edge.from
        return { edgeId: edge.id, kind: edge.kind, roadNodeId: otherId, roadNodeLabel: nodes.get(otherId)?.label ?? otherId, roadNodePosition: nodes.get(otherId)?.position }
      }),
    }
  })
  report.buildings = BUILDINGS.map(placement => {
    const object = root.getObjectByName(`BLDG_${placement.id}`)
    if (!object) report.issues.push(`缺少建筑实例：${placement.id}`)
    const facadeGlyphs = []
    object?.traverse(child => { if (child.userData.role === 'building-name') facadeGlyphs.push({ name: child.name, text: child.userData.signText }) })
    return { ...placement, ...objectSummary(object), facadeGlyphs, provisional: object?.userData.provisional ?? placement.provisional ?? false, entrances: report.entrances.filter(entry => entry.buildingId === placement.id) }
  })
  const diningWrapper = root.getObjectByName('BLDG_DiningArea')
  const diningAsset = diningWrapper?.getObjectByName('CANTEEN_ROOT')
  const authoredCanteen = canteen.getObjectByName('CANTEEN_ROOT')
  const diningEntry = entryMap.get('DiningArea_Entrance')
  const authoredMarker = diningAsset?.getObjectByName('DiningArea_EntrancePoint')?.getWorldPosition(new THREE.Vector3())
  const canteenCloneIssues = []
  const compareCanteen = (source, instance) => {
    if (!instance || source === instance || source.name !== instance.name || source.children.length !== instance.children.length) {
      canteenCloneIssues.push(`${source.name}: hierarchy or instance mismatch`)
      return
    }
    if (!source.position.equals(instance.position) || !source.quaternion.equals(instance.quaternion) || !source.scale.equals(instance.scale)) canteenCloneIssues.push(`${source.name}: authored transform changed`)
    if (source instanceof THREE.Mesh) {
      const sourceMaterials = Array.isArray(source.material) ? source.material : [source.material]
      const instanceMaterials = Array.isArray(instance.material) ? instance.material : [instance.material]
      if (!(instance instanceof THREE.Mesh) || source.geometry !== instance.geometry || sourceMaterials.length !== instanceMaterials.length || sourceMaterials.some((material, index) => material !== instanceMaterials[index])) canteenCloneIssues.push(`${source.name}: authored geometry/material changed`)
    }
    source.children.forEach((child, index) => compareCanteen(child, instance.children[index]))
  }
  if (authoredCanteen && diningAsset) compareCanteen(authoredCanteen, diningAsset)
  else canteenCloneIssues.push('CANTEEN_ROOT missing')
  const hasReviewEnvironment = []
  diningWrapper?.traverse(object => { if (/^ENV_|^ENVIRONMENT$/.test(object.name)) hasReviewEnvironment.push(object.name) })
  const sourceExport = resolve(project, 'virtual-campus-source/exports/canteen_1918/canteen_1918_ac_v1.glb')
  const exportDigest = digest(await readFile(sourceExport))
  const runtimeDigest = report.sources.find(source => source.path.endsWith('/canteen_1918_ac_v1.glb'))?.sha256
  const junctionPoint = [-353, ROAD_HEIGHT, -238]
  report.canteenIntegration = {
    asset: 'canteen_1918_ac_v1.glb', sourceExport: relativePath(sourceExport), sourceExportSha256: exportDigest,
    runtimeMatchesSourceExport: runtimeDigest === exportDigest,
    preservesAuthoredGeometryMaterialsAndLocalTransforms: canteenCloneIssues.length === 0,
    cloneIssues: canteenCloneIssues,
    placement: objectSummary(diningWrapper),
    sourceStoreys: diningAsset?.userData.storeys ?? null,
    sourceArtStyle: diningAsset?.userData.art_style ?? null,
    oldGreyboxRemoved: !root.getObjectByName('Greybox_central_canteen'),
    isolatedReviewEnvironmentImported: hasReviewEnvironment,
    authoredEntranceWorld: authoredMarker?.toArray() ?? null,
    navigationEntrance: diningEntry?.position ?? null,
    entranceMatchesAuthoredMarker: !!diningEntry && !!authoredMarker && Math.abs(diningEntry.position[0] - authoredMarker.x) < .001 && Math.abs(diningEntry.position[2] - authoredMarker.z) < .001 && diningEntry.provisional === false,
    southRoadApproach: { from: junctionPoint, to: diningEntry?.position ?? null, passable: !!diningEntry && canMove(junctionPoint, diningEntry.position, navigation, .55) },
    solidWingsBlockShortcuts: [[-20, 0], [20, 0], [0, -20]].every(([x, z]) => !isPositionSafe([-353 + x, ROAD_HEIGHT, -289 + z], navigation)),
    colliders: navigation.colliders.filter(collider => collider.name.startsWith('DiningArea')),
    scope: '地面入口接入同源道路 Graph，导航终点在中央凹入前院；本轮不新增楼梯、扶梯或室内跨层漫游。',
  }
  for (const key of ['runtimeMatchesSourceExport', 'preservesAuthoredGeometryMaterialsAndLocalTransforms', 'oldGreyboxRemoved', 'entranceMatchesAuthoredMarker', 'solidWingsBlockShortcuts']) if (!report.canteenIntegration[key]) report.issues.push(`食堂接入检查失败：${key}`)
  if (!report.canteenIntegration.southRoadApproach.passable || hasReviewEnvironment.length) report.issues.push('食堂南侧入口未连通，或错误导入了独立预览环境。')
  report.sportsFields = SPORTS_FIELDS.map(field => ({ ...field, ...objectSummary(root.getObjectByName(field.id)), entrances: report.entrances.filter(entry => entry.buildingId === field.id) }))
  report.sportsCourts = SPORTS_COURTS.map(court => {
    const object = root.getObjectByName(`SportsCourt_${court.id}`)
    const entrances = report.entrances.filter(entry => entry.buildingId === court.id)
    const footprint = navigation.colliders.find(collider => collider.name === `${court.id}_NoThroughRoad`)
    const start = entryMap.get('SouthGate_Entrance')?.nodeId
    const reachable = !!start && entrances.some(entry => !!findRoadRoute(graph, start, entry.nodeId))
    if (!object || !footprint || !reachable) report.issues.push(`球场没有完整的场地边界或入口连接：${court.label}`)
    return { ...court, ...objectSummary(object), footprint, entrances, reachable }
  })
  report.squares = SQUARES.map(square => ({ ...square, entrances: report.entrances.filter(entry => entry.buildingId === square.id) }))
  report.gates = ['SouthGate', 'NorthGate', 'WestGate'].map(id => ({ id, source: `${id.replace('Gate', '').toLowerCase()}_gate_*`, ...objectSummary(root.getObjectByName(id)), entrances: report.entrances.filter(entry => entry.buildingId === id) }))
  report.routes = routes.map(([label, start, end]) => {
    const startId = entryMap.get(start)?.nodeId, endId = entryMap.get(end)?.nodeId
    const route = startId && endId ? findRoadRoute(graph, startId, endId, ROAD_HEIGHT) : null
    if (!route) {
      report.issues.push(`无法规划路线：${label}`)
      return { label, start, end, passed: false, lengthMetres: null, nodeIds: [], edgeIds: [] }
    }
    const segments = route.edgeIds.map((edgeId, i) => ({
      edgeId, from: route.nodeIds[i], to: route.nodeIds[i + 1],
      passable: canMove(route.points[i], route.points[i + 1], navigation),
      lengthMetres: Math.hypot(route.points[i + 1][0] - route.points[i][0], route.points[i + 1][2] - route.points[i][2]),
    }))
    const passed = segments.every(segment => segment.passable)
    if (!passed) report.issues.push(`路线存在不可通行段：${label}`)
    const nodeLabels = route.nodeIds.map(id => nodes.get(id)?.label ?? id)
    return { label, start, end, passed, lengthMetres: route.length, nodeIds: route.nodeIds, edgeIds: route.edgeIds, nodeLabels, chineseNodeChain: nodeLabels.join(' → '), points: route.points, segments }
  })
  report.counts = {
    buildings: BUILDINGS.length, sportsFields: SPORTS_FIELDS.length, sportsCourts: SPORTS_COURTS.length, squares: SQUARES.length, gates: report.gates.length,
    entrances: entrances.length, nodes: graph.nodes.length, edges: graph.edges.length,
    mainRoadEdges: graph.edges.filter(edge => edge.kind === 'MainRoad').length,
    walkPathEdges: graph.edges.filter(edge => edge.kind === 'WalkPath').length,
    connectedComponents: graphCheck.components.length,
    collisionBoxes: navigation.colliders.length, protectedGreenAreas: GREEN_AREAS.length,
    roadMeshes: [...roadMeshes.values()].reduce((count, meshes) => count + meshes.length, 0),
    navigationRoads: navigation.roads.length, meshes: sceneReport.meshCount, materials: sceneReport.materialCount,
  }
  report.campusBounds = { min: sceneReport.bounds.min.toArray(), max: sceneReport.bounds.max.toArray() }
  report.colliders = navigation.colliders
  report.greenAreas = GREEN_AREAS
  report.rollback = { url: '/?layout=legacy&review=macro', preserved: root.getObjectByName('Legacy_Roads')?.userData.preserved === true }
  report.knownLimitations = [
    '宏观坐标来自参考图相对关系，距离仅为场景单位估算。',
    '图书馆在原坐标复用敬业楼完整模型，仅三个楼名字样使用独立 Blender 字形替换为图书馆；敬业楼源模型和原敬业楼实例保持不变。',
    '1918 美食广场完整复用动森版建筑 GLB，保持原尺寸与材质；沿用湖西食堂地块，以南侧主路接入中央凹入前院的真实入口点。',
    '食堂楼梯、扶梯和楼内空间保留建模效果，本轮只接通地面入口导航，未新增室内跨层通行或自动扶梯载人功能。',
    '北部局部实例按用户授权调整尺寸：体育馆、航空实验楼、西北内侧宿舍区、快递及后勤服务中心使用声明的外层缩放，新老体育场统一缩放为 0.68；源 GLB、内部网格和材质保持不变，文件哈希在 sources 中记录前后对照。',
    '缺少专有外观的建筑沿用既有示意资产，列表 provisional 字段标识；未新建或降级已完成模型。',
    '无已确认门位置的示意建筑采用外墙附近暂定入口，后续可以局部校准。',
    '本脚本不解码纹理或进行视觉验收；最终外观由用户在浏览器审核。',
  ]
  for (const source of report.sources) {
    source.sha256AfterAssembly = digest(await readFile(resolve(project, source.path)))
    source.unchanged = source.sha256 === source.sha256AfterAssembly
    if (!source.unchanged) report.issues.push(`源 GLB 文件发生变化：${source.path}`)
  }
  const snapshotDirectory = resolve(frontend, 'public/models/campus')
  await mkdir(snapshotDirectory, { recursive: true })
  await writeFile(resolve(snapshotDirectory, 'campus_macro_navigation.json'), JSON.stringify(navigation, null, 2) + '\n')
  await writeFile(resolve(snapshotDirectory, 'campus_macro_graph.json'), JSON.stringify({ layoutVersion: LAYOUT_VERSION, ...graph, entrances }, null, 2) + '\n')
  report.snapshots = {
    navigation: relativePath(resolve(snapshotDirectory, 'campus_macro_navigation.json')),
    graph: relativePath(resolve(snapshotDirectory, 'campus_macro_graph.json')),
    purpose: '检查快照；运行时继续由 assembleMacroCampus 生成同源布局，不读取这两个文件。',
  }
  report.passed = report.issues.length === 0 && graphCheck.fullWidthPassed && report.routes.every(route => route.passed)
} catch (error) {
  report.issues.push(error instanceof Error ? error.stack ?? error.message : String(error))
}

await mkdir(dirname(output), { recursive: true })
await writeFile(output, JSON.stringify(report, null, 2) + '\n')
console.log(`${report.passed ? 'PASS' : 'FAIL'} ${relativePath(output)}`)
if (report.counts) console.log(JSON.stringify(report.counts))
for (const route of report.routes ?? []) console.log(`${route.passed ? 'PASS' : 'FAIL'} ${route.label}: ${route.lengthMetres?.toFixed(1) ?? '?'} m`)
for (const issue of report.issues) console.error(issue)
if (!report.passed) process.exitCode = 1
