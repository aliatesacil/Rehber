import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
import re, json, os
from pathlib import Path
LIB=Path(os.environ["KICAD9_SYMBOL_DIR"])
def parse(s):
 ts=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s); stack=[]; result=[]
 for t in ts:
  if t=='(': stack.append([])
  elif t==')':
   v=stack.pop()
   if stack:stack[-1].append(v)
   else:result.append(v)
  else:stack[-1].append(json.loads(t) if t.startswith('"') else t)
 return result[0]
def emit(x):
 if isinstance(x,list):
  parts=[str(x[0])]
  for i,item in enumerate(x[1:],1):
   if not isinstance(item,list) and ((x[0] in ('symbol','name','number') and i==1) or (x[0]=='property' and i in (1,2))):parts.append(json.dumps(str(item),ensure_ascii=False))
   else:parts.append(emit(item))
  return '('+' '.join(parts)+')'
 if re.fullmatch(r'-?(?:\d+(?:\.\d+)?|\.\d+)',str(x)) or x in ('yes','no','default','background','outline','none','input','output','bidirectional','power_in','power_out','passive','no_connect','open_collector','open_emitter','tri_state','unspecified','free','line','inverted','left','right','top','bottom','center'):return str(x)
 return json.dumps(str(x),ensure_ascii=False)
def children(x,k):return [a for a in x if isinstance(a,list) and a and a[0]==k]
def child(x,k):return children(x,k)[0]
def symbol(libid):
 lib,name=libid.split(':'); source_name='SAM-M8Q' if name=='SAM-M10Q' else name; src=parse((LIB/(lib+'.kicad_sym')).read_text())
 matches=[a for a in children(src,'symbol') if a[1]==source_name]
 assert matches, libid
 s=matches[0]
 if children(s,'extends'):
  import copy
  base=copy.deepcopy(symbol(lib+':'+child(s,'extends')[1]))
  base[1]=libid
  for unit in children(base,'symbol'): unit[1]=unit[1].replace(unit[1].rsplit('_',2)[0],name,1)
  base=[a for a in base if not (isinstance(a,list) and a and a[0]=='property')]+children(s,'property')
  s=base
 if name=='SAM-M10Q':
  for unit in children(s,'symbol'):unit[1]=unit[1].replace('SAM-M8Q','SAM-M10Q')
  for prop in children(s,'property'):
   if prop[1]=='Value':prop[2]='SAM-M10Q'
   if prop[1]=='Datasheet':prop[2]='https://content.u-blox.com/sites/default/files/documents/SAM-M10Q_DataSheet_UBX-22013293.pdf'
   if prop[1]=='Description':prop[2]='SAM-M10Q GNSS antenna module; M8Q-compatible land pattern'
 s[1]=libid;return s
