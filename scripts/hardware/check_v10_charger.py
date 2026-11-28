#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check partial charger copper/return topology; never certify current or charging."""
from pathlib import Path
import json, math, heapq
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/electrical'
b=p.LoadBoard(str(out/'rehber-v10-electrical.kicad_pcb'));b.BuildConnectivity()
fps={f.GetReference():f for f in b.GetFootprints()}
parts={a['ref']:a for a in json.loads((out/'design.json').read_text())}
xy=lambda v:(round(p.ToMM(v.x),5),round(p.ToMM(v.y),5))
pad=lambda ref,n:next(a for a in fps[ref].Pads() if a.GetNumber()==str(n))
# Follow actual copper through layer changes; resistor bodies do not join nets.
def copper_pads(start):
    todo=[start];seen=set();result=set();c=b.GetConnectivity()
    while todo:
        item=todo.pop();uid=item.m_Uuid.AsString()
        if uid in seen:continue
        seen.add(uid)
        assert item.GetNetCode()==start.GetNetCode()
        if isinstance(item,p.PAD):result.add((item.GetParentFootprint().GetReference(),item.GetNumber()))
        todo.extend(c.GetConnectedPads(item));todo.extend(c.GetConnectedTracks(item))
    return result
control_groups=[{('U201','51'),('R6','1'),('R206','1')},
                {('Q1','1'),('R6','2'),('R7','1')},
                {('Q1','3'),('R5','1')},
                {('U1','14'),('R4','2'),('R5','2')}]
for group in control_groups:
    ref,pin=sorted(group)[0];assert copper_pads(pad(ref,pin))==group
assert not (copper_pads(pad('R5',1)) & copper_pads(pad('R5',2)))
for ref,pins in {'Q1':{'1':'CHG_GATE','2':'GND','3':'CHG_ARM_DRAIN'},
                 'R6':{'1':'CHARGE_ALLOW','2':'CHG_GATE'},
                 'R7':{'1':'CHG_GATE','2':'GND'},
                 'R206':{'1':'CHARGE_ALLOW','2':'GND'}}.items():assert parts[ref]['pins']==pins
assert 'Nexperia 2N7002' in parts['Q1']['note']
assert 'ERJ2RKF1000X' in parts['R6']['note']
assert all('ERJ2RKF1003X' in parts[ref]['note'] for ref in ('R7','R206'))
control_nets=('CHARGE_ALLOW','CHG_GATE','CHG_ARM_DRAIN','CHG_CE_N')
control_copper={net:{'track_length_mm':round(sum(p.ToMM(t.GetLength()) for t in b.GetTracks() if not isinstance(t,p.PCB_VIA) and t.GetNetname()==net),3),
                    'vias':sum(isinstance(t,p.PCB_VIA) and t.GetNetname()==net for t in b.GetTracks())} for net in control_nets}
assert control_copper['CHARGE_ALLOW']['vias']==3 and control_copper['CHG_CE_N']['vias']==3
assert all(t.GetLayer() in ((p.B_Cu,p.In1_Cu,p.In3_Cu) if t.GetNetname()=='CHARGE_ALLOW' else (p.B_Cu,p.In2_Cu)) for t in b.GetTracks() if not isinstance(t,p.PCB_VIA) and t.GetNetname() in control_nets)
# C1 is a floating bootstrap capacitor, not a supply bypass to GND.
assert {a.GetNetname() for a in fps['C1'].Pads()}=={'CHG_BTST','CHG_SW'}
assert fps['C1'].GetLayer()==p.F_Cu and fps['U1'].GetLayer()==p.B_Cu
assert parts['R5']['dnp'] and fps['R5'].GetAttributes() & p.FP_DNP
assert parts['R4']['pins']=={'1':'SYS','2':'CHG_CE_N'}
assert parts['R1']['value'].startswith('3.01k')
assert parts['R1']['pins']=={'1':'CHG_ILIM','2':'GND'}
# Direct B.Cu PMID return must exist in addition to the internal GND plane.
z=next(z for z in b.Zones() if z.GetZoneName()=='CHARGER_LOCAL_GND_DRAFT')
poly=z.GetFilledPolysList(p.B_Cu)
assert any(poly.Contains(pad('U1',15).GetPosition(),i) and poly.Contains(pad('C4',2).GetPosition(),i) for i in range(poly.OutlineCount()))
def length(a,c,net):
    graph={}
    for t in b.GetTracks():
        if isinstance(t,p.PCB_VIA) or t.GetLayer()!=p.B_Cu or t.GetNetname()!=net:continue
        u,v=xy(t.GetStart()),xy(t.GetEnd());d=math.dist(u,v)
        graph.setdefault(u,[]).append((v,d));graph.setdefault(v,[]).append((u,d))
    queue=[(0,xy(a.GetPosition()))];seen=set();end=xy(c.GetPosition())
    while queue:
        d,u=heapq.heappop(queue)
        if u==end:return round(d,3)
        if u in seen:continue
        seen.add(u)
        for v,n in graph.get(u,[]):heapq.heappush(queue,(d+n,v))
    raise AssertionError(('B.Cu copper path absent',net))
