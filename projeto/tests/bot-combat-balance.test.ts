import * as THREE from 'three'
import { describe, expect, it } from 'vitest'
import { BOT_PLAYER_DAMAGE_SCALE, Bots, botHitChance, type BotContext } from '../src/game/bots'
import type { CombatFx } from '../src/game/fx'
import type { Island } from '../src/game/island'
import type { LootField } from '../src/game/loot'
import type { Player } from '../src/game/player'
import type { SafeZone } from '../src/game/zone'

function fireOneShotAtPlayer() {
  const island = {
    pois: [],
    heightAt: () => 0,
    groundAt: () => 0,
    lineOfSight: () => true,
    resolve: (x: number, z: number) => ({ x, z, hit: false }),
  } as unknown as Island
  const loot = { nearest: () => null } as unknown as LootField
  const zone = { contains: () => true, currentDamage: 1 } as unknown as SafeZone
  const fx = { tracer: () => undefined, impact: () => undefined } as unknown as CombatFx
  const bots = new Bots(island, loot, zone, fx, () => 0)
  const bot = bots.list[0]
  bot.alive = true
  bot.dropped = true
  bot.state = 'fight'
  bot.pos.set(0, 0, 0)
  bot.weapon = 'rifle'
  bot.mag = 30
  bot.targetId = 0
  bot.think = 1
  bot.fireCd = 0
  bot.strafeTimer = 10

  let dealt = 0
  const context: BotContext = {
    time: 0,
    planeTime: 0,
    planeActive: false,
    planePos: new THREE.Vector3(),
    planeYaw: 0,
    player: { alive: true, state: 'ground', pos: new THREE.Vector3(0, 0, -10) } as Player,
    fx,
    loot,
    zone,
    island,
    stealth: false,
    onPlayerDamage: amount => { dealt += amount },
    onBotKill: () => undefined,
    onPlayerKill: () => undefined,
    onShot: () => undefined,
  }
  bots.update(0.016, context)
  return dealt
}

describe('offline bot combat balance', () => {
  it('limits close-range hit chance against the player while leaving bot-vs-bot chance separate', () => {
    expect(botHitChance(0, 220, true)).toBeCloseTo(0.2856)
    expect(botHitChance(0, 220, false)).toBeCloseTo(0.273)
  })

  it('applies the reduced player damage multiplier, including a headshot', () => {
    expect(BOT_PLAYER_DAMAGE_SCALE).toBe(0.38)
    // Deterministic RNG guarantees a hit and a headshot for this single-shot check.
    expect(fireOneShotAtPlayer()).toBeCloseTo(24 * 2.1 * 0.38)
  })
})
