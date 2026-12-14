#!/usr/bin/env python3
"""Retrieve once, verify, and unpack the permanent Freelite release payload."""
import base64, hashlib, io, os, re, subprocess, urllib.request, zipfile
from pathlib import Path
EXPECTED = '94f3537141ae8745f3861589f152855050d10bf562228f862c85ef16ac3a2bc5'
PAGE = 'https://tmpfiles.org/wNA4C7hDIUne/freelite_glider_release.zip'
archive = Path('.github/releases/freelite-glider-20261214.zip')
if not archive.exists():
    headers = {'User-Agent': 'Mozilla/5.0'}
    with urllib.request.urlopen(urllib.request.Request(PAGE, headers=headers), timeout=30) as r:
        page = r.read().decode('utf-8')
    match = re.search(r'class="download" href="(https://tmpfiles\.org/dl/[^"]+)"', page)
    if not match:
        raise SystemExit('Temporary source not available; refusing deployment')
    with urllib.request.urlopen(urllib.request.Request(match.group(1), headers=headers), timeout=120) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise SystemExit('Release checksum mismatch')
    archive.parent.mkdir(parents=True, exist_ok=True)
    archive.write_bytes(data)
    subprocess.run(['git','config','user.name','github-actions[bot]'],check=True)
    subprocess.run(['git','config','user.email','41898282+github-actions[bot]@users.noreply.github.com'],check=True)
    subprocess.run(['git','add',str(archive)],check=True)
    subprocess.run(['git','commit','-m','Freelite: guardar pacote do planador'],check=True)
    subprocess.run(['git','push','origin','HEAD:refs/heads/main'],check=True)
else:
    data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise SystemExit('Stored release checksum mismatch')
with zipfile.ZipFile(io.BytesIO(data)) as z:
    if sorted(z.namelist()) != ['candidate-dist.zip','source-patch.zip']:
        raise SystemExit('Unexpected release contents')
    payload = z.read('candidate-dist.zip')
    source = z.read('source-patch.zip')
    if not source or not payload:
        raise SystemExit('Empty release contents')
encoded=base64.b64encode(payload).decode('ascii')
parts=Path(os.environ['RUNNER_TEMP'])/'freelite-glider-parts'
parts.mkdir(parents=True, exist_ok=True)
for i in range(0,len(encoded),48000):
    (parts/f'candidate-dist.zip.b64.part-{i//48000:04d}').write_text(encoded[i:i+48000], encoding='ascii')
print('Verified release saved and ready')
