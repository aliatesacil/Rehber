import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Sealed-body pressure when the camera lid opens, and the vent airflow it needs.

The LSR bellows (guard) is the pressure boundary of an IP67 body, so opening the lid
grows the sealed volume. dV is bounded by hull(guard + moving lid group) above the
closed roof (Z 9.85); free air is envelope minus counted solids. Laminar vent model."""
from pathlib import Path
import json,math,os,subprocess
import trimesh
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v57-decisions';D=O/'bellows';D.mkdir(parents=True,exist_ok=True)
scad=R/'mechanical/v51-host-button-relocation/bellows_volume57.scad';mass=json.loads((O/'mass-budget.json').read_text())
dv={}
for a in[0,15,30,45]:
 f=D/f'outside-{a}.stl';f.unlink(missing_ok=True)
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'a={a}',str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=900)
 dv[a]=0.0 if q.returncode==1 and'empty'in q.stdout+q.stderr else abs(float(trimesh.load_mesh(f).volume))
envelope=(47*41-(4-math.pi)*25)*9.85
solids={k['item']:k['volume_mm3']for k in mass['items']if'volume_mm3'in k}
counted=sum(solids.values())+18*27*6.4+21.2*15*6+21.2*12.5*5.3+976*.6+(20.8*8.05+17*25*.5+21.7*15.2*.4)+12*8*3+1200
free=envelope-counted;P0=101325.;A=22.2*14.3;clutch=.25
sealed={a:{'dV_mm3':round(v,1),'dP_kPa':round(P0*v/(free+v)/1000,2),'lid_force_N':round(P0*v/(free+v)*A*1e-6,2)}for a,v in dv.items()}
allow=.1/(A*1e-6)   # pressure force <= 0.1 N, 40 % of the 0.25 N clutch target
need={t:round(dv[45]/1000/t*60*7000/allow/1000,3)for t in[1.0,1.5,2.0,3.0]}  # mm3 -> ml/min at allow, scaled to 7 kPa, in L/min
report={'status':'V57_BELLOWS_PRESSURE_AND_VENT_REQUIREMENT','envelope_mm3':round(envelope),'counted_solids_mm3':round(counted),'free_air_mm3_estimate':round(free),
 'free_air_note':'components/FPC/adhesive lumped as 1200 mm3; +/-30 % changes dP by about +/-25 %','carrier_projected_area_mm2':round(A,1),
 'sealed_no_vent':sealed,'clutch_target_N':clutch,'allowed_dP_Pa':round(allow),'required_vent_airflow_L_per_min_at_7kPa_vs_open_time_s':need,
 'decision':{'vent':'2 x Gore VE80510 (ePTFE oleophobic, ID 5.5/OD 10.2 mm, 784 ml/min each at 70 mbar), inside the roof over the battery',
  'combined_ml_min_at_7kPa':1568,'lid_open_time_s':1.7,'required_ml_min_at_1p7s':round(dv[45]/1000/1.7*60*7000/allow),
  'note':'Without a vent the lid cannot open against the bellows vacuum; acoustic membrane of LS401 is not counted as a vent'},
 'dV_is_upper_bound_hull':True,'vendor_part_selected':'Gore VE80510 (IP67 confirmation pending, datasheet footnote 2)','physical_test':False,
 'source_sha256':{str(q.relative_to(R)):sha(q)for q in[Path(__file__),scad,O/'mass-budget.json']}}
(O/'bellows-vent.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['source_sha256']},indent=1))
