#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Repair full schematic associations and read back an unrouted18-part cell.

Never applies a subset placement over the incomplete full product.
"""
from pathlib import Path
import copy,hashlib,json,os,shutil,subprocess
import pcbnew as p
from kicad_sexpr import parse,child,children,emit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-placement';S=B/'stm32u575-3v3-candidate/full-candidate';L=O/'full-linked-candidate';C=O/'native-core';L.mkdir(exist_ok=True);C.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
name='rehber-v11-u575-3v3';path=S/(name+'.kicad_pcb');source=p.LoadBoard(str(path));sfps={f.GetReference():f for f in source.GetFootprints()}
paths={}
for f in S.glob('*.kicad_sch'):
 t=parse(f.read_text())
 for s in children(t,'symbol'):
  ref=next(v[2] for v in children(s,'property') if v[1]=='Reference')
  if ref.startswith('#'):continue
  assert ref not in paths,ref
  paths[ref]=child(child(child(s,'instances'),'project'),'path')[1]+'/'+child(s,'uuid')[1]
assert set(paths)==set(sfps) and len(paths)==248
linked=p.LoadBoard(str(path));changed=[]
for f in linked.GetFootprints():
 ref=f.GetReference();expected=paths[ref]
 if f.GetPath().AsString()!=expected:changed.append(dict(ref=ref,old_path=f.GetPath().AsString(),new_path=expected))
 x=p.KIID_PATH()
 for u in expected.split('/'):
  if u:x.push_back(p.KIID(u))
 f.SetPath(x)
assert {v['ref'] for v in changed}=={'U201',*{f'C11{i:02}' for i in range(1,15)},'TP1101','TP1102'}
for f in S.glob('*.kicad_sch'):(L/f.name).write_bytes(f.read_bytes())
for suffix in ['.kicad_pro','.kicad_dru']:(L/(name+suffix)).write_bytes((S/(name+suffix)).read_bytes())
for filename in ['netlist.xml','erc.json','BOM-CONDITIONAL.csv']:(L/filename).write_bytes((S/filename).read_bytes())
def tables(dest):
 for tab in ['fp-lib-table','sym-lib-table']:
  t=parse((S/tab).read_text())
  for lib in children(t,'lib'):
   uri=child(lib,'uri');original=Path(uri[1].replace('${KIPRJMOD}',str(S))).resolve();assert original.exists(),original
   uri[1]='${KIPRJMOD}/'+os.path.relpath(original,dest)
  (dest/tab).write_text(emit(t)+'\n')
tables(L);p.SaveBoard(str(L/(name+'.kicad_pcb')),linked)
def sig(f):
 return (f.GetValue(),f.GetLayer(),tuple(f.GetPosition()),f.GetOrientationDegrees(),f.GetFPID().GetLibNickname(),f.GetFPID().GetLibItemName(),sorted((a.GetNumber(),a.GetNetname(),tuple(a.GetPosition()),tuple(a.GetSize()),tuple(a.GetLayerSet().Seq())) for a in f.Pads()))
reloaded=p.LoadBoard(str(L/(name+'.kicad_pcb')))
assert len(list(reloaded.GetFootprints()))==248
for f in reloaded.GetFootprints():assert f.GetPath().AsString()==paths[f.GetReference()] and sig(f)==sig(sfps[f.GetReference()]),f.GetReference()
for kind in ['zone','segment','via','gr_line']:
 assert children(parse(path.read_text()),kind)==children(parse((L/(name+'.kicad_pcb')).read_text()),kind),kind
def run(args):
 r=subprocess.run(['kicad-cli',*args],capture_output=True,text=True);assert r.returncode==0,r.stderr
run(['pcb','drc','--format','json','-o',str(L/'drc.json'),str(L/(name+'.kicad_pcb'))]);dr=read(L/'drc.json');assert (len(dr['violations']),len(dr['unconnected_items']))==(262,499)
(O/'association-check.json').write_text(json.dumps(dict(status='FULL248_ALL_SCHEMATIC_PATHS_MATCH_AFTER17_FIXES',physical_parts=248,changed_associations=changed,unchanged_geometry_values_pin_nets=248,schematic_changes=0,ERC=0,DRC=262,unconnected=499,full_fit_proven=False,firmware_ported=False,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),path,S/'netlist.xml',*sorted(S.glob('*.kicad_sch'))]}),indent=2)+'\n')

trial=O/'reports/core-10p5mm.json';s=read(trial);assert s['status'] in ['OPTIMAL','FEASIBLE'] and s['subset'] and len(s['solution'])==18
entries={e['ref']:e for e in s['problem']['entries']};b=p.BOARD();b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(p.FromMM(.6));nets={}
for q in s['solution']:
 f=sfps[q['ref']].Duplicate();b.Add(f);f.SetPosition(p.VECTOR2I(0,0))
 if f.GetLayer()==p.B_Cu:f.Flip(p.VECTOR2I(0,0),False)
 opt=entries[q['ref']]['options'][q['option']]
 if opt['side']=='B':f.Flip(p.VECTOR2I(0,0),False)
 f.SetOrientation(p.EDA_ANGLE(opt['members'][0]['absolute_angle'],p.DEGREES_T))
 boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==(p.F_CrtYd if opt['side']=='F' else p.B_CrtYd)]
 l=min(g.GetLeft() for g in boxes)//1000-2;t=min(g.GetTop() for g in boxes)//1000-2
 f.Move(p.VECTOR2I((q['x']+100000-l)*1000,(q['y']+100000-t)*1000));f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for a in f.Pads():
  n=a.GetNetname()
  if not n:a.SetNetCode(0);continue
  if n not in nets:nets[n]=p.NETINFO_ITEM(b,n);b.Add(nets[n])
  a.SetNet(nets[n])
 # The diagnostic PCB is standalone; do not imply full schematic association.
 f.SetPath(p.KIID_PATH())
minx=min(q['x'] for q in s['solution']);miny=min(q['y'] for q in s['solution'])
maxx=max(q['x']+entries[q['ref']]['options'][q['option']]['w'] for q in s['solution']);maxy=max(q['y']+entries[q['ref']]['options'][q['option']]['h'] for q in s['solution'])
# The standalone coupon needs real board-edge margin. In a full PCB this cell
# rectangle is not an Edge.Cuts perimeter. Do not relax the0.5mm edge rule.
lx=(minx+100000-600)/1000;ly=(miny+100000-600)/1000;rx=(maxx+100000+600)/1000;ry=(maxy+100000+600)/1000
for a,z in [((lx,ly),(rx,ly)),((rx,ly),(rx,ry)),((rx,ry),(lx,ry)),((lx,ry),(lx,ly))]:
 g=p.PCB_SHAPE();g.SetShape(p.SHAPE_T_SEGMENT);g.SetLayer(p.Edge_Cuts);g.SetWidth(p.FromMM(.05));g.SetStart(p.VECTOR2I(*(p.FromMM(v) for v in a)));g.SetEnd(p.VECTOR2I(*(p.FromMM(v) for v in z)));b.Add(g)
cp=C/'u575-core18.kicad_pcb';p.SaveBoard(str(cp),b);cp.with_suffix('.kicad_pro').write_bytes((S/(name+'.kicad_pro')).read_bytes());cp.with_suffix('.kicad_dru').write_bytes((S/(name+'.kicad_dru')).read_bytes());tables(C)
run(['pcb','drc','--format','json','-o',str(C/'drc.json'),str(cp)]);dr=read(C/'drc.json')
native=p.LoadBoard(str(cp));nf={f.GetReference():f for f in native.GetFootprints()};assert len(nf)==18
native_pairs=[];boxchecks=0
for q in s['solution']:
 f=nf[q['ref']];opt=entries[q['ref']]['options'][q['option']];numbered={a.GetNumber():a for a in f.Pads() if a.GetNumber()};assert f.GetLayer()==(p.F_Cu if opt['side']=='F' else p.B_Cu)
 for item in opt['edge_copper_rects']:
  a=numbered[item['number']];v=a.GetBoundingBox()
  actual=[v.GetLeft(),v.GetTop(),v.GetRight(),v.GetBottom()];modelrect=[(q['x']+item['rect'][0]+100000)*1000,(q['y']+item['rect'][1]+100000)*1000,(q['x']+item['rect'][2]+100000)*1000,(q['y']+item['rect'][3]+100000)*1000]
  assert all(abs(x-y)<=1000 for x,y in zip(actual,modelrect)),(q['ref'],item['number'],actual,modelrect)
  assert a.GetNetname()==item['net'];boxchecks+=1
for rule in s['problem']['functional_pairs']:
 def pad(key):
  r,n=key.split(':');return next(a for a in nf[r].Pads() if a.GetNumber()==n)
 a=pad(rule['from']);z=pad(rule['to']);dist=(abs(a.GetPosition().x-z.GetPosition().x)+abs(a.GetPosition().y-z.GetPosition().y))/1000
 assert a.GetNetname()==z.GetNetname()==rule['net'] and dist<=rule['max_L1_um']
 if rule.get('same_face',True):assert nf[rule['from'].split(':')[0]].GetLayer()==nf[rule['to'].split(':')[0]].GetLayer()
 native_pairs.append(dict(rule,actual_native_projected_L1_um=dist))
assert not dr['violations'],dr['violations']
record=dict(status='NATIVE18_PART_POWER_RESET_PLACEMENT_READBACK',parts=18,search_window_mm=[10.5,10.5],nonoptimal_two_face_component_envelope_mm=[(maxx-minx)/1000,(maxy-miny)/1000],standalone_coupon_edge_margin_mm=.6,outline_mm=[rx-lx,ry-ly],source_full_product_parts=248,native_pad_boxes_checked=boxchecks,native_power_reset_pairs=native_pairs,DRC=len(dr['violations']),unconnected=len(dr['unconnected_items']),tracks_vias=0,
 manufacturing_qualified=False,capacitor_MPN_bias_ESR_qualified=False,actual_3D_paths_ground_loops_qualified=False,HDI_escape_qualified=False,full_fit_proven=False,applied_to_full_product=False,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),trial,path,O/'full248-problem.json',cp,cp.with_suffix('.kicad_pro'),cp.with_suffix('.kicad_dru')]})
(O/'native-core-check.json').write_text(json.dumps(record,indent=2)+'\n');print('Full248 associations repaired:',len(changed),'changes; core18 native DRC',record['DRC'],'open',record['unconnected'],'no routes/fullfit claim.')

# Plot actual reloaded native objects on both faces. No imagined PCB geometry.
P=O/'preview';P.mkdir(exist_ok=True);out=['<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="760" viewBox="0 0 1240 760">','<rect width="1240" height="760" fill="white"/>','<text x="30" y="38" font-family="sans-serif" font-size="23">STM32U575 besleme/reset yerleşimi — 18 parçalık koşullu inceleme</text>']
for side,base in [('F',55),('B',670)]:
 out.append(f'<text x="{base}" y="80" font-family="sans-serif" font-size="18">{"Üst yüz" if side=="F" else "Alt yüz"} / deney kartı {(rx-lx):.3f} × {(ry-ly):.3f} mm</text>');scale=48
 def pos(x,y):return base+(x/1e6-lx)*scale,105+(y/1e6-ly)*scale
 out.append(f'<rect x="{base}" y="105" width="{(rx-lx)*scale}" height="{(ry-ly)*scale}" fill="#f8fafc" stroke="#475569" stroke-width="2"/>')
 for ref,f in nf.items():
  if f.GetLayer()!=(p.F_Cu if side=='F' else p.B_Cu):continue
  boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==(p.F_CrtYd if side=='F' else p.B_CrtYd)]
  for v in boxes:
   x,y=pos(v.GetLeft(),v.GetTop());out.append(f'<rect x="{x}" y="{y}" width="{v.GetWidth()/1e6*scale}" height="{v.GetHeight()/1e6*scale}" fill="none" stroke="#64748b" stroke-width="1"/>')
  for a in f.Pads():
   if not a.GetNumber():continue
   v=a.GetBoundingBox();x,y=pos(v.GetLeft(),v.GetTop());color='#2563eb' if side=='F' else '#be123c'
   if a.GetShape()==p.PAD_SHAPE_CIRCLE:
    xx,yy=pos(a.GetPosition().x,a.GetPosition().y);out.append(f'<circle cx="{xx}" cy="{yy}" r="{a.GetSize().x/2e6*scale}" fill="{color}"/>')
   else:out.append(f'<rect x="{x}" y="{y}" width="{v.GetWidth()/1e6*scale}" height="{v.GetHeight()/1e6*scale}" fill="{color}"/>')
  x,y=pos(f.GetPosition().x,f.GetPosition().y);out.append(f'<rect x="{x-20}" y="{y-17}" width="40" height="14" fill="white" opacity=".92"/><text x="{x}" y="{y-5}" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#111827">{ref}</text>')
out.extend([f'<text x="30" y="630" font-family="sans-serif" font-size="17">Gerçek KiCad: DRC {record["DRC"]} / {record["unconnected"]} açık bağlantı. Bakır yollar ve vialar henüz yok.</text>','<text x="30" y="660" font-family="sans-serif" font-size="17">Bu bir alt devre incelemesidir. Tam 248 parçalı bilekliğin sığmasını veya çalışmasını doğrulamaz.</text>','<text x="30" y="690" font-family="sans-serif" font-size="17">47 × 41 × 9,85 mm / kordon-toka dahil en fazla 60 g / ARM, pil ömrü ve üretim kabulü açık.</text>','</svg>'])
(P/'native-core18.svg').write_text('\n'.join(out)+'\n')
import cairosvg
cairosvg.svg2png(url=str(P/'native-core18.svg'),write_to=str(P/'native-core18.png'))
