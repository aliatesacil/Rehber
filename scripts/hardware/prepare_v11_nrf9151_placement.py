#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Whole integrated circuit: actual lands, mandatory reservations and proximity."""
from pathlib import Path
import copy,hashlib,json
import pcbnew as p
from placement_origins import allowed_origins
R=Path(__file__).resolve().parents[2]
BASE=R/'hardware/v10/research/resistor-array-candidate'
SRC=R/'hardware/v10/research/nrf9151-mainboard'
OUT=R/'hardware/v10/research/nrf9151-placement'
for path in [OUT,OUT/'reports',OUT/'preview']:path.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
dump=lambda f,j:f.write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
old=read(BASE/'problem.json');integration=read(SRC/'integration.json');drop=set(integration['base_removed_refs'])
design={r['ref']:r for r in read(SRC/'design.json')}
board=p.LoadBoard(str(SRC/'rehber-nrf9151-mainboard.kicad_pcb'));fps={f.GetReference():f for f in board.GetFootprints()}
assert len(fps)==238 and set(fps)==set(design)
d=copy.deepcopy(old)
entries=[]
for entry in old['entries']:
    refs={m['ref'] for m in entry['options'][0]['members']}
    if refs&drop:assert refs<=drop
    elif entry['ref']!='J701':entries.append(copy.deepcopy(entry))
# These were anchored to the old EG800Q; now movable, but still required.
released={'C15','C16','C17'}
d['fixed']=[r for r in old['fixed'] if r['ref'] not in drop|released]
assert len(entries)==110 and len(d['fixed'])==6

def court(f):
    layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
    bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer];assert bs,f.GetReference()
    return [min(z.GetLeft() for z in bs)//1000,min(z.GetTop() for z in bs)//1000,
            -(-max(z.GetRight() for z in bs)//1000),-(-max(z.GetBottom() for z in bs)//1000)]
def orient(f,side,angle):
    if ('B' if f.GetLayer()==p.B_Cu else 'F')!=side:f.Flip(f.GetPosition(),False)
    f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T))
