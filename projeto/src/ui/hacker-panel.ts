export type HackerPanelOptions = {
  onToggle(key: 'aimbot' | 'espLine' | 'aimCover' | 'planeAim' | 'flyHack' | 'autoSwap', value: boolean): void
  onFlySpeed(value: number): void
  onAction(action: 'teleportKill' | 'teleportAim'): void
}

export type HackerPanelPosition = { left: number; top: number }

/** Keep the complete panel inside the visible viewport, including narrow screens. */
export function clampHackerPanelPosition(
  left: number,
  top: number,
  panelWidth: number,
  panelHeight: number,
  viewportWidth: number,
  viewportHeight: number,
  margin = 8,
): HackerPanelPosition {
  const maxLeft = Math.max(margin, viewportWidth - panelWidth - margin)
  const maxTop = Math.max(margin, viewportHeight - panelHeight - margin)
  return {
    left: Math.min(maxLeft, Math.max(margin, left)),
    top: Math.min(maxTop, Math.max(margin, top)),
  }
}

/** Local-only gameplay/debug panel. Inputs stop at the panel and never steal game touch gestures. */
export class HackerPanel {
  private host: HTMLElement
  private panel: HTMLElement
  private launcher: HTMLButtonElement
  private options: HackerPanelOptions
  private dragging: { id: number; x: number; y: number; left: number; top: number } | null = null

  constructor(options: HackerPanelOptions) {
    this.options = options
    this.host = document.createElement('div')
    this.host.className = 'hacker-panel-host'
    this.host.innerHTML = `
      <button class="hacker-launcher" type="button" aria-label="Abrir painel hacker" aria-controls="hacker-panel" aria-expanded="false">H</button>
      <section id="hacker-panel" class="hacker-panel" aria-label="Painel hacker Freelite" hidden>
        <header class="hacker-head"><span><b>FREELITE</b><small>LOCAL · OFFLINE</small></span><button class="hacker-close" type="button" aria-label="Minimizar">−</button></header>
        <div class="hacker-body">
          <label class="hacker-toggle"><span>Aimbot <small>assistência de mira</small></span><input type="checkbox" data-mod="aimbot"><i></i></label>
          <label class="hacker-toggle"><span>ESP linha <small>linha até bots vivos</small></span><input type="checkbox" data-mod="espLine"><i></i></label>
          <label class="hacker-toggle"><span>Aim kill cover <small>tiro assistido atravessa cobertura</small></span><input type="checkbox" data-mod="aimCover"><i></i></label>
          <label class="hacker-toggle"><span>Avião: eliminar em série <small>um passageiro por vez</small></span><input type="checkbox" data-mod="planeAim"><i></i></label>
          <label class="hacker-toggle"><span>Fly hack <small>subir: pular · descer: agachar</small></span><input type="checkbox" data-mod="flyHack"><i></i></label>
          <label class="hacker-slider"><span>Fly speed <b data-speed-label>18</b></span><input type="range" min="6" max="60" value="18" data-speed></label>
          <label class="hacker-toggle"><span>Auto trocar arma <small>quando acabar munição</small></span><input type="checkbox" data-mod="autoSwap"><i></i></label>
          <div class="hacker-actions"><button type="button" data-action="teleportAim">TP · mirar cabeça</button><button type="button" data-action="teleportKill">TP · eliminar</button></div>
          <footer>Somente bots desta partida local</footer>
        </div>
      </section>`
    document.body.append(this.host)
    this.host.hidden = true
    this.panel = this.host.querySelector<HTMLElement>('.hacker-panel')!
    this.launcher = this.host.querySelector<HTMLButtonElement>('.hacker-launcher')!
    const close = this.host.querySelector<HTMLButtonElement>('.hacker-close')!
    this.launcher.addEventListener('click', () => this.setOpen(true))
    close.addEventListener('click', () => this.setOpen(false))
    // Keep overlay gestures out of the game input layer; control clicks still execute normally.
    this.host.addEventListener('pointerdown', e => e.stopPropagation())
    this.host.addEventListener('click', e => e.stopPropagation())
    this.host.addEventListener('keydown', e => e.stopPropagation())
    window.addEventListener('keydown', e => {
      if (e.key.toLowerCase() !== 'h' || e.repeat || this.host.hidden || (e.target as HTMLElement)?.matches('input, textarea, select')) return
      this.setOpen(!this.isOpen())
      e.preventDefault()
    })
    this.host.querySelectorAll<HTMLInputElement>('[data-mod]').forEach(input => {
      input.addEventListener('change', () => this.options.onToggle(input.dataset.mod as 'aimbot' | 'espLine' | 'aimCover' | 'planeAim' | 'flyHack' | 'autoSwap', input.checked))
      input.addEventListener('pointerdown', e => e.stopPropagation())
    })
    const speed = this.host.querySelector<HTMLInputElement>('[data-speed]')!
    const speedLabel = this.host.querySelector<HTMLElement>('[data-speed-label]')!
    speed.addEventListener('input', () => { speedLabel.textContent = speed.value; this.options.onFlySpeed(Number(speed.value)) })
    for (const button of this.host.querySelectorAll<HTMLButtonElement>('[data-action]')) {
      button.addEventListener('click', () => this.options.onAction(button.dataset.action as 'teleportKill' | 'teleportAim'))
    }
    const header = this.panel.querySelector('.hacker-head')!
    header.addEventListener('pointerdown', e => this.beginDrag(e as PointerEvent))
    header.addEventListener('lostpointercapture', e => this.endDrag((e as PointerEvent).pointerId))
    window.addEventListener('pointermove', e => this.moveDrag(e))
    window.addEventListener('pointerup', e => this.endDrag(e.pointerId))
    window.addEventListener('pointercancel', e => this.endDrag(e.pointerId))
    window.addEventListener('blur', () => { this.dragging = null })
    window.addEventListener('resize', this.keepPanelInViewport)
    window.visualViewport?.addEventListener('resize', this.keepPanelInViewport)
    window.visualViewport?.addEventListener('scroll', this.keepPanelInViewport)
  }

