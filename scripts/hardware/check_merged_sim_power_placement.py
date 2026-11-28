import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Original15-part/two-port contract, placement contracts and intentionally unrouted witness."""
from pathlib import Path
import os,json,math,hashlib,collections,ast,subprocess,xml.etree.ElementTree as E
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/merged-native-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-placement';D=O/'card';assert not(O/'review-manifest.json').exists();name='rehber-merged-sim-power-placement';target=D/'unrouted.kicad_pcb';sources=[R/'hardware/v10/research/vertical-esim/card/rehber-vertical-esim.kicad_pcb',R/'hardware/v10/research/power-blade-prototype/card/rehber-power-blade.kicad_pcb'];sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(D/'netlist.xml'),str(D/(name+'.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(D/'erc.json'),str(D/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','-o',str(O/'placement-native-drc.json'),str(target)])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=120);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(label,q.stdout,q.stderr)
boards=[p.LoadBoard(str(f))for f in sources];old={f.GetReference():f for b in boards for f in b.GetFootprints()};b=p.LoadBoard(str(target));new={f.GetReference():f for f in b.GetFootprints()};assert old.keys()==new.keys()and len(new)==17
padcontract=lambda f:{q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType(),q.GetShape(),q.GetSize().x,q.GetSize().y)for q in f.Pads()}
for ref,f in old.items():
 g=new[ref];assert f.m_Uuid.AsString()==g.m_Uuid.AsString();assert f.GetValue()==g.GetValue();assert f.GetFPID().GetUniStringLibId()==g.GetFPID().GetUniStringLibId();assert{q.GetName():q.GetText()for q in f.GetFields()}=={q.GetName():q.GetText()for q in g.GetFields()};assert padcontract(f)==padcontract(g),ref
 assert g.GetLayer()==(p.B_Cu if ref in ['J2002','J2102']else p.F_Cu)
assert len({q.m_Uuid.AsString()for f in b.GetFootprints()for q in f.Pads()})==62
un=p.LoadBoard(str(D/'unrouted.kicad_pcb'));u={f.GetReference():f for f in un.GetFootprints()}
for ref,f in new.items():
 assert f.GetPosition()==u[ref].GetPosition()and f.GetOrientationDegrees()==u[ref].GetOrientationDegrees()and f.GetLayer()==u[ref].GetLayer()
assert b.GetCopperLayerCount()==4 and abs(p.ToMM(b.GetDesignSettings().GetBoardThickness())-.4)<1e-8
A=json.loads(sources[1].with_suffix('.kicad_pro').read_text());B=json.loads((D/(name+'.kicad_pro')).read_text());A.get('meta',{}).pop('filename',None);B.get('meta',{}).pop('filename',None);assert A==B
selected=set(new);oldnodes={};oldcomponents={}
for f in sources:
 root=E.parse(f.parent/'netlist.xml').getroot()
 oldnodes.update({(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in root.findall('./nets/net')for q in n.findall('node')if q.get('ref')in selected});oldcomponents.update({q.get('ref'):q for q in root.findall('./components/comp')if q.get('ref')in selected})
root=E.parse(D/'netlist.xml').getroot();nn={(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in root.findall('./nets/net')for q in n.findall('node')if q.get('ref')in selected};assert oldnodes==nn
for q in root.findall('./components/comp'):
 ref=q.get('ref')
 if ref not in selected:continue
 for tag in ['value','footprint','datasheet']:assert(q.findtext(tag)or'')==(oldcomponents[ref].findtext(tag)or'')
 fields=lambda v:{e.get('name'):e.text or''for e in v.findall('./fields/field')};assert fields(q)==fields(oldcomponents[ref])

drc=json.loads((O/'placement-native-drc.json').read_text());erc=json.loads((D/'erc.json').read_text());ev=erc.get('violations',[])or[v for sh in erc.get('sheets',[])for v in sh.get('violations',[])];assert not ev and not drc['violations'];assert len(b.GetTracks())==0 and len(drc['unconnected_items'])>0
m=json.loads((O/'mechanical-check.json').read_text());assert m['all5_fixed_queries_empty'];assert all(sha(R/f)==h for f,h in m['source_sha256'].items())
report={'status':'PASS_PLACEMENT_CONTRACTS_ONLY_ROUTING_INCOMPLETE','native_refs':17,'original_component_refs':15,'original_component_pad_UUIDs_and_contracts':42,'matched_port_pad_UUIDs_and_contracts':20,'native_ERC':0,'placement_native_DRC':0,'placement_native_unconnected_groups':len(drc['unconnected_items']),'all17_schematic_pin_contracts_values_fields_FPIDs_preserved':True,'all5_nominal_fixed_reservation_queries_empty':True,'routing_complete':False,'host_migrated':False,'new_B_side_static_flex_designed':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),target,D/(name+'.kicad_pro'),D/'netlist.xml',D/'erc.json',O/'placement-native-drc.json',O/'mechanical-check.json',*sources]}}
(O/'placement-native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
