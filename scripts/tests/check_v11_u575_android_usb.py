#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Private Android APK/unit suites and real Java-to-C++ USB service interactions."""
from pathlib import Path
import hashlib,json,subprocess,os,shutil,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-usb-cdc';A=R/'apps/android-u575-private-delivery';J=A/'app/src/main/java/org/rehber/bileklik';W=R/'.tools/build-u575-usb-interop';W.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
java=R/'.tools/java/usr/lib/jvm/java-21-openjdk-amd64/bin';peer=W/'peer'
subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-g','-fsanitize=address,undefined',str(R/'tests/stm32u575/u575_usb_route_peer.cpp'),'-o',str(peer)],check=True)
sources=[J/(n+'.java') for n in ['Navigation','RouteBinary','Protocol','CellularSettingsBinary','UsbRouteTransfer']]+[R/'tests/app/U575UsbInterop.java']
subprocess.run([str(java/'javac'),'-d',str(W),*[str(p) for p in sources]],check=True)
r=subprocess.run([str(java/'java'),'-cp',str(W),'U575UsbInterop',str(peer)],env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'),capture_output=True,text=True)
assert r.returncode==0 and not r.stderr,(r.stdout,r.stderr)
assert '15 actual Java sender -> C++ USB service/journal interactions' in r.stdout
(O/'java-cpp-usb-interop.log').write_text(r.stdout)
suites=[]
for p in sorted((A/'app/build/test-results/testDebugUnitTest').glob('TEST-*.xml')):
 s=ET.parse(p).getroot();assert s.attrib['errors']==s.attrib['failures']=='0';suites.append(dict(name=s.attrib['name'],tests=int(s.attrib['tests'])) )
assert sum(s['tests'] for s in suites)==23 and any(s['name'].endswith('UsbDeviceProfileTest') for s in suites)
apk=A/'app/build/outputs/apk/debug/app-debug.apk';assert apk.is_file()
dest=R/'release/firmware/android-u575-private';dest.mkdir(exist_ok=True);target=dest/'rehber-u575-private-usb-debug.apk';shutil.copy2(apk,target)
build=(A/'app/build.gradle').read_text();assert "applicationId 'org.rehber.bileklik.u575private'" in build
assert 'UsbDeviceProfile.accepts' in (J/'UsbRouteLink.java').read_text() and 'io.nowMs() + 350' in (J/'UsbRouteTransfer.java').read_text()
assert 'Telefonsuz yazı okumayı kur' not in (J/'MainActivity.java').read_text() and '.CellularSetupActivity' not in (A/'app/src/main/AndroidManifest.xml').read_text()
files=[Path(__file__),A/'README.md',R/'tests/app/U575UsbInterop.java',R/'tests/stm32u575/u575_usb_route_peer.cpp',R/'tests/stm32u575/u575_flash_fixture.h',O/'java-cpp-usb-interop.log',target,*sources]
files += [p for p in A.rglob('*') if p.is_file() and (p.relative_to(A).parts[0]=='gradle' or 'src' in p.relative_to(A).parts or p.name in ['build.gradle','settings.gradle','gradle.properties','gradlew','gradlew.bat'])]
files += sorted((A/'app/build/test-results/testDebugUnitTest').glob('TEST-*.xml'))
d=dict(status='PRIVATE_ANDROID_APK_23_UNIT_TESTS_AND_15_JAVA_CPP_INTERACTIONS_PASS',application_ID='org.rehber.bileklik.u575private',version='0.5-u575-private-usb-prototype',APK_bytes=target.stat().st_size,unit_suites=suites,unit_tests=23,actual_Java_to_CPP_source_interactions=15,private_test_VID_PID='1209:0001',product_distributable=False,old_Android_source_modified=False,USB_initial_drain_ms=350,firmware_quiet_ms=300,cellular_config_ui_disabled=True,physical_Android_or_USB_test=False,complete_firmware=False,full_fit_proven=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'android-private-check.json').write_text(json.dumps(d,indent=2)+'\n');print(r.stdout.strip());print('Private debug APK built;',sum(s['tests'] for s in suites),'unit tests;no physical Android/USB test.')