def part_option(ref,side,angle):
    f=fps[ref].Duplicate();board.Add(f);orient(f,side,angle);a,b,c,z=court(f)
    w,h=c-a+4,z-b+4
    result=dict(side=side,rotation=angle//90,w=w,h=h,
        members=[dict(ref=ref,side=side,rect=[0,0,w,h],absolute_angle=angle,rotate_relative=False,kind='Native courtyard, stroke and2um outward guard')],shadows=[])
    opposite='B' if side=='F' else 'F'
    if ref in {'U901','U907'}:
        result['shadows'].append(dict(ref=ref+'_GROUND',side=opposite,rect=[0,0,w,h],
            kind='Project conservative full courtyard: opposite-face ground/via access; no physical thermal guarantee'))
    if ref in {'J901','J902'}:
        # Same source land/keepout as retained J202. Transform actual zone
        # outline, so changing plug exit orientation also rotates this reserve.
        zones=list(f.Zones());assert len(zones)==1
        box=zones[0].GetBoundingBox()
        result['shadows'].append(dict(ref=ref+'_RF',side=opposite,
            rect=[box.GetLeft()//1000-a+2,box.GetTop()//1000-b+2,-(-box.GetRight()//1000)-a+2,-(-box.GetBottom()//1000)-b+2],
            kind='Actual I-PEX all-copper-layer no-copper zone bounding box; plug body reservation is in courtyard'))
    board.DeleteNative(f);return result

newrefs=sorted(set(integration['source_component_origin'])-set(r['ref'] for r in read(BASE/'design.json')))
debug=set(integration['added_debug_refs']);radio=set(newrefs)-debug
assert len(radio)==70 and len(debug)==6
for ref in sorted(radio|released):
    sides=['F'] if ref=='U901' else ['F','B']
    e=dict(ref=ref,mandatory=not ref.startswith(('R','C')),region=None,
        options=[part_option(ref,side,angle) for side in sides for angle in [0,90,180,270]])
    entries.append(e)

# Previous models used a14.8x6.8mm Hirose placeholder, while the native part
# remains Amphenol F32R,20.35x6.75mm courtyard and2mm high. Use the actual
# footprint on F only; add a provisional2mm FPC/slider access strip. This
# does not qualify the full folded cable or its mating contact orientation.
base=part_option('J701','F',0);base['shadows'].append(dict(ref='J701_FPC_ENTRY',side='F',
    rect=[0,base['h'],base['w'],base['h']+2000],kind='Project2mm cable/slider entry access, not full cable bend/path'))
base['h']+=2000;camera_options=[]
for turn in range(4):
    option=copy.deepcopy(base)
    for _ in range(turn):
        w,h=option['w'],option['h']
        for m in option['members']+option['shadows']:
            a,b,c,z=m['rect'];m['rect']=[b,w-c,z,w-a]
            if 'absolute_angle' in m:m['absolute_angle']=(m['absolute_angle']+90)%360
        option['w'],option['h']=h,w
    option['rotation']=turn;camera_options.append(option)
entries.append(dict(ref='J701',mandatory=True,region=None,options=camera_options))

# One probe fixture, six1mm contacts on2.5mm pitch, underside bench access.
# Keep the opposite face clear for an insulating support; no hole/apparatus
# dimension or assembled-case access qualification is implied.
debug_members=[]
for i,ref in enumerate(sorted(debug)):
    o=part_option(ref,'B',0);m=o['members'][0];x=(i%3)*2500;y=(i//3)*2500
    m['rect']=[x,y,x+o['w'],y+o['h']];debug_members.append(m)
w=max(m['rect'][2] for m in debug_members);h=max(m['rect'][3] for m in debug_members)
options=[]
for angle in [0,90,180,270]:
    members=copy.deepcopy(debug_members);turn=angle//90;ww,hh=w,h
    for _ in range(turn):
        for m in members:
            a,b,c,z=m['rect'];m['rect']=[b,ww-c,z,ww-a]
            m['absolute_angle']=(m['absolute_angle']+90)%360
        ww,hh=hh,ww
    options.append(dict(side='B',rotation=turn,w=ww,h=hh,members=members,
        shadows=[dict(ref='NRF_DEBUG_SUPPORT',side='F',rect=[0,0,ww,hh],kind='Assumed insulating fixture support, no component on opposite face')]))
entries.append(dict(ref='NRF_DEBUG',mandatory=True,region=None,options=options))
d['entries']=entries;by={e['ref']:e for e in entries}

# Preserve all surviving functional rules, discard only physically removed
# endpoints. New numeric distances are explicit project targets, not vendor mm.
d['functional_pairs']=[r for r in old['functional_pairs'] if all(r[k].split(':')[0] not in drop for k in ['from','to'])]
assert len(d['functional_pairs'])==4
def pair(a,b,limit=1500,same=True):
    ar,ap=a.split(':');br,bp=b.split(':');net=design[ar]['pins'][ap]
    assert net and net==design[br]['pins'][bp],(a,b)
    d['functional_pairs'].append({'from':a,'to':b,'net':net,'max_L1_um':limit,'same_face':same,'numeric_limit_is_project_assumption':True})
for a,b,limit in [
 ('U901:14','C903:1',3500),('U901:14','C904:1',2000),('U901:65','C905:1',1500),
 ('U901:65','C906:1',2500),('U901:24','C907:1',1500),('FB901:2','C904:1',3000),
 ('FB901:1','C901:1',2000),('FB901:1','C902:1',2500),
 ('U902:1','C909:1',1500),('U902:2','C910:1',1500),
 ('U903:5','C911:1',1500),('U904:1','C912:1',2000),('U904:7','C913:1',2000),
 ('U905:3','C914:1',1500),('U905:7','C915:1',1500),('U906:3','C916:1',1500),('U906:7','C917:1',1500),
 ('U908:4','C919:1',1500),('U908:1','C920:1',1500),('U909:3','C921:1',1500),('U909:7','C922:1',1500),
 ('U907:3','C923:1',1500),('U907:3','C924:1',1500),
 ('U907:7','L901:1',1500),('L901:2','U907:8',1500),
 ('U907:10','C925:1',1500),('C925:2','U901:42',4000),
 ('U907:5','R918:2',2000),('R918:1','J901:1',2500),('D901:1','J901:1',1500),
 ('C926:1','J901:1',1800),('C927:1','U907:5',1800),
 ('U901:35','R919:1',3500),('R919:2','J902:1',2500),
 ('C928:1','U901:35',3500),('C929:1','J902:1',1800),
 ('U910:8','C908:1',1500),('U910:8','C933:1',2500),
 ('U910:7','C930:1',1800),('U910:3','C931:1',1800),('U910:6','C932:1',1800),
 ('U3:6','C15:1',5000),('U3:6','C16:1',5500),('U3:6','C17:1',5500)]:pair(a,b,limit)
pair('U901:19','U910:8',15000,False)
pair('U3:6','FB901:1',8000,False)

# Functional pin positions for ANY member of an entry, using the same native
# transforms that will place the PCB. Retained entries/option order unchanged.
owner={m['ref']:e['ref'] for e in entries for m in e['options'][0]['members']}
d['functional_points']={}
for name in sorted({r[k] for r in d['functional_pairs'] for k in ['from','to']}):
    ref,pin=name.split(':');entry=by[owner[ref]];entry['mandatory']=True
    point=dict(ref=ref,pin=pin,net=design[ref]['pins'][pin],entry=entry['ref'],options=[])
    for o in entry['options']:
        m=next(m for m in o['members'] if m['ref']==ref);f=fps[ref].Duplicate();board.Add(f)
        orient(f,m['side'],m['absolute_angle']);a,b,c,z=court(f)
        pad=next(v for v in f.Pads() if v.GetNumber()==pin)
        assert c-a+2<=m['rect'][2]-m['rect'][0] and z-b+2<=m['rect'][3]-m['rect'][1],ref
        point['options'].append(dict(offset_um=[round(pad.GetPosition().x/1000)-a+2+m['rect'][0],round(pad.GetPosition().y/1000)-b+2+m['rect'][1]],side=int(m['side']=='B')))
        board.DeleteNative(f)
    d['functional_points'][name]=point
d['functional_gaps']=[dict(entries=[radio_ref,buck],min_um=gap,numeric_limit_is_project_assumption=True,
    scope='Whole entry bounding-box separation on either face; provisional noise isolation, not EMI proof')
    for radio_ref,gap in [('U901',2000),('U907',3000)] for buck in ['U1','U2','U4']]
d['functional_gaps'].append(dict(entries=['U910','J902'],min_um=2000,numeric_limit_is_project_assumption=True,scope='SIM/LTE feed separation; connector is not the antenna radiator'))
allmembers=set(owner)|{r['ref'] for r in d['fixed']}
assert set(fps)<=allmembers and allmembers-set(fps)=={'CAM_BODY','CAM_NECK','CAM_TAIL','J2_ASSEMBLY_SUPPORT'}
# Obsolete inherited metadata must not claim old eSIM/GNSS/firmware applicability.
for key in ['height_screen_U604','grouped_refs','group_scope','required_firmware_folder','removed_circuit_refs','changed_bias_refs','array_replacements','supervisor_height_screen']:
    d.pop(key,None)
d.update(scope='All238physical footprints required; retained mechanical/battery exclusions plus new RF/debug reserves. Necessary XY model, not complete product fit.',
    design_variant='nrf9151-full-mainboard',native_candidate_folder=str(SRC.relative_to(R)),
    released_old_fixed_refs=sorted(released),removed_old_refs=sorted(drop),new_refs=sorted(radio|debug),
    retained_entry_count=110,new_physical_ref_count=76,candidate_only_refs=[],
    native_camera_connector_corrected=True,camera_connector_height_mm=2.0,camera_connector_allowed_faces=['F'],
    camera_connector_full_cable_path_qualified=False,camera_connector_new_body=False,
    functional_scope='Preserved MCU supply/reset rules plus new module/RF/SIM/bypass pin proximity and whole-group noise separation. Distances are project assumptions; no routed impedance/PDN/thermal/EM qualification.',
    complete_height_audit=False,full_fit_proven=False,firmware_compatible=False,
    nrf_height_screen=dict(package_max_mm=1.3,solder_assumption_mm=.15,B_allowance_mm=1.4,allowed_sides=['F'],physical_test=False),
    antennas_and_full_cable_paths_reserved=False,connector_courtyards_provisional=True,
    new_ground_shadow_scope='Full opposite-face nRF9151 and LNA courtyard; conservative project reservation for return/thermal vias. Actual vias/planes/thermal result not implemented.',
    source_sha256={str(f.relative_to(R)):sha(f) for f in [BASE/'problem.json',BASE/'seed.json',SRC/'design.json',SRC/'integration.json',SRC/'rehber-nrf9151-mainboard.kicad_pcb',SRC/'validation.json',Path(__file__)]})
dump(OUT/'problem.json',d)

oldposes={r['ref']:r for r in read(BASE/'seed.json')['placements']};poses=[];empty=[]
for entry in entries:
    prior=oldposes.get(entry['ref'],dict(x=23000,y=2000,option=0))
    candidates=[]
    for index,option in enumerate(entry['options']):
        for a,b,c,z in allowed_origins(d,entry,option):
            x=min(max(prior['x'],a),c);y=min(max(prior['y'],b),z)
            candidates.append((abs(x-prior['x'])+abs(y-prior['y'])+100*(index!=prior['option']),index,x,y))
    if not candidates:empty.append(entry['ref']);continue
    _,index,x,y=min(candidates);poses.append(dict(ref=entry['ref'],option=index,x=x,y=y))
assert not empty,empty
dump(OUT/'initial-hint.json',dict(placements=poses,problem_sha256=sha(OUT/'problem.json'),
    scope='All entries included with individually allowed origins. Mutual overlap and functional constraints not satisfied; only solver hints.',
    status='UNVERIFIED_HINT',full_fit_proven=False,applied=False))
print(len(entries),'placement entries;',len(fps),'physical footprints;',len(d['functional_pairs']),'proximity rules;',len(d['functional_gaps']),'separations.')
