#!/usr/bin/env python3
"""Fail-closed, isolated patch for the current Freelite static bundle.

Usage: python extras_live.py /path/to/site-or-dist [--apply]
Default is verification only. With --apply, writes one new fingerprinted JS asset
and changes only its reference in index.html. It never publishes or edits workflows.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import re
import sys
import os


class PatchError(RuntimeError):
    pass


# Prove the patch is being applied to the expected live generation and that the
# existing panel wiring (telekill, plane kills, color picker) is not being lost.
REQUIRED = (
    'data-action="teleportKill"',
    'data-mod="planeAim"',
    'data-mod="planeGrenades"',
    'data-hologram-color',
    'color.addEventListener(`input`,()=>this.options.onHologramColor(color.value))',
    'setHologramColor(e){this.mods.hologramColor=e,this.chars.views[0]?.setEmissive(e,this.mods.hologram?.7:0)}',
    'this.player.kills+=1,this.player.damageDealt+=e,this.onBotKilled(t,`você`)',
)

# Each old anchor must occur once; changes are local to the existing runtime.
EDITS = (
    (
        'this.bots.update(e,this.botContext()),this.player.alive&&!this.playerDowned&&!this.zone.contains',
        'this.bots.update(e,this.botContext()),this.mods.killJumpers&&this.killJumpingBots(),this.player.alive&&!this.playerDowned&&!this.zone.contains',
        'keep killing jumping bots after the player leaves the plane',
    ),
    (
        'if(e){let t=this.bots.damage(e.id,1e5,!0,this.botContext());t&&(this.player.kills+=1,this.player.damageDealt+=100,this.onBotKilled(t,`você`)),this.planeAimTimer=.35}',
        'if(e){this.killPlanePassenger(e),this.planeAimTimer=.35}',
        'passenger kill uses the true remaining health + shield and normal kill callback',
    ),
    (
        'dropPlaneGrenade(){if(this.grenades.length<8)this.grenades.push({pos:this.planePos.clone(),vel:new W(0,0,0),timer:4.5})}',
        'dropPlaneGrenade(){if(this.grenades.length<8)this.grenades.push({pos:this.planePos.clone(),vel:new W(0,0,0),timer:4.5,plane:!0})}',
        'mark only airplane drops for player credit',
    ),
    (
        'this.explode(t.pos),t.timer=99',
        'this.explode(t.pos,t.plane===!0,!t.plane||this.phase!==`plane`),t.timer=99',
        'credit plane bomb damage and avoid hitting the player while still aboard',
    ),
    (
        'explode(e){this.fx.explosion(e),this.hooks.onAudio(`explode`);for(let t of this.bots.list){if(!t.alive||t.downed||this.gameMode===`contra-squad`&&t.team===0)continue;let n=t.pos.distanceTo(e);if(n<7){let e=90*(1-n/7),r=this.bots.damage(t.id,e,!0,this.botContext());r&&this.onBotKilled(r,`você`)}}if(!this.training&&this.player.alive&&!this.playerDowned){let t=this.player.pos.distanceTo(e);if(t<7){let e=this.player.takeDamage(80*(1-t/7),!0);this.player.addShake(1),this.hooks.onHurt(),e&&this.onPlayerDeath(`explosão`)}}}',
        'explode(e,t=!1,n=!0){this.fx.explosion(e),this.hooks.onAudio(`explode`);for(let bot of this.bots.list){if(!bot.alive||bot.downed||this.gameMode===`contra-squad`&&bot.team===0)continue;let distance=bot.pos.distanceTo(e);if(distance<7){let damage=90*(1-distance/7),dealt=Math.min(bot.health+bot.shield,damage),killed=this.bots.damage(bot.id,damage,!0,this.botContext());t&&(this.player.damageDealt+=dealt),killed&&(t&&(this.player.kills+=1),this.onBotKilled(killed,`você`))}}if(n&&!this.training&&this.player.alive&&!this.playerDowned){let distance=this.player.pos.distanceTo(e);if(distance<7){let killed=this.player.takeDamage(80*(1-distance/7),!0);this.player.addShake(1),this.hooks.onHurt(),killed&&this.onPlayerDeath(`explosão`)}}}',
        'credit exact bot damage/kills for airplane grenades while preserving the normal explosion routine',
    ),
)

# Add the tested helper near the existing plane/bot routines.
HELPER_ANCHOR = 'dropPlaneGrenade(){'
HELPER = 'killPlanePassenger(e){let damage=e.health+e.shield,killed=this.bots.damage(e.id,1e5,!0,this.botContext());return killed&&(this.player.kills+=1,this.player.damageDealt+=damage,this.onBotKilled(killed,`você`)),killed}'


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise PatchError(f'{label}: esperava 1 âncora, encontrei {count}')
    return text.replace(old, new, 1)


def patch_bundle(source: str) -> tuple[str, list[str]]:
    for anchor in REQUIRED:
        if source.count(anchor) < 1:
            raise PatchError(f'Bundle divergente; recurso existente ausente: {anchor[:90]}')
    result = source
    changes: list[str] = []
    for old, new, label in EDITS:
        result = replace_once(result, old, new, label)
        changes.append(label)
    result = replace_once(result, HELPER_ANCHOR, HELPER + HELPER_ANCHOR,
                          'add tested plane passenger helper')
    changes.append('add plane passenger kill helper')
    # Guard the outcomes and reject accidental duplicate patching.
    for required in ('killPlanePassenger(e)', 'plane:!0', 'this.explode(t.pos,t.plane===!0,',
                     'explode(e,t=!1,n=!0){', 'this.player.kills+=1'):
        if required not in result:
            raise PatchError(f'Pós-condição ausente: {required}')
    return result, changes


def prepare(site: Path) -> tuple[Path, bytes, Path, bytes, list[str]]:
    site = site.resolve()
    html_path = site / 'index.html'
    if not html_path.is_file():
        raise PatchError(f'index.html ausente em {site}')
    html_bytes = html_path.read_bytes()
    try:
        html = html_bytes.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise PatchError(f'index.html não é UTF-8: {exc}') from exc
    refs = re.findall(r'(<script\b[^>]*\btype=["\']module["\'][^>]*\bsrc=["\'])([^"\']+\.js)(["\'][^>]*>)', html, re.I)
    if len(refs) != 1:
        raise PatchError(f'Esperava uma única referência de script module .js; encontrei {len(refs)}')
    prefix, ref, suffix = refs[0]
    if ref.startswith(('http:', 'https:', '//')) or '?' in ref or '#' in ref:
        raise PatchError(f'Referência de bundle inesperada: {ref}')
    bundle_path = (site / ref.removeprefix('./')).resolve()
    if site not in bundle_path.parents or not bundle_path.is_file():
        raise PatchError(f'Bundle ausente ou fora da raiz: {bundle_path}')
    try:
        original = bundle_path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as exc:
        raise PatchError(f'Não foi possível ler bundle UTF-8: {exc}') from exc
    patched, changes = patch_bundle(original)
    fingerprint = sha256(patched.encode('utf-8')).hexdigest()[:12]
    new_name = f'{bundle_path.stem}-extras-live-{fingerprint}{bundle_path.suffix}'
    new_bundle = bundle_path.with_name(new_name)
    if new_bundle.exists():
        if new_bundle.read_text(encoding='utf-8') != patched:
            raise PatchError(f'Asset versionado já existe com conteúdo diferente: {new_bundle.name}')
    new_ref = ref.rsplit('/', 1)[0] + '/' + new_name if '/' in ref else new_name
    new_html = replace_once(html, prefix + ref + suffix, prefix + new_ref + suffix, 'module bundle reference')
    return html_path, new_html.encode('utf-8'), new_bundle, patched.encode('utf-8'), changes


def atomic_write(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + '.extras-live.tmp')
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site_dist', type=Path, help='pasta com index.html e assets/')
    parser.add_argument('--apply', action='store_true', help='grava o novo bundle e a referência no index.html')
    args = parser.parse_args()
    try:
        html_path, html_data, bundle_path, bundle_data, changes = prepare(args.site_dist)
        if args.apply:
            # All input and anchors are validated before either target is written.
            if not bundle_path.exists():
                atomic_write(bundle_path, bundle_data)
            atomic_write(html_path, html_data)
        mode = 'Aplicado' if args.apply else 'Verificado (nenhuma alteração)'
        print(f'{mode}: {len(changes)} ajustes no bundle; ref={bundle_path.name}')
        for change in changes:
            print(f'- {change}')
        if not args.apply:
            print('Use --apply para gravar no site/dist; nenhuma publicação é feita.')
        return 0
    except (OSError, PatchError) as exc:
        print(f'ERRO: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
