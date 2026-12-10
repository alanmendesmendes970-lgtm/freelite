export const HEART_EMOTE_DURATION = 2.5

/** Conditions that make a grounded cosmetic emote safe to start or continue. */
export type HeartEmoteConditions = {
  alive: boolean
  onGround: boolean
  grounded: boolean
  downed: boolean
  moving: boolean
  dangerousAction: boolean
}

export function canUseHeartEmote(conditions: HeartEmoteConditions): boolean {
  return conditions.alive
    && conditions.onGround
    && conditions.grounded
    && !conditions.downed
    && !conditions.moving
    && !conditions.dangerousAction
}

/** Fixed-step timer for the one-shot heart emote; undefined always means inactive. */
export class HeartEmoteControl {
  private time?: number

  get emoteTime(): number | undefined {
    return this.time
  }

  update(dt: number, pressed: boolean, conditions: HeartEmoteConditions): number | undefined {
    const allowed = canUseHeartEmote(conditions)
    if (this.time === undefined) {
      if (pressed && allowed) this.time = 0
      return this.time
    }
    if (!allowed) {
      this.time = undefined
      return undefined
    }
    this.time += Number.isFinite(dt) ? Math.max(0, dt) : 0
    if (this.time >= HEART_EMOTE_DURATION) this.time = undefined
    return this.time
  }

  cancel(): void {
    this.time = undefined
  }
}
