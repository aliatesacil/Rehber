#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Screen connector envelopes against CURRENT placement, not global packing feasibility."""
from pathlib import Path
import json, hashlib
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research'
d=json.loads((root/'mechanical/v11/interface.json').read_text());outline=d['board']['outline_xy']
b=p.LoadBoard(str(root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'))
inside=json.loads((root/'hardware/v10/electrical/placement.json').read_text())['placements']
requirements=json.loads((root/'hardware/current-requirements.json').read_text())
assert d['body_mm']==[requirements['body_limit_mm'][k] for k in ['height','width','depth']]
footprints={f.GetReference():f for f in b.GetFootprints()}
j2=footprints['J2']
assert 'DF65' in j2.GetValue() and j2.GetLayer()==p.F_Cu and 'J2' not in inside
obstacles={'F':[],'B':[]}
for f in b.GetFootprints():
 if f.GetReference() not in inside:continue
 side='B' if f.GetLayer()==p.B_Cu else 'F';layer=p.B_CrtYd if side=='B' else p.F_CrtYd
 pts=[v for g in f.GraphicalItems() if g.GetLayer()==layer for v in (g.GetStart(),g.GetEnd())]
 if not pts:continue
 xs=[p.ToMM(v.x)-100 for v in pts];ys=[p.ToMM(v.y)-100 for v in pts]
 obstacles[side].append(dict(ref=f.GetReference(),rect=[min(xs),min(ys),max(xs),max(ys)],source='placed PCB courtyard'))
for a in d['items']:
 if a['ref'] in ('HAPTIC_L','HAPTIC_R','BATCONN') or a['status'].startswith('AREA'):continue
 x,y,z=a['origin'];w,h,t=a['size']
 side='F' if z>=3.2-1e-6 else 'B' if z+t<=2.6+1e-6 else None
 if side:obstacles[side].append(dict(ref=a['ref'],rect=[x-.25,y-.25,x+w+.25,y+h+.25],source='mechanical envelope plus0.25mm XY screening margin'))
def point_inside(x,y):
 hit=False
 for a,c in zip(outline,outline[1:]+outline[:1]):
  ax,ay=a;cx,cy=c
  if abs((x-ax)*(cy-ay)-(y-ay)*(cx-ax))<1e-9 and min(ax,cx)-1e-9<=x<=max(ax,cx)+1e-9 and min(ay,cy)-1e-9<=y<=max(ay,cy)+1e-9:return True
  if (ay>y)!=(cy>y) and x<(cx-ax)*(y-ay)/(cy-ay)+ax:hit=not hit
 return hit
def overlaps(a,c):return min(a[2],c[2])-max(a[0],c[0])>1e-7 and min(a[3],c[3])-max(a[1],c[1])>1e-7
def valid(rect,side):
 x,y,X,Y=rect
 return all(point_inside(u,v) for u,v in [(x,y),(X,y),(X,Y),(x,Y),((x+X)/2,y),((x+X)/2,Y),(x,(y+Y)/2),(X,(y+Y)/2)]) and not any(overlaps(rect,a['rect']) for a in obstacles[side])
def search(w,h,side):
 count=0;examples=[]
 for k in range(2):
  W,H=(w,h) if k==0 else (h,w)
  for ix in range(20,451):
   x=ix/10
   for iy in range(20,391):
    y=iy/10;rect=[x-W/2,y-H/2,x+W/2,y+H/2]
    if valid(rect,side):
     count+=1
     if len(examples)<3:examples.append(dict(center=[x,y],size=[W,H],angle=90*k))
 return dict(grid_step_mm=.1,orientations_deg=[0,90],sampled_valid_positions=count,examples=examples)
# Current J2 courtyard; BOTH dimensions exceed the clear upper transverse strip.
df65=search(8.3,7.4,'F')
pts=[v for g in j2.GraphicalItems() if g.GetLayer()==p.F_CrtYd for v in (g.GetStart(),g.GetEnd())]
assert abs(p.ToMM(max(v.x for v in pts)-min(v.x for v in pts))-8.3)<1e-5
assert abs(p.ToMM(max(v.y for v in pts)-min(v.y for v in pts))-7.4)<1e-5
bm25=search(5.7,3.4,'F')
chosen=[36.0,22.05,41.7,25.45]
assert valid(chosen,'F')
allocation=next(a for a in d['items'] if a['ref']=='BATCONN')
assert allocation['origin']==[36.0,22.05,3.2] and allocation['size']==[5.7,3.4,1.5]
# A straight flat5mm-wide FPC from the battery edge to the connector would
# cross the current supervisor body. Record the conflict instead of calling it fitted.
flat_fpc=[22.2,21.25,38.85,26.25]
fpc_conflicts=[a['ref'] for a in obstacles['F'] if overlaps(flat_fpc,a['rect'])]
assert 'SUP' in fpc_conflicts or 'U202' in fpc_conflicts
current=json.loads((root/'hardware/v10/power/reports/power-limits.json').read_text())['cell_current_estimate_A']
r=dict(scope='sampled axis-aligned connector envelopes in the CURRENT layout only; no global impossibility claim',
 body_mm=d['body_mm'],DF65_top=df65,DF65_bottom_height_rejected=True,DF65_nominal_mated_height_mm=1.8,bottom_allocation_mm=1.4,
 BM25_top=bm25,BM25_chosen_center_mm=[38.85,23.75],BM25_chosen_allocation_mm=[5.7,3.4,1.5],
 BM25_catalog_mated_height_mm=.7,BM25_provisional_stack_mm={'mated_connector':.7,'FPC':.15,'SUS_stiffener':.2,'stiffener_adhesive':.05,'solder_allowance':.1,'retention_and_tolerance_allowance':.3},
 straight_flat_FPC_swept_rect_mm=flat_fpc,straight_flat_FPC_conflicts=sorted(set(fpc_conflicts)),
 BM25_catalog_power_contact_rating_A=10,BM25_catalog_signal_rating_A=.3,BM25_catalog_mating_cycles=10,
 scenario_cell_current_A=current,BM25_catalog_5mOhm_per_power_contact_pair_loss_W=round(current**2*.01,4),
 main_PCB_J2_still_DF65=True,BM25_land_and_pin_map_released=False,battery_FPC_designed=False,
 FPC_routing_complete=False,connector_assembly_qualified=False,full_fit=False,
 next=['Reconcile current BM25 customer drawing/terminal map with catalog; prepare main and mating FPC lands',
 'Qualify the nominal raised R3mm flex route, top-edge pack exit, support and mating plane before electrical J2 replacement',
 'Define protected-pack flex exit, matching polarity, NTC, retention and assembly sequence',
 'Route battery power and temperature sense; qualify combined flex/connector/PCB current and temperature'])
assert abs(sum(r['BM25_provisional_stack_mm'].values())-1.5)<1e-9
r['input_SHA256']={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in ['mechanical/v11/interface.json','hardware/v10/electrical/placement.json','hardware/v10/electrical/rehber-v10-electrical.kicad_pcb','hardware/current-requirements.json']}
r['source_record']='battery-interface-sources.json'
r['raised_FPC_geometry_report']='battery-flex-check.json'
r['raised_FPC_scope']='Separate nominal elevated route avoids the flat-path collision; protected pack exit, carrier, copper and retention remain unqualified'
(out/'battery-interface-fit.json').write_text(json.dumps(r,indent=2)+'\n')
# CAD projection for reviewing the selected reservation and the unresolved flex.
from html import escape
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1150" height="950" viewBox="0 0 1150 950">','<rect width="1150" height="950" fill="#f7f9fc"/>', '<g font-family="sans-serif" fill="#18384c">', '<text x="35" y="42" font-size="26">Pil bağlantısı: mevcut yerleşimde alan kontrolü</text>', '<text x="35" y="72" font-size="18">47 × 41 × 9,85 mm • üst yüz • BM25 aday alanı; tam montaj onayı değil</text>']
s=16;ox=75;oy=110
svg.append(f'<rect x="{ox}" y="{oy}" width="{47*s}" height="{41*s}" rx="35" fill="none" stroke="#acbac5" stroke-dasharray="6 5"/>')
svg.append(f'<polygon points="'+ ' '.join(f'{ox+x*s},{oy+y*s}' for x,y in outline)+'" fill="#fff" stroke="#526f83" stroke-width="2"/>')
bat=next(a for a in d['items'] if a['ref']=='BAT');x,y,_=bat['origin'];w,h,_=bat['size']
svg.append(f'<rect x="{ox+x*s}" y="{oy+y*s}" width="{w*s}" height="{h*s}" fill="#f0dfb5" stroke="#b4a270"/><text x="{ox+(x+1)*s}" y="{oy+(y+2)*s}" font-size="20">PİL</text><text x="{ox+(x+1)*s}" y="{oy+(y+4)*s}" font-size="16">Esnek devre çıkışı seçilmedi</text>')
for a in obstacles['F']:
 if a['source']!='mechanical envelope plus0.25mm XY screening margin':continue
 x,y,X,Y=a['rect'];svg.append(f'<rect x="{ox+x*s}" y="{oy+y*s}" width="{(X-x)*s}" height="{(Y-y)*s}" fill="#dfe6ed" stroke="#8398aa"/><text x="{ox+(x+.3)*s}" y="{oy+(y+1.4)*s}" font-size="15">{escape(a["ref"])}</text>')
x,y,X,Y=flat_fpc;svg.append(f'<rect x="{ox+x*s}" y="{oy+y*s}" width="{(X-x)*s}" height="{(Y-y)*s}" fill="#f39f48" fill-opacity=".3" stroke="#b76b16" stroke-dasharray="6 4"/>')
x,y,X,Y=chosen;svg.append(f'<rect x="{ox+x*s}" y="{oy+y*s}" width="{(X-x)*s}" height="{(Y-y)*s}" fill="#3ac3b7" stroke="#117c73" stroke-width="2"/>')
for y,text in [(810,'Turkuaz: BM25 konnektör + esnek devre ucu için aday alan.'),(841,'Turuncu: düz esnek devre koridoru; mevcut SUP/U202 ile çakışıyor.'),(872,f'DF65: {df65["sampled_valid_positions"]} uygun üst yüz konumu / 0,1 mm tarama. Alt yüzde yükseklik yetersiz.'),(905,'Ana elektrik PCB’sindeki J2 henüz değiştirilmedi. Pil bağlantısı tamamlanmış değildir.')]:svg.append(f'<text x="35" y="{y}" font-size="18">{text}</text>')
svg.append('</g></svg>');(out/'battery-interface-fit.svg').write_text('\n'.join(svg))
print(json.dumps({k:v for k,v in r.items() if k not in ['next']},indent=2))
