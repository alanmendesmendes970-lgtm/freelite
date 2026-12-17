#!/usr/bin/env python3
"""Fail-closed, workflow-friendly patch for the current Freelite site/dist.

The live bundle already contains the requested bot-only mods; this adds the
missing three-finger triple-tap opener, then fingerprints the JS filename and
updates index.html. No network access, build, workflow edits, or publishing.
Usage: python panel_live.py site/dist [--check | --self-test]
Default invocation applies the patch to site/dist.
"""
from __future__ import annotations
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import unittest

MARKER = "/* FREELITE_PANEL_LIVE_TRIPLE_TAP_V1 */"
CLASS_ANCHOR = "var Yg=class{host;panel;launcher;options;dragging=null;constructor(e){this.options=e,"
ATTACH_ANCHOR = "this.launcher=this.host.querySelector(`.hacker-launcher`);let t=this.host.querySelector(`.hacker-close`);"
GESTURE = r'''/* FREELITE_PANEL_LIVE_TRIPLE_TAP_V1 */
function __freeliteInstallTripleTap(panel){
 const contacts=new Map();let gesture=null,streak=0,lastTap=0;
 const reset=()=>{contacts.clear();gesture=null;streak=0;lastTap=0};
 const down=e=>{
  if(e.pointerType!==`touch`||panel.host.hidden||panel.isOpen())return;
  contacts.set(e.pointerId,{x:e.clientX,y:e.clientY});
  if(contacts.size>3){gesture=null;streak=0;lastTap=0;return}
  if(contacts.size===3){gesture={ids:new Set(contacts.keys()),at:performance.now(),moved:false};e.preventDefault();e.stopImmediatePropagation()}
 };
 const move=e=>{
  const p=contacts.get(e.pointerId);if(!p)return;
  if(gesture&&gesture.ids.has(e.pointerId)&&Math.hypot(e.clientX-p.x,e.clientY-p.y)>20)gesture.moved=true;
  if(gesture&&gesture.ids.has(e.pointerId)){e.preventDefault();e.stopImmediatePropagation()}
 };
 const up=e=>{
  if(!contacts.has(e.pointerId))return;
  const g=gesture;if(g&&g.ids.has(e.pointerId)){e.preventDefault();e.stopImmediatePropagation()}
  contacts.delete(e.pointerId);
  if(g&&Array.from(g.ids).every(id=>!contacts.has(id))){gesture=null;const now=performance.now(),valid=!g.moved&&now-g.at<900;
   if(!valid){streak=0;lastTap=0;return}
   if(now-lastTap>1500)streak=0;lastTap=now;streak++;
   if(streak===3){streak=0;lastTap=0;if(!panel.host.hidden&&!panel.isOpen())panel.setOpen(true)}
  }
 };
 const cancel=e=>{if(e.pointerType===`touch`||e.type===`blur`)reset()};
 document.addEventListener(`pointerdown`,down,{capture:true,passive:false});
 document.addEventListener(`pointermove`,move,{capture:true,passive:false});
 document.addEventListener(`pointerup`,up,{capture:true,passive:false});
 document.addEventListener(`pointercancel`,cancel,{capture:true,passive:true});
 window.addEventListener(`blur`,cancel,{passive:true});
}'''

# These are verified against live runtime signatures, not injected. Refuse drift.
REQUIRED = {
    'Aimbot control': 'data-mod="aimbot"',
    'aimbot bot-target runtime': 'this.updateAimAssist(e,f)',
    'ESP line control': 'data-mod="espLine"',
    'ESP line bot runtime': 'this.updateEspLines()',
    'Fly control': 'data-mod="flyHack"',
    'Fly Speed control': 'data-speed',
    'Fly runtime': 'this.player.flyHack=this.mods.flyHack',
    'Fly Speed runtime': 'this.player.flySpeed=this.mods.flySpeed',
    'skeleton ESP control': 'data-mod="espSkeleton"',
    'skeleton ESP bot runtime': 'this.updateEspSkeleton()',
    'infinite-ammo control': 'data-mod="infiniteAmmo"',
    'infinite-ammo fire runtime': 'this.mods.infiniteAmmo&&(e.mag=vf[e.id].magazine)',
}


def replace_once(text: str, old: str, new: str, label: str) -> str:
    n = text.count(old)
    if n != 1:
        raise ValueError(f"expected exactly one {label} anchor, found {n}")
    return text.replace(old, new, 1)


def patch_text(text: str) -> str:
    if MARKER in text or "__freeliteInstallTripleTap" in text:
        raise ValueError("triple-tap patch already present; refusing duplicate application")
    for label, signature in REQUIRED.items():
        if text.count(signature) < 1:
            raise ValueError(f"missing live {label} signature; refusing to invent behavior")
    if text.count(CLASS_ANCHOR) != 1:
        raise ValueError("current HackerPanel class anchor missing or ambiguous")
    if text.count(ATTACH_ANCHOR) != 1:
        raise ValueError("current HackerPanel constructor anchor missing or ambiguous")
    out = text.replace(CLASS_ANCHOR, GESTURE + "\n" + CLASS_ANCHOR, 1)
    out = replace_once(out, ATTACH_ANCHOR,
                       ATTACH_ANCHOR.replace("let t=this.host", "__freeliteInstallTripleTap(this);let t=this.host"),
                       "gesture installer")
    if out.count(MARKER) != 1 or out.count("__freeliteInstallTripleTap(this)") != 1:
        raise ValueError("post-patch integrity check failed")
    for label, signature in REQUIRED.items():
        if signature not in out:
            raise ValueError(f"post-patch feature check failed: {label}")
    return out


