import './styles/main.css'
import { Audio } from './engine/audio'
import { Input } from './engine/input'
import { GameLoop } from './engine/loop'
import { Renderer, suggestQuality } from './engine/renderer'
import { SAVE_KEY, SaveStore, type SaveData } from './engine/save'
import { loadCharacterModel } from './game/characters'
import { CHARACTER_BY_ID } from './game/config'
import { CONTRA_SHOP, type ContraShopWeapon } from './game/contra-shop'
import { Hud } from './game/hud'
import { createKillEffect } from './game/kill-effect'
import { Match } from './game/match'
import { MenuScene } from './game/menu-scene'
import { applyGameMatch, loadRankingProfile, saveRankingProfile, getRankPosition, type MatchRankingResult } from './game/ranking'
import { mountRankingResult } from './ui/ranking-result'
import { TouchControls } from './ui/touch'
import { HackerPanel } from './ui/hacker-panel'
import { Ui } from './ui/ui'

type Mode = 'menu' | 'match' | 'training'
type PlayMode = 'ranked' | 'training' | 'contra-squad'

/** Textured, animated soldier bundled from the project's pinned GLB asset. */
// Keep the skinned, textured soldier and its animations bundled with the game so
// loading the character works on standalone/offline builds too.
const CHARACTER_MODEL = './assets/models/character_soldier_anim.glb'

