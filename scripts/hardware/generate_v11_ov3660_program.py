#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compile selected original sensor routines to derive a fixed UXGA JPEG program."""
from pathlib import Path
import re,json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-camera-config';S=O/'sources';F=R/'firmware/stm32u575/RehberU575CameraConfig';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
meta=json.loads((O/'source-download.json').read_text());assert sha(S/'commit.json')==meta['commit_metadata_sha256']
for q in meta['files']:assert sha(R/q['file'])==q['sha256'],q['file']
x=(S/'ov3660.c').read_text();h=(S/'sensor.h').read_text();c=(S/'sensor.c').read_text()
def typedef(name):
 q=re.search(r'typedef\s+(?:enum|struct)\s*\{[^{}]*\}\s*'+name+r'\s*;',h);assert q,name;return q[0]
def function(name):
 q=re.search(r'static int '+name+r'\([^;]*?\)\s*\{',x);assert q,name;i=q.end();level=1
 while level:
  if x[i]=='{':level+=1
  elif x[i]=='}':level-=1
  i+=1
 return x[q.start():i]
selected=['read_reg','write_reg','set_reg_bits','write_regs','write_reg16','write_addr_reg','calc_sysclk','set_pll','set_ae_level','reset','set_pixformat','set_image_options','set_framesize','set_quality']
res=re.search(r'const resolution_info_t resolution\[FRAMESIZE_INVALID\] = \{.*?\n\};',c,re.S);assert res
prefix='''/* Original routines: Copyright(c)2013/2014 Ibrahim Abdelkader; declared MIT.\n * Extracted unchanged from pinned Espressif source; shim/trace by REHBER. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#define DRAM_ATTR
#define portTICK_PERIOD_MS 1
#define ESP_LOGI(tag,...) do{if(0)printf(__VA_ARGS__);}while(0)
#define ESP_LOGE(tag,...) do{if(0)printf(__VA_ARGS__);}while(0)
#define ESP_LOGD(tag,...) do{if(0)printf(__VA_ARGS__);}while(0)
#define ESP_LOGW(tag,...) do{if(0)printf(__VA_ARGS__);}while(0)
static uint8_t memory[65536];
static int SCCB_Read16(uint8_t addr,uint16_t reg){assert(addr==0x3c);printf("R %u %u\\n",reg,memory[reg]);return memory[reg];}
static int SCCB_Write16(uint8_t addr,uint16_t reg,uint8_t val){assert(addr==0x3c);memory[reg]=val;printf("W %u %u\\n",reg,val);return 0;}
static void vTaskDelay(unsigned ticks){printf("D %u\\n",ticks);}
'''
text=prefix+'\n'.join(typedef(n) for n in ['pixformat_t','framesize_t','aspect_ratio_t','ratio_settings_t','resolution_info_t'])+'''
typedef struct {uint8_t slv_addr;int xclk_freq_hz;pixformat_t pixformat;struct {framesize_t framesize;bool binning,scale,vflip,hmirror;int quality,ae_level;}status;}sensor_t;
#include "ov3660_regs.h"
#include "ov3660_settings.h"
'''+res[0]+'\n#define write_reg_bits(slv_addr,reg,mask,enable) set_reg_bits(slv_addr,reg,0,mask,enable?mask:0)\n'+'\n'.join(function(n) for n in selected)+'''
int main(void){sensor_t s={0};s.slv_addr=0x3c;s.xclk_freq_hz=20000000;s.status.vflip=s.status.hmirror=false;
 if(reset(&s)||set_pixformat(&s,PIXFORMAT_JPEG)||set_framesize(&s,FRAMESIZE_UXGA)||set_quality(&s,12))return 1;
 assert(s.status.scale&&!s.status.binning);return 0;}
'''
(S/'esp_attr.h').write_text('#pragma once\n#define DRAM_ATTR\n');oracle=O/'selected-source-oracle.c';oracle.write_text(text);exe=R/'.tools/ov3660-source-oracle'
subprocess.run(['gcc','-std=c11','-O0','-Wall','-Wextra','-Werror','-I'+str(S),str(oracle),'-o',str(exe)],check=True)
trace=subprocess.check_output([str(exe)],text=True);(O/'source-oracle-trace.txt').write_text(trace);lines=trace.splitlines();ops=[];i=0
while i<len(lines):
 q=lines[i].split()
 if q[0]=='D':ops.append(dict(kind='Delay',reg=0,value=int(q[1]),mask=0))
 elif q[0]=='W':ops.append(dict(kind='Write',reg=int(q[1]),value=int(q[2]),mask=255))
 else:
  assert q[0]=='R' and int(q[1])==0x5001 and lines[i+1].split()==['W',str(0x5001),str(int(q[2])|0x20)]
  ops.append(dict(kind='Mask',reg=0x5001,value=0x20,mask=0x20));i+=1
 i+=1
assert sum(q['kind']=='Mask' for q in ops)==1 and sum(q['kind']=='Delay' for q in ops)==3
F.mkdir(exist_ok=True)
header='''// Derived from pinned Espressif OV3660/OpenMV routines.\n// Copyright(c)2013/2014 Ibrahim Abdelkader; MIT attribution retained in sources.\n#pragma once\n#include <cstddef>\n#include <cstdint>\nnamespace rehber_v11 {\nenum class SensorOpKind:uint8_t {Write,Mask,Delay};\nstruct SensorOp {SensorOpKind kind;uint16_t reg,value;uint8_t mask;};\ninline constexpr SensorOp ov3660UxgaJpegProgram[]={\n'''
header+='\n'.join(' {SensorOpKind::%s,0x%04x,%d,0x%02x},'%(q['kind'],q['reg'],q['value'],q['mask']) for q in ops)+'\n};\ninline constexpr size_t ov3660ProgramSize=sizeof(ov3660UxgaJpegProgram)/sizeof(SensorOp);\n}\n'
(F/'Ov3660Program.h').write_text(header)
(O/'program-source-check.json').write_text(json.dumps({'status':'PROGRAM_DERIVED_FROM_COMPILED_PINNED_SENSOR_ROUTINES','commit':meta['commit'],'selected_original_functions':selected,'ops':ops,'operations':len(ops),'masked_RMW_operations':1,'delay_ms':[q['value'] for q in ops if q['kind']=='Delay'],'xclk_Hz':20000000,'width':1600,'height':1200,'JPEG_quality_parameter':12,'PLL_multiplier':30,'PLL_prediv':3,'PLL_seld5':0,'PLL_sysdiv':1,'pclk_divider':10,'calculated_SYSCLK_Hz':50000000,'calculated_PCLK_Hz':10000000,'actual_sensor_verified':False,'source_sha256':{str(p.relative_to(R)):sha(p) for p in [Path(__file__),O/'source-download.json',oracle,O/'source-oracle-trace.txt',F/'Ov3660Program.h',*S.iterdir()]}},indent=2)+'\n');print(len(ops),'ops derived; source delays nonblocking in future executor; no physical sensor proof.')
