import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import test from 'node:test'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { BUILDINGS, GREEN_AREAS, ROAD_HEIGHT, SPORTS_FIELDS, SQUARES } from '../src/three/layout/campusLayout.ts'
import { assembleMacroCampus } from '../src/three/layout/loadMacroCampus.ts'
import { findRoadRoute, validateRoadGraph } from '../src/three/layout/roadGraph.ts'
import { SPORTS_COURTS } from '../src/three/layout/sportsCourts.ts'
import { canMove, isPositionSafe, validateNavigation, type Point3 } from '../src/three/player/navigation.ts'
import { GroundSampler } from '../src/three/player/ground.ts'

async function parseAsset(path: string): Promise<THREE.Group> {
  const bytes = await readFile(resolve(path))
  assert.equal(bytes.subarray(0, 4).toString('ascii'), 'glTF')
  assert.equal(bytes.readUInt32LE(8), bytes.length)
  const loader = new GLTFLoader()
  // Node has no image decoder. All real geometry, transforms, material values and
  // texture references are parsed; browser rendering verifies the actual pixels.
  loader.register(() => ({ name: 'CPU_TEST_TEXTURE_DECODER', loadTexture: async () => new THREE.Texture() }))
  return (await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer, '')).scene
}

function geometryDigest(geometry: THREE.BufferGeometry): string {
  const hash = createHash('sha256')
  const attributes = [...Object.entries(geometry.attributes), ...Object.entries(geometry.morphAttributes).flatMap(([name, attrs]) => attrs.map((attr, i) => [`morph:${name}:${i}`, attr] as const))]
  if (geometry.index) attributes.push(['index', geometry.index])
  for (const [name, attribute] of attributes.sort(([a], [b]) => a.localeCompare(b))) {
    const array = attribute instanceof THREE.InterleavedBufferAttribute ? attribute.data.array : attribute.array
    hash.update(`${name}:${attribute.itemSize}:${attribute.normalized}:`)
    hash.update(new Uint8Array(array.buffer, array.byteOffset, array.byteLength))
  }
  hash.update(JSON.stringify(geometry.groups))
  return hash.digest('hex')
}

function snapshotSources(roots: THREE.Group[]) {
  const objects: { object: THREE.Object3D; name: string; userData: string; parent: THREE.Object3D | null; position: number[]; rotation: number[]; scale: number[] }[] = []
  const geometries = new Map<THREE.BufferGeometry, string>()
  const materials = new Map<THREE.Material, string>()
  const meshes: THREE.Mesh[] = []
  for (const root of roots) root.traverse(object => {
    objects.push({ object, name: object.name, userData: JSON.stringify(object.userData), parent: object.parent, position: object.position.toArray(), rotation: object.quaternion.toArray(), scale: object.scale.toArray() })
    if (!(object instanceof THREE.Mesh)) return
    meshes.push(object)
    if (!geometries.has(object.geometry)) geometries.set(object.geometry, geometryDigest(object.geometry))
    for (const material of Array.isArray(object.material) ? object.material : [object.material]) {
      if (!materials.has(material)) materials.set(material, JSON.stringify(material.toJSON()))
    }
  })
  return { objects, geometries, materials, meshes }
}

const routePairs = [
  ['SouthGate_Entrance', 'JingYeBuilding_Entrance'],
  ['SouthGate_Entrance', 'Library_Entrance'],
  ['SouthGate_Entrance', 'SportsBuilding_Entrance'],
  ['JingYeBuilding_Entrance', 'SportsBuilding_Entrance'],
  ['DormitoryArea_Entrance', 'DiningArea_Entrance'],
  ['SouthGate_Entrance', 'DiningArea_Entrance'],
] as const

const libraryGlyphs = [
  ['Details_LibraryName_0', 'Details_Name_0', '图'],
  ['Details_LibraryName_1', 'Details_Name_1', '书'],
  ['Details_LibraryName_2', 'Details_Name_2', '馆'],
] as const

