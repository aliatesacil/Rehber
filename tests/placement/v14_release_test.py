"""v14 üretim klasörü: dosyalar kaynaklarla aynı mı, denetim eksik katmanı ve adı tutmayan parçayı yakalıyor mu?"""
import csv
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v14_release as release  # noqa: E402


class ReleaseTest(unittest.TestCase):
    def test_the_folder_is_complete_and_built_from_the_current_design(self):
        bad, summary = release.check()
        self.assertEqual(bad, [])
        self.assertEqual((summary['dizilen_parca'], summary['katman'], summary['baski_dosyasi']), (96, 10, 6))

    def test_a_missing_layer_an_open_outline_and_a_wrong_name_are_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'u'
            shutil.copytree(release.OUT, folder)
            g = release.read_zip(folder / 'kart-gerber.zip')
            edge = next(n for n in g if 'Edge' in n)
            rows = g[edge].decode().splitlines()
            cut = max(i for i, r in enumerate(rows) if r.endswith('D01*'))
            release.pack(folder / 'kart-gerber.zip', {n: d for n, d in g.items() if 'In2' not in n} | {edge: '\n'.join(rows[:cut] + rows[cut + 1:]).encode()})
            path = folder / 'parca-konumlari.csv'
            path.write_text(path.read_text(encoding='utf-8').replace('\nU20,', '\nnabiz-U20,'), encoding='utf-8')      # the fault found on 25 December
            bad = '\n'.join(release.audit(folder)[0])
            for word in ('katman yok: In2_Cu', 'panel kenarı', 'U20'):
                self.assertIn(word, bad)

    def broken(self, change):
        """Klasörün kopyasını change(folder) ile bozar; denetimin söylediklerini döndürür."""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'u'
            shutil.copytree(release.OUT, folder)
            change(folder)
            return '\n'.join(release.audit(folder)[0])

    def gerber(self, change):
        def job(folder):
            g = {n: d.decode() for n, d in release.read_zip(folder / 'kart-gerber.zip').items()}
            change(g)
            release.pack(folder / 'kart-gerber.zip', {n: d.encode() for n, d in g.items()})
        return self.broken(job)

    def table(self, name, change):
        def job(folder):
            rows = release.table(folder / name)
            change(rows)
            with open(folder / name, 'w', newline='', encoding='utf-8') as f:
                w = csv.DictWriter(f, rows[0])
                w.writeheader()
                w.writerows(rows)
        return self.broken(job)

    def test_faults_an_independent_reviewer_planted_on_25_december_are_all_caught(self):
        top, bottom, paste, drill = 'panel-F_Cu.gtl', 'panel-B_Cu.gbl', 'panel-F_Paste.gtp', 'panel.drl'
        mirror = lambda t: re.sub(r'^X(-?\d+)', lambda m: f'X{70_000_000 - int(m[1])}', t, flags=re.M)

        def one_opening(g):
            first = g[paste].index('D03*')
            g[paste] = g[paste][:first + 4] + g[paste][first + 4:].replace('D03*', 'D02*')

        def shift(rows, by=2.0):
            for r in rows:
                r['Mid X'] = str(float(r['Mid X']) + by)

        def turn(rows):
            for r in rows:
                r['Rotation'] = str((float(r['Rotation']) + 180) % 360)

        def slide(rows):
            codes = [r['LCSC Part #'] for r in rows]
            for r, code in zip(rows, codes[1:] + codes[:1]):
                r['LCSC Part #'] = code
        lines = lambda g: g[drill].splitlines()
        cases = {
            'swapped copper': (self.gerber(lambda g: g.update({top: g[bottom], bottom: g[top]})), 'F_Cu'),
            'mirrored copper': (self.gerber(lambda g: g.update({bottom: mirror(g[bottom])})), 'B_Cu'),
            'one paste opening': (self.gerber(one_opening), 'macun'),
            'moved holes': (self.gerber(lambda g: g.update({drill: re.sub(r'^X(-?[\d.]+)', lambda m: f'X{float(m[1]) + 1}', g[drill], flags=re.M)})), 'delik yerinde değil'),
            'lost holes': (self.gerber(lambda g: g.update({drill: '\n'.join(r for i, r in enumerate(lines(g)) if not (r.startswith('X') and i % 5 == 0))})), 'delik sayısı'),
            'turned parts': (self.table('parca-konumlari.csv', turn), 'dönüşü'),
            'moved parts': (self.table('parca-konumlari.csv', shift), 'yeri'),
            'shifted part codes': (self.table('parca-listesi.csv', slide), 'bom.json'),
            'damaged cutting sheet': (self.broken(lambda f: (f / 'kesim.dxf').write_text('0\nEOF\n')), 'kesim.dxf'),
        }
        for name, (said, word) in cases.items():
            with self.subTest(name):
                self.assertIn(word, said)

    def test_open_vias_in_the_thermal_pads_are_capped_and_the_minus_pad_of_j9_is_framed(self):
        """Added to the panel only: the board file does not have them, so a panel made by hand from the board would lack both."""
        board, mask, silk = release.design('ana'), 'panel-F_Mask.gts', 'panel-B_Silkscreen.gbo'
        self.assertEqual({r: sum(p.contains(release.Point(d[1:])) for d in board['delik']) for r, p in board['isi'].items()}, {'U1': 13, 'U2': 3, 'U7': 3})
        regions = r'G36\*\n.*?G37\*\n'
        full = lambda p: 'G36*\n' + ''.join(f'X{round(x * 1e6)}Y{round(y * 1e6)}D0{1 if i else 2}*\n' for i, (x, y) in enumerate(p.exterior.coords)) + 'G37*\n'
        first = list(board['isi'].values())[0]
        x, y, _ = board['parca']['J9']
        stroke = 'X{:.0f}Y{:.0f}D02*\nX{:.0f}Y{:.0f}D01*\n'.format(*(v * 1e6 for v in (x - 3.0, y + 5.1, x - 3.0, y + 5.6)))       # 25 December: the T of the battery's thermistor was here
        cases = {'no opening at all': (lambda g: g.update({mask: re.sub(regions, '', g[mask], flags=re.S)}), 'açık alanı'),
                 'one pad without its caps': (lambda g: g.update({mask: g[mask].replace('M02*', full(first) + 'M02*')}), 'maskesiz geçiş'),
                 'opened from below': (lambda g: g.update({'panel-B_Mask.gbs': g['panel-B_Mask.gbs'].replace('M02*', 'X{:.0f}Y{:.0f}D03*\nM02*'.format(*(c * 1e6 for c in next(d[1:] for d in board['delik'] if first.contains(release.Point(d[1:]))))))}), 'maskesiz geçiş'),
                 'no frame': (lambda g: g.update({silk: re.sub(r'D01\*', 'D02*', g[silk])}), "J9'un eksi pedi: çerçevenin 3"),
                 'an old label beside the motor pads': (lambda g: g.update({silk: g[silk].replace('M02*', stroke + 'M02*')}), "J6'nın solu"),
                 'no battery label': (lambda g: g.update({silk: re.sub(r'D01\*', 'D02*', g[silk])}), 'PIL: 0 yazı'),
                 'a pen too thin to print': (lambda g: g.update({silk: re.sub(r'(%ADD\d+C,)0\.15\d*', r'\g<1>0.120000', g[silk])}), 'mm yazı çizgisi')}
        for name, (change, word) in cases.items():
            with self.subTest(name):
                self.assertIn(word, self.gerber(change))

    def test_the_frame_is_around_the_ground_pad(self):
        board = release.tree(release.BOARDS['ana'].read_text(encoding='utf-8'))
        j9 = next(f for f in release.kids(board, 'footprint') if ['property', 'Reference', 'J9'] == next(q for q in release.kids(f, 'property') if q[1] == 'Reference')[:3])
        x0, turn = [float(v) for v in (release.kids(j9, 'at')[0] + ['0'])[1:4:2]]
        self.assertEqual(turn % 360, 0)
        xs = [x for line in release.panel.FRAMES["J9'un eksi pedi"] for x, _ in line]
        inside = [release.kids(q, 'net')[0][-1] for q in release.kids(j9, 'pad') if min(xs) < x0 - 100 + float(release.kids(q, 'at')[0][1]) < max(xs)]
        self.assertEqual(inside, ['GND'])

    def test_the_battery_and_motor_labels_stand_beside_their_own_pads(self):
        """26 December, independent review: PIL and T stood beside the motor pads, MOTOR beside battery +. A cell soldered there drives the motor chip's output."""
        board, pads = release.tree(release.BOARDS['ana'].read_text(encoding='utf-8')), {}
        for f in release.kids(board, 'footprint'):
            ref = next(q for q in release.kids(f, 'property') if q[1] == 'Reference')[2]
            if ref in ('J2', 'J6', 'J9'):
                x, y = (float(v) for v in release.kids(f, 'at')[0][1:3])
                pads[ref] = [release.Point(x - 100 + float(at[1]), 140 - y - float(at[2])).buffer(0.75, cap_style='square') for q in release.kids(f, 'pad') for at in release.kids(q, 'at')]
        half = {'PIL': 1.05, 'MOTOR': 2.36}
        nearest = lambda name, at: min(pads, key=lambda ref: min(q.distance(release.Polygon([(at[0] + a * half[name], at[1] + b * 0.58) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])) for q in pads[ref]))
        self.assertEqual((nearest('PIL', (48.8, 32.5)), nearest('MOTOR', (38.5, 31.9))), ('J6', 'J2'))      # as in the board file: both wrong
        self.assertEqual((nearest('PIL', release.panel.LABELS['PIL']), nearest('MOTOR', release.panel.LABELS['MOTOR'])), ('J2', 'J6'))
        frame = [v for line in release.panel.FRAMES['pil uçları (J2)'] for v in line]
        inside = lambda q: min(x for x, _ in frame) < q.centroid.x < max(x for x, _ in frame) and min(y for _, y in frame) < q.centroid.y < max(y for _, y in frame)
        self.assertEqual({ref: sum(map(inside, rows)) for ref, rows in pads.items()}, {'J2': 3, 'J6': 0, 'J9': 0})

    def test_the_order_note_says_how_much_of_each_thermal_pad_is_open(self):
        """The first count divided by the pad but also counted the opening outside it: U7 came out 69 % instead of 61 %."""
        with release.zipfile.ZipFile(release.OUT / 'kart-gerber.zip') as z:
            opened = release.regions(z.read('panel-F_Mask.gts').decode())
        share = {ref: sum(r.intersection(pad).area for r in opened) / pad.area for ref, pad in release.design('ana')['isi'].items()}
        note = (release.OUT / 'SIPARIS.md').read_text(encoding='utf-8')
        for ref, v in share.items():
            self.assertIn(f'{ref} %{v * 100:.0f}', note)

    def test_parts_are_turned_for_the_factory_library_as_seen_in_its_preview(self):
        """25 December: JLCPCB's preview showed nine chips a quarter or half turn off and two parts beside their pads."""
        turns = {'U4': -90, 'U5': -90, 'U7': -90, 'U8': -90, 'U11': -90, 'U21': -90, 'Q1': 180, 'Q2': -90, 'Q3': -90}
        drawn = {r: v for b in release.BOARDS for r, v in release.design(b)['parca'].items()}
        moved = {}
        for r in release.table(release.OUT / 'parca-konumlari.csv'):
            x, y, turn = drawn[r['Designator']]
            with self.subTest(r['Designator']):
                self.assertAlmostEqual((float(r['Rotation']) - turn - turns.get(r['Designator'], 0) + 180) % 360 - 180, 0, places=2)
            if release.math.dist((x, y), (float(r['Mid X']), float(r['Mid Y']))) > 0.01:
                moved[r['Designator']] = (round(float(r['Mid X']) - x, 1), round(float(r['Mid Y']) - y, 1))
        self.assertEqual(moved, {'U1': (3.6, 0.0), 'J4': (1.3, -1.3)})

    def test_a_chip_nobody_has_seen_in_the_preview_is_not_released(self):
        with self.assertRaisesRegex(ValueError, 'U7.*önizleme'):
            release.placement('U7', 'C1', release.design('ana'))
        with self.assertRaisesRegex(ValueError, 'U7.*çeyrek'):          # a direction between two quarter turns proves nothing
            release.placement('U7', 'C910544', release.design('ana'), {'C910544': (0.3, -0.95, 0)})

    def test_the_readers_on_small_files(self):
        box, loose = release.outline('%FSLAX46Y46*%\nX0Y0D02*\nX1000000Y0D01*\nX1000000Y2000000D01*\nX0Y0D01*\n')
        self.assertEqual((box, loose), ([0, 0, 1, 2], 0))
        self.assertEqual(release.drilled('T1C0.300\nT2C2.000\n%\nT1\nX1Y1\nX2Y1\nT2\nX3Y3\n'), [(0.3, 1, 1), (0.3, 2, 1), (2.0, 3, 3)])
        self.assertEqual(release.flashes('%FSLAX46Y46*%\nX1000000Y0D03*\nY3000000D03*\nX0D01*\n'), [(1, 0), (1, 3)])
        self.assertEqual(release.tree('(a "b (c)" (d 1 -2.5))'), ['a', 'b (c)', ['d', '1', '-2.5']])


if __name__ == '__main__':
    unittest.main()
