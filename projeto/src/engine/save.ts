import { CHARACTERS } from '../game/config'

export type Quality = 'low' | 'medium' | 'high'
export type TouchHudControl = { x: number; y: number; size: number }
export type TouchHudLayout = Partial<Record<'interact' | 'fire' | 'aim' | 'jump' | 'reload' | 'swap' | 'katana' | 'use' | 'grenade' | 'crouch' | 'sprint' | 'emote', TouchHudControl>>

export type SaveData = {
  version: 2
  coins: number
  owned: string[]
  character: string
  matches: number
  wins: number
  kills: number
  damage: number
  bestPlace: number
  musicVolume: number
  sfxVolume: number
  muted: boolean
  /** Legacy global multiplier retained to preserve existing saves and their feel. */
  sensitivity: number
  sensitivityGeneral: number
  sensitivityRedDot: number
  sensitivity2x: number
  sensitivity4x: number
  sensitivitySniper: number
  /** Touch camera sensitivity percentage, independent of desktop mouse input. */
  sensitivityTouch: number
  touchHud: TouchHudLayout
  invertY: boolean
  quality: Quality | 'ultra'
  reducedMotion: boolean
  tutorialDone: boolean
  /** Local-only onboarding identity and progression; no global account/UID. */
  profileNick: string
  profileComplete: boolean
  playStyle: 'nutella' | 'experiente' | 'veterano' | ''
  level: number
  xp: number
  diamonds: number
  heartEmoteOwned: boolean
  guidedMatchDone: boolean
}

// GitHub Pages sites share an origin, so the test build needs its own storage key.
export const SAVE_KEY = globalThis.location?.pathname.startsWith('/freelite-adv/')
  ? 'freelite-adv.save'
  : 'freelite.save'

const DEFAULT_CHARACTER = CHARACTERS[0].id
const ALL_IDS = new Set(CHARACTERS.map(c => c.id))

export function defaultSave(): SaveData {
  return {
    version: 2,
    coins: 500,
    owned: [DEFAULT_CHARACTER],
    character: DEFAULT_CHARACTER,
    matches: 0,
    wins: 0,
    kills: 0,
    damage: 0,
    bestPlace: 0,
    musicVolume: 0.55,
    sfxVolume: 0.8,
    muted: false,
    sensitivity: 1,
    sensitivityGeneral: 100,
    sensitivityRedDot: 90,
    sensitivity2x: 100,
    sensitivity4x: 100,
    sensitivitySniper: 50,
    sensitivityTouch: 100,
    touchHud: {},
    invertY: false,
    quality: 'high',
    reducedMotion: false,
    tutorialDone: false,
    profileNick: '',
    profileComplete: false,
    playStyle: '',
    level: 1,
    xp: 0,
    diamonds: 0,
    heartEmoteOwned: false,
    guidedMatchDone: false,
  }
}

const clamp01 = (v: unknown, fallback: number) => (typeof v === 'number' && Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : fallback)
const int = (v: unknown, fallback: number) => (typeof v === 'number' && Number.isFinite(v) ? Math.max(0, Math.floor(v)) : fallback)
const sensitivityPercent = (v: unknown, fallback: number) =>
  typeof v === 'number' && Number.isFinite(v) ? Math.round(Math.min(200, Math.max(0, v))) : fallback
const TOUCH_HUD_KEYS = ['interact', 'fire', 'aim', 'jump', 'reload', 'swap', 'katana', 'use', 'grenade', 'crouch', 'sprint', 'emote'] as const

function parseTouchHud(value: unknown): TouchHudLayout {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return {}
  const source = value as Record<string, unknown>
  const layout: TouchHudLayout = {}
  for (const key of TOUCH_HUD_KEYS) {
    const point = source[key]
    if (!point || typeof point !== 'object' || Array.isArray(point)) continue
    const control = point as Record<string, unknown>
    const valid = (n: unknown): n is number => typeof n === 'number' && Number.isFinite(n)
    if (!valid(control.x) || !valid(control.y) || !valid(control.size)) continue
    layout[key] = {
      x: Math.round(Math.min(100, Math.max(0, control.x)) * 10) / 10,
      y: Math.round(Math.min(100, Math.max(0, control.y)) * 10) / 10,
      size: Math.round(Math.min(300, Math.max(50, control.size))),
    }
  }
  return layout
}

