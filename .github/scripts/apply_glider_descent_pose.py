#!/usr/bin/env python3
"""Fail-closed pose overlay for the index-selected Freelite bundle."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote
import subprocess, sys
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path("site/dist")
ROOT=ROOT.resolve()
class Scripts(HTMLParser):
 def __init__(self): super().__init__(); self.src=[]
 def handle_starttag(self,tag,attrs):
  src=dict(attrs).get("src") if tag.lower()=="script" else None
  if src:self.src.append(src)
idx=ROOT/"index.html"
if not idx.is_file(): raise SystemExit(f"FAIL CLOSED: missing {idx}")
p=Scripts();p.feed(idx.read_text(encoding="utf-8")); bundles=[]
for src in p.src:
 u=urlparse(src)
 if u.scheme or u.netloc or not u.path.endswith(".js"):continue
 f=(ROOT/unquote(u.path).lstrip("/")).resolve()
 if f.is_relative_to(ROOT) and f.is_file():bundles.append(f)
if len(bundles)!=1:raise SystemExit(f"FAIL CLOSED: expected one index-selected JS bundle, got {len(bundles)}")
path=bundles[0];s=path.read_text(encoding="utf-8")
changes=[
('freefallPose=0;glidePose=0;backJumpPose=0;', 'freefallPose=0;gliderDescentSpeed=0;gliderDescentPose=0;lastCharacterY;glidePose=0;backJumpPose=0;'),
('this.bonePoses.push({bone:n,offset:i,applied:new Lt},{bone:r,offset:a,applied:new Lt})', 'this.bonePoses.push({bone:n,offset:i,applied:new Lt,flightDirection:r.position.clone(),flightSide:t,flightSegment:`upper`,flightApplied:new Lt,flightBase:new Lt,hasFlightBase:!1},{bone:r,offset:a,applied:new Lt,flightDirection:(e(t<0?[`L_Hand`,`LeftHand`,`mixamorigLeftHand`]:[`R_Hand`,`RightHand`,`mixamorigRightHand`])||r).position.clone(),flightSide:t,flightSegment:`forearm`,flightApplied:new Lt,flightBase:new Lt,hasFlightBase:!1})'),
('clearRigPose(){for(let e of this.bonePoses)e.applied.equals(new Lt)||(e.bone.quaternion.multiply(e.applied.clone().invert()),e.applied.identity())}', 'clearRigPose(){for(let e of this.bonePoses){e.applied.equals(new Lt)||(e.bone.quaternion.multiply(e.applied.clone().invert()),e.applied.identity());if(e.hasFlightBase){e.bone.quaternion.copy(e.flightBase),e.flightApplied.identity(),e.hasFlightBase=!1}}}'),
('applyRigPose(e){if(!(e<=0))for(let t of this.bonePoses)', 'applyGliderArmPose(e){if(!(e<=0||this.bonePoses.length===0)){this.pose.updateMatrixWorld(!0);let t=this.pose.getWorldQuaternion(new Lt),n=new Lt,r=new Lt,i=new G,a=new G;for(let o of this.bonePoses){let s=o.bone.parent;if(!s||o.flightDirection.lengthSq()<1e-6)continue;s.updateWorldMatrix(!0,!1),s.getWorldQuaternion(n),r.copy(n).invert(),a.set(o.flightSegment===`upper`?o.flightSide*.28:-o.flightSide*.12,o.flightSegment===`upper`?-.95:-.99,.06),i.copy(a).applyQuaternion(t),a.copy(i).applyQuaternion(r).normalize();let c=new Lt().setFromUnitVectors(o.flightDirection.clone().normalize(),a);o.flightBase.copy(o.bone.quaternion),o.hasFlightBase=!0;let l=o.bone.quaternion.clone().invert().multiply(c);o.flightApplied.identity().slerp(l,e),o.bone.quaternion.multiply(o.flightApplied)}}applyRigPose(e){if(!(e<=0))for(let t of this.bonePoses)'),
('this.glidePose=U.damp(this.glidePose,c,8,e);let l=t.backJumping', 'this.glidePose=U.damp(this.glidePose,c,8,e);let descent=i&&Number.isFinite(this.lastCharacterY)&&e>.001?Math.max(0,(this.lastCharacterY-t.y)/e):0;this.gliderDescentSpeed=U.damp(this.gliderDescentSpeed,descent,3,e);this.gliderDescentPose=U.damp(this.gliderDescentPose,i?U.clamp((this.gliderDescentSpeed-3)/7,0,1):0,4,e);this.lastCharacterY=t.y;let l=t.backJumping'),
('this.pose.rotation.x=-Math.PI*.5*this.freefallPose-.22*this.glidePose+.14*this.backJumpPose', 'this.pose.rotation.x=-Math.PI*.5*this.freefallPose-.22*this.glidePose-.09*this.gliderDescentPose+.14*this.backJumpPose'),
('this.applyRigPose(h),this.applyFallbackPose(h),this.heartEffect.update', 'this.applyGliderArmPose(this.glidePose*(1-h)),this.applyRigPose(h),this.applyFallbackPose(h),this.heartEffect.update')]
marker='this.applyGliderArmPose(this.glidePose*(1-h))'
if marker not in s:
 for old,new in changes:
  count=s.count(old)
  if count!=1: raise SystemExit(f"FAIL CLOSED anchor count {count}: {old[:90]}")
 for old,new in changes:s=s.replace(old,new,1)
 path.write_text(s,encoding='utf-8')
else: print('Already applied')
if not all(new in path.read_text(encoding='utf-8') for _,new in changes): raise SystemExit('FAIL CLOSED: post patch missing markers')
subprocess.run(['node','--check',str(path)],check=True)
print('Patched and node --check passed:',path)
