import { describe, expect, it } from 'vitest'
import { CharacterView, createGliderVisual, type CharacterState } from '../src/game/characters'

const state = (overrides: Partial<CharacterState> = {}): CharacterState => ({
  active: true,
  x: 0,
  y: 0,
  z: 0,
  yaw: 0,
  speed: 5,
  grounded: true,
  crouch: false,
  aim: false,
  sinceShot: 1,
  chute: false,
  glider: false,
  ...overrides,
})

describe('personagem original: movimento visual', () => {
  const range = (samples: number[]) => Math.max(...samples) - Math.min(...samples)

  it('aplica balanço de passada e respiração sem rig importado', () => {
    const view = new CharacterView(null, '#ffffff')
    const pose = view.root.children[0]!
    const heights: number[] = []
    const rolls: number[] = []

    // The animation starts at a random phase to desynchronize characters in-game.
    // Observe a full enough window instead of comparing one phase-sensitive endpoint.
    for (let frame = 0; frame < 120; frame += 1) {
      view.update(1 / 60, state(), 0)
      heights.push(pose.position.y)
      rolls.push(pose.rotation.z)
    }

    expect(range(heights)).toBeGreaterThan(0.005)
    expect(range(rolls)).toBeGreaterThan(0.005)
  })

  it('faz o planador vermelho oscilar suavemente em voo', () => {
    const view = new CharacterView(null, '#ffffff')
    const glider = view.root.getObjectByName('player-delta-glider')!
    const pitches: number[] = []
    const heights: number[] = []

    for (let frame = 0; frame < 120; frame += 1) {
      view.update(1 / 60, state({ grounded: false, glider: true }), 0)
      pitches.push(glider.rotation.x)
      heights.push(glider.position.y)
    }

    expect(range(pitches)).toBeGreaterThan(0.02)
    expect(range(heights)).toBeGreaterThan(0.03)
  })

  it('mantém a vela como única peça que projeta sombra', () => {
    const glider = createGliderVisual()
    const shadowCasters: string[] = []
    glider.traverse(object => {
      if (object.castShadow) shadowCasters.push(object.name)
    })

    expect(glider.getObjectByName('glider-black-cross-frame')).toBeDefined()
    expect(glider.getObjectByName('glider-left-outer-bridle')).toBeDefined()
    expect(shadowCasters).toEqual(['glider-bat-wing'])
  })
})
