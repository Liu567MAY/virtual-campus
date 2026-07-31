import assert from 'node:assert/strict'
import { readFile, stat } from 'node:fs/promises'
import { resolve } from 'node:path'
import test from 'node:test'

import * as THREE from 'three'

import {
  loadTestCampusModel,
  parseTestCampusGlb,
  validateTestCampusModel,
} from '../src/three/models/loadCampusModel.ts'
import type { CampusModelResult } from '../src/three/models/loadCampusModel.ts'

const sourcePath = resolve('../virtual-campus-source/exports/test_scene.glb')
const browserPath = resolve('public/models/test_scene.glb')
const expectedMeshNames = [
  'geo_campus_base',
  'geo_campus_base_grass',
  'geo_campus_base_water',
  'geo_teaching_building_body',
  'geo_west_to_library',
  'roof_teaching_building',
]

function asArrayBuffer(buffer: Buffer): ArrayBuffer {
  return buffer.buffer.slice(
    buffer.byteOffset,
    buffer.byteOffset + buffer.byteLength,
  ) as ArrayBuffer
}

function assertGlbHeader(data: Buffer): void {
  assert.ok(data.length > 0, 'GLB 源文件必须非空')
  assert.equal(data.subarray(0, 4).toString('ascii'), 'glTF')
  assert.equal(data.readUInt32LE(4), 2)
  assert.equal(data.readUInt32LE(8), data.length)
}

function assertApprox(actual: number, expected: number): void {
  assert.ok(
    Math.abs(actual - expected) <= 0.05,
    `期望 ${expected}±0.05，实际为 ${actual}`,
  )
}

function invalidateCampusMeshNames(source: Buffer): Buffer {
  const invalid = Buffer.from(source)
  const expected = Buffer.from('geo_campus_base')
  const replacement = Buffer.from('bad_campus_mesh')
  let offset = 0
  let replacementCount = 0

  assert.equal(replacement.length, expected.length)
  while ((offset = invalid.indexOf(expected, offset)) !== -1) {
    replacement.copy(invalid, offset)
    offset += replacement.length
    replacementCount += 1
  }
  assert.ok(replacementCount > 0)
  return invalid
}

function installNodeProgressEvent(): void {
  if (typeof globalThis.ProgressEvent !== 'undefined') {
    return
  }

  class NodeProgressEvent extends Event {
    readonly lengthComputable: boolean
    readonly loaded: number
    readonly total: number

    constructor(type: string, init: ProgressEventInit = {}) {
      super(type)
      this.lengthComputable = init.lengthComputable ?? false
      this.loaded = init.loaded ?? 0
      this.total = init.total ?? 0
    }
  }

  Object.defineProperty(globalThis, 'ProgressEvent', {
    configurable: true,
    value: NodeProgressEvent,
  })
}

async function assertResourcesDisposedAfterValidationFailure(
  loadInvalidModel: () => Promise<CampusModelResult>,
): Promise<void> {
  const originalGeometryDispose = THREE.BufferGeometry.prototype.dispose
  const originalMaterialDispose = THREE.Material.prototype.dispose
  let geometryDisposeCount = 0
  let materialDisposeCount = 0

  THREE.BufferGeometry.prototype.dispose = function disposeGeometry() {
    geometryDisposeCount += 1
    originalGeometryDispose.call(this)
  }
  THREE.Material.prototype.dispose = function disposeMaterial() {
    materialDisposeCount += 1
    originalMaterialDispose.call(this)
  }

  try {
    await assert.rejects(loadInvalidModel, /网格名称不符合预期/)
    assert.equal(geometryDisposeCount, 6)
    assert.equal(materialDisposeCount, 5)
  } finally {
    THREE.BufferGeometry.prototype.dispose = originalGeometryDispose
    THREE.Material.prototype.dispose = originalMaterialDispose
  }
}

test('源 GLB 完整且可由实际 GLTFLoader 解析并通过校园模型验收', async () => {
  const sourceStat = await stat(sourcePath)
  assert.ok(sourceStat.isFile())
  assert.ok(sourceStat.size > 0)

  const source = await readFile(sourcePath)
  assertGlbHeader(source)

  const { root, report: parsedReport } = await parseTestCampusGlb(
    asArrayBuffer(source),
  )
  const report = validateTestCampusModel(root)

  assert.equal(parsedReport.nodeCount, report.nodeCount)
  assert.equal(report.nodeCount, 6)
  assert.equal(report.meshCount, 6)
  assert.deepEqual(report.meshNames.toSorted(), expectedMeshNames.toSorted())
  assert.equal(report.materialSlotCount, 6)
  assert.equal(report.materialCount, 5)
  assert.deepEqual(root.up.toArray(), [0, 1, 0])

  assert.equal(report.bounds.isEmpty(), false)
  for (const value of [...report.bounds.min, ...report.bounds.max]) {
    assert.ok(Number.isFinite(value))
  }
  assertApprox(report.size.x, 120)
  assertApprox(report.size.y, 25.8)
  assertApprox(report.size.z, 100)

  const campusBase = root.getObjectByName('geo_campus_base')
  const roof = root.getObjectByName('roof_teaching_building')
  assert.ok(campusBase)
  assert.ok(roof)
  const baseBounds = new THREE.Box3().setFromObject(campusBase)
  const roofBounds = new THREE.Box3().setFromObject(roof)
  assert.ok(Math.abs(baseBounds.max.y) <= 0.05)
  assert.ok(roofBounds.min.y > baseBounds.max.y)
})

test('parse 语义校验失败时释放已创建的几何体和材质', async () => {
  const invalid = invalidateCampusMeshNames(await readFile(sourcePath))

  await assertResourcesDisposedAfterValidationFailure(() =>
    parseTestCampusGlb(asArrayBuffer(invalid)),
  )
})

test('load 语义校验失败时释放已创建的几何体和材质', async () => {
  const invalid = invalidateCampusMeshNames(await readFile(sourcePath))
  const dataUrl = `data:model/gltf-binary;base64,${invalid.toString('base64')}`
  installNodeProgressEvent()

  await assertResourcesDisposedAfterValidationFailure(() =>
    loadTestCampusModel(dataUrl),
  )
})

test('同步后的浏览器 GLB 与源文件逐字节一致', async () => {
  const [source, browser] = await Promise.all([
    readFile(sourcePath),
    readFile(browserPath),
  ])
  assertGlbHeader(browser)
  assert.deepEqual(browser, source)
})
