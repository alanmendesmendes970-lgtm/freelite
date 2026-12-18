#!/usr/bin/env python3
"""Fail-closed patch: live Freelite HTML/bundle -> isolated /dev/shm preview copy."""
import argparse, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
LIVE='https://alanmendesmendes970-lgtm.github.io/freelite/'
MARK='FREELITE_RED_ARENA_PATCH_2026'
METHOD=r'''buildFreeliteRedArena(){/*FREELITE_RED_ARENA_PATCH_2026*/
const root=new Nn();root.name="freelite-red-arena-procedural";this.scenery.add(root);
const fill=new Hs("#ffe6e1","#5b1820",1.35);root.add(fill);const key=new sc("#fff0e7",1.7);key.position.set(-3,6,5);root.add(key);const rim=new sc("#ff493e",1.15);rim.position.set(3,4,-4);root.add(rim);
const dark=new ts({color:"#101114",roughness:.32,metalness:.88}),metal=new ts({color:"#202126",roughness:.42,metalness:.82}),red=new Xr({color:"#ff332e"});
const base=new Z(new fa(2.52,2.52,.16,32),dark);base.position.set(0,.065,0);root.add(base);
for(const [rad,thick,color,y] of [[4.45,.038,"#ff332e",.025],[3.92,.016,"#a81820",.031]]){const m=new Xr({color,transparent:!0,opacity:.82});const q=new Z(new Wo(rad,thick,8,80),m);q.rotation.x=Math.PI/2;q.position.y=y;root.add(q)}
const reactor=new Nn();reactor.position.set(0,.16,-2.25);root.add(reactor);
const pedestal=new Z(new fa(.78,.78,.12,32),metal);pedestal.position.y=.13;reactor.add(pedestal);
const coreMat=new ts({color:"#511419",emissive:"#ff171c",emissiveIntensity:1.15,roughness:.24,metalness:.58});const core=new Z(new fa(.39,.39,1.05,16),coreMat);core.position.y=.78;reactor.add(core);
const shell=new Z(new fa(.48,.48,1.12,16),new Xr({color:"#ff3636",transparent:!0,opacity:.11,side:2,depthWrite:!1}));shell.position.y=.78;reactor.add(shell);
for(let y of [.34,1.2]){let q=new Z(new Wo(.66,.035,8,56),red);q.position.y=y;reactor.add(q)}
for(let i=0;i<6;i++){let a=i*Math.PI/3,x=Math.cos(a),z=Math.sin(a),q=new Z(new fa(.045,.045,.92,6),metal);q.position.set(x*.54,.78,z*.54);q.rotation.z=-x*.23;q.rotation.x=z*.23;reactor.add(q);let led=new Z(new fa(.025,.025,.48,6),red);led.position.set(x*.58,.78,z*.58);led.rotation.z=-x*.23;led.rotation.x=z*.23;reactor.add(led)}
const crown=new Z(new Wo(.92,.025,8,64),new Xr({color:"#ff382e",transparent:!0,opacity:.75}));crown.position.y=1.34;reactor.add(crown);const light=new ic("#ff241d",2.25,8);light.position.set(0,1.03,0);reactor.add(light);
const sparksN=56,pa=new Float32Array(sparksN*3);for(let i=0;i<sparksN;i++){let a=i*2.399963,r=.28+i%9*.065;pa[i*3]=Math.cos(a)*r;pa[i*3+1]=.32+i*17%49/20;pa[i*3+2]=Math.sin(a)*r}const pg=new Fr();pg.setAttribute("position",new X(pa,3));const sparks=new ra(pg,new Qi({color:"#ff8072",size:.055,transparent:!0,opacity:.65,depthWrite:!1}));sparks.frustumCulled=!1;root.add(sparks);
const smokeN=18,sa=new Float32Array(smokeN*3);for(let i=0;i<smokeN;i++){let a=i*2.399963,r=.35+i%6*.105;sa[i*3]=Math.cos(a)*r;sa[i*3+1]=.8+i*7%31/15;sa[i*3+2]=Math.sin(a)*r}const sg=new Fr();sg.setAttribute("position",new X(sa,3));const smoke=new ra(sg,new Qi({color:"#9d5556",size:.19,transparent:!0,opacity:.105,depthWrite:!1}));smoke.frustumCulled=!1;root.add(smoke);
this._freeliteRed={reactor,coreMat,crown,light,sparks,sparksN,smoke,smokeN};}
'''
def get(url,limit=15000000):
 r=urlopen(Request(url,headers={'User-Agent':'Freelite-lobby-local-patcher/1.0'}),timeout=40)
 if r.status!=200: raise RuntimeError(f'HTTP {r.status}: {url}')
 b=r.read(limit+1)
 if len(b)>limit: raise RuntimeError('Response size limit exceeded: '+url)
 return b
def once(s,a,b,label):
 n=s.count(a)
 if n!=1: raise RuntimeError(f'Fail closed: {label} anchor count {n}, expected 1')
 return s.replace(a,b,1)
