#!/usr/bin/env python3
"""Fail-closed patch for the active Freelite dist bundle.

Usage: python3 atualizacao_controles.py /path/to/site/dist
Only index.html and its currently referenced JS bundle are read/changed. The
patched bundle is content-addressed by SHA-256 and index.html is updated to it.
No bot code or joystick handling is modified.
"""
from __future__ import annotations
import hashlib
import re
import subprocess
import sys
from pathlib import Path

AIM_BUTTON_OLD = '<button class="touch-btn t-aim" data-touch="aim" aria-label="Mira">'
AIM_BUTTON_NEW = '<button class="touch-btn t-aim" data-touch="aim" aria-label="Mira" aria-pressed="false">'
AIM_HANDLER_OLD = 'setTouchButton(e,t){this.method=`touch`,t&&!this.touchButtons.has(e)&&this.pressed_.add(e),t?this.touchButtons.add(e):this.touchButtons.delete(e)}'
AIM_HANDLER_NEW = ('setTouchButton(e,t){this.method=`touch`;if(e===`aim`){if(!t)return;let n=!this.touchButtons.has(e);'
                   'n?this.touchButtons.add(e):this.touchButtons.delete(e);let r=document.querySelector(`.t-aim[data-touch="aim"]`);'
                   'r&&(r.classList.toggle(`is-selected`,n),r.setAttribute(`aria-pressed`,String(n)));return}'
                   't&&!this.touchButtons.has(e)&&this.pressed_.add(e),t?this.touchButtons.add(e):this.touchButtons.delete(e)}')
MOVE_OLD = 'this.autoSprint_&&this.held_.add(`sprint`),(this.touchMove.x!==0||this.touchMove.y!==0)&&(a=this.touchMove.x,o=this.touchMove.y),'
MOVE_NEW = ('this.autoSprint_&&this.held_.add(`sprint`),(this.touchMove.x!==0||this.touchMove.y!==0)&&(a=this.touchMove.x,o=this.touchMove.y),'
            'this.autoSprint_&&a===0&&o===0&&(o=1),')


def unique_replace(text: str, old: str, new: str, name: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"âncora {name}: esperada 1 ocorrência, encontrada {count}")
    return text.replace(old, new, 1)


def main() -> int:
    if len(sys.argv) != 2:
        print("uso: atualizacao_controles.py site/dist", file=sys.stderr)
        return 2
    dist = Path(sys.argv[1]).resolve()
    index = dist / "index.html"
    if not index.is_file():
        raise RuntimeError(f"index.html ausente em {dist}")
    html = index.read_text(encoding="utf-8")
    refs = re.findall(r'<script\b(?=[^>]*\btype=["\']module["\'])[^>]*\bsrc=["\']([^"\']+\.js)["\'][^>]*>', html)
    if len(refs) != 1:
        raise RuntimeError(f"índice deve referenciar exatamente um bundle JS: encontrados {len(refs)}")
    ref = refs[0]
    if ref.startswith(("http:", "https:", "//")):
        raise RuntimeError("bundle externo não é permitido")
    bundle = (dist / ref).resolve()
    if dist not in bundle.parents or not bundle.is_file():
        raise RuntimeError(f"bundle referenciado inválido/ausente: {ref}")
    js = bundle.read_text(encoding="utf-8")

    # Refuse partial/unknown bundle edits; allow a validated no-op on rerun.
    if AIM_HANDLER_NEW in js and MOVE_NEW in js and AIM_BUTTON_NEW in js:
        print(f"já aplicado: {bundle.name}")
        return 0
    js = unique_replace(js, AIM_BUTTON_OLD, AIM_BUTTON_NEW, "botão de mira")
    js = unique_replace(js, AIM_HANDLER_OLD, AIM_HANDLER_NEW, "alternância persistente de mira")
    js = unique_replace(js, MOVE_OLD, MOVE_NEW, "avanço automático sem joystick")

    digest = hashlib.sha256(js.encode("utf-8")).hexdigest()
    new_name = re.sub(r"^(.*?)(?:-[A-Za-z0-9_-]{8,})?(\.js)$", rf"\g<1>-{digest[:12]}\2", bundle.name)
    if new_name == bundle.name:
        new_name = f"{bundle.stem}-{digest[:12]}{bundle.suffix}"
    new_bundle = bundle.with_name(new_name)
    if new_bundle.exists() and new_bundle.read_text(encoding="utf-8") != js:
        raise RuntimeError(f"conflito: arquivo hash já existe: {new_bundle}")
    # Validate before changing either deployed reference.
    check = subprocess.run(["node", "--check", "--input-type=module"], input=js, text=True,
                           capture_output=True)
    # Node's --check does not accept stdin with --input-type on some releases;
    # fall back to a temporary sibling only after the exact syntax check fails.
    if check.returncode:
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", dir="/dev/shm", delete=False) as f:
            f.write(js)
            temp_name = f.name
        try:
            check = subprocess.run(["node", "--check", temp_name], text=True, capture_output=True)
        finally:
            Path(temp_name).unlink(missing_ok=True)
    if check.returncode:
        raise RuntimeError("node --check falhou: " + (check.stderr.strip() or check.stdout.strip()))

    new_ref = ("./" if ref.startswith("./") else "") + str(Path(ref).parent / new_name)
    new_index = html.replace(ref, new_ref, 1)
    if new_index == html:
        raise RuntimeError("referência do bundle não foi alterada")
    # Keep write order fail-closed: verified hashed bundle first, index last.
    if not new_bundle.exists():
        new_bundle.write_text(js, encoding="utf-8")
    (new_bundle.with_suffix(new_bundle.suffix + ".sha256")).write_text(
        f"{digest}  {new_bundle.name}\n", encoding="ascii")
    index.write_text(new_index, encoding="utf-8")
    print(f"OK: {new_bundle.relative_to(dist)} sha256={digest}")
    print(f"index.html atualizado: {ref} -> {str(Path(ref).parent / new_name)}")
    print("controles: toque na mira alterna ligada/desligada; correr move para frente e corre sem analógico; joystick preservado; bots intocados")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        raise SystemExit(1)
