export type RankingMode = 'br' | 'cs'
export type RankingTier = 'Bronze' | 'Prata' | 'Ouro' | 'Platina' | 'Diamante' | 'Mestre' | 'Desafiante'

export interface RankPosition {
  mode: RankingMode
  tier: RankingTier
  division: number | null
  points: number
  label: string
  progress: number
  nextAt: number | null
}

export interface MatchPerformance {
  /** Final placement (1 = winner); ignored if omitted. */
  placement?: number
  kills?: number
  assists?: number
  /** Best uninterrupted elimination combo in the match. */
  combination?: number
  survivalSeconds?: number
  won?: boolean
}

export interface RankingReward {
  points: number
  stars: number
  bonusStars: number
  tokens: number
  reason: string[]
}

export interface RankingProfile {
  schemaVersion: 1
  brPoints: number
  /** Total stars: 3 per tier for Bronze–Diamond, then Mestre and Desafiante. */
  csStars: number
  csWinStreak: number
  matchesPlayed: number
  localTokens: number
  /** Stable tier ids, awarded once when reaching a new tier. */
  unlockedBadges: string[]
  updatedAt: number
}

export interface MatchRankingResult {
  mode: RankingMode
  before: RankPosition
  after: RankPosition
  performance: MatchPerformance
  reward: RankingReward
  profile: RankingProfile
  promoted: boolean
  demoted: boolean
}

export interface RankingStorage {
  getItem(key: string): string | null
  setItem(key: string, value: string): void
}

export const RANKING_STORAGE_KEY = 'freelite.ranking.v1'
export const RANKING_SCHEMA_VERSION = 1
export const BR_POINTS_PER_DIVISION = 100
export const CS_STARS_PER_TIER = 3
export const RANKING_MAX_SAFE_VALUE = 1_000_000_000

const TIERS: readonly { tier: RankingTier; divisions: number }[] = [
  { tier: 'Bronze', divisions: 3 },
  { tier: 'Prata', divisions: 3 },
  { tier: 'Ouro', divisions: 4 },
  { tier: 'Platina', divisions: 4 },
  { tier: 'Diamante', divisions: 4 },
  { tier: 'Mestre', divisions: 0 },
  { tier: 'Desafiante', divisions: 0 },
]

const BR_THRESHOLDS: readonly number[] = [0, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700, 1800, 1900, 2000, 2100, 2200]
const CS_TIER_STARTS: readonly number[] = [0, 3, 6, 10, 14, 18, 21]
const TOKEN_PER_MATCH = 10

export function createRankingProfile(now = Date.now()): RankingProfile {
  return {
    schemaVersion: RANKING_SCHEMA_VERSION,
    brPoints: 0,
    csStars: 0,
    csWinStreak: 0,
    matchesPlayed: 0,
    localTokens: 0,
    unlockedBadges: [],
    updatedAt: validInteger(now, 0),
  }
}

/** Returns a defensive copy; malformed or out-of-range data is rejected, not trusted. */
export function validateRankingProfile(value: unknown): RankingProfile | null {
  if (!isRecord(value) || value.schemaVersion !== RANKING_SCHEMA_VERSION) return null
  const integerFields = ['brPoints', 'csStars', 'csWinStreak', 'matchesPlayed', 'localTokens', 'updatedAt'] as const
  for (const field of integerFields) {
    if (!Number.isSafeInteger(value[field]) || (value[field] as number) < 0 || (value[field] as number) > RANKING_MAX_SAFE_VALUE) return null
  }
  if (!Array.isArray(value.unlockedBadges) || value.unlockedBadges.length > 100) return null
  const badges = value.unlockedBadges
  if (!badges.every((badge): badge is string => typeof badge === 'string' && /^[a-z]+(?:-[a-z]+)*$/.test(badge))) return null
  return {
    schemaVersion: RANKING_SCHEMA_VERSION,
    brPoints: value.brPoints as number,
    csStars: value.csStars as number,
    csWinStreak: value.csWinStreak as number,
    matchesPlayed: value.matchesPlayed as number,
    localTokens: value.localTokens as number,
    unlockedBadges: [...new Set(badges)],
    updatedAt: value.updatedAt as number,
  }
}

