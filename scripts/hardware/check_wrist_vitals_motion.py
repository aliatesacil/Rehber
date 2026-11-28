import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols');os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-motion-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-motion-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-motion-data')
from kicad_sexpr import parse,children,child
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/motion-sensor';S=O.parent/'optical-parts';name='rehber-v21-health-motion';old='rehber-v20-health-optics'
def read(path):
 r=E.parse(path).getroot();return {c.get('ref'):c for c in r.findall('./components/comp')},{(n.get('ref'),n.get('pin')):(n.get('pinfunction'),net.get('name'))for net in r.findall('./nets/net')for n in net.findall('node')}
cs,ns=read(O/'netlist.xml');bc,bn=read(S/'netlist.xml');assert len(cs)==348 and len(bc)==344
for k,v in bn.items():assert ns[k]==v,k
for ref,c in bc.items():assert cs[ref].findtext('value')==c.findtext('value')and cs[ref].findtext('footprint')==c.findtext('footprint')
expected={'1':('SCL_SPC','HUB_SCL_1V8'),'2':('CS','PPG_1V8'),'3':('SDO_SA0','PPG_1V8'),'4':('SDA_SDI_SDO','HUB_SDA_1V8'),'6':('GND','GND'),'7':('RES','GND'),'8':('GND','GND'),'9':('VDD','PPG_1V8'),'10':('VDD_IO','PPG_1V8')}
for pin,v in expected.items():assert ns['U1561',pin]==v
for pin,fun in [('5','NC'),('11','INT2'),('12','INT1')]:assert ns['U1561',pin][0]==fun and ns['U1561',pin][1].startswith('unconnected-')
assert not cs['U1561'].findtext('footprint')
# Physical netlist topology of existing host-side translator, not firmware execution.
assert ns['U1503','D1'][1]==ns['U1561','4'][1]and ns['U1503','D2'][1]==ns['U1561','1'][1]
assert ns['U1503','A1'][1]=='PWR_SDA'and ns['U1503','A2'][1]=='PWR_SCL'
assert ns['U1503','C1'][1]=='PPG_1V8'and ns['U1503','B2'][1]=='MCU_3V3'
nd=parse((O/(name+'.kicad_pcb')).read_text());bd=parse((S/(old+'.kicad_pcb')).read_text())
def refs(doc):return {next(v[2]for v in children(f,'property')if v[1]=='Reference'):f for f in children(doc,'footprint')}
a,z=refs(nd),refs(bd);assert len(a)==346 and len(z)==343
for ref,f in z.items():assert a[ref]==f,ref
for kind in ['segment','via','zone','gr_line','gr_arc']:assert children(nd,kind)==children(bd,kind)
assert (O/(name+'.kicad_dru')).read_bytes()==(S/(old+'.kicad_dru')).read_bytes()
b=p.LoadBoard(str(O/(name+'.kicad_pcb')));fs={f.GetReference():f for f in b.GetFootprints()}
for i,(ref,sku)in enumerate([('C1561','C0603X5R1A104K030BC'),('C1562','C0603X5R1A104K030BC'),('C1563','GRM155R60J106ME47D')]):
 fields={v.get('name'):v.text for v in cs[ref].findall('./fields/field')};assert fields['MPN']==sku
 f=fs[ref];assert f.GetPosition().x==p.FromMM(294)and f.GetPosition().y==p.FromMM(145+4*i);pads={q.GetNumber():q for q in f.Pads()};assert set(pads)=={'1','2'}
 cx,sx,sy=(.48,.56,.62)if ref=='C1563'else(.275,.25,.30)
 for pin,x in [('1',-cx),('2',cx)]:
  q=pads[pin];delta=q.GetPosition()-f.GetPosition();assert(delta.x,delta.y)==(p.FromMM(x),0)and(q.GetSize().x,q.GetSize().y)==(p.FromMM(sx),p.FromMM(sy));assert q.GetNetname()==ns[ref,pin][1]
 assert ns[ref,'1'][1]=='PPG_1V8'and ns[ref,'2'][1]=='GND'
missing=sorted(set(cs)-set(fs));assert missing==['U1561','Y1501']
files=[Path(__file__),R/'scripts/hardware/build_wrist_vitals_motion.py',O/'netlist.xml',O/(name+'.kicad_pcb'),O/(name+'.kicad_dru'),*O.glob('*.kicad_sch')]
out=dict(status='PASS_PIN_LEVEL_HOST_MOTION_AND_THREE_CAP_FOOTPRINTS',schematic_refs=348,PCB_footprints=346,old343_full_footprint_ASTs_preserved=True,all_old_pin_function_nets_values_and_FPID_preserved=True,tracks_vias_zones_edges_rules_preserved=True,new_motion_pin_fixture_matched=True,I2C_7bit_address_from_SA0_tie='0x19',I2C_side='1.8V hostbus behind existingTCA9406,not hubSensorSPI',VDD_and_VDDIO_same_switched_1_8V=True,RES7_GND6_GND8_grounded=True,NC5_INT1_INT2_unconnected=True,new_MCU_GPIOs=0,existing_translator_SDA_SCL_rail_topology_checked=True,added_caps=['C1561','C1562','C1563'],new_cap_numbered_lands=6,missing_footprints=missing,U1561_physical_pin_geometry_not_qualified=True,off_state_backfeed_ramp_busload_and_address_collision_audit_unqualified=True,FIFO_driver_hostfeed_and_health_protocol_unimplemented=True,physical_test=False,complete_bodyfit_mass_runtime_and_measurement=False,goal_complete=False,sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files});(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS348refs/346PCB;host1V8motionpinmap/translator topology;343oldfootprints preserved;missingU1561+Y1501.')
