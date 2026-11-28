import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,xml.etree.ElementTree as E,itertools,hashlib
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols');os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-sensor-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-sensor-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-sensor-data')
import pcbnew as p
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/sensor-footprints';S=O.parent/'power-footprints';name='rehber-v16-health-sensors';old='rehber-v15-health-power'
def netlist(path):
 r=E.parse(path).getroot();return {c.get('ref'):c for c in r.findall('./components/comp')},{(n.get('ref'),n.get('pin')):(n.get('pinfunction'),net.get('name'))for net in r.findall('./nets/net')for n in net.findall('node')}
cs,ns=netlist(O/'netlist.xml');bc,bn=netlist(S/'netlist.xml');assert len(cs)==len(bc)==341
for key,v in bn.items():
 if key[0]!='U1502':assert ns[key]==v,key
for ref,c in bc.items():
 if ref not in ['U1501','U1502']:assert cs[ref].findtext('value')==c.findtext('value')
assert cs['U1501'].findtext('value')=='MAX86141ENP+' and cs['U1502'].findtext('value')=='MAX32664GWEC+'
# Independent fixture transcribed from ADI Rev4 p14-15 WLP SPI table.
expected={'A1':('32KOUT','HUB_XOUT'),'A2':('32KIN','HUB_XIN'),'A3':('VDD','PPG_1V8'),'A4':('VCORE','HUB_VCORE_BYPASS'),'B1':('RSTN','HUB_RSTN_FILTERED'),'B2':('VSS','GND'),'B3':('ACCEL_INT','HUB_ACCEL_INT_1V8'),'B4':('PPG_INT','AFE_INT_N'),'C1':('ACCEL_CS','HUB_ACCEL_CS_1V8'),'C2':('MFIO','HUB_MFIO_1V8'),'C3':('SENSOR_SCK','AFE_SPI_SCLK'),'C4':('PPG_CS','AFE_SPI_CS_N'),'D1':('SLAVE_SCL','HUB_SCL_1V8'),'D2':('SLAVE_SDA','HUB_SDA_1V8'),'D3':('SENSOR_MISO','AFE_SPI_MISO'),'D4':('SENSOR_MOSI','AFE_SPI_MOSI')}
assert {pin:v for(ref,pin),v in ns.items()if ref=='U1502'}==expected
assert set(expected.values())=={v for(k,v)in bn.items()if k[0]=='U1502'and k[1]not in ['3','4','5','15','16','17','EP']}
# Full serialized prior footprint ASTs must remain identical, including custom lands and paths.
newdoc=parse((O/(name+'.kicad_pcb')).read_text());olddoc=parse((S/(old+'.kicad_pcb')).read_text())
def refs(doc):return {next(x[2]for x in children(f,'property')if x[1]=='Reference'):f for f in children(doc,'footprint')}
a,z=refs(newdoc),refs(olddoc);assert len(a)==317 and len(z)==315
for ref,f in z.items():assert a[ref]==f,ref
for kind in ['segment','via','zone','gr_line','gr_arc']:assert children(newdoc,kind)==children(olddoc,kind),kind
board=p.LoadBoard(str(O/(name+'.kicad_pcb')));fs={f.GetReference():f for f in board.GetFootprints()};clearances={}
for ref,cols,pitch,diam,bodymax in [('U1501',5,.4,.25,[2.073,1.873]),('U1502',4,.35,.2,[1.597,1.579])]:
 f=fs[ref];pads={q.GetNumber():q for q in f.Pads()};assert len(pads)==cols*4;assert f.GetPosition().x==p.FromMM(262)
 for ri,row in enumerate('ABCD'):
  for ci in range(cols):
   q=pads[row+str(ci+1)];delta=q.GetPosition()-f.GetPosition();assert(delta.x,delta.y)==(p.FromMM(round((ci-(cols-1)/2)*pitch,6)),p.FromMM(round((ri-1.5)*pitch,6)))
   assert q.GetShape()==p.PAD_SHAPE_CIRCLE and q.GetSize().x==q.GetSize().y==p.FromMM(diam)
   assert set(q.GetLayerSet().Seq())=={p.F_Cu,p.F_Mask,p.F_Paste};assert q.GetLocalSolderMaskMargin()==p.FromMM(.05);assert q.GetNetname().replace('{slash}','/')==ns[ref,q.GetNumber()][1]
 clearances[ref]=min(((x.GetPosition()-y.GetPosition()).EuclideanNorm()/1e6-diam)for x,y in itertools.combinations(pads.values(),2));assert clearances[ref]>=.149999
 assert all(q.GetNetCode()==0 for q in f.Pads()if not q.GetNumber())
assert ns['U1501','D4'][1]=='PD2_K' # MAX86141 second photodiode, not MAX86140 NC.
assert ns['C1512','1']==bn['C1512','1'] and ns['C1512','2']==bn['C1512','2']
assert (O/(name+'.kicad_dru')).read_text().startswith((S/(old+'.kicad_dru')).read_text())
missing=sorted(set(cs)-set(fs));assert len(missing)==24
out=dict(status='PASS_NATIVE_SENSOR_PCB_MAPPING_PRESERVATION',schematic_references=341,PCB_footprints=317,all_prior_315_complete_footprint_ASTs_preserved=True,tracks_vias_zones_and_edges_preserved=True,all_nonhub_pin_function_nets_preserved=True,hub16_function_net_fixture_matched=True,AFE_second_PD_preserved=True,new_numbered_lands=36,Cu_clearance_mm=clearances,old_rules_prefix_preserved=True,new_intrapackage_pad_clearance_mm=.15,new_components_staged_x_mm=262,missing_footprints=missing,hub_height_max_mm=.69,AFE_height_max_mm=.5,upper_component_allocation_mm=.49,upper_fit_qualified=False,mask_radial_margin_project_choice_mm=.05,paste_1_to_1_project_choice_needs_stencil_qualification=True,hardware_and_physical_measurements=False,body_fit_mass_runtime_qualified=False,goal_complete=False)
files=[Path(__file__),R/'scripts/hardware/build_wrist_vitals_sensor_pcb.py',O/'netlist.xml',O/(name+'.kicad_pcb'),O/(name+'.kicad_dru'),*O.glob('*.kicad_sch'),*list((O/'RehberVitalsSensors.pretty').glob('*.kicad_mod'))];out['sha256']={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files};(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS317 PCB,341refs;315 prior footprints fully preserved;hub16pin/net fixture;36newlands;24missing.')
