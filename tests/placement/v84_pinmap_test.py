#!/usr/bin/env python3
"""hardware/v12-hissedilmez için bacak haritası, şema ve malzeme listesi denetimi.

Bacak kuralları (paket içi bellek, açılış bacakları, USB, derin uykudan uyandırma), depodaki gözden
geçirilmiş ESP32-S3FH4R2 sembolüyle bacak numarası eşleşmesi, I2C adres çakışması, şemanın üreticiyle
aynı olması ve kayıtlı ERC sonucunun bu şemaya ait olması sınanır. Bağımsız incelemede (21 Aralık 2026)
bulunan hataların geri gelmemesi için gerilim, denetçi, kamera sırası ve FPC yönü de burada denetlenir.
KiCad gerekmez.

  .tools/placement-python/bin/python -W error -m unittest tests/placement/v84_pinmap_test.py
"""
import copy
import csv
import json
import math
from pathlib import Path
import re
import sys
import unittest

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'scripts' / 'hardware'))
import v84_electronics_budget as budget  # noqa: E402
import v84_rev_a_schematic as sch  # noqa: E402

BASE = R / 'hardware' / 'v12-hissedilmez'
MAP = json.loads((BASE / 'pinmap.json').read_text(encoding='utf-8'))
ROWS = {r['gpio']: r for r in MAP['bacaklar']}
DESIGN = {p['ref']: p for p in json.loads((BASE / 'kicad' / 'design.json').read_text(encoding='utf-8'))}
CHOSEN = json.loads((BASE / 'parca-secimi.json').read_text(encoding='utf-8'))
OPEN = CHOSEN['govdeyle_secilecek']
PICK = {ref: {'parca': name, **q} for name, q in CHOSEN['parcalar'].items() for ref in q['ref']}


def nets():
    out = {}
    for p in DESIGN.values():
        for pin, net in p['pins'].items():
            if net:
                out.setdefault(net, []).append((p['ref'], pin))
    return out


def ohm(ref):
    m = re.match(r'([\d.]+)([kM]?)', DESIGN[ref]['value'])
    return float(m[1]) * {'': 1, 'k': 1e3, 'M': 1e6}[m[2]]


def crcw0201(value):
    """Vishay 20052 s. 2: CRCW0201 + değer (4 karakter; R, K ondalık yeri) + F (±%1) + K (±100 ppm/K, 47 Ω'dan) ya da N (±200) + ED; sıfır ohm: 0000Z0ED."""
    if not value:
        return 'CRCW02010000Z0ED'
    scale, letter = (1e3, 'K') if value >= 1e3 else (1.0, 'R')
    return f"CRCW0201{f'{value / scale:#.3g}'.replace('.', letter)}F{'K' if value >= 47 else 'N'}ED"


def contact_gap(g, size, x):
    """Kart altı ile gömülü pedin iç ucu arası (mm). Ped, SCAD'deki pad_phi gibi bilek ekseninden ışınsal çıkar."""
    r = budget.R_I[size]
    return g['pcb']['z0'] - budget.floor_z(g, x * (r + g['floor']) / r, r)


def key_cell_gap(size):
    """Tuş yığınının altı ile (şişme paylı) pil hücresinin üstü arası, mm; SCAD'deki key_stacks ve cells kesitinden."""
    text = budget.SCAD.read_text(encoding='utf-8')
    v, g, r_i = budget.scad_vars(text), budget.geometry(text), budget.R_I[size]
    line = re.search(r'^CELL_XC = (.*?);', text, re.M)[1]
    xc = float(dict(re.findall(r'"(\w+)" \? ([\d.]+)', line)).get(size) or re.search(r': ([\d.]+)$', line)[1])
    thin, thick = map(float, re.search(r'^CELL_SZ = .*"XL" \? ([\d.]+) : ([\d.]+)\]', text, re.M).groups())
    base = r_i + g['floor'] + 0.2                                                  # CELL_RB
    sin, top = xc / base, base + (thin if size == 'XL' else thick)
    cos = math.sqrt(1 - sin * sin)
    under = g['r_o'] - (g['wall'] + v['STACK_GAP'] + v['CAP_DEPTH'] + v['STACK_T'])
    tilt, half, out = math.radians(v['KEY_PHI']), v['KEY_W'] / 2 + 0.15, []
    for i in range(-620, 621):
        x, z = sin * top + cos * i / 100, cos * top - sin * i / 100 - r_i
        if abs(x * math.cos(tilt) - (z + g['r_ref']) * math.sin(tilt)) <= half:
            out.append(under - math.hypot(x, z - (g['t_c'] - g['r_o'])))
    return min(out)


def lid_field(magnet, shift, hall):
    """Kapaktaki disk mıknatısın Hall noktasındaki alanı (mT, SCAD eksenleri): disk küçük dipollere bölünür.

    Mıknatıs kapağın iç yüzünde, ekseni kapağa dik, üst kenardan 0,2 mm içeride. Demir ve komşu mıknatıslar hesapta yok.
    """
    v = budget.scad_vars(budget.SCAD.read_text(encoding='utf-8'))
    d, t = magnet['cap_mm'], magnet['kalinlik_mm']
    s, c = math.sin(math.radians(v['CAM_TILT'])), math.cos(math.radians(v['CAM_TILT']))
    axis, n, h = (0.0, s, c), 12, magnet['cap_mm'] / 12
    y0, z0 = -(v['SH_Y'] / 2 - d / 2 - 0.2), -v['SH_T'] - 0.05
    grid = [(h * (i + 0.5) - d / 2, h * (j + 0.5) - d / 2) for i in range(n) for j in range(n)]
    grid = [(a, b) for a, b in grid if a * a + b * b <= d * d / 4]
    k = magnet['br_t'][0] * 1e3 * (math.pi * d * d / 4 * t / len(grid) / 2) / (4 * math.pi)
    out = [0.0, 0.0, 0.0]
    for a, b in grid:
        for z in (z0 + t / 4, z0 + 3 * t / 4):
            at = (a + shift, v['CAM_O'][1] + (y0 + b) * c + z * s, v['CAM_O'][2] - (y0 + b) * s + z * c)
            r = [p - q for p, q in zip(hall, at)]
            far, dot = math.hypot(*r), sum(p * q for p, q in zip(axis, r))
            out = [o + k * (3 * dot * p / far ** 5 - q / far ** 3) for o, p, q in zip(out, r, axis)]
    return out


def farad(ref):
    m = re.match(r'([\d.]+)([unp])F', DESIGN[ref]['value'])
    return round(float(m[1]) * {'u': 1e-6, 'n': 1e-9, 'p': 1e-12}[m[2]], 15)


def curve(points, x):
    """{'3.2': 26, ...} noktaları arasında doğrusal ara değer; (0, 0) eğrinin başıdır, son noktanın ötesi okunmamıştır."""
    table = [(0.0, 0.0)] + sorted((float(k), v) for k, v in points.items())
    for (a, p), (b, r) in zip(table, table[1:]):
        if a <= x <= b:
            return p + (r - p) * (x - a) / (b - a)
    raise ValueError(f'{x} V eğride okunmadı')