lengths={name:length(pad('U1',pin),pad(ref,n),net) for name,pin,ref,n,net in [
 ('PMID_to_C4',17,'C4',1,'CHG_PMID'),('REGN_to_C2',2,'C2',1,'CHG_REGN'),
 ('VBUS_to_C3',18,'C3',1,'CHARGE_5V'),('BAT_to_C7',8,'C7',1,'BAT_PACK'),
 ('explicit_GND_return_to_C4',15,'C4',2,'GND'),('PMID_to_C25',17,'C25',1,'CHG_PMID'),('GND_to_C25',15,'C25',2,'GND')]}
# Check the new local bias divider independently of the unfinished pack lead.
assert parts['R2']['pins']=={'1':'TS_BIAS','2':'BAT_NTC'}
assert parts['R3']['pins']=={'1':'BAT_NTC','2':'GND'}
assert 'ERJ2RKF5231X' in parts['R2']['note'] and 'ERJ2RKF3012X' in parts['R3']['note']
# U1 TS has duplicate physical pads; the route starts on its first pad.
ts=next(a for a in fps['U1'].Pads() if a.GetNumber()=='5' and xy(a.GetPosition())==(122.85,133.4875))
lengths['TS_bias_to_R2']=length(ts,pad('R2',1),'TS_BIAS')
lengths['NTC_to_R2']=length(pad('U1',6),pad('R2',2),'BAT_NTC')
lengths['R2_to_R3']=length(pad('R2',2),pad('R3',1),'BAT_NTC')
ntc_via=next(v for v in b.GetTracks() if isinstance(v,p.PCB_VIA) and v.GetNetname()=='GND' and xy(v.GetPosition())==(128.0,132.95))
lengths['R3_ground_to_via']=length(pad('R3',2),ntc_via,'GND')
assert lengths['TS_bias_to_R2']<2.1 and lengths['NTC_to_R2']<3.0
assert lengths['R2_to_R3']<1 and lengths['R3_ground_to_via']<.8
assert z.HitTestFilledArea(p.B_Cu,ntc_via.GetPosition())
plane=next(z for z in b.Zones() if z.GetZoneName()=='L5_GND_REFERENCE_DRAFT')
assert plane.HitTestFilledArea(p.In4_Cu,ntc_via.GetPosition())
sw=[v for v in b.GetTracks() if isinstance(v,p.PCB_VIA) and v.GetNetname()=='CHG_SW']
assert len(sw)==4
small=[v for v in b.GetTracks() if isinstance(v,p.PCB_VIA) and abs(p.ToMM(v.GetDrillValue())-.2)<1e-6]
assert len(small)==4 and {v.GetNetname() for v in small}=={'CHG_SW','GND'}
assert all(abs(p.ToMM(v.GetWidth(p.F_Cu))-.4)<1e-6 for v in small)
assert all(v.TopLayer()==p.F_Cu and v.BottomLayer()==p.B_Cu for v in small)
assert lengths['PMID_to_C25']<1.5 and lengths['GND_to_C25']<1.7
assert parts['C25']['value']=='100nF 50V X7R'
assert parts['C25']['pins']=={'1':'CHG_PMID','2':'GND'}
assert 'C1005X7R1H104K050BB' in parts['C25']['note']
assert all(t.GetLayer() in (p.B_Cu,p.F_Cu,p.In3_Cu) for t in b.GetTracks() if not isinstance(t,p.PCB_VIA) and t.GetNetname()=='CHG_SW')
# I2C SCL now uses In3.Cu; separation from SW is checked in check_v10_i2c_layout.py.
for revision in ('v10','v11'):
    d=json.loads((root/f'mechanical/{revision}/interface.json').read_text());items={a['ref']:a for a in d['items']}
    for ref,key in [('U1','CHARGER'),('L1','L1'),('C1','BOOTCAP'),('C25','PMIDCAP'),('R2','NTC_R2'),('R3','NTC_R3'),('Q1','CHG_Q1'),('R5','CHG_R5'),('R6','CHG_R6'),('R7','CHG_R7'),('R206','CHG_R206')]:
        a=items[key];assert math.dist((a['origin'][0]+a['size'][0]/2+100,a['origin'][1]+a['size'][1]/2+100),xy(fps[ref].GetPosition()))<.001
    for key in ('NTC_R2','NTC_R3'):
        a=items[key];assert a['size']==[1.05,.55,.6] and abs(a['origin'][2]+a['size'][2]-2.6)<.001
    for key in ('CHARGER','L1'):
        a=items[key];assert a['origin'][2]>=1.2 and abs(a['origin'][2]+a['size'][2]-2.6)<.001
    assert 'CHG' not in items  # replaced the coarse reservation with five actual candidates
    assert items['CHG_Q1']['size']==[2.5,3.0,1.3]
