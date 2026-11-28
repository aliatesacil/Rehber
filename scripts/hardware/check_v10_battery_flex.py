#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check nominal raised flex geometry, never infer a qualified pack or copper design."""
from pathlib import Path
import json,subprocess,tempfile,math,hashlib
import numpy as np
import trimesh
from battery_flex_geometry import geometry
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research'
placement=json.loads((root/'hardware/v10/electrical/placement.json').read_text())['placements']
assert placement['C210']==[130.0,122.45,'F',0] and placement['R202']==[124.8,126.0,'F',0]
data,_=geometry();model=root/'mechanical/v11';d=json.loads((model/'interface.json').read_text())
assert data['minimum_inside_radius_over_thickness']>=10
assert math.isclose(data['nominal_FPC_to_SUP_gap_mm'],3.2,abs_tol=1e-8)
assert data['minimum_straight_distance_to_connector_allocation_mm']>3
# The connector reservation intentionally contains the mating end. Battery
# boundary contact at the proposed exit is excluded by1um inset, not an open overlap.
boxes=[a for a in d['items'] if a['ref']!='BATCONN']
boxes += [dict(ref='C210 provisional1mm height',origin=[29.04,21.92,3.2],size=[1.92,1.06,1]),
          dict(ref='R202 provisional1mm height',origin=[23.83,25.47,3.2],size=[1.94,1.06,1])]
shape='union(){'+''.join('translate('+str([v+.001 for v in a['origin']])+')cube('+str([v-.002 for v in a['size']])+');' for a in boxes)+'}'
checks={}
clearance_test='translate([25.25,21.6,4.8])cube([3.1,3.6,3.2]);'
with tempfile.TemporaryDirectory(prefix='rehber-flex-') as temp:
    tmp=Path(temp)
    for label,target in [('components_with_assumed_passive_heights',shape),('SUP_clearance_3p2mm',clearance_test),('support_allowance',shape),('PCB','board()'),('shell','shell()')]:
        sc=tmp/(label+'.scad');stl=tmp/(label+'.stl')
        candidate='battery_flex_support_allowance()' if label=='support_allowance' else 'battery_flex_path()'
        sc.write_text(f'use <{model}/rehber_mini.scad>\ninclude <{model}/battery_flex.scad>\nintersection(){{{candidate};{target};}}\n')
        run=subprocess.run(['openscad','-o',str(stl),str(sc)],capture_output=True,text=True)
        assert not stl.exists() and 'Current top level object is empty' in run.stderr,(label,run.stderr)
        assert 'WARNING' not in run.stderr and 'ERROR' not in run.stderr,run.stderr
        checks[label]='empty nominal intersection'
    sc=tmp/'flex.scad';sc.write_text(f'include <{model}/battery_flex.scad>\nbattery_flex_path();\n')
    stl=model/'stl/battery_flex_candidate.stl'
    subprocess.run(['openscad','-o',str(stl),str(sc)],check=True,capture_output=True,text=True)
    mesh=trimesh.load(stl)
    assert mesh.is_watertight and mesh.volume>0
    assert np.allclose(mesh.bounds,[[22.2,21.25,3.9],[38.85,26.25,8.45]],atol=.001),mesh.bounds
    expected=data['centerline_length_mm']*data['width_mm']*data['thickness_mm']
    assert abs(mesh.volume-expected)<.01,(mesh.volume,expected)
