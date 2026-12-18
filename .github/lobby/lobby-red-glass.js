/* FREELITE_LOBBY_RED_GLASS_V1 — styles the current local-only UI in place. */
(function () {
  'use strict';
  var marker = 'data-red-glass-lobby';
  function enhance() {
    var lobby = document.querySelector('.screen-title.screen-lobby');
    if (!lobby) return;
    lobby.setAttribute(marker, 'true');
    lobby.setAttribute('aria-label', 'Lobby Freelite, perfil e partida local');
    var sidebar = lobby.querySelector('.lobby-sidebar');
    if (sidebar && !sidebar.querySelector('.lobby-offline-friends')) {
      var foot = sidebar.querySelector('.lobby-sidebar-foot');
      var box = document.createElement('div');
      box.className = 'lobby-offline-friends';
      box.setAttribute('role', 'status');
      box.setAttribute('aria-label', 'Amigos offline. Não há conexão ou lista de amigos online nesta versão.');
      box.innerHTML = '<strong><i aria-hidden="true"></i> AMIGOS · OFFLINE</strong><small>Sem lista ou convites online nesta versão. Partidas locais contra bots.</small>';
      if (foot) sidebar.insertBefore(box, foot); else sidebar.appendChild(box);
    }
    var wallet = lobby.querySelector('.local-progression');
    if (wallet && !wallet.querySelector('.lobby-wallet-coins')) {
      var coins = document.createElement('span');
      coins.className = 'lobby-wallet-coins';
      coins.setAttribute('role', 'group');
      coins.setAttribute('aria-label', 'Saldo de moedas locais salvo neste aparelho');
      coins.innerHTML = '<span aria-hidden="true">◉</span><b data-coins>0</b><small>MOEDAS</small>';
      var source = document.querySelector('.topbar [data-coins]');
      if (source) coins.querySelector('[data-coins]').textContent = source.textContent;
      wallet.insertBefore(coins, wallet.firstChild);
    }
    var play = lobby.querySelector('[data-action="launch-selected"] [data-lobby-start-label]');
    if (play) {
      if (play.textContent !== 'JOGAR') play.textContent = 'JOGAR';
      var button = play.closest('button');
      if (button) button.setAttribute('aria-label', 'Jogar partida local contra bots');
      if (!play.hasAttribute('data-red-glass-label-watch')) {
        play.setAttribute('data-red-glass-label-watch', 'true');
        new MutationObserver(function () { if (play.textContent !== 'JOGAR') play.textContent = 'JOGAR'; })
          .observe(play, { childList: true, characterData: true, subtree: true });
      }
    }
  }
  enhance();
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', enhance, { once: true });
  new MutationObserver(enhance).observe(document.documentElement, { childList: true, subtree: true });
})();
