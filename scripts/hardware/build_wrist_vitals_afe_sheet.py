import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""AFE-only pin-level KiCad draft from ADI Rev5 pin table. Not complete wearable."""
from pathlib import Path
import os,json,subprocess,hashlib
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sheet_writer import box_symbol,write_sheet,ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/afe-pin-draft';O.mkdir(exist_ok=True)
rows=[('A1','VLED','power_in','PPG_VLED'),('A2','SCLK','input','AFE_SPI_SCLK'),('A3','SDO','output','AFE_SPI_MISO'),('A4','SDI','input','AFE_SPI_MOSI'),('A5','CSB','input','AFE_SPI_CS_N'),('B1','LED3_DRV','output','LED3_K'),('B2','INT','open_collector','AFE_INT_N'),('B3','GPIO1','bidirectional',None),('B4','GPIO2','bidirectional',None),('B5','VREF','passive','PPG_VREF'),('C1','LED2_DRV','output','LED2_K'),('C2','VDD_DIG','power_in','PPG_1V8'),('C3','GND_DIG','power_in','GND_VITALS'),('C4','GND_ANA','power_in','GND_VITALS'),('C5','PD_GND','passive','GND_VITALS'),('D1','LED1_DRV','output','LED1_K'),('D2','VDD_ANA','power_in','PPG_1V8'),('D3','PGND','power_in','GND_VITALS'),('D4','PD2_IN','input','PD2_K'),('D5','PD1_IN','input','PD1_K')]
custom={};parts=[]
def add(ref,kind,value,xy,pins,defs,physical=True,source=''):
 lib='RehberVitalsAFE:'+kind;custom.setdefault(lib,box_symbol(lib,defs));parts.append(dict(ref=ref,lib=lib,value=value,xy=xy,footprint='',source=source,exclude_from_bom=not physical,pins=pins))
url='https://www.analog.com/media/en/technical-documentation/data-sheets/MAX86140-MAX86141.pdf'
add('U1501','MAX86141ENP','MAX86141ENP+ / FOOTPRINT TBD',(120,60),{a:d for a,b,c,d in rows},[(a,b,c)for a,b,c,d in rows],source=url)
for i,(value,net,xy)in enumerate([('100n / ANA bypass','PPG_1V8',(55,135)),('10u / ANA bulk','PPG_1V8',(165,135)),('100n / DIG local - project','PPG_1V8',(275,135)),('10u / LED bypass','PPG_VLED',(55,185)),('1u / VREF bypass','PPG_VREF',(165,185))],1):
 add('C'+str(1500+i),'CAP',value,xy,{'1':net,'2':'GND_VITALS'},[('1','1','passive'),('2','2','passive')])
add('R1501','RES','10k / INT pullup - project',(285,185),{'1':'PPG_1V8','2':'AFE_INT_N'},[('1','1','passive'),('2','2','passive')])
for i,(net,xy)in enumerate([('LED1_K',(205,30)),('LED2_K',(285,30)),('LED3_K',(365,30))],1):
 add('#L'+str(i),'LED_PORT','External LED SKU TBD',xy,{'1':'PPG_VLED','2':net},[('1','ANODE_PORT','passive'),('2','CATHODE_PORT','passive')],False)
for i,xy in [(1,(285,85)),(2,(365,85))]:add('#PD'+str(i),'PD_PORT','External PD SKU TBD',xy,{'1':f'PD{i}_K','2':'GND_VITALS'},[('1','CATHODE_PORT','passive'),('2','ANODE_PORT','passive')],False)
name='wrist-vitals-afe-pin-draft';uid=ident(name);p=O/(name+'.kicad_sch')
write_sheet(p,name,uid,'standalone',parts,custom,['AFE-ONLY PIN DRAFT: U1501 ball numbers per ADI Rev5 p11-12; external LED/PD symbols are PORTS, not selected parts.', 'No production footprint/pad geometry. Hub MAX32664C, regulator/load switch, package pinout, optics, firmware and main PCB merge remain incomplete.', 'C1503 100n digital bypass and R1501 10k pullup are project choices; verify hub I/O voltage and interrupt timing. C1501 must be placed by D2.', 'PD anodes return to C5; LED return D3 must not share a narrow photodiode-return trace. Same schematic ground net does NOT qualify PCB routing.', 'Separate regulated 1.8V and VLED supplies required; LED headroom depends on actual emitters and current. Do not attach arbitrary LEDs to battery.', 'GPIO1/2 unused and marked NC. MAX86141 D4 is PD2_IN, NOT the MAX86140 NC pin. Physical ADC data does not itself provide calibrated SpO2.'])
p.write_text(p.read_text().replace('/'+uid+'/standalone','/'+uid));(O/(name+'.kicad_pro')).write_text('{}\n')
# Re-open parser and verify all20 native pin->global-label assignments at coordinates.
from kicad_sexpr import parse,child,children
root=parse(p.read_text());u=next(s for s in children(root,'symbol')if child(s,'lib_id')[1].endswith('MAX86141ENP'))
assert child(u,'on_board')[1]=='yes';lib=next(s for s in children(child(root,'lib_symbols'),'symbol')if s[1].endswith('MAX86141ENP'));pins=[q for b in children(lib,'symbol')for q in children(b,'pin')];assert len(pins)==20
assert {child(q,'number')[1]:child(q,'name')[1]for q in pins}=={a:b for a,b,c,d in rows}
labels={tuple(map(float,child(q,'at')[1:3])):q[1]for q in children(root,'global_label')};ncs={tuple(map(float,child(q,'at')[1:3]))for q in children(root,'no_connect')}
for pin in pins:
 ball=child(pin,'number')[1];a=child(pin,'at');px=120+float(a[1]);py=60-float(a[2]);net=next(d for aa,b,c,d in rows if aa==ball)
 if net is None:assert (round(px,5),round(py,5))in ncs
 else:assert labels[round(px+(-3.81 if int(a[3])==0 else 3.81),5),round(py,5)]==net
(O/'pin-contract.json').write_text(json.dumps(dict(source=url,source_revision=5,printed_pages=[11,12,88,89],pin_map={a:dict(name=b,net=d)for a,b,c,d in rows},pin_map_table_reviewed_text=True,visual_PDF_review_pending=True,native_20pin_symbol_and_label_connectivity_checked=True,physical_parts=['U1501','C1501','C1502','C1503','C1504','C1505','R1501'],generic_passives_not_orderable_BOM=True,external_LED_PD_part_selection_pending=True,main_PCB_modified=False,physical_test=False,manufacturing_ready=False,goal_complete=False),indent=2)+'\n')
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','XDG_CONFIG_HOME':'/tmp/rehber-vitals-afe-config','XDG_CACHE_HOME':'/tmp/rehber-vitals-afe-cache','XDG_DATA_HOME':'/tmp/rehber-vitals-afe-data'}
r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','sch','export','svg','-o',str(O/'preview'),str(p)],env=env,capture_output=True,text=True);(O/'export.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
print('20actualAFEballnames+nativeconnectivity verified;AFE-onlydraftexported,notcompletecircuit.')
