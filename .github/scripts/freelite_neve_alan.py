#!/usr/bin/env python3
"""Fail-closed snow patch for a local copy of Freelite's published site.
Usage: python3 atualizacao_neve.py /path/to/site-copy
Only files in that target directory are changed; no publishing is performed.
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

TERRAIN_ANCHOR = "}n.set([f.r,f.g,f.b],e*3)"
TERRAIN_PATCH = (
    "}if(h>=.8){let snow=.74+sh(p*.13,m*.13,23)*.14;"
    "f.lerp(new Y(`#eff8ff`),snow)}n.set([f.r,f.g,f.b],e*3)"
)
SCENE_ANCHOR = (
    "this.scene.add(this.island.root,this.loot.group,this.fx.group,"
    "this.espLines,this.espSkeletonLines),(()=>{let g=new la(5,.28,5)"
)
SNOWMEN = (
    "this.scene.add(this.island.root,this.loot.group,this.fx.group,this.espLines,this.espSkeletonLines),"
    "(()=>{let island=this.island,spots=[[-340,260],[220,-20],[140,-300],[260,220],[20,20],[300,-180],[-100,220],[100,300],[-20,-180],[-180,-300],[-300,-60],[380,60],[-20,-380],[-180,380],[-420,100],[-380,-220],[-20,460]],"
    "target=this.quality===`low`?5:8,geo=new zo(1,1),snow=new rs({color:`#f7fbff`});"
    "let placed=0;for(let [x,z] of spots){if(placed>=target)break;let y=island.heightAt(x,z);"
    "if(y<1.2||island.blocked(x,z,1.05,y,y+3.8))continue;let group=new Nn;"
    "for(let [cy,r] of [[.94,.96],[2.23,.68],[3.26,.44]]){let ball=new Z(geo,snow);"
    "ball.position.set(0,cy,0);ball.scale.setScalar(r);ball.castShadow=true;"
    "ball.receiveShadow=true;group.add(ball)}group.position.set(x,y,z);"
    "group.name=`snowman`;island.root.add(group);island.colliders.push({minX:x-.92,maxX:x+.92,"
    "minY:y,maxY:y+3.75,minZ:z-.92,maxZ:z+.92});placed++}})(),"
    "(()=>{let g=new la(5,.28,5)"
)

def fail(message):
    raise SystemExit(f"FAIL CLOSED: {message}")

def main():
    if len(sys.argv) != 2:
        fail("usage: atualizacao_neve.py /path/to/site-copy")
    root = Path(sys.argv[1]).resolve()
    index = root / "index.html"
    if not index.is_file():
        fail(f"missing {index}")
    html = index.read_text(encoding="utf-8")
    tags = re.findall(
        r'<script\b[^>]*type="module"[^>]*src="([^"]+\.js(?:\?[^"]*)?)"[^>]*>\s*</script>',
        html,
        re.I,
    )
    if len(tags) != 1:
        fail(f"expected one module entry script, found {len(tags)}")
    url = tags[0].split("?", 1)[0]
    src = (root / url).resolve()
    if root not in src.parents or not src.is_file():
        fail(f"JS asset missing/outside site copy: {url}")
    js = src.read_text(encoding="utf-8")
    terrain_count = js.count(TERRAIN_ANCHOR)
    scene_count = js.count(SCENE_ANCHOR)
    if terrain_count != 1:
        fail(f"current terrain anchor count {terrain_count}, expected 1")
    if scene_count != 1:
        fail(f"current scene anchor count {scene_count}, expected 1")
    patched = js.replace(TERRAIN_ANCHOR, TERRAIN_PATCH, 1).replace(SCENE_ANCHOR, SNOWMEN, 1)
    digest = hashlib.sha256(patched.encode()).hexdigest()
    out = src.with_name(f"{src.stem}-winter-{digest[:12]}{src.suffix}")
    if out.exists():
        fail(f"refusing to overwrite existing output {out.name}")
    out.write_text(patched, encoding="utf-8")
    check = subprocess.run(["node", "--check", str(out)], capture_output=True, text=True)
    if check.returncode:
        out.unlink(missing_ok=True)
        fail("node --check failed: " + (check.stderr or check.stdout)[:1600])
    new_url = out.relative_to(root).as_posix()
    if url.startswith("./"):
        new_url = "./" + new_url
    updated, count = re.subn(re.escape(tags[0]), new_url, html, count=1)
    if count != 1:
        out.unlink(missing_ok=True)
        fail("could not update module reference in index.html")
    index.write_text(updated, encoding="utf-8")
    print(f"OK: patched asset {out.name}")
    print(f"OK: sha256={digest}; bytes={out.stat().st_size}")
    print(f"OK: node --check; index.html references {new_url}")
    print("OK: snow tint on terrain above 0.8m; up to 8 collidable snowmen (5 low quality)")
    print("NOTE: local copy only; nothing was published")

if __name__ == "__main__":
    main()
