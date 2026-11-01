import * as THREE from 'three'
import lettering from './libraryNameGeometry.json' with { type: 'json' }

// Blender-generated glyphs use the original sign's local coordinates. Only the
// library clone receives new geometry; all other meshes and materials stay shared.
const glyphGeometries = lettering.glyphs.map(glyph => {
  const geometry = new THREE.BufferGeometry()
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(glyph.positions, 3))
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(glyph.normals, 3))
  geometry.setIndex(glyph.indices)
  geometry.name = `Library_Name_${glyph.text}`
  geometry.computeBoundingBox()
  geometry.computeBoundingSphere()
  return geometry
})

export function applyLibraryName(asset: THREE.Object3D): void {
  lettering.glyphs.forEach((glyph, index) => {
    const mesh = asset.getObjectByName(glyph.targetNode)
    if (!(mesh instanceof THREE.Mesh)) throw new Error(`图书馆缺少原楼名字样：${glyph.targetNode}`)
    mesh.geometry = glyphGeometries[index]
    mesh.name = `Details_LibraryName_${index}`
    mesh.userData = { ...mesh.userData, signText: glyph.text, role: 'building-name' }
  })
  asset.userData.buildingName = lettering.text
}
