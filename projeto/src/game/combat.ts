import * as THREE from 'three'
import type { Island } from './island'

/** Anything a bullet can hit: the player and every bot share this shape. */
export type CombatTarget = {
  id: number
  x: number
  y: number
  z: number
  height: number
  radius: number
  alive: boolean
}

export type ShotHit = {
  kind: 'character' | 'world'
  targetId: number
  point: THREE.Vector3
  normal: THREE.Vector3
  distance: number
  head: boolean
}

/** Closest points between a ray and a segment; returns the distance and the ray parameter. */
function raySegment(o: THREE.Vector3, d: THREE.Vector3, maxT: number, a: THREE.Vector3, b: THREE.Vector3): { dist: number; t: number } {
  const u = new THREE.Vector3().subVectors(b, a)
  const w0 = new THREE.Vector3().subVectors(o, a)
  const aa = u.dot(u)
  const bb = u.dot(d)
  const cc = d.dot(d)
  const dd = u.dot(w0)
  const ee = d.dot(w0)
  const denom = aa * cc - bb * bb
  let sc: number
  let tc: number
  if (Math.abs(denom) < 1e-8) {
    // Parallel lines: begin at the segment point nearest the ray origin.
    sc = dd / Math.max(1e-8, aa)
  } else {
    // Unconstrained closest points for origin + d*t and A + u*s.
    // The former signs were reversed, pushing forward body shots behind t=0.
    sc = (cc * dd - bb * ee) / denom
  }
  sc = Math.max(0, Math.min(1, sc))
  tc = Math.max(0, Math.min(maxT, (bb * sc - ee) / Math.max(1e-8, cc)))
  // Re-project after each constraint; this handles segment endpoints and t=0.
  sc = Math.max(0, Math.min(1, (dd + bb * tc) / Math.max(1e-8, aa)))
  tc = Math.max(0, Math.min(maxT, (bb * sc - ee) / Math.max(1e-8, cc)))
  const p1 = new THREE.Vector3().copy(a).addScaledVector(u, sc)
  const p2 = new THREE.Vector3().copy(o).addScaledVector(d, tc)
  return { dist: p1.distanceTo(p2), t: tc }
}

function raySphere(o: THREE.Vector3, d: THREE.Vector3, maxT: number, center: THREE.Vector3, radius: number): number | null {
  const oc = new THREE.Vector3().subVectors(o, center)
  const b = oc.dot(d)
  const c = oc.dot(oc) - radius * radius
  const disc = b * b - c
  if (disc < 0) return null
  const t = -b - Math.sqrt(disc)
  if (t > 0 && t < maxT) return t
  return null
}

/**
 * One hitscan bullet: nearest character hit (head sphere first, then body capsule) against the
 * world geometry. Walls always win when they are closer.
 */
export function castShot(
  island: Island,
  origin: THREE.Vector3,
  dir: THREE.Vector3,
  range: number,
  targets: CombatTarget[],
  skipId = -1,
  ignoreWorld = false,
): ShotHit | null {
  const world = ignoreWorld ? null : island.raycast(origin, dir, range, Math.max(2, range / 90))
  const worldDist = world ? world.distance : range
  let best: ShotHit | null = world
    ? { kind: 'world', targetId: -1, point: world.point, normal: world.normal, distance: world.distance, head: false }
    : null
  const headCenter = new THREE.Vector3()
  const a = new THREE.Vector3()
  const b = new THREE.Vector3()
  for (const target of targets) {
    if (!target.alive || target.id === skipId) continue
    headCenter.set(target.x, target.y + target.height - 0.16, target.z)
    const headT = raySphere(origin, dir, Math.min(range, worldDist), headCenter, target.radius * 0.62)
    if (headT !== null && (!best || headT < best.distance)) {
      best = { kind: 'character', targetId: target.id, point: origin.clone().addScaledVector(dir, headT), normal: new THREE.Vector3(0, 0, 0), distance: headT, head: true }
      continue
    }
    a.set(target.x, target.y + 0.4, target.z)
    b.set(target.x, target.y + target.height - 0.35, target.z)
    const body = raySegment(origin, dir, Math.min(range, worldDist), a, b)
    if (body.dist < target.radius && (!best || body.t < best.distance)) {
      best = { kind: 'character', targetId: target.id, point: origin.clone().addScaledVector(dir, body.t), normal: new THREE.Vector3(0, 0, 0), distance: body.t, head: false }
    }
  }
  return best
}

/** Apply the cone spread to a direction (deterministic-ish, cheap). */
export function spreadDirection(dir: THREE.Vector3, spread: number, rng: () => number): THREE.Vector3 {
  if (spread <= 0) return dir.clone()
  const angle = rng() * Math.PI * 2
  const radius = Math.sqrt(rng()) * spread
  const right = new THREE.Vector3().crossVectors(dir, new THREE.Vector3(0, 1, 0))
  if (right.lengthSq() < 1e-5) right.set(1, 0, 0)
  right.normalize()
  const up = new THREE.Vector3().crossVectors(right, dir).normalize()
  return dir.clone().addScaledVector(right, Math.cos(angle) * radius).addScaledVector(up, Math.sin(angle) * radius).normalize()
}

/** Damage after armor soak, split between shield and health. */
export function applyDamage(target: { health: number; shield: number }, damage: number, armor: boolean): { health: number; shield: number; dead: boolean; dealt: number } {
  let remaining = damage
  let shield = target.shield
  let health = target.health
  if (armor && shield > 0) {
    const soaked = Math.min(shield, remaining * 0.55)
    shield -= soaked
    remaining -= soaked
  }
  health -= remaining
  return { health: Math.max(0, health), shield: Math.max(0, shield), dead: health <= 0, dealt: damage }
}
