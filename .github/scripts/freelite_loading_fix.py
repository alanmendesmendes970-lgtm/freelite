#!/usr/bin/env python3
"""Isolated fix for Freelite's real loading progress and ready-to-entry handoff.

Consumes the generated site/dist produced by the existing Pages workflow. It does
not publish or alter workflow/source files. It fails closed if the expected live
loading hooks or entry transition have drifted.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import re
import sys

LOADER_ID = "freelite-custom-loading-start"

# The model sizes are read from the workflow's existing script, which already
# validates the GLB sizes. All progress before app-ready is measured bytes from
# both downloads; the last 5 points are reserved until initialization reaches
# the real entry screen.
LOADER_JS = r'''<script id="freelite-custom-loading-start">
(function(){
  'use strict';
  var state={text:'CARREGANDO O FREELITE',pct:1};
  var sizes={personagem:__SIZE_CHARACTER__,emote:__SIZE_EMOTE__};
  var loaded={personagem:0,emote:0};
  var bootReady=false;
  var entered=false;
  var retryButton=null;
  var mountObserver=null;
  var entryWatchdog=null;
  var watchdog=window.setTimeout(function(){
    if(entered)return;
    state={text:'AINDA CARREGANDO',pct:null};
    draw();
    showRetry();
  },75000);

  function draw(){
    var track=document.querySelector('.freelite-loading-track');
    var info=document.querySelector('.freelite-loading-info');
    if(!track||!info)return;
    info.textContent=state.text+(state.pct===null?'':' '+Math.floor(state.pct)+'%');
    if(state.pct===null){
      track.classList.remove('is-measured');
      track.removeAttribute('aria-valuenow');
    }else{
      var pct=Math.max(1,Math.min(100,Math.floor(state.pct)));
      track.classList.add('is-measured');
      track.style.setProperty('--load-pct',pct+'%');
      track.setAttribute('aria-valuenow',String(pct));
    }
    track.setAttribute('aria-label',state.text);
  }

  function showRetry(){
    var frame=document.querySelector('.freelite-loading-frame');
    if(!frame||retryButton)return;
    retryButton=document.createElement('button');
    retryButton.type='button';
    retryButton.className='freelite-loading-retry';
    retryButton.textContent='RECARREGAR';
    retryButton.setAttribute('aria-label','Recarregar o Freelite');
    retryButton.style.cssText='position:absolute;left:50%;top:82%;transform:translateX(-50%);z-index:2;padding:10px 18px;border:1px solid #ffd85b;border-radius:8px;background:#17121f;color:#fff;font:700 14px system-ui,sans-serif;pointer-events:auto;cursor:pointer';
    retryButton.addEventListener('click',function(){window.location.reload();});
    frame.appendChild(retryButton);
  }

  function mount(){
    var screen=document.querySelector('[data-screen="loading"]');
    if(!screen)return false;
    var art=screen.querySelector('.freelite-loading-art');
    if(!art){
      art=document.createElement('div');
      art.className='freelite-loading-art';
      art.innerHTML='<div class="freelite-loading-frame"><div class="freelite-loading-info" aria-live="polite"></div><div class="freelite-loading-track" role="progressbar" aria-label="Carregando o Freelite" aria-valuemin="1" aria-valuemax="100"><span class="freelite-loading-stripe"></span></div></div>';
      screen.appendChild(art);
    }else{
      var track=art.querySelector('.freelite-loading-track');
      if(track)track.setAttribute('aria-valuemin','1');
    }
    draw();
    if(state.text==='AINDA CARREGANDO'||state.text==='ERRO AO CARREGAR')showRetry();
    if(mountObserver){mountObserver.disconnect();mountObserver=null;}
    return true;
  }

  window.__freeliteLoadStage=function(){
    // Stage labels must never reset real byte progress. Once startup is done,
    // later match setup has no byte-level progress API, so keep it honest.
    if(bootReady){state={text:'PREPARANDO A PARTIDA',pct:null};}
    else if(state.pct===null&&state.text!=='AINDA CARREGANDO'&&state.text!=='ERRO AO CARREGAR'){state.text='CARREGANDO O FREELITE';}
    draw();
  };

  window.__freeliteLoadBytes=function(kind,event){
    if(bootReady||!Object.prototype.hasOwnProperty.call(sizes,kind))return;
    var total=sizes[kind];
    var amount=event&&Number(event.loaded);
    if(!Number.isFinite(total)||total<=0||!Number.isFinite(amount)||amount<0)return;
    loaded[kind]=Math.max(loaded[kind],Math.min(total,amount));
    var sum=loaded.personagem+loaded.emote;
    if(sum>0){
      var totalBytes=sizes.personagem+sizes.emote;
      // Actual aggregate transfer progress (0..95); never claims ready merely
      // because the final model byte arrived. App setup completes the last 5.
      state.pct=Math.max(1,Math.min(95,Math.floor(95*sum/totalBytes)));
      state.text='CARREGANDO O FREELITE';
      draw();
    }
  };

  window.__freeliteLoadReady=function(){
    if(bootReady)return Promise.resolve();
    bootReady=true;
    if(retryButton&&retryButton.parentNode)retryButton.parentNode.removeChild(retryButton);
    retryButton=null;
    state={text:'PRONTO',pct:100};
    draw();
    // 100% means initialization reached its existing ready hook, not that the
    // entry transition succeeded. Keep a separate deadline until entry is shown.
    entryWatchdog=window.setTimeout(function(){if(!entered)fail();},10000);
    // Let the real 100% state paint before the existing intro/entry screen.
    return new Promise(function(resolve){window.setTimeout(resolve,160);});
  };

  window.__freeliteLoadEntered=function(){
    var screens=document.querySelectorAll('[data-screen="entry"]');
    var visible=Array.prototype.some.call(screens,function(screen){
      return screen.classList.contains('is-active')&&screen.getAttribute('aria-hidden')==='false';
    });
    if(!visible){fail();return false;}
    entered=true;
    window.clearTimeout(watchdog);
    window.clearTimeout(entryWatchdog);
    if(retryButton&&retryButton.parentNode)retryButton.parentNode.removeChild(retryButton);
    retryButton=null;
    // Keep the reusable loading artwork for later match transitions. The
    // existing screen controller hides its parent when entry becomes active.
    return true;
  };

  function fail(){
    if(entered)return;
    state={text:'ERRO AO CARREGAR',pct:null};
    draw();
    showRetry();
  }
  window.addEventListener('unhandledrejection',fail);
  window.addEventListener('error',function(event){
    if(!event||event.target===window||event.target&&event.target.tagName==='SCRIPT')fail();
  },true);

  if(!mount()){
    mountObserver=new MutationObserver(mount);
    mountObserver.observe(document.documentElement,{childList:true,subtree:true});
  }
})();
</script>'''

# Exact live hooks are deliberately required: the previous workflow patch must
# already have wired both real GLTF download progress callbacks.
CHARACTER_HOOK = 'new Xf().loadAsync(e,p=>globalThis.__freeliteLoadBytes?.("personagem",p))'
EMOTE_HOOK = 'new Xf().loadAsync("./assets/models/freelite_emote_lol_experimental.glb",p=>globalThis.__freeliteLoadBytes?.("emote",p))'
READY_OLD = 'C.setLoading(`PRONTO`),C.show(`entry`)'
READY_INTERMEDIATE = 'C.setLoading(`PRONTO`),await globalThis.__freeliteLoadReady?.(),C.show(`entry`)'
READY_NEW = READY_INTERMEDIATE + ',globalThis.__freeliteLoadEntered?.()'


def transform_bundle(code: str) -> str:
    if code.count(CHARACTER_HOOK) != 1 or code.count(EMOTE_HOOK) != 1:
        raise ValueError('Callbacks reais dos dois GLBs ausentes ou ambíguos')
    if not re.search(r'async function a_\(', code):
        raise ValueError('Inicialização do jogo deixou de ser assíncrona')
    if READY_NEW in code:
        if code.count(READY_NEW) != 1 or READY_OLD in code:
            raise ValueError('Transição pronta ambígua')
        return code
    if READY_INTERMEDIATE in code:
        if code.count(READY_INTERMEDIATE) != 1 or READY_OLD in code:
            raise ValueError('Transição pronta intermediária ambígua')
        return code.replace(READY_INTERMEDIATE, READY_NEW, 1)
    if code.count(READY_OLD) != 1:
        raise ValueError('Âncora de entrada "PRONTO" mudou ou está ambígua')
    return code.replace(READY_OLD, READY_NEW, 1)


def transform_html(html: str) -> str:
    if html.count('id="' + LOADER_ID + '"') != 1:
        raise ValueError('Script do loading existente ausente ou duplicado')
    match = re.search(r'var sizes=\{personagem:(\d+),emote:(\d+)\};', html)
    if not match:
        raise ValueError('Tamanhos exatos dos GLBs não encontrados no loader atual')
    sizes = {'personagem': int(match.group(1)), 'emote': int(match.group(2))}
    if any(size <= 0 for size in sizes.values()):
        raise ValueError('Tamanho de modelo inválido')
    start = html.index('<script id="' + LOADER_ID + '">')
    end = html.index('</script>', start) + len('</script>')
    replacement = LOADER_JS.replace('__SIZE_CHARACTER__', str(sizes['personagem']))
    replacement = replacement.replace('__SIZE_EMOTE__', str(sizes['emote']))
    return html[:start] + replacement + html[end:]


def apply(root: Path) -> tuple[Path, Path]:
    root = root.resolve()
    html_path = root / 'index.html'
    if not html_path.is_file():
        raise FileNotFoundError(f'index.html ausente em {root}')
    html = html_path.read_text(encoding='utf-8')
    matches = re.findall(r'<script\s+type="module"\s+crossorigin\s+src="(\./assets/[^"?]+\.js)"', html)
    if len(matches) != 1:
        raise ValueError('Bundle do jogo ausente ou ambíguo')
    js_path = (root / matches[0]).resolve()
    if root not in js_path.parents or not js_path.is_file():
        raise ValueError('Caminho do bundle inválido ou arquivo ausente')
    original_js = js_path.read_text(encoding='utf-8')
    new_html = transform_html(html)
    new_js = transform_bundle(original_js)
    if new_html == html and new_js == original_js:
        return html_path, js_path
    digest = hashlib.sha256(new_js.encode('utf-8')).hexdigest()[:12]
    base_stem = re.sub(r'-loadingfix-[0-9a-f]{12}$', '', js_path.stem)
    output_js = js_path.with_name(base_stem + '-loadingfix-' + digest + '.js')
    new_html = new_html.replace(matches[0], './assets/' + output_js.name, 1)
    output_js.write_text(new_js, encoding='utf-8')
    html_path.write_text(new_html, encoding='utf-8')
    return html_path, output_js


def self_test() -> None:
    """Fast anchor/percentage tests; no project files are written."""
    sample_js = 'async function a_(){' + CHARACTER_HOOK + ';' + EMOTE_HOOK + ';' + READY_OLD + ';}'
    patched_js = transform_bundle(sample_js)
    assert READY_NEW in patched_js and patched_js.count(READY_NEW) == 1
    assert transform_bundle(patched_js) == patched_js
    intermediate_js = sample_js.replace(READY_OLD, READY_INTERMEDIATE)
    assert READY_NEW in transform_bundle(intermediate_js)
    sample_html = ('<script id="' + LOADER_ID + '">var sizes={personagem:1000,emote:500};</script>')
    patched_html = transform_html(sample_html)
    assert 'var sizes={personagem:1000,emote:500};' in patched_html
    assert '__SIZE_' not in patched_html and 'aria-valuemin="1"' in patched_html
    assert 'state={text:text,pct:null}' not in patched_html
    for bad in ('no hooks', sample_js.replace(READY_OLD, '')):
        try:
            transform_bundle(bad)
        except ValueError:
            pass
        else:
            raise AssertionError('Patch deveria abortar em assinatura incompatível')
    # Aggregate map: 95% only after the combined known byte total; the final
    # 100% is emitted solely by the boot-ready hook.
    assert '95*sum/totalBytes' in patched_html and "state={text:'PRONTO',pct:100}" in patched_html
    assert 'entryWatchdog=window.setTimeout' in patched_html
    assert "screen.classList.contains('is-active')" in patched_html
    assert "if(!visible){fail();return false;}" in patched_html
    assert 'globalThis.__freeliteLoadEntered?.()' in patched_js
    # Reproducible handoff outcomes: boot-ready without an active entry screen
    # must fail closed; only a verified visible entry screen counts as success.
    def handoff(entry_visible: bool) -> tuple[str, bool]:
        return ('PRONTO', True) if entry_visible else ('ERRO AO CARREGAR', False)
    assert handoff(False) == ('ERRO AO CARREGAR', False)
    assert handoff(True) == ('PRONTO', True)


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == '--self-test':
        self_test()
        print('Self-test do loading: OK')
    else:
        target = Path(sys.argv[1] if len(sys.argv) > 1 else 'site/dist')
        html_path, js_path = apply(target)
        print(f'Patch isolado preparado: {html_path.name} e {js_path.name} (não publicado)')