# Courtyard stays within this rectangular lower arm (not a full height proof).
for ref in ('U1','L1','C1','C2','C3','C4','C5','C6','C7','C25','R1','R2','R3','R4','Q1','R5','R6','R7','R206'):
    f=fps[ref];layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
    for shape in f.GraphicalItems():
        if shape.GetLayer()!=layer:continue
        for v in (shape.GetStart(),shape.GetEnd()):
            x,y=xy(v);assert 104<=x<=132 and 131<=y<=139,(ref,x,y)
assert not json.loads((out/'reports/drc.json').read_text())['violations']
r=dict(passed=True,scope='partial charger connectivity and CAD anchors only',local_B_Cu_route_lengths_mm=lengths,
 SYS_connected_to_MCU_buck=True,BAT_connector_connected=False,charge_input_connected=False,NTC_network_connected=False,NTC_local_divider_connected=True,pack_NTC_connected=False,I2C_connected=False,I2C_to_expander_connected=True,I2C_to_MCU_connected=True,
 small_through_vias=4,small_via_diameter_mm=.4,small_via_drill_mm=.2,small_vias_supplier_approved=False,PMID_near_pin_bypass_present=True,
 SW_vias=4,SW_inner_layer='In3.Cu',SYS_inner_branch_width_mm=.8,PMID_same_surface_GND_polygon=True,
 charge_arm_R5_DNP=True,charging_profile_qualified=False,current_or_thermal_rating_established=False,
 CHG_remaining_area_mm2=None,charge_control_copper_connected=True,charge_control_copper=control_copper,R5_copper_sides_separate=True,charge_enabled=False,height_allocations_mm={'U1_package_max':.8,'U1_with_solder':1,'L1_package_max':1.2,'L1_with_solder':1.4},
 full_fit_proven=False,fabrication_ready=False,
 limitations=['Narrow0.2mm IC power breakouts and GND link have no current/temperature rating',
 'Same-plane return exists but loop area/impedance and transient behavior unqualified',
 'C25 TDK100nF/50V/X7R nominal candidate added; DC-bias, loop impedance, ESR/ESL and mounting not qualified',
 'Four0.4/0.2mm plated through-vias underU1 require supplier drill,annular ring and resin fill/cap approval',
 'Local NTC divider connected; pack NTC,interrupts,camera/converter I2C branches,battery connector and5V input remain incomplete',
 'R2/R3 use published maximum body envelopes plus assumed solder height; generic KiCad land and assembly tolerance not qualified',
 'Charge control copper routed via R5 pads; R5 DNP keeps drain and CE electrically separated; GPIO drive/CE thresholds/leakage not qualified',
 'R5 remains DNP;270mAh pack charge profile and external ILIM operating constraints unqualified',
 'L1 has zero spare shell gap beyond allocated solder height; capacitors lack qualified maximum-height SKUs'])
(out/'reports/charger-layout.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
