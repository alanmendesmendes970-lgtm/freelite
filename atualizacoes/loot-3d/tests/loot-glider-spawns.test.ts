import { describe, expect, it } from 'vitest'
import { LootField } from '../src/game/loot'
import type { LootSpot } from '../src/game/island'

function makeField() {
  return new LootField(() => 0.5, () => 2)
}

function poiSpots(): LootSpot[] {
  return ['cidade', 'fazenda', 'base', 'praia', 'vila', 'montanha'].flatMap((poi, p) =>
    Array.from({ length: 4 }, (_, i) => ({ x: p * 50 + i, y: 2, z: 10 + i, poi })),
  )
}

describe('glider loot spawns', () => {
  it('guarantees one predictable glider at an active loot spot in each named POI', () => {
    const field = makeField()
    const lootSpots = poiSpots()

    field.reset(lootSpots, 'high')

    const gliders = field.items.filter(item => item.type === 'glider')
    expect(gliders).toHaveLength(6)
    for (const poi of ['cidade', 'fazenda', 'base', 'praia', 'vila', 'montanha']) {
      const expected = lootSpots.find(spot => spot.poi === poi)!
      const inPoi = gliders.filter(item => item.x === expected.x && item.y === expected.y && item.z === expected.z)
      expect(inPoi).toHaveLength(1)
    }
    expect(field.items.filter(item => item.type === 'glider')).toHaveLength(6)
    expect(field.items.filter(item => item.type === 'ice_wall')).toHaveLength(1)
  })

  it('lets the player collect the glider even when ordinary loot shares its spot', () => {
    const field = makeField()
    const spots = poiSpots()
    field.reset(spots, 'high')
    for (const spot of spots.filter((_, index) => index % 4 === 0)) {
      expect(field.nearest(spot.x, spot.y, spot.z, 2)?.type).toBe('glider')
    }
  })

  it('uses a sampled active spot at low quality and never the unsignposted roadside field', () => {
    const field = makeField()
    const lootSpots = poiSpots().map((spot, i) => ({ ...spot, poi: i % 2 ? 'campo' : spot.poi }))
    field.reset(lootSpots, 'low')
    const gliders = field.items.filter(item => item.type === 'glider')
    expect(gliders).toHaveLength(6)
    for (const glider of gliders) {
      expect(lootSpots.some((spot, i) => i % 2 === 0 && spot.poi !== 'campo' && spot.x === glider.x && spot.y === glider.y && spot.z === glider.z)).toBe(true)
    }
  })

  it('does not create gliders with no loot spots and creates only one per named POI', () => {
    const empty = makeField()
    empty.reset([], 'high')
    expect(empty.items.filter(item => item.type === 'glider')).toHaveLength(0)

    const onePoi = makeField()
    onePoi.reset(Array.from({ length: 20 }, (_, i) => ({ x: i, y: 2, z: 0, poi: 'cidade' })), 'high')
    expect(onePoi.items.filter(item => item.type === 'glider')).toHaveLength(1)
  })
})
