from pathlib import Path
import base64, gzip, json
root = Path(__file__).parent
parts = sorted(root.glob("lobby-futurista.json.gz.b64.part-*"))
if not parts: raise SystemExit("Fragmentos da fonte não encontrados")
files = json.loads(gzip.decompress(base64.b64decode("".join(p.read_text() for p in parts), validate=True)))
allowed = {"src/game/menu-scene.ts", "src/ui/lobby.css"}
if set(files) != allowed: raise SystemExit("Lista de arquivos inesperada")
for name, content in files.items():
    target = Path(name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    print("Restaurado", target)