test('macro campus assembles unchanged source assets into a coherent, paved navigation layout', async t => {
  const [legacy, jingye, canteen] = await Promise.all([
    parseAsset('public/models/campus/Campus_Alpha_Integrated.glb'),
    parseAsset('public/models/teaching_building_ac_v1.glb'),
    parseAsset('public/models/canteen_1918_ac_v1.glb'),
  ])
  const source = snapshotSources([legacy, jingye, canteen])
  const campus = assembleMacroCampus(legacy, jingye, { labels: false, canteen })
  const { root, graph, entrances } = campus
  const navigation = validateNavigation(campus.navigation)
  root.updateMatrixWorld(true)
  const nodes = new Map(graph.nodes.map(node => [node.id, node]))
  const edges = new Map(graph.edges.map(edge => [edge.id, edge]))
  const entranceMap = new Map(entrances.map(entrance => [entrance.id, entrance]))
  const buildings = new Map<string, THREE.Object3D>()
  const roads = new Map<string, THREE.Mesh[]>()
  const pavedJunctions: THREE.Mesh[] = []
  root.traverse(object => {
    if (object.name.startsWith('BLDG_') && object.userData.buildingId) {
      assert.ok(!buildings.has(object.userData.buildingId), `duplicate building wrapper ${object.userData.buildingId}`)
      buildings.set(object.userData.buildingId, object)
    }
    if (object instanceof THREE.Mesh && typeof object.userData.edgeId === 'string') {
      const id = object.userData.edgeId
      roads.set(id, [...(roads.get(id) ?? []), object])
    }
    if (object instanceof THREE.Mesh && typeof object.userData.nodeId === 'string' && object.userData.walkable) pavedJunctions.push(object)
  })

  await t.test('source transforms, geometry, materials and authored mesh scales are preserved', () => {
    for (const saved of source.objects) {
      assert.equal(saved.object.name, saved.name, `${saved.name} source name changed`)
      assert.equal(JSON.stringify(saved.object.userData), saved.userData, `${saved.name} source metadata changed`)
      assert.equal(saved.object.parent, saved.parent, `${saved.object.name} source parent changed`)
      assert.deepEqual(saved.object.position.toArray(), saved.position, `${saved.object.name} source position changed`)
      assert.deepEqual(saved.object.quaternion.toArray(), saved.rotation, `${saved.object.name} source rotation changed`)
      assert.deepEqual(saved.object.scale.toArray(), saved.scale, `${saved.object.name} source scale changed`)
    }
    for (const [geometry, digest] of source.geometries) assert.equal(geometryDigest(geometry), digest, `source geometry ${geometry.name} changed`)
    for (const [material, json] of source.materials) assert.equal(JSON.stringify(material.toJSON()), json, `source material ${material.name} changed`)
    const usedSourceGeometry = new Set<THREE.BufferGeometry>()
    const assertSourceMeshes = (wrapper: THREE.Object3D, id: string) => {
      let meshCount = 0
      wrapper.traverse(object => {
        if (!(object instanceof THREE.Mesh)) return
        meshCount++
        const libraryGlyph = id === 'Library' && libraryGlyphs.find(([name]) => name === object.name)
        const originalGlyph = libraryGlyph ? jingye.getObjectByName(libraryGlyph[1]) : undefined
        if (libraryGlyph) {
          assert.ok(originalGlyph instanceof THREE.Mesh)
          assert.ok(!source.geometries.has(object.geometry), `${id}/${object.name}: library needs its own name geometry`)
          assert.equal(object.material, originalGlyph.material, `${id}/${object.name}: keep the authored sign material`)
          assert.deepEqual(object.position.toArray(), originalGlyph.position.toArray(), `${id}/${object.name}: keep the authored sign position`)
          assert.deepEqual(object.quaternion.toArray(), originalGlyph.quaternion.toArray(), `${id}/${object.name}: keep the authored sign rotation`)
        } else {
          assert.ok(source.geometries.has(object.geometry), `${id}/${object.name}: generated replacement geometry`)
          usedSourceGeometry.add(object.geometry)
        }
        const materials = Array.isArray(object.material) ? object.material : [object.material]
        for (const material of materials) assert.ok(source.materials.has(material), `${id}/${object.name}: replaced material`)
        const candidates = originalGlyph instanceof THREE.Mesh ? [originalGlyph] : source.meshes.filter(mesh => mesh.geometry === object.geometry)
        assert.ok(candidates.some(mesh => mesh.scale.distanceTo(object.scale) < 1e-7), `${id}/${object.name}: altered authored scale`)
      })
      assert.ok(meshCount > 0, `${id}: empty asset wrapper`)
    }
    const resizedIds = ['SportsBuilding', 'AviationLab', 'DormitoryWestInner', 'CourierCenter', 'LogisticsCenter']
    assert.deepEqual(BUILDINGS.filter(placement => placement.instanceScale).map(placement => placement.id).sort(), resizedIds.sort(), 'instance resizing is restricted to the five authorized northern placeholders')
    for (const placement of BUILDINGS) {
      const wrapper = buildings.get(placement.id)
      assert.ok(wrapper, `missing instance ${placement.id}`)
      assert.deepEqual(wrapper.scale.toArray(), placement.instanceScale ?? [1, 1, 1], `${placement.id}: wrapper must use only its declared instance scale`)
      assertSourceMeshes(wrapper, placement.id)
    }
    for (const id of ['JingYeBuilding', 'Library', 'LeQunBuilding', 'DiningArea']) assert.deepEqual(buildings.get(id)!.scale.toArray(), [1, 1, 1], `${id}: detailed building dimensions must remain unchanged`)
    for (const field of SPORTS_FIELDS) {
      const wrapper = root.getObjectByName(field.id)
      assert.ok(wrapper, `missing field ${field.id}`)
      assert.deepEqual(wrapper.scale.toArray(), [.68, .68, .68], `${field.id}: resize only the field wrapper`)
      assertSourceMeshes(wrapper, field.id)
      const bounds = new THREE.Box3().setFromObject(wrapper)
      const collider = navigation.colliders.find(item => item.name === `${field.id}_NoThroughRoad`)
      assert.ok(collider, `${field.id}: missing field collider`)
      for (const axis of [0, 2]) {
        assert.ok(Math.abs(collider.min[axis] - bounds.min.toArray()[axis]) < 1e-6, `${field.id}: collider minimum must follow the scaled world footprint`)
        assert.ok(Math.abs(collider.max[axis] - bounds.max.toArray()[axis]) < 1e-6, `${field.id}: collider maximum must follow the scaled world footprint`)
      }
    }
    assert.ok(usedSourceGeometry.size > 40, 'the detailed source building meshes must remain in use')
  })

  await t.test('1918 canteen replaces only its greybox with an unchanged complete building instance', () => {
    const placement = BUILDINGS.find(item => item.id === 'DiningArea')!
    const wrapper = buildings.get('DiningArea')!
    const authored = canteen.getObjectByName('CANTEEN_ROOT')!
    const instance = wrapper.getObjectByName('CANTEEN_ROOT')!
    assert.equal(placement.source, 'canteen-ac')
    assert.equal(placement.label, '1918 美食广场')
    assert.deepEqual(wrapper.position.toArray(), [-353, 0, -289])
    assert.deepEqual(wrapper.scale.toArray(), [1, 1, 1])
    assert.equal(wrapper.rotation.y, 0, 'main facade must face the dining south road')
    assert.equal(wrapper.children.length, 1, 'do not overlay the canteen on the old greybox')
    assert.ok(authored && instance, 'the detailed CANTEEN_ROOT must replace the temporary dining asset')
    assert.equal(instance.userData.storeys, 3)
    assert.equal(instance.userData.art_style, 'soft-campus-2026-10-09')
    assert.equal(wrapper.userData.provisional, false)
    assert.equal(root.getObjectByName('Greybox_central_canteen'), undefined, 'remove the old greybox from the live scene')
    const compareClone = (original: THREE.Object3D, clone: THREE.Object3D) => {
      assert.notEqual(clone, original, `${original.name}: use a separate scene instance`)
      assert.equal(clone.name, original.name)
      assert.deepEqual(clone.position.toArray(), original.position.toArray(), `${original.name}: keep authored local position`)
      assert.deepEqual(clone.quaternion.toArray(), original.quaternion.toArray(), `${original.name}: keep authored local rotation`)
      assert.deepEqual(clone.scale.toArray(), original.scale.toArray(), `${original.name}: keep authored local scale`)
      assert.equal(clone.children.length, original.children.length, `${original.name}: preserve every authored child`)
      assert.ok(!/^ENV_|^ENVIRONMENT$/.test(clone.name), 'do not import the isolated review environment into the map')
      if (original instanceof THREE.Mesh) {
        assert.ok(clone instanceof THREE.Mesh)
        assert.equal(clone.geometry, original.geometry, `${original.name}: share the finished asset geometry`)
        assert.deepEqual(Array.isArray(clone.material) ? clone.material : [clone.material], Array.isArray(original.material) ? original.material : [original.material], `${original.name}: keep finished asset materials`)
      }
      original.children.forEach((child, index) => compareClone(child, clone.children[index]))
    }
    compareClone(authored, instance)
    const sourceSize = new THREE.Box3().setFromObject(authored).getSize(new THREE.Vector3())
    const instanceBounds = new THREE.Box3().setFromObject(instance)
    assert.ok(instanceBounds.getSize(new THREE.Vector3()).distanceTo(sourceSize) < 1e-6, 'world size must match the unscaled authored building')
    assert.ok(Math.abs(instanceBounds.min.y) < 1e-6, 'finished building must sit on the common ground')
  })

  await t.test('canteen recessed entrance is reachable from the south road while solid wings block shortcuts', () => {
    const wrapper = buildings.get('DiningArea')!
    const marker = wrapper.getObjectByName('DiningArea_EntrancePoint')!
    const entrance = entranceMap.get('DiningArea_Entrance')!
    assert.ok(marker, 'use the authored entrance marker near the central escalator base')
    const authoredPoint = marker.getWorldPosition(new THREE.Vector3())
    assert.deepEqual(entrance.position, [-353, ROAD_HEIGHT, -273])
    assert.ok(Math.abs(authoredPoint.x - entrance.position[0]) < 1e-6 && Math.abs(authoredPoint.z - entrance.position[2]) < 1e-6)
    assert.equal(entrance.provisional, false, 'the finished canteen no longer has a provisional facade entrance')
    const approach = graph.edges.find(edge => [edge.from, edge.to].includes(entrance.nodeId))!
    assert.equal(approach.kind, 'WalkPath')
    const junction = nodes.get(approach.from === entrance.nodeId ? approach.to : approach.from)!
    assert.deepEqual(junction.position, [-353, -238], 'canteen entry must join the dining south road at a real junction')
    const roadPoint: Point3 = [junction.position[0], ROAD_HEIGHT, junction.position[1]]
    assert.ok(canMove(roadPoint, entrance.position, navigation, .55), 'the full player body must fit through the recessed forecourt')
    const ground = new GroundSampler(root)
    for (let z = roadPoint[2]; z >= entrance.position[2]; z -= 1) {
      assert.ok(isPositionSafe([-353, ROAD_HEIGHT, z], navigation, .55), `canteen approach blocked at Z=${z}`)
      const height = ground.heightAt(-353, z, ROAD_HEIGHT)
      assert.ok(height !== null && Math.abs(height - ROAD_HEIGHT) < .025, `canteen approach has no usable paved ground at Z=${z}`)
    }
    for (const [x, z] of [[-20, 0], [20, 0], [0, -20]]) {
      const solidPoint: Point3 = [wrapper.position.x + x, ROAD_HEIGHT, wrapper.position.z + z]
      assert.equal(isPositionSafe(solidPoint, navigation), false, `canteen solid wing at local ${x},${z} needs a collider`)
      assert.equal(canMove(entrance.position, solidPoint, navigation), false, 'navigation cannot shortcut into a solid wing')
    }
  })

  await t.test('library independently clones Jingye at its existing site and changes only the three facade glyphs', () => {
    const original = buildings.get('JingYeBuilding')!, library = buildings.get('Library')!
    const sourceAsset = jingye.getObjectByName('AC_Campus_Root')!
    const originalAsset = original.getObjectByName('AC_Campus_Root')!
    const libraryAsset = library.getObjectByName('AC_Campus_Root')!
    assert.ok(sourceAsset && originalAsset && libraryAsset, 'both buildings must contain the detailed Jingye asset')
    for (const id of ['JingYeBuilding', 'Library']) assert.equal(BUILDINGS.find(building => building.id === id)!.source, 'jingye-ac')
    assert.deepEqual(original.position.toArray(), [190, .025, -313], 'keep the original Jingye location')
    assert.deepEqual(library.position.toArray(), [359, .025, -426], 'keep the annotated library location')
    for (const wrapper of [original, library]) {
      assert.deepEqual(wrapper.scale.toArray(), [1, 1, 1], `${wrapper.name}: detailed dimensions must remain unchanged`)
      assert.equal(wrapper.rotation.y, -Math.PI / 2, `${wrapper.name}: the entrance facade must face west`)
      assert.equal(wrapper.children.length, 1, `${wrapper.name}: no duplicate or overlay building asset`)
    }
    const changedGlyphs: string[] = []
    const compareClone = (sourceObject: THREE.Object3D, originalObject: THREE.Object3D, libraryObject: THREE.Object3D) => {
      assert.notEqual(originalObject, sourceObject, `${sourceObject.name}: Jingye must be a separate scene instance`)
      assert.notEqual(libraryObject, sourceObject, `${sourceObject.name}: library must be a separate scene instance`)
      assert.notEqual(libraryObject, originalObject, `${sourceObject.name}: buildings must not share scene nodes`)
      const glyph = libraryGlyphs.find(([, sourceName]) => sourceName === sourceObject.name)
      assert.equal(originalObject.name, sourceObject.name, 'the original Jingye node names must remain intact')
      assert.equal(libraryObject.name, glyph?.[0] ?? sourceObject.name, `${sourceObject.name}: unexpected library hierarchy change`)
      for (const instance of [originalObject, libraryObject]) {
        assert.equal(instance.type, sourceObject.type, `${sourceObject.name}: node type changed`)
        assert.deepEqual(instance.position.toArray(), sourceObject.position.toArray(), `${sourceObject.name}: local position changed`)
        assert.deepEqual(instance.quaternion.toArray(), sourceObject.quaternion.toArray(), `${sourceObject.name}: local rotation changed`)
        assert.deepEqual(instance.scale.toArray(), sourceObject.scale.toArray(), `${sourceObject.name}: local scale changed`)
        assert.equal(instance.children.length, sourceObject.children.length, `${sourceObject.name}: children changed`)
      }
      if (sourceObject instanceof THREE.Mesh) {
        assert.ok(originalObject instanceof THREE.Mesh && libraryObject instanceof THREE.Mesh)
        assert.equal(originalObject.geometry, sourceObject.geometry, `${sourceObject.name}: original Jingye geometry changed`)
        for (const instance of [originalObject, libraryObject]) {
          const materials = Array.isArray(instance.material) ? instance.material : [instance.material]
          const sourceMaterials = Array.isArray(sourceObject.material) ? sourceObject.material : [sourceObject.material]
          assert.equal(materials.length, sourceMaterials.length)
          materials.forEach((material, i) => assert.equal(material, sourceMaterials[i], `${sourceObject.name}: authored material must stay shared`))
        }
        if (glyph) {
          changedGlyphs.push(libraryObject.name)
          assert.notEqual(libraryObject.geometry, sourceObject.geometry, `${glyph[0]}: replace the physical glyph, not only its label`)
          assert.notEqual(geometryDigest(libraryObject.geometry), geometryDigest(sourceObject.geometry), `${glyph[0]}: original glyph geometry must be replaced`)
          assert.equal(libraryObject.userData.signText, glyph[2])
          assert.equal(libraryObject.geometry.name, `Library_Name_${glyph[2]}`)
          assert.ok(libraryObject.geometry.getAttribute('position').count > 0 && libraryObject.geometry.index!.count > 0)
        } else assert.equal(libraryObject.geometry, sourceObject.geometry, `${sourceObject.name}: only the three facade glyphs may change geometry`)
      }
      sourceObject.children.forEach((child, i) => compareClone(child, originalObject.children[i], libraryObject.children[i]))
    }
    compareClone(sourceAsset, originalAsset, libraryAsset)
    assert.deepEqual(changedGlyphs.sort(), libraryGlyphs.map(([name]) => name).sort(), 'replace exactly the three facade letters')
    assert.equal(libraryAsset.userData.buildingName, '图书馆')
    for (const [libraryName, originalName] of libraryGlyphs) {
      assert.equal(libraryAsset.getObjectByName(originalName), undefined, 'library must not retain old Jingye glyphs')
      assert.equal(originalAsset.getObjectByName(libraryName), undefined, 'library lettering must not leak into Jingye')
    }
    const entrance = entranceMap.get('Library_Entrance')!
    assert.equal(entrance.provisional, false, 'the detailed library uses the authored entry position')
    assert.ok(Math.abs(entrance.position[0] - 348) < 1e-6 && Math.abs(entrance.position[2] + 413.555556) < 1e-6, 'library entrance must stay on the west facade landing')
    assert.ok(entrance.position[0] < library.position.x && isPositionSafe(entrance.position, navigation))
    const route = findRoadRoute(graph, 'SouthGate_Entrance', entrance.nodeId)
    assert.ok(route && route.points.length > 1, 'the replacement library must remain reachable from the south gate')
    for (let i = 1; i < route.points.length; i++) assert.ok(canMove(route.points[i - 1], route.points[i], navigation), 'library route must not cross the replacement building')
  })

  await t.test('anchors and district relationships follow the reference map', () => {
    const position = (id: string) => {
      const object = buildings.get(id)
      assert.ok(object, `missing building ${id}`)
      return object.getWorldPosition(new THREE.Vector3())
    }
    const library = position('Library'), jingyePosition = position('JingYeBuilding'), lequn = position('LeQunBuilding')
    assert.ok(library.x > position('RongYeBuilding').x && library.z < position('ZhenZhiBuilding').z, 'annotated library must occupy the northeast teaching block, east of Rongye and north of Zhenzhi')
    assert.ok(Math.abs(library.z - position('RongYeBuilding').z) < 10 && Math.abs(library.x - position('ZhenZhiBuilding').x) < 10, 'library must align with its annotated neighboring teaching blocks')
    assert.ok(!buildings.has('XiBaoBuilding'), 'the northeast library site must not retain a duplicate Xibao instance')
    assert.equal(BUILDINGS.filter(building => building.id === 'Library' || building.label === '图书馆').length, 1, 'remove the old southern library instance')
    assert.ok(jingyePosition.x > 130 && jingyePosition.z > library.z, 'Jingye must remain in the lake-east teaching district, south of the library row')
    assert.ok(lequn.z > jingyePosition.z && lequn.x > 130, 'Lequn must be south of Jingye, east of the lake')
    assert.ok(position('RongYeBuilding').z < jingyePosition.z, 'Rongye must be north of Jingye')
    assert.ok(position('ZhenZhiBuilding').x > jingyePosition.x, 'Zhenzhi must be east of Jingye')
    assert.ok(position('DormitoryArea').x < -250 && position('DiningArea').x < -250, 'dormitories and dining must remain west of the lake')
    assert.ok(position('SportsBuilding').z < Math.min(...navigation.water[0].points.map(point => point[1])), 'sports district must be north of the lake')
    const facing = new THREE.Vector3(0, 0, 1).applyQuaternion(buildings.get('JingYeBuilding')!.getWorldQuaternion(new THREE.Quaternion()))
    assert.ok(facing.x < -.99 && Math.abs(facing.z) < .01, 'Jingye main entrance must face west toward the lake')
    const north = nodes.get('Road_Node_NorthGate')!
    assert.ok(north && north.position[1] < position('SportsBuilding').z)
  })

  await t.test('annotated west and north districts use the corrected building and public-space locations', () => {
    const placement = (id: string) => {
      const building = BUILDINGS.find(item => item.id === id)
      assert.ok(building, `missing annotated building ${id}`)
      return building
    }
    const teaching = placement('TeachingG')
    assert.match(teaching.label, /教学楼.*G/)
    assert.ok(teaching.position[0] > 200 && teaching.position[1] < -530, 'G teaching area must remain in the north-east district')
    assert.ok(!buildings.has('DormitoryG'), 'the corrected G teaching area must not retain its former dormitory instance')
    const dormitory = placement('DormitoryBuilding2')
    assert.match(dormitory.label, /宿舍.*2/)
    assert.ok(dormitory.position[0] < -320 && dormitory.position[1] > -480 && dormitory.position[1] < -370, 'dormitory building 2 must occupy the former western culture square site')
    const culture = SQUARES.find(square => square.id === 'CultureSquare')
    assert.ok(culture, 'missing relocated culture square')
    const courier = placement('CourierCenter')
    assert.ok(culture.position[0] > dormitory.position[0] && culture.position[1] < dormitory.position[1], 'culture square must move northeast toward the sports district')
    assert.ok(SPORTS_COURTS.every(court => courier.position[0] < court.position[0] - court.size[0] / 2) && courier.position[1] < culture.position[1], 'courier center must sit west of the courts and north of culture square')
    const bendStart = nodes.get('Road_Node_CultureSouthEast')!.position, bendEnd = nodes.get('Road_Node_SportsApproachNorth')!.position
    assert.ok(bendEnd[0] > bendStart[0] && bendEnd[1] < bendStart[1], 'the road beside culture square must bend northeast')
    const sideOfBend = ([x, z]: readonly number[]) => (bendEnd[0] - bendStart[0]) * (z - bendStart[1]) - (bendEnd[1] - bendStart[1]) * (x - bendStart[0])
    assert.ok(sideOfBend(culture.position) < 0 && SPORTS_FIELDS.every(field => sideOfBend(field.position) > 0), 'culture square belongs northwest of the bend and both stadiums southeast')
    assert.ok(['SportsBuilding', 'AviationLab'].every(id => SPORTS_FIELDS.every(field => placement(id).position[0] > field.position[0])), 'gym and aviation lab belong east of the stadiums')
    const zhuyuan = placement('ZhuYuanHu')
    assert.ok(zhuyuan.position[0] < 194 && zhuyuan.position[0] > 120 && Math.abs(zhuyuan.position[1] + 83) < 5, 'Zhuyuanhu must shift slightly west within its existing southern block')
  })

  await t.test('new dining south road forms two real T junctions and serves the dormitory-to-dining route', () => {
    const west = nodes.get('Road_Node_DiningSouthWest'), east = nodes.get('Road_Node_DiningSouthEast')
    assert.ok(west && east, 'both ends of the added dining road need explicit junction nodes')
    assert.ok(west.position[0] < east.position[0] && Math.abs(west.position[1] + 238) < .01 && Math.abs(west.position[1] - east.position[1]) < .01, 'dining south road must be east-west between the west district road and lake-west road')
    for (const [junction, horizontalDirection] of [[west, 1], [east, -1]] as const) {
      const adjoining = graph.edges.filter(edge => edge.kind === 'MainRoad' && [edge.from, edge.to].includes(junction.id))
      const directions = adjoining.map(edge => {
        const neighbor = nodes.get(edge.from === junction.id ? edge.to : edge.from)!
        return [neighbor.position[0] - junction.position[0], neighbor.position[1] - junction.position[1]]
      })
      assert.ok(directions.some(([, dz]) => dz < -.01) && directions.some(([, dz]) => dz > .01), `${junction.id}: existing north-south road must be split and connected at the T junction`)
      assert.ok(directions.some(([dx, dz]) => Math.abs(dz) < .01 && dx * horizontalDirection > .01), `${junction.id}: missing horizontal dining road connection`)
    }
    const crossRoad = findRoadRoute(graph, west.id, east.id)
    assert.ok(crossRoad && crossRoad.edgeIds.every(id => edges.get(id)?.kind === 'MainRoad'), 'both T junctions need a continuous main road')
    assert.ok(crossRoad.points.every(point => Math.abs(point[2] - west.position[1]) < .01), 'the new road should not detour through buildings or another street')
    const route = findRoadRoute(graph, 'DormitoryArea_Entrance', 'DiningArea_Entrance')
    assert.ok(route && route.edgeIds.some(id => crossRoad.edgeIds.includes(id)), 'dormitory-to-dining route must use the added dining south road')
  })

  await t.test('basketball, volleyball and tennis courts are separate destinations without through-road shortcuts', () => {
    assert.equal(SPORTS_COURTS.length, 3)
    for (const label of ['篮球', '排球', '网球']) assert.ok(SPORTS_COURTS.some(court => court.label.includes(label)), `missing ${label} court`)
    const startId = entranceMap.get('SouthGate_Entrance')!.nodeId
    for (const id of [...SPORTS_COURTS.map(court => court.id), 'OutdoorSportsArea', 'CultureSquare', 'DormitoryBuilding2', 'TeachingG']) {
      const entrance = entranceMap.get(`${id}_Entrance`)
      assert.ok(entrance, `${id}: missing approach EntrancePoint`)
      const route = findRoadRoute(graph, startId, entrance.nodeId)
      assert.ok(route && route.points.length > 1, `${id}: entrance must be reachable from the south gate`)
    }
    const outdoorArea = SQUARES.find(square => square.id === 'OutdoorSportsArea')!
    assert.ok(SPORTS_COURTS.every((court, index) => court.position[0] === SPORTS_COURTS[0].position[0] && (!index || court.position[1] > SPORTS_COURTS[index - 1].position[1])), 'the three court groups must form a north-south column')
    for (const court of SPORTS_COURTS) {
      const footprint = navigation.colliders.find(collider => collider.name === `${court.id}_NoThroughRoad`)
      assert.ok(footprint, `${court.id}: court footprint must prevent road shortcuts`)
      const center: Point3 = [(footprint.min[0] + footprint.max[0]) / 2, ROAD_HEIGHT, (footprint.min[2] + footprint.max[2]) / 2]
      assert.ok(SPORTS_FIELDS.every(field => center[0] < field.position[0] && center[2] < field.position[1]), `${court.id}: court belongs northwest of the sports fields`)
      assert.ok(Math.abs(center[0] - outdoorArea.position[0]) + court.size[0] / 2 <= outdoorArea.size[0] / 2 && Math.abs(center[2] - outdoorArea.position[1]) + court.size[1] / 2 <= outdoorArea.size[1] / 2, `${court.id}: the outdoor sports patch must contain the court`)
      const entrance = entranceMap.get(`${court.id}_Entrance`)!
      assert.ok(Math.abs(entrance.position[0] - footprint.max[0] - 2) < 1e-6 && Math.abs(entrance.position[2] - center[2]) < 1e-6, `${court.id}: entrance must approach from its east edge`)
      assert.ok(!isPositionSafe(center, navigation), `${court.id}: a navigation shortcut must not cross the playing surface`)
      assert.ok(!canMove([footprint.min[0] - 1, ROAD_HEIGHT, center[2]], [footprint.max[0] + 1, ROAD_HEIGHT, center[2]], navigation), `${court.id}: crossing the court must be blocked`)
    }
    for (const id of [...SPORTS_COURTS.map(court => court.id), 'OutdoorSportsArea']) {
      const entrance = entranceMap.get(`${id}_Entrance`)!
      const approach = graph.edges.find(edge => [edge.from, edge.to].includes(entrance.nodeId))!
      const junction = approach.from === entrance.nodeId ? approach.to : approach.from
      assert.equal(nodes.get(junction)!.position[0], -160, `${id}: entrance must join the common east-side walk path`)
      assert.ok(graph.edges.some(edge => edge.id.startsWith('WalkPath_OutdoorSports_Spine_') && [edge.from, edge.to].includes(junction)), `${id}: approach must connect to the shared court spine`)
    }
  })

  await t.test('all nodes, crossings, whole road widths and protected green areas are valid', () => {
    const result = validateRoadGraph(graph, navigation, GREEN_AREAS)
    assert.deepEqual([...result.issues, ...result.roadWidthIssues], [], [...result.issues, ...result.roadWidthIssues].join('\n'))
    assert.equal(result.passed, true)
    assert.equal(result.fullWidthPassed, true)
    assert.equal(result.components.length, 1)
    assert.equal(result.components[0].length, graph.nodes.length)
    assert.equal(pavedJunctions.length, graph.nodes.length, 'every road node needs one paved junction')
    const protectedNavigation = { ...navigation, water: [...navigation.water, ...GREEN_AREAS] }
    for (const junction of pavedJunctions) {
      const positions = junction.geometry.getAttribute('position')
      const rim: THREE.Vector3[] = []
      const center = junction.getWorldPosition(new THREE.Vector3())
      for (let i = 0; i < positions.count; i++) {
        const p = new THREE.Vector3().fromBufferAttribute(positions, i).applyMatrix4(junction.matrixWorld)
        if (Math.abs(p.y - ROAD_HEIGHT) < .001 && Math.hypot(p.x - center.x, p.z - center.z) > .01 && !rim.some(q => q.distanceTo(p) < .0001)) rim.push(p)
      }
      rim.sort((a, b) => Math.atan2(a.z - center.z, a.x - center.x) - Math.atan2(b.z - center.z, b.x - center.x))
      assert.ok(rim.length >= 3, `${junction.name}: no usable junction surface`)
      for (let i = 0; i < rim.length; i++) assert.ok(canMove(rim[i].toArray() as Point3, rim[(i + 1) % rim.length].toArray() as Point3, protectedNavigation, 0), `${junction.name}: paved junction rim touches a building, lake or protected green area`)
    }
  })

  await t.test('building and sports footprints avoid the lake and one another', () => {
    const obstacles = navigation.colliders.filter(collider => BUILDINGS.some(building => collider.name === building.id || collider.name.startsWith(building.id + '_Body_')) || collider.name.endsWith('_NoThroughRoad'))
    const waterOnly = { ...navigation, colliders: [] }
    for (let i = 0; i < obstacles.length; i++) {
      const obstacle = obstacles[i]
      const corners: Point3[] = [
        [obstacle.min[0], ROAD_HEIGHT, obstacle.min[2]], [obstacle.max[0], ROAD_HEIGHT, obstacle.min[2]],
        [obstacle.max[0], ROAD_HEIGHT, obstacle.max[2]], [obstacle.min[0], ROAD_HEIGHT, obstacle.max[2]],
      ]
      for (let c = 0; c < corners.length; c++) assert.ok(canMove(corners[c], corners[(c + 1) % corners.length], waterOnly, 0), `${obstacle.name} footprint overlaps lake or campus boundary`)
      for (let j = i + 1; j < obstacles.length; j++) {
        const other = obstacles[j]
        const overlapX = Math.min(obstacle.max[0], other.max[0]) - Math.max(obstacle.min[0], other.min[0])
        const overlapZ = Math.min(obstacle.max[2], other.max[2]) - Math.max(obstacle.min[2], other.min[2])
        assert.ok(overlapX < .01 || overlapZ < .01, `${obstacle.name} overlaps ${other.name} by ${overlapX.toFixed(2)} × ${overlapZ.toFixed(2)} m`)
      }
    }
    for (const id of ['CultureSquare', 'OutdoorSportsArea']) {
      const square = root.getObjectByName(id)!
      const bounds = new THREE.Box3().setFromObject(square)
      for (const obstacle of obstacles.filter(item => !item.name.endsWith('_NoThroughRoad'))) {
        const overlapX = Math.min(bounds.max.x, obstacle.max[0]) - Math.max(bounds.min.x, obstacle.min[0])
        const overlapZ = Math.min(bounds.max.z, obstacle.max[2]) - Math.max(bounds.min.z, obstacle.min[2])
        assert.ok(overlapX < .01 || overlapZ < .01, `${id} overlaps building ${obstacle.name}`)
      }
    }
  })

  await t.test('every rendered road uses the graph endpoints and has continuous physical paving', () => {
    assert.deepEqual([...roads.keys()].sort(), [...edges.keys()].sort(), 'rendered roads and graph must contain exactly the same edges')
    assert.equal(navigation.roads.length, graph.edges.length, 'navigation roads must derive from the same graph')
    const navigationRoads = new Map(navigation.roads.map(road => [road.name, road]))
    const ray = new THREE.Raycaster()
    for (const edge of graph.edges) {
      const meshes = roads.get(edge.id)!
      for (const mesh of meshes) {
        for (const key of ['from', 'to', 'width', 'kind'] as const) assert.equal(mesh.userData[key], edge[key], `${edge.id}: mismatched ${key}`)
      }
      const a = nodes.get(edge.from)!.position, b = nodes.get(edge.to)!.position
      const navRoad = navigationRoads.get(edge.id)
      assert.ok(navRoad, `${edge.id}: absent from navigation.roads`)
      assert.equal(navRoad.width, edge.width)
      assert.deepEqual(navRoad.points, [a, b])
      const length = Math.hypot(b[0] - a[0], b[1] - a[1])
      for (const f of [.01, .25, .5, .75, .99]) for (const offset of [-.45, 0, .45]) {
        const x = a[0] + (b[0] - a[0]) * f - (b[1] - a[1]) / length * edge.width * offset
        const z = a[1] + (b[1] - a[1]) * f + (b[0] - a[0]) / length * edge.width * offset
        ray.set(new THREE.Vector3(x, ROAD_HEIGHT + 1, z), new THREE.Vector3(0, -1, 0))
        const hits = ray.intersectObjects(meshes, false)
        assert.ok(hits.length, `${edge.id}: no road paving at ${x.toFixed(3)}, ${z.toFixed(3)}`)
        assert.ok(Math.abs(hits[0].point.y - ROAD_HEIGHT) < .025, `${edge.id}: unexpected road surface height ${hits[0].point.y}`)
      }
    }
    const allRoadMeshes = [...[...roads.values()].flat(), ...pavedJunctions]
    for (const node of graph.nodes) {
      ray.set(new THREE.Vector3(node.position[0], ROAD_HEIGHT + 1, node.position[1]), new THREE.Vector3(0, -1, 0))
      assert.ok(ray.intersectObjects(allRoadMeshes, false).length, `junction ${node.id} has a paving gap`)
    }
  })

  await t.test('player spawns on the entrance road with a clear full-height path into campus', () => {
    const spawn = navigation.spawn
    const southMain = nodes.get('Road_Node_SouthMain')!.position
    assert.deepEqual(navigation.landmarks.find(place => place.name === '南大门')!.position, spawn)
    const ground = new GroundSampler(root)
    const destination: Point3 = [southMain[0], ROAD_HEIGHT, southMain[1]]
    assert.ok(canMove(spawn, destination, navigation))
    for (let z = spawn[2]; z >= southMain[1]; z -= 1) {
      const height = ground.heightAt(spawn[0], z, ROAD_HEIGHT)
      assert.ok(height !== null && Math.abs(height - ROAD_HEIGHT) < .01, `spawn approach loses the road at ${z}`)
      assert.ok(isPositionSafe([spawn[0], ROAD_HEIGHT, z], navigation))
    }
    const clearance = new THREE.Box3(
      new THREE.Vector3(spawn[0] - .55, ROAD_HEIGHT + .01, southMain[1]),
      new THREE.Vector3(spawn[0] + .55, ROAD_HEIGHT + 2, spawn[2] + .55),
    )
    root.getObjectByName('SouthGate')!.traverse(object => {
      if (object instanceof THREE.Mesh) assert.ok(!clearance.intersectsBox(new THREE.Box3().setFromObject(object)), `gate decoration blocks player: ${object.name}`)
    })
  })

  await t.test('building entrances are safe road endpoints rather than building centers', () => {
    for (const id of ['SouthGate_Entrance', 'Library_Entrance', 'JingYeBuilding_Entrance', 'LeQunBuilding_Entrance', 'SportsBuilding_Entrance', 'DormitoryArea_Entrance', 'DiningArea_Entrance']) assert.ok(entranceMap.has(id), `missing required EntrancePoint ${id}`)
    for (const entrance of entrances) {
      const node = nodes.get(entrance.nodeId)
      assert.ok(node, `${entrance.id}: no road graph node`)
      assert.deepEqual(node.position, [entrance.position[0], entrance.position[2]], `${entrance.id}: graph and entrance position differ`)
      assert.ok(isPositionSafe(entrance.position, navigation), `${entrance.id}: unsafe destination`)
      assert.ok(graph.edges.some(edge => edge.from === node.id || edge.to === node.id), `${entrance.id}: disconnected entrance`)
      const wrapper = buildings.get(entrance.buildingId)
      if (wrapper) {
        const body = wrapper.getWorldPosition(new THREE.Vector3())
        assert.ok(Math.hypot(entrance.position[0] - body.x, entrance.position[2] - body.z) > 1, `${entrance.id}: destination placed at building center`)
      }
    }
  })

  for (const [start, end] of routePairs) await t.test(`${start} → ${end} stays continuous, collision-free and on visible roads`, () => {
    const route = findRoadRoute(graph, entranceMap.get(start)!.nodeId, entranceMap.get(end)!.nodeId)
    assert.ok(route, `no route from ${start} to ${end}`)
    assert.equal(route.nodeIds[0], entranceMap.get(start)!.nodeId)
    assert.equal(route.nodeIds.at(-1), entranceMap.get(end)!.nodeId)
    assert.equal(route.points.length, route.edgeIds.length + 1)
    assert.ok(route.length > 0)
    let measuredLength = 0
    const ray = new THREE.Raycaster()
    const allRoadMeshes = [...[...roads.values()].flat(), ...pavedJunctions]
    for (let i = 1; i < route.points.length; i++) {
      const a = route.points[i - 1], b = route.points[i]
      const edge = edges.get(route.edgeIds[i - 1])!
      assert.ok(edge && [edge.from, edge.to].includes(route.nodeIds[i - 1]) && [edge.from, edge.to].includes(route.nodeIds[i]), 'route skips a graph edge')
      assert.ok(canMove(a, b, navigation), `${start} → ${end}: collision on ${edge.id}`)
      const length = Math.hypot(b[0] - a[0], b[2] - a[2])
      measuredLength += length
      const samples = Math.max(1, Math.ceil(length / 2))
      for (let sample = 0; sample <= samples; sample++) {
        const f = sample / samples
        const point: Point3 = [a[0] + (b[0] - a[0]) * f, ROAD_HEIGHT, a[2] + (b[2] - a[2]) * f]
        assert.ok(isPositionSafe(point, navigation), `${start} → ${end}: unsafe sample ${point}`)
        ray.set(new THREE.Vector3(point[0], ROAD_HEIGHT + 1, point[2]), new THREE.Vector3(0, -1, 0))
        assert.ok(ray.intersectObjects(allRoadMeshes, false).length, `${start} → ${end}: road gap at ${point}`)
      }
    }
    assert.ok(Math.abs(measuredLength - route.length) < 1e-6)
    console.log(`MACRO_ROUTE_OK ${start} -> ${end}: ${route.length.toFixed(1)} m; ${route.edgeIds.length} connected edges`)
  })
})
