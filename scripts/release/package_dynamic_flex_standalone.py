import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Add missing transitive CAD sources without editing the frozen v23 review."""
from pathlib import Path
import hashlib,json,re,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/dynamic-flex-spiral';M=R/'mechanical/v23-dynamic-flex';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=O/'review-manifest.json';manifest=json.loads(old.read_text());files={R/f for f in manifest['files']}|{old,Path(__file__)}
for f,h in manifest['files'].items():assert sha(R/f)==h,f
queue=[M/n for n in ['rehber_dynamic_flex.scad','assembly-ported.scad','carrier-port.scad','probe.scad']];seen=set();extra=set()
while queue:
 p=queue.pop().resolve()
 if p in seen:continue
 seen.add(p);assert p.exists()and p.is_relative_to(R),p
 if p not in files:extra.add(p);files.add(p)
 source=p.read_text()
 names=re.findall(r'^\s*(?:include|use)\s*<([^>]+)>',source,re.M)+re.findall(r'import\("([^\"]+)"',source)
 for name in names:
  q=(p.parent/name).resolve();assert q.exists()and q.is_relative_to(R),(p,name)
  if q not in files:extra.add(q);files.add(q)
  if q.suffix=='.scad':queue.append(q)
mp=R/'release/rehber-spiral-kamera-standalone-manifest.json';zpath=R/'release/rehber-spiral-kamera-baglantisi-portu-standalone.zip';assert not mp.exists()and not zpath.exists()
d={'stage':'v23-review-standalone-delivery-dependency-supplement','original_review_manifest':str(old.relative_to(R)),'original_review_manifest_SHA256':sha(old),'original_review_sources_and_results_unchanged':True,'transitive_CAD_sources_traversed':len(seen),'additional_transitive_dependencies':[str(p.relative_to(R))for p in sorted(extra)],'reason':'Original review archive omitted v11/battery_flex.scad included by legacy components.scad; numerical meshes unchanged.','physical_test':False,'goal_complete':False,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}}
mp.write_text(json.dumps(d,indent=2)+'\n');files.add(mp)
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
print(zpath,len(files),sha(zpath),d['additional_transitive_dependencies'])
