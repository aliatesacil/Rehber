import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check every included PICO1 build artifact against its public-build record."""
import hashlib,json
def verify_public_pico1(root):
    for variant, candidate, gain in [('pico1-n8r2','pico1-candidate',3),
                                      ('pico1-wlp-audio6','audio-wlp-candidate',6)]:
        verify_variant(root,variant,candidate,gain)
    verify_variant(root,'pico1-wlp-ov3660-experimental','camera3660-coherent-candidate',6,3660)

def verify_variant(root,variant,candidate,gain,camera=2640):
    folder=root/'release/firmware'/variant
    files=[p for p in folder.glob('*') if p.is_file()]
    if not files:return
    report=root/'hardware/v10/research'/candidate/'firmware/reports/target-build.json'
    assert report.exists(),'PICO1 binary present without build record'
    data=json.loads(report.read_text())
    assert data.get('passed') and data.get('private_config_present') is False
    assert data.get('audio_hardware_gain_dB')==gain, f'{variant}: wrong audio hardware profile'
    assert data.get('camera_model',2640)==camera, f'{variant}: wrong camera profile'
    if camera==3660:
        assert data['camera_core_mV']==1500 and data['external_DVDD_required'] is True
        assert '-DREHBER_CAMERA_MODEL=3660' in data['cpp_profile_flag']
        assert '-DREHBER_CAMERA_CORE_MV=1500' in data['cpp_profile_flag']
    if gain==6:
        assert '-DREHBER_AUDIO_GAIN_DB=6' in data['cpp_profile_flag']
        assert data['audio_compensation_Q15']==23197
    for name,sha in data['sha256'].items():
        if name.startswith('firmware/esp32/RehberV10/'):
            assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha,f'PICO1 firmware source changed since build: {name}'
    for p in files:
        name=str(p.relative_to(root))
        assert data['sha256'].get(name)==hashlib.sha256(p.read_bytes()).hexdigest(),f'Unverified PICO1 release artifact: {name}'
