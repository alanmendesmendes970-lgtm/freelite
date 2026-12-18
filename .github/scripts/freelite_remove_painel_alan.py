#!/usr/bin/env python3
"""Isolated, fail-closed patch for the Freelite production JS; never commits/pushes."""
import argparse, hashlib, re, sys, urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
SITE='https://alanmendesmendes970-lgtm.github.io/freelite/'
BASE_COMMIT='52826c2d6fbf3f05d1946ba6e7f4fdedd04d40f9'
class Scripts(HTMLParser):
 def __init__(self): super().__init__(); self.urls=[]
 def handle_starttag(self,tag,attrs):
  u=dict(attrs).get('src','')
  if tag=='script' and '/assets/index-' in u and u.endswith('.js'): self.urls.append(u)
def patch(s):
 a='var Yg=class'; b='let M=new Yg('
 if s.count(a)!=1 or s.count(b)!=1: raise ValueError('build differs: unique panel class/initializer not found')
 i,j=s.index(a),s.index(b)
 class_end=s.find('function Xg(',i,j)
 if class_end<0 or 'hacker-panel-host' not in s[i:class_end] or not s[i:class_end].endswith('};'): raise ValueError('panel class boundary mismatch')
 endtok=');C.setLoading(`PRONTO`)'; k=s.find(endtok,j)
 if k<0 or s.find(endtok,k+1)>=0: raise ValueError('initializer boundary mismatch')
 out=s[:i]+s[class_end:j]+'let M={setActive(){},isOpen(){return!1}};'+s[k+2:]
 for pat in (r'<button class="touch-btn t-emote" data-touch="emote"[^>]*>.*?</button>\s*',r'<button type="button" class="touch-btn t-lol" data-lol-emote[^>]*>.*?</button>\s*'):
  out,n=re.subn(pat,'',out,count=1,flags=re.S)
  if n!=1: raise ValueError('duplicate emote button missing/ambiguous')
 if 'new Yg(' in out or 'class="touch-btn t-emote"' in out or 'class="touch-btn t-lol"' in out: raise ValueError('removed control remains')
 if 'let M={setActive(){},isOpen(){return!1}};' not in out or 't-jump' not in out or 'async function a_()' not in out: raise ValueError('no-op, bootstrap or normal jump control validation failed')
 return out
def main():
 import subprocess
 ap=argparse.ArgumentParser();ap.add_argument("dist",type=Path);args=ap.parse_args()
 root=args.dist.resolve();page=root/"index.html";html=page.read_text(encoding="utf-8")
 refs=re.findall(r"<script\b[^>]*\btype=\"module\"[^>]*\bsrc=\"([^\"]+\.js)\"",html)
 if len(refs)!=1:raise ValueError("Unexpected bundle reference")
 ref=refs[0];bundle=(root/ref.removeprefix("./")).resolve()
 if root not in bundle.parents:raise ValueError("Unsafe bundle path")
 source=bundle.read_text(encoding="utf-8");out=patch(source)
 subprocess.run(["node","--check","--input-type=module"],input=out,text=True,check=True)
 name=bundle.stem+"-sem-painel-"+hashlib.sha256(out.encode()).hexdigest()[:12]+bundle.suffix
 newref=ref.rsplit("/",1)[0]+"/"+name if "/" in ref else name
 if html.count(ref)!=1:raise ValueError("Unexpected reference count")
 (bundle.parent/name).write_text(out,encoding="utf-8")
 page.write_text(html.replace(ref,newref,1),encoding="utf-8")
 print("Painel e atalhos duplicados removidos; sintaxe validada")
if __name__=="__main__":main()
