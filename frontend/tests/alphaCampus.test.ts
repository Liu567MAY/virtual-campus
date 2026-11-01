import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import test from 'node:test'
import * as THREE from 'three'
import { parseCampusGlb, validateCampusModel } from '../src/three/models/loadIntegratedCampus.ts'
import { disposeCampusModel } from '../src/three/models/loadCampusModel.ts'
import { GroundSampler } from '../src/three/player/ground.ts'
import { canMove, isPositionSafe, validateNavigation } from '../src/three/player/navigation.ts'

test('real assembled GLB parses at metre scale and every landmark has safe visible ground', async () => {
  const data = await readFile(resolve('public/models/campus/Campus_Alpha_Integrated.glb'))
  assert.equal(data.subarray(0, 4).toString('ascii'), 'glTF')
  assert.equal(data.readUInt32LE(4), 2)
  assert.equal(data.readUInt32LE(8), data.length)
  const buffer = data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength) as ArrayBuffer
  const { root, report } = await parseCampusGlb(buffer)
  try {
    assert.ok(report.meshCount > 100, `${report.meshCount} meshes`)
    assert.ok(report.size.x > 1000 && report.size.x < 1300)
    assert.ok(report.size.z > 800 && report.size.z < 1000)
    assert.ok(report.size.y > 10 && report.size.y < 100)
    assert.deepEqual(root.up.toArray(), [0, 1, 0])
    assert.ok(report.meshNames.some(name => name.startsWith('terrain')))
    const structureNames = ['jingye_building','library','teaching_building_01','teaching_building_02']
    const gltf = JSON.parse(data.subarray(20,20+data.readUInt32LE(12)).toString('utf8'))
    const sharedBuildings = structureNames.map(name => gltf.nodes.find((n: { name: string }) => n.name === 'Building_'+name))
    assert.ok(sharedBuildings.every(n => n && n.mesh === sharedBuildings[0].mesh), 'the four buildings must share exactly the same exported structure and materials')
    for (const name of structureNames) {
      const building = root.getObjectByName('Building_'+name)!
      assert.ok(building)
      const size = new THREE.Box3().setFromObject(building).getSize(new THREE.Vector3())
      assert.ok(Math.abs(size.y-20)<.01, `${name}: expected the common 20m height`)
    }
    const nav = validateNavigation(JSON.parse(await readFile(resolve('public/models/campus/campus_navigation.json'), 'utf8')))
    const ground = new GroundSampler(root)
    for (const { name, position } of [{ name: 'spawn', position: nav.spawn }, ...nav.landmarks]) {
      const height = ground.heightAt(position[0], position[2], position[1])
      assert.notEqual(height, null, `${name}: no visible ground`)
      assert.equal(isPositionSafe([position[0], height!, position[2]], nav), true, `${name}: unsafe destination`)
    }
    const route: [number, number, number][] = [nav.spawn, [-70, 0, -130], [-85, 0, -165], [40, 0, -150]]
    for (let i = 1; i < route.length; i++) {
      assert.equal(canMove(route[i - 1], route[i], nav), true, `south gate route segment ${i}`)
    }
    console.log(`ALPHA_GLB_OK: ${report.meshCount} meshes, ${report.size.toArray().map(v => v.toFixed(2)).join(' × ')} m`)
  } finally {
    disposeCampusModel(root)
  }
})

test('library approach connects its landing to the lake path with continuous wide paving and no building crossing', async () => {
  const nav = validateNavigation(JSON.parse(await readFile(resolve('public/models/campus/campus_navigation.json'), 'utf8')))
  const data = await readFile(resolve('public/models/campus/Campus_Alpha_Integrated.glb'))
  const { root } = await parseCampusGlb(data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength) as ArrayBuffer)
  try {
    const paths = nav.roads.filter(r => r.name.startsWith('path_library_forecourt'))
    const landing = nav.landmarks.find(p => p.name === '图书馆')!.position
    const seen = new Set([JSON.stringify([landing[0], landing[2]])])
    for (let pass = 0; pass < paths.length; pass++) {
      for (const path of paths) {
        if (path.points.some(p => seen.has(JSON.stringify(p)))) {
          path.points.forEach(p => seen.add(JSON.stringify(p)))
        }
      }
    }
    assert.ok(seen.has(JSON.stringify([145, -235])), 'landing must connect to the original lake path node')
    const paving: THREE.Object3D[] = []
    root.traverse(o => { if (o instanceof THREE.Mesh && o.name.startsWith('path_library_forecourt')) paving.push(o) })
    assert.ok(paving.length > 0)
    const ray = new THREE.Raycaster()
    const ground = new GroundSampler(root)
    for (const path of paths) {
      const [a, b] = path.points
      const length = Math.hypot(b[0] - a[0], b[1] - a[1])
      const steps = Math.ceil(length / .25)
      let previous: [number, number, number] | undefined
      for (let i = 0; i <= steps; i++) {
        const x = a[0] + (b[0] - a[0]) * i / steps
        const z = a[1] + (b[1] - a[1]) * i / steps
        for (const offset of [-1.25, 0, 1.25]) {
          const px = x - (b[1] - a[1]) / length * offset
          const pz = z + (b[0] - a[0]) / length * offset
          ray.set(new THREE.Vector3(px, 1, pz), new THREE.Vector3(0, -1, 0))
          const hits = ray.intersectObjects(paving, false)
          assert.ok(hits.length > 0, `missing paving at ${px}, ${pz}`)
          assert.ok(isPositionSafe([px, hits[0].point.y, pz], nav), `blocked path edge at ${px}, ${pz}`)
        }
        const y = ground.heightAt(x, z, .11)
        assert.notEqual(y, null)
        const position: [number, number, number] = [x, y!, z]
        if (previous) {
          assert.ok(Math.abs(y! - previous[1]) < .15, 'road junction must remain nearly level')
          assert.ok(canMove(previous, position, nav), `blocked segment at ${x}, ${z}`)
        }
        previous = position
      }
    }
  } finally { disposeCampusModel(root) }
})

