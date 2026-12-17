#!/usr/bin/env python3
"""Tela de carregamento com progresso real dos downloads do personagem e emote."""
from pathlib import Path
import base64, hashlib, re, sys

STYLE = '''<style id="freelite-custom-loading-css">
.freelite-loading-art{position:absolute;inset:0;z-index:1000;display:grid;place-items:center;background:#05030c;pointer-events:none}
.freelite-loading-frame{position:relative;width:min(100vw,177.7778vh);aspect-ratio:16 / 9;background:url('./freelite-loading.jpg') center / 100% 100% no-repeat}
.freelite-loading-track{position:absolute;left:16.3%;width:67.7%;top:93.3%;height:1.6%;min-height:3px;overflow:hidden;background:#1b1824;box-shadow:0 0 5px #100c1e;border-radius:2px}
.freelite-loading-stripe{display:block;width:35%;height:100%;background:linear-gradient(90deg,transparent,#ffc64c,#fff0a0,#ffc64c,transparent);box-shadow:0 0 8px #ffc64c;animation:freelite-loading-slide 1.8s ease-in-out infinite}
.freelite-loading-track.is-measured .freelite-loading-stripe{animation:none;transform:none;width:var(--load-pct,0%);background:linear-gradient(90deg,#e58b14,#ffd85b);transition:width .12s linear}
.freelite-loading-info{position:absolute;left:16.3%;width:67.7%;top:87%;text-align:center;color:#fff;font:700 clamp(9px,1.4vw,17px)/1.2 system-ui,sans-serif;text-shadow:0 1px 4px #000,0 1px 8px #000}
@keyframes freelite-loading-slide{from{transform:translateX(-105%)}to{transform:translateX(290%)}}
@media(prefers-reduced-motion:reduce){.freelite-loading-stripe{animation-duration:3s}}
</style>'''
SCRIPT = '''<script id="freelite-custom-loading-start">
(function(){
  var state={text:'CARREGANDO',pct:null};
  var sizes={personagem:__SIZE_CHARACTER__,emote:__SIZE_EMOTE__};
  function draw(){
    var track=document.querySelector('.freelite-loading-track'),info=document.querySelector('.freelite-loading-info');
    if(!track||!info)return;
    info.textContent=state.text+(state.pct===null?'':' '+Math.floor(state.pct)+'%');
    if(state.pct===null){track.classList.remove('is-measured');track.removeAttribute('aria-valuenow');}
    else{track.classList.add('is-measured');track.style.setProperty('--load-pct',state.pct+'%');track.setAttribute('aria-valuenow',String(Math.floor(state.pct)));}
    track.setAttribute('aria-label',state.text);
  }
  window.__freeliteLoadStage=function(text){try{state={text:text,pct:null};draw();}catch(_){}};
  window.__freeliteLoadBytes=function(kind,event){try{
    var text=kind==='personagem'?'DOWNLOAD DO PERSONAGEM':'DOWNLOAD DO EMOTE';
    var total=sizes[kind];
    var valid=event&&Number.isFinite(total)&&total>0&&Number.isFinite(event.loaded);
    state={text:text,pct:valid?Math.max(0,Math.min(100,100*event.loaded/total)):null};draw();
  }catch(_){}};
  var picture=new Image();
  picture.onload=function(){
    var observer;
    function mount(){
      var screen=document.querySelector('[data-screen="loading"]');
      if(!screen)return false;
      if(!screen.querySelector('.freelite-loading-art')){
        var art=document.createElement('div');art.className='freelite-loading-art';
        art.innerHTML='<div class="freelite-loading-frame"><div class="freelite-loading-info" aria-live="polite"></div><div class="freelite-loading-track" role="progressbar" aria-label="Carregando" aria-valuemin="0" aria-valuemax="100"><span class="freelite-loading-stripe"></span></div></div>';
        screen.appendChild(art);
      }
      draw();if(observer)observer.disconnect();return true;
    }
    if(!mount()){observer=new MutationObserver(mount);observer.observe(document.documentElement,{childList:true,subtree:true});}
  };
  picture.src='./freelite-loading.jpg';
})();
</script>'''