def effective_uf(part, volt, sign=-1):
    """DC öngerilimde kalan kapasite; sign=-1 en kötü alt, +1 üst uç (üretim payı ve X5R sıcaklık payı)."""
    return part['uF'] * (1 - curve(part['dc_kaybi_yuzde'], volt) / 100) * (1 + sign * part['tolerans']) * (1 + sign * CHOSEN['sicaklik_payi_x5r'])


def can_pull_low(net, design=DESIGN):
    """Bu hatta (seri dirençlerin öbür yanı dahil) düşük seviye tutabilen, işlemci dışındaki bacaklar."""
    rails, seen, queue, out = {'GND', '3V2', 'VSYS', 'CAM_2V8'}, set(), [net], []
    while queue:
        now = queue.pop()
        seen.add(now)
        for p in design.values():
            for pin, other in p['pins'].items():
                if other != now or p['ref'] == 'U1':
                    continue
                if p['ref'][0] == 'R' and p['ref'][1:].isdigit():
                    queue += [n for n in p['pins'].values() if n not in rails | seen]
                elif not p['ref'].startswith('TP'):
                    kind = next(q[1] for q in sch.pins_of(sch.load_symbol(p['lib'])) if sch.child(q, 'number')[1] == pin)
                    if kind != 'input' or now.startswith(('I2C_', 'CAM_S')):      # I2C kölesi saati de düşük tutabilir
                        out.append(f"{p['ref']}.{pin}")
    return out


class PinmapTest(unittest.TestCase):
    def test_every_usable_gpio_once(self):
        usable = set(range(0, 22)) | set(range(33, 49))
        self.assertEqual(len(MAP['bacaklar']), len(ROWS))
        self.assertEqual(set(ROWS), usable)
        self.assertFalse(set(ROWS) & set(MAP['kurallar']['yok'] + MAP['kurallar']['paket_ici_bellek']))
        self.assertEqual(len({r['qfn56'] for r in ROWS.values()}), len(ROWS))

    def test_signals_are_unique(self):
        for rev in ('rev_a', 'rev_b'):
            names = [r[rev] for r in ROWS.values() if r[rev]]
            self.assertEqual(len(names), len(set(names)), rev)

    def test_rev_b_extends_rev_a(self):
        """Rev A yazılımı Rev B'de aynı bacakları kullanır; eklenen yalnız modem hattıdır."""
        for g, r in ROWS.items():
            if r['rev_a']:
                self.assertEqual(r['rev_a'], r['rev_b'], g)
            else:
                self.assertTrue(r['rev_b'].startswith('NRF_'), g)

    def test_strapping_pins(self):
        self.assertEqual(ROWS[0]['rev_a'], 'I2S_DOUT')         # yalnız yükseltecin girişi; açılışta çekme direnciyle yüksek
        self.assertEqual(ROWS[11]['rev_a'], 'I2C_SCL')
        self.assertEqual(ROWS[45]['rev_a'], 'LED_PWM')
        self.assertEqual(ROWS[46]['rev_a'], 'AMP_SD')
        for g in MAP['kurallar']['acilis_yuksek'] + MAP['kurallar']['acilis_dusuk']:
            self.assertFalse(ROWS[g]['rev_a'].startswith('KEY_'), 'tuş açılış bacağında olamaz')
            self.assertNotEqual(ROWS[g]['rev_a'], 'IRQ_SHARED')

    def test_strapping_resistors_exist_in_the_schematic(self):
        def pulled(net, rail):
            return [p['ref'] for p in DESIGN.values() if p['ref'][0] == 'R' and not p['dnp'] and set(p['pins'].values()) == {net, rail}]
        self.assertEqual([DESIGN[r]['value'] for r in pulled('I2S_DOUT', '3V2')], ['10k'])
        self.assertTrue(pulled('LED_PWM', 'GND'))
        self.assertTrue(pulled('AMP_SD', 'GND'))
        self.assertFalse(pulled('I2S_DOUT', 'GND'))

    def test_nothing_can_hold_a_strapping_pin(self):
        for g in MAP['kurallar']['acilis_yuksek'] + MAP['kurallar']['acilis_dusuk']:
            self.assertEqual(can_pull_low(ROWS[g]['rev_a']), [], f'GPIO{g}')
        self.assertIn('TP5', [ref for ref, _ in nets()['I2S_DOUT']])
        # Denetçinin kendisi: eski atama (GPIO0 = I2C saati) ve tuş hattı yakalanmalı.
        self.assertIn('U2.13', can_pull_low('I2C_SCL'))
        self.assertTrue(can_pull_low('KEY_READ'))
        self.assertTrue(can_pull_low('IRQ_SHARED'))
        broken = copy.deepcopy(DESIGN)
        broken['J6']['pins']['1'] = 'I2S_DOUT'
        self.assertEqual(can_pull_low('I2S_DOUT', broken), ['J6.1'])

    def test_usb_and_wakeup(self):
        self.assertEqual((ROWS[19]['rev_a'], ROWS[20]['rev_a']), ('USB_DM', 'USB_DP'))
        low, high = MAP['kurallar']['rtc_uyandirma']
        at = {r['rev_a']: g for g, r in ROWS.items() if r['rev_a']}
        for name in MAP['kurallar']['uyandiranlar']:
            self.assertTrue(low <= at[name] <= high, name)

    def test_i2c_addresses_do_not_collide(self):
        for bus in MAP['i2c'].values():
            values = [int(v, 16) for v in bus['adresler'].values()]
            self.assertEqual(len(values), len(set(values)))
            self.assertTrue(all(0x08 <= v <= 0x77 for v in values))

    def test_numbers_match_the_reviewed_symbol(self):
        """QFN56 numaraları pinmap'ten bağımsız kaynakla, depodaki sembolün bacak adlarıyla karşılaştırılır."""
        sym = sch.load_symbol('RehberMCU:ESP32_S3FH4R2')
        name = {sch.child(p, 'number')[1]: sch.child(p, 'name')[1] for p in sch.pins_of(sym)}
        special = {15: 'XTAL_32K_P', 16: 'XTAL_32K_N', 39: 'MTCK', 40: 'MTDO', 41: 'MTDI', 42: 'MTMS', 43: 'U0TXD', 44: 'U0RXD'}
        for g, r in ROWS.items():
            label = name[str(r['qfn56'])]
            if g in special:
                self.assertEqual(label, special[g])
            else:
                self.assertRegex(label, rf'^GPIO{g}(\D|$)')


