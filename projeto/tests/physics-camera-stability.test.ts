import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Input } from '../src/engine/input'
import { effectiveFov, Player, type PlayerEvent } from '../src/game/player'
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

describe('player motion and camera stability', () => {
  it('keeps grounded motion attached to gentle terrain without vertical bouncing', () => {
    const island = makeIsland(x => x * 0.005)
    const player = new Player(() => 0.5)
    player.state = 'ground'
    player.grounded = true
    const events: PlayerEvent[] = []

    for (let i = 0; i < 120; i += 1) {
      player.step(1 / 60, { x: 0.5, y: 0 }, false, false, island, events)
      expect(player.grounded).toBe(true)
      expect(player.vel.y).toBe(0)
      expect(player.pos.y).toBeCloseTo(island.groundAt(player.pos.x, player.pos.z, player.pos.y), 6)
    }

    expect(events.filter(event => event.type === 'land')).toHaveLength(0)
  })

  it('uses one jump edge and lands cleanly instead of re-triggering on contact', () => {
    const island = makeIsland()
    const player = new Player(() => 0.5)
    player.state = 'ground'
    player.grounded = true
    const events: PlayerEvent[] = []
    let peak = player.pos.y

    for (let i = 0; i < 120; i += 1) {
      player.step(1 / 60, noMove, false, i === 0, island, events)
      peak = Math.max(peak, player.pos.y)
      if (i > 0 && player.grounded) break
    }

    expect(peak).toBeGreaterThan(0.7)
    expect(player.grounded).toBe(true)
    expect(player.pos.y).toBe(0)
    expect(player.vel.y).toBe(0)
    expect(events.filter(event => event.type === 'jump')).toHaveLength(1)
    expect(events.filter(event => event.type === 'land')).toHaveLength(1)
  })

  it('keeps parachute landing and event semantics intact', () => {
    const player = new Player(() => 0.5)
    player.state = 'chute'
    player.pos.set(0, 0.5, 0)
    player.vel.set(0, -8.5, 0)
    const events: PlayerEvent[] = []

    player.step(0.1, noMove, false, false, makeIsland(), events)

    expect(player.state).toBe('ground')
    expect(player.grounded).toBe(true)
    expect(player.pos.y).toBe(0)
    expect(player.vel.y).toBe(0)
    expect(events.filter(event => event.type === 'land')).toHaveLength(1)
  })

  it('uses consistent smooth camera shake and portrait-safe FOV scaling', () => {
    const island = makeIsland()
    const first = new Player(() => 0.5)
    const second = new Player(() => 0.5)
    first.addShake(0.4)
    second.addShake(0.4)

    for (let i = 0; i < 30; i += 1) {
      first.updateCamera(1 / 60, noMove, island, false)
      second.updateCamera(1 / 60, noMove, island, false)
    }

    expect(first.camera.position.toArray()).toEqual(second.camera.position.toArray())
    expect(effectiveFov(64, 16 / 9)).toBe(64)
    expect(effectiveFov(64, 0.5)).toBeGreaterThan(64)
    expect(effectiveFov(64, 0.5)).toBeLessThan(100)
  })
})

describe('normalized touch movement', () => {
  let input: Input

  beforeEach(() => {
    vi.stubGlobal('window', new EventTarget())
    vi.stubGlobal('document', Object.assign(new EventTarget(), { pointerLockElement: null }))
    vi.stubGlobal('navigator', { getGamepads: () => [] })
    input = new Input({} as HTMLCanvasElement)
  })

  afterEach(() => {
    input.dispose()
    vi.unstubAllGlobals()
  })

  it('clamps joystick intent to the normalized range and ignores invalid values', () => {
    input.setTouchMove(2, Number.NaN)
    input.update()

    expect(input.move.x).toBe(1)
    expect(input.move.y).toBe(0)
  })
})
