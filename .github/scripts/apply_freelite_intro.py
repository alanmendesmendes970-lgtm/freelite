#!/usr/bin/env python3
"""Aplica abertura própria ao HTML final sem mudar o jogo ou a tela de loading."""
from pathlib import Path
import re, sys

INTRO_CSS = '''<style id="freelite-intro-css">
#freelite-intro{position:fixed;inset:0;z-index:2147483647;display:grid;place-items:center;background:#050507;color:#fff;opacity:1;overflow:hidden;animation:freeliteIntroOut .5s ease 2.4s forwards}
@keyframes freeliteIntroOut{to{opacity:0;visibility:hidden}}
#freelite-intro .freelite-intro-brand{width:min(60vw,320px);text-align:center;animation:freeliteIntroAppear .8s ease both}
#freelite-intro svg{display:block;width:min(33vw,136px);height:auto;margin:0 auto 14px;filter:drop-shadow(0 0 22px rgba(255,116,25,.32))}
#freelite-intro .freelite-intro-name{font:900 clamp(30px,6vw,55px)/1 system-ui,sans-serif;letter-spacing:.13em;color:#fff}
#freelite-intro .freelite-intro-name span{color:#ff951f}
@keyframes freeliteIntroAppear{from{opacity:0;transform:scale(.94)}to{opacity:1;transform:scale(1)}}
@media(prefers-reduced-motion:reduce){#freelite-intro{animation-duration:.01s}#freelite-intro .freelite-intro-brand{animation:none}}
</style>'''

INTRO_HTML = '''<div id="freelite-intro" role="img" aria-label="Freelite, logo de abertura">
  <div class="freelite-intro-brand">
    <svg viewBox="0 0 120 140" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">
      <defs><linearGradient id="freelite-logo-gradient" x1="0" y1="0" x2=".8" y2="1"><stop stop-color="#ffe79a"/><stop offset=".35" stop-color="#ffad30"/><stop offset="1" stop-color="#e54416"/></linearGradient></defs>
      <path fill="url(#freelite-logo-gradient)" d="M68 2C56 22 35 22 29 43c-3 10 1 16 5 19C17 64 13 77 16 91c4 22 24 38 48 46-8-12-11-24-5-34 5-8 14-11 17-21 3-9-2-16-6-18 1 10-6 13-11 15 4-15 20-21 29-35 9-13 6-29 0-38-1 11-8 18-16 21C76 16 72 7 68 2Z"/>
      <path fill="#fff" d="M47 65h35l-4 9H57l-3 8h19l-4 9H51l-8 21H32z"/>
    </svg>
    <div class="freelite-intro-name">FREE<span>L</span>ITE</div>
  </div>
</div>
<script id="freelite-intro-start">
setTimeout(function(){var intro=document.getElementById('freelite-intro');if(intro)intro.remove();},3000);
</script>'''

def transform(html):
    if 'id="freelite-intro"' in html or 'data-freelite-game-module' in html:
        raise ValueError('Abertura já aplicada')
    if len(re.findall(r'<script\s+type="module"\s+crossorigin\s+src="[^\"]+"\s*></script>', html)) != 1:
        raise ValueError('Script principal não encontrado ou duplicado')
    if html.count('</head>') != 1 or html.count('</body>') != 1 or html.count('id="ui"') != 1 or html.count('id="game"') != 1:
        raise ValueError('Estrutura do jogo mudou')
    html = html.replace('</head>', INTRO_CSS+'\n</head>', 1)
    return html.replace('</body>', INTRO_HTML+'\n</body>', 1)

if __name__ == '__main__':
    root = Path(sys.argv[1] if len(sys.argv) > 1 else 'site/dist')
    path = root/'index.html'
    original = path.read_text(encoding='utf-8')
    output = transform(original)
    path.write_text(output, encoding='utf-8')
    print('Abertura Freelite adicionada antes da tela de carregamento')
