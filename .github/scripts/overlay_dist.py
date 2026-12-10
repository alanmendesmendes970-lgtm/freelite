from pathlib import Path
import base64, gzip, shutil
root = Path(".github/deploy-overlay")
dest = Path("site/dist")
dest.mkdir(parents=True, exist_ok=True)
def assemble(kind: str, filename: str) -> None:
    parts = sorted(root.glob(f"build-release-{kind}.gz.b64.part-*"))
    if not parts: raise SystemExit(f"missing release overlay parts for {kind}")
    encoded = "".join(part.read_text(encoding="ascii") for part in parts)
    data = gzip.decompress(base64.b64decode(encoded, validate=True))
    target = dest / "assets" / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
assemble("js", "index-De-y_H2J.js")
shutil.copyfile(root / "index-DBBwQZUh.js", dest / "assets" / "index-DBBwQZUh.js")
shutil.copyfile(root / "index-DfJADkLx.css", dest / "assets" / "index-DfJADkLx.css")
shutil.copyfile(root / "winter-entry-C-J5B5VK.jpg", dest / "assets" / "winter-entry-C-J5B5VK.jpg")
shutil.copyfile(root / "lobby-DHUIU_fQ.mp3", dest / "assets" / "lobby-DHUIU_fQ.mp3")
assemble("css", "index-LaGSh6ln.css")
shutil.copyfile(root / "index.html", dest / "index.html")
html = (dest / "index.html").read_text(encoding="utf-8")
for name in ("index-DBBwQZUh.js", "index-DfJADkLx.css"):
    if name not in html: raise SystemExit(f"index.html does not reference {name}")
png_parts = sorted(root.glob("skull-kill.png.b64.part-*"))
if not png_parts: raise SystemExit("missing skull-kill PNG overlay")
png = base64.b64decode("".join(p.read_text(encoding="ascii") for p in png_parts), validate=True)
if not png.startswith(b"\x89PNG\r\n\x1a\n"): raise SystemExit("invalid skull-kill PNG overlay")
(dest / "skull-kill.png").write_bytes(png)
print("Release overlay applied: index, JS, CSS, and skull-kill.png")
