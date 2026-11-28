import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent crystal geometry, connectivity, old-object and native rule audit."""
from pathlib import Path
import os,json,subprocess,xml.etree.ElementTree as E
from collections import Counter
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-crystal-'+k.lower())
from kicad_sexpr import parse,child,children
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/crystal';S=O.parent/'motion-footprint';name='rehber-v24-health-crystal';old='rehber-v23-health-motion-land'
def read(path):
 r=E.parse(path).getroot();return {c.get('ref'):c for c in r.findall('./components/comp')},{(n.get('ref'),n.get('pin')):(net.get('name'),n.get('pinfunction'),n.get('pintype')) for net in r.findall('./nets/net') for n in net.findall('node')}
cs,ns=read(O/'netlist.xml');bc,bn=read(S/'netlist.xml');assert len(cs)==354 and ns==bn
for ref,c in bc.items():
 if ref!='Y1501':assert cs[ref].findtext('value')==c.findtext('value') and cs[ref].findtext('footprint')==c.findtext('footprint'),ref
fields={v.get('name'):v.text for v in cs['Y1501'].findall('./fields/field')}
assert fields['MPN']=='NX1610SE' and fields['Manufacturer_Specification']=='STD-MUD-6'
assert ns['Y1501','1']==('HUB_XIN','1','passive') and ns['Y1501','2']==('HUB_XOUT','2','passive')
assert ns['U1502','A2']==('HUB_XIN','32KIN','input') and ns['U1502','A1']==('HUB_XOUT','32KOUT','output')
for net,want in [('HUB_XIN',{('U1502','A2'),('Y1501','1')}),('HUB_XOUT',{('U1502','A1'),('Y1501','2')})]:assert {k for k,v in ns.items() if v[0]==net}==want
a=parse((O/(name+'.kicad_pcb')).read_text());z=parse((S/(old+'.kicad_pcb')).read_text())
def refs(d):return {next(v[2] for v in children(f,'property') if v[1]=='Reference'):f for f in children(d,'footprint')}
af,zf=refs(a),refs(z);assert len(af)==354 and len(zf)==353 and set(af)==set(cs)
for ref,obj in zf.items():assert af[ref]==obj,ref
for kind in set(v[0] for v in z if isinstance(v,list))-{'footprint'}:assert children(a,kind)==children(z,kind),kind
assert (O/(name+'.kicad_dru')).read_bytes()==(S/(old+'.kicad_dru')).read_bytes()
b=p.LoadBoard(str(O/(name+'.kicad_pcb')));f=next(f for f in b.GetFootprints() if f.GetReference()=='Y1501');assert f.GetPosition()==p.VECTOR2I(p.FromMM(318),p.FromMM(145))
pads={q.GetNumber():q for q in f.Pads()};assert set(pads)=={'1','2'}
for num,x,net in [('1',-.55,'HUB_XIN'),('2',.55,'HUB_XOUT')]:
 q=pads[num];assert (q.GetPosition().x-f.GetPosition().x,q.GetPosition().y-f.GetPosition().y)==(p.FromMM(x),0)
 assert q.GetSize()==p.VECTOR2I(p.FromMM(.5),p.FromMM(1)) and q.GetNetname()==net
 assert q.IsOnLayer(p.F_Cu) and q.IsOnLayer(p.F_Mask) and q.IsOnLayer(p.F_Paste)
 assert q.GetSolderMaskExpansion(p.F_Mask)==p.FromMM(.025)
 assert q.GetSolderPasteMargin(p.F_Paste)==p.VECTOR2I(0,0)
for obj,ox,oy in [(af['Y1501'],318,145),(parse((O/'RehberVitalsCrystal.pretty/NDK_NX1610SE_1610_REVIEW.kicad_mod').read_text()),0,0)]:
 zones=children(obj,'zone');assert len(zones)==2
 for zone,width,track,pad in zip(zones,[1.7,.5],['allowed','not_allowed'],['allowed','not_allowed']):
  assert child(zone,'layer')[1]=='F.Cu';keep=child(zone,'keepout')
  for key,value in [('tracks',track),('vias','not_allowed'),('pads',pad),('copperpour','not_allowed')]:assert child(keep,key)[1]==value
  pts=[tuple(map(float,v[1:])) for v in children(child(child(zone,'polygon'),'pts'),'xy')]
  expected=[(ox-width/2,oy-.55),(ox+width/2,oy-.55),(ox+width/2,oy+.55),(ox-width/2,oy+.55)]
  assert len(pts)==4 and all(abs(x-u)<1e-6 and abs(y-v)<1e-6 for (x,y),(u,v) in zip(pts,expected)),pts
b.BuildConnectivity();b.GetConnectivity().RecalculateRatsnest();edges=b.GetConnectivity().GetUnconnectedCount(False)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for kind,args,suffix in [('erc',['sch','erc'],'.kicad_sch'),('drc',['pcb','drc','--schematic-parity'],'.kicad_pcb')]:
 r=subprocess.run([cli,*args,'--format','json','-o',str(O/(kind+'.json')),str(O/(name+suffix))],capture_output=True,text=True);(O/(kind+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
erc=json.loads((O/'erc.json').read_text());drc=json.loads((O/'drc.json').read_text());ev=[v for s in erc['sheets'] for v in s.get('violations',[])]
identity=lambda v:(v['type'],v['description'],tuple(sorted(x['uuid'] for x in v.get('items',[]))))
assert Counter(map(identity,drc['violations']))==Counter(map(identity,json.loads((S/'drc.json').read_text())['violations']))
report={'status':'ALL_SCHEMATIC_REFERENCES_HAVE_CANDIDATE_FOOTPRINTS_NOT_ROUTED','schematic_refs':354,'PCB_footprints':354,'missing_footprints':[],'old_full_footprint_ASTs_preserved':353,'all_old_pin_function_nets_preserved':True,'old_tracks_vias_zones_netids_edges_rules_preserved':True,'crystal_Cu_mm':[.5,1],'crystal_pad_centers_x_mm':[-.55,.55],'crystal_min_Cu_gap_mm':.6,'crystal_mask_web_mm':.55,'keepout_zones':2,'new_crystal_DRC_findings':0,'ERC':len(ev),'DRC':len(drc['violations']),'reported_unconnected_items':len(drc.get('unconnected_items',[])),'whole_graph_unrouted_edges':edges,'schematic_parity_findings':len(drc.get('schematic_parity',[])),'source_C0_guarantee_requires_delivery_confirmation':True,'physical_oscillator_startup_or_drive_measured':False,'complete_body_fit':False,'full_BOM_qualification':False,'firmware_changed':False,'goal_complete':False}
assert not ev and not report['schematic_parity_findings'] and report['DRC']==315
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n')
preview=O/'preview';preview.mkdir(exist_ok=True)
svg='''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="620" viewBox="-1.8 -1.1 3.6 2.2"><rect x="-1.8" y="-1.1" width="3.6" height="2.2" fill="#17202b"/><rect x="-.85" y="-.55" width="1.7" height="1.1" fill="#393a2e" stroke="#aaa" stroke-width=".01"/><rect x="-.25" y="-.55" width=".5" height="1.1" fill="#5b2633"/><rect x="-.8" y="-.5" width=".5" height="1" fill="#d8ad56"/><rect x=".3" y="-.5" width=".5" height="1" fill="#d8ad56"/><text x="-.55" y=".06" text-anchor="middle" font-family="sans-serif" font-size=".19">1</text><text x=".55" y=".06" text-anchor="middle" font-family="sans-serif" font-size=".19">2</text><text x="0" y="-.85" text-anchor="middle" fill="white" font-family="sans-serif" font-size=".13">NX1610SE / STD-MUD-6 | TOP VIEW</text><text x="0" y=".83" text-anchor="middle" fill="white" font-family="sans-serif" font-size=".10">Cu 0.5 x 1.0 mm | gap 0.6 mm | candidate</text></svg>'''
(preview/'crystal-land.svg').write_text(svg)
import cairosvg
cairosvg.svg2png(bytestring=svg.encode(),write_to=str(preview/'crystal-land.png'))
print(json.dumps(report))
