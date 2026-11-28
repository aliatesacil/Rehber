import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent net/pad and preservation audit plus native KiCad rule checks."""
from pathlib import Path
import os, json, subprocess, hashlib, xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-motion-land-'+k.lower())
from kicad_sexpr import parse,child,children
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/motion-footprint';S=O.parent/'rail-sense';name='rehber-v23-health-motion-land';old='rehber-v22-health-sense'
def comps(path):
 r=E.parse(path).getroot()
 return {c.get('ref'):(c.findtext('value'),c.findtext('footprint')) for c in r.findall('./components/comp')},{(n.get('ref'),n.get('pin')):(net.get('name'),n.get('pinfunction'),n.get('pintype')) for net in r.findall('./nets/net') for n in net.findall('node')}
cs,ns=comps(O/'netlist.xml');bc,bn=comps(S/'netlist.xml');assert ns==bn and len(cs)==354
for ref,v in bc.items():assert cs[ref][0]==v[0] and (ref=='U1561' or cs[ref][1]==v[1])
assert cs['U1561'][1]=='RehberVitalsMotion:LIS2DW12_LGA12_PROJECT_CANDIDATE'
expected={'1':('SCL_SPC','HUB_SCL_1V8'),'2':('CS','PPG_1V8'),'3':('SDO_SA0','PPG_1V8'),'4':('SDA_SDI_SDO','HUB_SDA_1V8'),'6':('GND','GND'),'7':('RES','GND'),'8':('GND','GND'),'9':('VDD','PPG_1V8'),'10':('VDD_IO','PPG_1V8')}
for num,(func,net) in expected.items():assert ns['U1561',num][:2]==(net,func),(num,ns['U1561',num])
for num in ['5','11','12']:assert ns['U1561',num][0].startswith('unconnected-')
a=parse((O/(name+'.kicad_pcb')).read_text());z=parse((S/(old+'.kicad_pcb')).read_text())
def refs(d):return {next(v[2] for v in children(f,'property') if v[1]=='Reference'):f for f in children(d,'footprint')}
af,zf=refs(a),refs(z);assert len(af)==353 and len(zf)==352
for ref,obj in zf.items():assert af[ref]==obj,ref
for kind in set(v[0] for v in z if isinstance(v,list))-{'footprint','net'}:assert children(a,kind)==children(z,kind),kind
assert (O/(name+'.kicad_dru')).read_bytes()==(S/(old+'.kicad_dru')).read_bytes()
oldnets={n[1]:n[2] for n in children(z,'net')};newnets={n[1]:n[2] for n in children(a,'net')};assert all(newnets[k]==v for k,v in oldnets.items())
b=p.LoadBoard(str(O/(name+'.kicad_pcb')));f=next(f for f in b.GetFootprints() if f.GetReference()=='U1561');assert (f.GetPosition().x,f.GetPosition().y)==(p.FromMM(310),p.FromMM(145))
fixture={1:(-.7625,-.75),2:(-.7625,-.25),3:(-.7625,.25),4:(-.7625,.75),5:(-.25,.7625),6:(.25,.7625),7:(.7625,.75),8:(.7625,.25),9:(.7625,-.25),10:(.7625,-.75),11:(.25,-.7625),12:(-.25,-.7625)}
pads={int(q.GetNumber()):q for q in f.Pads() if q.GetNumber()};assert set(pads)==set(range(1,13))
from shapely.geometry import box
cu=[];mask=[];paste=[]
for num,q in pads.items():
 x,y=fixture[num];assert (q.GetPosition().x-f.GetPosition().x,q.GetPosition().y-f.GetPosition().y)==(p.FromMM(x),p.FromMM(y))
 assert (q.GetNetname(),q.GetPinFunction(),q.GetPinType())==ns['U1561',str(num)]
 w,h=map(p.ToMM,[q.GetSize().x,q.GetSize().y]);assert (w,h)==((.35,.375) if num in [5,6,11,12] else (.375,.35))
 assert q.IsOnLayer(p.F_Cu) and q.IsOnLayer(p.F_Mask) and not q.IsOnLayer(p.F_Paste)
 assert q.GetSolderMaskExpansion(p.F_Mask)==p.FromMM(.025)
 cu.append(box(x-w/2,y-h/2,x+w/2,y+h/2));mask.append(box(x-w/2-.025,y-h/2-.025,x+w/2+.025,y+h/2+.025))
apertures=[q for q in f.Pads() if not q.GetNumber()];assert len(apertures)==12
for q in apertures:
 assert q.IsOnLayer(p.F_Paste) and not q.IsOnLayer(p.F_Cu) and not q.IsOnLayer(p.F_Mask)
 x,y=map(p.ToMM,[q.GetPosition().x-f.GetPosition().x,q.GetPosition().y-f.GetPosition().y]);w,h=map(p.ToMM,[q.GetSize().x,q.GetSize().y]);poly=box(x-w/2,y-h/2,x+w/2,y+h/2);matches=[c for c in cu if c.contains(poly)];assert len(matches)==1 and abs(poly.area/matches[0].area-.8)<.00001;paste.append(poly)
mincu=min(a.distance(b) for i,a in enumerate(cu) for b in cu[i+1:]);minmask=min(a.distance(b) for i,a in enumerate(mask) for b in mask[i+1:]);assert mincu>.14999 and minmask>.09999
b.BuildConnectivity();b.GetConnectivity().RecalculateRatsnest();edges=b.GetConnectivity().GetUnconnectedCount(False)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for kind,args,suffix in [('erc',['sch','erc'],'.kicad_sch'),('drc',['pcb','drc','--schematic-parity'],'.kicad_pcb')]:
 r=subprocess.run([cli,*args,'--format','json','-o',str(O/(kind+'.json')),str(O/(name+suffix))],capture_output=True,text=True);(O/(kind+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
erc=json.loads((O/'erc.json').read_text());drc=json.loads((O/'drc.json').read_text());ev=[v for s in erc['sheets'] for v in s.get('violations',[])]
from collections import Counter
def identity(v):return (v['type'],v['description'],tuple(sorted(x['uuid'] for x in v.get('items',[]))))
before=Counter(identity(v) for v in json.loads((S/'drc.json').read_text())['violations']);after=Counter(identity(v) for v in drc['violations'])
assert not before-after, 'Prior DRC evidence unexpectedly disappeared'
delta=list((after-before).elements());assert len(delta)==8 and all(v[0]=='clearance' for v in delta)
for v in drc['violations']:
 if identity(v) in delta:assert all('U1561' in x['description'] for x in v['items'])
report={'status':'UNROUTED_PROJECT_LAND_CANDIDATE','schematic_refs':354,'PCB_footprints':353,'previous_full_footprint_ASTs_preserved':352,'all_old_pin_function_nets_preserved':True,'old_tracks_vias_zones_graphics_rules_preserved':True,'missing_footprints':sorted(set(cs)-set(af)),'ERC':len(ev),'DRC':len(drc.get('violations',[])),'reported_unconnected_items':len(drc.get('unconnected_items',[])),'whole_graph_unrouted_edges':edges,'schematic_parity_findings':len(drc.get('schematic_parity',[])),'min_Cu_gap_mm':mincu,'min_mask_web_mm':minmask,'paste_area_fraction':.8,'body_fit':False,'physical_test':False,'manufacturing_qualified':False,'goal_complete':False}
assert report['missing_footprints']==['Y1501'] and not ev
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n')
# Review diagram is derived from independently read native pad coordinates.
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 4 4" width="800" height="800"><rect x="-2" y="-2" width="4" height="4" fill="#17202b"/><rect x="-1" y="-1" width="2" height="2" fill="none" stroke="#aaa" stroke-width=".015"/>']
for num,q in pads.items():
 x,y=fixture[num];w,h=map(p.ToMM,[q.GetSize().x,q.GetSize().y]);svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="#d8ad56"/><text x="{x}" y="{y+.045}" text-anchor="middle" font-family="sans-serif" font-size=".13">{num}</text>')
for poly in paste:
 x0,y0,x1,y1=poly.bounds;svg.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="none" stroke="#d4ffff" stroke-width=".008"/>')
svg+=['<circle cx="-1.25" cy="-1.25" r=".10" fill="none" stroke="white" stroke-width=".025"/><text x="0" y="-1.65" fill="white" font-family="sans-serif" font-size=".17" text-anchor="middle">LIS2DW12 | TOP VIEW | candidate</text>','<text x="0" y="1.7" fill="white" font-family="sans-serif" font-size=".12" text-anchor="middle">Gold: copper / white: paste / grey: nominal body</text></svg>']
preview=O/'preview';preview.mkdir(exist_ok=True);(preview/'land.svg').write_text(''.join(svg))
import cairosvg
cairosvg.svg2png(url=str(preview/'land.svg'),write_to=str(preview/'land.png'))
print(json.dumps(report))
