import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native KiCad FUNCTIONAL sheet; numbered ports are NOT IC package pins."""
from pathlib import Path
import json,hashlib,subprocess,os
import os
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sheet_writer import box_symbol,write_sheet,ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/architecture';O.mkdir(exist_ok=True)
blocks=[('HOST',(55,45),'Existing STM32 host',['HOST_I2C_SCL','HOST_I2C_SDA','HUB_RESET_N','HUB_MFIO','VITALS_ENABLE','GND']),('HUB',(155,45),'MAX32664C candidate',['HOST_I2C_SCL','HOST_I2C_SDA','HUB_RESET_N','HUB_MFIO','AFE_SPI_SCLK','AFE_SPI_MOSI','AFE_SPI_MISO','AFE_SPI_CS_N','AFE_INT_N','IMU_MOTION','VITALS_1V8','GND']),('AFE',(270,45),'MAX86141 candidate',['AFE_SPI_SCLK','AFE_SPI_MOSI','AFE_SPI_MISO','AFE_SPI_CS_N','AFE_INT_N','LED_RED','LED_IR','LED_GREEN','PD_CHANNEL_1','PD_CHANNEL_2','VITALS_1V8','VITALS_VLED','GND']),('LED',(365,45),'External R IR G LEDs',['LED_RED','LED_IR','LED_GREEN','VITALS_VLED']),('PD',(365,105),'Two external photodiodes',['PD_CHANNEL_1','PD_CHANNEL_2','GND']),('PWR',(155,145),'Power block UNDESIGNED',['CELL','VITALS_ENABLE','VITALS_1V8','VITALS_VLED','GND']),('IMU',(55,145),'Motion source binding TBD',['IMU_MOTION','GND'])]
custom={};parts=[]
for kind,xy,value,nets in blocks:
 lib='VitalsArchitecture:'+kind;custom[lib]=box_symbol(lib,[(str(i+1),net,'passive')for i,net in enumerate(nets)])
 parts.append(dict(ref='#'+kind,lib=lib,xy=xy,value=value,footprint='',exclude_from_bom=True,pins={str(i+1):net for i,net in enumerate(nets)}))
name='wrist-vitals-functional';p=O/(name+'.kicad_sch');uid=ident(name)
write_sheet(p,name,uid,'unused',parts,custom,['FUNCTIONAL ARCHITECTURE ONLY - port numbers are NOT manufacturer IC pin numbers. No PCB footprints or production circuit.', 'MAXREFDES103 supports MAX86141 + MAX32664C + R/IR/G LEDs + two photodiodes. Optics, power, pins, firmware SKU and IMU binding remain TBD.', 'HOST bus uses existing arbiter. AFE SPI belongs to hub, not a second independent STM32 sensor driver.', 'VLED requirement 3.1..5.5V; main 1.8V. Supply/filter/decoupling design must be completed and budgeted.', 'Sensor data must pass contact/motion/quality/age gate. No accuracy or safety qualification from this sheet.'])
s=p.read_text().replace('/'+uid+'/unused','/'+uid);p.write_text(s);(O/(name+'.kicad_pro')).write_text('{}\n')
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','XDG_CONFIG_HOME':'/tmp/rehber-vitals-config','XDG_CACHE_HOME':'/tmp/rehber-vitals-cache','XDG_DATA_HOME':'/tmp/rehber-vitals-data'}
r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','sch','export','svg','-o',str(O/'preview'),str(p)],env=env,capture_output=True,text=True);(O/'export.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
(O/'check.json').write_text(json.dumps(dict(status='KICAD_FUNCTIONAL_SHEET_EXPORTED_NOT_IC_CIRCUIT',logical_blocks=len(blocks),all_blocks_off_board_and_excluded_from_BOM=True,manufacturer_pin_numbers_or_pads_not_defined=True,production_ready=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in [Path(__file__),p,O/(name+'.kicad_pro'),R/'scripts/common/kicad_sheet_writer.py']}),indent=2)+'\n');print('NativefunctionalKiCadsheet exported;7logicalblocks,NOTphysicalcircuit.')