def patch(raw):
 s=raw.decode('utf-8')
 if MARK in s: raise RuntimeError('Already patched; refusing double patch')
 sig=['yg=class','this.buildTechDetails(),this.view=new Om','setCharacter(e){','this.time+=n,this.camera.aspect=t','this.view.update(n,this.state,5)','this.animated.length=0,this.blinkers.length=0}},bg=']
 for x in sig:
  if x not in s: raise RuntimeError('Published bundle signature missing: '+x)
 a=s.index('yg=class'); tail='this.animated.length=0,this.blinkers.length=0}},bg='; b=s.index(tail,a)+len(tail)-len(',bg='); part=s[a:b]
 colors={'#070b19':'#06070a','#10142b':'#090a0e','#9dbbff':'#ff5948','#171c35':'#101115','#63d9ff':'#ff3932','#a56bff':'#b51e32','#227dff':'#ff342b','#37d5ff':'#ff3932','#42cfff':'#ff3932','#a873ff':'#ff2936','#4fe1ff':'#ff4738','#756aff':'#ff4338','#343468':'#41171b','#20243b':'#171719','#141b31':'#0d0e11','#202943':'#17181b','#38415c':'#3a2527','#303b52':'#252124','#425471':'#403033','#34415e':'#3a292c','#147ea0':'#a3212b','#5440a2':'#751b27','#8edfff':'#ff806f','#899acb':'#bb7470','#d7baff':'#ff9c8f','#454b8d':'#7e3031','#486b9f':'#b14b45'}
 for x,y in colors.items(): part=part.replace(x,y)
 part=once(part,'this.buildTechDetails(),this.view=new Om','this.buildTechDetails(),this.buildFreeliteRedArena(),this.view=new Om','constructor')
 part=once(part,'setCharacter(e){',METHOD+'setCharacter(e){','method insertion')
 anim=('this.time+=n;{if(this._freeliteRed){let f=this._freeliteRed,p=.78+.34*(Math.sin(this.time*2.15)+1)/2;f.coreMat.emissiveIntensity=p;f.crown.material.opacity=.48+.3*(Math.sin(this.time*2.15)+1)/2;f.light.intensity=1.7+.8*(Math.sin(this.time*2.15)+1)/2;f.reactor.rotation.y+=n*.11;let a=f.sparks.geometry.attributes.position.array;for(let i=0;i<f.sparksN;i++){let q=i*2.399963+this.time*.32,r=.28+i%9*.065;a[i*3]=Math.cos(q)*r;a[i*3+1]=.32+((a[i*3+1]-.32+n*(.48+i%4*.07))%2.45);a[i*3+2]=Math.sin(q)*r}f.sparks.geometry.attributes.position.needsUpdate=!0;let z=f.smoke.geometry.attributes.position.array;for(let i=0;i<f.smokeN;i++){let q=i*2.399963-this.time*.08,r=.35+i%6*.105;z[i*3]=Math.cos(q)*r;z[i*3+1]=.8+((z[i*3+1]-.8+n*.18)%2.05);z[i*3+2]=Math.sin(q)*r}f.smoke.geometry.attributes.position.needsUpdate=!0}}this.camera.aspect=t')
 part=once(part,'this.time+=n,this.camera.aspect=t',anim,'animation hook')
 for x in ['this.view.update(n,this.state,5)','setOutfit(e){this.view.setOutfit(e)}','setOutfitLevel(e){this.view.setOutfitLevel(e)}']:
  if x not in part: raise RuntimeError('Post-patch avatar/API check failed: '+x)
 return (s[:a]+part+s[b:]).encode()

def apply(root):
 root=Path(root); page=root/'index.html'; html=page.read_text(encoding='utf-8')
 matches=list(re.finditer(r'<script\b[^>]*\btype="module"[^>]*\bsrc="([^"]+\.js)"',html))
 if len(matches)!=1: raise RuntimeError('Referência do jogo inesperada')
 ref=matches[0].group(1); bundle=(root/ref.removeprefix('./')).resolve()
 if root.resolve() not in bundle.parents: raise RuntimeError('Referência fora do site')
 raw=bundle.read_bytes(); patched=patch(raw).decode('utf8')
 ctor='this.view=new Om(e,`#ffffff`),this.view.root.position.set(0,.35,0),'
 ctor2='this.view=new Om(e,`#ffffff`),this.view.lobbyIdleBones=[`Spine01`,`Spine02`].map(e=>this.view.pose.getObjectByName(e)).filter(e=>e&&e.isBone),this.view.root.position.set(0,.35,0),'
 update='this.view.update(n,this.state,5)}'
 update2='this.view.update(n,this.state,5),this.view.lobbyIdleBones?.forEach((e,t)=>{e.rotation.x+=Math.sin(this.time*1.35+t*.35)*.006})}'
 patched=once(patched,ctor,ctor2,'idle constructor'); patched=once(patched,update,update2,'idle update')
 name=bundle.stem+'-redlobby-'+hashlib.sha256(patched.encode()).hexdigest()[:12]+'.js'; target=bundle.with_name(name)
 target.write_text(patched,encoding='utf8'); subprocess.run(['node','--check',str(target)],check=True)
 newref=ref.rsplit('/',1)[0]+'/'+name; html=once(html,ref,newref,'bundle reference')
 css=Path('.github/lobby/lobby-red-glass.css'); js=Path('.github/lobby/lobby-red-glass.js')
 for source in (css,js):
  if not source.is_file() or not source.stat().st_size: raise RuntimeError('UI ausente: '+str(source))
  shutil.copyfile(source,root/'assets'/source.name)
 subprocess.run(['node','--check',str(root/'assets'/js.name)],check=True)
 html=once(html,'</head>','<link rel="stylesheet" href="./assets/lobby-red-glass.css" />\n</head>','head')
 html=once(html,'</body>','<script defer src="./assets/lobby-red-glass.js"></script>\n</body>','body')
 page.write_text(html,encoding='utf8');print('Lobby vermelho aplicado:',newref)
if __name__=='__main__':
 try: apply(sys.argv[1] if len(sys.argv)>1 else 'site/dist')
 except Exception as exc: print('Lobby não aplicado:',exc,file=sys.stderr);sys.exit(1)
