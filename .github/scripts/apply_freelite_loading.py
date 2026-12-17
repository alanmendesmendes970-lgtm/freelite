#!/usr/bin/env python3
"""Adiciona a tela enviada ao carregamento existente, sem mudar a lógica do jogo."""
from pathlib import Path
import base64, sys

STYLE = '''<style id="freelite-custom-loading-css">
.freelite-loading-art{position:absolute;inset:0;z-index:1000;display:grid;place-items:center;background:#05030c;pointer-events:none}
.freelite-loading-frame{position:relative;width:min(100vw,177.7778vh);aspect-ratio:16 / 9;background:url('./freelite-loading.jpg') center / 100% 100% no-repeat}
.freelite-loading-track{position:absolute;left:16.3%;width:67.7%;top:93.3%;height:1.6%;min-height:3px;overflow:hidden;background:#1b1824;box-shadow:0 0 5px #100c1e;border-radius:2px}
.freelite-loading-stripe{display:block;width:35%;height:100%;background:linear-gradient(90deg,transparent,#ffc64c,#fff0a0,#ffc64c,transparent);box-shadow:0 0 8px #ffc64c;animation:freelite-loading-slide 1.8s ease-in-out infinite}
@keyframes freelite-loading-slide{from{transform:translateX(-105%)}to{transform:translateX(290%)}}
@media(prefers-reduced-motion:reduce){.freelite-loading-stripe{animation-duration:3s}}
</style>'''
SCRIPT = '''<script id="freelite-custom-loading-start">
(function(){
  var picture = new Image();
  picture.onload = function(){
    var observer;
    function mount(){
      var screen=document.querySelector('[data-screen="loading"]');
      if(!screen) return false;
      if(!screen.querySelector('.freelite-loading-art')){
        var art=document.createElement('div');
        art.className='freelite-loading-art';
        art.innerHTML='<div class="freelite-loading-frame"><div class="freelite-loading-track" role="progressbar" aria-label="Carregando"><span class="freelite-loading-stripe"></span></div></div>';
        screen.appendChild(art);
      }
      if(observer) observer.disconnect();
      return true;
    }
    if(!mount()){
      observer=new MutationObserver(mount);
      observer.observe(document.documentElement,{childList:true,subtree:true});
    }
  };
  picture.src='./freelite-loading.jpg';
})();
</script>'''

def transform(html):
    if 'freelite-custom-loading-css' in html or 'freelite-custom-loading-start' in html:
        raise ValueError('Tela já aplicada')
    if html.count('</head>') != 1 or html.count('</body>') != 1 or 'id="freelite-intro"' not in html or 'id="ui"' not in html:
        raise ValueError('Estrutura do jogo ou abertura mudou')
    return html.replace('</head>', STYLE+'\n</head>', 1).replace('</body>', SCRIPT+'\n</body>', 1)

if __name__ == '__main__':
    root = Path(sys.argv[1] if len(sys.argv) > 1 else 'site/dist')
    parts = sorted(Path('.github/assets').glob('freelite-loading.part*.b64'))
    if len(parts) != 3:
        raise ValueError('Partes da imagem ausentes ou duplicadas')
    raw = base64.b64decode(''.join(p.read_text(encoding='ascii') for p in parts), validate=True)
    if not raw.startswith(b'\xff\xd8\xff'):
        raise ValueError('Imagem inválida')
    html_path = root/'index.html'
    new = transform(html_path.read_text(encoding='utf-8'))
    (root/'freelite-loading.jpg').write_bytes(raw)
    html_path.write_text(new, encoding='utf-8')
    print('Tela enviada e barra animada adicionadas ao carregamento existente')
