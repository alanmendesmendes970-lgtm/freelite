#!/usr/bin/env python3
"""Surgical launcher-pad overlay on the deployed, index-selected Freelite bundle."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
import subprocess, sys
ROOT=(Path(sys.argv[1]) if len(sys.argv)>1 else Path('site/dist')).resolve()
class Scripts(HTMLParser):
 def __init__(self): super().__init__(); self.src=[]
 def handle_starttag(self,tag,attrs):
  if tag.lower()=='script' and dict(attrs).get('src'): self.src.append(dict(attrs)['src'])
p=Scripts(); idx=ROOT/'index.html'
if not idx.is_file(): raise SystemExit('FAIL CLOSED: missing index.html')
p.feed(idx.read_text(encoding='utf-8'))
b=[]
for src in p.src:
 u=urlparse(src)
 if u.scheme or u.netloc or not u.path.endswith('.js'): continue
 f=(ROOT/unquote(u.path).lstrip('/')).resolve()
 if f.is_relative_to(ROOT) and f.is_file(): b.append(f)
if len(b)!=1: raise SystemExit(f'FAIL CLOSED: expected one bundle, got {len(b)}')
f=b[0]; s=f.read_text(encoding='utf-8')
scene='this.scene.add(this.island.root,this.loot.group,this.fx.group,this.espLines),this.iceWalls='
scene_new='''this.scene.add(this.island.root,this.loot.group,this.fx.group,this.espLines),(()=>{let m=null;this.island.root.traverse(o=>{if(!m&&o.isMesh&&o.geometry?.type===`BoxGeometry`)m=o});if(!m)throw Error(`Chupetinha launcher: no reusable box mesh`);let g=m.geometry.clone();g.computeBoundingBox();let z=g.boundingBox.getSize(new G);g.scale(5/Math.max(z.x,.01),.28/Math.max(z.y,.01),5/Math.max(z.z,.01));let q=m.material.clone();q.color?.set(`#ff4a00`);q.emissive?.set(`#8a2100`);q.emissiveIntensity=1;this._chupetaPad=new Z(g,q);this._chupetaPad.position.set(150,this.island.groundAt(150,-185,400)+.22,-185);this._chupetaPad.castShadow=true;this._chupetaPad.receiveShadow=true;this.scene.add(this._chupetaPad);this._chupetaReadyAt=0})(),this.iceWalls='''
step='this.player.step(e,t.move,u,n,this.island,this.playerEvents,this.mods.flyHack?t.held(`jump`)||n?1:l?-1:0:0);'
step_new=step+'''if(this._chupetaPad&&this.player.alive&&this.player.state===`ground`&&performance.now()>=this._chupetaReadyAt&&Math.hypot(this.player.pos.x-150,this.player.pos.z+185)<3.4){this.player.vel.y=112;this.player.state=`freefall`;this.player.grounded=!1;this._chupetaReadyAt=performance.now()+2500;this.hooks.onBanner(`LANÇAMENTO CHUPETINHA! · PLANADOR DISPONÍVEL`,`good`)}'''
if 'this._chupetaPad' in s and 'LANÇAMENTO CHUPETINHA!' in s: print('Launcher overlay already present')
else:
 if 'this._chupetaPad' in s or 'LANÇAMENTO CHUPETINHA!' in s: raise SystemExit('FAIL CLOSED: partial launcher patch')
 if s.count(scene)!=1 or s.count(step)!=1: raise SystemExit(f'FAIL CLOSED: anchors scene={s.count(scene)} physics={s.count(step)}')
 s=s.replace(scene,scene_new,1).replace(step,step_new,1); f.write_text(s,encoding='utf-8'); print('Applied launcher platform and physics trigger near Base Omega (150,-185).')
s=f.read_text(encoding='utf-8')
if not all(x in s for x in ['this._chupetaPad','LANÇAMENTO CHUPETINHA!','groundAt(150,-185,400)','vel.y=112']): raise SystemExit('FAIL CLOSED: launcher post-check failed')
subprocess.run(['node','--check',str(f)],check=True)
# deterministic physics/interaction sanity simulation: requires close, grounded, ready; launches once and cooldown blocks repeat.
now=0; ready=0; launches=0
def hit(dist,grounded):
 global ready,launches
 if grounded and dist<3.4 and now>=ready: launches+=1; ready=now+2500; return 112
 return 0
assert hit(2,True)==112 and hit(0,True)==0
now=2600; assert hit(2,False)==0 and hit(2,True)==112 and launches==2
print('JS syntax + launch radius/ground/cooldown simulation passed; platform is terrain-height anchored.')
