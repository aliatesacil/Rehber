#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Make a contact-only electrical coupon and review copy; active PCB is untouched."""
from pathlib import Path
import hashlib,json
import pcbnew as p
root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/research/charge-contacts'
active=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
name='Rehber_Charge_2Pads_REVIEW'
def add(board,xy):
 f=p.FootprintLoad(str(out/'RehberCharge.pretty'),name);board.Add(f)
 f.SetReference('J1');f.SetFPID(p.LIB_ID('RehberCharge',name))
 f.SetPosition(p.VECTOR2I(*(p.FromMM(v) for v in xy)));f.Flip(f.GetPosition(),False)
 for q in f.Pads():q.SetNet(board.FindNet('CHARGE_5V' if q.GetNumber()=='1' else 'GND'))
 return f
b=p.LoadBoard(str(active));assert 'J1' not in {f.GetReference() for f in b.GetFootprints()}
add(b,(315,200)) # explicit staging area, not a claimed wearable location
p.SaveBoard(str(out/'electrical-with-J1-review.kicad_pcb'),b)
c=p.BOARD();c.GetDesignSettings().SetBoardThickness(p.FromMM(.6))
for net in ('CHARGE_5V','GND'):c.Add(p.NETINFO_ITEM(c,net))
add(c,(104,103))
for a,z in zip([(100,100),(108,100),(108,106),(100,106)],[(108,100),(108,106),(100,106),(100,100)]):
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(p.VECTOR2I(*(p.FromMM(v) for v in a)));s.SetEnd(p.VECTOR2I(*(p.FromMM(v) for v in z)));s.SetWidth(p.FromMM(.05));s.SetLayer(p.Edge_Cuts);c.Add(s)
p.SaveBoard(str(out/'contact-coupon.kicad_pcb'),c)
(out/'fp-lib-table').write_text('(fp_lib_table\n (lib (name "RehberCharge")(type "KiCad")(uri "${KIPRJMOD}/RehberCharge.pretty")(options "")(descr "Custom contact review"))\n)\n')
manifest=dict(active_board_sha256=hashlib.sha256(active.read_bytes()).hexdigest(),body_mm=[47,41,9.85],mass_limit_g=60,
 pad_diameter_mm=2.2,pitch_mm=3.2,case_hole_diameter_mm=2.4,courtyard_mm=[7,4],
 old_J1_reservation_mm=[6,4],pad_z_mm=2.6,board_thickness_mm=.6,case_floor_mm=1,
 probe=dict(mpn='P19-2221',scope='external prototype fixture only',sleeve='S19-501',head_diameter_mm=1.5,head_diameter_tolerance_mm=.1,free_projection_mm=4.04,projection_tolerance_mm=.2,travel_mm=2.54,travel_tolerance_mm=.1,current_A=3,contact_resistance_max_ohm=.1,nominal_compression_mm=2.54*2/3,force_N=.88,force_tolerance_N=.18),
 sleeve=dict(length_mm=17.4,length_tolerance_mm=.2,body_diameter_mm=1.31,body_diameter_tolerance_mm=.01,ring_diameter_mm=1.44,ring_diameter_tolerance_mm=.02,recommended_fixture_hole_mm=1.4),
 assumptions=dict(radial_alignment_budget_mm=.2,pad_radius_loss_mm=.05,case_hole_radius_loss_mm=.05,board_z_tolerance_mm=.1,fixture_stop_tolerance_mm=.1,charger_input_limit_max_A=.923),
 sources=[dict(url='https://content.harwin.com/asset/943a31c2-15c0-4a3e-9c71-08412a4560fb/DRG-01938-Technical-Drawing-Datasheet-P19-XX21-pdf.pdf',local='/tmp/harwin-p19.pdf',drawing='P19-XX21 issue6 2017-07-20 sheet2/2'),dict(url='https://content.harwin.com/asset/d6edcbce-8b1e-4756-a304-1826bf0b228a/DRG-02209-Technical-Drawing-Datasheet-S19-501-pdf.pdf',local='/tmp/harwin-s19.pdf',drawing='S19-501 issue5 2018-12-18')],
 active_PCB_modified=False,placed_in_wearable=False,fixture_retention_designed=False,polarity_protection_complete=False,ESD_complete=False,seal_complete=False,physical_test=False,full_fit_proven=False)
verified_hashes=['7ef314808cd842ba1180748b1b9aa193a43464ce5d431f9826e8c372fd2ce9ef','0c784cc2b639fdbfa42f02aae95634ea43fdbd850e18ab1ec5d5c62f90238996']
for s,expected in zip(manifest['sources'],verified_hashes):
 file=Path(s.pop('local'))
 if file.exists():assert hashlib.sha256(file.read_bytes()).hexdigest()==expected,'Source changed: re-inspect drawing visually'
 s['sha256']=expected;s['visually_checked_on']='2026-10-03'
# Date records the original manual inspection, not a fresh inspection by this script.
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Wrote J1 review and contact coupon; active board unchanged')
