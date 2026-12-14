#!/usr/bin/env python3
"""Remove only the stale level gate; preserve the existing match and bot settings."""
import hashlib
from pathlib import Path
site = Path('site/dist')
index = site / 'index.html'
old_name = 'index-BiOaoIlt.js'
js_file = site / 'assets' / old_name
js = js_file.read_text(encoding='utf-8')
old = 'if(this.save.data.level<5){this.toast(`BR E CS DESBLOQUEIAM NO NÍVEL 5 · PARTIDA GUIADA DISPONÍVEL`);return}'
if js.count(old) != 1:
    raise SystemExit('Expected level gate not found exactly once; refusing deploy')
fixed = js.replace(old, '', 1)
name = 'index-glider-' + hashlib.sha256(fixed.encode()).hexdigest()[:12] + '.js'
html = index.read_text(encoding='utf-8')
if html.count(old_name) != 1:
    raise SystemExit('Expected entry script not found; refusing deploy')
(site / 'assets' / name).write_text(fixed, encoding='utf-8')
index.write_text(html.replace(old_name,name,1), encoding='utf-8')
print('Match access fixed:', name)
