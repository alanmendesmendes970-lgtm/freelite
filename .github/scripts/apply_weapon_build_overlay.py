#!/usr/bin/env python3
from pathlib import Path
import base64, hashlib, subprocess, tempfile
ROOT=Path(".github/deploy-overlay")
DEST=Path("site/dist")
EXPECTED_OLD="db593c93f02e936b7a458a55747a539109121052350540ab988a217490a51902"
EXPECTED={'js': 'b178a367f6d3c803485831ca825d940b4fc6ab6017d557dde6c6f92e9342832d', 'css': '7fb1c7bc0620d73fd8fdbc5625417e2299ff8bc3e6b8aba716fbb3e5a7a8f40f', 'pistol': 'dd03cc48a55e4b95dabc513d494e5d1516f6b6b5a37f9ecc824850b5784f7acb', 'rifle': 'a6b90047927c65d0026bb19b5d4625b5ed3270e4ea5e39619cc50f0770aa6259', 'shotgun': '128a0075192f82582e2e2acc363108cabcb32335086f16b1fa2f5e1186b2ff43'}
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def parts(name):
 files=sorted(ROOT.glob(name+".b64.part-*"))
 if not files: raise SystemExit("missing overlay part: "+name)
 return base64.b64decode("".join(p.read_text(encoding="ascii") for p in files),validate=True)
old=DEST/"assets/index-Blf1OU7H.js"
if not old.is_file() or digest(old)!=EXPECTED_OLD: raise SystemExit("unexpected previous loot bundle")
target=DEST/"assets/index-Ct4JKxMi.js"
target.parent.mkdir(parents=True,exist_ok=True)
with tempfile.NamedTemporaryFile(suffix=".zst") as patch:
 patch.write(parts("patch-js.zst")); patch.flush()
 subprocess.run(["zstd","-q","-d","-f",f"--patch-from={old}",patch.name,"-o",str(target)],check=True)
for key,rel in [("css","index-DvHnPRwo.css"),("pistol","models/weapon_pistol.glb"),("rifle","models/weapon_rifle.glb"),("shotgun","models/weapon_shotgun.glb")]:
 target=DEST/"assets"/rel; target.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(suffix=".zst") as packed:
  packed.write(parts(key+".zst")); packed.flush()
  subprocess.run(["zstd","-q","-d","-f",packed.name,"-o",str(target)],check=True)
 if digest(target)!=EXPECTED[key]: raise SystemExit("hash mismatch: "+rel)
(DEST/"index.html").write_bytes((ROOT/"index-weapons.html").read_bytes())
html=(DEST/"index.html").read_text(encoding="utf-8")
if "index-Ct4JKxMi.js" not in html or "index-DvHnPRwo.css" not in html: raise SystemExit("index points to unexpected bundles")
for key,rel in [("js","index-Ct4JKxMi.js"),("css","index-DvHnPRwo.css")]:
 if digest(DEST/"assets"/rel)!=EXPECTED[key]: raise SystemExit("hash mismatch: "+rel)
print("Weapon/build overlay verified:", ", ".join(EXPECTED))
