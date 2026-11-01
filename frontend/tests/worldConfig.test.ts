import assert from 'node:assert/strict'
import test from 'node:test'
import { worldConfig } from '../src/three/scene/worldConfig.ts'

test('runtime loads assembled campus and navigation, with campus-scale viewing range', () => {
  assert.equal(worldConfig.modelUrl, '/models/campus/Campus_Alpha_Integrated.glb')
  assert.equal(worldConfig.navigationUrl, '/models/campus/campus_navigation.json')
  assert.ok(worldConfig.cameraFar >= 3000)
})
