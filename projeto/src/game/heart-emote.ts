import * as THREE from 'three'

export const HEART_EMOTE_DURATION = 2.5

const HEART_SHAPE = new THREE.Shape()
HEART_SHAPE.moveTo(0, -0.48)
HEART_SHAPE.bezierCurveTo(-0.16, -0.34, -0.57, -0.02, -0.55, 0.27)
HEART_SHAPE.bezierCurveTo(-0.53, 0.66, -0.05, 0.65, 0, 0.34)
HEART_SHAPE.bezierCurveTo(0.05, 0.65, 0.53, 0.66, 0.55, 0.27)
HEART_SHAPE.bezierCurveTo(0.57, -0.02, 0.16, -0.34, 0, -0.48)

const PINK = '#ff39d2'
const GLOW = '#ff83ed'
const WHITE_PINK = '#ffe0fa'

function material(color: string, opacity: number): THREE.MeshBasicMaterial {
  return new THREE.MeshBasicMaterial({
    color,
    transparent: true,
    opacity,
    depthWrite: false,
    side: THREE.DoubleSide,
    toneMapped: false,
  })
}

function heartMesh(name: string, scale: number, color: string, opacity: number, depth = 0.055): THREE.Mesh {
  const geometry = new THREE.ExtrudeGeometry(HEART_SHAPE, {
    depth,
    bevelEnabled: true,
    bevelSegments: 2,
    bevelSize: 0.025,
    bevelThickness: 0.025,
    curveSegments: 16,
  })
  geometry.translate(0, 0, -depth * 0.5)
  const mesh = new THREE.Mesh(geometry, material(color, opacity))
  mesh.name = name
  mesh.scale.setScalar(scale)
  mesh.renderOrder = 20
  mesh.frustumCulled = false
  return mesh
}

/** A reusable, pure-world-space visual. It creates no objects per frame or per activation. */
export class HeartEmoteEffect {
  readonly group = new THREE.Group()
  private readonly animated: THREE.Object3D[] = []
  private readonly sparkles: THREE.Mesh[] = []
  private readonly rings: THREE.Mesh[] = []
  private disposed = false

  constructor() {
    this.group.name = 'heart-emote-effect'
    this.group.visible = false

    const glow = heartMesh('heart-glow', 1.32, GLOW, 0.2, 0.02)
    glow.position.z = -0.12
    const outer = heartMesh('heart-pink', 1, PINK, 0.92)
    outer.position.z = -0.035
    const inner = heartMesh('heart-highlight', 0.78, '#ff72e4', 0.66, 0.03)
    inner.position.set(-0.025, 0.025, 0.035)
    const shine = heartMesh('heart-core-glow', 0.46, WHITE_PINK, 0.22, 0.018)
    shine.position.set(-0.11, 0.10, 0.075)
    this.group.add(glow, outer, inner, shine)
    this.animated.push(glow, outer, inner, shine)

    // Soft expanding circular waves echo the nested-heart trails in the reference.
    for (let i = 0; i < 3; i += 1) {
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(0.46, 0.485, 48),
        material(i === 1 ? WHITE_PINK : GLOW, 0.48),
      )
      ring.name = `heart-wave-${i + 1}`
      ring.position.z = -0.16 - i * 0.005
      ring.scale.set(0.74, 0.74, 1)
      ring.renderOrder = 19
      ring.frustumCulled = false
      this.group.add(ring)
      this.rings.push(ring)
    }

