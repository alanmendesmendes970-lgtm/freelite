import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { ITEMS, WEAPONS, type ItemType, type WeaponId } from './config'
import type { LootSpot } from './island'
import { createLootModelGeometry, LOOT_VISUAL_TYPES } from './loot-visuals'

export type SpecialLootType = 'glider' | 'ice_wall'

export type LootItem = {
  id: number
  type: ItemType | SpecialLootType
  x: number
  y: number
  z: number
  taken: boolean
  /** Ammo inside weapons and ammo packs. */
  amount: number
  bob: number
}

const CAPACITY = 260
const GLIDER_LOOT_MODEL_URL = new URL('../../assets/models/freelite_glider.glb', import.meta.url).href
const GLIDER_LOOT_TARGET_SIZE = 1.35

type GliderLootPart = { geometry: THREE.BufferGeometry; material: THREE.Material | THREE.Material[] }
type GliderLootModel = { parts: GliderLootPart[]; groundOffset: number }

let gliderLootModelLoad: Promise<GliderLootModel | null> | null = null

/** Bake the GLB hierarchy into textured geometry and discard its duplicate LOD. */
function prepareGliderLootModel(source: THREE.Object3D): GliderLootModel | null {
  let hasLodLabels = false
  let hasLod0 = false
  const discardedLods: THREE.Object3D[] = []
  source.traverse(object => {
    if (!/LOD\d+/i.test(object.name)) return
    hasLodLabels = true
    if (/LOD0/i.test(object.name)) hasLod0 = true
    else discardedLods.push(object)
  })
  for (const lod of discardedLods) lod.parent?.remove(lod)

  source.updateMatrixWorld(true)
  const parts: GliderLootPart[] = []
  const bounds = new THREE.Box3().makeEmpty()
  source.traverse(object => {
    const mesh = object as THREE.Mesh
    if (!mesh.isMesh || !mesh.visible) return
    const geometry = mesh.geometry.clone()
    geometry.applyMatrix4(mesh.matrixWorld)
    geometry.computeBoundingBox()
    if (geometry.boundingBox) bounds.union(geometry.boundingBox)
    parts.push({ geometry, material: mesh.material })
  })
  if (hasLodLabels && !hasLod0 && parts.length > 1) parts.splice(1)
  if (!parts.length || bounds.isEmpty()) return null

  const size = bounds.getSize(new THREE.Vector3())
  const largestDimension = Math.max(size.x, size.y, size.z)
  if (!Number.isFinite(largestDimension) || largestDimension <= 0.001) return null
  const fit = GLIDER_LOOT_TARGET_SIZE / largestDimension
  const center = bounds.getCenter(new THREE.Vector3()).multiplyScalar(-fit)
  const scale = new THREE.Matrix4().makeScale(fit, fit, fit)
  const normalizedBounds = new THREE.Box3().makeEmpty()
  for (const part of parts) {
    part.geometry.applyMatrix4(scale)
    part.geometry.translate(center.x, center.y, center.z)
    part.geometry.computeBoundingBox()
    if (part.geometry.boundingBox) normalizedBounds.union(part.geometry.boundingBox)
  }
  return { parts, groundOffset: -normalizedBounds.min.y }
}

function loadGliderLootModel(): Promise<GliderLootModel | null> {
  if (!gliderLootModelLoad) {
    gliderLootModelLoad = new GLTFLoader().loadAsync(GLIDER_LOOT_MODEL_URL)
      .then(gltf => prepareGliderLootModel(gltf.scene))
      .catch(error => {
        console.warn('loot glider model failed to load; using fallback silhouette', error)
        return null
      })
  }
  return gliderLootModelLoad
}

function randomWeapon(rng: () => number): ItemType {
  const roll = rng()
  if (roll < 0.3) return 'pistol'
  if (roll < 0.55) return 'smg'
  if (roll < 0.78) return 'rifle'
  if (roll < 0.92) return 'shotgun'
  return 'sniper'
}

function rollType(rng: () => number): ItemType {
  const roll = rng()
  if (roll < 0.3) return randomWeapon(rng)
  if (roll < 0.44) return 'ammo_light'
  if (roll < 0.56) return 'ammo_heavy'
  if (roll < 0.64) return 'ammo_shells'
  if (roll < 0.72) return 'vest'
  if (roll < 0.8) return 'helmet'
  if (roll < 0.89) return 'medkit'
  if (roll < 0.96) return 'energy'
  return 'grenade'
}

