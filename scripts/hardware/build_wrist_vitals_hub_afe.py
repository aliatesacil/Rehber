import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Two-sheet pin-level health draft; source pins verified from vendor text tables.
No footprints/regulator/control translators or completed optical system claim.
"""
from pathlib import Path
import os,json,subprocess,hashlib
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sheet_writer import box_symbol,write_sheet,ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/hub-afe-pin-draft';O.mkdir(exist_ok=True)
name='wrist-vitals-hub-afe';rootid=ident(name);afeid=ident(name+'/afe');hubid=ident(name+'/hub')
old=R/'hardware/v10/research/wrist-vitals/afe-pin-draft/wrist-vitals-afe-pin-draft.kicad_sch';s=old.read_text().replace('(project "wrist-vitals-afe-pin-draft"','(project "'+name+'"').replace('/'+ident('wrist-vitals-afe-pin-draft'),'/' +rootid+'/'+afeid);s=s.replace('No production footprint/pad geometry. Hub MAX32664C, regulator/load switch, package pinout, optics, firmware and main PCB merge remain incomplete.','Hub and I2C boundary are on health-hub.kicad_sch. Regulators, control translation, optical parts, footprints and main PCB merge remain incomplete.');(O/'health-afe.kicad_sch').write_text(s)
hub=[('1','MFIO','bidirectional','HUB_MFIO_1V8'),('2','ACCEL_CS','output','HUB_ACCEL_CS_1V8'),('3','NC','passive',None),('4','DNC','passive',None),('5','DNC','passive',None),('6','RSTN','input','HUB_RSTN_FILTERED'),('7','VSS','power_in','GND_VITALS'),('8','32KOUT','output','HUB_XOUT'),('9','32KIN','input','HUB_XIN'),('10','VSS','power_in','GND_VITALS'),('11','VDD','power_in','PPG_1V8'),('12','VCORE','power_out','HUB_VCORE_BYPASS'),('13','ACCEL_INT','input','HUB_ACCEL_INT_1V8'),('14','PPG_INT','input','AFE_INT_N'),('15','NC','passive',None),('16','DNC','passive',None),('17','DNC','passive',None),('18','PPG_CS','output','AFE_SPI_CS_N'),('19','SENSOR_SCK','output','AFE_SPI_SCLK'),('20','SENSOR_MOSI','output','AFE_SPI_MOSI'),('21','SENSOR_MISO','input','AFE_SPI_MISO'),('22','VDD','power_in','PPG_1V8'),('23','SLAVE_SDA','bidirectional','HUB_SDA_1V8'),('24','SLAVE_SCL','input','HUB_SCL_1V8'),('EP','EP_VSS','power_in','GND_VITALS')]
trans=[('1','SDA_B','bidirectional','PWR_SDA'),('2','GND','power_in','GND_VITALS'),('3','VCCA','power_in','PPG_1V8'),('4','SDA_A','bidirectional','HUB_SDA_1V8'),('5','SCL_A','bidirectional','HUB_SCL_1V8'),('6','OE','input','HUB_I2C_OE_1V8'),('7','VCCB','power_in','MCU_3V3'),('8','SCL_B','bidirectional','PWR_SCL')]
parts=[];custom={}
def add(ref,kind,value,xy,rows,source=''):
 lib='RehberVitalsHub:'+kind;custom.setdefault(lib,box_symbol(lib,[(a,b,c)for a,b,c,d in rows]));parts.append(dict(ref=ref,lib=lib,value=value,xy=xy,source=source,footprint='',exclude_from_bom=ref.startswith('#'),pins={a:d for a,b,c,d in rows}))
add('U1502','MAX32664C_TQFN_SPI','MAX32664GTGC+ / SPI profile',(160,60),hub,'https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf')
add('U1503','TCA9406_DCU','TCA9406DCUR / level boundary',(50,60),trans,'https://www.ti.com/lit/ds/symlink/tca9406.pdf')
def cap(ref,value,net,xy):add(ref,'CAP',value,xy,[('1','1','passive',net),('2','2','passive','GND_VITALS')])
for ref,value,net,xy in [('C1511','1u / VDD pin11','PPG_1V8',(55,125)),('C1512','1u / VDD pin22','PPG_1V8',(165,125)),('C1513','1u / VCORE ONLY','HUB_VCORE_BYPASS',(275,125)),('C1514','100n / RST snubber choice','HUB_RSTN_FILTERED',(55,175)),('C1515','100n / translator A','PPG_1V8',(165,175)),('C1516','100n / translator B','MCU_3V3',(275,175))]:cap(ref,value,net,xy)
for ref,value,a,b,xy in [('R1511','10R / RST snubber choice','HUB_RESET_HOST_1V8','HUB_RSTN_FILTERED',(55,220)),('R1512','4k7 / MFIO project','PPG_1V8','HUB_MFIO_1V8',(165,220)),('R1513','100k / default OE off','HUB_I2C_OE_1V8','GND_VITALS',(275,220))]:add(ref,'RES',value,xy,[('1','1','passive',a),('2','2','passive',b)])
add('Y1501','CRYSTAL','32.768kHz CL6pF / SKU TBD',(275,35),[('1','1','passive','HUB_XIN'),('2','2','passive','HUB_XOUT')])
add('#CTRL','CONTROL_PORTS','1.8V control ports UNBOUND',(275,75),[(str(i+1),v,'passive',v)for i,v in enumerate(['HUB_RESET_HOST_1V8','HUB_MFIO_1V8','HUB_I2C_OE_1V8'])])
add('#IMU','IMU_PORTS','Compatible IMU / binding TBD',(365,75),[(str(i+1),v,'passive',v)for i,v in enumerate(['HUB_ACCEL_CS_1V8','HUB_ACCEL_INT_1V8','AFE_SPI_SCLK','AFE_SPI_MOSI','AFE_SPI_MISO','PPG_1V8','GND_VITALS'])])
p=O/'health-hub.kicad_sch';write_sheet(p,name,rootid,hubid,parts,custom,['PIN DRAFT ONLY: MAX32664C 24-TQFN SPI table Rev4 p18-19. EP is a symbolic pad name until footprint mapping is verified.', 'No 3.3V direct connection to hub at1.8V. TCA9406 handles ONLY I2C. RST/MFIO/control level translation and MCU pin allocation remain UNBOUND.', 'Translator internal10k pullups combine with main-board R15/R16; bus capacitance/rise times must be checked. OE defaults low via100k.', 'VCORE has only1u bypass; NEVER connect to AFE supply. Crystal CL6pF/ESR<90k/C0<2pF requires actual part/parasitic validation.', 'RST10R/100n values are provisional pending visual reference review. IMU must match hub algorithm or host motion-feed protocol.', 'All footprints, regulators/load switching, sensor optics, firmware profile, full310PCB merge, mass and runtime remain incomplete.'])
(O/(name+'.kicad_pro')).write_text('{}\n')
root=['(kicad_sch (version 20250114) (generator "eeschema") (uuid '+rootid+') (paper "A3") (lib_symbols)']
for sid,title,file,y in [(afeid,'Optical AFE pin draft','health-afe.kicad_sch',60),(hubid,'Hub and I2C voltage boundary','health-hub.kicad_sch',130)]:
 root.append(f'(sheet (at 60 {y}) (size 120 40) (stroke (width .15) (type default)) (fill (color 0 0 0 0)) (uuid {sid}) (property "Sheetname" "{title}" (at 60 {y-1} 0) (effects (font (size 1.27 1.27)) (justify left bottom))) (property "Sheetfile" "{file}" (at 60 {y+41} 0) (effects (font (size 1.27 1.27)) (justify left top))))')
root.append('(text "PARTIAL HEALTH CIRCUIT - no PCB footprints, regulator, optical SKUs, control translators or physical test" (at 30 220 0) (effects (font (size 1.27 1.27)) (justify left)) (uuid '+ident(name+'note')+')) (embedded_fonts no))');(O/(name+'.kicad_sch')).write_text('\n'.join(root)+'\n')
contract=dict(sources=['https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf','https://www.ti.com/lit/ds/symlink/tca9406.pdf'],hub_package='24TQFN_SPI_C',hub_pins={a:dict(name=b,net=d)for a,b,c,d in hub},translator_pins={a:dict(name=b,net=d)for a,b,c,d in trans},visual_source_PDF_review_pending=True,existing_host_pullups='R15/R16->MCU_3V3;fromcurrentnativeXML',reset_MFIO_level_shift_and_host_pin_binding_pending=True,footprints_unqualified=True,physical_test=False,goal_complete=False)
(O/'pin-contract.json').write_text(json.dumps(contract,indent=2)+'\n')
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','XDG_CONFIG_HOME':'/tmp/rehber-vitals-hub-config','XDG_CACHE_HOME':'/tmp/rehber-vitals-hub-cache','XDG_DATA_HOME':'/tmp/rehber-vitals-hub-data'}
for mode,args in [('svg',['-o',str(O/'preview')]),('netlist',['--format','kicadxml','-o',str(O/'netlist.xml')])]:
 r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','sch','export',mode,*args,str(O/(name+'.kicad_sch'))],env=env,capture_output=True,text=True);(O/(mode+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
print('2-sheet hub/AFE draft exported;unbound1.8Vcontrols,notcompletecircuit.')
