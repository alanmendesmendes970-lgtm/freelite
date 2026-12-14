#!/usr/bin/env python3
import base64, hashlib, subprocess, tempfile
from pathlib import Path
root=Path("site/dist")
old=root/"assets/index-Ct4JKxMi.js"; new=root/"assets/index-CXZR_PTS.js"; index=root/"index.html"
EXPECTED_OLD="b178a367f6d3c803485831ca825d940b4fc6ab6017d557dde6c6f92e9342832d"
EXPECTED_NEW="6ab2c559bb185932d10315ffc728fc7ff254e11a08d8e64174981eacf13be94e"
EXPECTED_PATCH="bb76b6f254225109f8b561b30178aa84b68a552c9d39c4c477de5ec472f28e25"
def digest(data): return hashlib.sha256(data).hexdigest()
if not old.is_file() or digest(old.read_bytes())!=EXPECTED_OLD: raise SystemExit("Unexpected published JS base; refusing patch")
parts=sorted(Path(".github/artifacts/freelite-locator").glob("index.patch.b64.part-*"))
if not parts: raise SystemExit("Missing glider finder patch")
data=base64.b64decode("".join(p.read_text(encoding="ascii") for p in parts),validate=True)
if digest(data)!=EXPECTED_PATCH: raise SystemExit("Patch checksum mismatch")
with tempfile.NamedTemporaryFile(suffix=".zst") as patch:
 patch.write(data); patch.flush()
 subprocess.run(["zstd","-q","-d","-f",f"--patch-from={old}",patch.name,"-o",str(new)],check=True)
if digest(new.read_bytes())!=EXPECTED_NEW: raise SystemExit("Output JS checksum mismatch")
text=index.read_text(encoding="utf-8")
if text.count(old.name)!=1: raise SystemExit("Unexpected index JS reference")
index.write_text(text.replace(old.name,new.name,1),encoding="utf-8")
print("Glider locator patch verified:",EXPECTED_NEW)
