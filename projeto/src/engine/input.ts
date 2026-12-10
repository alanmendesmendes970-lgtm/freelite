/**
 * Unified input for keyboard + mouse (pointer lock), gamepad and touch. Gameplay only reads
 * `move`, `look` and the action helpers, never raw keys.
 */
export type Action =
  | 'jump' | 'sprint' | 'crouch' | 'reload' | 'swap' | 'use' | 'grenade' | 'interact'
  | 'pause' | 'confirm' | 'back' | 'fire' | 'aim' | 'katana' | 'emote'
export type InputMethod = 'keyboard' | 'gamepad' | 'touch'

const KEY_BINDINGS: Record<Action, string[]> = {
  jump: ['Space'],
  sprint: ['ShiftLeft', 'ShiftRight'],
  crouch: ['ControlLeft', 'KeyC'],
  reload: ['KeyR'],
  swap: ['KeyQ'],
  // H opens the in-game hacker panel; keep healing on a separate keyboard key.
  use: ['KeyU'],
  grenade: ['KeyG'],
  interact: ['KeyE'],
  pause: ['Escape', 'KeyP'],
  confirm: ['Enter', 'NumpadEnter'],
  back: [],
  fire: [],
  aim: [],
  katana: ['KeyV'],
  emote: ['KeyB'],
}
const MOVE_KEYS = { up: ['KeyW', 'ArrowUp'], down: ['KeyS', 'ArrowDown'], left: ['KeyA', 'ArrowLeft'], right: ['KeyD', 'ArrowRight'] }
// Standard mapping: A=0, B=1, X=2, Y=3, LB=4, RB=5, LT=6, RT=7, Start=9, L3=10, R3=11.
const PAD_BINDINGS: Record<Action, number[]> = {
  jump: [0], sprint: [10], crouch: [11], reload: [2], swap: [3], use: [4], grenade: [5], interact: [3],
  pause: [9], confirm: [0], back: [1], fire: [7], aim: [6], katana: [], emote: [],
}

export class Input {
  /** Movement intent in [-1, 1]: x = strafe right, y = forward. */
  readonly move = { x: 0, y: 0 }
  /** Camera look delta accumulated since the last `takeLook()` (pre-sensitivity). */
  readonly look = { x: 0, y: 0 }
  method: InputMethod = 'keyboard'
  /** Legacy multiplier kept as a baseline for saves created before percentage settings. */
  sensitivity = 1
  /** Percentage scale for all camera look input (100 = unchanged). */
  generalSensitivity = 100
  /** Active ADS category percentage; main selects this from the equipped weapon's zoom. */
  aimSensitivity = 100
  invertY = false
  /** True while a mouse/gamepad/touch fire input is held. */
  firing = false

  private keys = new Set<string>()
  private held_ = new Set<Action>()
  private pressed_ = new Set<Action>()
  private touchMove = { x: 0, y: 0 }
  private touchButtons = new Set<Action>()
  private autoSprint_ = false
  private padPrev: boolean[] = []
  private padIndex = -1
  private padId = ''
  private listeners: Array<() => void> = []
  private mouseFire = false
  private mouseAim = false

  constructor(private readonly canvas: HTMLCanvasElement) {
    const on = <K extends keyof WindowEventMap>(target: Window | HTMLElement | Document, type: K, fn: (e: WindowEventMap[K]) => void, opts?: AddEventListenerOptions) => {
      target.addEventListener(type, fn as EventListener, opts)
      this.listeners.push(() => target.removeEventListener(type, fn as EventListener, opts))
    }
    on(window, 'keydown', e => {
      if (e.repeat) return
      this.keys.add(e.code)
      this.method = 'keyboard'
      for (const [action, codes] of Object.entries(KEY_BINDINGS) as [Action, string[]][]) {
        if (codes.includes(e.code)) this.pressed_.add(action)
      }
      const typing = (e.target as HTMLElement | null)?.matches?.('input, textarea')
      if (!typing && (e.code === 'Space' || e.code.startsWith('Arrow'))) e.preventDefault()
    })
    on(window, 'keyup', e => this.keys.delete(e.code))
    on(window, 'blur', () => {
      this.keys.clear()
      this.mouseFire = false
      this.mouseAim = false
    })
    on(window, 'gamepaddisconnected', e => {
      if (e.gamepad.index === this.padIndex) this.resetPad()
    })
    on(document, 'mousedown', e => {
      if (document.pointerLockElement !== this.canvas) return
      if (e.button === 0) {
        this.mouseFire = true
        this.pressed_.add('fire')
      }
      if (e.button === 2) this.mouseAim = true
    })
    on(document, 'mouseup', e => {
      if (e.button === 0) this.mouseFire = false
      if (e.button === 2) this.mouseAim = false
    })
    on(window, 'contextmenu', e => {
      if (document.pointerLockElement === this.canvas) e.preventDefault()
    })
    on(window, 'mousemove', e => {
      if (document.pointerLockElement !== this.canvas) return
      this.look.x += e.movementX * 0.0022
      this.look.y += e.movementY * 0.0022
    })
  }

