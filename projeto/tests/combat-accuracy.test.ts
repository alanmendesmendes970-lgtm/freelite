import * as THREE from 'three'
import { describe, expect, it, vi } from 'vitest'
import { castShot, spreadDirection, type CombatTarget } from '../src/game/combat'
import type { Island } from '../src/game/island'
import { Player } from '../src/game/player'

const target: CombatTarget = { id: 11, x: 0, y: 0, z: -10, height: 1.7, radius: 0.38, alive: true }
const origin = () => new THREE.Vector3(0, 1, 0)
const direction = () => new THREE.Vector3(0, 0, -1)
const emptyIsland = () => ({ raycast: vi.fn(() => null) }) as unknown as Island

describe('hitscan alignment and character geometry', () => {
  it('hits the standing body when the reticle passes through its center', () => {
    const hit = castShot(emptyIsland(), origin(), direction(), 100, [target])
    expect(hit).toMatchObject({ kind: 'character', targetId: 11, head: false })
    expect(hit?.distance).toBeCloseTo(10)
  })

  it('does not hit a body capsule outside its radius', () => {
    const hit = castShot(emptyIsland(), new THREE.Vector3(0.5, 1, 0), direction(), 100, [target])
    expect(hit).toBeNull()
  })

  it('fires along the camera reticle rather than stale third-person body-forward', () => {
    const player = new Player(() => 0.5)
    player.slots = [{ id: 'rifle', mag: 30 }, null]
    player.aiming = true
    player.yaw = 0
    player.pitch = 0.22
    player.camera.position.copy(origin())
    player.camera.lookAt(3, 1, -10)
    const shiftedTarget = { ...target, x: 3 }
    const hit = player.fire([shiftedTarget], emptyIsland())
    expect(hit).toMatchObject({ kind: 'character', targetId: 11 })
  })

  it('prefers a nearer wall to a character behind it', () => {
    const island = { raycast: () => ({ point: new THREE.Vector3(0, 1, -4), normal: new THREE.Vector3(0, 0, 1), distance: 4 }) } as unknown as Island
    const hit = castShot(island, origin(), direction(), 100, [target])
    expect(hit).toMatchObject({ kind: 'world', targetId: -1 })
    expect(hit?.distance).toBe(4)
  })

  it('respects range, dead targets and the shooter skip id', () => {
    expect(castShot(emptyIsland(), origin(), direction(), 5, [target])).toBeNull()
    expect(castShot(emptyIsland(), origin(), direction(), 100, [{ ...target, alive: false }])).toBeNull()
    expect(castShot(emptyIsland(), origin(), direction(), 100, [target], 11)).toBeNull()
  })

  it('keeps spread directions normalized and within the configured cone', () => {
    const base = direction()
    const shot = spreadDirection(base, 0.02, () => 0.5)
    expect(shot.length()).toBeCloseTo(1)
    expect(shot.angleTo(base)).toBeLessThanOrEqual(0.02)
  })
})
