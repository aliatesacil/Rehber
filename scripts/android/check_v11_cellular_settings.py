#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""RCF1 interoperability, host-test evidence and public target/APK consistency."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,tempfile,xml.etree.ElementTree as ET
from public_pico1_firmware import verify_public_pico1
R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/android-cellular-settings/reports';O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
java=R/'apps/android/app/src/main/java/org/rehber/bileklik'
with tempfile.TemporaryDirectory(prefix='rehber-settings-interop-') as tmp:
    tmp=Path(tmp)
    subprocess.run(['javac','-d',str(tmp),str(java/'CellularSettingsBinary.java'),str(R/'tests/app/SettingsInterop.java')],check=True)
    vectors=subprocess.run(['java','-cp',str(tmp),'SettingsInterop'],capture_output=True,text=True,check=True).stdout
    # These vectors contain synthetic tokens only; never dump real provisioning data.
    binary=tmp/'interop'
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(R/'tests/app/settings_interop_v10_test.cpp'),'-o',str(binary)],check=True)
    result=subprocess.run([str(binary)],input=vectors,capture_output=True,text=True,check=True,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'))
    (O/'interop.txt').write_text(result.stdout)
    assert result.stdout.startswith('13 ');print(result.stdout.strip())
host=R/'hardware/v10/electrical/reports/cellular-settings-test.txt'
assert host.read_text().startswith('888 ')
shutil.copyfile(host,O/'storage-upload.txt')
rows=[]
for path in sorted((R/'apps/android/app/build/test-results/testDebugUnitTest').glob('TEST-*.xml')):
    suite=ET.parse(path).getroot()
    assert suite.attrib['failures']==suite.attrib['errors']==suite.attrib['skipped']=='0'
    rows.append(dict(name=suite.attrib['name'],tests=int(suite.attrib['tests'])))
    shutil.copyfile(path,O/path.name)
assert {r['name'].split('.')[-1]:r['tests'] for r in rows}=={'CellularSettingsTest':8,'UsbRouteTest':7,'NavigationTest':7}
lint=R/'apps/android/app/build/reports/lint-results-debug.txt'
errors,warnings=map(int,re.search(r'(\d+) errors, (\d+) warnings',lint.read_text()).groups())
assert errors==0
shutil.copyfile(lint,O/'android-lint.txt')
apk=R/'release/rehber-debug.apk'
assert apk.read_bytes()==(R/'apps/android/app/build/outputs/apk/debug/app-debug.apk').read_bytes()
verify_public_pico1(R)
paths=[R/'hardware/v10/electrical/reports/target-build.json']+[R/f'hardware/v10/research/{c}/firmware/reports/target-build.json' for c in ['pico1-candidate','audio-wlp-candidate','camera3660-coherent-candidate']]
profiles=[]
for path in paths:
    data=json.loads(path.read_text());assert data['passed'] and not data['private_config_present']
    for name in ['CellularSettings.h','Esp32CellularSettings.h','RehberV10.ino']:
        key='firmware/esp32/RehberV10/'+name;assert data['sha256'][key]==sha(R/key)
    for name,digest in data['sha256'].items():
        if name.startswith(('firmware/esp32/RehberV10/','release/firmware/')):assert sha(R/name)==digest,name
    variant='v10' if path==paths[0] else ['pico1-n8r2','pico1-wlp-audio6','pico1-wlp-ov3660-experimental'][paths.index(path)-1]
    folder=R/'release/firmware'/variant
    linkmap=(folder/'RehberV10.ino.map').read_text()
    assert all(s in linkmap for s in ['Esp32CellularSettings','CellularSettingsStore','settingsUpload'])
    image=(folder/'RehberV10.ino.bin').read_bytes()
    assert b'REHBER-V10-CONFIG/1 MAX=4366' in image and b'OK-V10-CONFIG1 %08lX' in image
    log=(path.parent/'target-build.log').read_text()
    profiles.append(dict(variant=variant,report=str(path.relative_to(R)),flash_bytes=int(re.search(r'Sketch uses (\d+) bytes',log).group(1)),static_RAM_bytes=int(re.search(r'Global variables use (\d+) bytes',log).group(1))))
files=[Path(__file__),R/'scripts/hardware/build_v10_firmware.sh',host,apk]+paths
files+=list(java.glob('*.java'))+list((R/'apps/android/app/src/test').rglob('*'))
files+=[R/'apps/android/app/build.gradle',R/'apps/android/app/src/main/AndroidManifest.xml']
files+=[R/'tests/app'/n for n in ['SettingsInterop.java','settings_interop_v10_test.cpp','cellular_settings_v10_test.cpp']]
files+=list((R/'firmware/esp32/RehberV10').glob('*.h'))+[R/'firmware/esp32/RehberV10/RehberV10.ino']
files+=list(O.glob('*.txt'))+list(O.glob('*.xml'))
result=dict(scope='Host simulated storage/USB, Java-to-C++ RCF1 records, Android JVM tests and four ESP32-S3 compile/link profiles. No physical execution.',
    host_storage_upload_scenarios=888,cross_language_records=13,java_unit_suites=rows,java_unit_tests=sum(r['tests'] for r in rows),
    android_lint_errors=errors,android_lint_warnings=warnings,public_APK_sha256=sha(apk),target_profiles=profiles,
    RCF1_max_bytes=4366,NVS_partition='routes',NVS_namespace='cellular',partition_relocated=False,
    NVS_encrypted=False,clear_is_forensic_erase=False,phone_settings_persisted=False,
    physical_USB_or_power_cut_test=False,live_operator_or_OCR_test=False,eSIM_activation_implemented=False,
    full_fit_proven=False,complete_firmware=False,
    source_sha256={str(p.relative_to(R)):sha(p) for p in sorted(set(files)) if p.is_file()})
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print('888 storage/upload scenarios,13 Java/C++ records,22 Android tests,4 source-matched public profiles PASS; physical operation unverified.')
