import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,zipfile,math,collections,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/under-battery-health';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();names=['geometry.json','placement.json','native-check.json','stack-check.json','render-check.json','visual-check.json'];reports={n:json.loads((O/n).read_text()) for n in names};files={Path(__file__)}
parent=R/'hardware/v10/research/split-camera-main/review-manifest.json';m=json.loads(parent.read_text());count=0
for f,h in m['files'].items():
 if f in ['README.md','hardware/current-requirements.json','release/v10/completion-audit.json']:continue
 assert sha(R/f)==h,f;count+=1
ancestry={'manifest':str(parent.relative_to(R)),'SHA256':sha(parent),'verified_files':count};files.add(parent)
for report in reports.values():
 for f,h in {**report.get('source_sha256',{}),**report.get('artifacts',{})}.items():assert sha(R/f)==h,f;files.add(R/f)
files|={f for f in O.rglob('*') if f.is_file() and f.suffix not in ['.kicad_prl']}
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','QT_QPA_PLATFORM':'offscreen','KICAD9_SYMBOL_DIR':'/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols'};venv=R/'.tools/placement-python/bin/python';logs=[];render_replays=[]
def graphic_primitives(path):
 doc=E.parse(path).getroot();out=[];leaves={'path','circle','rect','line','polygon','polyline','ellipse'}
 def visit(e,style,trans):
  tag=e.tag.split('}')[-1];assert tag in leaves|{'svg','g','title','desc','defs'}
  s=dict(style);attrs={k:v for k,v in e.attrib.items() if k not in ['style','transform','id']}
  for prop in e.get('style','').split(';'):
   if ':' in prop:k,v=prop.split(':',1);s[k.strip()]=v.strip()
  # Preserve every nonidentity transform. Ignore only literal known identity.
  trans=trans+([e.get('transform')] if e.get('transform') and e.get('transform')!='translate(0 0) scale(1 1)' else [])
  if tag in leaves:
   active={k:v for k,v in s.items() if not(s.get('stroke')=='none' and k.startswith('stroke-')) and not(s.get('fill')=='none' and k.startswith('fill-'))}
   out.append(json.dumps([tag,{k:' '.join(v.split()) for k,v in attrs.items()},active,trans],sort_keys=True))
  for ch in e:visit(ch,s,trans)
 visit(doc,{},[])
 return {k:doc.get(k) for k in ['width','height','viewBox']},collections.Counter(out)
def equal(a,b):
 if isinstance(a,float) and isinstance(b,(float,int)):return math.isclose(a,b,rel_tol=0,abs_tol=1e-6)
 if type(a)!=type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
 if isinstance(a,list):return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
 return a==b
def replay(root):
 local=root/O.relative_to(R);manifest=local/'review-manifest.json'
 if manifest.exists():manifest.unlink()
 for script in ['prepare_under_battery_health.py','apply_under_battery_health.py','check_under_battery_health.py','screen_under_battery_health.py','render_under_battery_health.py']:
  python=str(venv) if script.startswith(('screen','render')) else '/usr/bin/python3'
  p=subprocess.run([python,str(root/'scripts'/_script_path(script))],cwd=root,env=env,capture_output=True,text=True,timeout=300);logs.append({'script':script,'output':p.stdout+p.stderr});assert p.returncode==0,logs[-1]
 assert json.loads((local/'geometry.json').read_text())==reports['geometry.json']
 assert json.loads((local/'native-check.json').read_text())==reports['native-check.json']
 assert equal(json.loads((local/'stack-check.json').read_text()),reports['stack-check.json'])
 f=O/'preview/health-and-stack.png';assert sha(root/f.relative_to(R))==sha(f)
 svg=O/'preview/skin-side-native.svg';a=graphic_primitives(svg);b=graphic_primitives(root/svg.relative_to(R));assert a==b
 f=O/'preview/skin-side-native.png';render_replays.append({'native_SVG_graphic_primitives_equal_order_independent':True,'primitive_count':sum(a[1].values()),'native_PNG_byte_identical':sha(root/f.relative_to(R))==sha(f),'native_original_PNG_SHA256':sha(f),'native_replayed_PNG_SHA256':sha(root/f.relative_to(R)),'stack_PNG_byte_identical':True})
with tempfile.TemporaryDirectory(prefix='rehber-health-aux-preflight-') as tmp:
 root=Path(tmp)
 for f in sorted(files):dst=root/f.relative_to(R);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
 replay(root)
manifest=O/'review-manifest.json';manifest.write_text(json.dumps({'stage':'45ref_under_battery_health_XY_and_conditional_thin_floor_stack','frozen_parent_verified':ancestry,'health44_not_yet_migrated_out_of_main338':True,'physical_test':False,'goal_complete':False,'files':{str(f.relative_to(R)):sha(f) for f in sorted(files)}},indent=2)+'\n');files.add(manifest)
archive=R/'release/rehber-batarya-alti-saglik-karti-kicad-inceleme.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for f in sorted(files):z.write(f,str(f.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-health-aux-zip-') as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(archive) as z:assert z.testzip() is None;z.extractall(root)
 for f,h in json.loads((root/manifest.relative_to(R)).read_text())['files'].items():assert sha(root/f)==h,f
 replay(root)
proof={'status':'PASS_ISOLATED_SOURCE_AND_EXACT_ZIP_NATIVE45_AND_CONDITIONAL_STACK_REPLAY','archive':str(archive.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(archive),'native_and_geometry_reports_identical':True,'stack_numeric_abs_tolerance':1e-6,'native_SVG_primitives_equal_stack_PNG_identical_native_PNG_byte_identity_not_claimed':True,'render_replays':render_replays,'render_explanation':'Native UUID-related draw order changes; graphics primitive multiset/effective paint/transform and root canvas identical. Build-time SVG title and literal identity transform ignored; disabled stroke/fill-only parameters ignored. Raster byte identity not a geometry requirement. Initial replay showed two RGB pixels differing by antialiasing.','recorded_XY_coordinates_reapplied_search_not_repeated':True,'new_native_PCB_UUID_byte_identity_not_claimed':True,'frozen_parent_verified':ancestry,'five_nominal_probes_include_nonmanifold_zero_volume_seat_contact_not_empty_clearance':True,'toolchain_and_font_external':True,'main338_not_changed':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs};out=R/'release/rehber-batarya-alti-saglik-karti-paket-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n');(O/'package-check.json').write_text(json.dumps({**{k:v for k,v in proof.items() if k!='replay_stdout'},'replay':str(out.relative_to(R)),'replay_SHA256':sha(out)},indent=2)+'\n');print(json.dumps({k:proof[k] for k in ['status','archive','ZIP_files','ZIP_SHA256']}))
