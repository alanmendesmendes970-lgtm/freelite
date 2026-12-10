import { afterEach, describe, expect, it, vi } from 'vitest'
import { KillEffect } from '../src/game/kill-effect'
import { QUALITY_PRESETS, type RendererQuality } from '../src/engine/renderer'

class FakeElement {
  className = ''
  alt = ''
  src = ''
  draggable = false
  removed = false
  children: FakeElement[] = []
  attributes = new Map<string, string>()
  styles = new Map<string, string>()
  classes = new Set<string>()
  style = { setProperty: (key: string, value: string) => this.styles.set(key, value) }
  classList = {
    add: (name: string) => this.classes.add(name),
    remove: (name: string) => this.classes.delete(name),
  }
  append(child: FakeElement) { this.children.push(child) }
  setAttribute(key: string, value: string) { this.attributes.set(key, value) }
  remove() { this.removed = true }
  get offsetWidth() { return 100 }
}

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('kill-effect overlay', () => {
  it('defaults to a longer 2.5 second animation and clears itself afterward', () => {
    vi.useFakeTimers()
    const body = new FakeElement()
    vi.stubGlobal('document', {
      body,
      createElement: () => new FakeElement(),
    })
    vi.stubGlobal('window', {
      setTimeout: (callback: TimerHandler, delay?: number) => globalThis.setTimeout(callback, delay) as unknown as number,
      clearTimeout: (id: number) => globalThis.clearTimeout(id),
    })

    const effect = new KillEffect()
    const overlay = body.children[0]
    expect(overlay.children[0].src).toBe('./skull-kill.png')
    expect(overlay.styles.get('--kill-effect-duration')).toBe('2500ms')
    effect.show()
    expect(overlay.classes.has('is-playing')).toBe(true)
    vi.advanceTimersByTime(2499)
    expect(overlay.classes.has('is-playing')).toBe(true)
    vi.advanceTimersByTime(1)
    expect(overlay.classes.has('is-playing')).toBe(false)
    effect.destroy()
    expect(overlay.removed).toBe(true)
  })

  it('uses an explicitly supplied duration for CSS and cleanup', () => {
    vi.useFakeTimers()
    const body = new FakeElement()
    vi.stubGlobal('document', { body, createElement: () => new FakeElement() })
    vi.stubGlobal('window', {
      setTimeout: (callback: TimerHandler, delay?: number) => globalThis.setTimeout(callback, delay) as unknown as number,
      clearTimeout: (id: number) => globalThis.clearTimeout(id),
    })
    const effect = new KillEffect({ durationMs: 3200 })
    expect(body.children[0].styles.get('--kill-effect-duration')).toBe('3200ms')
    effect.destroy()
  })
})

describe('renderer quality presets', () => {
  it('exposes ultra as an opt-in preset above high fidelity', () => {
    const selected: RendererQuality = 'ultra'
    expect(selected).toBe('ultra')
    expect(QUALITY_PRESETS.ultra.pixelRatio).toBeGreaterThan(QUALITY_PRESETS.high.pixelRatio)
    expect(QUALITY_PRESETS.ultra.shadowMap).toBeGreaterThan(QUALITY_PRESETS.high.shadowMap)
    expect(QUALITY_PRESETS.ultra.shadows).toBe(true)
    expect(QUALITY_PRESETS.ultra.bloom).toBe(true)
    expect(QUALITY_PRESETS.ultra.antialias).toBe(true)
  })
})