class SchematicTest(unittest.TestCase):
    def test_files_match_the_generator(self):
        for name, text in sch.build().items():
            self.assertEqual((sch.OUT / name).read_text(encoding='utf-8'), text, name)

    def test_recorded_erc_is_clean_and_current(self):
        erc = json.loads((sch.OUT / 'erc.json').read_text(encoding='utf-8'))
        self.assertEqual((erc['hata'], erc['uyari']), (0, 0))
        self.assertEqual(erc['baglanti_listesi_farki'], [])
        self.assertEqual(erc['sema_sha256'], sch.digest(sch.build()), 'şema değişti: --erc ile yeniden koşulmalı')

    def test_no_single_ended_net(self):
        lonely = {n: p for n, p in nets().items() if len(p) < 2}
        self.assertEqual(lonely, {})

    def test_mcu_follows_the_pinmap(self):
        for r in ROWS.values():
            self.assertEqual(DESIGN['U1']['pins'][str(r['qfn56'])], r['rev_a'], r['gpio'])

    def test_charging_is_off_by_default(self):
        self.assertTrue(DESIGN['R204']['dnp'])
        self.assertEqual(set(DESIGN['R203']['pins'].values()), {'VSYS', 'CHG_CE_N'})
        self.assertEqual(set(DESIGN['R206']['pins'].values()), {'CHG_GATE', 'GND'})
        self.assertEqual({p['ref'] for p in DESIGN.values() if 'CHG_CE_N' in p['pins'].values()}, {'U2', 'R203', 'R204'})

    def test_rail_and_input_limit(self):
        self.assertIn('102k', DESIGN['R210']['value'])         # TPS62840DLC Tablo 1: 3,2 V
        table = (R / 'hardware/v10/research/camera-protected-power/sources/tps62840.txt').read_text(encoding='utf-8', errors='replace')
        self.assertRegex(table, r'1\.5\s+3\.2\s+3\.49\s+97\.92 k\s+102 k')
        self.assertEqual(DESIGN['R200']['value'].split()[0], '4.99k')
        self.assertFalse([n for n in nets() if '3V0' in n], 'eski hat adı kaldı')
        # Hat en düşükte işlemcinin 3,0 V alt sınırının, en yüksekte kamera çıkışının okunabildiği seviyenin içinde.
        low, high = budget.V_RAIL * 0.985, budget.V_RAIL * 1.015
        self.assertGreater(low, 3.0)
        self.assertLess(0.75 * (high + 0.03), 0.9 * 2.8 * 0.985)         # %100 kipe yakınken ayar 30 mV yükselir

    def test_supervisor_resets_before_the_cpu_leaves_its_range(self):
        u = DESIGN['U14']
        self.assertIn('TPS3808G01', u['value'])
        self.assertEqual((u['pins']['6'], u['pins']['2'], u['pins']['1']), ('MCU_EN', 'VMON', '3V2'))
        kind = {sch.child(p, 'number')[1]: p[1] for p in sch.pins_of(sch.load_symbol(u['lib']))}
        self.assertEqual(kind['6'], 'open_collector')
        self.assertEqual(set(DESIGN['R111']['pins'].values()), {'3V2', 'VMON'})
        self.assertEqual(set(DESIGN['R112']['pins'].values()), {'VMON', 'GND'})
        # Eşik 0,405 V ± %2, dirençler ± %1, giriş kaçağı ± 25 nA (TI SBVS050)
        top, bottom, leak = ohm('R111'), ohm('R112'), 25e-9
        high = 0.405 * 1.02 * (1 + top * 1.01 / (bottom * 0.99)) + leak * top
        low = 0.405 * 0.98 * (1 + top * 0.99 / (bottom * 1.01)) - leak * top
        self.assertLess(high, 3.0, 'izin verilen gerilimde boş yere sıfırlar')
        self.assertGreater(low, 2.7)
        self.assertLess(high * 1.03, budget.V_RAIL * 0.985, 'histerezis yüzünden sıfırlamada kalabilir')

    def test_stop_key_can_reset_through_the_charger(self):
        self.assertEqual({r for r, _ in nets()['KEY_STOP_K']}, {'J6', 'U2', 'D2'})
        self.assertEqual(DESIGN['U2']['pins']['7'], 'KEY_STOP_K')
        # QON içeriden 5 V'a çekilir: işlemci bacağına yalnız diyotla bağlanabilir (katot tuşta).
        self.assertEqual(DESIGN['D2']['pins'], {'1': 'KEY_STOP_K', '2': 'KEY_STOP'})
        self.assertEqual({r for r, _ in nets()['KEY_STOP']}, {'U1', 'R105', 'D2'})

    def test_camera_rails_come_up_in_order(self):
        self.assertEqual(DESIGN['U4']['pins']['3'], 'CAM_PWR_EN')
        self.assertEqual(DESIGN['U5']['pins']['3'], 'CAM_DVDD_EN')
        self.assertEqual(set(DESIGN['R404']['pins'].values()), {'CAM_2V8', 'CAM_DVDD_EN'})
        self.assertEqual(set(DESIGN['C404']['pins'].values()), {'CAM_DVDD_EN', 'GND'})
        rc = ohm('R404') * farad('C404')
        self.assertGreater(rc * math.log(2.8 / (2.8 - 0.3)), 1.1e-3)      # en düşük EN eşiğinde bile 2,8 V oturmuş
        self.assertGreater(2.8 * 500e3 / (500e3 + ohm('R404')), 1.1)       # EN iç aşağı çekmesiyle bile açılır

    def test_camera_reset_waits_with_real_capacitors(self):
        """OV3660 2.4.2: DVDD oturduktan sonra t2 + t3 = 6 ms RESET düşük kalmalı. Kondansatör payları ve öngerilim dahil."""
        low = ohm('R403') * 0.99 * effective_uf(PICK['C405'], 0.7 * 2.8) * 1e-6
        high = ohm('R403') * 1.01 * PICK['C405']['uF'] * 1e-6 * (1 + PICK['C405']['tolerans']) * 1.15
        slow_en = ohm('R404') * 1.01 * farad('C404') * (1 + PICK['C404']['tolerans']) * 1.15
        dvdd = 1.2e-3 + slow_en * math.log(2.8 / (2.8 - 1.1)) + 0.8e-3      # TPS7A02 tSTR en çok: 2,8 V'ta 1,2 ms, 1,5 V'ta 0,8 ms
        self.assertGreater(low * math.log(1 / 0.7), dvdd + 6e-3)
        # Yazılım süreleri (README): PWDN 15 ms'te iner, t3 ≥ 1 ms; SCCB, RESET yükseldikten (0,7 × 2,8 V) 20 ms sonra
        self.assertGreater(low * math.log(1 / 0.7), 16e-3)
        text = (BASE / 'README.md').read_text(encoding='utf-8')
        wait = int(re.search(r'en az (\d+) ms sonra ilk SCCB', text)[1]) * 1e-3
        self.assertGreater(15e-3 + wait, high * math.log(1 / 0.3) + 20e-3)
        off = int(re.search(r'Yeniden açmadan önce en az (\d+) ms', text)[1]) * 1e-3
        self.assertLess(math.exp(-off / high), 0.1)

    def test_camera_analog_supply_is_filtered(self):
        self.assertEqual(DESIGN['J4']['pins']['4'], 'CAM_AVDD')           # kamera 4 (AVDD) = ped 4
        self.assertEqual(set(DESIGN['FB400']['pins'].values()), {'CAM_2V8', 'CAM_AVDD'})
        self.assertEqual(DESIGN['C406']['value'].split()[0], '1uF')

    def test_amplifier_cannot_overdrive_the_speaker(self):
        # GAIN_SLOT 100 kΩ ile VDD'ye: 3 dB. Tam ölçek 2,1 dBV + 3,6 dB (üst sınır), 8 Ω − %15
        self.assertEqual((set(DESIGN['R603']['pins'].values()), ohm('R603')), ({'AMP_GAIN', 'VSYS'}, 100e3))
        self.assertLess(10 ** ((2.1 + 3.6) / 10) / 8, budget.PEAK['hoparlor_w'][0])
        self.assertNotIn('6dB', DESIGN['U6']['footprint'])

    def test_small_findings_stay_fixed(self):
        def caps(net):
            return sorted(farad(r) for r, _ in nets()[net] if r[0] == 'C' and DESIGN[r]['value'][0].isdigit())
        self.assertEqual(caps('MCU_VDD_SPI'), [100e-9, 1e-6])
        self.assertEqual(caps('MCU_RF_3V2'), [1e-6, 10e-6])
        self.assertEqual(caps('CAM_RESET_N'), [1e-6])
        self.assertEqual((set(DESIGN['R604']['pins'].values()), ohm('R604')), ({'I2S_DIN', 'GND'}, 100e3))
        self.assertEqual((set(DESIGN['R110']['pins'].values()), ohm('R110')), ({'LOG_TXD', 'LOG_TXD_S'}, 499))
        self.assertEqual(DESIGN['TP4']['pins']['1'], 'LOG_TXD_S')

    def test_haptic_driver_pins_match_ti(self):
        # TI SLOS854D, YZF: A1 EN, A2 REG, A3 OUT+, B1 IN/TRIG, B2 SDA, B3 GND, C1 SCL, C2 VDD, C3 OUT−
        self.assertEqual(DESIGN['U7']['pins'], {'A1': '3V2', 'A2': 'HAP_REG', 'A3': 'HAP_P', 'B1': 'GND', 'B2': 'I2C_SDA', 'B3': 'GND',
                                                'C1': 'I2C_SCL', 'C2': 'VSYS', 'C3': 'HAP_N'})
        name = {sch.child(p, 'number')[1]: sch.child(p, 'name')[1] for p in sch.pins_of(sch.load_symbol(DESIGN['U7']['lib']))}
        self.assertEqual(name, {'A1': 'EN', 'A2': 'REG', 'A3': 'OUT+', 'B1': 'IN/TRIG', 'B2': 'SDA', 'B3': 'GND', 'C1': 'SCL', 'C2': 'VDD', 'C3': 'OUT-'})
        text = next((sch.OUT / 'footprints').glob('*/' + DESIGN['U7']['footprint'].split(':')[1] + '.kicad_mod')).read_text(encoding='utf-8')
        self.assertEqual(set(re.findall(r'\(pad "([A-C]\d)"', text)), set(name))

    def test_drafts_cannot_reach_the_board(self):
        for ref in ('MK1', 'MK2'):
            self.assertTrue(DESIGN[ref]['lib'].startswith('RehberTaslak:'))
            self.assertEqual(DESIGN[ref]['footprint'], '')
            self.assertFalse(any(p.isdigit() for p in DESIGN[ref]['pins']))
        self.assertEqual({p['ref'] for p in DESIGN.values() if p['lib'].startswith('RehberTaslak:')}, {'MK1', 'MK2'})
        self.assertEqual({DESIGN['MK1']['pins']['LR'], DESIGN['MK2']['pins']['LR']}, {'GND', '3V2'})

    def test_footprints_exist_locally(self):
        for p in DESIGN.values():
            if p['footprint']:
                lib, name = p['footprint'].split(':')
                self.assertTrue((sch.OUT / 'footprints' / f'{lib}.pretty' / f'{name}.kicad_mod').exists(), p['footprint'])


