from pathlib import Path
import base64, gzip, shutil, subprocess, tempfile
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
shutil.copyfile(root / "index-Cuu-C-Zg.js", dest / "assets" / "index-Cuu-C-Zg.js")
shutil.copyfile(root / "index-DfJADkLx.css", dest / "assets" / "index-DfJADkLx.css")
shutil.copyfile(root / "winter-entry-C-J5B5VK.jpg", dest / "assets" / "winter-entry-C-J5B5VK.jpg")
loading_parts = sorted(root.glob("freelite-loading-art.jpg.b64.part-*"))
if not loading_parts: raise SystemExit("missing Freelite loading JPG overlay parts")
encoded_loading_art = "".join(part.read_text(encoding="ascii").strip() for part in loading_parts)
loading_art = base64.b64decode(encoded_loading_art, validate=True)
if not loading_art.startswith(b"\xff\xd8\xff") or not loading_art.endswith(b"\xff\xd9"):
    raise SystemExit("invalid Freelite loading JPG overlay")
if not 100_000 <= len(loading_art) <= 1_000_000:
    raise SystemExit("unexpected Freelite loading JPG size")
(dest / "assets" / "freelite-loading-art.jpg").write_bytes(loading_art)
shutil.copyfile(root / "lobby-DHUIU_fQ.mp3", dest / "assets" / "lobby-DHUIU_fQ.mp3")
shutil.copyfile(root / "lobby-BOvvEMkB.mp3", dest / "assets" / "lobby-BOvvEMkB.mp3")
assemble("css", "index-LaGSh6ln.css")
def apply_delta(kind: str, base: str, filename: str) -> None:
    parts = sorted(root.glob(f"patch-{kind}.zst.b64.part-*"))
    if not parts: raise SystemExit(f"missing update patch for {kind}")
    encoded = "".join(part.read_text(encoding="ascii") for part in parts)
    data = base64.b64decode(encoded, validate=True)
    target = dest / "assets" / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".zst") as patch:
        patch.write(data)
        patch.flush()
        subprocess.run(["zstd", "-q", "-d", "-f", f"--patch-from={root / base}", patch.name, "-o", str(target)], check=True)
apply_delta("jogo", "index-Cuu-C-Zg.js", "index-BINjJZI7.js")
apply_delta("estilo", "index-DfJADkLx.css", "index-Bjm8sYKb.css")
def apply_lobby_delta(kind: str, base: str, filename: str) -> None:
    parts = sorted(root.glob(f"patch-lobby-{kind}.zst.b64.part-*"))
    if not parts: raise SystemExit(f"missing lobby patch for {kind}")
    data = base64.b64decode("".join(p.read_text(encoding="ascii") for p in parts), validate=True)
    with tempfile.NamedTemporaryFile(suffix=".zst") as patch:
        patch.write(data); patch.flush()
        subprocess.run(["zstd", "-q", "-d", "-f", f"--patch-from={dest / 'assets' / base}", patch.name, "-o", str(dest / "assets" / filename)], check=True)
apply_lobby_delta("cena", "index-BINjJZI7.js", "index-DZoS0V0v.js")
apply_lobby_delta("visual", "index-Bjm8sYKb.css", "index-CgbM4Bvb.css")
parts = sorted(root.glob("patch-melhorias.zst.b64.part-*"))
if not parts: raise SystemExit("missing melhorias patch")
data = base64.b64decode("".join(p.read_text(encoding="ascii") for p in parts), validate=True)
with tempfile.NamedTemporaryFile(suffix=".zst") as patch:
    patch.write(data); patch.flush()
    subprocess.run(["zstd", "-q", "-d", "-f", "--patch-from=site/dist/assets/index-DZoS0V0v.js", patch.name, "-o", "site/dist/assets/index-Dy5Ta3wo.js"], check=True)
shutil.copyfile(root / "index.html", dest / "index.html")
html = (dest / "index.html").read_text(encoding="utf-8")
for name in ("index-Dy5Ta3wo.js", "index-CgbM4Bvb.css"):
    if name not in html: raise SystemExit(f"index.html does not reference {name}")
png_parts = sorted(root.glob("skull-kill.png.b64.part-*"))
if not png_parts: raise SystemExit("missing skull-kill PNG overlay")
png = base64.b64decode("".join(p.read_text(encoding="ascii") for p in png_parts), validate=True)
if not png.startswith(b"\x89PNG\r\n\x1a\n"): raise SystemExit("invalid skull-kill PNG overlay")
(dest / "skull-kill.png").write_bytes(png)
print("Release overlay applied: index, JS, CSS, and skull-kill.png")
