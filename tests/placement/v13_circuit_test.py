"""Modüllü saatin küçük devresi (hardware/v13-modullu/devre.json): her uç bağlı mı, teli var mı, karta sığıyor mu, listede mi?"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_circuit as circuit  # noqa: E402
import v13_module_cost as cost  # noqa: E402
import v13_module_fit as fit  # noqa: E402


class Circuit(unittest.TestCase):
    def setUp(self):
        self.c, self.d, self.money = circuit.load(), fit.load(), cost.load()

    def broken(self, change):
        c = copy.deepcopy(self.c)
        change(c)
        return circuit.net_errors(c) or circuit.wire_errors(c, self.d) + circuit.board_errors(c, self.d) + circuit.value_errors(c, self.d)

    def test_the_record_has_no_error(self):
        self.assertEqual(circuit.errors(self.c, self.d, self.money), [])

    def test_an_open_or_doubled_end_is_found(self):
        self.assertTrue(any('C2.2' in e for e in self.broken(lambda c: c['hatlar']['EKSI']['uclar'].remove('C2.2'))))
        self.assertTrue(any('iki ucu aynı' in e for e in self.broken(lambda c: (c['hatlar']['EKSI']['uclar'].remove('C1.2'), c['hatlar']['SES_1']['uclar'].append('C1.2')))))
        self.assertTrue(any('2 hatta' in e for e in self.broken(lambda c: c['hatlar']['D8']['uclar'].append('Q1.B'))))

    def test_motor_amplifier_and_sensor_are_fed_from_the_cell(self):
        # 1 Ocak 2027'ye kadar çizimde yalnız "besleme" yazıyordu; hangi uç olduğu belli değildi.
        at, v = circuit.net_of(self.c), circuit.values(self.c)
        for end in ('BT1.+', 'M1.+', 'U3.VCC', 'U2.VCC'):
            self.assertEqual(at[end], 'PIL+', end)
        self.assertGreater(v['raf_3v3_olsaydi_ma'], self.c['hesap']['raf_3v3_en_cok_ma'])      # 3V3 ucu neden olmaz
        self.assertNotIn('3V3', self.c['parcalar']['U1']['uclar'])

    def test_the_amplifier_stays_off_while_the_chip_boots(self):
        v, a = circuit.values(self.c), self.c['hesap']['anahtar']
        self.assertLess(v['yukseltec_hatti_acilista_v'], 0.85 * a['acilma_v'])
        self.assertGreater(v['hat_10k_olsaydi_v'], max(a['acilma_v'], a['mosfet_acilma_v']))      # eski değer: iki tür transistör de açılırdı
        self.assertTrue(any('açılışta kapalı' in e for e in self.broken(lambda c: c['parcalar']['R3'].__setitem__('ohm', 10000))))

    def test_the_switch_drop_does_not_enter_the_sound(self):
        def old(c):                                                                              # bölücünün altı kartın eksisinde
            c['hatlar']['YUKSELTEC_EKSI']['uclar'].remove('R7.2')
            c['hatlar']['EKSI']['uclar'].append('R7.2')
        self.assertTrue(any('kendi eksisinde' in e for e in self.broken(old)))
        self.assertLess(circuit.values(self.c)['dusumun_sese_payi'], 0.2)
        self.assertTrue(any('için az' in e for e in self.broken(lambda c: c['parcalar']['R2'].__setitem__('ohm', 4700))))

    def test_the_station_divider_is_the_one_the_dock_check_uses(self):
        self.assertTrue(any('istasyon' in e for e in self.broken(lambda c: c['parcalar']['R13'].__setitem__('ohm', 4700))))

    def test_the_reading_light_neither_burns_the_pin_nor_goes_dark(self):
        low, mid, high = circuit.values(self.c)['isik_ma']
        self.assertLess(low, mid)
        self.assertLessEqual(high, 20)
        for ohm in (1, 100):
            self.assertTrue(any('okuma ışığı' in e for e in self.broken(lambda c, r=ohm: c['parcalar']['R11'].__setitem__('ohm', r))), ohm)

    def test_every_part_sits_on_real_holes(self):
        def card(c):
            return c['yerlesim']['ara_kart_1']
        for words, change in (('yan yana olmayan', lambda c: card(c)['parcalar']['R6'].__setitem__(1, [4, 1])),
                              ('SOT-23', lambda c: card(c)['parcalar']['Q2'].__setitem__(0, [3, 0])),
                              ('hattında değil', lambda c: card(c)['delikler'].__setitem__('2,0', 'EKSI')),
                              ('iki parça', lambda c: card(c)['parcalar'].__setitem__('C1', [[1, 0], [2, 0]])),
                              ('yerleştirilmedi', lambda c: card(c)['parcalar'].pop('D1')),
                              ('yüksekliği', lambda c: c['yerlesim'].__setitem__('arka_tel_mm', 1.5))):
            self.assertTrue(any(words in e for e in self.broken(change)), words)

    def test_the_soldering_note_shows_the_recorded_holes(self):
        note = (ROOT / 'hardware' / 'v13-modullu' / 'DEVRE.md').read_text(encoding='utf-8')
        for card in ('ara_kart_1', 'ara_kart_2'):
            self.assertIn(f'<!-- {card} -->\n' + circuit.hole_table(self.c, card), note)

    def test_a_mirrored_transistor_is_refused(self):
        # 1. ve 2. uç yer değiştirirse kılıf ters döner: gerçek parça o deliklere öyle oturmaz.
        self.assertTrue(circuit._cell([[1, 1], [1, 2], [0, 1]]))
        self.assertFalse(circuit._cell([[1, 2], [1, 1], [0, 1]]))

    def test_a_wire_missing_from_the_drawing_is_found(self):
        d = copy.deepcopy(self.d)
        d['kablolar']['demet']['teller'].remove('besleme')
        self.assertTrue(any('besleme' in e for e in circuit.wire_errors(self.c, d)))

    def test_the_order_list_covers_every_small_part_with_a_spare(self):
        self.assertEqual(circuit.order_errors(self.c, self.money), [])
        less = copy.deepcopy(self.money)
        next(r for r in less['kalemler'] if 'BC817-40' in r.get('kodlar', {}))['adet'] = 2
        self.assertTrue(any('BC817-40' in e for e in circuit.order_errors(self.c, less)))


if __name__ == '__main__':
    unittest.main()