  lockPointer(): void {
    if (this.method !== 'touch' && document.pointerLockElement !== this.canvas) {
      this.canvas.requestPointerLock?.()?.catch?.(() => undefined)
    }
  }

  unlockPointer(): void {
    if (document.pointerLockElement) document.exitPointerLock()
  }

  setTouchMove(x: number, y: number): void {
    this.method = 'touch'
    // Stick intent is normalized, independent of the joystick's on-screen pixel size.
    this.touchMove.x = Number.isFinite(x) ? Math.max(-1, Math.min(1, x)) : 0
    this.touchMove.y = Number.isFinite(y) ? Math.max(-1, Math.min(1, y)) : 0
  }

  get autoSprintEnabled(): boolean {
    return this.autoSprint_
  }

  toggleAutoSprint(): boolean {
    this.autoSprint_ = !this.autoSprint_
    return this.autoSprint_
  }

  addTouchLook(dx: number, dy: number): void {
    this.method = 'touch'
    this.look.x += dx * 0.005
    this.look.y += dy * 0.005
  }

  setTouchButton(action: Action, down: boolean): void {
    this.method = 'touch'
    if (down && !this.touchButtons.has(action)) this.pressed_.add(action)
    if (down) this.touchButtons.add(action)
    else this.touchButtons.delete(action)
  }

  private resetPad(): void {
    this.padPrev = []
    this.padIndex = -1
    this.padId = ''
  }

  /** Sample once per rendered frame. */
  update(frameSeconds = 1 / 60): void {
    const k = (codes: string[]) => codes.some(code => this.keys.has(code))
    let x = (k(MOVE_KEYS.right) ? 1 : 0) - (k(MOVE_KEYS.left) ? 1 : 0)
    let y = (k(MOVE_KEYS.up) ? 1 : 0) - (k(MOVE_KEYS.down) ? 1 : 0)
    this.held_.clear()
    for (const [action, codes] of Object.entries(KEY_BINDINGS) as [Action, string[]][]) {
      if (k(codes)) this.held_.add(action)
    }
    for (const action of this.touchButtons) this.held_.add(action)
    if (this.autoSprint_) this.held_.add('sprint')
    if (this.touchMove.x !== 0 || this.touchMove.y !== 0) {
      x = this.touchMove.x
      y = this.touchMove.y
    }
    if (this.mouseFire) this.held_.add('fire')
    if (this.mouseAim) this.held_.add('aim')
    const pad = navigator.getGamepads?.().find(p => p && p.connected)
    if (pad) {
      if (pad.index !== this.padIndex || pad.id !== this.padId) this.padPrev = []
      this.padIndex = pad.index
      this.padId = pad.id
      const dead = (v: number) => (Math.abs(v) < 0.18 ? 0 : v)
      const lx = dead(pad.axes[0] ?? 0)
      const ly = dead(pad.axes[1] ?? 0)
      const rx = dead(pad.axes[2] ?? 0)
      const ry = dead(pad.axes[3] ?? 0)
      const padActive = lx !== 0 || ly !== 0 || rx !== 0 || ry !== 0 || pad.buttons.some(b => b.pressed)
      if (padActive) this.method = 'gamepad'
      const dx = (pad.buttons[15]?.pressed ? 1 : 0) - (pad.buttons[14]?.pressed ? 1 : 0)
      const dy = (pad.buttons[12]?.pressed ? 1 : 0) - (pad.buttons[13]?.pressed ? 1 : 0)
      if (lx !== 0 || ly !== 0 || dx !== 0 || dy !== 0) {
        x = dx || lx
        y = dy || -ly
      }
      this.look.x += rx * 2.7 * frameSeconds
      this.look.y += ry * 2.7 * frameSeconds
      for (const [action, buttons] of Object.entries(PAD_BINDINGS) as [Action, number[]][]) {
        if (buttons.some(i => pad.buttons[i]?.pressed)) this.held_.add(action)
        if (buttons.some(i => pad.buttons[i]?.pressed && !this.padPrev[i])) this.pressed_.add(action)
      }
      this.padPrev = pad.buttons.map(b => b.pressed)
    } else this.resetPad()
    const len = Math.hypot(x, y)
    this.move.x = len > 1 ? x / len : x
    this.move.y = len > 1 ? y / len : y
    this.firing = this.held_.has('fire')
  }

  held(action: Action): boolean {
    return this.held_.has(action)
  }

  pressed(action: Action): boolean {
    return this.pressed_.has(action)
  }

  /** Read and clear a press (safe inside fixed simulation steps). */
  consume(action: Action): boolean {
    return this.pressed_.delete(action)
  }

  takeLook(): { x: number; y: number } {
    const scale = this.sensitivity * (this.generalSensitivity / 100) * (this.aimSensitivity / 100)
    const out = { x: this.look.x * scale, y: this.look.y * scale * (this.invertY ? -1 : 1) }
    this.look.x = 0
    this.look.y = 0
    return out
  }

  endFrame(): void {
    this.pressed_.clear()
  }

  dispose(): void {
    for (const off of this.listeners) off()
    this.listeners = []
  }
}