def check_js(source: str) -> None:
    p = subprocess.run(["node", "--input-type=module", "--check"], input=source,
                       text=True, capture_output=True)
    if p.returncode:
        raise ValueError("Node syntax check failed: " + (p.stderr.strip() or p.stdout.strip()))


def find_bundle(dist: Path) -> tuple[Path, str, str]:
    html_path = dist / "index.html"
    if not html_path.is_file():
        raise ValueError(f"site/dist index.html not found: {html_path}")
    html = html_path.read_text(encoding="utf-8")
    refs = re.findall(r'<script\b[^>]*\bsrc=["\']([^"\']+\.js(?:\?[^"\']*)?)["\']', html)
    refs = [x for x in refs if "/assets/" in x or x.startswith("assets/")]
    if len(refs) != 1:
        raise ValueError(f"expected one bundled JS reference in index.html, found {len(refs)}")
    ref = refs[0]
    rel = ref.split("?", 1)[0]
    bundle = (dist / rel.removeprefix("./")).resolve()
    if dist.resolve() not in bundle.parents or not bundle.is_file():
        raise ValueError("referenced JS bundle is missing or outside site/dist")
    return bundle, html, ref


def check_dist(dist: Path, allow_existing: bool = False) -> tuple[Path, str, str, str]:
    bundle, html, ref = find_bundle(dist)
    original = bundle.read_text(encoding="utf-8")
    if MARKER in original and allow_existing:
        if original.count(MARKER) != 1 or original.count("__freeliteInstallTripleTap(this)") != 1:
            raise ValueError("installed gesture patch is ambiguous or incomplete")
        for label, signature in REQUIRED.items():
            if signature not in original:
                raise ValueError(f"patched bundle lost the live {label} signature")
        patched = original
    else:
        patched = patch_text(original)
    check_js(patched)
    return bundle, html, ref, patched


def apply_dist(dist: Path) -> tuple[Path, Path]:
    bundle, html, ref, patched = check_dist(dist)
    digest = hashlib.sha256(patched.encode("utf-8")).hexdigest()[:12]
    new_name = bundle.stem + f"-panel-live-{digest}" + bundle.suffix
    new_bundle = bundle.with_name(new_name)
    if new_bundle.exists():
        raise ValueError(f"refusing to overwrite existing output: {new_bundle.name}")
    new_ref = ref.replace(bundle.name, new_name, 1)
    new_html = replace_once(html, ref, new_ref, "HTML bundle reference")
    # All validation completed before either artifact is written.
    new_bundle.write_text(patched, encoding="utf-8")
    try:
        (dist / "index.html").write_text(new_html, encoding="utf-8")
    except Exception:
        new_bundle.unlink(missing_ok=True)
        raise
    return new_bundle, dist / "index.html"


class LivePatchTests(unittest.TestCase):
    def fixture(self) -> str:
        return "\\n".join([
            CLASS_ANCHOR, ATTACH_ANCHOR,
            *REQUIRED.values(),
            'var a="isOpen(){return!this.panel.hidden&&!this.host.hidden}setOpen(e){this.panel.hidden=!e}";'
        ])

    def test_adds_only_gesture_and_keeps_verified_features(self):
        out = patch_text(self.fixture())
        self.assertEqual(out.count(MARKER), 1)
        self.assertIn("if(streak===3)", out)
        self.assertIn("__freeliteInstallTripleTap(this)", out)
        for signature in REQUIRED.values():
            self.assertIn(signature, out)

    def test_fails_closed_on_missing_anchor_and_duplicate(self):
        with self.assertRaises(ValueError):
            patch_text("missing anchors")
        patched = patch_text(self.fixture())
        with self.assertRaisesRegex(ValueError, "already present"):
            patch_text(patched)

    def test_gesture_is_three_finger_touch_only_and_cancels_motion(self):
        self.assertIn("e.pointerType!==`touch`", GESTURE)
        self.assertIn("contacts.size===3", GESTURE)
        self.assertIn("Math.hypot(e.clientX-p.x,e.clientY-p.y)>20", GESTURE)
        self.assertIn("if(streak===3)", GESTURE)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("dist", nargs="?", type=Path, help="site/dist directory")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify dist and Node syntax without writing")
    mode.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    try:
        if a.self_test:
            r = unittest.TextTestRunner(verbosity=2).run(
                unittest.defaultTestLoader.loadTestsFromTestCase(LivePatchTests))
            return 0 if r.wasSuccessful() else 1
        if a.dist is None:
            ap.error("dist directory is required (normally site/dist)")
        if a.check:
            bundle, _, _, checked = check_dist(a.dist, allow_existing=True)
            state = "installed gesture" if MARKER in checked else "gesture patch anchors"
            print(f"PASS: {bundle.name}; existing bot mods and {state} verified; JavaScript syntax valid; no files written.")
            return 0
        new_bundle, html = apply_dist(a.dist)
        print(f"PASS: wrote {new_bundle.name} and updated {html.name}; existing bundle preserved; no publication performed.")
        return 0
    except (OSError, UnicodeError, ValueError) as e:
        print(f"FAIL CLOSED: {e}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
