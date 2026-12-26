"""OV3660 aynası: esp_camera kullanan her ESP32 sketch'i kamerayı açar açmaz düzeltiyor mu? (kaynak denetimi)

Bu kartta ölçüldü (8 Aralık 2026): OV3660 sürücü varsayılanında görüntü sağ-sol ters gelir. Ters görüntüde yazı
okunmaz; gimbal metne doğru değil ters yöne döner (tests/media/gimbal_aim_test.cpp, testMirroredPictureTurnsAway).
Kart bağlı olmadan sınanabilen tek şey kaynaktır: düzeltme esp_camera_init'ten sonra, yalnız OV3660'ta, açık mı.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKETCHES = ROOT / 'firmware/esp32'
SOURCES = ('.ino', '.cpp', '.h')

# Dosya -> düzeltmenin makrosu ve makronun tanımlandığı dosya.
CORRECTED = {
    'RehberPoc/PocCamera.cpp': ('REHBER_CAM_OV3660_HMIRROR', 'RehberPoc/Config.h'),
    'RehberKamera/RehberKamera.ino': ('REHBER_CAM_OV3660_HMIRROR', 'RehberKamera/Config.h'),
    'RehberGimbalTest/RehberGimbalTest.ino': ('REHBER_CAM_OV3660_HMIRROR', 'RehberPoc/Config.h'),
    'RehberPocKasaTest/RehberPocKasaTest.ino': ('REHBER_CAM_OV3660_HMIRROR', 'RehberPoc/Config.h'),
    'RehberUsbRead/RehberUsbRead.ino': ('REHBER_USB_HMIRROR', 'RehberUsbRead/RehberUsbRead.ino'),
}
# Düzeltmesi OLMAYAN, bilinen dosyalar: STM32 kartının kamera köprüleri ve v10/v11 hedefleri. Kaynakları
# hardware/v10/research altındaki inceleme kayıtlarına SHA-256 ile bağlı; kullanılacaklarsa önce ayna eklenmeli.
UNCORRECTED = {
    'RehberCameraBridge/EspCameraBackend.h',
    'RehberSerialBridge/EspCameraBackend.h',
    'RehberV10/CameraCapture.h',
    'RehberV11Assistive/SystemCameraCapture.h',
    'RehberV11CompactTarget/SystemCameraCapture.h',
    'RehberV11CompactIO/SystemCameraCapture.h',
}


def code(path):
    """Yorumsuz kaynak: yorumdaki bir satır düzeltme sayılmasın."""
    text = path.read_text(encoding='utf-8')
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    return re.sub(r'//[^\n]*', '', text)


class CameraOrientation(unittest.TestCase):
    def test_every_camera_sketch_is_accounted_for(self):
        found = {str(p.relative_to(SKETCHES)) for p in SKETCHES.rglob('*')
                 if p.suffix in SOURCES and re.search(r'\besp_camera_init\s*\(', code(p))}
        self.assertEqual(found, set(CORRECTED) | UNCORRECTED,
                         'Yeni bir kamera sketch\'i: OV3660 aynasını düzelt ve CORRECTED listesine ekle.')

    def test_mirror_is_corrected_after_every_init(self):
        for name, (macro, _) in CORRECTED.items():
            with self.subTest(name):
                text = code(SKETCHES / name)
                inits = [m.start() for m in re.finditer(r'\besp_camera_init\s*\(', text)]
                fixes = [m.start() for m in re.finditer(
                    r'id\.PID\s*==\s*OV3660_PID\s*\)\s*s->set_hmirror\(s,\s*' + macro + r'\s*\)', text)]
                self.assertEqual(len(inits), 1)   # tek kapı: mikrofondan sonraki yeniden açılış da buradan geçer
                self.assertEqual(len(fixes), 1)
                between = text[inits[0]:fixes[0]]
                self.assertLess(inits[0], fixes[0])
                self.assertNotIn('esp_camera_fb_get', between)   # düzeltmeden önce kare alınmaz

    def test_correction_is_on_by_default(self):
        for macro, where in set(CORRECTED.values()):
            with self.subTest(where):
                values = re.findall(rf'^\s*#define\s+{macro}\s+(\S+)', code(SKETCHES / where), flags=re.M)
                self.assertEqual(values, ['1'])

    def test_no_other_flip_changes_the_picture(self):
        """İkinci bir ayna/çevirme düzeltmeyi geri alır ve Config.h'deki kamera eksenlerini (imageRight) geçersiz kılar."""
        for name in CORRECTED:
            if name.startswith('RehberUsbRead/'):
                continue   # masa aracı: yönü seri komutla bilerek değiştirir
            with self.subTest(name):
                text = code(SKETCHES / name)
                # her kamera türüne en çok bir düzeltme; v14 kartının OV5640'ı yalnız o kartın derlemesindedir
                other = re.findall(r'#if REHBER_BOARD_V14\s+if \(s && s->id\.PID == OV5640_PID\) \{\s+s->set_hmirror\(s, rehber::poc::anakart14::CAM_HMIRROR\);\s+s->set_vflip\(s, rehber::poc::anakart14::CAM_VFLIP\);.*?#endif', text, flags=re.S)
                self.assertEqual(len(other), 1 if name == 'RehberPoc/PocCamera.cpp' else 0)
                self.assertEqual(len(re.findall(r'set_hmirror', text)), 1 + len(other))
                self.assertEqual(len(re.findall(r'set_vflip', text)), len(other))

    def test_the_v14_picture_is_upright_for_a_cable_that_leaves_upwards(self):
        """Üretici: hmirror=1, vflip=0 iken görüntü düz ve kablo altta. Kasada kablo üstte: ikisi de döner, eksen de onunla."""
        board = code(SKETCHES.parent / 'poc' / 'AnaKart14.h')
        self.assertRegex(board, r'CAM_HMIRROR=0,CAM_VFLIP=1;')
        v14 = code(SKETCHES / 'RehberPoc/Config.h').split('#if REHBER_BOARD_V14')
        axes = next(b for b in v14 if 'REHBER_CAM_IMAGE_RIGHT' in b)
        o, r = ([float(v.rstrip('f')) for v in re.search(rf'#define {n} ([^\n/]+)', axes).group(1).split(',')]
                for n in ('REHBER_CAM_OPTICAL_AXIS', 'REHBER_CAM_IMAGE_RIGHT'))
        self.assertAlmostEqual(sum(a * b for a, b in zip(o, r)), 0, places=3)
        self.assertLess(o[0] * r[1] - o[1] * r[0], -0.7)      # image down (z x x) points into the wrist, not out of the lid


if __name__ == '__main__':
    unittest.main()
