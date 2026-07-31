import assert from 'node:assert/strict'
import { readFile, stat } from 'node:fs/promises'
import { resolve } from 'node:path'
import test from 'node:test'

import * as THREE from 'three'

import {
  parseTestCampusGlb,
  validateTestCampusModel,
} from '../src/three/models/loadCampusModel.ts'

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

test('同步后的浏览器 GLB 与源文件逐字节一致', async () => {
  const [source, browser] = await Promise.all([
    readFile(sourcePath),
    readFile(browserPath),
  ])
  assertGlbHeader(browser)
  assert.deepEqual(browser, source)
})
