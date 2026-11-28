import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Derive v42 without modifying frozen v41. Native host SIM fanout and 0R placement."""
from pathlib import Path
import os,shutil,json,hashlib,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/sim-host-'+k.lower())
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/vertical-esim/host';O=R/'hardware/v10/research/sim-host-routing';H=O/'host';assert not(O/'review-manifest.json').exists();H.mkdir(parents=True,exist_ok=True)
old='rehber-v41-esim-host';name='rehber-v42-sim-host'
for f in S.iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));by={f.GetReference():f for f in b.GetFootprints()};b.BuildConnectivity();cn=b.GetConnectivity();poses={'R922':[24.5,4.85,0],'R921':[26.3,4.85,0],'R920':[28.15,4.85,0]}
for ref,(x,y,a) in poses.items():
 f=by[ref];assert f.GetValue()=='0R';assert not any(cn.GetConnectedTracks(q)for q in f.Pads())
 if f.GetLayer()!=p.B_Cu:f.Flip(f.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
 f.SetOrientationDegrees(a);f.SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)))
p.SaveBoard(str(H/'placed.kicad_pcb'),b);p.SaveBoard(str(H/(name+'.kicad_pcb')),b)
# The source cache predates the camera-motion keepout. Preserve the unfixed
# refill result as evidence; never suppress the keepout to preserve old fills.
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(H/'refilled-before-routing.kicad_pcb'),b)
report={'status':'PLACED_THREE_ORIGINAL_0R_RESISTORS_ON_B_AND_REFILLED_ALL_ZONES','poses_body_mm_deg':poses,'candidate_resistor':{'manufacturer':'Panasonic','MPN':'ERJ1GN0R00C','value_ohm':0,'body_L_W_T_mm':[.6,.3,.23],'body_T_max_mm':.26,'project_solder_standoff_mm':.05,'mounted_height_screen_mm':.31,'typical_mass_mg_each':.15,'model_url':'https://industrial.panasonic.com/jp/products/pt/general-purpose-chip-resistors/models/ERJ1GN0R00C','datasheet_url':'https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C302.pdf','datasheet_page_1based':3,'not_committed_to_BOM_or_land_pattern_approved':True},'main_body_battery_required':True,'physical_test':False,'goal_complete':False}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