/** Parse untrusted stored JSON into a valid SaveData (pure; unit tested). */
export function parseSave(raw: string | null): SaveData {
  const base = defaultSave()
  if (!raw) return base
  let data: Record<string, unknown>
  try {
    const parsed = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return base
    data = parsed as Record<string, unknown>
  } catch {
    return base
  }
  if (data.version !== 2) return base
  const owned = Array.isArray(data.owned) ? data.owned.filter((id): id is string => typeof id === 'string' && ALL_IDS.has(id)) : []
  if (!owned.includes(DEFAULT_CHARACTER)) owned.unshift(DEFAULT_CHARACTER)
  const character = typeof data.character === 'string' && owned.includes(data.character) ? data.character : DEFAULT_CHARACTER
  return {
    version: 2,
    coins: int(data.coins, base.coins),
    owned,
    character,
    matches: int(data.matches, 0),
    wins: int(data.wins, 0),
    kills: int(data.kills, 0),
    damage: int(data.damage, 0),
    bestPlace: int(data.bestPlace, 0),
    musicVolume: clamp01(data.musicVolume, base.musicVolume),
    sfxVolume: clamp01(data.sfxVolume, base.sfxVolume),
    muted: data.muted === true,
    sensitivity: typeof data.sensitivity === 'number' && Number.isFinite(data.sensitivity) && data.sensitivity >= 0.2 && data.sensitivity <= 3 ? data.sensitivity : base.sensitivity,
    sensitivityGeneral: sensitivityPercent(data.sensitivityGeneral, base.sensitivityGeneral),
    sensitivityRedDot: sensitivityPercent(data.sensitivityRedDot, base.sensitivityRedDot),
    sensitivity2x: sensitivityPercent(data.sensitivity2x, base.sensitivity2x),
    sensitivity4x: sensitivityPercent(data.sensitivity4x, base.sensitivity4x),
    sensitivitySniper: sensitivityPercent(data.sensitivitySniper, base.sensitivitySniper),
    sensitivityTouch: sensitivityPercent(data.sensitivityTouch, base.sensitivityTouch),
    touchHud: parseTouchHud(data.touchHud),
    invertY: data.invertY === true,
    quality: data.quality === 'low' || data.quality === 'medium' || data.quality === 'high' || data.quality === 'ultra' ? data.quality : base.quality,
    reducedMotion: data.reducedMotion === true,
    tutorialDone: data.tutorialDone === true,
    profileNick: typeof data.profileNick === 'string' ? data.profileNick.trim().slice(0, 20) : '',
    profileComplete: data.profileComplete === true,
    playStyle: data.playStyle === 'nutella' || data.playStyle === 'experiente' || data.playStyle === 'veterano' ? data.playStyle : '',
    level: Math.max(1, Math.min(100, int(data.level, 1))),
    xp: int(data.xp, 0),
    diamonds: int(data.diamonds, 0),
    heartEmoteOwned: data.heartEmoteOwned === true,
    guidedMatchDone: data.guidedMatchDone === true,
  }
}

export class SaveStore {
  data: SaveData

  constructor(private readonly storage: Pick<Storage, 'getItem' | 'setItem'> | undefined = globalThis.localStorage) {
    let raw: string | null = null
    try {
      raw = this.storage?.getItem(SAVE_KEY) ?? null
    } catch {
      raw = null
    }
    this.data = parseSave(raw)
  }

  update(patch: Partial<SaveData>): void {
    this.data = { ...this.data, ...patch }
    try {
      this.storage?.setItem(SAVE_KEY, JSON.stringify(this.data))
    } catch {
      // Private browsing or quota: the game keeps working with in-memory settings.
    }
  }
}
