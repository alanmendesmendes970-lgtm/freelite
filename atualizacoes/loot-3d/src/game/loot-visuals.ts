import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { ITEMS, type ItemType, type WeaponId } from './config'
import type { SpecialLootType } from './loot'

type LootVisualType = ItemType | SpecialLootType

/** Build small, original low-poly pickup silhouettes; no external art assets are required. */
export function createLootModelGeometry(type: LootVisualType): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = []
  const add = (
    geometry: THREE.BufferGeometry,
    color: string,
    position: [number, number, number] = [0, 0, 0],
    rotation: [number, number, number] = [0, 0, 0],
    scale: [number, number, number] = [1, 1, 1],
  ) => {
    const transform = new THREE.Matrix4().compose(
      new THREE.Vector3(...position),
      new THREE.Quaternion().setFromEuler(new THREE.Euler(...rotation)),
      new THREE.Vector3(...scale),
    )
    geometry.applyMatrix4(transform)
    geometry.computeVertexNormals()
    geometry.deleteAttribute('uv')
    const shade = new THREE.Color(color)
    geometry.setAttribute('color', new THREE.Float32BufferAttribute(
      Array.from({ length: geometry.getAttribute('position').count }, () => [shade.r, shade.g, shade.b]).flat(), 3,
    ))
    parts.push(geometry)
  }
  const box = (color: string, pos: [number, number, number], size: [number, number, number], rot: [number, number, number] = [0, 0, 0]) =>
    add(new THREE.BoxGeometry(...size), color, pos, rot)
  const cylinder = (color: string, pos: [number, number, number], radiusTop: number, radiusBottom: number, height: number, rot: [number, number, number] = [0, 0, 0], segments = 8) =>
    add(new THREE.CylinderGeometry(radiusTop, radiusBottom, height, segments), color, pos, rot)
  const sphere = (color: string, pos: [number, number, number], size: [number, number, number], segments = 10) =>
    add(new THREE.SphereGeometry(1, segments, Math.max(6, Math.floor(segments * 0.7))), color, pos, [0, 0, 0], size)

  if (type in ITEMS && ['pistol', 'smg', 'rifle', 'shotgun', 'sniper'].includes(type)) {
    const weapon = type as WeaponId
    const accent = ITEMS[weapon].color
    const dark = '#252d38'
    const steel = '#aebbc7'
    const long = weapon === 'rifle' || weapon === 'shotgun' || weapon === 'sniper'
    const barrelLength = weapon === 'sniper' ? 0.48 : weapon === 'shotgun' ? 0.38 : long ? 0.3 : weapon === 'smg' ? 0.24 : 0.16
    const bodyLength = weapon === 'pistol' ? 0.29 : weapon === 'smg' ? 0.34 : 0.38
    // Weapons lie on their side; the muzzle points toward -Z and all the profiles are distinct.
    box(accent, [0, 0.04, 0], [0.13, 0.11, bodyLength])
    box(dark, [0, 0.025, bodyLength * 0.53], [0.105, 0.1, weapon === 'pistol' ? 0.13 : 0.2])
    cylinder(steel, [0, 0.045, -bodyLength * 0.5 - barrelLength * 0.48], 0.025, 0.03, barrelLength, [Math.PI / 2, 0, 0], 8)
    if (weapon === 'pistol') {
      box(dark, [0, -0.075, 0.055], [0.085, 0.18, 0.095], [0.18, 0, 0])
      box(steel, [0, 0.103, -0.015], [0.045, 0.018, 0.08])
    } else {
      box(dark, [0, -0.09, -0.015], [0.08, weapon === 'shotgun' ? 0.12 : 0.16, 0.11], [0.12, 0, 0])
      if (weapon === 'rifle' || weapon === 'smg') box('#46515c', [0, -0.085, 0.035], [0.09, 0.16, 0.065], [0.12, 0, 0])
      if (weapon === 'shotgun') {
        box('#80593d', [0, 0.015, 0.19], [0.115, 0.095, 0.22])
        cylinder(steel, [0.04, 0.055, -0.18], 0.022, 0.025, 0.4, [Math.PI / 2, 0, 0], 8)
      }
      if (weapon === 'sniper') {
        cylinder('#242a34', [0, 0.13, -0.01], 0.04, 0.04, 0.22, [Math.PI / 2, 0, 0], 10)
        cylinder(steel, [0, 0.13, -0.135], 0.052, 0.052, 0.025, [Math.PI / 2, 0, 0], 10)
      } else {
        box(steel, [0, 0.12, -0.035], [0.045, 0.04, 0.065])
      }
    }
  } else if (type === 'ammo_light' || type === 'ammo_heavy' || type === 'ammo_shells') {
    const casing = type === 'ammo_shells' ? '#b84d35' : type === 'ammo_heavy' ? '#c68528' : '#d5ad4e'
    const top = type === 'ammo_shells' ? '#f3c06a' : '#d8e0e4'
    box('#303946', [0, 0, 0], [0.32, 0.22, 0.26])
    box(casing, [0, 0.02, -0.01], [0.28, 0.16, 0.2])
    for (let x = -1; x <= 1; x += 1) {
      cylinder(casing, [x * 0.075, 0.135, -0.035], 0.034, 0.034, 0.13, [0, 0, 0], 8)
      cylinder(top, [x * 0.075, 0.207, -0.035], 0.034, 0.034, 0.018, [0, 0, 0], 8)
    }
  } else if (type === 'vest') {
    const armor = '#3da88c'
    box('#263542', [0, -0.015, 0.015], [0.37, 0.34, 0.16])
    box(armor, [0, 0.025, -0.035], [0.31, 0.28, 0.13])
    box('#a8edcf', [0, 0.05, -0.112], [0.065, 0.18, 0.025])
    box('#263542', [-0.205, 0.105, 0.01], [0.09, 0.17, 0.15])
    box('#263542', [0.205, 0.105, 0.01], [0.09, 0.17, 0.15])
    box('#d5c06f', [0, -0.12, -0.12], [0.13, 0.045, 0.025])
  } else if (type === 'helmet') {
    sphere('#4c83ca', [0, 0.02, 0], [0.36, 0.29, 0.34], 12)
    box('#263c5c', [0, -0.095, -0.13], [0.37, 0.055, 0.15])
    box('#8dc6ff', [0, 0.075, -0.146], [0.24, 0.035, 0.018])
  } else if (type === 'medkit') {
    box('#e9edf0', [0, 0, 0], [0.36, 0.28, 0.3])
    box('#e64e5d', [0, 0.005, -0.158], [0.105, 0.24, 0.025])
    box('#e64e5d', [0, 0.005, -0.16], [0.27, 0.09, 0.027])
    box('#bd3547', [0, 0.17, 0], [0.38, 0.045, 0.32])
  } else if (type === 'energy') {
    cylinder('#27b9c3', [0, 0, 0], 0.13, 0.15, 0.34, [0, 0, 0], 12)
    cylinder('#d2e4e6', [0, 0.19, 0], 0.075, 0.075, 0.045, [0, 0, 0], 10)
    box('#dffcff', [0, 0.015, -0.145], [0.11, 0.13, 0.025])
    box('#dffcff', [0, 0.015, -0.146], [0.2, 0.055, 0.027])
  } else if (type === 'grenade') {
    sphere('#6caa47', [0, -0.005, 0], [0.23, 0.29, 0.22], 10)
    for (let y = -0.12; y <= 0.12; y += 0.08) cylinder('#496e39', [0, y, 0], 0.118, 0.118, 0.035, [0, 0, 0], 10)
    box('#303946', [0, 0.18, 0], [0.13, 0.075, 0.14])
    box('#d0a94c', [0, 0.23, 0], [0.2, 0.04, 0.045])
  } else if (type === 'glider') {
    // Small folded delta-wing icon with an unmistakable triangular canopy and center keel.
    const panel = (vertices: number[], color: string) => {
      const geometry = new THREE.BufferGeometry()
      geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3))
      geometry.setIndex([0, 1, 2])
      add(geometry, color)
    }
    panel([0, 0.15, -0.34, -0.42, 0.03, 0.18, 0, 0.04, 0.12], '#39c9d2')
    panel([0, 0.15, -0.34, 0, 0.04, 0.12, 0.42, 0.03, 0.18], '#75f0e7')
    cylinder('#263744', [0, 0.08, -0.03], 0.018, 0.018, 0.66, [Math.PI / 2, 0, 0], 6)
    box('#263744', [0, -0.06, 0.02], [0.035, 0.22, 0.035])
  } else if (type === 'ice_wall') {
    cylinder('#9cecff', [0, 0.05, 0], 0, 0.18, 0.52, [0, 0, 0], 5)
    cylinder('#60d7f2', [-0.15, -0.02, 0.04], 0, 0.13, 0.36, [0, 0, 0.12], 5)
    cylinder('#c6f5ff', [0.15, -0.02, -0.02], 0, 0.12, 0.4, [0, 0, -0.14], 5)
  }

  const merged = mergeGeometries(parts, false)
  for (const geometry of parts) geometry.dispose()
  if (!merged) throw new Error(`Could not build pickup model: ${type}`)
  merged.computeBoundingSphere()
  return merged
}

export const LOOT_VISUAL_TYPES: readonly LootVisualType[] = [
  ...Object.keys(ITEMS) as ItemType[], 'glider', 'ice_wall',
]