# Contact and trace loss is a scenario, not a temperature-rise/current rating.
length=data['centerline_length_mm'];rho=1.724e-5 # ohm mm at20C; bulk copper model
trace_area=2*.070 # assumed2mm-wide70um conductor, each power trace
one_trace_ohm=rho*length/trace_area
current=json.loads((root/'hardware/v10/power/reports/power-limits.json').read_text())['cell_current_estimate_A']
report=dict(scope='nominal static raised FPC geometry with assumed cell exit, passive heights and mating plane',
            checks=checks,watertight=True,bounds_mm=mesh.bounds.tolist(),volume_mm3=mesh.volume,
            radius_mm=data['centerline_radius_mm'],SUP_clearance_lower_bound_mm=3.2,nominal_lid_clearance_mm=.4,
            assumed_carrier_and_adhesive_allowance_mm=.25,remaining_nominal_SUP_clearance_lower_bound_mm=2.95,
            straight_distance_before_connector_mm=data['minimum_straight_distance_to_connector_allocation_mm'],
            trace_scenario=dict(length_mm=length,width_each_power_trace_mm=2,copper_thickness_mm=.07,
                                cell_current_A=current,temperature_C=20,
                                pair_resistance_ohm=2*one_trace_ohm,pair_voltage_drop_V=2*one_trace_ohm*current,
                                pair_loss_W=2*one_trace_ohm*current**2,
                                exclusions=['contact land neck-down','plating','solder','battery PCM','cell tabs','temperature rise']),
            copper_complete=False,carrier_complete=False,pack_selected=False,manufacturing_qualified=False,
            full_fit=False,assumptions=data['assumptions'])
report['input_SHA256']={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in ['mechanical/v11/interface.json','mechanical/v11/battery_flex.scad','hardware/v10/electrical/placement.json']}
(out/'battery-flex-check.json').write_text(json.dumps(report,indent=2)+'\n')
# Side section, X/Z only. Part overlap in this projection is not a3D collision.
s=32;ox=60;oy=630
X=lambda x:ox+(x-18)*s
Z=lambda z:oy-z*48
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="850" viewBox="0 0 1120 850">','<rect width="1120" height="850" fill="#f7f9fc"/>','<g font-family="sans-serif" fill="#18384c">','<text x="40" y="45" font-size="26">Pil esnek devresi: yükseltilmiş yol adayı</text>','<text x="40" y="77" font-size="18">X–Z kesiti • 47 × 41 × 9,85 mm kasa • montaj ve bakır tasarımı tamamlanmadı</text>']
def rect(x,z,w,h,fill,label):
 svg.append(f'<rect x="{X(x)}" y="{Z(z+h)}" width="{w*s}" height="{h*48}" fill="{fill}" stroke="#61798b"/><text x="{X(x)+8}" y="{Z(z+h)+22}" font-size="16">{label}</text>')
rect(18,1.2,4.2,7.1,'#eddbab','Pil kesiti')
rect(23,2.6,21,.6,'#aad0b4','PCB')
rect(25.25,3.2,3.1,1.6,'#bfcddd','SUP')
rect(36.0,3.2,5.7,1.5,'#8ed4cc','BM25 alanı')
svg.append('<polygon points="'+' '.join(f'{X(x):.3f},{Z(z):.3f}' for x,z in data['polygon_xz_mm'])+'" fill="#e28b20" stroke="#a85c08" stroke-width="1.2"/>')
svg.append(f'<path d="M{X(18)},{Z(9.85)} H{X(44)}" stroke="#607d8b" stroke-dasharray="7 5"/>')
svg.append(f'<path d="M{X(22.2)},{Z(8.85)} H{X(44)}" stroke="#889dab" stroke-dasharray="4 5"/>')
for x,y,t in [(750,199,'Kapak altı: 8,85 mm'),(750,142,'Dış sınır: 9,85 mm'),(145,190,'Pilin üst kenarında çıkış gerekli; paket seçilmedi'),(600,330,'İki R3 mm büküm'),(600,380,'SUP üstünde en az 3,20 mm nominal pay'),(660,520,'Konnektör düzlemi varsayımı'),(40,694,'Kapağın altında nominal 0,40 mm pay; gerçek toleranslar doğrulanmadı.'),(40,728,'Büküm sonu ile konnektör alanı arasında 3,57 mm düz bölüm var.'),(40,762,'Esnek devre, hücre çıkışı, destek ve konnektör tutucusu henüz onaylı parçalar değil.'),(40,800,'Turuncu: geometri adayı. PCB yolları ve gerçek montaj doğrulaması değildir.')]:
 svg.append(f'<text x="{x}" y="{y}" font-size="18">{t}</text>')
svg.append('</g></svg>');(out/'battery-flex-section.svg').write_text('\n'.join(svg))
print(json.dumps({k:v for k,v in report.items() if k not in ['assumptions']},indent=2))