class CameraFlexTest(unittest.TestCase):
    """Yanlış FPC yönünde 1,5 V modülün toprağına gider. Yön çizildi (v84_camera_flex_test.py hesabı sınar), ama satıcı
    çizimi görülmedi: SİPARİŞ ENGELİ notu hiçbir durumda kalkmaz, yalnız nedeni değişir."""

    WAITING = 'yön çizildi; satıcı çizimi bu çizimle karşılaştırılmadan sipariş verilmez'

    CAMERA = {2: 'GND', 3: 'CAM_SDA', 4: 'CAM_AVDD', 5: 'CAM_SCL', 6: 'CAM_RESET_N', 7: 'CAM_VSYNC', 8: 'CAM_PWDN', 9: 'CAM_HREF', 10: 'CAM_1V5',
              11: 'CAM_2V8', 12: 'CAM_D7', 13: 'CAM_XCLK_S', 14: 'CAM_D6', 15: 'GND', 16: 'CAM_D5', 17: 'CAM_PCLK', 18: 'CAM_D4', 19: 'CAM_D0',
              20: 'CAM_D3', 21: 'CAM_D1', 22: 'CAM_D2'}

    def built(self, direction, evidence):
        pinmap = copy.deepcopy(MAP)
        pinmap['kamera_fpc'].update(yon=direction, kanit=evidence)
        files = sch.build(pinmap)
        return next(p for p in json.loads(files['design.json']) if p['ref'] == 'J4'), files['kamera.kicad_sch']

    def test_order_block_stays_and_says_why(self):
        drawing = 'hardware/v12-hissedilmez/README.md'                     # var olan herhangi bir dosya
        for direction, evidence in ((None, None), ('karta', None), ('karta', 'yok/boyle/cizim.pdf'), (None, drawing)):
            j4, sheet = self.built(direction, evidence)
            for text in (j4['note'], sheet):
                self.assertIn('SİPARİŞ ENGELİ', text, (direction, evidence))
                self.assertIn('FPC yönü çizilmedi', text)
                self.assertNotIn(self.WAITING, text)
        for direction, pads in (('karta', 'ped n = kamera 25 - n'), ('karttan_uzaga', 'ped n = kamera n')):
            j4, sheet = self.built(direction, drawing)
            for text in (j4['note'], sheet):
                self.assertIn('SİPARİŞ ENGELİ', text, direction)
                self.assertIn(self.WAITING, text)
                self.assertIn(pads + ')', text)
                self.assertNotIn('çizilmedi', text)
        with self.assertRaises(ValueError):
            self.built('bilinmiyor', drawing)

    def test_mapping_follows_the_direction(self):
        for direction, pad in (('karta', lambda n: 25 - n), ('karttan_uzaga', lambda n: n)):
            j4, _ = self.built(direction, None)
            self.assertEqual({int(k): v for k, v in j4['pins'].items() if v}, {pad(n): net for n, net in self.CAMERA.items()}, direction)

    def test_wrong_direction_is_destructive(self):
        """Engelin gerekçesi: takılan yön yanlışsa 1,5 V hattı kameranın toprak bacağına değer."""
        pads = {int(k): v for k, v in self.built('karta', None)[0]['pins'].items()}
        self.assertEqual((pads[15], self.CAMERA[15]), ('CAM_1V5', 'GND'))
        self.assertEqual((pads[10], self.CAMERA[10]), ('GND', 'CAM_1V5'))

    def test_saved_state_waits_for_the_vendor_drawing(self):
        fpc = MAP['kamera_fpc']
        self.assertEqual((fpc['yon'], fpc['kanit']), ('karttan_uzaga', 'hardware/v12-hissedilmez/kamera-fpc.svg'))
        self.assertTrue((R / fpc['kanit']).is_file())
        readme = (BASE / 'README.md').read_text(encoding='utf-8')
        product = (R / 'docs' / 'architecture' / 'FINAL_URUN.md').read_text(encoding='utf-8')
        with (BASE / 'BOM.csv').open(encoding='utf-8', newline='') as f:
            bom = next(r for r in csv.DictReader(f) if r['ref'] == 'J4')['durum']
        for name, text in (('J4', DESIGN['J4']['note']), ('README', readme), ('FINAL_URUN', product), ('BOM', bom)):
            self.assertIn('SİPARİŞ ENGELİ', text, name)
            self.assertIn('satıcı çizimi', text, name)
        self.assertIn('kamera-fpc.svg', readme)

    def test_symmetric_proposal_is_safe_both_ways(self):
        """README'deki önerilen modül sırası: besleme ve toprak bacakları n ile 25 − n'de aynı hatta."""
        order = {int(k): v for k, v in MAP['kamera_fpc']['onerilen_modul_sirasi'].items()}
        self.assertEqual(set(order), set(range(1, 25)))
        rail = {'AGND': 'GND', 'DGND': 'GND', 'AVDD': '2V8', 'DOVDD': '2V8', 'DVDD': '1V5'}
        for n, name in order.items():
            self.assertEqual(rail.get(name), rail.get(order[25 - n]), n)
        signals = [v for v in order.values() if v not in rail and v != 'NC']
        self.assertEqual(len(signals), len(set(signals)))
        self.assertEqual(set(signals), {'SDA', 'SCL', 'RESET', 'VSYNC', 'PWDN', 'HREF', 'PCLK', 'XCLK'} | {f'D{i}' for i in range(8)})
        self.assertEqual(order[25 - next(n for n, v in order.items() if v == 'RESET')], 'NC')
        self.assertEqual(order[25 - next(n for n, v in order.items() if v == 'SDA')], 'SCL')


