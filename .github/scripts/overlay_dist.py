from pathlib import Path
import base64, gzip, shutil

root = Path(".github/deploy-overlay")
dest = Path("site/dist")
dest.mkdir(parents=True, exist_ok=True)

def assemble(kind: str, filename: str) -> None:
    parts = sorted(root.glob(f"build-{kind}.gz.b64.part-*"))
    if not parts:
        raise SystemExit(f"missing overlay parts for {kind}")
    encoded = "".join(part.read_text(encoding="ascii") for part in parts)
    data = gzip.decompress(base64.b64decode(encoded, validate=True))
    target = dest / "assets" / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)

assemble("js", "index-CksWB7eX.js")
assemble("css", "index-CzgSxms8.css")
shutil.copyfile(root / "index.html", dest / "index.html")
html = (dest / "index.html").read_text(encoding="utf-8")
for name in ("index-CksWB7eX.js", "index-CzgSxms8.css"):
    if name not in html:
        raise SystemExit(f"index.html does not reference {name}")
print("Overlay applied; ZIP binary assets preserved")
