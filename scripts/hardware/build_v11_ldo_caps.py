#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Three conditional camera output-capacitor candidates; no repacking or approval."""
from pathlib import Path
import json, hashlib, shutil
import pcbnew as p

root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/research/camera-ldo-caps'
src=root/'hardware/v10/research/modem-tolerance/joint-placement'
lib=out/'RehberLdoCaps.pretty';dest=out/'joint-placement'
name='TDK_C1005_2u2_16V_REVIEW'
fptext='''(footprint "TDK_C1005_2u2_16V_REVIEW" (version 20241229) (generator "pcbnew") (layer "F.Cu")
 (descr "TDK C1005X5R1C225K050BC; PA=.4 PB=.4 PC=.5; effective-C NOT guaranteed; geometry candidate") (attr smd)
 (property "Reference" "REF**" (at 0 -1) (layer "F.SilkS") (effects (font (size .5 .5) (thickness .08))))
 (property "Value" "2.2uF 16V X5R REVIEW" (at 0 1) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))
 (fp_rect (start -.525 -.275) (end .525 .275) (stroke (width .05) (type solid)) (fill none) (layer "F.Fab"))
 (fp_rect (start -.85 -.525) (end .85 .525) (stroke (width .05) (type solid)) (fill none) (layer "F.CrtYd"))
 (pad "1" smd rect (at -.4 0) (size .4 .5) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))
 (pad "2" smd rect (at .4 0) (size .4 .5) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))
)'''
(lib/(name+'.kicad_mod')).write_text(fptext+'\n')
b=p.LoadBoard(str(src/'joint-xy-review.kicad_pcb'))
rows=[]
for ref,reg,voltage,test_voltage in [('C702','U701',1.8,2),('C705','U702',2.8,3),('C708','U703',1.3,1.5)]:
 old=next(f for f in b.GetFootprints() if f.GetReference()==ref)
 new=p.FootprintLoad(str(lib),name);b.Add(new)
 new.SetReference(ref);new.SetValue('2.2uF 16V X5R REVIEW');new.SetFPID(p.LIB_ID('RehberLdoCaps',name))
 new.SetPosition(old.GetPosition())
 if old.GetLayer()==p.B_Cu:new.Flip(new.GetPosition(),False)
 new.SetOrientation(old.GetOrientation())
 # Preserve positive supply-pad position and its bypass distance exactly.
 op={a.GetNumber():a for a in old.Pads()};np={a.GetNumber():a for a in new.Pads()}
 new.SetPosition(new.GetPosition()+op['1'].GetPosition()-np['1'].GetPosition())
 for num,pad in np.items():pad.SetNet(op[num].GetNet())
 field=p.PCB_FIELD(new,new.GetNextFieldId(),'MPN');field.SetText('C1005X5R1C225K050BC');field.SetVisible(False);new.AddField(field)
 rows.append(dict(ref=ref,regulator=reg,output_pin='1',nominal_rail_V=voltage,graph_screen_V=test_voltage,nets={k:v.GetNetname() for k,v in op.items()}))
 b.DeleteNative(old)
p.SaveBoard(str(dest/'joint-xy-review.kicad_pcb'),b)
shutil.copyfile(src/'joint-xy-review.kicad_pro',dest/'joint-xy-review.kicad_pro')
s=(src/'fp-lib-table').read_text().replace('${KIPRJMOD}/../RehberTolerance.pretty','${KIPRJMOD}/../../modem-tolerance/RehberTolerance.pretty')
i=s.rfind(')');s=s[:i]+' (lib (name "RehberLdoCaps")(type "KiCad")(uri "${KIPRJMOD}/../RehberLdoCaps.pretty")(options "")(descr "Conditional output capacitors; not qualified"))\n'+s[i:]
(dest/'fp-lib-table').write_text(s)
manifest=dict(scope='Three output-only substitutions in separate review; supply pad positions preserved; no full repack',applications=rows,
 sources_sha256=hashlib.sha256((out/'sources.json').read_bytes()).hexdigest(),source_board_sha256=hashlib.sha256((src/'joint-xy-review.kicad_pcb').read_bytes()).hexdigest(),
 unchanged_input_caps=['C701','C704','C707'],active_board_changed=False,production_qualified=False,full_fit_proven=False)
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Three output-capacitor candidates; input capacitors unchanged; no new placement count claimed')