class BomTest(unittest.TestCase):
    def setUp(self):
        with (BASE / 'BOM.csv').open(encoding='utf-8', newline='') as f:
            self.rows = list(csv.DictReader(f))
        self.refs = [r for row in self.rows for r in row['ref'].split()]

    def test_radio_coil_is_a_real_low_resistance_part(self):
        """Espressif modül şeması: 2,0 nH ± 0,1 nH, tercihen ≥ 500 mA; direnci gerilim hesabındakiyle aynı parça."""
        self.assertEqual(DESIGN['L100']['value'], '0402DC-2N0XJRW')
        self.assertEqual(set(DESIGN['L100']['pins'].values()), {'3V2', 'MCU_RF_3V2'})
        row = next(r for r in self.rows if r['ref'] == 'L100')
        self.assertEqual(row['parca'], '0402DC-2N0XJRW')
        self.assertIn('35 mΩ', row['islev'])
        self.assertIn('0402DC-2N0', budget.PEAK['radyo_bobini_ohm'][1])

    def test_bom_covers_schematic_and_budget(self):
        self.assertEqual(len(self.refs), len(set(self.refs)))
        self.assertEqual(set(DESIGN) - set(self.refs), set())
        in_budget = set()
        for q in budget.PARTS:
            if 'A' not in q['variants']:
                continue
            m = re.fullmatch(r'([A-Z]+)(\d+)-[A-Z]*(\d+)', q['ref'])
            names = [f'{m[1]}{i}' for i in range(int(m[2]), int(m[3]) + 1)] if m else [q['ref']]
            if q['at'] != 'POGO':
                self.assertEqual(len(names), q['qty'], q['ref'])
            in_budget |= set(names)
        self.assertEqual(set(DESIGN) - in_budget, set())
        self.assertEqual(in_budget - set(self.refs), set())

    def test_part_numbers_need_a_repo_source(self):
        for row in self.rows:
            if row['ref'] != 'J1':
                self.assertEqual(int(row['adet']), len(row['ref'].split()), row['ref'])
            self.assertTrue(row['parca'], row['ref'])
            named = row['parca'] not in ('seçilecek', 'kart bakırı', 'özel', 'özel sipariş')
            if row['kaynak'].startswith('https://'):
                # Depoya indirilmeyen üretici belgesi: adres açık, eksik kopya durumda yazılı, fiyat iddiası yok.
                self.assertIn('veri sayfası depoda yok', row['durum'], row['ref'])
                self.assertFalse(row['birim_usd'], row['ref'])
                continue
            if named or row['birim_usd']:
                self.assertTrue((R / row['kaynak']).is_file(), row['ref'])
            if named:
                word = re.split(r'[ (]', row['parca'].replace('PUI ', '').replace('Molex ', ''))[0]
                word = re.sub(r'(YKR|DLCR|AEWL\+T|=P2|-2R2M.*|-102MEC|-WP-R|A1|YZFR|DRVR)$', '', word)
                self.assertIn(word, (R / row['kaynak']).read_text(encoding='utf-8'), row['ref'])


