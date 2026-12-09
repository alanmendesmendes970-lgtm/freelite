import { describe, expect, it } from 'vitest'
import {
  applyRankingMatch,
  calculateBrPoints,
  calculateCsStars,
  createRankingProfile,
  getRankPosition,
  loadRankingProfile,
  RANKING_STORAGE_KEY,
  saveRankingProfile,
  validateRankingProfile,
  type RankingStorage,
} from '../src/game/ranking'

function memoryStorage(initial: string | null = null): RankingStorage & { value: string | null; key: string | null } {
  return {
    value: initial,
    key: null,
    getItem(key) { this.key = key; return this.value },
    setItem(key, value) { this.key = key; this.value = value },
  }
}

describe('BR progression', () => {
  it.each([
    [0, 'Bronze I'], [100, 'Bronze II'], [200, 'Bronze III'], [300, 'Prata I'],
    [500, 'Prata III'], [600, 'Ouro I'], [900, 'Ouro IV'], [1000, 'Platina I'],
    [1300, 'Platina IV'], [1400, 'Diamante I'], [1700, 'Diamante IV'],
    [1800, 'Mestre'], [2100, 'Desafiante'], [2200, 'Desafiante'],
  ])('maps %i points to %s', (points, label) => {
    expect(getRankPosition('br', points).label).toBe(label)
  })

  it('awards placement, eliminations and assists, then reports promotion', () => {
    expect(calculateBrPoints({ placement: 1, kills: 2, assists: 1 })).toBe(105)
    const start = { ...createRankingProfile(1000), brPoints: 95 }
    const result = applyRankingMatch(start, 'br', { placement: 10 }, 2000)
    expect(result.before.label).toBe('Bronze I')
    expect(result.after.label).toBe('Bronze II')
    expect(result.promoted).toBe(true)
    expect(result.reward.points).toBe(20)
    expect(result.profile.updatedAt).toBe(2000)
  })

  it('caps invalid match stats safely', () => {
    expect(calculateBrPoints({ placement: Number.NaN, kills: -2, assists: Number.POSITIVE_INFINITY })).toBe(5)
  })
})

describe('CS stars and local rewards', () => {
  it('gives performance, combination and streak extras up to two', () => {
    const reward = calculateCsStars({ won: true, kills: 6, combination: 4 }, 2)
    expect(reward.stars).toBe(3)
    expect(reward.bonusStars).toBe(2)
    expect(reward.reason).toHaveLength(3)
    expect(calculateCsStars({ won: false, placement: 1, combination: 3 }).stars).toBe(-1)
  })

  it('moves through star divisions and drops safely on a loss', () => {
    expect(getRankPosition('cs', 2).label).toBe('Bronze III')
    expect(getRankPosition('cs', 3).label).toBe('Prata I')
    expect(getRankPosition('cs', 9).label).toBe('Ouro IV')
    expect(getRankPosition('cs', 13).label).toBe('Platina IV')
    expect(getRankPosition('cs', 17).label).toBe('Diamante IV')
    expect(getRankPosition('cs', 18).label).toBe('Mestre')
    expect(getRankPosition('cs', 21).label).toBe('Desafiante')
    const start = { ...createRankingProfile(), csStars: 3 }
    const result = applyRankingMatch(start, 'cs', { won: false }, 10)
    expect(result.after.label).toBe('Bronze III')
    expect(result.demoted).toBe(true)
    const atFloor = applyRankingMatch(createRankingProfile(), 'cs', { won: false })
    expect(atFloor.profile.csStars).toBe(0)
  })

  it('tracks win streak and awards a one-time tier badge bonus', () => {
    let profile = { ...createRankingProfile(), csStars: 2, csWinStreak: 2 }
    const result = applyRankingMatch(profile, 'cs', { won: true }, 20)
    profile = result.profile
    expect(result.after.label).toBe('Prata II')
    expect(result.reward.reason).toContain('Sequência de 3+ vitórias: +1 estrela extra')
    expect(profile.unlockedBadges).toContain('cs-prata')
    expect(result.reward.tokens).toBeGreaterThan(0)
  })
})

describe('safe local persistence', () => {
  it('round-trips a profile defensively under the namespaced versioned key', () => {
    const storage = memoryStorage()
    const profile = { ...createRankingProfile(123), brPoints: 400, localTokens: 35, unlockedBadges: ['br-prata'] }
    expect(saveRankingProfile(profile, storage)).toBe(true)
    expect(JSON.parse(storage.value!).schemaVersion).toBe(1)
    expect(storage.key).toBe(RANKING_STORAGE_KEY)
    expect(loadRankingProfile(storage)).toEqual(profile)
    const loaded = loadRankingProfile(storage)
    loaded.unlockedBadges.push('mutated')
    expect(loadRankingProfile(storage).unlockedBadges).toEqual(['br-prata'])
  })

  it('falls back to a clean profile for corrupt, legacy, hostile or out-of-range data', () => {
    expect(loadRankingProfile(memoryStorage('{bad')).brPoints).toBe(0)
    expect(loadRankingProfile(memoryStorage(JSON.stringify({ schemaVersion: 99 }))).csStars).toBe(0)
    expect(validateRankingProfile({ ...createRankingProfile(), brPoints: -10 })).toBeNull()
    expect(validateRankingProfile({ ...createRankingProfile(), unlockedBadges: ['<script>'] })).toBeNull()
    expect(validateRankingProfile({ ...createRankingProfile(), csStars: Number.MAX_SAFE_INTEGER })).toBeNull()
    expect(saveRankingProfile({ nope: true }, memoryStorage())).toBe(false)
  })

  it('survives unavailable or quota-limited storage without throwing', () => {
    const throwing = { getItem() { throw new Error('blocked') }, setItem() { throw new Error('quota') } }
    expect(loadRankingProfile(throwing).matchesPlayed).toBe(0)
    expect(saveRankingProfile(createRankingProfile(), throwing)).toBe(false)
    expect(saveRankingProfile(createRankingProfile(), null)).toBe(false)
  })
})
