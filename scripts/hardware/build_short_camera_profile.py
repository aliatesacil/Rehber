import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Drawing-backed conditional camera profile. No native PCB or firmware adoption."""
from pathlib import Path
import os,json,hashlib,csv,io,xml.etree.ElementTree as ET
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-short-camera-profile-config')
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/ov5640-short-module';M=R/'mechanical/v34-short-camera-profile'
assert not(O/'review-manifest.json').exists();M.mkdir(parents=True,exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
pdf=O/'sources/OV5640-8225N-120.pdf';assert pdf.is_file()
old=R/'hardware/v10/research/ov3660-camera/source.json';previous=json.loads(old.read_text())
netlist=R/'hardware/v10/research/compact-moving-camera/netlist.xml'
pcb=netlist.parent/'rehber-compact-moving-camera.kicad_pcb'
board=p.LoadBoard(str(pcb));socket_fp=next(f for f in board.GetFootprints()if f.GetReference()=='J701')
socket_xy=[p.ToMM(v)for v in socket_fp.GetPosition()]
assert socket_fp.GetLayer()==p.B_Cu and socket_fp.GetOrientationDegrees()==0
courts=[q.GetBoundingBox()for q in socket_fp.GraphicalItems()if q.GetLayer()==p.B_CrtYd]
assert len(courts)==1
court_size=[p.ToMM(courts[0].GetWidth()),p.ToMM(courts[0].GetHeight())]
required_board_Y=court_size[0]+.6 # project0.3mm courtyard-edge reservation each end
assert required_board_Y>13.6
pin_nets={(q.get('ref'),q.get('pin')):n.get('name')for n in ET.parse(netlist).getroot().findall('./nets/net')for q in n.findall('node')}
# Page 1 drawing uses sensor D[9:2], pages 2/3 name the eight byte lanes D[7:0].
# Preserve both raw names; conditional MSB byte interpretation is not a pinout certificate.
draw=['NC','AGND','SIO_D','AVDD','SIO_C','RESET','VSYNC','PWDN','HREF','DVDD','DOVDD','D9','MCLK','D8','GND','D7','PCLK','D6','D2','D5','D3','D4','NC','NC']
table=['NC','AGND','SIO_D','AVDD','SIO_C','RESET','VSYNC','PWDN','HREF','DVDD','DOVDD','D7','MCLK','GND','D5','PCLK','D4','D0','D3','D1','D2','NC','NC']
# Table pin14 is D6; keep complete 24 entries explicitly.
table.insert(13,'D6');assert len(table)==24
rows=[]
for i,(a,b)in enumerate(zip(draw,table),1):
 expected=previous['proposed_pin_nets'][str(i)];socket=str(25-i);actual=pin_nets.get(('J701',socket))
 if expected is None:assert actual is None or actual.startswith('unconnected-'),(i,actual)
 else:assert actual==expected,(i,actual,expected)
 normalized=('D'+str(int(a[1:])-2))if a.startswith('D')and a[1:].isdigit()else a
 assert normalized==b,(i,a,b)
 rows.append({'camera_pin':i,'drawing_page1_name':a,'table_page2_3_name':b,'existing_reverse_contract_socket_pad':socket,'existing_native_net':actual,'conditional_byte_lane_names_agree':True})
out=io.StringIO();w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);(O/'conditional-pin-map.csv').write_text(out.getvalue())
scad=M/'short_camera_profile.scad';scad.write_text('''// CONDITIONAL FLAT module profile; existing B-side socket cannot mate this pose.
// Source drawing pp1-3 conflict: use larger4.6mm head bound. No SKU acceptance.
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v33-camera-microcoax/microcoax_envelope.scad>
angle=0;probe=0;
module camera34(){
 // total21.25+.075; head8.5+.1; tail12.5+.075; neck6.5+.05.
 // FPC .30 is PROJECT height proxy; no guaranteed thickness/profile known.
 translate([36.225,27.9,4.15])cube([8.6,8.6,4.6]);
 translate([27.55,28.925,4.15])cube([8.675,6.55,.30]);
 translate([23.5,25.9125,4.15])cube([4.05,12.575,.30]);
}
module coil34(){translate([2.91,0,0])coil33(angle);}
if(probe==0){color([.9,.5,.2])pose(angle)camera34();color([.1,.6,.7])coil34();color([.5,.5,.5,.12])fixed25();}
if(probe==1)intersection(){coil34();pose(angle)camera34();}
if(probe==2)intersection(){coil34();pose(angle)camera();}
if(probe==3)intersection(){coil34();fixed25();}
''')
profile={'status':'DRAWING_BACKED_CONDITIONAL_FLAT_CAMERA_PROFILE_NOT_MATED_OR_ADOPTED','reference_url':'https://files.seeedstudio.com/wiki/xiaos3-sscma/OV5640-8225N-120.pdf','reference_drawing_title':'OV5640-8225N-modelHQB','all3_pages_visually_reviewed':True,'exact_orderable_lens_module_SKU_NOT_verified':True,
 'conflicts':['p1 head depth4.29 vs p2 height4.5+-0.1: use4.6 upper screen','p1 EFL2.1 / diagonal120,horizontal90 vs p2 focal3.02,FOV68; OCR optics not selected','p1 sensor data D9..D2 vs p2/3 byte names D7..D0: conditional MSB byte interpretation only','p2 RESET called OUTPUT; electrical direction requires sensor-level confirmation','p2 90mW and broad1.7..3V not used as rail/current budget'],
 'conditional_byte_lane_map':rows,'mating_contract_is_inherited_reverse_numbering_NOT_physical_qualification':True,
 'rail_intent_V':{'AVDD':2.8,'DOVDD':1.8,'DVDD':1.5},'rail_sequence_current_internal_regulator_mode_and_firmware_model_NOT_qualified':True,
 'conditional_profile_closed_bounds_mm':[[23.5,25.9125,4.15],[44.825,38.4875,8.75]],'head_upper_size_mm':[8.6,8.6,4.6],'FPC_height_project_proxy_NOT_supplier_max_mm':.3,
 'camera_center_Y_mm':32.2,'coax_translation_X_mm':2.91,'coax_X_range_mm':[28.,34.72],
 'existing_J701_face':'B','existing_J701_board_XY_mm':socket_xy,'existing_board_origin_mm':[23.25,25.8,2.85],
 'native_socket_courtyard_size_mm':court_size,'required_moving_board_Y_for_rotated_socket_with_project_0p3_each_end_mm':required_board_Y,'existing_board_Y_mm':13.6,
 'flat_pose_cannot_mate_existing_B_socket':True,'future_F_socket_relayout_and_larger_moving_PCB_NOT_implemented':True,
 'contact_side_pin1_stiffener_insertion_depth_actuator_access_strain_relief_and_host_leads_NOT_verified':True,
 'old_full_camera_reservation_preserved_in_comparison':True,'current_PCB_firmware_and_47x41x9p85_body_requirement_NOT_changed':True,'physical_test':False,'goal_complete':False,
 'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),pdf,old,netlist,pcb,scad]}}
(O/'profile.json').write_text(json.dumps(profile,indent=2)+'\n');print(profile['status'])
