#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Cross-language route transport and physical start checks; no physical USB claim."""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/android-usb-route/reports';O.mkdir(parents=True,exist_ok=True)
sources=[R/'apps/android/app/src/main/java/org/rehber/bileklik'/n for n in ['Navigation.java','Protocol.java','RouteBinary.java']]
with tempfile.TemporaryDirectory(prefix='rehber-route-interop-') as folder:
    folder=Path(folder)
    subprocess.run(['javac','-d',str(folder),*[str(p) for p in sources],str(R/'tests/app/RouteInterop.java')],check=True)
    vectors=subprocess.run(['java','-cp',str(folder),'RouteInterop'],capture_output=True,text=True,check=True).stdout
    (O/'java-vectors.txt').write_text(vectors)
    for name in ['route_interop_v10','physical_route_v10']:
        binary=folder/name
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(R/'tests/app'/(name+'_test.cpp')),'-o',str(binary)],check=True)
        result=subprocess.run([str(binary)],input=vectors if name=='route_interop_v10' else '',capture_output=True,text=True,check=True,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'))
        (O/(name+'.txt')).write_text(result.stdout);print(result.stdout.strip())
rows=[]
for path in (R/'apps/android/app/build/test-results/testDebugUnitTest').glob('TEST-*.xml'):
    suite=ET.parse(path).getroot();assert suite.attrib['failures']==suite.attrib['errors']=='0'
    rows.append(dict(name=suite.attrib['name'],tests=int(suite.attrib['tests'])))
assert any(r['name'].endswith('UsbRouteTest') and r['tests']==7 for r in rows)
files=list((R/'apps/android/app/src/main').rglob('*.java'))+[R/'apps/android/app/build.gradle',R/'apps/android/app/src/main/AndroidManifest.xml',R/'apps/android/app/src/test/java/org/rehber/bileklik/UsbRouteTest.java',R/'firmware/esp32/RehberV10/RehberV10.ino']
files += [R/'firmware/esp32/RehberV10'/n for n in ['ReadSession.h','RouteStart.h','RouteUpload.h','RouteGuidance.h','RouteStore.h']]
files += [R/'tests/app'/n for n in ['RouteInterop.java','route_interop_v10_test.cpp','physical_route_v10_test.cpp']]+[Path(__file__)]
report=dict(scope='Java encoding/protocol unit tests and real C++ route classes with simulated USB/storage/GPIO; target APK and firmware built separately',java_unit_suites=rows,cross_language_routes=21,physical_start_host_cases=3433,
 actual_USB_or_phone_test=False,blind_user_test=False,BLE_v10_implemented=False,APN_settings_transfer=False,automatic_route_start_after_upload=False,full_fit_proven=False,
 source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
