#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check immutable native electrical bindings and new target aliases."""
from pathlib import Path
import csv,hashlib,json,re,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-navigation';F=R/'firmware/stm32u575/RehberU575Navigation';P=B/'stm32u575-firmware-baseline'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
csvfile=B/'stm32u575-3v3-candidate/pin-allocation.csv';nf=B/'stm32u575-neighbor-release/full-candidate/netlist.xml';old=B/'nrf9151-compact-complete/full-candidate/netlist.xml'
rows=list(csv.DictReader(csvfile.open()));tree=ET.parse(nf).getroot();nets={n.get('name'):n.findall('node') for n in tree.findall('nets/net')};oldnets={n.get('name'):n.findall('node') for n in ET.parse(old).getroot().findall('nets/net')}
assert len(rows)==39 and (F/'BoardPins.h').read_bytes()==(R/'firmware/stm32u575/RehberU575Baseline/BoardPins.h').read_bytes()
header=(F/'BoardPins.h').read_text()
for row in rows:
 node=[n for n in nets[row['net']] if n.get('ref')=='U201'];assert len(node)==1 and node[0].get('pin')==row['ball'] and node[0].get('pinfunction')==row['GPIO']
 if row['GPIO']=='NRST':assert 'REHBER_MCU_EN =' not in header;continue
 gpio=re.fullmatch(r'P([A-H])(\d+)',row['GPIO']);af=row['AF'] or '255'
 assert f"REHBER_{row['net']} = {{GPIO{gpio[1]},GPIO_PIN_{gpio[2]},{af}}}" in header,row
bindings={'BB_EN':('C5','PD0','GPIO',''),'NRF_MAIN_REQ':('D8','PD4','GPIO',''),'IOX_RESET_N':('E9','PG11','GPIO',''),'NRF_MAIN_PG':('B6','PD5','GPIO',''),
 'HOST_TX':('J15','PA2','USART2_TX','7'),'HOST_RX':('H10','PA3','USART2_RX','7'),'HOST_CTS':('G11','PA0','USART2_CTS','7'),'HOST_RTS':('J13','PA1','USART2_RTS','7'),
 'PWR_SCL':('A9','PG14','I2C1_SCL','4'),'PWR_SDA':('C9','PG13','I2C1_SDA','4'),'ADC_PRE':('K12','PB0','ADC1_IN15',''),'ADC_NRF_VDD':('J11','PB1','ADC1_IN16',''),'ADC_SYS':('K10','PB2','ADC1_IN17','')}
bindings.update({'MOTOR_L_PWM':('B14','PB8','TIM4_CH3','2'),'MOTOR_R_PWM':('A15','PB9','TIM4_CH4','2')})
byname={q['net']:q for q in rows}
for name,expected in bindings.items():assert tuple(byname[name][k] for k in ['ball','GPIO','peripheral','AF'])==expected
for name,ref,pin,fun in [('BB_EN','U2','A1','EN'),('NRF_MAIN_REQ','U3','8','ON'),('HOST_TX','U905','5','A1'),('HOST_RX','U905','4','A2Y'),('HOST_RTS','U906','5','A1'),('HOST_CTS','U906','4','A2Y')]:
 for nodes in [nets[name],oldnets[name]]:assert any(n.get('ref')==ref and n.get('pin')==pin and n.get('pinfunction')==fun for n in nodes),(name,ref)
components={c.get('ref'):c for c in tree.findall('components/comp')}
for ref in ['R17','R18','R19','R20','R21','R22']:assert components[ref].findtext('value')=='47k 1%',ref
wrapper=(F/'Stm32NrfBoard.h').read_text();bsp=(F/'transport_hardware.cpp').read_text()
for token in ['NRF_BUCK_EN)return Rehber_EndpointOutput(REHBER_EP_BUCK','NRF_MAIN_REQ)return Rehber_EndpointOutput(REHBER_EP_MAIN','IOX_RESET_N)return Rehber_EndpointOutput(REHBER_EP_IOX_RESET','NrfRail::System?17','NrfRail::BeforeSwitch?15','NrfRail::Main?16']:assert token in wrapper,token
for token in ['REHBER_EP_BUCK:pin=REHBER_BB_EN','REHBER_EP_MAIN:pin=REHBER_NRF_MAIN_REQ','REHBER_EP_IOX_RESET:pin=REHBER_IOX_RESET_N','UART_HWCONTROL_RTS_CTS','ADC_RESOLUTION_14B','ADC_CLOCK_ASYNC_DIV8']:assert token in bsp,token
ll=P/'sources/hal/Inc/stm32u5xx_ll_adc.h';llt=ll.read_text();assert '#define VREFINT_CAL_ADDR' in llt and '0x0BFA07A5UL' in llt and 'LL_ADC_RESOLUTION_14B' in llt and '#define VREFINT_CAL_VREF            (3000UL)' in llt
for ref in ['R502','R504']:assert components[ref].findtext('value')=='30.1k 0.5%'
for ref in ['R502','R504']:assert any(n.get('ref')==ref and n.get('pin')=='2' for n in nets['GND'])
for ref,name in [('R501','MOTOR_L_PWM'),('R503','MOTOR_R_PWM')]:assert any(n.get('ref')==ref and n.get('pin')=='1' for n in nets[name])
copies=['NrfBoardPins.h','NrfBoardController.h','NrfModelProbe.h','NrfPositionClient.h']
for name in copies:assert (F/name).read_bytes()==(R/'firmware/esp32/RehberV11CompactTarget'/name).read_bytes(),name
files=[Path(__file__),csvfile,nf,old,ll,P/'pin-binding-check.json',*sorted(F.iterdir()),*[R/'firmware/esp32/RehberV11CompactTarget'/n for n in copies]]
d=dict(status='39_NATIVE_PINS_AND_15_NAVIGATION_PERIPHERAL_BINDINGS_PASS',pins=rows,normal_GPIO_bindings=38,hardware_NRST_not_GPIO=True,active_peripheral_bindings=bindings,
 logical_ids_are_not_STM32_ball_numbers=True,buck_enable_terminates_at_U2_EN=True,main_request_terminates_at_U3_ON=True,nominal_divider_47k_47k=True,ADC1_resolution_bits=14,factory_calibration_bits=14,
 TIM4_motor_channels=[3,4],TIM4_counter_Hz_nominal=10000,TIM4_pulse_limit_ms_nominal=220,motor_gate_pulldown_ohms=30100,register_timing_electrically_qualified=False,HAL_and_register_physical_test=False,full_firmware=False,physical_test=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'pin-binding-check.json').write_text(json.dumps(d,indent=2)+'\n');print('39 native pin-nets/15 active peripheral bindings PASS;logical aliases/47k divider/14bit calibration checked.')