  isOpen(): boolean { return !this.panel.hidden && !this.host.hidden }
  private setOpen(open: boolean): void {
    // Opening the overlay must also work when the game has locked the pointer.
    if (open && document.pointerLockElement) document.exitPointerLock()
    this.panel.hidden = !open
    this.launcher.hidden = open
    this.launcher.setAttribute('aria-expanded', String(open))
    if (open) {
      const rect = this.panel.getBoundingClientRect()
      this.placePanel(rect.left, rect.top)
    }
  }
  setActive(active: boolean): void {
    if (!active) this.setOpen(false)
    this.host.hidden = !active
  }

  private beginDrag(e: PointerEvent): void {
    if ((e.target as HTMLElement).closest('button')) return
    const rect = this.panel.getBoundingClientRect()
    this.dragging = { id: e.pointerId, x: e.clientX, y: e.clientY, left: rect.left, top: rect.top }
    try { (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId) } catch { /* window listeners remain as fallback */ }
    e.preventDefault()
    e.stopPropagation()
  }
  private moveDrag(e: PointerEvent): void {
    if (!this.dragging || e.pointerId !== this.dragging.id) return
    this.placePanel(this.dragging.left + e.clientX - this.dragging.x, this.dragging.top + e.clientY - this.dragging.y)
  }
  private endDrag(id: number): void { if (this.dragging?.id === id) this.dragging = null }

  private placePanel(left: number, top: number): void {
    const { left: boundedLeft, top: boundedTop } = clampHackerPanelPosition(
      left, top, this.panel.offsetWidth, this.panel.offsetHeight, window.innerWidth, window.innerHeight,
    )
    this.panel.style.left = `${boundedLeft}px`
    this.panel.style.top = `${boundedTop}px`
    this.panel.style.right = 'auto'
  }

  private keepPanelInViewport = (): void => {
    if (this.panel.hidden || this.host.hidden || !this.panel.style.left) return
    const rect = this.panel.getBoundingClientRect()
    this.placePanel(rect.left, rect.top)
  }
}