class SelectionTest(unittest.TestCase):
    """Seçilen parçaların okunan değerleri (parca-secimi.json) şemanın ve komşu yongaların şartlarını sağlıyor mu.

    Şartların kaynağı: BQ25628 SLUSEG4C, TPS62840 ve TPS7A02 (depoda), DRV2605L SLOS854D, ESP32-S3 donanım kılavuzu.
    """

    def setUp(self):
        with (BASE / 'BOM.csv').open(encoding='utf-8', newline='') as f:
            self.rows = {r: row for row in csv.DictReader(f) for r in row['ref'].split()}

    def test_bom_and_schematic_use_the_chosen_parts(self):
        for ref, q in PICK.items():
            row = self.rows[ref]
            self.assertEqual((row['parca'], row['kaynak']), (q['parca'], q['adres']), ref)
            if ref[0] == 'C':
                self.assertAlmostEqual(farad(ref) * 1e6, q['uF'], places=9, msg=ref)
                self.assertIn(f"{q['anma_v']:g}V", DESIGN[ref]['value'], ref)
            elif ref[0] == 'R':                                                    # şemada numara değil değer yazar
                self.assertEqual(q['ohm'], ohm(ref), ref)
            elif ref in DESIGN:
                self.assertIn(q['parca'], DESIGN[ref]['value'], ref)
            if ref in DESIGN:
                self.assertTrue(DESIGN[ref]['footprint'], ref)
        self.assertFalse([p['ref'] for p in DESIGN.values() if 'seçilecek' in p['value'] and not p['ref'].startswith('MK')])

    def test_open_rows_say_why(self):
        for ref, row in self.rows.items():
            if row['parca'] == 'seçilecek' and ref not in ('MK1', 'MK2', 'BT1', 'BT2'):
                self.assertTrue(row['durum'].startswith('açık: '), ref)

    def test_heights_in_the_budget_cover_the_chosen_parts(self):
        for q in budget.PARTS:
            m = re.fullmatch(r'([A-Z]+)(\d+)(?:-[A-Z]*(\d+))?', q['ref'])
            for i in range(int(m[2]), int(m[3] or m[2]) + 1):
                part = PICK.get(f'{m[1]}{i}', {})
                if m[1] != 'M' and 'yukseklik_en_cok_mm' in part:
                    self.assertGreaterEqual(q['z'], part['yukseklik_en_cok_mm'], f'{m[1]}{i}')

    def test_mosfets_switch_from_3v2(self):
        for ref in ('Q1', 'Q2'):
            self.assertLessEqual(PICK[ref]['rds_en_cok_ohm']['2.5'], 0.3)        # kapı 3,2 V: 2,5 V değeri kötü durumdur
            self.assertGreater(PICK[ref]['vgs_en_cok_v'], 3.3)
        # Q1 kapalıyken sızıntı şarjı açmamalı: BQ25628 CE düşük ≤ 0,4 V, yüksek ≥ 0,78 V
        self.assertGreater(3.0 - PICK['Q1']['idss_en_cok_ua_25c'] * 1e-6 * ohm('R203'), 0.78)
        # LED sürerken Q2'nin düşüşü akım direncininkinin yanında küçük
        self.assertLess(PICK['Q2']['rds_en_cok_ohm']['2.5'], 0.02 * ohm('R800'))

    def test_stop_diode(self):
        q = PICK['D2']
        a, b = q['vf_en_cok_v']['0.1'], q['vf_en_cok_v']['1']
        drop = a + (b - a) * math.log10(0.3 / 0.1)                                 # iki okunan nokta arasında logaritmik
        self.assertLessEqual(drop, 0.30)
        self.assertGreater(ohm('R105'), 3.2 / 0.35e-3)                             # akım gerçekten ≈0,3 mA
        self.assertLess(drop + q['vf_0c_ek_tipik_v'], min(0.4, 0.25 * 3.2))
        # Sevk kipinde 3V2 kapalıdır: ters sızıntı QON'u (iç çekme 250 kΩ) 1,3 V altına çekerse tuş basılı sanılır.
        leak = {t: i * 1e-6 for t, i in q['ters_sizinti_tipik_ua_5v'].items()}
        self.assertGreater(5.0 - leak['85'] * 250e3, 1.3)
        self.assertGreater(3.0 - leak['75'] * 250e3, 1.3)                          # iç çekme boş pilden beslenirse
        self.assertLess(3.0 - leak['85'] * 250e3, 1.3)                             # 85 °C'de o durumda yetmez: BOM'da yazılı
        self.assertIn('85 °C', self.rows['D2']['durum'])

    def test_input_clamp_protects_the_charger(self):
        q = PICK['D1']
        self.assertGreaterEqual(q['calisma_v'], 5.0 * 1.05)
        self.assertLess(q['kiskac_v']['5'], 18.0)                                  # BQ25628: önerilen en çok 18 V, mutlak 26 V
        for ref in ('C200', 'C204', 'C207'):                                       # kıskaç gerilimini gören kondansatörler
            self.assertGreater(PICK[ref]['anma_v'], q['kiskac_v']['5'], ref)

    def test_crystal_load_matches_its_capacitors(self):
        stray = 2.5                                                                # pF, varsayım: kart çizilmedi
        load = 1 / (1 / PICK['C108']['uF'] + 1 / PICK['C109']['uF']) * 1e6 + stray
        self.assertAlmostEqual(load, PICK['Y1']['yuk_kapasitesi_pf'], delta=0.5)
        self.assertLessEqual(PICK['Y1']['sapma_ppm_25c'], 10)
        self.assertIn('ayarlanacak', DESIGN['C108']['value'])

    def test_ferrite_keeps_the_analog_supply(self):
        self.assertLessEqual(PICK['FB400']['dc_direnci_en_cok_ohm'], 0.5)
        self.assertLess(PICK['FB400']['dc_direnci_en_cok_ohm'] * 0.028, 0.015)
        self.assertGreater(PICK['FB400']['akim_ma'], 28)

    def test_capacitors_keep_enough_under_bias(self):
        def worst(ref, volt):
            return effective_uf(PICK[ref], volt)
        self.assertGreaterEqual(worst('C401', 2.8), 0.5)                           # TPS7A02: etkin çıkış 0,5-22 µF
        self.assertGreaterEqual(worst('C403', 1.5), 0.5)
        self.assertGreaterEqual(worst('C211', 4.2), 1.0)                           # TPS62840: etkin giriş en az 1 µF
        self.assertGreaterEqual(worst('C210', 3.2), 3.0)                           # TPS62840: etkin çıkış 3-40 µF
        rail = [r for r, _ in nets()['3V2'] + nets()['MCU_RF_3V2'] if r[0] == 'C']
        self.assertLessEqual(sum(effective_uf(PICK[r], 3.2, +1) for r in rail), 40.0)
        self.assertGreaterEqual(worst('C201', 4.2) + worst('C202', 4.2), 10.0)     # BQ25628 §9.2.2.3 çıkış
        for refs, least in ((('C204',), 1), (('C200',), 10), (('C201', 'C202'), 20), (('C203',), 10), (('C205',), 4.7), (('C206',), 0.047),
                            (('C700',), 1), (('C701',), 1)):                       # BQ25628 §7.3 ve DRV2605L: anma değeri yeter
            self.assertGreaterEqual(sum(PICK[r]['uF'] for r in refs), least, refs)

    def test_rejected_capacitors_really_fail(self):
        out = CHOSEN['elenenler']
        self.assertLess(effective_uf(out['CL05A105KP5NNN'], 2.8), 0.5)
        self.assertLess(effective_uf(out['CL05A475KP5NRN'], 4.2), 1.05)

    def test_led_and_its_resistor(self):
        q = PICK['LED1']
        pocket = re.search(r'module led_pkg\(\).*?cube\(\[([\d.]+), ([\d.]+), ([\d.]+)\]\)', budget.SCAD.read_text(encoding='utf-8'))
        room = sorted(float(v) for v in pocket.groups()[:2]) + [float(pocket[3])]
        self.assertTrue(all(a <= b for a, b in zip(sorted(q['govde_mm'][:2]) + q['govde_mm'][2:], room)))
        for size in ((2.8, 3.5), (1.4, 3.0)):                                      # çizimde eskiden yazan 2835 ve 3014 girmez
            self.assertFalse(all(a <= b for a, b in zip(size, room)))
        self.assertNotIn('UYMUYOR', self.rows['LED1']['durum'])
        current = (budget.RULES['pil_v'] - q['vf_v']['40']) / ohm('R800')
        self.assertLessEqual(current * 1e3, budget.PEAK['led_ma'][0] + 0.05)       # tepe hesabı kesme gerilimindeki pil için
        most = (4.2 - q['vf_en_az_v']) / ohm('R800')
        self.assertLess(most * 1e3, q['akim_en_cok_ma'])
        self.assertLess(most ** 2 * ohm('R800'), 0.6 * PICK['R800']['guc_w_70c'])
        self.assertGreater(most ** 2 * ohm('R800'), 0.063)                         # sıradan 1/16 W 0402 yetmezdi
        self.assertEqual(PICK['R800']['ohm'], ohm('R800'))

    def test_resistor_numbers_follow_the_order_code(self):
        refs = {r for r in DESIGN if r[0] == 'R' and r != 'R800'}
        self.assertEqual(refs, {r for r in PICK if r[0] == 'R' and r != 'R800'})
        e24 = {1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1}
        series = e24 | {round(10 ** (i / 96), 2) for i in range(96)}
        for ref in refs:
            value = ohm(ref)
            self.assertEqual(PICK[ref]['parca'], crcw0201(value), ref)
            self.assertIn('R_0201_', DESIGN[ref]['footprint'], ref)
            if value:
                self.assertIn(round(value / 10 ** math.floor(math.log10(value)), 2), series, ref)

    def test_resistors_stay_cool_in_0201(self):
        """Sınır 0,05 W ve 30 V (Vishay 20052 s. 1, 70 °C). Durağan hat en kötü 5,5 V (beşik sınırı), işlemci hatları 3,3 V."""
        small = {r: ohm(r) for r in PICK if r[0] == 'R' and r != 'R800' and ohm(r) < 1e3}
        self.assertEqual(set(small), {'R109', 'R204', 'R110', 'R205', 'R801', 'R402', 'R601', 'R602'})
        for ref, q in PICK.items():
            if ref[0] != 'R' or ref == 'R800':
                continue
            if ref not in small:
                watt = 5.5 ** 2 / ohm(ref)
            elif ref == 'R110':
                watt = 3.3 ** 2 / ohm(ref)                                         # karşı uç toprağa çekilirse
            elif ohm(ref):
                watt = 50e-12 * 3.3 ** 2 * 24e6                                    # seri direnç: 50 pF yük, 24 MHz (varsayım)
            else:
                self.assertGreaterEqual(q['akim_en_cok_a'], 1.0)
                continue
            self.assertLessEqual(watt, 0.5 * q['guc_w_70c'], ref)
            self.assertGreater(q['gerilim_en_cok_v'], 5 * 5.5, ref)

    def test_resistor_tolerance_is_what_the_thresholds_assume(self):
        for ref in ('R111', 'R112', 'R200', 'R201', 'R202', 'R210', 'R403', 'R404'):
            self.assertEqual((PICK[ref]['tolerans'], PICK[ref]['tcr_ppm']), (0.01, 100), ref)
        off = 0.01 + 100e-6 * 35                                                   # ±%1 ve 25 °C'den 35 K uzakta sıcaklık payı
        top, bottom, leak = ohm('R111'), ohm('R112'), 25e-9
        high = 0.405 * 1.02 * (1 + top * (1 + off) / (bottom * (1 - off))) + leak * top
        low = 0.405 * 0.98 * (1 + top * (1 - off) / (bottom * (1 + off))) - leak * top
        self.assertEqual((round(low, 2), round(high, 2)), (2.75, 3.01))            # README ve BOM'da yazılı
        self.assertLess(high * 1.03, budget.V_RAIL * 0.985)
        self.assertGreater(low, 2.7)
        for name, text in (('README', (BASE / 'README.md').read_text(encoding='utf-8')), ('BOM', self.rows['R111']['durum'])):
            self.assertIn('2,75–3,01 V', text, name)
        wait = ohm('R403') * (1 - off) * effective_uf(PICK['C405'], 0.7 * 2.8) * 1e-6 * math.log(1 / 0.7)
        self.assertGreater(wait, 16e-3)
        self.assertLess(off, 0.04)                                                 # TPS62840 VSET: her adımda ±%4 pencere

    def test_charge_contacts_do_not_fit_the_drawn_gap(self):
        """J1: orta temas ile yanların boyu farklı. Okunan hiçbir yay ikisine birden uymaz; durum BOM'da UYMUYOR."""
        g, j = budget.geometry(), OPEN['J1']
        gaps = {size: (contact_gap(g, size, 0.0), contact_gap(g, size, g['pogo'][2][0])) for size in budget.R_I}
        self.assertEqual({s: [round(v, 2) for v in p] for s, p in gaps.items()}, j['bosluk_mm'])
        readme = (BASE / 'README.md').read_text(encoding='utf-8')
        for i, name in enumerate(('Orta temas (+5 V)', 'Yan temaslar (GND)')):
            self.assertIn(f"| {name} | " + ' | '.join(f'{p[i]:.2f}' for p in gaps.values()).replace('.', ',') + ' |', readme)
        for name, q in j['adaylar'].items():
            low, high = q['calisma_mm']
            self.assertEqual(low <= gaps['M'][0] <= high, q['orta_uyar'], name)
            self.assertEqual([s for s, p in gaps.items() if low <= p[1] <= high], q['yan_uyar'], name)
            self.assertFalse(q['orta_uyar'] and len(q['yan_uyar']) == 7, name)
            self.assertGreaterEqual(q['akim_a'], 1.5 * 2500 / ohm('R200'), name)   # giriş sınırı ≈0,50 A, +5 V tek temastan geçer
            place = next(p for p in budget.PARTS if p['ref'] == 'J1')
            self.assertEqual(all(a <= b for a, b in zip(sorted(q['ped_mm']), sorted((place['w'], place['h'])))), q['bugunku_yere_sigar'], name)
        for place in ('orta', 'yan'):                                              # her yer için boyca uyan en az iki aday
            fits = [n for n, q in j['adaylar'].items() if (q['orta_uyar'] if place == 'orta' else len(q['yan_uyar']) == 7)]
            self.assertGreaterEqual(len(fits), 2, place)
        # Öneri: bütün ped uçları tek düzleme gelirse
        o = j['oneri']
        q, spring = j['adaylar'][o['parca']], budget.SPRING                        # karttaki yer, önerilen yayın çizimindendir
        self.assertEqual((q['govde_mm'], q['degme_uctan_mm'], q['ped_uctan_mm']), ([spring['boy'], spring['en']], spring['degme'], [list(p) for p in spring['ped']]))
        self.assertEqual((q['serbest_mm'], q['ped_mm']), (spring['serbest'], [spring['ped'][1][1], spring['en']]))
        self.assertAlmostEqual(spring['calisma'], o['tek_bosluk_mm'])
        low, high = j['adaylar'][o['parca']]['calisma_mm']
        self.assertAlmostEqual(o['tek_bosluk_mm'], (low + high) / 2)
        self.assertAlmostEqual(o['ped_ucu_z_mm'], g['pcb']['z0'] - o['tek_bosluk_mm'])
        longer = [p[i] - o['tek_bosluk_mm'] for p in gaps.values() for i in (0, 1)]
        self.assertEqual([round(min(longer), 2), round(max(longer), 2)], o['ped_govdesi_uzar_mm'])
        self.assertTrue(self.rows['J1']['durum'].startswith('açık: UYMUYOR'))

    def test_strong_domes_need_a_thicker_stack(self):
        v, s = budget.scad_vars(budget.SCAD.read_text(encoding='utf-8')), OPEN['SW1 SW2']
        for name, q in s['adaylar'].items():
            self.assertGreaterEqual((q['kuvvet_g'] - q['kuvvet_pay_g']) * 9.80665e-3, 2.5, name)
            self.assertLessEqual(q['cap_mm'], min(v['KEY_W'], v['KEY_L']), name)
            need = s['destek_mm'] + s['esnek_varsayim_mm'] + q['yukseklik_mm']
            self.assertGreater(need, v['STACK_T'], name)
            self.assertAlmostEqual(need - v['STACK_T'], q['eksik_mm'], places=6, msg=name)
        self.assertGreaterEqual(len(s['adaylar']), 2)
        self.assertGreaterEqual(s['oneri_yigin_mm'], v['STACK_T'] + max(q['eksik_mm'] for q in s['adaylar'].values()))
        gap = {size: key_cell_gap(size) for size in budget.R_I}
        self.assertEqual({k: round(x, 2) for k, x in gap.items()}, s['hucreye_bosluk_mm'])
        self.assertGreater(min(gap.values()) - (s['oneri_yigin_mm'] - v['STACK_T']), 0.1)
        self.assertTrue(self.rows['SW1']['durum'].startswith('açık: UYMUYOR'))

    def test_lid_magnet_can_be_told_apart_after_teaching(self):
        v, m = budget.scad_vars(budget.SCAD.read_text(encoding='utf-8')), OPEN['MAG1']
        g = budget.geometry()
        x0, y0, x1, y1 = next(c for ref, _, c in budget.fixed_rects(g, 'A') if ref == 'U9')
        up = g['pcb']['z0'] + g['pcb']['t'] + g['hall'][4] - 0.73                  # Şekil 6-2: eleman kılıf üstünden 0,73 mm aşağıda

        def seen(q, end):
            """Y ekseni: açık ve kapalı alan; kılıf 0,35 mm daha yüksek olabilir (boyu depodaki belgede yok)."""
            y = (y0 + y1) / 2 + end * (1.85 - 2.9 / 2)
            halls = [((x0 + x1) / 2 + dx, y, up + dz) for dx in (-0.12, 0.12) for dz in (0.0, 0.35)]
            pairs = [(lid_field(q, v['SH_TRAVEL'], p)[1], lid_field(q, 0.0, p)[1]) for p in halls]
            return min(pairs, key=lambda p: p[0] - p[1])

        def error(b):                                                              # TMAG5273 §5.7: kayma 10 µT/K × 35 K, duyarlık ±%5, 5 × 22 µT; yer alanı
            return 0.010 * 35 + 0.05 * b + 5 * 0.022 + 0.1
        readme = (BASE / 'README.md').read_text(encoding='utf-8')
        for name, q in m['boylar'].items():
            self.assertLessEqual(q['cap_mm'] + 0.4, v['SH_X'], name)
            self.assertLess(q['kalinlik_mm'], v['SH_T'], name)
            opened, closed = seen(q, +1)
            self.assertEqual([round(opened, 1), round(closed, 1)], q['alan_mt'], name)
            self.assertEqual((opened - closed) / 2 > error(opened), q['ayirt_edilir'], name)
            row = ' | '.join(f'{x:.{n}f} mT' for x, n in ((opened, 1), (closed, 1), ((opened - closed) / 2, 2), (error(opened), 2))).replace('.', ',')
            self.assertIn(row, readme, name)
        best = m['boylar'][m['oneri']]
        self.assertTrue(best['ayirt_edilir'])
        opened, closed = seen(best, -1)                                            # algılayıcı ters dizilirse en kötü toplam yetmez
        self.assertLess((opened - closed) / 2, error(opened))
        opened, closed = seen(best, +1)
        self.assertLess((opened - closed) / 2, 1.0 + 0.2 * opened)                 # öğretilmeyen eşik: kayıklık ±1 mT, duyarlık ±%20
        self.assertLess(opened, 40)
        self.assertRegex(self.rows['MAG1']['durum'], r'^açık: öneri .*hesap.*baskı')

    def test_motor_fits_but_is_not_the_drawn_kind(self):
        q, g = PICK['M1'], budget.geometry()
        self.assertGreaterEqual(q['direnc_en_az_ohm'], 8)                          # DRV2605L en az yük
        self.assertGreaterEqual(q['gerilim_v'][1], 3.0)
        room = budget.height_stack(g, 'A')['ust_yuz_siniri_mm']
        self.assertLessEqual(q['yukseklik_en_cok_mm'], room)
        self.assertLessEqual(q['cap_en_cok_mm'], next(p for p in budget.PARTS if p['ref'] == 'M1')['w'])
        self.assertGreater(q['kalkis_akimi_ma'], budget.PEAK['titresim_ma'][0])    # yük sırası kodundaki 90 mA'yı aşar
        self.assertLess(q['kalkis_akimi_ma'], budget.PEAK['kamera_ma'][0] + budget.PEAK['led_ma'][0])
        self.assertTrue(self.rows['M1']['durum'].startswith('UYMUYOR'))

    def test_antenna_plug_height(self):
        room = next(p for p in budget.PARTS if p['ref'] == 'J5')['z']
        plugs = PICK['J5']['takili_yukseklik_mm']
        self.assertLessEqual(plugs['20611-001R'], room)
        self.assertGreater(plugs['20632'], room)

    def test_new_footprints_match_the_makers_lands(self):
        def pads(ref):
            lib, name = DESIGN[ref]['footprint'].split(':')
            text = (sch.OUT / 'footprints' / f'{lib}.pretty' / f'{name}.kicad_mod').read_text(encoding='utf-8')
            return {m[0]: tuple(float(v) for v in m[1:]) for m in
                    re.findall(r'\(pad "(\d)" smd \w+ \(at ([-\d.]+) ([-\d.]+)\) \(size ([\d.]+) ([\d.]+)\)', text)}
        # Diodes X2-DFN1006-3: C 0,70, G1 0,30, G2 0,20, X 0,40, Y 0,25, Y1 0,70; bacaklar 1 G, 2 S, 3 D (s. 1 üst görünüş)
        for ref in ('Q1', 'Q2'):
            self.assertEqual(pads(ref), {'1': (-0.35, -0.225, 0.4, 0.25), '2': (-0.35, 0.225, 0.4, 0.25), '3': (0.35, 0.0, 0.4, 0.7)})
        # Diodes X1-DFN1006-2: C 0,70, X 0,40, Y 0,70; 1 katot. TI DPY0002A: 0,3 × 0,5, aralık 0,7
        self.assertEqual(pads('D2'), {'1': (-0.35, 0.0, 0.4, 0.7), '2': (0.35, 0.0, 0.4, 0.7)})
        self.assertEqual(pads('D1'), {'1': (-0.35, 0.0, 0.3, 0.5), '2': (0.35, 0.0, 0.3, 0.5)})


if __name__ == '__main__':
    unittest.main()