export function ammoFor(type: ItemType | SpecialLootType): number {
  if (type === 'ammo_light' || type === 'ammo_heavy') return 30
  if (type === 'ammo_shells') return 8
  if (type === 'grenade' || type === 'ice_wall' || type === 'glider') return 1
  return 1
}

/**
 * Every pickup is an instanced, low-poly object silhouette with a subtle ground marker. Loot is
 * deterministic per match and can be spawned as death drops anywhere.
 */
export class LootField {
  readonly group = new THREE.Group()
  readonly items: LootItem[] = []
  private models = new Map<ItemType | SpecialLootType, THREE.InstancedMesh>()
  private gliderModelMeshes: THREE.InstancedMesh[] = []
  private gliderModelGroundOffset = 0
  private rings: THREE.InstancedMesh
  private dummy = new THREE.Object3D()
  private nextId = 1
  private rng: () => number
  private ground: (x: number, z: number) => number

  constructor(rng: () => number, ground: (x: number, z: number) => number) {
    this.rng = rng
    this.ground = ground
    // GLTFLoader uses the bundled asset URL, with the existing low-poly pickup as
    // a safe fallback if the asset fails to load or this runs outside a browser.
    if (typeof window !== 'undefined') {
      void loadGliderLootModel().then(model => {
        if (!model) return
        this.gliderModelGroundOffset = model.groundOffset
        this.gliderModelMeshes = model.parts.map((part, index) => {
          const mesh = new THREE.InstancedMesh(part.geometry, part.material, CAPACITY)
          mesh.name = `loot-glider-glb-${index}`
          mesh.count = 0
          mesh.frustumCulled = false
          mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage)
          this.group.add(mesh)
          return mesh
        })
        this.syncMeshes()
      })
    }
    for (const type of LOOT_VISUAL_TYPES) {
      const geometry = createLootModelGeometry(type)
      const material = new THREE.MeshLambertMaterial({
        vertexColors: true,
        side: type === 'glider' || type === 'ice_wall' ? THREE.DoubleSide : THREE.FrontSide,
      })
      const mesh = new THREE.InstancedMesh(geometry, material, CAPACITY)
      mesh.name = `loot-${type}`
      mesh.frustumCulled = false
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage)
      this.models.set(type, mesh)
      this.group.add(mesh)
    }
    const ringGeo = new THREE.RingGeometry(0.5, 0.72, 20)
    ringGeo.rotateX(-Math.PI / 2)
    const ringMat = new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.4, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending })
    this.rings = new THREE.InstancedMesh(ringGeo, ringMat, CAPACITY)
    this.rings.frustumCulled = false
    this.rings.instanceMatrix.setUsage(THREE.DynamicDrawUsage)
    this.rings.setColorAt(0, new THREE.Color('#ffffff'))
    this.group.add(this.rings)
  }

  reset(spots: LootSpot[], quality: 'low' | 'medium' | 'high'): void {
    this.items.length = 0
    this.nextId = 1
    const step = quality === 'low' ? 2 : 1
    // Place each glider first so it wins proximity ties with ordinary loot at the
    // same valid location and remains collectible even when capacity is reached.
    const gliderPoiSpots = new Map<string, LootSpot>()
    for (let i = 0; i < spots.length; i += step) {
      const spot = spots[i]!
      if (spot.poi !== 'campo' && !gliderPoiSpots.has(spot.poi)) gliderPoiSpots.set(spot.poi, spot)
    }
    for (const spot of gliderPoiSpots.values()) this.spawn('glider', spot.x, spot.y, spot.z)
    for (let i = 0; i < spots.length; i += step) {
      const spot = spots[i]
      const type = rollType(this.rng)
      this.spawn(type, spot.x, spot.y, spot.z)
    }

    // Keep the existing single ice-wall utility drop.
    if (spots.length) {
      const wallSpot = spots[Math.floor(this.rng() * spots.length)]
      this.spawn('ice_wall', wallSpot.x - 1.5, wallSpot.y, wallSpot.z - 1.2)
    }
    // Guarantee a starting weapon in every POI so the first seconds of a drop always pay off.
    const armed = new Set<string>()
    for (const spot of spots) {
      if (armed.has(spot.poi)) continue
      armed.add(spot.poi)
      this.spawn(randomWeapon(this.rng), spot.x + 0.9, spot.y, spot.z + 0.4)
    }
    this.syncMeshes()
  }

  spawn(type: ItemType | SpecialLootType, x: number, y: number, z: number): LootItem | null {
    if (this.items.length >= CAPACITY) return null
    const item: LootItem = { id: this.nextId++, type, x, y, z, taken: false, amount: ammoFor(type), bob: this.rng() * Math.PI * 2 }
    this.items.push(item)
    return item
  }

  dropDeathLoot(x: number, z: number, weapon: WeaponId | null): void {
    const y = this.ground(x, z)
    if (weapon) this.spawn(weapon, x + 0.6, y, z)
    if (this.rng() < 0.6) this.spawn(this.rng() < 0.5 ? 'ammo_light' : 'ammo_heavy', x - 0.6, y, z)
    if (this.rng() < 0.35) this.spawn('medkit', x, y, z + 0.6)
  }

  nearest(x: number, y: number, z: number, range: number): LootItem | null {
    let best: LootItem | null = null
    let bestD = range * range
    for (const item of this.items) {
      if (item.taken) continue
      const d = (item.x - x) ** 2 + (item.z - z) ** 2
      if (d < bestD && Math.abs(item.y - y) < 2.2) {
        bestD = d
        best = item
      }
    }
    return best
  }

  take(item: LootItem): void {
    item.taken = true
    const idx = this.items.indexOf(item)
    if (idx >= 0) this.items.splice(idx, 1)
  }

  update(dt: number, time: number): void {
    for (const item of this.items) item.bob += dt * 2.2
    this.syncMeshes(time)
  }

  private syncMeshes(time = 0): void {
    const color = new THREE.Color()
    const counts = new Map<ItemType | SpecialLootType, number>()
    let gliderIndex = 0
    let ringIndex = 0
    for (const item of this.items) {
      const def = item.type === 'glider' ? { color: '#54e2e8' } : item.type === 'ice_wall' ? { color: '#9cecff' } : ITEMS[item.type]
      const bob = Math.sin(item.bob + time) * 0.018
      if (item.type === 'glider' && this.gliderModelMeshes.length) {
        // Original GLB materials/texture are kept on each instanced part.
        this.dummy.position.set(item.x, item.y + this.gliderModelGroundOffset + 0.012 + bob, item.z)
        this.dummy.rotation.set(0, item.bob * 0.25, 0)
        this.dummy.scale.setScalar(1)
        this.dummy.updateMatrix()
        for (const mesh of this.gliderModelMeshes) mesh.setMatrixAt(gliderIndex, this.dummy.matrix)
        gliderIndex += 1
      } else {
        const mesh = this.models.get(item.type)
        if (!mesh) continue
        const index = counts.get(item.type) ?? 0
        counts.set(item.type, index + 1)
        const box = mesh.geometry.boundingBox ?? (mesh.geometry.computeBoundingBox(), mesh.geometry.boundingBox!)
        // Rest each silhouette on the terrain; the tiny motion is only a soft idle lift.
        this.dummy.position.set(item.x, item.y - box.min.y + 0.012 + bob, item.z)
        this.dummy.rotation.set(0, item.bob * 0.25, 0)
        this.dummy.scale.setScalar(1)
        this.dummy.updateMatrix()
        mesh.setMatrixAt(index, this.dummy.matrix)
      }
      color.set(def.color)
      this.dummy.position.set(item.x, item.y + 0.045, item.z)
      this.dummy.rotation.set(0, 0, 0)
      this.dummy.scale.setScalar(1)
      this.dummy.updateMatrix()
      this.rings.setMatrixAt(ringIndex, this.dummy.matrix)
      this.rings.setColorAt(ringIndex, color)
      ringIndex += 1
    }
    for (const [type, mesh] of this.models) {
      mesh.count = type === 'glider' && this.gliderModelMeshes.length ? 0 : counts.get(type) ?? 0
      mesh.instanceMatrix.needsUpdate = true
    }
    for (const mesh of this.gliderModelMeshes) {
      mesh.count = gliderIndex
      mesh.instanceMatrix.needsUpdate = true
    }
    this.rings.count = ringIndex
    this.rings.instanceMatrix.needsUpdate = true
    if (this.rings.instanceColor) this.rings.instanceColor.needsUpdate = true
  }

  /** Weapon stats for HUD pickup labels. */
  label(item: LootItem): string {
    if (item.type in WEAPONS) return WEAPONS[item.type as WeaponId].name
    if (item.type === 'glider') return 'PLANADOR'
    if (item.type === 'ice_wall') return 'PAREDE DE GELO'
    return ITEMS[item.type].name
  }
}
