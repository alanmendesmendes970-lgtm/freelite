import './ranking-result.css'
import type { MatchRankingResult } from '../game/ranking'

export interface RankingResultView {
  show(result: MatchRankingResult, onClose?: () => void): void
  hide(): void
  destroy(): void
}

/** Creates an isolated, accessible result overlay. The host game decides when to call show(). */
export function mountRankingResult(container: HTMLElement): RankingResultView {
  const root = document.createElement('section')
  root.className = 'freelite-ranking-result'
  root.hidden = true
  root.setAttribute('role', 'dialog')
  root.setAttribute('aria-modal', 'true')
  root.setAttribute('aria-label', 'Resultado do ranking')

  const card = document.createElement('div')
  card.className = 'freelite-ranking-result__card'
  const header = document.createElement('header')
  header.className = 'freelite-ranking-result__header'
  const kicker = document.createElement('p')
  kicker.className = 'freelite-ranking-result__kicker'
  kicker.textContent = 'RESULTADO DA PARTIDA'
  const title = document.createElement('h2')
  title.className = 'freelite-ranking-result__title'
  const close = document.createElement('button')
  close.className = 'freelite-ranking-result__close'
  close.type = 'button'
  close.setAttribute('aria-label', 'Fechar resultado')
  close.textContent = '×'
  header.append(kicker, title, close)

  const ranks = document.createElement('div')
  ranks.className = 'freelite-ranking-result__ranks'
  const before = makeRankBlock('ANTES')
  const arrow = document.createElement('span')
  arrow.className = 'freelite-ranking-result__arrow'
  arrow.setAttribute('aria-hidden', 'true')
  arrow.textContent = '→'
  const after = makeRankBlock('AGORA')
  ranks.append(before.element, arrow, after.element)

  const progressLabel = document.createElement('p')
  progressLabel.className = 'freelite-ranking-result__progress-label'
  const progress = document.createElement('div')
  progress.className = 'freelite-ranking-result__progress'
  progress.setAttribute('role', 'progressbar')
  progress.setAttribute('aria-label', 'Progresso até o próximo nível')
  progress.setAttribute('aria-valuemin', '0')
  progress.setAttribute('aria-valuemax', '100')
  const progressFill = document.createElement('span')
  progressFill.className = 'freelite-ranking-result__progress-fill'
  progress.append(progressFill)

  const rewardTitle = document.createElement('h3')
  rewardTitle.className = 'freelite-ranking-result__reward-title'
  rewardTitle.textContent = 'RECOMPENSAS LOCAIS'
  const rewardList = document.createElement('ul')
  rewardList.className = 'freelite-ranking-result__rewards'
  const detail = document.createElement('p')
  detail.className = 'freelite-ranking-result__detail'
  const done = document.createElement('button')
  done.className = 'freelite-ranking-result__done'
  done.type = 'button'
  done.textContent = 'CONTINUAR'

  card.append(header, ranks, progressLabel, progress, rewardTitle, rewardList, detail, done)
  root.append(card)
  container.append(root)

  let closeHandler: (() => void) | undefined
  const closeDialog = () => {
    hide()
    closeHandler?.()
  }
  close.addEventListener('click', closeDialog)
  done.addEventListener('click', closeDialog)
  root.addEventListener('keydown', event => {
    if (event.key === 'Escape') closeDialog()
  })

  function hide(): void {
    root.hidden = true
    root.classList.remove('is-visible')
  }

  return {
    show(result, onClose) {
      closeHandler = onClose
      title.textContent = result.promoted ? 'SUBIU DE PATENTE!' : result.demoted ? 'PATENTE ATUALIZADA' : 'PARTIDA CONCLUÍDA'
      fillRankBlock(before, result.before.label, result.before.points, result.mode)
      fillRankBlock(after, result.after.label, result.after.points, result.mode)
      const progressPercent = Math.round(result.after.progress * 100)
      progressLabel.textContent = result.after.nextAt === null
        ? 'Nível máximo alcançado'
        : `${result.after.nextAt - result.after.points} ${result.mode === 'br' ? 'pontos' : 'estrela(s)'} para ${result.after.label === 'Desafiante' ? 'o próximo marco' : 'o próximo nível'}`
      progressFill.style.width = `${progressPercent}%`
      progress.setAttribute('aria-valuenow', String(progressPercent))
      progressLabel.title = `${progressPercent}% do progresso deste nível`
      rewardList.replaceChildren()
      const entries = [...result.reward.reason]
      if (result.reward.tokens > 0) entries.push(`+${result.reward.tokens} fichas locais`)
      entries.push(`Saldo: ${result.profile.localTokens} fichas`)
      for (const entry of entries) {
        const item = document.createElement('li')
        item.textContent = entry
        rewardList.append(item)
      }
      const stats = [
        `${Math.max(0, Math.floor(result.performance.kills ?? 0))} eliminações`,
        `${Math.max(0, Math.floor(result.performance.assists ?? 0))} assistências`,
      ]
      detail.textContent = stats.join(' · ')
      root.hidden = false
      root.classList.remove('is-visible')
      requestAnimationFrame(() => root.classList.add('is-visible'))
      close.focus()
    },
    hide,
    destroy() {
      hide()
      close.removeEventListener('click', closeDialog)
      done.removeEventListener('click', closeDialog)
      root.remove()
    },
  }
}

interface RankBlock {
  element: HTMLElement
  label: HTMLElement
  points: HTMLElement
}

function makeRankBlock(caption: string): RankBlock {
  const element = document.createElement('div')
  element.className = 'freelite-ranking-result__rank'
  const captionNode = document.createElement('span')
  captionNode.className = 'freelite-ranking-result__rank-caption'
  captionNode.textContent = caption
  const label = document.createElement('strong')
  label.className = 'freelite-ranking-result__rank-label'
  const points = document.createElement('span')
  points.className = 'freelite-ranking-result__rank-points'
  element.append(captionNode, label, points)
  return { element, label, points }
}

function fillRankBlock(block: RankBlock, label: string, points: number, mode: MatchRankingResult['mode']): void {
  block.label.textContent = label
  block.points.textContent = `${points.toLocaleString('pt-BR')} ${mode === 'br' ? 'pontos' : 'estrelas'}`
}
