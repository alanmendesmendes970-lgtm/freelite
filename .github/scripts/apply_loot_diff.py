#!/usr/bin/env python3
import base64, hashlib, subprocess, tempfile
from pathlib import Path
root=Path('site/dist'); old=root/'assets/index-glider-be1883b20083.js'; new=root/'assets/index-Blf1OU7H.js'; index=root/'index.html'
if hashlib.sha256(old.read_bytes()).hexdigest()!='be1883b20083b8302fecbfa853c33a830cd6f56583e2458ddcf970014f38568a': raise SystemExit('Unexpected previous build')
data=''.join((Path('.github/artifacts')/name).read_text() for name in ['loot-diff-a.txt','loot-diff-b.txt'])
with tempfile.NamedTemporaryFile() as patch:
 patch.write(base64.b64decode(data,validate=True));patch.flush()
 subprocess.run(['zstd','-d','-f','--patch-from='+str(old),patch.name,'-o',str(new)],check=True)
if hashlib.sha256(new.read_bytes()).hexdigest()!='db593c93f02e936b7a458a55747a539109121052350540ab988a217490a51902':raise SystemExit('Unexpected new build')
html=index.read_text()
if html.count(old.name)!=1:raise SystemExit('Unexpected entry page')
index.write_text(html.replace(old.name,new.name,1))
print('Loot 3D:',new.name)
