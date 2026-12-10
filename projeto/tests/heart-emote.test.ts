import * as THREE from 'three'
import { describe, expect, it } from 'vitest'
import { CharacterView, type CharacterAssets, type CharacterState } from '../src/game/characters'
import { HEART_EMOTE_DURATION, HeartEmoteEffect, heartEmotePoseWeight } from '../src/game/heart-emote'

const state = (): CharacterState => ({
  active: true,
  x: 0,
  y: 0,
  z: 0,
  yaw: 0,
  speed: 0,
  grounded: true,
  crouch: false,
  aim: false,
  sinceShot: 1,
  chute: false,
})

describe('heart emote', () => {
  it('has a finite pose envelope that returns to normal', () => {
    expect(heartEmotePoseWeight(undefined)).toBe(0)
    expect(heartEmotePoseWeight(0)).toBe(0)
    expect(heartEmotePoseWeight(0.7)).toBe(1)
    expect(heartEmotePoseWeight(HEART_EMOTE_DURATION)).toBe(0)
    expect(heartEmotePoseWeight(2.5)).toBe(0)
  })

  it('billboards the heart toward the camera and hides it after its duration', () => {
    const effect = new HeartEmoteEffect()
    const root = new THREE.Group()
    root.position.set(2, 0, -3)
    root.rotation.y = Math.PI / 2
    const camera = new THREE.Vector3(2, 2, 4)

    effect.update(0.7, root, camera)
    expect(effect.group.visible).toBe(true)
    const normal = new THREE.Vector3(0, 0, 1).applyQuaternion(effect.group.quaternion).applyQuaternion(root.quaternion)
    const towardCamera = camera.clone().sub(root.position).setY(0).normalize()
    expect(normal.dot(towardCamera)).toBeGreaterThan(0.98)
    expect(effect.group.children.length).toBeGreaterThan(10)

    effect.update(HEART_EMOTE_DURATION, root, camera)
    expect(effect.group.visible).toBe(false)
    effect.dispose()
    expect(effect.group.children).toHaveLength(0)
  })

  it('applies and removes the procedural arm offsets on named GLB bones', () => {
    const scene = new THREE.Group()
    for (const side of ['L', 'R']) {
      const upper = new THREE.Bone()
      upper.name = `${side}_Upperarm`
      const forearm = new THREE.Bone()
      forearm.name = `${side}_Forearm`
      upper.add(forearm)
      scene.add(upper)
    }
    const assets: CharacterAssets = { scene, clips: [], height: 1.82 }
    const view = new CharacterView(assets, '#ffffff')
    const leftUpper = view.root.getObjectByName('L_Upperarm')!
    const rightUpper = view.root.getObjectByName('R_Upperarm')!
    const idleLeft = leftUpper.quaternion.clone()
    const idleRight = rightUpper.quaternion.clone()
    const emote = state()
    emote.emoteTime = 0.7

    view.update(1 / 60, emote, 1)
    expect(leftUpper.quaternion.angleTo(idleLeft)).toBeGreaterThan(0.5)
    expect(rightUpper.quaternion.angleTo(idleRight)).toBeGreaterThan(0.5)
    delete emote.emoteTime
    view.update(1 / 60, emote, 1)
    expect(leftUpper.quaternion.angleTo(idleLeft)).toBeLessThan(1e-6)
    expect(rightUpper.quaternion.angleTo(idleRight)).toBeLessThan(1e-6)
    view.dispose()
  })

  it('joins the fallback hands at the chest and restores their original positions', () => {
    const view = new CharacterView(null, '#ffffff')
    const left = view.root.getObjectByName('L_Hand')!
    const right = view.root.getObjectByName('R_Hand')!
    const originalLeft = left.position.clone()
    const originalRight = right.position.clone()
    const emote = state()
    emote.emoteTime = 0.7

    view.update(1 / 60, emote, 1, new THREE.Vector3(0, 2, 4))
    expect(Math.abs(left.position.x)).toBeLessThan(0.07)
    expect(Math.abs(right.position.x)).toBeLessThan(0.07)
    expect(view.root.getObjectByName('heart-emote-effect')?.visible).toBe(true)

    delete emote.emoteTime
    view.update(1 / 60, emote, 1)
    expect(left.position.distanceTo(originalLeft)).toBeLessThan(1e-6)
    expect(right.position.distanceTo(originalRight)).toBeLessThan(1e-6)
    expect(view.root.getObjectByName('heart-emote-effect')?.visible).toBe(false)
    view.dispose()
  })
})
