#!/usr/bin/env python3
"""Patch a Freelite site/dist after the music patch. No publishing/git operations."""
import argparse,json,os,re,shutil,struct,sys,tempfile,hashlib
from pathlib import Path

MODEL='./assets/models/character_soldier_anim.glb'
CLIP='freelite_emote_lol_experimental.glb'
HEART='<button class="touch-btn t-emote" data-touch="emote" aria-label="Emote de coração (tecla B)"><span>♥</span><small>EMOTE</small></button>'
HOOK='''\n;/* LOL_HOOKS_V1 */(()=>{if(window.__freeliteLolHooksInstalled)return;window.__freeliteLolHooksInstalled=true;window.__freeliteLolRequested=false;const request=()=>{if(document.querySelector(".hud.is-active"))window.__freeliteLolRequested=true};document.addEventListener("keydown",e=>{if(e.code==="KeyL"&&!e.repeat&&!e.target?.matches?.("input,textarea,select,[contenteditable=true]"))request()},true);document.addEventListener("click",e=>{const b=e.target?.closest?.("[data-lol-emote]");if(!b)return;e.preventDefault();e.stopPropagation();request();b.classList.add("is-down");setTimeout(()=>b.classList.remove("is-down"),160)},true)})();\n'''
CSS='/* freelite-lol-emote-v1 */.hud .t-lol{left:max(16px,env(safe-area-inset-left));bottom:calc(max(18px,env(safe-area-inset-bottom)) + 282px);color:#c4b6ff;background:#21183ec7;border-color:#a994ff;border-radius:15px;width:62px;height:56px;font-size:20px;font-weight:900}.hud .t-lol small{color:#f6f2ff;letter-spacing:.08em;font-size:7px;font-weight:900}.hud .t-lol.is-down{background:#5c40a6e6}'
LOAD=('try{let a=await new Xf().loadAsync("./assets/models/freelite_emote_lol_experimental.glb"),o=a.animations.find(e=>e.name==="emote_lol");'
      'if(o)t.animations.push(o);else console.warn("Freelite LOL clip missing")}catch(e){console.warn("Freelite LOL clip failed; original model remains available",e)}')

def glb(p):
 b=p.read_bytes()
 if len(b)<20 or b[:4]!=b'glTF' or struct.unpack_from('<I',b,4)[0]!=2 or struct.unpack_from('<I',b,8)[0]!=len(b): raise ValueError('GLB inválido')
 o=12
 while o+8<=len(b):
  n,k=struct.unpack_from('<I4s',b,o);o+=8
  if o+n>len(b): raise ValueError('Chunk GLB truncado')
  if k==b'JSON':return json.loads(b[o:o+n].decode())
  o+=n
 raise ValueError('JSON ausente no GLB')
def replace(s,a,b,label):
 if s.count(a)!=1:raise ValueError(f'Âncora {label} não é única; sem alterações')
 return s.replace(a,b,1)
def patch(s):
 if 'musica-entrada-alan.mp3' not in s:raise ValueError('Bundle não contém patch de música')
 if MODEL not in s:raise ValueError('URL do modelo base não encontrada')
 if CLIP not in s:
  s=replace(s,'return n.traverse(e=>{','n.traverse(e=>{','loader do clipe')
  s=replace(s,'}}),{scene:n,clips:t.animations,height:i}','}});'+LOAD+';return{scene:n,clips:t.animations,height:i}','retorno do clipe')
 if 'lolTime=0;lolStarted=!1;' not in s:s=replace(s,'actions={};current=``;shootUntil=0;','actions={};current=``;shootUntil=0;lolTime=0;lolStarted=!1;','estado do emote')
 if 'window.__freeliteLolRequested' not in s:
  a='update(e,t,n,r){this.root.visible=t.active'
  b=('update(e,t,n,r){if(Object.prototype.hasOwnProperty.call(t,"emoteTime")&&window.__freeliteLolRequested){window.__freeliteLolRequested=false;'
     'if(t.active&&t.grounded&&t.speed<=.35&&!t.crouch&&!t.aim&&!t.glider&&!t.chute&&t.emoteTime===void 0&&!t.iceWallSelected){this.lolTime=2;this.lolStarted=false}}'
     'if(this.lolTime>0&&(!t.grounded||t.speed>.35||t.glider||t.chute||t.emoteTime!==void 0)){this.lolTime=0;this.actions.emote_lol?.fadeOut(.08);this.lolStarted=false}this.root.visible=t.active')
  s=replace(s,a,b,'update de personagem')
 a=('this.mixer){t.chute?this.fade(`jump`):t.grounded?t.speed>5.2?this.fade(`run`):'
    't.speed>.35?this.fade(`walk`):this.fade(`idle`):this.fade(`jump`,.08);let r=this.actions.run,i=this.actions.walk;')
 if 'this.mixer){if(this.lolTime>0)' not in s:
  b=('this.mixer){if(this.lolTime>0){let o=this.actions.emote_lol;if(o){if(!this.lolStarted){'
     'for(let[name,act]of Object.entries(this.actions))name!==`emote_lol`&&act.fadeOut(.1);o.reset().setLoop(2200,1);'
     'o.clampWhenFinished=!0;o.setEffectiveTimeScale(1).setEffectiveWeight(1).fadeIn(.1).play();this.lolStarted=!0;this.current=`emote_lol`}}'
     'else{this.lolTime=0;this.lolStarted=!1}}else{t.chute?this.fade(`jump`):t.grounded?t.speed>5.2?this.fade(`run`):'
     't.speed>.35?this.fade(`walk`):this.fade(`idle`):this.fade(`jump`,.08)}let r=this.actions.run,i=this.actions.walk;')
  s=replace(s,a,b,'animação de movimento')
 a='n<140&&this.mixer.update(e),t.sinceShot<this.lastShot'
 b='n<140&&(this.mixer.update(e),this.lolTime>0&&(this.lolTime=Math.max(0,this.lolTime-e),this.lolTime===0&&(this.actions.emote_lol?.fadeOut(.12),this.lolStarted=!1))),t.sinceShot<this.lastShot&&this.lolTime<=0'
 if b not in s:s=replace(s,a,b,'duração do emote')
 if 'data-lol-emote' not in s:s=replace(s,HEART,HEART+'\n<button type="button" class="touch-btn t-lol" data-lol-emote aria-label="Emote LOL (tecla L)"><span>LOL</span><small>RIR</small></button>','botão do HUD')
 if 'LOL_HOOKS_V1' not in s:s=s.rstrip()+HOOK
 for x in ('emote_lol','this.lolTime=2','this.lolTime-e','data-lol-emote','LOL_HOOKS_V1'): 
  if x not in s:raise ValueError('Validação JS falhou: '+x)
 return s

