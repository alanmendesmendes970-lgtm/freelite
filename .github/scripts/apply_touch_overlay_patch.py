#!/usr/bin/env python3
"""Patch only the JavaScript bundle referenced by the deployment index."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
import re
import sys

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("site/dist")
ROOT = ROOT.resolve()
INDEX = ROOT / "index.html"
if not INDEX.is_file():
    raise SystemExit(f"FAIL CLOSED: deployment entry point not found: {INDEX}")

class ScriptSources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            src = dict(attrs).get("src")
            if src:
                self.sources.append(src)

parser = ScriptSources()
parser.feed(INDEX.read_text(encoding="utf-8"))
bundles = []
for src in parser.sources:
    parsed = urlparse(src)
    if parsed.scheme or parsed.netloc or not parsed.path.lower().endswith(".js"):
        continue
    rel = unquote(parsed.path).lstrip("/")
    candidate = (ROOT / rel).resolve()
    if candidate.is_relative_to(ROOT) and candidate.is_file():
        bundles.append(candidate)
if len(bundles) != 1:
    raise SystemExit(f"FAIL CLOSED: expected one local JS bundle referenced by {INDEX}; found {[str(p) for p in bundles]}")

ANCHOR = re.compile(
    r"(?P<decl>let\s+(?P<root>[A-Za-z_$][\w$]*)=document\.querySelector\(`#game`\);)"
    r"(?P<handler>(?P=root)\.addEventListener\(`pointerdown`,e=>\{"
    r"if\(e\.pointerType!==`touch`\|\|!this\.active\(\)\)return;"
    r"this\.refresh\(\);let\s+[A-Za-z_$][\w$]*=e\.clientX<window\.innerWidth\*\.45;"
    r".*?e\.preventDefault\(\)\}\))"
)
PATCHED = """window.addEventListener(`pointerdown`,e=>{if(e.pointerType!==`touch`||!this.active())return;let t=e.target;if(t?.closest(`button, input, select, textarea, a, [data-touch], [role=\"button\"], [role=\"dialog\"], .hud-editor, .hacker-panel, .hacker-launcher, .menu, .modal`))return;if(this.root.querySelector(`.hud.is-layout-edit`))return;this.refresh();let n=e.clientX<window.innerWidth*.45;if(n&&this.stickId===null)this.stickId=e.pointerId,this.origin={x:e.clientX,y:e.clientY},this.stick&&(this.stick.style.left=`${e.clientX}px`,this.stick.style.top=`${e.clientY}px`,this.stick.classList.add(`is-active`));else if(!n&&this.lookId===null)this.lookId=e.pointerId,this.last={x:e.clientX,y:e.clientY};else return;try{t?.setPointerCapture?.(e.pointerId)}catch{}e.preventDefault()})"""
path = bundles[0]
text = path.read_text(encoding="utf-8")
hits = list(ANCHOR.finditer(text))
if len(hits) != 1:
    raise SystemExit(f"FAIL CLOSED: expected exactly one unpatched touch anchor in index-selected bundle {path}; found {len(hits)}")
hit = hits[0]
path.write_text(text[:hit.start()] + hit.group("decl") + PATCHED + text[hit.end():], encoding="utf-8")
print(f"Patched index-selected bundle {path}: uncovered touch presses route to stick/camera; controls and menus excluded.")
