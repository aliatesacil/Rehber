#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify filled copper, not merely GND labels or proposed zone outlines."""
from pathlib import Path
import json, math
import pcbnew as p

root = Path(__file__).resolve().parents[2]
out = root / 'hardware/v10/electrical'
b = p.LoadBoard(str(out / 'rehber-v10-electrical.kicad_pcb'))
b.BuildConnectivity()
fps = {f.GetReference(): f for f in b.GetFootprints()}
zones = {z.GetZoneName(): z for z in b.Zones()}
assert set(zones) == {'MCU_LOCAL_GND_DRAFT', 'L5_GND_REFERENCE_DRAFT','SUPERVISOR_LOCAL_GND_DRAFT','BUCK_LOCAL_GND_DRAFT','CHARGER_LOCAL_GND_DRAFT','IOX_LOCAL_GND_DRAFT','CONVERTER_LOCAL_GND_DRAFT','LOAD_SWITCH_GND_DRAFT','MODEM_LOCAL_GND_DRAFT','ADC_LOCAL_GND_DRAFT'}
local, plane = zones['MCU_LOCAL_GND_DRAFT'], zones['L5_GND_REFERENCE_DRAFT']
sup=zones['SUPERVISOR_LOCAL_GND_DRAFT']
buck=zones['BUCK_LOCAL_GND_DRAFT']
charger=zones['CHARGER_LOCAL_GND_DRAFT']
iox=zones['IOX_LOCAL_GND_DRAFT']
converter=zones['CONVERTER_LOCAL_GND_DRAFT']
load=zones['LOAD_SWITCH_GND_DRAFT']
modem=zones['MODEM_LOCAL_GND_DRAFT']
adc=zones['ADC_LOCAL_GND_DRAFT']
for z, layer in [(local, p.B_Cu), (plane, p.In4_Cu),(sup,p.F_Cu),(buck,p.B_Cu),(charger,p.B_Cu),(iox,p.B_Cu),(converter,p.B_Cu),(load,p.B_Cu),(modem,p.F_Cu),(adc,p.F_Cu)]:
    assert z.GetLayer() == layer and z.GetNetname() == 'GND' and z.IsFilled()
    assert z.GetFilledPolysList(layer).OutlineCount() == (4 if z in (local,converter,charger) else 2 if z in (iox,load,adc) else 1)
    assert z.GetPadConnection() == p.ZONE_CONNECTION_FULL
vias = [t for t in b.GetTracks() if isinstance(t, p.PCB_VIA) and t.GetNetname()=='GND']
other_vias=[t for t in b.GetTracks() if isinstance(t,p.PCB_VIA) and t.GetNetname()!='GND']
assert len(vias) == 68 and len(other_vias)==69
for v in vias:
    assert v.GetNetname() == 'GND', 'KiCad reassigned a via to a touching foreign pad'
    small=(round(p.ToMM(v.GetPosition().x),3),round(p.ToMM(v.GetPosition().y),3)) in {(121.525,134.1),(122.1,134.1)}
    assert abs(p.ToMM(v.GetDrillValue()) - (.2 if small else .3)) < 1e-6
    assert abs(p.ToMM(v.GetWidth(p.F_Cu)) - (.4 if small else .5)) < 1e-6
    assert v.TopLayer() == p.F_Cu and v.BottomLayer() == p.B_Cu
    assert local.HitTestFilledArea(p.B_Cu, v.GetPosition()) or sup.HitTestFilledArea(p.F_Cu,v.GetPosition()) or buck.HitTestFilledArea(p.B_Cu,v.GetPosition()) or charger.HitTestFilledArea(p.B_Cu,v.GetPosition()) or iox.HitTestFilledArea(p.B_Cu,v.GetPosition()) or converter.HitTestFilledArea(p.B_Cu,v.GetPosition()) or load.HitTestFilledArea(p.B_Cu,v.GetPosition()) or modem.HitTestFilledArea(p.F_Cu,v.GetPosition()) or adc.HitTestFilledArea(p.F_Cu,v.GetPosition())
    assert plane.HitTestFilledArea(p.In4_Cu, v.GetPosition())

ep = next(a for a in fps['U201'].Pads() if a.GetNumber() == '57')
cx, cy = p.ToMM(ep.GetPosition().x), p.ToMM(ep.GetPosition().y)
thermal = [v for v in vias if abs(p.ToMM(v.GetPosition().x)-cx)+.25 < 2.85
           and abs(p.ToMM(v.GetPosition().y)-cy)+.25 < 2.85]
assert len(thermal) == 9
checks = []
# Same-net fills overlap at the IOX/buck boundary. Check the Boolean union of
# actual filled copper per surface, retaining holes, rather than zone ownership.
merged_ground={}
for layer in (p.B_Cu,p.F_Cu):
    copper=p.SHAPE_POLY_SET()
    for z in (local,sup,buck,charger,iox,converter,load,modem,adc):
        if z.GetLayer()==layer:copper.BooleanAdd(z.GetFilledPolysList(layer))
    copper.Simplify()
    for i in range(copper.OutlineCount()):
        assert any(copper.Contains(v.GetPosition(),i) for v in vias), 'ground island without a plane via'
    merged_ground[b.GetLayerName(layer)]=copper.OutlineCount()
