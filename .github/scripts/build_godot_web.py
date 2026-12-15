#!/usr/bin/env python3
"""Build the isolated Godot prototype for Web, without touching the main site."""
import io, os, pathlib, shutil, subprocess, tempfile, urllib.request, zipfile
root = pathlib.Path(os.environ['GITHUB_WORKSPACE'])
output = pathlib.Path(os.environ.get('GODOT_WEB_OUTPUT', str(root / 'godot-web-build'))).resolve()
work = pathlib.Path(tempfile.mkdtemp(prefix='freelite-godot-web-'))
base = 'https://godot-releases.nbg1.your-objectstorage.com/4.8-stable/'
print('Baixando Godot 4.8', flush=True)
editor_zip = work / 'editor.zip'
urllib.request.urlretrieve(base + 'Godot_v4.8-stable_linux.x86_64.zip', editor_zip)
with zipfile.ZipFile(editor_zip) as z:
    editor_name = next(x for x in z.namelist() if x.endswith('linux.x86_64'))
    z.extract(editor_name, work)
editor = work / editor_name
editor.chmod(0o755)
editor_zip.unlink()
class RangeReader(io.RawIOBase):
    def __init__(self, url):
        self.url = url
        with urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=30) as r:
            self.size = int(r.headers['Content-Length'])
        self.pos = 0
        self.cache_start = -1
        self.cache = b""
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, offset, whence=0):
        self.pos = offset if whence == 0 else self.pos + offset if whence == 1 else self.size + offset
        return self.pos
    def read(self, n=-1):
        if n < 0: n = self.size - self.pos
        if n <= 0: return b''
        if not (self.cache_start <= self.pos and self.pos + n <= self.cache_start + len(self.cache)):
            end = min(self.size - 1, self.pos + max(n, 2 * 1024 * 1024) - 1)
            request = urllib.request.Request(self.url, headers={'Range': 'bytes=%d-%d' % (self.pos, end)})
            with urllib.request.urlopen(request, timeout=120) as r:
                if r.status != 206: raise RuntimeError('Servidor não oferece leitura parcial')
                self.cache = r.read()
                self.cache_start = self.pos
        offset = self.pos - self.cache_start
        data = self.cache[offset:offset+n]
        self.pos += len(data)
        return data
print('Baixando somente o modelo de exportação Web', flush=True)
templates = pathlib.Path.home() / '.local/share/godot/export_templates/4.8.stable'
templates.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(RangeReader(base + 'Godot_v4.8-stable_export_templates.tpz')) as z:
    for filename in ['web_nothreads_release.zip', 'web_nothreads_debug.zip']:
        with z.open('templates/' + filename) as src, open(templates / filename,'wb') as dst:
            shutil.copyfileobj(src, dst)
(templates / 'version.txt').write_text('4.8.stable')
project = work / 'project'
shutil.copytree(root / 'godot', project, ignore=shutil.ignore_patterns('.godot'))
config = project / 'project.godot'
settings = config.read_text()
assert '[rendering]' in settings
config.write_text(settings.replace('[rendering]', '[rendering]\ntextures/vram_compression/import_etc2_astc=true'))
model = project / 'character_soldier_anim.glb'
shutil.copyfile(model, project / 'model.raw')
model.unlink()
player = project / 'scripts/player.gd'
s = player.read_text()
a = 'const MODEL_PATH := "res://character_soldier_anim.glb"'
b = 'var error := document.append_from_file(ProjectSettings.globalize_path(MODEL_PATH), state)'
assert a in s and b in s, 'O código de carregamento mudou; ajuste a exportação.'
s = s.replace(a, 'const MODEL_PATH := "res://model.raw"').replace(b, 'var bytes := FileAccess.get_file_as_bytes(MODEL_PATH)\n\tvar error := document.append_from_buffer(bytes, "", state)')
player.write_text(s)
(project / 'export_presets.cfg').write_text('''[preset.0]\nname="Web"\nplatform="Web"\nrunnable=true\nexport_filter="all_resources"\ninclude_filter="*.raw"\nexclude_filter=""\nscript_export_mode=2\n\n[preset.0.options]\nvariant/extensions_support=false\nvariant/thread_support=false\nvram_texture_compression/for_desktop=true\nvram_texture_compression/for_mobile=true\nhtml/export_icon=false\nhtml/experimental_virtual_keyboard=true\n''')
env = os.environ.copy()
env['GODOT_SILENCE_ROOT_WARNING'] = '1'
def run(*args):
    print('Executando:', ' '.join(map(str,args)), flush=True)
    subprocess.run([str(editor), '--headless', '--path', str(project), *args], check=True, env=env)
run('--editor', '--import')
run('--script', str(project / 'tests/smoke.gd'))
output.mkdir(parents=True, exist_ok=True)
run('--export-release', 'Web', str(output / 'index.html'))
for name in ['index.html', 'index.js', 'index.wasm', 'index.pck']:
    f=output/name
    assert f.is_file() and f.stat().st_size, 'Ausente ou vazio: ' + str(f)
    print(name, f.stat().st_size, flush=True)
print('EXPORT_OK', flush=True)
