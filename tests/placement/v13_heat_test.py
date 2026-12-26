#!/usr/bin/env python3
"""v13'ün ısı hesabı: enerji dengesi, Seeed'in ölçümüne oturma, sınır hâller, README'deki sayılar kayıtla aynı mı? Hesabın kendisi ölçüm değildir."""
import copy
import json
import math
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_heat as heat  # noqa: E402
import v13_module_fit as fit  # noqa: E402


class HeatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.isi, cls.d = heat.load(), fit.load()
        cls.x, cls.some = heat.middle(cls.isi), heat.draws(cls.isi, 40)
        cls.r = json.loads(heat.OUT.read_text(encoding='utf-8'))

    def watch(self, x=None, room=25, worn=True, fix=()):
        return heat.Watch(self.isi, self.d, x or self.x, room, worn, fix)

    def run_mode(self, mode, fix=(), **change):
        return heat.scenario(self.isi, self.d, {**self.x, **change}, mode, 25, fix=fix)

    def at(self, *path):
        v = self.r
        for k in path:
            v = v[k]
        return v

    def readme(self):
        text = (heat.DATA.parent / 'README.md').read_text(encoding='utf-8')
        return text.split('### Isı\n')[1].split('\n## ')[0]

    def test_the_model_gives_back_both_open_air_measurements(self):
        m = self.isi['acik_hava_deneyi']
        self.assertEqual((m['oda_c'], m['soguyucusuz_c'], m['soguyuculu_c']), (25.0, 77.9, 53.5))      # Seeed belgesi, Tablo 6-10
        (a, b), (c, e) = heat.shape(self.d)['kart'], next((q[0], q[1]) for q in heat.shape(self.d)['kabuga'][3:])
        for x in (self.x, *self.some):
            self.assertAlmostEqual(heat.open_air(self.isi, x, False), 77.9, places=6)
            self.assertAlmostEqual(heat.open_air(self.isi, x, True), 53.5, places=6)
            r, g, _ = heat.calibrate(self.isi, x)
            self.assertGreater(r, 0)
            self.assertTrue(5 < g / (2 * (a * b + c * e) * 1e-6) < 35, g)       # durgun havada olabilecek bir taşınım + ışıma katsayısı çıkmalı
        with self.assertRaises(ValueError):
            heat.calibrate(self.isi, {**self.x, 'sogutucu_orani': 0.9})

    def test_heat_in_equals_heat_out(self):
        for x in (self.x, *self.some[:10]):
            for worn in (True, False):
                w = self.watch(x, 35, worn)
                self.assertAlmostEqual(w.lost_w(w.steady(0.7, 0.05)), 0.75, places=6)
                t = w.steady(0.0)
                end = w.run(t, 300, 0.7)
                kept = sum(w.c[n] * (b - a) for n, a, b in zip(heat.NODES, t, end[-1]))
                self.assertAlmostEqual(kept + sum(w.lost_w(q) for q in end) * w.STEP, 0.7 * 300, places=6)
        self.assertTrue(all(v > 0 for v in (*w.g.values(), *w.c.values())))

    def test_the_simple_cases_come_out_right(self):
        off = self.watch(worn=False)
        self.assertTrue(all(abs(t - 25) < 1e-6 for t in off.steady(0.0)))                    # güç yoksa her yer oda sıcaklığında
        self.assertTrue(all(25 < t < self.x['bilek_c'] for t in self.watch().steady(0.0)))     # koldayken oda ile bilek arasında
        for a, b in zip(off.steady(0.5), self.watch(room=35, worn=False).steady(0.5)):
            self.assertAlmostEqual(b - a, 10, places=6)
        w = self.watch()
        for a, b in zip(w.run(w.steady(0.0), 40000, 0.6)[-1], w.steady(0.6)):
            self.assertAlmostEqual(a, b, places=2)
        coarse, step = self.run_mode('canli')['bilek_yuzu'], heat.Watch.STEP
        heat.Watch.STEP = 1.0
        try:
            self.assertAlmostEqual(self.run_mode('canli')['bilek_yuzu'], coarse, delta=0.1)
        finally:
            heat.Watch.STEP = step

    def test_every_change_moves_the_answer_the_right_way(self):
        base = self.run_mode('canli')
        self.assertGreater(self.run_mode('canli', **{'canli.onceki': 245})['bilek_yuzu'], base['bilek_yuzu'] + 3)
        self.assertGreater(self.run_mode('canli', bilek_h=32)['bilek_yuzu'], base['bilek_yuzu'])                # gevşek kayış: kasa daha sıcak
        for name, hotter in (('hava_cebi', True), ('folyo', False), ('dusuk_guc', False)):
            other = self.run_mode('canli', fix=(name,))
            self.assertLess(other['bilek_yuzu'], base['bilek_yuzu'], name)
            self.assertEqual(other['kart'] > base['kart'], hotter, name)                      # hava cebi bileği korur, kartı ısıtır
        nearer = copy.deepcopy(self.d)
        nearer['parcalar']['xiao']['govdeler'][0][0][2] = 0.2                                 # köpük incelirse bilek ısınır
        self.assertGreater(heat.scenario(self.isi, nearer, self.x, 'canli', 25)['bilek_yuzu'], base['bilek_yuzu'])

    def test_the_currents_are_entered_in_one_place(self):
        # yazılım değişince ya da akım ölçülünce yalnız isi.json 'akimlar' değişir; her kip o satırdan okur
        for mode in ('uyku', 'uyanik', 'okuma_sonrasi', 'dinleme', 'canli', 'istasyon', 'istasyon_uyanik'):
            for soft in heat.SOFT:
                isi = copy.deepcopy(self.isi)
                isi['akimlar'][mode][soft] = [v * 1.5 for v in isi['akimlar'][mode][soft]]
                before, after = (heat.scenario(q, self.d, heat.middle(q), {'okuma_sonrasi': 'okuma'}.get(mode, mode), 25, soft=soft)['bilek_yuzu'] for q in (self.isi, isi))
                self.assertGreater(after, before, (mode, soft))
                others = [m for m in heat.modes(isi) if m != f'{mode}.{soft}']
                old, new = heat.draws(self.isi, 5), heat.draws(isi, 5)
                self.assertTrue(all(a[k] == b[k] for a, b in zip(old, new) for k in (*others, *isi['girdiler'])))    # öbür girdilerin sırası bozulmaz
        for mode in ('uyku', 'uyanik', 'uyanik_wifi', 'okuma_sonrasi', 'okuma_sonrasi_duruyor', 'dinleme', 'canli'):      # pil ömrü de aynı satırlardan
            isi = copy.deepcopy(self.isi)
            isi['akimlar'][mode]['bugunku'] = [v * 1.5 for v in isi['akimlar'][mode]['bugunku']]
            self.assertNotEqual(heat.battery(isi, self.d), heat.battery(self.isi, self.d), mode)
        measured = copy.deepcopy(self.isi)
        for soft in heat.SOFT:
            measured['akimlar']['canli'][soft] = [170, 170, 170]                              # ölçülmüş tek sayı da girilebilir
        self.assertEqual({x['canli.bugunku'] for x in heat.draws(measured, 9)}, {170})
        self.assertGreater(heat.one_read(self.d, heat.middle(measured), measured)[1], 0)

    def test_the_new_software_is_cooler_and_its_rule_holds_the_processor(self):
        for x in self.some[:15]:
            for mode in ('uyanik', 'okuma', 'dinleme'):
                a, b = (heat.scenario(self.isi, self.d, x, mode, 25, soft=soft)['bilek_yuzu'] for soft in heat.SOFT)
                self.assertGreater(a, b, mode)
            free, held = heat.scenario(self.isi, self.d, x, 'canli', 25), heat.guarded(self.isi, self.d, x, 25)
            self.assertLess(held['kart'], 50 + 5)                                             # 5 saniyede bir bakıldığı için sınırı biraz geçer
            self.assertLessEqual(held['bilek_yuzu'], free['bilek_yuzu'] + 1.0)
            self.assertGreater(heat.guarded(self.isi, self.d, x, 25, bias=-5.0)['bilek_yuzu'], held['bilek_yuzu'])
            self.assertGreaterEqual(heat.reads_in_a_row(self.isi, self.d, x, 25, 'onceki')['bilek_yuzu'], heat.reads_in_a_row(self.isi, self.d, x, 25, 'bugunku')['bilek_yuzu'])
        for soft, rule in (('onceki', [70, 60]), ('bugunku', [50, 42])):
            self.assertEqual(self.isi['kurallar'][soft]['islemci'], rule)

    def test_the_rule_is_the_one_in_the_firmware(self):
        code = (ROOT / 'firmware' / 'poc' / 'PocRuntime.h').read_text(encoding='utf-8')
        closed = code.split('inline void closedCase(PocConfig& c) {')[1].split('}')[0]
        value = lambda name, text: float(re.search(rf'{name} = ([\d.]+)', text).group(1))    # noqa: E731
        new = self.isi['kurallar']['bugunku']
        self.assertEqual(new['islemci'], [value('chipHotC', closed), value('chipHotC', closed) - value('chipHysteresisC', closed)])
        self.assertEqual(new['okuma'], value('chipMaxC', closed))
        self.assertEqual(new['saat'], [value('blindWorkMs', closed) / 1000, value('cameraRestMs', code) / 1000])
        self.assertEqual(new['tek_hak'], value('chipOnceC', closed))
        for words in (f"işlemci {new['okuma']} °C'nin altındayken", f"{new['tek_hak']} °C'nin altında **bir** okuma", f"kareden {value('cameraHoldMs', closed) / 1000:.0f} saniye", f"işten {value('cpuIdleMs', closed) / 1000:.0f} saniye"):
            self.assertIn(words, self.readme())

    def test_one_read_opens_after_a_rest_that_does_not_cool(self):
        # algılayıcı çok yüksek okuyor: işlemci hiç 46 °C'nin altına inmiyor. Tek hak olmasa saat bütünüyle susardı
        many = heat.reads_in_a_row(self.isi, self.d, self.x, 35, 'bugunku', bias=8.0)['okuma_sayisi']
        shut = copy.deepcopy(self.isi)
        shut['kurallar']['bugunku']['tek_hak'] = shut['kurallar']['bugunku']['okuma']
        few = heat.reads_in_a_row(shut, self.d, self.x, 35, 'bugunku', bias=8.0)['okuma_sayisi']
        self.assertGreater(many, few)
        rest, whole = self.isi['kurallar']['bugunku']['saat'][1], self.isi['sureler_s']['ard_arda']
        self.assertLessEqual(many, whole / rest + 1)                                          # her okumadan sonra tam bir dinlenme
        self.assertEqual(heat.reads_in_a_row(self.isi, self.d, self.x, 35, 'bugunku', bias=30.0)['okuma_sayisi'], 0)      # 60 °C'nin üstünde o da kapalı

    def test_the_battery_life_is_counted_from_the_same_currents(self):
        b = heat.battery(self.isi, self.d)
        self.assertEqual(json.loads(json.dumps(b)), self.r['pil_omru'])
        now, have = {k: v['bugunku'][1] for k, v in self.isi['akimlar'].items() if k != 'aciklama'}, 450 * 0.85
        self.assertAlmostEqual(b['canli_kesintisiz']['beklenen']['saat'], have / now['canli'], delta=0.06)
        reads = 30 * (200 * 3 + 110 * 2 + 120 * 20 + 120 * (now['okuma_sonrasi_duruyor'] - now['uyku'])) / 3600
        self.assertAlmostEqual(b['hep_duruyor']['beklenen']['saat'], have / (now['uyku'] * 24 + reads) * 24, delta=0.06)
        self.assertEqual(sorted(b, key=lambda k: -b[k]['beklenen']['saat']), ['hep_duruyor', 'gunluk', 'hep_kipirdiyor', 'ses_dinleme', 'canli_kesintisiz'])
        self.assertTrue(all(v['kotu']['saat'] < v['beklenen']['saat'] for v in b.values()))
        self.assertGreater(heat.battery(self.isi, self.d, 4)['gunluk']['beklenen']['saat'], b['gunluk']['beklenen']['saat'])

    def test_a_moving_wrist_stays_awake_without_wifi(self):
        # 'uyanik' akımının dayanağı koddadır: dinlenirken hareket Wi-Fi'yi açmaz (quietMs), ama işlemciyi de uyutmaz (restStep). Biri değişirse akım yeniden seçilir
        code = (ROOT / 'firmware' / 'poc' / 'PocRuntime.h').read_text(encoding='utf-8')
        sketch = (ROOT / 'firmware' / 'esp32' / 'RehberPoc' / 'RehberPoc.ino').read_text(encoding='utf-8')
        self.assertIn('return rested_ && q < idleMs() ? idleMs() : q;', code)
        self.assertIn('if (woken || (user && !rested_)) quietFromMs_ = nowMs;', code)         # ilk dinlenmeyi ise erteler: 'uyanik_wifi'
        self.assertIn('!rest.sliceMs() || rt.moving(now)) return;', sketch)
        self.assertRegex(sketch, r'if \(p == RestPhase::Rest\) \{\s+wifiRest\(\);')
        q = self.isi['akimlar']
        self.assertLess(q['uyku']['bugunku'][1], q['uyanik']['bugunku'][1])
        self.assertLess(q['uyanik']['bugunku'][1], q['uyanik_wifi']['bugunku'][1])
        self.assertEqual(q['uyanik']['bugunku'][2], q['uyanik_wifi']['bugunku'][2])           # kötü durum için belge yok: üst uç düşürülmedi
        on = copy.deepcopy(self.isi)
        on['akimlar']['uyanik'] = on['akimlar']['uyanik_wifi']
        number = f"{heat.battery(on, self.d)['gunluk']['beklenen']['saat']:.0f}"
        self.assertIn(f"Wi-Fi açık kalır ve süre {number} saate iner", (heat.DATA.parent / 'README.md').read_text(encoding='utf-8'))

    def test_the_documents_show_the_battery_life(self):
        b, base = self.r['pil_omru'], heat.DATA.parent
        number = lambda v: (f'{v:.0f}' if v >= 6 else f'{v:.1f}').replace('.', ',')           # noqa: E731
        pair = {k: [number(v[c]['saat']) for c in ('beklenen', 'kotu')] for k, v in b.items()}
        readme = (base / 'README.md').read_text(encoding='utf-8').split('### Pil ve günlük şarj\n')[1].split('\n### ')[0]
        sheet = (ROOT / 'docs' / 'SAAT_OZELLIKLERI.txt').read_text(encoding='utf-8').split('10. PİL')[1].split('11. ŞARJ')[0]
        for k, (good, bad) in pair.items():
            self.assertIn(f'| {good} | {bad} |', readme, k)
            if k != 'hep_kipirdiyor':
                self.assertIn(f'beklenen {good} saat, kötü durumda {bad} saat', sheet, k)
        good, bad = pair['canli_kesintisiz']
        self.assertIn(f'beklenen {good}, kötü durumda {bad} saat', (base / 'BAKIS.md').read_text(encoding='utf-8'))
        self.assertLess(b['gunluk']['beklenen']['saat'], 24)                                  # bu değişirse "bir tam günü çıkarmaz" yeniden yazılır
        for text in (readme, sheet):
            self.assertIn('hesaptır, hiçbir akım bu saatte ölçülmedi', text)
            self.assertIn('bir tam günü çıkarmaz', text)
            self.assertNotIn('113 saat, kötü', text)

    def test_the_switch_cuts_a_good_charge_as_often_as_counted(self):
        self.assertEqual(heat.cut_share([30, 35, 40, 45, 50], (35, 45)), 50.0)
        self.assertEqual(heat.cut_share([30, 34], (35, 45)), 0.0)
        for rows in self.r['istasyon'].values():
            shares = [rows[str(room)]['bosuna_kesme_yuzde'] for room in self.isi['anahtar']['odalar_c']]
            self.assertEqual(shares, sorted(shares))                                           # oda ısındıkça artar
        now, asleep, camera = (self.r['istasyon'][k] for k in ('uyanik', 'bugunku', 'onceki'))
        self.assertTrue(all(asleep[k]['bosuna_kesme_yuzde'] <= now[k]['bosuna_kesme_yuzde'] <= camera[k]['bosuna_kesme_yuzde'] for k in now))
        # README'nin önerdiği en sıcak oda (25 °C): pilin %95 değeri 40 °C'nin altında, anahtar on şarjın birinden azını boşuna keser
        self.assertLessEqual(asleep['25']['pil'][2], 40)
        self.assertLess(asleep['25']['bosuna_kesme_yuzde'], 10)
        self.assertGreater(camera['25']['pil'][2], 40)                                        # önceki yazılımla bu öneri verilemezdi

    def test_every_input_has_a_range_and_a_source(self):
        rows = [(k, v['deger'], v['kaynak']) for k, v in self.isi['girdiler'].items()]
        rows += [(k, v[soft], v['kaynak']) for k, v in self.isi['akimlar'].items() if k != 'aciklama' for soft in heat.SOFT]
        for name, (low, mid, high), source in rows:
            self.assertTrue(0 < low <= mid <= high, name)
            self.assertGreater(len(source), 20, name)
        self.assertEqual(self.isi['sinirlar_c']['hedef'], 40.0)
        self.assertEqual(self.isi['acik_hava_deneyi']['obur_oda_c'], 27.0)                    # Seeed wiki: klimalı oda ≈27 °C

    def test_the_record_is_the_result_of_these_inputs(self):
        self.assertEqual(self.r['imza'], heat.fingerprint(self.isi, self.d), 'python3 scripts/hardware/v13_heat.py --record')
        rows = [heat.scenario(self.isi, self.d, x, 'canli', 25) for x in heat.draws(self.isi)]
        self.assertEqual(self.r['kolda']['onceki']['25']['canli'], json.loads(json.dumps(heat.ranged(self.isi, rows))))
        for soft in self.r['kolda'].values():
            for room in soft.values():
                self.assertEqual(list(room), list(heat.MODES))
                for mode in room.values():
                    for v in (mode[k] for k in ('bilek_yuzu', 'pil', 'kart')):
                        self.assertTrue(math.isfinite(sum(v)) and v[0] <= v[1] <= v[2])
                    self.assertGreaterEqual(mode['en_kotu_birlesim'] + 0.05, mode['bilek_yuzu'][2])

    def test_the_document_shows_the_numbers_and_does_not_call_it_solved(self):
        text, r = self.readme(), self.r
        for mode in heat.MODES:
            self.assertIn('| ' + ' | '.join(heat.cell(r['kolda'][soft][room][mode]['bilek_yuzu']) for soft in heat.SOFT for room in ('25', '35')) + ' |', text, mode)
        for name in ('hava_cebi', 'dusuk_guc', 'hava_cebi+dusuk_guc', 'folyo'):
            self.assertIn(' | '.join(heat.cell(r['onlem'][room][name]['bilek_yuzu']) for room in ('25', '35')), text, name)
        for name in r['istasyon']:
            rows = r['istasyon'][name]
            self.assertIn(f"| {heat.cell(rows['25']['pil'])} | {heat.cell(rows['35']['pil'])} | " + ' / '.join(f"{rows[k]['bosuna_kesme_yuzde']:.0f}" for k in ('20', '22', '25', '28')) + ' |', text, name)
        for room in ('25', '35'):
            for soft in heat.SOFT:
                self.assertIn(heat.cell(r['masada'][room][f'canli {soft}']['bilek_yuzu']), text)
            seen = r['sinirda'][room]['40']                                                   # sensör, bilek yüzü 40 °C iken ne görüyor?
            self.assertTrue(32.5 <= seen['sensor'][0] and seen['sensor'][2] < 36 and 49.5 <= seen['islemci'][0] and seen['islemci'][2] < 60, seen)
        # "İşlemci sınırı nerede yetmez?" maddesindeki sayılar
        high = lambda *path: [math.ceil(self.at(path[0], room, path[1])['bilek_yuzu'][2]) for room in ('25', '35')]      # noqa: E731
        self.assertEqual(high('islemci_siniri', 'algilayici 5 dusuk'), [44, 44])
        self.assertEqual([round(self.at('ard_arda_okuma', room, 'algilayici 5 dusuk')['bilek_yuzu'][2]) for room in ('25', '35')], [44, 45])
        share = [round(r['kolda']['bugunku'][room]['canli']['calisma_payi'][1] * 100) for room in ('25', '35')]
        self.assertIn("≈%{}'inde (25 °C oda) ya da ≈%{}'sinde (35 °C oda)".format(*share), text)
        self.assertIn("≈%{}'inde (25 °C oda) ya da ≈%{}'sinde (35 °C oda)".format(*share), (heat.DATA.parent / 'BAKIS.md').read_text(encoding='utf-8'))
        pocket, plain = ([round(q[room][k]['bilek_yuzu'][2]) for k in ('canli', 'ard_arda') for room in ('25', '35')] for q in (r['hava_cebi_bugunku'], r['kolda']['bugunku']))
        self.assertEqual((plain, pocket), ([40, 41, 42, 44], [39, 39, 41, 42]))                 # README: "Hava cebi çizilmedi."
        self.assertEqual([round(self.at('islemci_siniri', room, 'algilayici 5 dusuk')['bilek_yuzu'][2]) for room in ('25', '35')], [43, 44])
        self.assertEqual([round(self.at('islemci_siniri', room, 'kayis gevsek')['bilek_yuzu'][2]) for room in ('25', '35')], [42, 42])
        self.assertEqual((high('dongu', '30/180 uykuda'), [round(self.at('dongu', room, '30/180 uyanık')['bilek_yuzu'][2]) for room in ('25', '35')]), ([39, 40], [41, 43]))
        self.assertEqual(max(r['kolda']['bugunku'][room]['canli']['en_kotu_birlesim'] for room in ('25', '35')), 42.4)
        self.assertTrue(all(44.5 <= v <= 46 for v in r['en_kotu_kose'].values()))
        for words in ('en kötüsü 42,4', '45–46 °C', 'canlı bakışta 43–44, ard arda okumada 44–45 °C', '41–43 °C', "%95'inin altında kaldığı", 'hesaptır, ölçüm değildir', 'işlemcinin tam altı', 'akım', '`chipTempC`', 'kartta denenmedi',
                      'Şarj en çok 25 °C odada'):
            self.assertIn(words, text)
        self.assertAlmostEqual(r['obur_olcum']['77,9'] - r['obur_olcum']['63,6'], 1.0, delta=0.3)
        self.assertGreater(r['kolda']['onceki']['35']['canli']['43_asan_pay'], 0.5)
        self.assertIn('ard arda okumada ' + '–'.join(str(round(r['kolda']['bugunku'][room]['ard_arda']['bilek_yuzu'][2])) for room in ('25', '35')) + ' °C', text)
        self.assertGreater(r['kolda']['bugunku']['35']['canli']['40_asan_pay'], 0.1)
        self.assertIn('Bu hâliyle kapak kapatılmaz', text)                                     # yukarıdaki paylar düşerse bu cümle yeniden düşünülür
        self.assertNotIn('çözüldü', text.lower())


if __name__ == '__main__':
    unittest.main()