export function loadRankingProfile(storage?: RankingStorage | null, key = RANKING_STORAGE_KEY): RankingProfile {
  const fallback = createRankingProfile()
  if (!storage) return fallback
  try {
    const raw = storage.getItem(key)
    if (!raw) return fallback
    const parsed: unknown = JSON.parse(raw)
    return validateRankingProfile(parsed) ?? fallback
  } catch {
    return fallback
  }
}

/** Returns false on quota/security errors; callers may continue the session in memory. */
export function saveRankingProfile(profile: unknown, storage?: RankingStorage | null, key = RANKING_STORAGE_KEY): boolean {
  if (!storage) return false
  const safeProfile = validateRankingProfile(profile)
  if (!safeProfile) return false
  try {
    storage.setItem(key, JSON.stringify(safeProfile))
    return true
  } catch {
    return false
  }
}

export function getRankPosition(mode: RankingMode, value: number): RankPosition {
  const points = validInteger(value, 0)
  if (mode === 'cs') {
    const tierIndex = greatestThresholdIndex(points, CS_TIER_STARTS)
    const { tier } = TIERS[tierIndex]!
    const starsWithinTier = points - CS_TIER_STARTS[tierIndex]!
    const divisions = TIERS[tierIndex]!.divisions
    const hasNextTier = tierIndex < TIERS.length - 1
    return {
      mode,
      tier,
      division: divisions > 0 ? Math.min(starsWithinTier + 1, divisions) : null,
      points,
      label: divisions > 0 ? `${tier} ${roman(Math.min(starsWithinTier + 1, divisions))}` : tier,
      progress: !hasNextTier ? 1 : divisions ? 0 : starsWithinTier / (CS_TIER_STARTS[tierIndex + 1]! - CS_TIER_STARTS[tierIndex]!),
      nextAt: !hasNextTier ? null : divisions ? points + 1 : CS_TIER_STARTS[tierIndex + 1]!,
    }
  }

  const tierIndex = greatestThresholdIndex(points, BR_THRESHOLDS)
  const start = BR_THRESHOLDS[tierIndex]!
  const tier = tierForBrThresholdIndex(tierIndex)
  const division = brDivisionAt(tierIndex)
  const nextAt = tierIndex < BR_THRESHOLDS.length - 1 ? BR_THRESHOLDS[tierIndex + 1]! : null
  return {
    mode,
    tier,
    division,
    points,
    label: division === null ? tier : `${tier} ${roman(division)}`,
    progress: nextAt === null ? 1 : (points - start) / (nextAt - start),
    nextAt,
  }
}

/** BR rewards: placement (1st 60, top 5 35, top 10 20, otherwise 5) + 20 per kill + 5 per assist. */
export function calculateBrPoints(performance: MatchPerformance): number {
  const placement = positiveInteger(performance.placement, 0)
  const placementPoints = placement === 1 ? 60 : placement > 0 && placement <= 5 ? 35 : placement > 0 && placement <= 10 ? 20 : 5
  const kills = Math.min(100, positiveInteger(performance.kills, 0))
  const assists = Math.min(100, positiveInteger(performance.assists, 0))
  return placementPoints + kills * 20 + assists * 5
}

/** CS: a win grants one star, a loss costs one; up to two extra stars for match feats. */
export function calculateCsStars(performance: MatchPerformance, currentWinStreak = 0): RankingReward {
  const reasons: string[] = []
  const base = performance.won ? 1 : -1
  if (performance.won) reasons.push('Vitória: +1 estrela')
  else reasons.push('Derrota: −1 estrela')

  const kills = positiveInteger(performance.kills, 0)
  const combination = positiveInteger(performance.combination, 0)
  const placement = positiveInteger(performance.placement, 0)
  let bonusStars = 0
  if (performance.won && (kills >= 5 || placement === 1)) {
    bonusStars++
    reasons.push(kills >= 5 ? 'Desempenho (5+ eliminações): +1 estrela extra' : '1º lugar: +1 estrela extra')
  }
  if (performance.won && combination >= 3 && bonusStars < 2) {
    bonusStars++
    reasons.push('Combinação (3+ eliminações): +1 estrela extra')
  }
  if (performance.won && currentWinStreak >= 2 && bonusStars < 2) {
    bonusStars++
    reasons.push('Sequência de 3+ vitórias: +1 estrela extra')
  }
  const stars = base + bonusStars
  const tokens = TOKEN_PER_MATCH + (performance.won ? 10 : 0) + (bonusStars * 5)
  return { points: 0, stars, bonusStars, tokens, reason: reasons }
}