def distpath(p):
 for q in (p,p/'dist',p/'site'/'dist'):
  if (q/'index.html').is_file():return q.resolve()
 raise ValueError('Pasta deve ser site/dist, dist ou conter index.html')
def assets(d):
 h=(d/'index.html').read_text(); jm=re.search(r'<script[^>]+src=["\']([^"\']+\.js)',h);cm=re.search(r'<link[^>]+href=["\']([^"\']+\.css)',h)
 if not jm or not cm:raise ValueError('index.html não aponta para JS/CSS')
 def p(ref):
  x=(d/ref.removeprefix('./').split('?',1)[0]).resolve()
  if d not in x.parents or not x.is_file():raise ValueError('Asset referenciado ausente/fora da pasta dist: '+ref)
  return x
 return p(jm[1]),p(cm[1])
def atomic(p,b):
 fd,n=tempfile.mkstemp(dir=p.parent,prefix='.lol-')
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  os.replace(n,p)
 except: 
  try:os.unlink(n)
  except OSError:pass
  raise

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('site_dist',type=Path);ap.add_argument('--glb',required=True,type=Path);ap.add_argument('--dry-run',action='store_true');ap.add_argument('--bundle',type=Path,help='JS específico para validar bundle baixado')
 a=ap.parse_args();g=a.glb.resolve()
 if not g.is_file():raise ValueError('GLB de emote não encontrado')
 gd=glb(g);clip=next((x for x in gd.get('animations',[]) if x.get('name')=='emote_lol'),None)
 if not clip or not clip.get('channels'):raise ValueError("GLB sem canais 'emote_lol'")
 if a.bundle:
  js=a.bundle.resolve();css=None;d=None;orig=None
  if not js.is_file():raise ValueError('Bundle ausente')
 else:
  d=distpath(a.site_dist);js,css=assets(d);orig=d/'assets/models/character_soldier_anim.glb'
  if not orig.is_file():raise ValueError('Modelo atual do Freelite ausente')
  base=glb(orig);bn={n.get('name') for n in base.get('nodes',[]) if n.get('name')};missing={gd['nodes'][c['target']['node']].get('name') for c in clip['channels']} - bn
  if missing:raise ValueError('Esqueleto incompatível: '+', '.join(sorted(x for x in missing if x)))
 old=js.read_text();new=patch(old);co=css.read_text() if css else None;cn=(co if CSS in co else co.rstrip()+'\n'+CSS+'\n') if css else None
 if a.dry_run:
  print(json.dumps({'ok':True,'dry_run':True,'bundle':str(js),'js_changed':new!=old,'css_changed':bool(css and cn!=co),'clip':'emote_lol','duration_seconds':2,'preserves_original_model_heart_and_bot_logic':True},ensure_ascii=False));return 0
 if not d:raise ValueError('Para gravar, passe site/dist (não --bundle)')
 dest=d/'assets/models'/CLIP;dest.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(g,dest)
 atomic(js,new.encode());
 if cn!=co:atomic(css,cn.encode())
 # Content-addressed URLs make browsers fetch the updated code and style.
 html=(d/'index.html').read_text()
 for asset in (js,css):
  data=asset.read_bytes(); fresh=asset.with_name(asset.stem+'-lol-'+hashlib.sha256(data).hexdigest()[:12]+asset.suffix)
  if fresh!=asset: atomic(fresh,data)
  if asset.name not in html: raise ValueError('Arquivo não referenciado no HTML: '+asset.name)
  html=html.replace(asset.name,fresh.name)
 atomic(d/'index.html',html.encode())
 credit=Path('.github/deploy-overlay/CREDITOS-EMOTE-LOL.md')
 if credit.exists(): shutil.copyfile(credit,d/'CREDITOS-EMOTE-LOL.md')
 print(json.dumps({'ok':True,'bundle':str(js),'css':str(css),'asset':str(dest),'keyboard':'L','mobile_button':'LOL','duration_seconds':2,'preserves_original_model_heart_and_bot_logic':True},ensure_ascii=False));return 0
if __name__=='__main__':
 try:raise SystemExit(main())
 except Exception as e:print('ERRO:',e,file=sys.stderr);raise SystemExit(2)
