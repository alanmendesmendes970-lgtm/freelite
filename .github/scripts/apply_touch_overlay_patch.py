#!/usr/bin/env python3
"""Safely route uncovered touchscreen HUD presses to Freelite floating stick/camera."""
from pathlib import Path
import re
import sys

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("site/dist")
# Match the pre-patch compiled TouchControls handler, without relying on an asset hash.
ANCHOR = re.compile(
    r"(?P<decl>let\s+(?P<root>[A-Za-z_$][\w$]*)=document\.querySelector\(`\#game`\);)"
    r"(?P<handler>(?P=root)\.addEventListener\(`pointerdown`,e=>\{"
    r"if\(e\.pointerType!==`touch`\|\|!this\.active\(\)\)return;"
    r"this\.refresh\(\);let\s+[A-Za-z_$][\w$]*=e\.clientX<window\.innerWidth\*\.45;"
    r".*?e\.preventDefault\(\)\}\))"
)
PATCHED = """window.addEventListener(`pointerdown`,e=>{if(e.pointerType!==`touch`||!this.active())return;let t=e.target;if(t?.closest(`button, input, select, textarea, a, [data-touch], [role=\"button\"], [role=\"dialog\"], .hud-editor, .hacker-panel, .hacker-launcher, .menu, .modal`))return;if(this.root.querySelector(`.hud.is-layout-edit`))return;this.refresh();let n=e.clientX<window.innerWidth*.45;if(n&&this.stickId===null)this.stickId=e.pointerId,this.origin={x:e.clientX,y:e.clientY},this.stick&&(this.stick.style.left=`${e.clientX}px`,this.stick.style.top=`${e.clientY}px`,this.stick.classList.add(`is-active`));else if(!n&&this.lookId===null)this.lookId=e.pointerId,this.last={x:e.clientX,y:e.clientY};else return;try{t?.setPointerCapture?.(e.pointerId)}catch{}e.preventDefault()})"""
files = sorted(ROOT.rglob("*.js")) if ROOT.exists() else []
found = []
for path in files:
    text = path.read_text(encoding="utf-8")
    hits = list(ANCHOR.finditer(text))
    if hits:
        found.append((path, text, hits))
if len(found) != 1 or len(found[0][2]) != 1:
    counts = [(str(p), len(h)) for p, _, h in found]
    raise SystemExit(f"FAIL CLOSED: expected exactly one unpatched touch anchor in {ROOT}; found {counts}")
path, text, hits = found[0]
hit = hits[0]
updated = text[:hit.start()] + hit.group("decl") + PATCHED + text[hit.end():]
path.write_text(updated, encoding="utf-8")
print(f"Patched {path}: uncovered touch HUD presses now start left stick/right camera; controls and menus excluded.")
