from pathlib import Path
import base64, gzip, json
root=Path(__file__).parent
parts=sorted(root.glob("fontes-melhorias.json.gz.b64.part-*"))
if not parts: raise SystemExit("Faltam arquivos")
files=json.loads(gzip.decompress(base64.b64decode("".join(p.read_text() for p in parts),validate=True)))
allowed={"src/main.ts","src/game/bots.ts","src/ui/lobby.ts","src/ui/touch.ts","src/engine/audio.ts","src/engine/renderer.ts","src/game/menu-scene.ts","tests/no-easy-bots.test.ts","tests/touch-controls-resilience.test.ts"}
if set(files)!=allowed: raise SystemExit("Arquivos inesperados")
for name,content in files.items():
 p=Path(name);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content,encoding="utf-8");print("Restaurado",p)