test('library-to-lake garden route stays grounded and clear, including the detour around the existing tree', async () => {
  const nav = validateNavigation(JSON.parse(await readFile(resolve('public/models/campus/campus_navigation.json'), 'utf8')))
  const data = await readFile(resolve('public/models/campus/Campus_Alpha_Integrated.glb'))
  const { root } = await parseCampusGlb(data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength) as ArrayBuffer)
  try {
    const garden = nav.landmarks.find(p => p.name === '湖畔花园')
    assert.ok(garden, 'the garden needs an accessible preview destination')
    assert.ok(root.getObjectByName('lg_library_title'), 'library identity must be exported')
    const ground = new GroundSampler(root)
    const route = [[249.384,-152],[249.384,-160],[220,-160],[220,-199],[145,-235],
      [115,-225],[115,-320],[99,-320],[94,-325],[garden.position[0],garden.position[2]]]
    let samples = 0
    for (let s = 1; s < route.length; s++) {
      const a = route[s-1], b = route[s]
      const length = Math.hypot(b[0]-a[0],b[1]-a[1])
      let last: [number,number,number] | undefined
      for (let i = 0; i <= Math.ceil(length/.2); i++) {
        const t = i/Math.ceil(length/.2), x = a[0]+(b[0]-a[0])*t, z = a[1]+(b[1]-a[1])*t
        const y = ground.heightAt(x,z,.11)
        assert.notEqual(y,null, `no visible ground at ${x},${z}`)
        const p: [number,number,number] = [x,y!,z]
        assert.ok(isPositionSafe(p,nav), `garden route blocked at ${x},${z}`)
        if (last) {
          assert.ok(canMove(last,p,nav), `garden route segment blocked at ${x},${z}`)
          assert.ok(Math.abs(p[1]-last[1]) < .2,'garden route has an abrupt step')
        }
        last=p; samples++
      }
    }
    const tree = nav.colliders.find(c=>c.name==='garden_tree_188')!
    assert.ok(tree,'the existing tree must remain')
    assert.equal(isPositionSafe([(tree.min[0]+tree.max[0])/2,0,(tree.min[2]+tree.max[2])/2],nav),false)
    const edge = nav.colliders.find(c=>c.name==='lg_lake_edge_-325')!
    assert.ok(edge)
    assert.equal(isPositionSafe([(edge.min[0]+edge.max[0])/2,.11,-325],nav),false)
    for (const name of ['lg_lake_bench_north','lg_lake_bench_south']) {
      const bench = root.getObjectByName(name)!
      assert.ok(bench)
      const back: number[] = [], seat: number[] = []
      bench.traverse(o => {
        if (!(o instanceof THREE.Mesh)) return
        const positions = o.geometry.getAttribute('position')
        for (let i=0;i<positions.count;i++) {
          const p = new THREE.Vector3().fromBufferAttribute(positions,i).applyMatrix4(o.matrixWorld)
          if (p.y>.91) back.push(p.x)
          if (p.y>.435 && p.y<.61) seat.push(p.x)
        }
      })
      assert.ok(back.length && seat.length)
      assert.ok(back.reduce((a,b)=>a+b)/back.length > seat.reduce((a,b)=>a+b)/seat.length,
        'bench back must be east of its seat so visitors face the lake to the west')
    }
    console.log(`LIBRARY_GARDEN_ROUTE_OK: ${samples} ground and clearance samples`)
  } finally { disposeCampusModel(root) }
})

test('generic validation accepts named campus meshes without the retired test-scene contract', () => {
  const root = new THREE.Group()
  const building = new THREE.Mesh(new THREE.BoxGeometry(25, 8, 18), new THREE.MeshStandardMaterial())
  building.name = 'Building_library'
  root.add(building)
  assert.equal(validateCampusModel(root).meshCount, 1)
  disposeCampusModel(root)
})

test('empty or non-finite scenes are rejected before roaming', () => {
  assert.throws(() => validateCampusModel(new THREE.Group()), /有效|空/)
  const root = new THREE.Group()
  root.add(new THREE.Mesh(new THREE.BoxGeometry()))
  root.position.x = Infinity
  assert.throws(() => validateCampusModel(root), /有限|有效/)
  disposeCampusModel(root)
})

test('browser Alpha GLB and navigation exactly match assembled source artifacts', async () => {
  for (const name of ['Campus_Alpha_Integrated.glb', 'campus_navigation.json']) {
    const [source, browser] = await Promise.all([
      readFile(resolve('../virtual-campus-source/exports', name)),
      readFile(resolve('public/models/campus', name)),
    ])
    assert.deepEqual(browser, source)
  }
})
