"""deney_e_liste.py: Deney E'nin önceden üretilmiş deneme listesi protokole uyuyor mu (SENTETİK, kişi yok)."""
import csv
import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/tubitak/deney_e_liste.py'
spec = importlib.util.spec_from_file_location('deney_e_liste', SCRIPT)
el = importlib.util.module_from_spec(spec)
spec.loader.exec_module(el)


class Liste(unittest.TestCase):
    def setUp(self):
        self.kodlar = el.kodlar_olustur(8, 4, [])
        self.satirlar, self.alistirmalar = el.liste_uret(self.kodlar, tohum=2027)

    def test_her_blokta_her_desen_tam_on_kez_ve_en_cok_iki_ardisik(self):
        self.assertEqual(len(self.satirlar), 12 * 2 * 50)
        for kod in self.kodlar:
            for blok in (1, 2):
                dizi = [s['takton_gercek'] for s in self.satirlar
                        if s['katilimci_kodu'] == kod and s['blok_sirasi'] == blok]
                self.assertEqual(Counter(dizi), {d: 10 for d in el.DESENLER}, (kod, blok))
                self.assertLessEqual(el.en_uzun_seri(dizi), 2, (kod, blok))
                nolar = [s['deneme_no'] for s in self.satirlar
                         if s['katilimci_kodu'] == kod and s['blok_sirasi'] == blok]
                self.assertEqual(nolar, list(range(1, 51)))

    def test_durus_sirasi_dengeli(self):
        ilk = {s['katilimci_kodu']: s['durus'] for s in self.satirlar if s['blok_sirasi'] == 1}
        for grup, n in (('G', 8), ('E', 4)):
            basl = Counter(d for k, d in ilk.items() if k.startswith(grup))
            self.assertEqual(basl, {'oturarak': n // 2, 'yururken': n // 2}, grup)
        for kod in self.kodlar:
            self.assertEqual({s['durus'] for s in self.satirlar if s['katilimci_kodu'] == kod},
                             set(el.DURUSLAR))
        # Tek sayıda yuvada fark en çok 1.
        satirlar, _ = el.liste_uret(el.kodlar_olustur(3, 0, []), tohum=1)
        ilk = Counter(s['durus'] for s in satirlar if s['blok_sirasi'] == 1 and s['deneme_no'] == 1)
        self.assertEqual(sorted(ilk.values()), [1, 2])

    def test_tekrar_uretilebilir_ve_kisiye_gore_farkli(self):
        again, _ = el.liste_uret(self.kodlar, tohum=2027)
        self.assertEqual(again, self.satirlar)
        other, _ = el.liste_uret(self.kodlar, tohum=2028)
        self.assertNotEqual(other, self.satirlar)
        g1 = [s['takton_gercek'] for s in self.satirlar if s['katilimci_kodu'] == 'G-01']
        g2 = [s['takton_gercek'] for s in self.satirlar if s['katilimci_kodu'] == 'G-02']
        self.assertNotEqual(g1, g2)

    def test_alistirma_veriye_girmez_ve_dengeli(self):
        for kod, alis in self.alistirmalar.items():
            self.assertEqual(len(alis), 10)
            self.assertEqual(Counter(alis), {d: 2 for d in el.DESENLER})
            self.assertLessEqual(el.en_uzun_seri(alis), 2)

    def test_tuslar_ve_ritimler_cihazdakiyle_ayni(self):
        """Formdaki tuş numarası ve ritim, kasa testinin gerçekten çaldığı desenle aynı olmalı."""
        secim = (ROOT / 'firmware/poc/AssemblyCheck.h').read_text(encoding='utf-8')
        sozluk = (ROOT / 'firmware/haptics/TactonHaptic.h').read_text(encoding='utf-8')
        tuslar = dict(re.findall(r"c == '(\d)' *\? haptics::TactonId::(\w+)", secim))
        self.assertEqual(sorted(tuslar), ['1', '2', '3', '4', '5'])
        self.assertEqual([el.TUSLAR[d] for d in el.DESENLER], [1, 2, 3, 4, 5])
        for desen, tarif in el.DESENLER.items():
            tacton = tuslar[str(el.TUSLAR[desen])]
            dizi = re.search(rf'case TactonId::{tacton}: return {{(\w+),', sozluk).group(1)
            adimlar = re.search(rf'{dizi}\[\] = {{(.+)}};', sozluk).group(1)
            ritim = ''.join('.' if int(ms) < 150 else '—' for ms in re.findall(r'{(\d+),', adimlar))
            self.assertEqual(ritim, tarif.split('(')[0].replace(' ', ''), desen)

    def test_dort_desen_ve_kod_kurali(self):
        satirlar, _ = el.liste_uret(['G-01'], tohum=5, desenler=('sol', 'sag', 'dur', 'vardin'))
        self.assertEqual(len(satirlar), 80)
        for kotu in (['Ayşe'], ['g-01'], ['G-1'], ['G-01', 'G-01']):
            with self.assertRaises(ValueError):
                el.liste_uret(kotu, tohum=1)
        with self.assertRaises(ValueError):
            el.liste_uret(['G-01'], tohum=1, desenler=('sol',))


class Komut(unittest.TestCase):
    def test_csv_sablonla_ayni_ve_analiz_okuyor(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, form = Path(tmp) / 'liste.csv', Path(tmp) / 'form.md'
            r = subprocess.run([sys.executable, str(SCRIPT), '--gorenler', '2', '--engelliler', '1', '--tohum', '7',
                                '--out', str(out), '--form', str(form)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            with out.open(encoding='utf-8') as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0], el.sablon_sutunlari())
            self.assertEqual(len(rows) - 1, 3 * 100)
            yanit = rows[0].index('takton_yanit')
            self.assertTrue(all(row[yanit] == '' for row in rows[1:]))  # deneyci doldurur
            text = form.read_text(encoding='utf-8')
            self.assertIn('## E-01', text)
            self.assertIn('İzin belgesi', text)
            self.assertIn('| # | Tuş | Çalınan |', text)
            self.assertRegex(text, r'\| 1 \| [1-5] \| \w+ \|')
            # SENTETİK: yanıtları "doğru" diye doldurup analiz betiğinin listeyi okuduğunu göster.
            filled = Path(tmp) / 'deney_e_takton.csv'
            gercek = rows[0].index('takton_gercek')
            with filled.open('w', encoding='utf-8', newline='') as f:
                f.write('# SENTETİK test verisi, rapora girmez\n')
                w = csv.writer(f)
                w.writerow(rows[0])
                for row in rows[1:]:
                    row = list(row)
                    row[yanit] = row[gercek]
                    w.writerow(row)
            r = subprocess.run([sys.executable, str(ROOT / 'scripts/tubitak/deney_analiz.py'), 'e', str(filled)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('SENTETİK', r.stdout)

    def test_sablonun_uzerine_yazmaz(self):
        r = subprocess.run([sys.executable, str(SCRIPT), '--gorenler', '1', '--tohum', '1', '--out', str(el.SABLON)],
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('şablonunun üzerine yazılmaz', r.stderr)


if __name__ == '__main__':
    unittest.main()
