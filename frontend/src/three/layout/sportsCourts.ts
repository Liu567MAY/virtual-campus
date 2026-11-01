import * as THREE from 'three'
import type { Point2 } from '../player/navigation.ts'

export interface SportsCourtPlacement {
  id: string
  label: string
  kind: 'basketball' | 'volleyball' | 'tennis'
  position: Point2
  size: Point2
}

// These modest footprints represent the annotated sports area; they are not a
// surveyed site plan. Each court keeps a clear margin around its playing lines.
export const SPORTS_COURTS: SportsCourtPlacement[] = [
  { id: 'BasketballCourt', label: '篮球场', kind: 'basketball', position: [-195, -682], size: [32, 22] },
  { id: 'VolleyballCourt', label: '排球场', kind: 'volleyball', position: [-195, -654], size: [26, 18] },
  { id: 'TennisCourt', label: '网球场', kind: 'tennis', position: [-195, -627], size: [32, 18] },
]

/** Reuse the campus materials without modifying the source GLB materials. */
export function createSportsCourt(
  court: SportsCourtPlacement,
  materials: { surface: THREE.Material; marking: THREE.Material },
): THREE.Group {
  const root = new THREE.Group()
  root.name = `SportsCourt_${court.id}`
  root.position.set(court.position[0], 0, court.position[1])
  root.userData = { courtId: court.id, label: court.label, region: 'north', kind: court.kind }

  const surface = new THREE.Mesh(new THREE.BoxGeometry(court.size[0], 0.08, court.size[1]), materials.surface)
  surface.name = `${court.id}_Surface`
  surface.position.y = 0.065
  surface.receiveShadow = true
  root.add(surface)

  const markings = new THREE.Group()
  markings.name = `${court.id}_Markings`
  root.add(markings)
  const line = (name: string, a: Point2, b: Point2) => {
    const dx = b[0] - a[0], dz = b[1] - a[1]
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.012, Math.hypot(dx, dz)), materials.marking)
    mesh.name = `${court.id}_${name}`
    mesh.position.set((a[0] + b[0]) / 2, 0.116, (a[1] + b[1]) / 2)
    mesh.rotation.y = Math.atan2(dx, dz)
    markings.add(mesh)
  }
  const rectangle = (name: string, minX: number, maxX: number, minZ: number, maxZ: number) => {
    line(`${name}_North`, [minX, minZ], [maxX, minZ])
    line(`${name}_South`, [minX, maxZ], [maxX, maxZ])
    line(`${name}_West`, [minX, minZ], [minX, maxZ])
    line(`${name}_East`, [maxX, minZ], [maxX, maxZ])
  }
  const circle = (name: string, x: number, z: number, radius: number) => {
    const geometry = new THREE.RingGeometry(radius - 0.06, radius + 0.06, 40)
    geometry.rotateX(-Math.PI / 2)
    const mesh = new THREE.Mesh(geometry, materials.marking)
    mesh.name = `${court.id}_${name}`
    mesh.position.set(x, 0.124, z)
    markings.add(mesh)
  }

  if (court.kind === 'basketball') {
    rectangle('Boundary', -14, 14, -7.5, 7.5)
    line('CentreLine', [0, -7.5], [0, 7.5])
    circle('CentreCircle', 0, 0, 1.8)
    for (const side of [-1, 1]) {
      const end = side * 14, freeThrow = side * 8.2
      line(`Key_${side}_North`, [end, -2.45], [freeThrow, -2.45])
      line(`Key_${side}_South`, [end, 2.45], [freeThrow, 2.45])
      line(`FreeThrow_${side}`, [freeThrow, -2.45], [freeThrow, 2.45])
      circle(`FreeThrowCircle_${side}`, freeThrow, 0, 1.8)
    }
  } else if (court.kind === 'volleyball') {
    rectangle('Boundary', -9, 9, -4.5, 4.5)
    line('CentreLine', [0, -4.5], [0, 4.5])
    line('AttackLine_West', [-3, -4.5], [-3, 4.5])
    line('AttackLine_East', [3, -4.5], [3, 4.5])
  } else {
    rectangle('DoublesBoundary', -11.85, 11.85, -5.45, 5.45)
    line('Singles_North', [-11.85, -4.1], [11.85, -4.1])
    line('Singles_South', [-11.85, 4.1], [11.85, 4.1])
    line('NetLine', [0, -5.45], [0, 5.45])
    line('Service_West', [-6.4, -4.1], [-6.4, 4.1])
    line('Service_East', [6.4, -4.1], [6.4, 4.1])
    line('Service_Centre', [-6.4, 0], [6.4, 0])
  }

  return root
}
