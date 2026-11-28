import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Small deterministic schematic writer shared by new v10 electrical sheets."""
import copy,json,uuid
from kicad_sexpr import symbol,children,child,emit
q=lambda s:json.dumps(str(s),ensure_ascii=False)
def ident(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'rehber-v10-electrical/'+s))
def box_symbol(libid,defs):
 name=libid.split(':')[1];half=(len(defs)+1)//2;h=(half+1)*1.27
 s=['symbol',libid,['pin_names',['offset','.5']],['in_bom','yes'],['on_board','yes']]
 for k,v,y in [('Reference','U',h+5),('Value',name,h+2)]:
  s.append(['property',k,v,['at','0',str(y),'0'],['effects',['font',['size','1','1']]]])
 s.append(['symbol',name+'_0_1',['rectangle',['start','-17.78',str(h)],['end','17.78',str(-h)],['stroke',['width','.254'],['type','default']],['fill',['type','background']]]])
 u=['symbol',name+'_1_1']
 for i,(n,label,kind) in enumerate(defs):
  side,row=divmod(i,half);y=(half-1)*1.27-row*2.54
  u.append(['pin',kind,'line',['at',str(-22.86 if side==0 else 22.86),str(y),'0' if side==0 else '180'],['length','5.08'],['name',label,['effects',['font',['size','.9','.9']]]],['number',str(n),['effects',['font',['size','1','1']]]]])
 s.append(u);return s

def write_sheet(path,project,rootid,sid,parts,custom,notes):
 libs={p['lib']:copy.deepcopy(custom[p['lib']] if p['lib'] in custom else symbol(p['lib'])) for p in parts}
 out=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {ident(path.stem)}) (paper "A3")',f'(title_block (title {q("REHBER / "+path.stem+" / DRAFT")}) (rev "0.10-electrical"))','(lib_symbols '+' '.join(emit(s) for s in libs.values())+')']
 for p in parts:
  x,y=p['xy'];ref=p['ref'];s=libs[p['lib']]
  pins=[pin for u in children(s,'symbol') for pin in children(u,'pin')]
  top=max(float(child(pin,'at')[2]) for pin in pins)+7
  out.append(f'(symbol (lib_id {q(p["lib"])}) (at {x} {y} 0) (unit 1) (in_bom {"no" if ref.startswith("#") or p.get("exclude_from_bom") else "yes"}) (on_board {"no" if ref.startswith("#") else "yes"}) (dnp {"yes" if p.get("dnp") else "no"}) (uuid {ident(ref)})')
  for name,value in [('Reference',ref),('Value',p['value']),('Footprint',p['footprint']),('Datasheet',p.get('source',''))]:
   px=x;py=y-top+(2.54 if name=='Value' else 0)
   if p['lib'] in ('Device:R','Device:C','Device:L','Motor:Motor_DC'):px=x-6.35;py=y+(-1.27 if name=='Reference' else 1.27)
   if ref[0]=='Y':py=y+(15.24 if name=='Value' else -15.24)
   if p['lib'].startswith('Transistor_FET:'):px=x+12.7;py=y+(-1.27 if name=='Reference' else 1.27)
   hidden=name in ('Footprint','Datasheet')
   eff='(effects (font (size 1 1))'+(' (hide yes)' if hidden else ' (justify right)' if p['lib'] in ('Device:R','Device:C','Device:L','Motor:Motor_DC') else '')+')'
   out.append(f'(property {q(name)} {q(value)} (at {px} {py} 0) {eff})')
  out.append(f'(instances (project {q(project)} (path "/{rootid}/{sid}" (reference {q(ref)}) (unit 1)))))')
  assert set(p['pins'])=={child(pin,'number')[1] for pin in pins},ref
  for pin in pins:
   n=child(pin,'number')[1];a=child(pin,'at');ang=int(a[3]);px=round(x+float(a[1]),5);py=round(y-float(a[2]),5);net=p['pins'][n]
   if net is None:out.append(f'(no_connect (at {px} {py}) (uuid {ident(ref+n+"nc")}))');continue
   dx,dy={0:(-3.81,0),180:(3.81,0),90:(0,3.81),270:(0,-3.81)}[ang];ex=round(px+dx,5);ey=round(py+dy,5)
   out.append(f'(wire (pts (xy {px} {py}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {ident(ref+n+"w")}))')
   out.append(f'(global_label {q(net)} (shape input) (at {ex} {ey} {180 if ang==0 else 0}) (effects (font (size .9 .9)) (justify {"right" if ang==0 else "left"})) (uuid {ident(ref+n+"l")}))')
 for i,note in enumerate(notes):out.append(f'(text {q(note)} (at 15 {250+i*4} 0) (effects (font (size 1 1)) (justify left)) (uuid {ident(path.stem+str(i))}))')
 out.append('(embedded_fonts no))');path.write_text('\n'.join(out)+'\n');return libs
