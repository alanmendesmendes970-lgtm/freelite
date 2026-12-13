import { describe, expect, it } from 'vitest'
import * as THREE from 'three'
import { Island } from '../src/game/island'

function findTerrain(island: Island): THREE.Mesh {
  let terrain: THREE.Mesh | undefined
  island.root.traverse(object => {
    if (object instanceof THREE.Mesh && object.geometry.getAttribute('color')?.count === 201 * 201) {
      terrain = object
    }
  })
  if (!terrain) throw new Error('Terrain vertex-color mesh was not found')
  return terrain
}

function nearestColor(mesh: THREE.Mesh, x: number, z: number): THREE.Color {
  const positions = mesh.geometry.getAttribute('position')
  const colors = mesh.geometry.getAttribute('color')
  let nearest = 0
  let bestDistance = Infinity
  for (let i = 0; i < positions.count; i += 1) {
    const distance = (positions.getX(i) - x) ** 2 + (positions.getZ(i) - z) ** 2
    if (distance < bestDistance) {
      nearest = i
      bestDistance = distance
    }
  }
  return new THREE.Color(colors.getX(nearest), colors.getY(nearest), colors.getZ(nearest))
}

describe('original island map', () => {
  it('gives Monte Cinza a distinct exposed-stone terrain tint', () => {
    const island = new Island('low', 256)
    const terrain = findTerrain(island)
    const summit = nearestColor(terrain, -30, -60)
    const surroundingGrass = nearestColor(terrain, 100, 160)

    const colorDistance = Math.hypot(
      summit.r - surroundingGrass.r,
      summit.g - surroundingGrass.g,
      summit.b - surroundingGrass.b,
    )
    expect(colorDistance).toBeGreaterThan(0.08)
  })
})