async function boot(): Promise<void> {
  const canvas = document.querySelector<HTMLCanvasElement>('#game')!
  const firstRun = safeGet(SAVE_KEY) === null
  const save = new SaveStore()
  const input = new Input(canvas)
  const audio = new Audio()
  let mode: Mode = 'menu'
  let playMode: PlayMode = 'ranked'
  let storage: Storage | null = null
  try { storage = window.localStorage } catch { /* local progress remains in memory */ }
  let rankingProfile = loadRankingProfile(storage)
  let pendingRanking: MatchRankingResult | null = null
  let startingMatch = false
  const rankingView = mountRankingResult(document.body)
  const isPlaying = () => mode === 'match' || mode === 'training'
  let lockLostAt = 0
  let match: Match | null = null
  let applyRendererQuality: (quality: SaveData['quality']) => void = () => undefined

  const applySettings = (d: SaveData) => {
    input.sensitivity = d.sensitivity
    input.generalSensitivity = d.sensitivityGeneral
    input.invertY = d.invertY
    audio.setVolumes(d.musicVolume, d.sfxVolume, d.muted)
    match?.setReducedMotion(d.reducedMotion)
  }

  const ui = new Ui(save, audio, input, {
    play: () => startMatch('ranked'),
    training: () => startMatch('training'),
    contraSquad: () => startMatch('contra-squad'),
    restart: () => startMatch(playMode),
    resume: () => resumeMatch(),
    quit: () => quitToMenu(),
    buy: id => {
      const def = CHARACTER_BY_ID.get(id)
      if (!def || save.data.owned.includes(id)) return
      if (save.data.coins < def.price) {
        ui.toast('MOEDAS INSUFICIENTES')
        audio.play('lose')
        return
      }
      save.update({ coins: save.data.coins - def.price, owned: [...save.data.owned, id], character: id })
      menu?.setCharacter(id)
      ui.renderCharacters()
      ui.toast(`${def.name} DESBLOQUEADO`)
      audio.play('win')
    },
    equip: id => {
      if (!save.data.owned.includes(id)) return
      save.update({ character: id })
      menu?.setCharacter(id)
      ui.renderCharacters()
      ui.toast(`${CHARACTER_BY_ID.get(id)?.name ?? ''} EQUIPADO`)
      audio.play('pickup')
    },
    settings: patch => {
      save.update(patch)
      applySettings(save.data)
      if (patch.quality !== undefined) {
        if (match) {
          match.setQuality(patch.quality === 'ultra' ? 'high' : patch.quality)
          if (patch.quality === 'ultra') applyRendererQuality('ultra')
        } else {
          applyRendererQuality(patch.quality)
        }
      }
    },
  })
  const refreshRanks = () => ui.setRankings(getRankPosition('br', rankingProfile.brPoints).label, rankingProfile.brPoints, getRankPosition('cs', rankingProfile.csStars).label, rankingProfile.csStars)
  refreshRanks()
  ui.show('loading')
  const icon = document.querySelector<HTMLLinkElement>('link[rel="icon"]')
  if (icon) document.querySelectorAll<HTMLImageElement>('.loading-icon').forEach(img => { img.src = icon.href })
  ui.setLoading(0.08, 'CARREGANDO O PERSONAGEM')
  applySettings(save.data)

  const renderer = new Renderer(canvas, save.data.quality)
  applyRendererQuality = quality => renderer.applyQuality(quality)
  if (firstRun) {
    save.update({ quality: suggestQuality() })
    renderer.applyQuality(save.data.quality)
    ui.refreshSettings()
  }

  const assets = await loadCharacterModel(CHARACTER_MODEL)
  ui.setLoading(0.55, 'PREPARANDO A ILHA')
  const menu = new MenuScene(assets)
  menu.setCharacter(save.data.character)

  const hud = new Hud()
  const killEffect = createKillEffect()
  match = new Match(renderer, input, {
    onHurt: () => hud.hurt(),
    onPlayerKill: () => killEffect.show(),
    onKillFeed: entry => hud.addFeed(entry),
    onBanner: (text, kind) => hud.banner(text, kind),
    onShopOpen: () => input.unlockPointer(),
    onAudio: (name, distance) => audio.play(name, distance),
    onEnd: result => {
      pendingRanking = applyGameMatch(rankingProfile, result)
      hackerPanel.setActive(false)
      input.unlockPointer()
      if (!pendingRanking) {
        // Training ends without ranked rewards, but must still leave the ended match.
        window.setTimeout(() => {
          loop.paused = true
          hud.hide()
          mode = 'menu'
          ui.show('title')
          ui.toast('TREINO FINALIZADO · SEM RANQUEAMENTO')
        }, 1500)
        return
      }
      let newBest = false
      rankingProfile = pendingRanking.profile
      const savedRanking = saveRankingProfile(rankingProfile, storage)
      if (!savedRanking) ui.toast('PATENTE DISPONÍVEL SÓ NESTA SESSÃO')
      refreshRanks()
      if (result.mode !== 'contra-squad') {
        const d = save.data
        newBest = d.bestPlace === 0 || result.placement < d.bestPlace
        save.update({
          coins: d.coins + result.coins,
          matches: d.matches + 1,
          wins: d.wins + (result.won ? 1 : 0),
          kills: d.kills + result.kills,
          damage: d.damage + result.damage,
          bestPlace: newBest ? result.placement : d.bestPlace,
        })
      }
      window.setTimeout(() => {
        loop.paused = true
        hud.hide()
        mode = 'menu'
        ui.showResults(result, newBest)
      }, 1500)
    },
  }, assets)
  match.setQuality(save.data.quality === 'ultra' ? 'high' : save.data.quality)
  applyRendererQuality(save.data.quality)
  match.setReducedMotion(save.data.reducedMotion)
  const hackerPanel = new HackerPanel({
    onToggle: (key, value) => { match!.mods[key] = value },
    onFlySpeed: value => { match!.mods.flySpeed = value },
    onAction: action => { if (isPlaying() && !loop.paused) match!.teleportMod(action === 'teleportKill' ? 'kill' : 'aim') },
  })
  ui.setLoading(1, 'PRONTO')
  ui.show('title')
  audio.startMusic()

  const startMatch = (kind: PlayMode = 'ranked') => {
    if (isPlaying() || startingMatch) return
    startingMatch = true
    pendingRanking = null
    playMode = kind
    audio.unlock()
    audio.play('ui')
    ui.show('loading')
    ui.setLoading(0.35, 'CARREGANDO A ILHA')
    window.setTimeout(() => {
      match.start(save.data.character, kind === 'training', kind === 'contra-squad' ? 'contra-squad' : kind === 'training' ? 'training' : 'battle-royale')
      startingMatch = false
      hackerPanel.setActive(true)
      hud.show()
      ui.hide()
      mode = kind === 'training' ? 'training' : 'match'
      loop.paused = false
      loop.resetAccumulator()
      input.endFrame()
      input.takeLook()
      if (input.method !== 'touch' && kind !== 'contra-squad') input.lockPointer()
    }, 60)
  }

  const pauseMatch = () => {
    if (!isPlaying() || match.phase === 'ended' || loop.paused) return
    loop.paused = true
    hackerPanel.setActive(false)
    ui.show('pause')
    input.unlockPointer()
  }
  const resumeMatch = () => {
    if (!isPlaying()) return
    loop.paused = false
    hackerPanel.setActive(true)
    ui.hide()
    loop.resetAccumulator()
    input.endFrame()
    input.takeLook()
    if (input.method !== 'touch') input.lockPointer()
  }
  const quitToMenu = () => {
    hackerPanel.setActive(false)
    mode = 'menu'
    loop.paused = false
    hud.hide()
    input.unlockPointer()
    ui.show('title')
    menu.setCharacter(save.data.character)
    loop.resetAccumulator()
    if (pendingRanking) {
      const result = pendingRanking
      pendingRanking = null
      rankingView.show(result)
    }
  }

  const loop = new GameLoop({
    beforeFrame: frameSeconds => input.update(frameSeconds),
    step: dt => {
      if (isPlaying()) match.step(dt)
    },
    render: (alpha, frameSeconds) => {
      if (input.consume('pause') && performance.now() - lockLostAt > 300) {
        if (isPlaying() && !loop.paused) pauseMatch()
        else if (isPlaying() && loop.paused && ui.screen === 'pause') resumeMatch()
      }
      ui.frame()
      if (isPlaying()) {
        const player = match.player
        if (!player.aiming || !player.weapon) input.aimSensitivity = 100
        else if (player.weapon.id === 'sniper') input.aimSensitivity = save.data.sensitivitySniper
        else if ((player.weaponDef?.zoom ?? 1) >= 1.4) input.aimSensitivity = save.data.sensitivity2x
        else input.aimSensitivity = save.data.sensitivityRedDot
        match.render(frameSeconds)
        hud.update(match.snapshot(), frameSeconds)
      } else {
        menu.update(frameSeconds, canvas.clientWidth / Math.max(1, canvas.clientHeight))
        renderer.render(menu.scene, menu.camera)
      }
      void alpha
    },
  })
  loop.start()

  document.addEventListener('pointerlockchange', () => {
    if (!document.pointerLockElement && isPlaying() && !loop.paused && input.method === 'keyboard' && !hackerPanel.isOpen() && !match?.snapshot().shopOpen) {
      lockLostAt = performance.now()
      pauseMatch()
    }
  })
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) pauseMatch()
  })
  window.addEventListener('game:pause', pauseMatch)
  window.addEventListener('game:katana', () => {
    if (isPlaying() && !loop.paused && match?.player.alive) match.player.toggleKatana()
  })
  window.addEventListener('game:contra-buy', event => {
    const id = (event as CustomEvent<{ id?: string }>).detail?.id
    if (id && CONTRA_SHOP.some(item => item.id === id)) match?.buyContraWeapon(id as ContraShopWeapon)
  })
  canvas.addEventListener('click', () => {
    if (isPlaying() && !loop.paused && input.method !== 'touch') input.lockPointer()
  })
  new TouchControls(document.getElementById('ui')!, input, () => isPlaying() && !loop.paused)

  // Debug/test hook (read-only use): smoke tests inspect match state through it.
  ;(window as unknown as { __game: unknown }).__game = { match, ui, input, save, hud, get mode() { return mode } }
}

function safeGet(key: string): string | null {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

boot().catch(err => {
  console.error(err)
  const el = document.getElementById('ui')
  if (el) el.innerHTML = `<div class="fatal">Falha ao iniciar: ${String((err as Error)?.message ?? err).replace(/[<>&]/g, '')}</div>`
})