for ref in ['R20','C23','C601','C602','C603','U601','C15','C16','C17','C18','U3','C13','C14','R12','C9','C10','C11','R10','U2','C8','C12','R111','U101','C101','C102','U1','C2','C3','C4','C5','C6','C7','C25','R1','R3','Q1','R7','R206','U201', 'Y201','U202','U4','C19','C20','C21','R14'] + [f'C{i}' for i in list(range(201,214))]:
    for pad in fps[ref].Pads():
        if pad.GetNetname() != 'GND':
            continue
        xy = pad.GetPosition()
        if ref in ('R20','C23'):
            assert adc.HitTestFilledArea(p.F_Cu,xy),(ref,pad.GetNumber())
        elif ref == 'U601':
            assert modem.HitTestFilledArea(p.F_Cu,xy),(ref,pad.GetNumber())
        elif ref in ('R111','C9','C10','C11'):
            # These pads use explicit traces to plane vias, rather than a local surface fill.
            conn=b.GetConnectivity();todo=[pad];seen=set();anchored=False
            while todo:
                a=todo.pop();uid=a.m_Uuid.AsString()
                if uid in seen:continue
                seen.add(uid);assert a.GetNetname()=='GND'
                if any(v.m_Uuid.AsString()==uid and plane.HitTestFilledArea(p.In4_Cu,v.GetPosition()) for v in vias):anchored=True
                todo.extend(conn.GetConnectedTracks(a))
            assert anchored,(ref,'has no copper path to a grounded via')
        elif ref in ('U3','C13','C14','R12'):
            assert load.HitTestFilledArea(p.B_Cu,xy),(ref,pad.GetNumber())
        elif ref in ('U101','C101','C102'):
            assert iox.HitTestFilledArea(p.B_Cu,xy),(ref,pad.GetNumber())
        elif ref in ('U1','C2','C3','C4','C5','C6','C7','C25','R1','R3','Q1','R7','R206'):
            assert charger.HitTestFilledArea(p.B_Cu,xy),(ref,pad.GetNumber())
        else:
            assert (sup.HitTestFilledArea(p.F_Cu,xy) if ref in ('U202','C210') else (buck.HitTestFilledArea(p.B_Cu,xy) if ref in ('U4','C19','C20','C21','R14') else local.HitTestFilledArea(p.B_Cu,xy))), (ref,pad.GetNumber())
        distance = min(math.hypot(p.ToMM(xy.x-v.GetPosition().x),
                                 p.ToMM(xy.y-v.GetPosition().y)) for v in vias)
        checks.append(dict(ref=ref, pin=pad.GetNumber(), nearest_via_center_mm=round(distance,3)))
assert len(checks) == 91
expected_modem_pins={1,10,27,34,36,37,40,41,45,46,47,48,70,71,72,73,88,89,90,91,92,93,94,95}
assert {int(a['pin']) for a in checks if a['ref']=='U601'}==expected_modem_pins
modem_anchors=[v for v in vias if modem.HitTestFilledArea(p.F_Cu,v.GetPosition())]
assert len(modem_anchors)==26
assert merged_ground=={'B.Cu':6,'F.Cu':2}
# All 24 modem pads belong to the same actual filled polygon, which contains
# these 26 through vias. Each via's In4 contact was checked above.
assert modem.GetFilledPolysList(p.F_Cu).OutlineCount()==1
# Reference plane stays connected around deliberate foreign-via antipads.
# Sample filled geometry, including the existing routes; do not trust zone outlines.
samples = 0
antipad_samples=0
for x in range(12500,13701,25):
    for y in range(10350,11901,25):
        if any(math.hypot(x/100-p.ToMM(v.GetPosition().x),y/100-p.ToMM(v.GetPosition().y))<.46 for v in other_vias):
            antipad_samples+=1
            continue
        assert plane.HitTestFilledArea(p.In4_Cu, p.VECTOR2I(p.FromMM(x/100),p.FromMM(y/100)))
        samples += 1
clock_samples=0
for t in b.GetTracks():
    if isinstance(t,p.PCB_VIA) or not t.GetNetname().startswith('XTAL'):continue
    a,c=t.GetStart(),t.GetEnd()
    n=max(1,int(math.hypot(c.x-a.x,c.y-a.y)/p.FromMM(.05)))
    for i in range(n+1):
        xy=p.VECTOR2I(round(a.x+(c.x-a.x)*i/n),round(a.y+(c.y-a.y)*i/n))
        assert plane.HitTestFilledArea(p.In4_Cu,xy),'clock crosses a reference gap'
        clock_samples+=1
drc = json.loads((out/'reports/drc.json').read_text())
assert not drc['violations']
assert all(a.GetNetname() == 'GND' for a in vias)
report = dict(passed=True, scope='filled local GND geometry including all 24 modem pads, MCU, power and control returns; RF impedance and full-device ground not qualified',
              ground_vias=len(vias), thermal_vias=len(thermal),
              standard_via_diameter_mm=.5, standard_finished_drill_candidate_mm=.3,
              charger_small_via_diameter_mm=.4, charger_small_finished_drill_candidate_mm=.2,
              minimum_nominal_annular_ring_mm=.1, filled_zones=10,
              modem_ground_pins=sorted(expected_modem_pins), modem_filled_islands=1,
              modem_plane_via_anchors_mm=[[round(p.ToMM(v.GetPosition().x),3),round(p.ToMM(v.GetPosition().y),3)] for v in modem_anchors],
              connected_ground_pads=checks, merged_surface_ground_islands=merged_ground, reference_plane_samples=samples, antipad_grid_samples_excluded=antipad_samples, clock_reference_samples=clock_samples,
              DRC_other_violations=0, actual_unconnected_ratsnest=b.GetConnectivity().GetUnconnectedCount(False),
              fabrication_process_approved=False, thermal_qualified=False, RF_qualified=False,
              complete_product=False,
              limitations=['Via-in-pad holes must be resin filled and copper capped; stencil overlaps holes',
                           '0.6mm six-layer stackup and via process not supplier-approved',
                           'C204/C212 nearest return vias exceed1.5mm; high-frequency impedance not modeled',
                           'Modem ground continuity does not qualify RF feed impedance, antenna keepouts, thermal performance or full-device returns'])
(out/'reports/ground.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
