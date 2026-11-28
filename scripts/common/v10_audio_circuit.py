import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""MAX98357A I2S speech amplifier and actual spring-contact speaker lands."""
from kicad_sheet_writer import box_symbol,q
from v10_gnss_circuit import footprint

DATASHEET='https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf?isDownload=true'
LAND='https://mds.analog.com/api/public/content/90-0031.pdf'
SPEAKER='https://www.sameskydevices.com/product/resource/cms-150803-088s-x8.pdf'

def extend(parts,custom,out):
 fp=out/'footprints/RehberAudio.pretty';fp.mkdir(parents=True,exist_ok=True)
 # 90-0031 Rev C: .8x.3 lands, 2.85 row-centre span, .5 pitch, EP1.23.
 pads=[]
 for n in range(1,17):
  side,k=divmod(n-1,4)
  x,y,w,h=[(-1.425,-.75+k*.5,.8,.3),(-.75+k*.5,1.425,.3,.8),
           (1.425,.75-k*.5,.8,.3),(.75-k*.5,-1.425,.3,.8)][side]
  pads.append((n,x,y,w,h))
 name='MAX98357_T1633_4_EP1p23'
 footprint(fp,name,3,3,pads,'Analog Devices 90-0031 Rev C / T1633+4; body max height .8mm; EP thermal plane/vias and stencil require assembly review.')
 raw=(fp/(name+'.kicad_mod')).read_text().rsplit(')',1)[0]
 raw+='(pad "17" smd rect (at 0 0) (size 1.23 1.23) (layers "F.Cu" "F.Mask") (solder_mask_margin .025))\n'
 raw+='(pad "" smd rect (at 0 0) (size 1 1) (layers "F.Paste"))\n)\n'
 (fp/(name+'.kicad_mod')).write_text(raw)
 # Speaker contact pads are plated compression contacts, not reflow lands.
 # Drawing p2 top view rotated90deg: centres±6.95, y3.09; each2x2.
 name='SameSky_CMS150803_088S_X8_CONTACTS'
 footprint(fp,name,16.4,8.6,[(1,-6.95,3.09,2,2),(2,6.95,3.09,2,2)],'Same Sky 2024-09-11 p2 recommended PCB top view, rotated90deg. 2x2 spring-contact lands. No paste; finish/preload/retention and polarity orientation to validate.')
 raw=(fp/(name+'.kicad_mod')).read_text().replace('(layers "F.Cu" "F.Paste" "F.Mask")','(layers "F.Cu" "F.Mask")')
 # Fab body uses maximum15.2x8.2; courtyard already accommodates contact lands.
 raw=raw.replace('(fp_rect (start -8.2 -4.3) (end 8.2 4.3)','(fp_rect (start -7.6 -4.1) (end 7.6 4.1)',1)
 (fp/(name+'.kicad_mod')).write_text(raw)
 defs=[(1,'DIN','input'),(2,'GAIN_SLOT','input'),(3,'GND','power_in'),(4,'SD_MODE','input'),
       (5,'NC','no_connect'),(6,'NC','no_connect'),(7,'VDD','power_in'),(8,'VDD','power_in'),
       (9,'OUTP','output'),(10,'OUTN','output'),(11,'GND','power_in'),(12,'NC','no_connect'),
       (13,'NC','no_connect'),(14,'LRCLK','input'),(15,'GND','power_in'),(16,'BCLK','input'),(17,'EP','passive')]
 custom['RehberAudio:MAX98357A_TQFN']=box_symbol('RehberAudio:MAX98357A_TQFN',defs)
 def add(ref,val,lib,foot,pins,note='',source=''):
  parts.append(dict(ref=ref,value=val,lib=lib,footprint=foot,pins={str(k):v for k,v in pins.items()},group='audio_speech',note=note,dnp=False,source=source))
 add('U401','MAX98357AETE+T','RehberAudio:MAX98357A_TQFN','RehberAudio:MAX98357_T1633_4_EP1p23',
     {1:'AUDIO_DIN',2:'AUDIO_GAIN',3:'GND',4:'AUDIO_SD',5:None,6:None,7:'SYS',8:'SYS',9:'SPK_P',10:'SPK_N',11:'GND',12:None,13:None,14:'AUDIO_LRCLK',15:'GND',16:'AUDIO_BCLK',17:'GND'},
     'SYS supply2.5..5.5V required. I2S A variant, left channel,3dB gain. SD low for shutdown; no switched MCU3V3 audio load.',DATASHEET)
 add('C401','10uF 10V X5R','Device:C','Capacitor_SMD:C_0603_1608Metric',{1:'SYS',2:'GND'},'At VDD7/8; effective capacitance under bias must be checked')
 add('C402','100nF 10V','Device:C','Capacitor_SMD:C_0402_1005Metric',{1:'SYS',2:'GND'},'At VDD7/8, short ground return')
 for ref,value,a,b,note in [
  ('R401','2k','AMP_EN','AUDIO_SD','SD series resistance per datasheet when VDD may be below3.3V logic; existing R107100k pulls AMP_EN low on reset'),
  ('R402','100k 1%','SYS','AUDIO_GAIN','3dB gain per table8; not TDM'),
  ('R403','33R','I2S_BCLK','AUDIO_BCLK','Place near MCU; validate edge rate'),
  ('R404','33R','I2S_LRCLK','AUDIO_LRCLK','Place near MCU'),
  ('R405','33R','I2S_DOUT','AUDIO_DIN','Place near MCU')]:
  add(ref,value,'Device:R','Resistor_SMD:R_0402_1005Metric',{1:a,2:b},note)
 add('LS401','CMS-150803-088S-X8','Device:Speaker','RehberAudio:SameSky_CMS150803_088S_X8_CONTACTS',{1:'SPK_P',2:'SPK_N'},
     '8ohm/.8W speaker,1.5g. BOTH terminals driven; neither is ground. No paste. Acoustic enclosure, spring preload and polarity orientation unqualified.',SPEAKER)
 return ['audio_speech']
