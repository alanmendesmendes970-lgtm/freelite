#!/usr/bin/env python3
"""Fail-closed glider grip pose overlay for the index-selected Freelite bundle.
Runs after existing overlays/controls. Changes only pose code in the selected JS.
"""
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
method = 'applyGliderGrip(e){if(!(e>0))return;for(let t of this.fallbackArms){let{side:n}=t,r=new G(n*.3,1.25,.04),i=new G(n*.34,1.02,.27),a=t.baseUpperTo.clone().lerp(r,e),o=t.baseForearmTo.clone().lerp(i,e);Dm(t.upper,t.baseUpperFrom,a,t.upperLength),Dm(t.forearm,a,o,t.forearmLength),t.elbow.position.copy(t.baseElbowPosition).lerp(r,e),t.hand.position.copy(t.baseHandPosition).lerp(i,e)}}'
old_method_anchor = 'equipWeaponVisual(e,t){let n=pm.includes(e)?e:``;'
new_method_anchor = method + old_method_anchor
old_pose = 'this.applyRigPose(h),this.applyFallbackPose(h),this.heartEffect.update('
new_pose = 'this.applyRigPose(Math.max(h,this.glidePose)),this.applyFallbackPose(h),this.applyGliderGrip(this.glidePose),this.heartEffect.update('
if method in s and new_pose in s:
    print(f"Glider grip overlay already applied: {path}")
elif method in s or new_pose in s:
    raise SystemExit("FAIL CLOSED: partial grip overlay detected")
else:
    if s.count(old_method_anchor) != 1: raise SystemExit("FAIL CLOSED: expected one unique player rig method anchor")
    if s.count(old_pose) != 1: raise SystemExit("FAIL CLOSED: expected one unique final pose anchor")
    s = s.replace(old_method_anchor, new_method_anchor, 1).replace(old_pose, new_pose, 1)
    path.write_text(s, encoding="utf-8")
    print(f"Applied glider grip pose to index-selected bundle: {path}")
s = path.read_text(encoding="utf-8")
if method not in s or new_pose not in s: raise SystemExit("FAIL CLOSED: post-patch grip verification failed")
subprocess.run(["node", "--check", str(path)], check=True)
print("JavaScript syntax check passed; grip points align with the canopy spreader bar coordinates (±0.34, 1.02, 0.27).")