    const sparkleGeometry = new THREE.OctahedronGeometry(0.045, 0)
    for (let i = 0; i < 8; i += 1) {
      const sparkle = new THREE.Mesh(sparkleGeometry, material(i % 3 === 0 ? WHITE_PINK : GLOW, 0.9))
      sparkle.name = `heart-sparkle-${i + 1}`
      sparkle.userData.orbit = (i / 8) * Math.PI * 2
      sparkle.userData.radius = 0.68 + (i % 2) * 0.13
      sparkle.userData.lift = ((i % 3) - 1) * 0.12
      sparkle.renderOrder = 21
      sparkle.frustumCulled = false
      this.group.add(sparkle)
      this.sparkles.push(sparkle)
    }
  }

  /** Place the heart just toward the camera, then billboard it so the body cannot hide it. */
  update(elapsed: number | undefined, root: THREE.Object3D, cameraPosition?: THREE.Vector3): void {
    if (this.disposed) return
    if (elapsed === undefined || elapsed < 0 || elapsed >= HEART_EMOTE_DURATION) {
      this.group.visible = false
      return
    }
    this.group.visible = true
    root.updateMatrixWorld(true)

    const rootWorld = root.getWorldPosition(new THREE.Vector3())
    const towardCamera = cameraPosition
      ? new THREE.Vector3(cameraPosition.x - rootWorld.x, 0, cameraPosition.z - rootWorld.z)
      : new THREE.Vector3(0, 0, 1).applyQuaternion(root.getWorldQuaternion(new THREE.Quaternion()))
    if (towardCamera.lengthSq() < 1e-5) towardCamera.set(0, 0, 1)
    towardCamera.normalize()

    const worldAnchor = rootWorld.clone().add(new THREE.Vector3(0, 1.34, 0)).addScaledVector(towardCamera, 0.43)
    const inverseRoot = root.getWorldQuaternion(new THREE.Quaternion()).invert()
    this.group.position.copy(worldAnchor.sub(rootWorld).applyQuaternion(inverseRoot))
    const localFacing = towardCamera.clone().applyQuaternion(inverseRoot)
    this.group.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), localFacing)

    const t = elapsed / HEART_EMOTE_DURATION
    const appear = THREE.MathUtils.smoothstep(t, 0.02, 0.18)
    const disappear = 1 - THREE.MathUtils.smoothstep(t, 0.72, 1)
    const alpha = appear * disappear
    const grow = THREE.MathUtils.smoothstep(t, 0.02, 0.24)
    const pulse = 1 + 0.045 * Math.sin(elapsed * 8.5)
    const fadeScale = 1 + Math.max(0, t - 0.68) * 1.7
    this.group.scale.setScalar((0.08 + grow * 0.92) * pulse * fadeScale)

    const wavePhase = (elapsed * 0.9) % 1
    for (let i = 0; i < this.rings.length; i += 1) {
      const ring = this.rings[i]!
      const phase = (wavePhase + i / this.rings.length) % 1
      const swell = 0.72 + phase * 0.92
      ring.scale.set(swell, swell, 1)
      ;(ring.material as THREE.MeshBasicMaterial).opacity = alpha * (1 - phase) * 0.48
      ring.rotation.z = (i % 2 ? -1 : 1) * elapsed * 0.18
    }
    for (let i = 0; i < this.sparkles.length; i += 1) {
      const sparkle = this.sparkles[i]!
      const angle = sparkle.userData.orbit as number + elapsed * (i % 2 ? -0.58 : 0.58)
      const radius = sparkle.userData.radius as number
      sparkle.position.set(Math.cos(angle) * radius, Math.sin(angle) * radius * 0.82 + (sparkle.userData.lift as number), 0.04 + Math.sin(angle * 2) * 0.035)
      sparkle.rotation.set(elapsed * 1.2, angle, -elapsed * 0.8)
      sparkle.scale.setScalar(0.62 + (0.5 + 0.5 * Math.sin(elapsed * 9 + i)) * 0.68)
      ;(sparkle.material as THREE.MeshBasicMaterial).opacity = alpha * (0.48 + 0.48 * (0.5 + 0.5 * Math.sin(elapsed * 7 + i)))
    }
    for (const object of this.animated) {
      const mesh = object as THREE.Mesh
      if (mesh.material) (mesh.material as THREE.MeshBasicMaterial).opacity = alpha * (mesh.name === 'heart-pink' ? 0.92 : mesh.name === 'heart-highlight' ? 0.66 : mesh.name === 'heart-core-glow' ? 0.22 : 0.2)
    }
  }

  dispose(): void {
    if (this.disposed) return
    this.disposed = true
    this.group.traverse(object => {
      const mesh = object as THREE.Mesh
      if (!mesh.isMesh) return
      mesh.geometry.dispose()
      const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material]
      for (const item of materials) item.dispose()
    })
    this.group.clear()
    this.group.visible = false
  }
}

/** Smooth, finite arm blend: raised hands meet at the chest, then return to the live animation. */
export function heartEmotePoseWeight(elapsed: number | undefined): number {
  if (elapsed === undefined || elapsed < 0 || elapsed >= HEART_EMOTE_DURATION) return 0
  const raise = THREE.MathUtils.smoothstep(elapsed, 0.03, 0.34)
  const lower = 1 - THREE.MathUtils.smoothstep(elapsed, 1.85, 2.35)
  return raise * lower
}