export function applyRankingMatch(
  profile: RankingProfile,
  mode: RankingMode,
  performance: MatchPerformance,
  now = Date.now(),
): MatchRankingResult {
  const safe = validateRankingProfile(profile) ?? createRankingProfile(now)
  const streakBefore = safe.csWinStreak
  const before = getRankPosition(mode, mode === 'br' ? safe.brPoints : safe.csStars)
  const next: RankingProfile = { ...safe, unlockedBadges: [...safe.unlockedBadges] }
  let reward: RankingReward

  if (mode === 'br') {
    const points = calculateBrPoints(performance)
    reward = { points, stars: 0, bonusStars: 0, tokens: TOKEN_PER_MATCH + (performance.won ? 10 : 0), reason: [`Partida: +${points} pontos`] }
    next.brPoints = Math.min(RANKING_MAX_SAFE_VALUE, next.brPoints + points)
  } else {
    reward = calculateCsStars(performance, streakBefore)
    next.csStars = Math.max(0, Math.min(RANKING_MAX_SAFE_VALUE, next.csStars + reward.stars))
  }
  next.localTokens = Math.min(RANKING_MAX_SAFE_VALUE, next.localTokens + reward.tokens)
  next.matchesPlayed = Math.min(RANKING_MAX_SAFE_VALUE, next.matchesPlayed + 1)
  if (mode === 'cs') next.csWinStreak = performance.won ? Math.min(RANKING_MAX_SAFE_VALUE, next.csWinStreak + 1) : 0
  next.updatedAt = validInteger(now, 0)

  const after = getRankPosition(mode, mode === 'br' ? next.brPoints : next.csStars)
  const badge = tierBadgeId(mode, after.tier)
  const newlyUnlocked = !next.unlockedBadges.includes(badge) && rankOrder(after.tier) > rankOrder(before.tier)
  if (newlyUnlocked) next.unlockedBadges.push(badge)
  const resultReward = newlyUnlocked
    ? { ...reward, tokens: reward.tokens + 25, reason: [...reward.reason, `Insígnia ${after.tier}: +25 fichas locais`] }
    : reward
  if (newlyUnlocked) next.localTokens = Math.min(RANKING_MAX_SAFE_VALUE, next.localTokens + 25)

  return {
    mode,
    before,
    after,
    performance: { ...performance },
    reward: resultReward,
    profile: next,
    promoted: rankOrder(after.tier) > rankOrder(before.tier) || (after.tier === before.tier && (after.division ?? 0) > (before.division ?? 0)),
    demoted: rankOrder(after.tier) < rankOrder(before.tier) || (after.tier === before.tier && (after.division ?? 0) < (before.division ?? 0)),
  }
}

export function persistRankingMatch(result: MatchRankingResult, storage?: RankingStorage | null): boolean {
  return saveRankingProfile(result.profile, storage)
}

function greatestThresholdIndex(value: number, thresholds: readonly number[]): number {
  let index = 0
  for (let i = 1; i < thresholds.length; i++) if (value >= thresholds[i]!) index = i
  return index
}

function tierForBrThresholdIndex(index: number): RankingTier {
  if (index < 3) return 'Bronze'
  if (index < 6) return 'Prata'
  if (index < 10) return 'Ouro'
  if (index < 14) return 'Platina'
  if (index < 18) return 'Diamante'
  if (index < 21) return 'Mestre'
  return 'Desafiante'
}

function brDivisionAt(index: number): number | null {
  if (index < 3) return index + 1
  if (index < 6) return index - 2
  if (index < 10) return index - 5
  if (index < 14) return index - 9
  if (index < 18) return index - 13
  return null
}

function tierBadgeId(mode: RankingMode, tier: RankingTier): string {
  return `${mode}-${tier.toLowerCase()}`
}

function rankOrder(tier: RankingTier): number {
  return TIERS.findIndex(entry => entry.tier === tier)
}

function roman(value: number): string {
  return ['I', 'II', 'III', 'IV'][value - 1] ?? 'I'
}

function validInteger(value: number, fallback: number): number {
  return Number.isFinite(value) ? Math.max(0, Math.min(RANKING_MAX_SAFE_VALUE, Math.floor(value))) : fallback
}

function positiveInteger(value: number | undefined, fallback: number): number {
  return Number.isFinite(value) ? Math.max(0, Math.min(RANKING_MAX_SAFE_VALUE, Math.floor(value!))) : fallback
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}
