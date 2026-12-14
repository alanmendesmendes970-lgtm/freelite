#!/usr/bin/env python3
"""Fail-closed patch for glider controls in the JS bundle selected by index.html."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
import subprocess, sys
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("site/dist")
ROOT = ROOT.resolve()
class Scripts(HTMLParser):
    def __init__(self): super().__init__(); self.src = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            src = dict(attrs).get("src")
            if src: self.src.append(src)
idx = ROOT / "index.html"
if not idx.is_file(): raise SystemExit(f"FAIL CLOSED: missing {idx}")
p = Scripts(); p.feed(idx.read_text(encoding="utf-8"))
bundles = []
for src in p.src:
    u = urlparse(src)
    if u.scheme or u.netloc or not u.path.endswith(".js"): continue
    f = (ROOT / unquote(u.path).lstrip("/")).resolve()
    if f.is_relative_to(ROOT) and f.is_file(): bundles.append(f)
if len(bundles) != 1: raise SystemExit(f"FAIL CLOSED: expected one index-selected JS bundle, got {len(bundles)}")
path = bundles[0]
s = path.read_text(encoding="utf-8")
old_deploy = 'this.state=`glide`,this.gliderDiving=!1,this.vel.y=Math.max(this.vel.y,-7.5)'
new_deploy = 'this.state=`glide`,this.gliderDiving=!1,this.gliderHeading=this.yaw,this.gliderDescentStage=0,this.vel.y=Math.max(this.vel.y,-7.5)'
old_dive = 'diveGlider(){return!this.alive||this.state!==`glide`||this.gliderDiving?!1:(this.gliderDiving=!0,!0)}'
new_dive = 'diveGlider(){if(!this.alive||this.state!==`glide`)return!1;this.gliderDescentStage??=0;if(this.gliderDescentStage===0){this.gliderDescentStage=1;this.gliderDiving=!1;return!0}return this.gliderDescentStage===1?(this.gliderDescentStage=2,this.gliderDiving=!0):(this.gliderDescentStage=1,this.gliderDiving=!1),!0}'
old_glide = 'else if(this.state===`glide`){let n=new G(-Math.sin(this.yaw),0,-Math.cos(this.yaw)),r=new G(Math.cos(this.yaw),0,-Math.sin(this.yaw)),a=U.clamp(t.y,-1,1),o=U.clamp(t.x,-1,1),s=Rh+a*2.2,c=o*4.2,l=n.x*s+r.x*c,u=n.z*s+r.z*c;this.vel.x=U.damp(this.vel.x,l,zh,e),this.vel.z=U.damp(this.vel.z,u,zh,e);let d=Math.hypot(this.vel.x,this.vel.z),f=U.clamp((d-8)*.42,0,3.3),p=U.clamp(7.4-f-a*.75,3.6,9.2);this.gliderDiving&&(p=Math.min(19,p+8.5));let m=i.groundAt(this.pos.x,this.pos.z,this.pos.y);if(Number.isFinite(m)){let e=Math.max(0,this.pos.y-m),t=U.clamp((Vh-e)/Vh,0,1);p=U.lerp(p,Hh,t)}this.vel.y=U.damp(this.vel.y,-p,Bh,e)}'
new_glide = 'else if(this.state===`glide`){this.gliderHeading??=this.yaw;let a=U.clamp(t.y,-1,1),o=U.clamp(t.x,-1,1);this.gliderHeading-=o*4.2*e;let n=new G(-Math.sin(this.gliderHeading),0,-Math.cos(this.gliderHeading)),r=new G(Math.cos(this.gliderHeading),0,-Math.sin(this.gliderHeading)),s=Rh+a*2.2,c=0,l=n.x*s+r.x*c,u=n.z*s+r.z*c;this.vel.x=U.damp(this.vel.x,l,zh,e),this.vel.z=U.damp(this.vel.z,u,zh,e);let d=Math.hypot(this.vel.x,this.vel.z),f=U.clamp((d-8)*.42,0,3.3),p=U.clamp(7.4-f-a*.75,3.6,9.2);this.gliderDiving&&(p=Math.min(19,p+8.5));let m=i.groundAt(this.pos.x,this.pos.z,this.pos.y);if(Number.isFinite(m)){let e=Math.max(0,this.pos.y-m),t=U.clamp((Vh-e)/Vh,0,1);p=U.lerp(p,Hh,t)}this.vel.y=U.damp(this.vel.y,-p,Bh,e)}'
checks = [(old_deploy,new_deploy),(old_dive,new_dive),(old_glide,new_glide)]
if all(new in s for _,new in checks):
    print(f"Glider controls already patched: {path}")
else:
    for old,new in checks:
        n=s.count(old)
        if n != 1: raise SystemExit(f"FAIL CLOSED: expected one unique glider anchor in {path}, found {n}")
    for old,new in checks: s=s.replace(old,new,1)
    path.write_text(s,encoding="utf-8")
    print(f"Patched glider flight steering and descent cycle in index-selected bundle: {path}")
s=path.read_text(encoding="utf-8")
if not all(new in s for _,new in checks): raise SystemExit("FAIL CLOSED: post-patch verification failed")
subprocess.run(["node","--check",str(path)],check=True)
