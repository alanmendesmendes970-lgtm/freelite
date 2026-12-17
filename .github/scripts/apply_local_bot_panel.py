#!/usr/bin/env python3
"""Extend the local bot test panel in the deployed Freelite bundle."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
import subprocess
import sys


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.styles = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag.lower() == "script" and attrs.get("src"):
            self.scripts.append(attrs["src"])
        if tag.lower() == "link" and attrs.get("rel") == "stylesheet" and attrs.get("href"):
            self.styles.append(attrs["href"])


def local_asset(root: Path, url: str) -> Path:
    parsed = urlparse(url)
    if parsed.scheme or parsed.netloc:
        raise SystemExit(f"FAIL CLOSED: external asset is not supported: {url}")
    path = (root / unquote(parsed.path).lstrip("/")).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise SystemExit(f"FAIL CLOSED: missing or out-of-root asset: {url}")
    return path


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"FAIL CLOSED: expected one {label} anchor, found {count}")
    return source.replace(old, new, 1)


root = Path(sys.argv[1] if len(sys.argv) > 1 else "site/dist").resolve()
index = root / "index.html"
if not index.is_file():
    raise SystemExit(f"FAIL CLOSED: deployment entry point not found: {index}")

parser = Assets()
parser.feed(index.read_text(encoding="utf-8"))
if len(parser.scripts) != 1 or len(parser.styles) != 1:
    raise SystemExit("FAIL CLOSED: expected one local game script and one stylesheet")
script = local_asset(root, parser.scripts[0])
style = local_asset(root, parser.styles[0])
source = script.read_text(encoding="utf-8")
if "LOCAL_BOT_PANEL_V2" in source:
    print("Local bot panel already extended.")
    raise SystemExit(0)

source = replace_once(
    source,
    '<label class="hacker-toggle"><span>Auto trocar arma <small>quando acabar munição</small></span><input type="checkbox" data-mod="autoSwap"><i></i></label>',
    '''<label class="hacker-toggle"><span>Auto trocar arma <small>quando acabar munição</small></span><input type="checkbox" data-mod="autoSwap"><i></i></label>
          <label class="hacker-toggle"><span>ESP esqueleto <small>estrutura visual dos bots</small></span><input type="checkbox" data-mod="espSkeleton"><i></i></label>
          <label class="hacker-toggle"><span>Munição infinita <small>somente nesta partida local</small></span><input type="checkbox" data-mod="infiniteAmmo"><i></i></label>
          <label class="hacker-toggle"><span>Holograma <small>brilho colorido no personagem</small></span><input type="checkbox" data-mod="hologram"><i></i></label>
          <label class="hacker-color"><span>Cor do holograma</span><input type="color" value="#55eeff" data-hologram-color aria-label="Cor do holograma"></label>
          <label class="hacker-toggle"><span>Granadas no avião <small>rajada contra bots durante a queda</small></span><input type="checkbox" data-mod="planeGrenades"><i></i></label>
          <label class="hacker-toggle"><span>Eliminar quem saltar <small>crédito de abate para você</small></span><input type="checkbox" data-mod="killJumpers"><i></i></label>''',
    "panel controls",
)
source = replace_once(
    source,
    "mods={aimbot:!1,espLine:!1,aimCover:!1,planeAim:!1,flyHack:!1,flySpeed:18,autoSwap:!1};planeAimTimer=0;aimTargetId=-1;",
    "mods={aimbot:!1,espLine:!1,aimCover:!1,planeAim:!1,flyHack:!1,flySpeed:18,autoSwap:!1,espSkeleton:!1,infiniteAmmo:!1,hologram:!1,hologramColor:`#55eeff`,planeGrenades:!1,killJumpers:!1};planeAimTimer=0;planeGrenadeTimer=0;aimTargetId=-1;",
    "local mod state",
)
source = replace_once(
    source,
    "aimTargetId=-1;espLines;constructor(e,t,n,r){",
    "aimTargetId=-1;espSkeletonLines;espLines;constructor(e,t,n,r){",
    "ESP skeleton field",
)
source = replace_once(
    source,
    "this.espLines.frustumCulled=!1,this.espLines.renderOrder=1e3,this.scene.add(this.espLines),this.chars=new km(r,gf.run.players)",
    "this.espLines.frustumCulled=!1,this.espLines.renderOrder=1e3,this.scene.add(this.espLines),(()=>{let e=new Fr,t=new xr(new Float32Array(3528),3);t.setUsage($e),e.setAttribute(`position`,t),e.setDrawRange(0,0),this.espSkeletonLines=new Xi(e,new Ri({color:`#ff6574`,transparent:!0,opacity:.9,depthTest:!1,depthWrite:!1})),this.espSkeletonLines.frustumCulled=!1,this.espSkeletonLines.renderOrder=1001})(),this.chars=new km(r,gf.run.players)",
    "ESP skeleton geometry",
)
source = replace_once(
    source,
    "this.scene.add(this.island.root,this.loot.group,this.fx.group,this.espLines),(()=>{let g=new la(5,.28,5)",
    "this.scene.add(this.island.root,this.loot.group,this.fx.group,this.espLines,this.espSkeletonLines),(()=>{let g=new la(5,.28,5)",
    "ESP skeleton scene registration",
)
source = replace_once(
    source,
    "updateEspLines(){this.espLines.visible=this.mods.espLine&&this.phase!==`loading`;let e=this.espLines.geometry.getAttribute(`position`),t=e.array,n=this.player.camera.position,r=0;if(this.espLines.visible&&this.bots)for(let e of this.bots.targets()){if(r>=49)break;let i=r*6;t[i]=n.x,t[i+1]=n.y,t[i+2]=n.z,t[i+3]=e.x,t[i+4]=e.y+e.height-.16,t[i+5]=e.z,r+=1}e.needsUpdate=!0,this.espLines.geometry.setDrawRange(0,r*2)}",
    "updateEspLines(){this.espLines.visible=this.mods.espLine&&this.phase!==`loading`;let e=this.espLines.geometry.getAttribute(`position`),t=e.array,n=this.player.camera.position,r=0;if(this.espLines.visible&&this.bots)for(let e of this.bots.targets()){if(r>=49)break;let i=r*6;t[i]=n.x,t[i+1]=n.y,t[i+2]=n.z,t[i+3]=e.x,t[i+4]=e.y+e.height-.16,t[i+5]=e.z,r+=1}e.needsUpdate=!0,this.espLines.geometry.setDrawRange(0,r*2),this.updateEspSkeleton()}updateEspSkeleton(){this.espSkeletonLines.visible=this.mods.espSkeleton&&this.phase!==`loading`;let e=this.espSkeletonLines.geometry.getAttribute(`position`),t=e.array,n=0;if(this.espSkeletonLines.visible&&this.bots)for(let r of this.bots.list){if(n>=49||!r.alive||r.downed||!r.dropped)continue;let i=new G(Math.cos(r.yaw),0,-Math.sin(r.yaw)),o=(e,t,n)=>new G(r.pos.x+i.x*t,r.pos.y+n,r.pos.z+i.z*t),s=o(0,0,1.58),c=o(0,0,1.38),l=o(0,0,.82),u=o(0,-.24,1.3),d=o(0,-.32,1.03),f=o(0,-.38,.98),p=o(0,.24,1.3),m=o(0,.32,1.03),h=o(0,.38,.98),g=o(0,-.14,.46),y=o(0,-.14,.08),b=o(0,.14,.46),v=o(0,.14,.08),x=[[s,c],[c,l],[c,u],[u,d],[d,f],[c,p],[p,m],[m,h],[l,g],[g,y],[l,b],[b,v]];let segmentIndex=0;for(let e of x){let offset=n*72+segmentIndex*6;t[offset]=e[0].x,t[offset+1]=e[0].y,t[offset+2]=e[0].z,t[offset+3]=e[1].x,t[offset+4]=e[1].y,t[offset+5]=e[1].z,segmentIndex++}n++}e.needsUpdate=!0,this.espSkeletonLines.geometry.setDrawRange(0,n*24)}setHologramColor(e){this.mods.hologramColor=e,this.chars.views[0]?.setEmissive(e,this.mods.hologram?.7:0)}setHologram(e){this.mods.hologram=e,this.chars.views[0]?.setEmissive(this.mods.hologramColor,e?.7:0)}",
    "ESP and hologram hooks",
)
source = replace_once(
    source,
    "this.onPlayerShot(e.id,n),this.mods.autoSwap&&this.player.weapon?.mag===0",
    "this.onPlayerShot(e.id,n),this.mods.infiniteAmmo&&(e.mag=vf[e.id].magazine),this.mods.autoSwap&&this.player.weapon?.mag===0",
    "infinite-ammo hook",
)
source = replace_once(
    source,
    "this.bots.update(e,this.botContext()),this.zone.update(e);return}if(this.phase===`ended`)",
    "this.bots.update(e,this.botContext()),this.mods.killJumpers&&this.killJumpingBots(),this.mods.planeGrenades&&(this.planeGrenadeTimer-=e,this.planeGrenadeTimer<=0&&(this.dropPlaneGrenade(),this.planeGrenadeTimer=.65)),this.updateGrenades(e),this.zone.update(e);return}if(this.phase===`ended`)",
    "airplane mod update",
)
source = replace_once(
    source,
    "setHologramColor(e){",
    "killJumpingBots(){for(let e of this.bots.list)if(e.alive&&e.dropped&&e.state===`drop`){let t=e.health+e.shield,n=this.bots.damage(e.id,1e5,!0,this.botContext());n&&(this.player.kills++,this.player.damageDealt+=t,this.onBotKilled(n,`você`))}}dropPlaneGrenade(){if(this.grenades.length<8)this.grenades.push({pos:this.planePos.clone(),vel:new W(0,0,0),timer:4.5})}updateGrenades(e){for(let t of this.grenades){t.timer-=e,t.vel.y-=22*e,t.pos.addScaledVector(t.vel,e);let n=this.island.groundAt(t.pos.x,t.pos.z,t.pos.y);t.pos.y<n+.2&&(t.pos.y=n+.2,t.vel.set(0,0,0)),t.timer<=0&&(this.explode(t.pos),t.timer=99)}this.grenades=this.grenades.filter(e=>e.timer<90)}setHologramColor(e){",
    "airplane mod methods",
)
source = replace_once(
    source,
    "for(let t of this.grenades){t.timer-=e,t.vel.y-=22*e,t.pos.addScaledVector(t.vel,e);let n=this.island.groundAt(t.pos.x,t.pos.z,t.pos.y);t.pos.y<n+.2&&(t.pos.y=n+.2,t.vel.set(0,0,0)),t.timer<=0&&(this.explode(t.pos),t.timer=99)}this.grenades=this.grenades.filter(e=>e.timer<90),this.loot.update(e,this.elapsed)",
    "this.updateGrenades(e),this.loot.update(e,this.elapsed)",
    "shared grenade update",
)
source = replace_once(
    source,
    "n.addEventListener(`input`,()=>{r.textContent=n.value,this.options.onFlySpeed(Number(n.value))});for(let e of this.host.querySelectorAll(`[data-action]`))",
    "n.addEventListener(`input`,()=>{r.textContent=n.value,this.options.onFlySpeed(Number(n.value))});let color=this.host.querySelector(`[data-hologram-color]`);color.addEventListener(`input`,()=>this.options.onHologramColor(color.value));for(let e of this.host.querySelectorAll(`[data-action]`))",
    "hologram color input",
)
source = replace_once(
    source,
    "onToggle:(e,t)=>{y.mods[e]=t},onFlySpeed:e=>{y.mods.flySpeed=e}",
    "onToggle:(e,t)=>{y.mods[e]=t,e===`hologram`&&y.setHologram(t)},onHologramColor:e=>y.setHologramColor(e),onFlySpeed:e=>{y.mods.flySpeed=e}",
    "hologram panel callback",
)
source = replace_once(
    source,
    "window.addEventListener(`blur`,()=>{this.dragging=null}),window.addEventListener(`resize`,this.keepPanelInViewport)",
    """window.addEventListener(`blur`,()=>{this.dragging=null}),(()=>{let e=new Set,t=!1,n=!1,r=0,i=0,a=0;document.addEventListener(`pointerdown`,o=>{if(this.host.hidden||o.pointerType!==`touch`||o.target.closest?.(`.hacker-panel-host`))return;e.add(o.pointerId),e.size===3&&(t=!0,n=!1,a=performance.now(),o.preventDefault(),o.stopImmediatePropagation()),e.size>3&&(t=!1)},{capture:!0}),document.addEventListener(`pointermove`,o=>{e.has(o.pointerId)&&(Math.hypot(o.movementX,o.movementY)>14&&(n=!0),t&&(o.preventDefault(),o.stopImmediatePropagation()))},{capture:!0}),document.addEventListener(`pointerup`,o=>{if(!e.has(o.pointerId))return;t&&(o.preventDefault(),o.stopImmediatePropagation()),e.delete(o.pointerId),e.size===0&&(t&&!n&&performance.now()-a<900?(performance.now()-i<1500?r++:r=1,i=performance.now(),r>=3&&(this.setOpen(!this.isOpen()),r=0)):r=0,t=!1)},{capture:!0}),document.addEventListener(`pointercancel`,o=>{e.delete(o.pointerId),e.size===0&&(t=!1,r=0)},{capture:!0})})(),window.addEventListener(`resize`,this.keepPanelInViewport)""",
    "three-finger triple-tap gesture",
)
source += "\n;/* LOCAL_BOT_PANEL_V2 */\n"
subprocess.run(["node", "--check", str(script)], check=True)
script.write_text(source, encoding="utf-8")

css = style.read_text(encoding="utf-8") + """
.hacker-color{display:flex;justify-content:space-between;align-items:center;min-height:44px;padding:7px 2px;border-bottom:1px solid #332124;font-size:12px;font-weight:700}
.hacker-color input{width:48px;height:30px;padding:2px;border:1px solid #a3283a;border-radius:6px;background:#1a1012;cursor:pointer}
"""
new_style = style.with_name(f"{style.stem}-bot-panel-{sha256(css.encode()).hexdigest()[:10]}{style.suffix}")
new_style.write_text(css, encoding="utf-8")
html = replace_once(
    index.read_text(encoding="utf-8"),
    parser.styles[0],
    parser.styles[0].replace(style.name, new_style.name),
    "stylesheet URL",
)
index.write_text(html, encoding="utf-8")
print(f"Extended local bot panel in {script.name}; added stylesheet {new_style.name}.")
