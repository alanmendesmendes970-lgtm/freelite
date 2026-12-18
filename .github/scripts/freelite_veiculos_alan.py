#!/usr/bin/env python3
"""Temporary /dev/shm adapter for the real published Freelite bundle."""
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("base_vehicles", HERE/"atualizacao_veiculos_base.py")
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
# Model long axis follows local Z / forward motion; correct the AABB projection.
_old_dims='hx=(L*c+W*s)/2,hz=(L*s+W*c)/2'
_new_dims='hx=(W*c+L*s)/2,hz=(L*c+W*s)/2'
if base.METHODS.count(_old_dims)!=1: raise RuntimeError('Fórmula de collider base mudou; sem alterações')
base.METHODS=base.METHODS.replace(_old_dims,_new_dims,1)
_old_ui='if(this._fvPanel)return;'
_new_ui='if(this._fvPanel){this._fvPanel.hidden=!1;return}'
if base.METHODS.count(_old_ui)!=1: raise RuntimeError('Âncora de reexibição dos controles mudou; sem alterações')
base.METHODS=base.METHODS.replace(_old_ui,_new_ui,1)
MOVE_CALL="this.player.step(e,t.move,u,n,this.island,this.playerEvents,this.mods.flyHack?t.held(`jump`)||n?1:l?-1:0:0);"
def patch_source(source: str) -> str:
    if base.MARKER in source: return source
    if source.count(base.GAME_ANCHOR)!=1: raise RuntimeError('Âncora do ciclo de jogo incompatível/ambígua; sem alterações')
    if source.count(MOVE_CALL)!=1: raise RuntimeError('Âncora real de movimento incompatível/ambígua; sem alterações')
    if source.count('this.resetMatchPlayer(e);')!=1: raise RuntimeError('Âncora de início da partida incompatível; sem alterações')
    if source.count('this.player.step(e,t.move,')!=1: raise RuntimeError('Chamada de movimento do personagem mudou; sem alterações')
    out=source.replace(base.GAME_ANCHOR,'setReducedMotion(e){this.reducedMotion=e}'+base.METHODS+'start(',1)
    out=out.replace('this.resetMatchPlayer(e);','this.resetMatchPlayer(e);this._fvReset();this._fvEnsureUI();',1)
    if out.count(base.STEP_ANCHOR)!=1: raise RuntimeError('Pós-movimento real incompatível/ambíguo; sem alterações')
    if out.count('this.player.step(e,t.move,')!=1: raise RuntimeError('Chamada de movimento do personagem mudou; sem alterações')
    out=out.replace('this.player.step(e,t.move,','this._fvBeforeStep(),this.player.step(e,this._fvActive?{x:0,y:0}:t.move,',1)
    if out.count(';if(this._chupetaPad')!=1: raise RuntimeError('Âncora de ação pós-movimento incompatível; sem alterações')
    out=out.replace(';if(this._chupetaPad',';this._fvStep(e);if(!this._fvActive&&this._chupetaPad',1)
    if out.count(base.MARKER)!=0: raise RuntimeError('Marcador inesperado antes da validação')
    out=out.replace('g.userData.freeliteVehicle=kind;return g}',f'g.userData.freeliteVehicle=kind;return g}}/*{base.MARKER}*/',1)
    if out.count(base.MARKER)!=1: raise RuntimeError('Marcador de integração não ficou único')
    base.check_syntax(out)
    return out
base.patch_source=patch_source
base.main()
