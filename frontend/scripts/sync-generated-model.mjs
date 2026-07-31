import assert from 'node:assert/strict'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const frontendDirectory = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const sourcePath = resolve(
  frontendDirectory,
  '../virtual-campus-source/exports/test_scene.glb',
)
const targetPath = resolve(frontendDirectory, 'public/models/test_scene.glb')

function validateGlb(data, path) {
  assert.ok(data.length > 0, `GLB 文件为空：${path}`)
  assert.ok(data.length >= 12, `GLB 文件头不完整：${path}`)
  assert.equal(data.subarray(0, 4).toString('ascii'), 'glTF', `GLB magic 无效：${path}`)
  assert.equal(data.readUInt32LE(4), 2, `GLB 容器版本必须为 2：${path}`)
  assert.equal(
    data.readUInt32LE(8),
    data.length,
    `GLB 声明长度与实际长度不一致：${path}`,
  )
}

let source
try {
  source = await readFile(sourcePath)
} catch (error) {
  if (error?.code === 'ENOENT') {
    throw new Error(
      `未找到源 GLB：${sourcePath}。请先通过 Blender 生成场景并导出 GLB。`,
    )
  }
  throw error
}

validateGlb(source, sourcePath)
await mkdir(dirname(targetPath), { recursive: true })
await writeFile(targetPath, source)

const target = await readFile(targetPath)
assert.deepEqual(target, source, '同步后的浏览器 GLB 与源文件字节不一致')

console.log('MODEL_SYNC_OK')
console.log(`源文件：${sourcePath}`)
console.log(`浏览器文件：${targetPath}`)
