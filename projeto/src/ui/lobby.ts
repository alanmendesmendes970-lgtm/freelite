/** Static lobby composition. Gameplay actions stay delegated to Ui's existing action contract. */
export function lobbyMarkup(): string {
  return /* html */ `
    <div class="lobby-topline" aria-label="Status do lobby">
      <button class="lobby-mode-summary" type="button" data-action="open-modes" data-nav aria-label="Selecionar modo de jogo">
        <span class="lobby-mode-kicker">MODO CLÁSSICO</span><b data-lobby-mode-label>SOLO</b><small>ILHA · 50 SOBREVIVENTES</small><i aria-hidden="true">⌄</i>
      </button>
    </div>

    <aside class="lobby-sidebar" aria-label="Navegação do lobby">
      <p class="lobby-nav-caption">CENTRAL</p>
      <button class="lobby-nav-item" data-action="lobby-unavailable" data-feature="LOJA"><span aria-hidden="true">◇</span><b>LOJA</b><small>INDISPONÍVEL</small></button>
      <button class="lobby-nav-item" data-action="lobby-unavailable" data-feature="SORTE ROYALE"><span aria-hidden="true">✦</span><b>SORTE ROYALE</b><small>INDISPONÍVEL</small></button>
      <button class="lobby-nav-item is-available" data-action="characters" data-nav><span aria-hidden="true">◈</span><b>PERSONAGEM</b><small>DISPONÍVEL</small></button>
      <button class="lobby-nav-item" data-action="lobby-unavailable" data-feature="COFRE"><span aria-hidden="true">▣</span><b>COFRE</b><small>INDISPONÍVEL</small></button>
      <button class="lobby-nav-item" data-action="lobby-pet" aria-expanded="false"><span aria-hidden="true">♧</span><b>PET</b><small>VITRINE</small></button>
      <button class="lobby-nav-item" data-action="lobby-unavailable" data-feature="COLEÇÃO"><span aria-hidden="true">▤</span><b>COLEÇÃO</b><small>INDISPONÍVEL</small></button>
      <button class="lobby-nav-item" data-action="lobby-unavailable" data-feature="ARMAS"><span aria-hidden="true">⌁</span><b>ARMAS</b><small>INDISPONÍVEL</small></button>
      <button class="lobby-nav-item" data-action="lobby-unavailable" data-feature="PASSE"><span aria-hidden="true">▱</span><b>PASSE</b><small>INDISPONÍVEL</small></button>
      <button class="lobby-nav-item" data-action="lobby-unavailable" data-feature="GUILDA"><span aria-hidden="true">♙</span><b>GUILDA</b><small>INDISPONÍVEL · OFFLINE</small></button>
      <div class="lobby-sidebar-foot"><span class="lobby-local-dot"></span> PROGRESSO SALVO NESTE APARELHO</div>
    </aside>

    <div class="lobby-center-hint" aria-hidden="true"><span>OPERADOR</span><i></i><small>PERSONAGEM ATUAL</small></div>
    <div class="lobby-pet-card" data-lobby-pet hidden>
      <div class="lobby-pet-art" aria-hidden="true"><svg viewBox="0 0 100 82"><path d="M23 36 11 18l20 6q18-13 37 0l20-7-11 22q4 18-8 29H31Q17 56 23 36Z" fill="#bd9b70" stroke="#f0d7af" stroke-width="3"/><path d="m22 31-5-9 13 5m42 0 13-8-5 13" fill="#704c3c"/><ellipse cx="39" cy="42" rx="4" ry="5" fill="#15202b"/><ellipse cx="62" cy="42" rx="4" ry="5" fill="#15202b"/><ellipse cx="50" cy="53" rx="8" ry="5" fill="#f2e4cf"/><circle cx="50" cy="51" r="3" fill="#17212b"/><path d="M42 59q8 8 16 0" fill="none" stroke="#523c35" stroke-width="2" stroke-linecap="round"/><path d="M31 67v8m37-8v8" stroke="#f0d7af" stroke-width="7" stroke-linecap="round"/></svg></div>
      <span class="lobby-pet-kicker">COMPANHEIRO DE VITRINE</span><b>PARCEIRO</b><small>Prévia visual do lobby.<br>Não acompanha partidas.</small>
      <button class="lobby-pet-close" data-action="lobby-pet" aria-label="Fechar prévia do pet">×</button>
    </div>

    <div class="lobby-profile player-chip">
      <div class="avatar" data-avatar></div><div class="chip-text"><small>SEU PERSONAGEM</small><b data-character-name>BLAZE</b><em data-character-perk></em></div>
      <button class="btn btn-ghost btn-small" data-action="characters" data-nav>ALTERAR</button>
    </div>
    <div class="lobby-match-note"><i></i><span>RANQUEADA LOCAL · CONTRA BOTS</span><small>BR: <b data-br-rank>Bronze I · 0 pontos</b><br>CS: <b data-cs-rank>Bronze I · 0 estrelas</b></small></div>
    <button class="btn btn-play title-start lobby-start" data-action="launch-selected" data-nav><b data-lobby-start-label>COMEÇAR</b><small data-lobby-start-sub>CLÁSSICO · SOLO · PARTIDA LOCAL</small></button>

    <div class="lobby-modal" data-lobby-mode-dialog hidden>
      <button class="lobby-modal-scrim" data-action="close-modes" tabindex="-1" aria-label="Fechar seleção de modo"></button>
      <section class="lobby-mode-panel" role="dialog" aria-modal="true" aria-labelledby="lobby-mode-title">
        <div class="lobby-mode-panel-head"><div><span>PREPARE SUA PARTIDA</span><h2 id="lobby-mode-title">SELECIONE O MODO</h2></div><button class="lobby-modal-close" data-action="close-modes" aria-label="Fechar">×</button></div>
        <div class="lobby-mode-grid">
          <button class="lobby-mode-option is-selected" data-action="choose-mode" data-mode="solo" aria-pressed="true"><span class="lobby-mode-number">01</span><b>SOLO</b><small>Battle Royale clássico · 50 sobreviventes</small><em>DISPONÍVEL · LOCAL</em></button>
          <button class="lobby-mode-option" data-action="choose-mode" data-mode="duo" aria-pressed="false"><span class="lobby-mode-number">02</span><b>DUPLA</b><small>Partidas em dupla</small><em>INDISPONÍVEL NESTA VERSÃO</em></button>
          <button class="lobby-mode-option" data-action="choose-mode" data-mode="squad" aria-pressed="false"><span class="lobby-mode-number">03</span><b>SQUAD</b><small>Contra Squad · 4 contra 4</small><em>DISPONÍVEL · TREINO LOCAL, SEM ONLINE</em></button>
        </div>
        <div class="lobby-mode-panel-foot"><p data-mode-disclaimer>Você joga contra bots; não há matchmaking nem jogadores online.</p><button class="btn btn-ghost lobby-training" data-action="training" data-nav>OU IR AO TREINO DE MIRA</button><button class="btn btn-play lobby-mode-confirm" data-action="confirm-mode" data-nav><b data-mode-confirm-label>JOGAR SOLO</b></button></div>
      </section>
    </div>
  `
}
