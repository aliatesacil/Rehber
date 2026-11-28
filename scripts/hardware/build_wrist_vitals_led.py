import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Five-sheet pin-level health draft; source pins verified from vendor text tables.
Control interfaces and logic LDO defined; LED switched-source candidate; footprints and optical system incomplete.
"""
from pathlib import Path
import os,json,subprocess,hashlib
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sheet_writer import box_symbol,write_sheet,ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/led-power-pin-draft';O.mkdir(exist_ok=True)
name='wrist-vitals-led-integrated';rootid=ident(name);afeid=ident(name+'/afe');hubid=ident(name+'/hub');ctrlid=ident(name+'/control');pwrid=ident(name+'/power');ledid=ident(name+'/led')
old=R/'hardware/v10/research/wrist-vitals/afe-pin-draft/wrist-vitals-afe-pin-draft.kicad_sch';s=old.read_text().replace('GND_VITALS','GND').replace('(project "wrist-vitals-afe-pin-draft"','(project "'+name+'"').replace('/'+ident('wrist-vitals-afe-pin-draft'),'/' +rootid+'/'+afeid);s=s.replace('No production footprint/pad geometry. Hub MAX32664C, regulator/load switch, package pinout, optics, firmware and main PCB merge remain incomplete.','Hub and I2C boundary are on health-hub.kicad_sch. Control interfaces are on health-control.kicad_sch. Logic LDO on health-power.kicad_sch; LED switch on health-led.kicad_sch; optics, footprints, MCU binding and main PCB merge incomplete.');(O/'health-afe.kicad_sch').write_text(s)
hub=[('1','MFIO','bidirectional','HUB_MFIO_1V8'),('2','ACCEL_CS','output','HUB_ACCEL_CS_1V8'),('3','NC','passive',None),('4','DNC','passive',None),('5','DNC','passive',None),('6','RSTN','input','HUB_RSTN_FILTERED'),('7','VSS','power_in','GND'),('8','32KOUT','output','HUB_XOUT'),('9','32KIN','input','HUB_XIN'),('10','VSS','power_in','GND'),('11','VDD','power_in','PPG_1V8'),('12','VCORE','power_out','HUB_VCORE_BYPASS'),('13','ACCEL_INT','input','HUB_ACCEL_INT_1V8'),('14','PPG_INT','input','AFE_INT_N'),('15','NC','passive',None),('16','DNC','passive',None),('17','DNC','passive',None),('18','PPG_CS','output','AFE_SPI_CS_N'),('19','SENSOR_SCK','output','AFE_SPI_SCLK'),('20','SENSOR_MOSI','output','AFE_SPI_MOSI'),('21','SENSOR_MISO','input','AFE_SPI_MISO'),('22','VDD','power_in','PPG_1V8'),('23','SLAVE_SDA','bidirectional','HUB_SDA_1V8'),('24','SLAVE_SCL','input','HUB_SCL_1V8'),('EP','EP_VSS','power_in','GND')]
trans=[('1','SDA_B','bidirectional','PWR_SDA'),('2','GND','power_in','GND'),('3','VCCA','power_in','PPG_1V8'),('4','SDA_A','bidirectional','HUB_SDA_1V8'),('5','SCL_A','bidirectional','HUB_SCL_1V8'),('6','OE','input','VITALS_IO_ENABLE_3V3'),('7','VCCB','power_in','MCU_3V3'),('8','SCL_B','bidirectional','PWR_SCL')]
parts=[];custom={}
def add(ref,kind,value,xy,rows,source=''):
 lib='RehberVitalsHub:'+kind;custom.setdefault(lib,box_symbol(lib,[(a,b,c)for a,b,c,d in rows]));parts.append(dict(ref=ref,lib=lib,value=value,xy=xy,source=source,footprint='',exclude_from_bom=ref.startswith('#'),pins={a:d for a,b,c,d in rows}))
add('U1502','MAX32664C_TQFN_SPI','MAX32664GTGC+ / SPI profile',(160,60),hub,'https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf')
add('U1503','TCA9406_DCU','TCA9406DCUR / level boundary',(50,60),trans,'https://www.ti.com/lit/ds/symlink/tca9406.pdf')
def cap(ref,value,net,xy):add(ref,'CAP',value,xy,[('1','1','passive',net),('2','2','passive','GND')])
for ref,value,net,xy in [('C1511','1u / VDD pin11','PPG_1V8',(55,125)),('C1512','1u / VDD pin22','PPG_1V8',(165,125)),('C1513','1u / VCORE ONLY','HUB_VCORE_BYPASS',(275,125)),('C1514','100n / RST snubber choice','HUB_RSTN_FILTERED',(55,175)),('C1515','100n / translator A','PPG_1V8',(165,175)),('C1516','100n / translator B','MCU_3V3',(275,175))]:cap(ref,value,net,xy)
for ref,value,a,b,xy in [('R1511','100R / RST RC provisional','HUB_RST_DRAIN','HUB_RSTN_FILTERED',(55,220)),('R1512','100k / MFIO boot pull choice','PPG_1V8','HUB_MFIO_1V8',(165,220)),('R1513','100k / default OE off','VITALS_IO_ENABLE_3V3','GND',(275,220))]:add(ref,'RES',value,xy,[('1','1','passive',a),('2','2','passive',b)])
add('Y1501','CRYSTAL','32.768kHz CL6pF / SKU TBD',(275,35),[('1','1','passive','HUB_XIN'),('2','2','passive','HUB_XOUT')])
add('#CTRL','CONTROL_PORTS','1.8V control ports UNBOUND',(275,75),[(str(i+1),v,'passive',v)for i,v in enumerate(['HUB_RST_DRAIN','HUB_MFIO_1V8','VITALS_IO_ENABLE_3V3'])])
add('#IMU','IMU_PORTS','Compatible IMU / binding TBD',(365,75),[(str(i+1),v,'passive',v)for i,v in enumerate(['HUB_ACCEL_CS_1V8','HUB_ACCEL_INT_1V8','AFE_SPI_SCLK','AFE_SPI_MOSI','AFE_SPI_MISO','PPG_1V8','GND'])])
parts=[p for p in parts if p['ref']!='#CTRL']
p=O/'health-hub.kicad_sch';write_sheet(p,name,rootid,hubid,parts,custom,['PIN DRAFT ONLY: MAX32664C 24-TQFN SPI table Rev4 p18-19. EP is a symbolic pad name until footprint mapping is verified.', 'No 3.3V direct connection to hub at1.8V. TCA9406 handles I2C. RST/MFIO level interfaces on health-control.kicad_sch; actual MCU pin allocation remains proposed.', 'Translator internal10k pullups combine with main-board R15/R16; bus capacitance/rise times must be checked. OE defaults low via100k.', 'VCORE has only1u bypass; NEVER connect to AFE supply. Crystal CL6pF/ESR<90k/C0<2pF requires actual part/parasitic validation.', 'RST100R/100n values are provisional; buffer/current/timing qualification pending. IMU must match hub algorithm or host motion-feed protocol.', 'Logic LDO on health-power.kicad_sch. LED source candidate on health-led.kicad_sch; footprints, optics, firmware, full310PCB merge, mass and runtime incomplete.'])
# Control voltage interfaces; leave baseMCUproject unchanged.
control_trans=[('1','B2','bidirectional','VITALS_MFIO_3V3'),('2','GND','power_in','GND'),('3','VCCA','power_in','PPG_1V8'),('4','A2','bidirectional','HUB_MFIO_1V8'),('5','A1','bidirectional',None),('6','OE','input','VITALS_IO_ENABLE_3V3'),('7','VCCB','power_in','MCU_3V3'),('8','B1','bidirectional',None)]
reset_buffer=[('1','NC','passive',None),('2','A','input','VITALS_RESET_RELEASE_3V3'),('3','GND','power_in','GND'),('4','Y','open_collector','HUB_RST_DRAIN'),('5','VCC','power_in','MCU_3V3')]
parts=[];custom={}
add('U1504','TXS0102_DCU','TXS0102DCUR / MFIO only',(165,65),control_trans,'https://www.ti.com/lit/gpn/TXS0102')
add('U1505','LVC1G07_DCK','SN74LVC1G07DCKR / RESET',(55,65),reset_buffer,'https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf')
for ref,net,xy in [('C1517','PPG_1V8',(55,135)),('C1518','MCU_3V3',(165,135)),('C1519','MCU_3V3',(275,135))]:cap(ref,'100n / local bypass',net,xy)
add('R1514','RES','100k / reset asserted at boot',(55,190),[('1','1','passive','VITALS_RESET_RELEASE_3V3'),('2','2','passive','GND')])
add('#HOSTGPIO','HOST_GPIO','Proposed PE7 PE8 PE9 - NOT APPLIED',(300,65),[('1','PE7_H8_RESET','passive','VITALS_RESET_RELEASE_3V3'),('2','PE8_J9_MFIO','passive','VITALS_MFIO_3V3'),('3','PE9_K8_ENABLE','passive','VITALS_IO_ENABLE_3V3')])
write_sheet(O/'health-control.kicad_sch',name,rootid,ctrlid,parts,custom,['CONTROL DRAFT: TXS0102 DCU pinout differs from DQE. B2=pin1,A2=pin4; A1/B1 unused. MFIO host must release before sampling.', 'Reset buffer is open drain:3.3V input does NOT drive3.3V into hub. R1511=100R/C1514=100n are provisional RC values.', 'OE input thresholds referenced to1.8V; TXS recommended OE high range permits3.3V (RevL table5.3). Shared100k pulldown on hub sheet.', 'PE7/H8,PE8/J9,PE9/K8 are PROPOSED NC pins,not applied to main PCB or firmware. Verify pullup/rail states and all bus owners.', 'Keep enableLOW until bothsupplies stable. Assert reset,prepare MFIO mode,release reset,then honor vendor boot/handshake timing.', 'Pin connectivity does not qualify capacitive load,edge accelerator contention,reset filtering,noise,backpower or physical performance.'])
# Independent logic supply, not shared with switched camera/GNSS/SIM rails.
ldo=[('1','OUT','power_out','PPG_1V8'),('2','GND','power_in','GND'),('3','EN','input','VITALS_LOGIC_EN_3V3'),('4','IN','power_in','MCU_3V3'),('5','THERMAL_PAD','passive','GND')]
parts=[];custom={}
add('U1506','TPS7A2018_DQN','TPS7A2018PDQNR / logic 1.8V',(90,65),ldo,'https://www.ti.com/lit/ds/symlink/tps7a20.pdf')
cap('C1520','2.2u nominal / input; effective >=0.47u','MCU_3V3',(65,135))
cap('C1521','2.2u nominal / output; effective >=0.47u','PPG_1V8',(220,135))
add('#POWERGPIO','POWER_GPIO','Proposed PE10 J7 - NOT APPLIED',(240,65),[('1','PE10_J7_LOGIC_EN','passive','VITALS_LOGIC_EN_3V3')])
write_sheet(O/'health-power.kicad_sch',name,rootid,pwrid,parts,custom,[
 'LOGIC SUPPLY DRAFT: TPS7A2018PDQNR DQN pins1=OUT,2=GND,3=EN,4=IN,5=thermal pad grounded. Datasheet RevH p4-7.',
 'EN internal smart500k pulldown defaults OFF. PE10/J7 is a proposed unused pin; NOT applied to main MCU or firmware.',
 'MCU_3V3 supply capacity/transients remain unqualified. Do NOT tie PPG_1V8 to CAM_DOVDD, LNA_1V8, or SIM_1V8.',
 'At nominal1.8V choose input >=2.3V for low-output accuracy condition. DQN1.8V tolerance +/-30mV is specified at Iout1..300mA.',
 'CIN effective >=0.47u recommended; total COUT effective0.47..200u for stability. DC bias/tolerance/ESR and exact cap SKUs pending.',
 'Enable logic first with IO translators disabled/reset asserted; verify rail, then follow hub boot protocol. No fixed timer is physical rail proof.',
 'Shutdown: finish/abort protocol, disable translators, assert reset, then remove logic supply. SPI/IMU backpower paths need qualification.',
 'LED switch candidate on health-led.kicad_sch. Shared rail owner/current budget and optical compliance remain incomplete.',
 'GND now uses main board net name; route LED pulse return away from photodiode/analog return. Physical routing not completed.',
 'No footprint/fullPCB merge, measured noise/thermal/rail sequencing/current/runtime or medical performance claim.'
])
# Keep ten power notes above A3 title block and page edge.
power_sheet=O/'health-power.kicad_sch'
power_text=power_sheet.read_text()
for i in range(10):power_text=power_text.replace('(at 15 '+str(250+i*4)+' 0)', '(at 15 '+str(210+i*4)+' 0)')
power_sheet.write_text(power_text)
# Candidate LED source reuses PRE_3V8 before modem load switch; shared owner still required.
led_switch=[('A1','VOUT','power_out','PPG_VLED'),('A2','VIN','power_in','PRE_3V8'),('B1','GND','power_in','GND'),('B2','ON','input','VITALS_LED_EN_3V3')]
parts=[];custom={}
add('U1507','TPS22916C_YFP','TPS22916CYFPR / LED switch',(90,65),led_switch,'https://www.ti.com/lit/ds/symlink/tps22916.pdf')
cap('C1522','1u / local switch input','PRE_3V8',(70,135))
cap('C1523','100n / local LED supply','PPG_VLED',(220,135))
add('#LEDGPIO','LED_GPIO','Proposed PE3 C15 - NOT APPLIED',(240,65),[('1','PE3_C15_LED_EN','passive','VITALS_LED_EN_3V3')])
write_sheet(O/'health-led.kicad_sch',name,rootid,ledid,parts,custom,[
 'LED SOURCE CANDIDATE: TPS22916CYFPR YFP balls A1=OUT,A2=IN,B1=GND,B2=ON. Slow active-high C with output discharge.',
 'Uses PRE_3V8 before modem switch U3. No extra converter/inductor added. Main U2 and shared firmware NOT modified.',
 'PE3/C15 is proposed NC GPIO, NOT applied. Internal smart pulldown defaults OFF; initialize GPIO LOW before rail start.',
 'Shared PRE rail must stay acquired while LED switch is ON. Existing modem stop removes PRE; shared ownership still unimplemented.',
 'Program/read back converter3.8V; verify fresh calibrated PRE rail before LED enable. Do NOT assume net name guarantees voltage.',
 'Quiesce AFE LED pulses before shutdown; switch OFF before releasing PRE lease. Rail loss invalidates all sensor results.',
 'C1504 existing10u plus C1523 local100n are downstream. Existing main PRE bank67.1u nominal; actual bias/ESR/inrush need qualification.',
 'Not current limited. No LED current profile, optical compliance, simultaneous LTE/LED budget or thermal/ripple qualification yet.',
 'Avoid LED return currents in photodiode return. No footprint/PCB merge/real sensor test;57.4g prior budget excludes health parts.'
])
led_sheet=O/'health-led.kicad_sch';txt=led_sheet.read_text()
for i in range(9):txt=txt.replace('(at 15 '+str(250+i*4)+' 0)', '(at 15 '+str(210+i*4)+' 0)')
led_sheet.write_text(txt)
(O/(name+'.kicad_pro')).write_text('{}\n')
root=['(kicad_sch (version 20250114) (generator "eeschema") (uuid '+rootid+') (paper "A3") (lib_symbols)']
for sid,title,file,y in [(afeid,'Optical AFE pin draft','health-afe.kicad_sch',20),(hubid,'Hub and I2C voltage boundary','health-hub.kicad_sch',65),(ctrlid,'Control voltage interfaces','health-control.kicad_sch',110),(pwrid,'Logic supply','health-power.kicad_sch',155),(ledid,'LED source - shared owner pending','health-led.kicad_sch',200)]:
 root.append(f'(sheet (at 60 {y}) (size 120 32) (stroke (width .15) (type default)) (fill (color 0 0 0 0)) (uuid {sid}) (property "Sheetname" "{title}" (at 60 {y-1} 0) (effects (font (size 1.27 1.27)) (justify left bottom))) (property "Sheetfile" "{file}" (at 60 {y+33} 0) (effects (font (size 1.27 1.27)) (justify left top))))')
root.append('(text "PARTIAL HEALTH CIRCUIT - no footprints, shared rail owner, optical SKUs, applied MCU GPIOs or physical test" (at 30 250 0) (effects (font (size 1.27 1.27)) (justify left)) (uuid '+ident(name+'note')+')) (embedded_fonts no))');(O/(name+'.kicad_sch')).write_text('\n'.join(root)+'\n')
contract=dict(LED_switch_pins={a:dict(name=b,net=d)for a,b,c,d in led_switch},LED_switch_source='https://www.ti.com/lit/ds/symlink/tps22916.pdf',shared_PRE_rail_ownership_unimplemented=True,logic_LDO_pins={a:dict(name=b,net=d)for a,b,c,d in ldo},logic_LDO_source='https://www.ti.com/lit/ds/symlink/tps7a20.pdf',LED_supply_unpowered=False,LED_source_candidate_not_qualified=True,logic_regulator_added_not_qualified=True,sources=['https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf','https://www.ti.com/lit/ds/symlink/tca9406.pdf','https://www.ti.com/lit/gpn/TXS0102','https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf'],hub_package='24TQFN_SPI_C',hub_pins={a:dict(name=b,net=d)for a,b,c,d in hub},translator_pins={a:dict(name=b,net=d)for a,b,c,d in trans},control_translator_pins={a:dict(name=b,net=d)for a,b,c,d in control_trans},reset_buffer_pins={a:dict(name=b,net=d)for a,b,c,d in reset_buffer},visual_source_PDF_review_pending=True,existing_host_pullups='R15/R16->MCU_3V3;fromcurrentnativeXML',reset_MFIO_level_shift_defined_but_host_pin_binding_pending=True,footprints_unqualified=True,physical_test=False,goal_complete=False)
(O/'pin-contract.json').write_text(json.dumps(contract,indent=2)+'\n')
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','XDG_CONFIG_HOME':'/tmp/rehber-vitals-hub-config','XDG_CACHE_HOME':'/tmp/rehber-vitals-hub-cache','XDG_DATA_HOME':'/tmp/rehber-vitals-hub-data'}
for mode,args in [('svg',['-o',str(O/'preview')]),('netlist',['--format','kicadxml','-o',str(O/'netlist.xml')])]:
 r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','sch','export',mode,*args,str(O/(name+'.kicad_sch'))],env=env,capture_output=True,text=True);(O/(mode+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
print('5-sheet LED-source draft exported;MCU GPIOs proposed only;notcompletecircuit.')
