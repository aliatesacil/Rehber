"""deney_b_gunluk.py: PoC seri günlüğünden Deney B gecikme satırları ve pil eğrisi (SENTETİK günlük, ölçüm değildir)."""
import csv
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/tubitak/deney_b_gunluk.py'
spec = importlib.util.spec_from_file_location('deney_b_gunluk', SCRIPT)
gb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gb)

# The first line is the README example; the others are the firmware printf with other values.
LOG = '''boot: rehber poc
ttfa: n=3 res=0 tgt=read dim=0 key=1 press=812345 ack=512 cap=1630 sent=2210 head=4050 reply=4380 audio=4402 voice=4530 total=9870 mv=3890 mv_min=3712 pct=66 cpu=240 skin=33.4
pwr: rest 3890 mV 66% | cpu 240 | wear on ir 41230 | skin 33.4 C | imu 31.2 C chip 44.0 C bias 0.01 -0.02 0.00 | gps sats 7 acc 10 m
ttfa: n=4 res=4 tgt=read dim=0 key=1 press=820000 ack=500 cap=1600 sent=-1 head=-1 reply=-1 audio=-1 voice=-1 total=9000 mv=3880 mv_min=3700 pct=65 cpu=240 skin=33.5
ttfa: n=5 res=0 tgt=look dim=0 key=0 press=830000 ack=480 cap=1500 sent=2000 head=3000 reply=3100 audio=3120 voice=3200 total=6000 mv=3880 mv_min=3705 pct=65 cpu=240 skin=33.6
pwr: rest 3690 mV 10% SURVIVAL | cpu 80 | wear on ir 40000 | skin 41.0 C HOT | imu 33.0 C bias 0.01 -0.02 0.00 | gps sats 0 acc 25 m
ttfa: n=6 res=0 tgt=read dim=1 key=1 press=840000 ack=530 cap=2630 sent=3210 head=5050 reply=5380 audio=5402 voice=-1 total=11870 mv=3870 mv_min=3690 pct=64 cpu=240 skin=-1.0
'''.splitlines()


class Gunluk(unittest.TestCase):
    def test_parse_and_rows(self):
        t = gb.parse_ttfa(LOG[1])
        self.assertEqual((t['n'], t['ack'], t['voice'], t['skin'], t['tgt']), (3, 512, 4530, 33.4, 'read'))
        rows, skipped = gb.latency_rows(LOG, 'K1_300lx', '2026-12-20', 'Ö1')
        self.assertEqual([(r['olcum_turu'], r['tekrar_no'], r['deger']) for r in rows],
                         [('gecikme_ilk_geri_bildirim', 1, '0.512'), ('gecikme_cevap', 1, '4.530'),
                          ('gecikme_ilk_geri_bildirim', 2, '0.530')])
        self.assertEqual(skipped, {'sonuç 4': 1, 'tuşla başlamadı': 1, 'voice yok': 1})
        self.assertTrue(all(r['alet'] == 'seri_gunluk_ttfa' and r['birim'] == 's' for r in rows))

    def test_power_curve(self):
        curve = gb.power_curve(LOG)
        self.assertEqual(curve, [(0, 3890, 66, 0, 33.4, 31.2), (1, 3690, 10, 1, 41.0, 33.0)])
        self.assertIn('hayatta kalma kipi 0.0. dakikada', gb.curve_summary(curve))
        self.assertIn('41.0 °C', gb.curve_summary(curve))

    def test_takili_sayilmayan_sureler_uyari_verir(self):
        """Takılı değilken işlemci boşta 80 MHz'e iner; masada ölçülen pil süresi olduğundan uzun çıkar."""
        self.assertEqual(gb.off_wrist_seconds(LOG), 0)
        masada = [x.replace('wear on', 'wear off') for x in LOG]
        self.assertEqual(gb.off_wrist_seconds(masada), 2)
        with tempfile.TemporaryDirectory() as tmp:
            for ad, satirlar, beklenen in (('takili', LOG, False), ('masada', masada, True)):
                g = Path(tmp) / f'{ad}.log'
                g.write_text('\n'.join(satirlar), encoding='utf-8')
                r = subprocess.run([sys.executable, str(SCRIPT), str(g), '--kosul', 'K1_300lx', '--kim', 'Ö1', '--out',
                                    f'{tmp}/{ad}.csv'], capture_output=True, text=True, check=True)
                self.assertEqual('REHBER_POC_WEAR_GATE 0' in r.stdout, beklenen, r.stdout)

    def test_command_writes_template_columns_and_analysis_reads_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / 'seri.log'
            log.write_text('\n'.join(LOG) + '\n', encoding='utf-8')
            out, egri = Path(tmp) / 'b.csv', Path(tmp) / 'egri.csv'
            r = subprocess.run([sys.executable, str(SCRIPT), str(log), '--kosul', 'K1_300lx', '--kim', 'Ö1',
                                '--tarih', '2026-12-20', '--out', str(out), '--egri', str(egri)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            with out.open(encoding='utf-8') as f:
                rows = list(csv.reader(f))
            with gb.SABLON.open(encoding='utf-8') as f:
                self.assertEqual(rows[0], next(csv.reader(f)))
            self.assertEqual(len(rows), 4)
            self.assertEqual(len(egri.read_text(encoding='utf-8').splitlines()), 3)
            # The same log again (arrow-up, Enter) must not double the repeats; a second log goes on counting.
            again = [sys.executable, str(SCRIPT), str(log), '--kosul', 'K1_300lx', '--kim', 'Ö1', '--out', str(out)]
            r = subprocess.run(again, capture_output=True, text=True, check=True)
            self.assertIn('zaten vardı', r.stdout)
            with out.open(encoding='utf-8') as f:
                self.assertEqual(list(csv.reader(f)), rows)
            log2 = Path(tmp) / 'seri2.log'
            log2.write_text('\n'.join(LOG).replace('n=3 ', 'n=13 ').replace('n=6 ', 'n=16 ') + '\n', encoding='utf-8')
            subprocess.run([*again[:2], str(log2), *again[3:]], capture_output=True, text=True, check=True)
            with out.open(encoding='utf-8') as f:
                nos = [r['tekrar_no'] for r in csv.DictReader(f) if r['olcum_turu'] == 'gecikme_ilk_geri_bildirim']
            self.assertEqual(nos, ['1', '2', '3', '4'])
            # The analysis script accepts the file (marked synthetic so it never reaches the report).
            marked = Path(tmp) / 'deney_b_tezgah.csv'
            marked.write_text('# SENTETİK test verisi\n' + out.read_text(encoding='utf-8'), encoding='utf-8')
            r = subprocess.run([sys.executable, str(ROOT / 'scripts/tubitak/deney_analiz.py'), 'b', str(marked)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('gecikme_cevap', r.stdout)
        for bad in (['--kosul', 'K 1'], ['--tarih', '20-12-2026'], ['--out', str(gb.SABLON)]):
            args = [sys.executable, str(SCRIPT), '-', '--kosul', 'K1', '--kim', 'Ö1'] + bad
            self.assertNotEqual(subprocess.run(args, input='', capture_output=True, text=True).returncode, 0, bad)


if __name__ == '__main__':
    unittest.main()
