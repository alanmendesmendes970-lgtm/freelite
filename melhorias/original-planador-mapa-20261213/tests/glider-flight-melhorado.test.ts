import { describe, expect, it } from 'vitest'
import { Player, type PlayerEvent } from '../src/game/player'
import type { Island } from '../src/game/island'

function makeIsland(groundAt: (x: number, z: number) => number = () => 0): Island {
  return {
    groundAt: (x: number, z: number) => groundAt(x, z),
    heightAt: () => 0,
    resolve: (x: number, z: number) => ({ x, z, hit: false }),
    raycast: () => null,
  } as unknown as Island
}

const noMove = { x: 0, y: 0 }

describe('glider flight in normal matches', () => {
  it('only deploys when owned, airborne, alive, and safely above terrain', () => {
    const player = new Player(() => 0.5)
    player.state = 'freefall'
    player.vel.set(0, -30, 0)

    expect(player.deployGlider(30)).toBe(false)
    player.gliderOwned = true
    expect(player.deployGlider(Number.NaN)).toBe(false)
    expect(player.deployGlider(7.9)).toBe(false)
    expect(player.state).toBe('freefall')
    expect(player.deployGlider(30)).toBe(true)
    expect(player.state).toBe('glide')
    expect(player.vel.y).toBe(-7.5)
    expect(player.speed).toBeGreaterThan(10)
    expect(player.speed).toBeLessThanOrEqual(15)
    expect(player.deployGlider(30)).toBe(false)
  })

  it('keeps gradual steering responsive and forward trim extends glide range', () => {
    const island = makeIsland()
    const steered = new Player(() => 0.5)
    const neutral = new Player(() => 0.5)
    for (const player of [steered, neutral]) {
      player.state = 'glide'
      player.pos.y = 80
    }

    for (let i = 0; i < 60; i += 1) {
      steered.step(1 / 60, { x: 1, y: 1 }, false, false, island, [])
      neutral.step(1 / 60, noMove, false, false, island, [])
    }

    expect(steered.pos.x).toBeGreaterThan(1)
    expect(steered.pos.z).toBeLessThan(-5)
    expect(steered.pos.y).toBeGreaterThan(neutral.pos.y)
    expect(steered.state).toBe('glide')
  })

  it('flares the final approach and lands once with a gentle impact', () => {
    const island = makeIsland()
    const low = new Player(() => 0.5)
    const high = new Player(() => 0.5)
    for (const [player, height] of [[low, 6], [high, 20]] as const) {
      player.state = 'glide'
      player.pos.y = height
      player.vel.set(0, -5, -13.5)
    }
    low.step(0.1, noMove, false, false, island, [])
    high.step(0.1, noMove, false, false, island, [])
    expect(low.vel.y).toBeGreaterThan(high.vel.y)

    const landing = new Player(() => 0.5)
    landing.state = 'glide'
    landing.pos.y = 1
    landing.vel.set(0, -3, -13.5)
    const events: PlayerEvent[] = []
    for (let i = 0; i < 120 && landing.state === 'glide'; i += 1) {
      landing.step(1 / 60, noMove, false, false, island, events)
    }

    const landEvents = events.filter((event): event is Extract<PlayerEvent, { type: 'land' }> => event.type === 'land')
    expect(landing.state).toBe('ground')
    expect(landing.grounded).toBe(true)
    expect(landing.pos.y).toBe(0)
    expect(landEvents).toHaveLength(1)
    expect(landEvents[0].impact).toBeLessThan(0.15)
  })
})
