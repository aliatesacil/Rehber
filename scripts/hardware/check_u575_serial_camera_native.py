import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native vector/memory/BIN/HEX and explicit interface incompatibility."""
from pathlib import Path
import hashlib,json,struct,re,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-serial-camera';F=R/'firmware/stm32u575/RehberU575SerialCamera';D=R/'release/firmware/stm32u575-serial-camera';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage'
b=json.loads((O/'target-build-check.json').read_text());t=json.loads((O/'test-check.json').read_text())
for proof in [b,t]:
 for f,h in {**proof.get('source_sha256',{}),**proof.get('artifacts',{})}.items():assert sha(R/f)==h,f
elf=(D/'rehber-u575-serial-camera.elf').read_bytes();raw=(D/'rehber-u575-serial-camera.bin').read_bytes();assert elf[:7]==b'\x7fELF\x01\x01\x01'
typ,machine,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,*_=struct.unpack_from('<HHIIIIIHHHHHH',elf,16);assert typ==2 and machine==40 and flags&0x400 and entry&1 and phsize==32
flash={}
for i in range(phnum):
 pt,off,va,pa,fs,ms,pflags,align=struct.unpack_from('<IIIIIIII',elf,phoff+i*phsize)
 if pt!=1:continue
 if 0x20000000<=va<0x20030000:assert va+ms<=0x20030000
 if va==0x20040000:assert ms==524288 and fs==0
 for j,v in enumerate(elf[off:off+fs]):assert 0x08000000<=pa+j<0x081fc000 and pa+j not in flash;flash[pa+j]=v
assert max(flash)+1==0x08000000+len(raw) and len(raw)==b['binary_bytes'];assert all(raw[k-0x08000000]==v for k,v in flash.items())
sym={q.split()[2]:int(q.split()[0],16)for q in (O/'symbols.txt').read_text().splitlines()if len(q.split())==3}
sp,reset=struct.unpack_from('<II',raw);assert sp==0x20030000 and reset==entry
assert struct.unpack_from('<I',raw,(16+61)*4)[0]==sym['USART1_IRQHandler']|1
assert sym['DCMI_PSSI_IRQHandler']==sym['GPDMA1_Channel0_IRQHandler']==sym['Default_Handler']
assert sym['_camera_nodes_start']==sym['_camera_nodes_end']
assert sym['_camera_buffer_start']==sym['rehber_camera_image']==0x20040000 and sym['_camera_buffer_end']==0x200c0000
assert sym['_ebss']+4096<=sym['_estack']
for name in ['Rehber_SerialUartOpen','Rehber_SerialUartClose','Rehber_SerialUartPoll','Rehber_SerialCameraAllow','Rehber_SerialUartRegister','Rehber_SerialUartControl','Rehber_SerialUartImage','_Z23Rehber_SerialImageStorev','_Z26Rehber_SerialImageReceiverv','Rehber_InputRawRequest','Rehber_LidMove','Rehber_HealthRailsBegin','Rehber_LogicPowerBegin','Rehber_MotionBegin','OTG_FS_IRQHandler']:assert name in sym,name
assert not any('HAL_DCMI_'in k for k in sym)
hexbytes={};upper=0
for row in (D/'rehber-u575-serial-camera.hex').read_text().splitlines():
 z=bytes.fromhex(row[1:]);assert row[0]==':' and sum(z)%256==0 and len(z)==z[0]+5;addr=int.from_bytes(z[1:3],'big');kind=z[3]
 if kind==4:upper=int.from_bytes(z[4:-1],'big')<<16
 elif kind==0:
  for i,v in enumerate(z[4:-1]):assert upper+addr+i not in hexbytes;hexbytes[upper+addr+i]=v
 elif kind==1:assert z[0]==0
 elif kind==5:assert int.from_bytes(z[4:-1],'big')==entry
 else:raise AssertionError(kind)
assert hexbytes==flash
parent=F.with_name('RehberU575InputRaw');same=[];changed=[]
for p in parent.iterdir():(same if sha(p)==sha(F/p.name)else changed).append(p.name)
assert len(same)==82 and set(changed)=={'NrfHostApplication.h','main.cpp','camera_dma_hardware.cpp','camera_control_hardware.cpp','STM32U575.ld'}
xml=ET.parse(R/'hardware/v10/research/slider-feedback-circuit/netlist.xml').getroot();nets={}
for net in xml.findall('./nets/net'):
 for node in net.findall('node'):nets[node.get('ref'),node.get('pin')]=(net.get('name'),node.get('pinfunction'))
conflicts=[]
for ball,gpio,uart,legacy in [('A13','PB6','USART1_TX','CAM_D5'),('B12','PB7','USART1_RX','CAM_VSYNC')]:
 net,pin=nets['U201',ball];assert gpio==pin and legacy in net;conflicts.append({'MCU_ball':ball,'GPIO':gpio,'proposed_AF':7,'proposed_function':uart,'actual_native_v25_net':net,'rewire_required':True})
s=(F/'main.cpp').read_text();assert 'Rehber_SerialUartPoll(HAL_GetTick(),stop||cable||read)'in s and 'Rehber_SerialUartActive()||inputRaw.busy()'in s
dis=(O/'disassembly.txt').read_text();main_dis=dis.split('<main>:',1)[1].split('\n\n',1)[0];assert re.search(r'bl[^\n]*<Rehber_SerialUartPoll>',main_dis)
src=(F/'serial_uart_hardware.cpp').read_text();assert 'USART1->BRR=80' in src and 'HAL_GetTick()-2' in src and 'uint32_t(now-lastPoll)>2' in src
parent_spec=R/'hardware/v10/research/camera-serial-architecture/interface-proposal.json';q=json.loads(parent_spec.read_text());assert q['STM32_primary_document']=='DS13737 Rev10 Table27'
report={'status':'PASS_NATIVE_SERIAL_UART_MEMORY_VECTOR_BIN_HEX_SOURCE_AND_INTERFACE_CONFLICT_AUDIT','native_ARM_binary_bytes':len(raw),'UART1_IRQ_vector_index':77,'UART1_IRQHandler_strong_and_vector_matches':True,'legacy_DCMI_GPDMA0_vectors_are_Default_Handler':True,'DCMI_nodes_bytes':0,'camera_SRAM_single_buffer_bytes':524288,'RAM_static_end':hex(sym['_ebss']),'RAM_unallocated_above_static_after_minimum_heap_stack_bytes':sym['_estack']-sym['_ebss']-4096,'RAM_reserve_not_worst_case_stack_proof':True,'full_BIN_and_HEX_equal_ELF_flash_segments':True,'parent_target_files_unchanged':len(same),'parent_target_files_changed':changed,'new_target_files':len(list(F.iterdir())),'old_v25_PCB_UART_pin_conflicts':conflicts,'v25_compatible_without_rewire':False,'primary_mapping_source':q['STM32_primary_source'],'primary_mapping_document':q['STM32_primary_document'],'native_main_poll_call_source_and_disassembly_only_not_host_run':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),parent_spec,R/'hardware/v10/research/slider-feedback-circuit/netlist.xml']}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','native_ARM_binary_bytes','RAM_unallocated_above_static_after_minimum_heap_stack_bytes','v25_compatible_without_rewire']}))
