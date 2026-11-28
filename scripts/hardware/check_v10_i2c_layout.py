#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check actual expander/charger copper and clearances; no functional bus claim."""
from pathlib import Path
import json,math
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/electrical'
b=p.LoadBoard(str(out/'rehber-v10-electrical.kicad_pcb'));b.BuildConnectivity();c=b.GetConnectivity()
fps={f.GetReference():f for f in b.GetFootprints()}
parts={a['ref']:a for a in json.loads((out/'design.json').read_text())}
xy=lambda v:(p.ToMM(v.x),p.ToMM(v.y))
pad=lambda r,n:next(a for a in fps[r].Pads() if a.GetNumber()==str(n))
def connected(start):
    todo=[start];seen=set();result=set()
    while todo:
        a=todo.pop();uid=a.m_Uuid.AsString()
        if uid in seen:continue
        seen.add(uid);assert a.GetNetCode()==start.GetNetCode()
        if isinstance(a,p.PAD):result.add((a.GetParentFootprint().GetReference(),a.GetNumber()))
        todo.extend(c.GetConnectedPads(a));todo.extend(c.GetConnectedTracks(a))
    return result
for pin,u1,mcu,r,net in [(19,13,11,'R15','PWR_SCL'),(20,12,10,'R16','PWR_SDA')]:
    assert pad('U101',pin).GetNetname()==net
    assert connected(pad('U101',pin))=={('U101',str(pin)),('U1',str(u1)),('U201',str(mcu)),(r,'1'),('U2','D1' if net=='PWR_SCL' else 'E1')}
    assert parts[r]['value']=='4.7k' and 'ERJ2RKF4701X' in parts[r]['note']
rail=connected(pad('U101',21))
assert {('U4','8'),('C101','1'),('C102','1'),('R15','2'),('R16','2')}<=rail
assert connected(pad('U101',24))=={('U201','36'),('U101','24'),('R111','1')}
assert connected(pad('U201',5))=={('U201','5'),('R203','2')}
assert parts['R111']['value']=='100k' and 'ERJ2RKF1003X' in parts['R111']['note']
assert 'ERJ2RKF1002X' in parts['R203']['note']
# Other I2C branches remain explicitly unfinished.
assert ('U2','D1') in connected(pad('U201',11))
assert ('U2','E1') in connected(pad('U201',10))
assert connected(pad('U708',1))=={('U708','1')}
tracks=[t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA)]
vias=[t for t in b.GetTracks() if isinstance(t,p.PCB_VIA)]
for net in ('PWR_SCL','PWR_SDA'):
    assert sum(v.GetNetname()==net for v in vias)==(5 if net=='PWR_SCL' else 4)

def point_segment(q,a,d):
    v=(d[0]-a[0],d[1]-a[1]);w=(q[0]-a[0],q[1]-a[1])
    norm=v[0]*v[0]+v[1]*v[1]
    u=max(0,min(1,(w[0]*v[0]+w[1]*v[1])/norm)) if norm else 0
    return math.dist(q,(a[0]+u*v[0],a[1]+u*v[1]))
def segment_distance(a,d,e,f):
    cross=lambda u,v:u[0]*v[1]-u[1]*v[0]
    v=(d[0]-a[0],d[1]-a[1]);w=(f[0]-e[0],f[1]-e[1]);delta=(e[0]-a[0],e[1]-a[1]);den=cross(v,w)
    if abs(den)>1e-12:
        t=cross(delta,w)/den;u=cross(delta,v)/den
        if 0<=t<=1 and 0<=u<=1:return 0
    return min(point_segment(a,e,f),point_segment(d,e,f),point_segment(e,a,d),point_segment(f,a,d))
# Same-layer edge distance to ALL switch tracks and through vias, not net labels.
clock=[t for t in tracks if t.GetNetname()=='PWR_SCL' and t.GetLayer()==p.In3_Cu]
switch=[t for t in tracks if t.GetNetname()=='CHG_SW' and t.GetLayer()==p.In3_Cu]
assert clock and switch
separations=[]
for t in clock:
    a,d=xy(t.GetStart()),xy(t.GetEnd());half=p.ToMM(t.GetWidth())/2
    for s in switch:separations.append(segment_distance(a,d,xy(s.GetStart()),xy(s.GetEnd()))-half-p.ToMM(s.GetWidth())/2)
    for v in vias:
        if v.GetNetname()=='CHG_SW':separations.append(point_segment(xy(v.GetPosition()),a,d)-half-p.ToMM(v.GetWidth(p.In3_Cu))/2)
