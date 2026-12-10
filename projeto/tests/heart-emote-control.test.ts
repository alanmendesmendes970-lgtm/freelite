import { describe, expect, it } from 'vitest'
import { HEART_EMOTE_DURATION, HeartEmoteControl, type HeartEmoteConditions } from '../src/game/heart-emote-control'

const ready: HeartEmoteConditions = {
  alive: true,
  onGround: true,
  grounded: true,
  downed: false,
  moving: false,
  dangerousAction: false,
}

describe('heart emote control', () => {
  it('starts only for a living, grounded, stationary player with no dangerous action', () => {
    const emote = new HeartEmoteControl()
    expect(emote.update(1 / 60, true, { ...ready, alive: false })).toBeUndefined()
    expect(emote.update(1 / 60, true, { ...ready, grounded: false })).toBeUndefined()
    expect(emote.update(1 / 60, true, { ...ready, moving: true })).toBeUndefined()
    expect(emote.update(1 / 60, true, { ...ready, dangerousAction: true })).toBeUndefined()
    expect(emote.update(1 / 60, true, ready)).toBe(0)
  })

  it('advances in seconds, cancels on movement or combat, and expires after 2.5 seconds', () => {
    const emote = new HeartEmoteControl()
    expect(emote.update(0.1, true, ready)).toBe(0)
    expect(emote.update(0.4, false, ready)).toBeCloseTo(0.4)
    expect(emote.update(0.1, false, { ...ready, moving: true })).toBeUndefined()
    expect(emote.update(0.1, true, ready)).toBe(0)
    expect(emote.update(0.2, false, { ...ready, dangerousAction: true })).toBeUndefined()

    expect(emote.update(0, true, ready)).toBe(0)
    expect(emote.update(HEART_EMOTE_DURATION - 0.01, false, ready)).toBeCloseTo(HEART_EMOTE_DURATION - 0.01)
    expect(emote.update(0.01, false, ready)).toBeUndefined()
    expect(emote.emoteTime).toBeUndefined()
  })

  it('ignores negative or non-finite frame deltas and can be explicitly cancelled', () => {
    const emote = new HeartEmoteControl()
    emote.update(0, true, ready)
    expect(emote.update(-1, false, ready)).toBe(0)
    expect(emote.update(Number.NaN, false, ready)).toBe(0)
    emote.cancel()
    expect(emote.emoteTime).toBeUndefined()
  })
})
