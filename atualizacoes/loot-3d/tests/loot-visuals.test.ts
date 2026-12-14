import { describe, expect, it } from 'vitest'
import * as THREE from 'three'
import { LootField } from '../src/game/loot'
import { createLootModelGeometry, LOOT_VISUAL_TYPES } from '../src/game/loot-visuals'

describe('procedural loot models', () => {
  it('provides a colored, non-empty silhouette for every pickup type', () => {
    for (const type of LOOT_VISUAL_TYPES) {
      const geometry = createLootModelGeometry(type)
      geometry.computeBoundingBox()
      const bounds = geometry.boundingBox!
      expect(geometry.getAttribute('position').count, type).toBeGreaterThan(0)
      expect(geometry.getAttribute('color'), type).toBeDefined()
      expect(bounds.getSize(new THREE.Vector3()).length(), type).toBeGreaterThan(0)
      geometry.dispose()
    }
  })

  it('gives weapons a recognizable long profile and armor a compact wearable profile', () => {
    const rifle = createLootModelGeometry('rifle')
    const helmet = createLootModelGeometry('helmet')
    rifle.computeBoundingBox()
    helmet.computeBoundingBox()
    const rifleSize = rifle.boundingBox!.getSize(new THREE.Vector3())
    const helmetSize = helmet.boundingBox!.getSize(new THREE.Vector3())

    expect(rifleSize.z).toBeGreaterThan(rifleSize.x * 3)
    expect(helmetSize.x).toBeLessThan(0.8)
    expect(rifle.getAttribute('position').count).not.toBe(helmet.getAttribute('position').count)
    rifle.dispose()
    helmet.dispose()
  })

  it('renders each item as its own instanced model rather than a colored crate', () => {
    const field = new LootField(() => 0.5, () => 0)
    field.spawn('rifle', 1, 0, 2)
    field.spawn('glider', 3, 0, 4)
    field.update(1 / 60, 0)

    expect(field.group.getObjectByName('loot-rifle')).toMatchObject({ count: 1 })
    expect(field.group.getObjectByName('loot-glider')).toMatchObject({ count: 1 })
    expect(field.group.getObjectByName('loot-medkit')).toMatchObject({ count: 0 })
    expect((field.group.getObjectByName('loot-rifle') as THREE.InstancedMesh)?.isInstancedMesh).toBe(true)
    expect(field.group.children).toHaveLength(LOOT_VISUAL_TYPES.length + 1)
  })
})