track_minimum=min(separations);assert track_minimum>=.5,(track_minimum,'SCL track too close to switch copper')
# Through-via barrels also intersect In3.Cu. Include their larger copper disks.
for v in vias:
    if v.GetNetname()!='PWR_SCL':continue
    q=xy(v.GetPosition());radius=p.ToMM(v.GetWidth(p.In3_Cu))/2
    for s in switch:separations.append(point_segment(q,xy(s.GetStart()),xy(s.GetEnd()))-radius-p.ToMM(s.GetWidth())/2)
    for w in vias:
        if w.GetNetname()=='CHG_SW':separations.append(math.dist(q,xy(w.GetPosition()))-radius-p.ToMM(w.GetWidth(p.In3_Cu))/2)
minimum=min(separations);assert minimum>=.15,(minimum,'SCL via violates board clearance')
# Include all routed switching nets when evaluating the newly extended bus.
# Pads are covered by KiCad DRC; this metric covers traces and through-vias.
switch_nets={'CHG_SW','MCU_SW','BB_LX1','BB_LX2'}
bus_switch=[]
for t in tracks:
    if t.GetNetname() not in ('PWR_SCL','PWR_SDA'):continue
    for s in tracks:
        if s.GetNetname() in switch_nets and s.GetLayer()==t.GetLayer():
            bus_switch.append(segment_distance(xy(t.GetStart()),xy(t.GetEnd()),xy(s.GetStart()),xy(s.GetEnd()))-(p.ToMM(t.GetWidth())+p.ToMM(s.GetWidth()))/2)
    for v in vias:
        if v.GetNetname() in switch_nets:
            bus_switch.append(point_segment(xy(v.GetPosition()),xy(t.GetStart()),xy(t.GetEnd()))-(p.ToMM(t.GetWidth())+p.ToMM(v.GetWidth(t.GetLayer())))/2)
for v in vias:
    if v.GetNetname() not in ('PWR_SCL','PWR_SDA'):continue
    for s in tracks:
        if s.GetNetname() in switch_nets:
            bus_switch.append(point_segment(xy(v.GetPosition()),xy(s.GetStart()),xy(s.GetEnd()))-(p.ToMM(v.GetWidth(s.GetLayer()))+p.ToMM(s.GetWidth()))/2)
    for w in vias:
        if w.GetNetname() in switch_nets:
            bus_switch.append(math.dist(xy(v.GetPosition()),xy(w.GetPosition()))-(p.ToMM(v.GetWidth(p.B_Cu))+p.ToMM(w.GetWidth(p.B_Cu)))/2)
assert bus_switch and min(bus_switch)>=.15-1e-6
for rev in ('v10','v11'):
    items={a['ref']:a for a in json.loads((root/f'mechanical/{rev}/interface.json').read_text())['items']}
    for ref,key in [('U101','IOX'),('C101','IOX_C101'),('C102','IOX_C102'),('R15','I2C_R15'),('R16','I2C_R16'),('R111','IOX_R111'),('C211','MCU_C211'),('R203','MCU_R203')]:
        a=items[key];assert math.dist((a['origin'][0]+a['size'][0]/2+100,a['origin'][1]+a['size'][1]/2+100),xy(fps[ref].GetPosition()))<.001
        assert a['origin'][2]>=1.2 and abs(a['origin'][2]+a['size'][2]-2.6)<.001
assert not json.loads((out/'reports/drc.json').read_text())['violations']
report=dict(passed=True,scope='MCU/expander/charger/converter I2C, reset and boot copper only',
            charger_expander_pullups_connected=True,expander_power_connected=True,
            expander_address='0x74; A0/A1 grounded; actual bus identity not measured',
            MCU_bus_connected=True,expander_reset_connected=True,boot_pullup_connected=True,camera_bus_connected=False,modem_converter_bus_connected=True,
            SCL_track_to_SW_min_edge_clearance_mm=round(track_minimum,4),SCL_including_vias_to_SW_min_edge_clearance_mm=round(minimum,4),
            all_I2C_to_switch_trace_via_min_edge_clearance_mm=round(min(bus_switch),4),
            bus_track_length_mm={net:round(sum(p.ToMM(t.GetLength()) for t in tracks if t.GetNetname()==net),3) for net in ('PWR_SCL','PWR_SDA')},
            bus_vias_per_net={net:sum(v.GetNetname()==net for v in vias) for net in ('PWR_SCL','PWR_SDA')},pullup_ohm=4700,target_clock_Hz=100000,
            nominal_I2C_rise_time_measured=False,capacitance_bias_and_assembly_qualified=False,EMC_qualified=False,
            full_hardware_fit=False,physical_bus_test=False,complete_product=False)
(out/'reports/i2c-layout.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
