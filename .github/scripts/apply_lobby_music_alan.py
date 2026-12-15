#!/usr/bin/env python3
"""A música começa com o primeiro gesto e continua no lobby sem reiniciar."""
import hashlib
import re
import shutil
import sys
from pathlib import Path

site = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('site/dist')
index = site / 'index.html'
html = index.read_text(encoding='utf-8')
match = re.search(r'<script[^>]+src="\./assets/(index-[^"/]+\.js)"', html)
if not match:
    raise SystemExit('Bundle principal não encontrado; publicação interrompida')
old_name = match.group(1)
bundle = site / 'assets' / old_name
js = bundle.read_text(encoding='utf-8')

def replace_once(old, new, label):
    global js
    count = js.count(old)
    if count != 1:
        raise SystemExit(f'{label}: esperado uma vez, encontrado {count}; publicação interrompida')
    js = js.replace(old, new, 1)

button = re.search(r'<button type="button" data-entry-audio[^>]*>ATIVAR MÚSICA</button>', js)
if not button:
    raise SystemExit('Botão de áudio esperado não encontrado; publicação interrompida')
replace_once(button.group(0), '', 'botão de música')
urls = re.findall(r'lobby-[A-Za-z0-9_-]+\.mp3', js)
if len(urls) != 1:
    raise SystemExit(f'Áudio de lobby inesperado: {urls}; publicação interrompida')
replace_once(urls[0], 'musica-entrada-alan.mp3', 'música')
replace_once('e===`entry`?this.audio.startEntryMusic($g):this.audio.stopEntryMusic()',
             'e===`entry`?this.audio.startLobbyMusic(i_):this.audio.stopEntryMusic()', 'áudio de entrada')
replace_once('this.music.gain.setTargetAtTime(n?0:e*.5,r,.05)',
             'this.music.gain.setTargetAtTime(n?0:e,r,.05)', 'volume')
source = Path('.github/deploy-overlay/musica-entrada-alan.mp3')
if not source.is_file() or source.stat().st_size < 100000:
    raise SystemExit('Música ausente ou inválida; publicação interrompida')
shutil.copyfile(source, site / 'assets' / 'musica-entrada-alan.mp3')
name = 'index-audio-alan-' + hashlib.sha256(js.encode('utf-8')).hexdigest()[:12] + '.js'
(site / 'assets' / name).write_text(js, encoding='utf-8')
if html.count(old_name) != 1:
    raise SystemExit('Referência ambígua ao bundle; publicação interrompida')
index.write_text(html.replace(old_name, name, 1), encoding='utf-8')
print('Música de entrada e lobby preparada:', name)
