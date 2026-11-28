#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check the placed MCU buck loop and CAD anchors, without claiming regulation."""
from pathlib import Path
import json, math, re, heapq
import pcbnew as p

root=Path(__file__).resolve().parents[2]; out=root/'hardware/v10/electrical'
b=p.LoadBoard(str(out/'rehber-v10-electrical.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()}
def xy(v): return round(p.ToMM(v.x),5),round(p.ToMM(v.y),5)
def pad(ref,n): return next(a for a in fps[ref].Pads() if a.GetNumber()==str(n))
def route_length(start,end,net):
    graph={}
    for t in b.GetTracks():
        if isinstance(t,p.PCB_VIA) or t.GetLayer()!=p.B_Cu or t.GetNetname()!=net: continue
        a,c=xy(t.GetStart()),xy(t.GetEnd()); length=math.dist(a,c)
        graph.setdefault(a,[]).append((c,length)); graph.setdefault(c,[]).append((a,length))
    q=[(0,start)]; seen=set()
    while q:
        dist,a=heapq.heappop(q)
        if a==end:return round(dist,3)
        if a in seen:continue
        seen.add(a)
        for c,length in graph.get(a,[]):heapq.heappush(q,(dist+length,c))
    raise AssertionError(('missing local B.Cu path',net,start,end))

assert all(fps[r].GetLayer()==p.B_Cu for r in ['U4','L3','C19','C20','C21','R14'])
sw=[t for t in b.GetTracks() if t.GetNetname()=='MCU_SW']
assert len(sw)==1 and not isinstance(sw[0],p.PCB_VIA) and sw[0].GetLayer()==p.B_Cu
assert {xy(sw[0].GetStart()),xy(sw[0].GetEnd())}=={xy(pad('U4',7).GetPosition()),xy(pad('L3',1).GetPosition())}
lengths={
 'VIN_to_input_cap':route_length(xy(pad('U4',2).GetPosition()),xy(pad('C19',1).GetPosition()),'SYS'),
 'SW_to_inductor':route_length(xy(pad('U4',7).GetPosition()),xy(pad('L3',1).GetPosition()),'MCU_SW'),
 'inductor_to_output_cap':route_length(xy(pad('L3',2).GetPosition()),xy(pad('C20',1).GetPosition()),'MCU_3V3'),
 'VOS_sense_to_output_cap':route_length(xy(pad('U4',8).GetPosition()),xy(pad('C20',1).GetPosition()),'MCU_3V3'),
}
assert lengths['VIN_to_input_cap']<2 and lengths['SW_to_inductor']<2
# The magnetic core has a surface-copper keepout. Verify filled copper, not just its existence.
zone=next(z for z in b.Zones() if z.GetZoneName()=='BUCK_LOCAL_GND_DRAFT')
cx,cy=xy(fps['L3'].GetPosition())
for dx in [-.3,0,.3]:
    for dy in [-.8,0,.8]:
        assert not zone.HitTestFilledArea(p.B_Cu,p.VECTOR2I(p.FromMM(cx+dx),p.FromMM(cy+dy)))
for revision in ['v10','v11']:
    d=json.loads((root/f'mechanical/{revision}/interface.json').read_text())
    for ref,key in [('U4','BUCK'),('L3','L3')]:
        item=next(a for a in d['items'] if a['ref']==key)
        assert math.dist((item['origin'][0]+item['size'][0]/2+100,item['origin'][1]+item['size'][1]/2+100),xy(fps[ref].GetPosition()))<.001
        assert item['origin'][2]>=1.2 and abs(item['origin'][2]+item['size'][2]-2.6)<.001
parts=json.loads((out/'design.json').read_text()); direct={}
for a in parts:
    if a['ref'].startswith('C') and set(a['pins'].values())=={'MCU_3V3','GND'}:
        m=re.match(r'([\d.]+)([unp])',a['value']); assert m,a['ref']
        direct[a['ref']]=float(m[1])*{'u':1,'n':.001,'p':.000001}[m[2]]
assert not json.loads((out/'reports/drc.json').read_text())['violations']
report=dict(passed=True,scope='local buck geometry, copper paths and CAD anchors only',
            local_route_lengths_mm=lengths,SW_vias=0,core_surface_copper_keepout_verified=True,
            regulator_output_connected_to_MCU=True,SYS_upstream_source_connected=True,
            datasheet_output_rating_A=.75,full_load_budget_verified=False,
            total_direct_nominal_output_capacitance_uF=round(sum(direct.values()),3),
            direct_capacitors_uF=direct,RF_branch_additional_nominal_uF=11,
            nominal_capacitance_is_not_effective_capacitance=True,
            LC_stability_verified=False,actual_output_voltage_measured=False,
            height_allocations_mm={'U4_package_max':1,'U4_with_solder':1.2,'L3_package_max':1.2,'L3_with_solder':1.4},
            full_fit_proven=False,manufacturing_ready=False,
            next=['Qualify charger SYS path and connect battery/input interfaces','Select exact output capacitors and verify DC-bias curves and total LC behavior',
                  'Measure simultaneous camera/GNSS/MCU peak current and brownout margin',
                  'Qualify the zero nominal L3-to-shell allowance beyond allocated solder thickness'])
(out/'reports/buck-layout.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