PATCHES = [
    ('async function ym(e){try{let t=await new Xf().loadAsync(e),n=t.scene', 'async function ym(e){try{let t=await new Xf().loadAsync(e,p=>globalThis.__freeliteLoadBytes?.("personagem",p)),n=t.scene'),
    ('new Xf().loadAsync("./assets/models/freelite_emote_lol_experimental.glb")', 'new Xf().loadAsync("./assets/models/freelite_emote_lol_experimental.glb",p=>globalThis.__freeliteLoadBytes?.("emote",p))'),
    ('setLoading(e){let t=this.menu().querySelector(`.loading-label`)', 'setLoading(e){globalThis.__freeliteLoadStage?.(e);let t=this.menu().querySelector(`.loading-label`)'),
]

def transform_bundle(code):
    for before,after in PATCHES:
        if code.count(before)!=1 or after in code:
            raise ValueError('Assinatura do carregamento mudou ou já foi alterada')
        code=code.replace(before,after,1)
    return code

def transform_html(html, sizes):
    if 'freelite-custom-loading-css' in html or 'freelite-custom-loading-start' in html:
        raise ValueError('Tela já aplicada')
    if html.count('</head>')!=1 or html.count('</body>')!=1 or 'id="freelite-intro"' not in html or 'id="ui"' not in html:
        raise ValueError('Estrutura do jogo ou abertura mudou')
    script=SCRIPT.replace('__SIZE_CHARACTER__',str(sizes['personagem'])).replace('__SIZE_EMOTE__',str(sizes['emote']))
    return html.replace('</head>',STYLE+'\n</head>',1).replace('</body>',script+'\n</body>',1)

if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else 'site/dist').resolve()
    parts=sorted(Path('.github/assets').glob('freelite-loading.part*.b64'))
    if len(parts)!=3: raise ValueError('Partes da imagem ausentes ou duplicadas')
    raw=base64.b64decode(''.join(p.read_text(encoding='ascii') for p in parts),validate=True)
    if not raw.startswith(b'\xff\xd8\xff'): raise ValueError('Imagem inválida')
    html_path=root/'index.html';html=html_path.read_text(encoding='utf-8')
    matches=re.findall(r'<script\s+type="module"\s+crossorigin\s+src="(\./assets/[^"?]+\.js)"',html)
    if len(matches)!=1: raise ValueError('Bundle do jogo ausente ou ambíguo')
    js_path=(root/matches[0]).resolve()
    if root not in js_path.parents: raise ValueError('Caminho inválido do bundle')
    original_js=js_path.read_text(encoding='utf-8')
    if original_js.count('r_=`./assets/models/character_soldier_anim.glb`')!=1:
        raise ValueError('Modelo principal mudou; não calcular progresso incorreto')
    sizes={}
    for kind,name in [('personagem','character_soldier_anim.glb'),('emote','freelite_emote_lol_experimental.glb')]:
        model=root/'assets/models'/name
        with model.open('rb') as f: header=f.read(12)
        if len(header)!=12 or header[:4]!=b'glTF' or int.from_bytes(header[8:12],'little')!=model.stat().st_size:
            raise ValueError('Arquivo GLB inválido ou tamanho inesperado: '+name)
        sizes[kind]=model.stat().st_size
    new_html=transform_html(html,sizes)
    new_js=transform_bundle(original_js)
    digest=hashlib.sha256(new_js.encode('utf-8')).hexdigest()[:12]
    output_js=js_path.with_name(js_path.stem+'-loadprogress-'+digest+'.js')
    new_html=new_html.replace(matches[0], './assets/'+output_js.name, 1)
    (root/'freelite-loading.jpg').write_bytes(raw)
    output_js.write_text(new_js,encoding='utf-8')
    html_path.write_text(new_html,encoding='utf-8')
    print('Tela aplicada com progresso dos downloads reais de personagem e emote')
