#!/usr/bin/env python3
"""rapor_denetle.py: yükleme öncesi denetim, "sonra güncellenecek" notunu da yer tutucu gibi hata saymalı."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAPOR = ROOT / 'docs/tubitak-2204a/PROJE_RAPORU.md'


def denetle(metin, *secenek):
    with tempfile.TemporaryDirectory() as td:
        yol = Path(td) / 'r.md'
        yol.write_text(metin, encoding='utf-8')
        return subprocess.run([sys.executable, str(ROOT / 'scripts/tubitak/rapor_denetle.py'), *secenek, str(yol)],
                              capture_output=True, text=True)


class ErtelemeNotuTest(unittest.TestCase):
    def setUp(self):
        self.dolu = re.sub(r'⟦[^⟧]*⟧', 'dolu', RAPOR.read_text(encoding='utf-8'))
        self.notsuz = re.sub(r'sonra güncellenecektir|raporun sonraki sürümünde verilecektir', 'gelecek çalışmadır', self.dolu)

    def test_not_kalirsa_yukleme_denetimi_hata_verir(self):
        for cumle in ('Bu madde sonra güncellenecektir.', 'Bulguları raporun sonraki sürümünde verilecektir.'):
            sonuc = denetle(self.notsuz + f'\n{cumle}\n', '--son')
            self.assertEqual(sonuc.returncode, 1, sonuc.stdout)
            self.assertRegex(sonuc.stdout, r'HATA +Ertelenmiş')

    def test_not_kalkinca_hata_kalmaz(self):
        sonuc = denetle(self.notsuz, '--son')
        self.assertEqual(sonuc.returncode, 0, sonuc.stdout)

    def test_taslakta_yalniz_uyari(self):
        sonuc = denetle(self.notsuz + '\nBu madde sonra güncellenecektir.\n')
        self.assertEqual(sonuc.returncode, 0, sonuc.stdout)
        self.assertRegex(sonuc.stdout, r'UYARI +Ertelenmiş')



class YarimKalanTest(unittest.TestCase):
    """Bir tablo ya da ölçüm silinince metinde kalan izler."""
    setUp = ErtelemeNotuTest.setUp

    def test_silinen_tabloya_atif_hata_verir(self):
        sonuc = denetle(self.notsuz + '\nSonuçlar Tablo 47\'de ve Şekil 31\'dedir.\n', '--son')
        self.assertEqual(sonuc.returncode, 1, sonuc.stdout)
        self.assertRegex(sonuc.stdout, r'HATA .*Tablo 47')
        self.assertRegex(sonuc.stdout, r'HATA .*Şekil 31')

    def test_bos_kalan_liste_hata_verir(self):
        sonuc = denetle(self.notsuz + '\nKullanılan aletler:\n\n## Son\n', '--son')
        self.assertRegex(sonuc.stdout, r'HATA .*Kullanılan aletler:')

    def test_iki_noktadan_sonra_liste_ya_da_tablo_varsa_sorun_yok(self):
        for devam in ('- bir', '1. bir', '| a | b |', '> alıntı', '**Tablo 1.** x', '![Şekil](x.png)', 'düz metin'):
            sonuc = denetle(self.notsuz + f'\nBunlar kullanıldı:\n\n{devam}\n', '--son')
            self.assertNotIn('Bunlar kullanıldı:', sonuc.stdout, devam)


if __name__ == '__main__':
    unittest.main()
