import { describe, expect, it } from 'vitest'
import { clampHackerPanelPosition } from '../src/ui/hacker-panel'

describe('floating hacker panel positioning', () => {
  it('keeps dragged coordinates within all four viewport edges with a small margin', () => {
    expect(clampHackerPanelPosition(-90, -40, 300, 420, 900, 700)).toEqual({ left: 8, top: 8 })
    expect(clampHackerPanelPosition(800, 650, 300, 420, 900, 700)).toEqual({ left: 592, top: 272 })
    expect(clampHackerPanelPosition(140, 160, 300, 420, 900, 700)).toEqual({ left: 140, top: 160 })
  })

  it('keeps the panel reachable on narrow and short mobile viewports', () => {
    expect(clampHackerPanelPosition(200, 150, 290, 540, 320, 480)).toEqual({ left: 22, top: 8 })
    expect(clampHackerPanelPosition(-5, 400, 250, 430, 270, 450)).toEqual({ left: 8, top: 12 })
  })

  it('uses the configured edge margin when clamping', () => {
    expect(clampHackerPanelPosition(900, 900, 200, 300, 500, 600, 12)).toEqual({ left: 288, top: 288 })
  })
})
