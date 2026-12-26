#!/usr/bin/env python3
"""v14 saatinin iki kartının KiCad 9 şemasını üretir: anakart ve arka kapaktaki nabız kartı.

Çıktı: hardware/v14-anakart/kicad/ ve kicad-nabiz/ (kök + sayfalar, yerel semboller, yerel kılıflar, design.json).
Yonga sembolleri burada, üretici veri sayfalarındaki bacak çizelgelerinden kurulur (SKETCHES).
İşlemci bacakları pinmap.json'dan gelir; dosyadaki izin listesine uymayan bacak kabul edilmez.

  .tools/placement-python/bin/python scripts/hardware/v14_schematic.py           üretir
  .tools/placement-python/bin/python scripts/hardware/v14_schematic.py --check   yazmaz, karşılaştırır
  ... --erc   üretilen şemada kicad-cli ERC koşar ve erc.json yazar (kicad-cli PATH'te olmalı)

KFP ortam değişkeni KiCad'in resmî kılıf klasörünü gösterirse eksik kılıflar oradan kopyalanır.
Bu bir tasarımdır: kart üretilmedi. ERC bağlantı hatası arar, devrenin çalıştığını göstermez.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'scripts' / 'common'), str(ROOT / 'scripts' / 'hardware')]
os.environ.setdefault('KICAD9_SYMBOL_DIR', str(ROOT / 'hardware' / 'v10' / 'electrical' / 'libraries'))
from kicad_sexpr import child, children, emit, parse  # noqa: E402

BASE = ROOT / 'hardware' / 'v14-anakart'
OUT = BASE / 'kicad'
PINMAP = BASE / 'pinmap.json'
PROJECT = 'rehber-v14'
SYMBOLS = ROOT / 'hardware' / 'v10' / 'electrical' / 'libraries'
MINE = 'RehberV14'

SHEETS = [
    ('guc', 'Güç: şarj, pil, 3,3 V, takılınca sıfırlama', 'Pil teli lehimlenirken kutup iki kez denetlenir. Pile yapıştırılan 10k NTC J2 pedlerinin ortasına ve eksisine bağlanır; TH1 boş kalır. İkisi birden takılmaz.'),
    ('islemci', 'İşlemci, tuşlar, okuma ışığı, deneme uçları', 'Bacaklar pinmap.json dosyasından gelir. J7 pil ile kart arasında değil, kartın açık kalan kenarındadır.'),
    ('kamera', 'Kamera: 24 uçlu, 0,5 mm', 'R31-R34 fabrikadan BOŞ. Modülün 15-23 ve 15-24 uçları ölçülmeden takılmaz: yanlış çift 2,8 V\'u modülün toprağına verir.'),
    ('ses_dokunma', 'Ses, titreşim, hareket, mikrofon', 'Hoparlör ve motor uçlarının ikisi de sürücü çıkışıdır; hiçbiri toprağa bağlanmaz.'),
    ('konum_nabiz', 'Konum alıcısı (GPS) ve nabız kartının ucu', 'U10 alt yüzdedir ve fabrikadan BOŞ gelir: elle lehimlenir. Yıkanmaz, kaplanmaz. Anten ucuna yüklü kondansatör ve topraksız havya değdirilmez.'),
]

# Kamera modülünün 24 ucu. 1-22 bütün modüllerde aynı; 23 ve 24 üreticiye göre ters (kamera notu).
CAMERA = {
    1: ('NC', None), 2: ('AGND', 'GND'), 3: ('SDA', 'CAM_SDA'), 4: ('AVDD', 'CAM_AVDD'), 5: ('SCL', 'CAM_SCL'), 6: ('RESET', 'CAM_RESET_N'),
    7: ('VSYNC', 'CAM_VSYNC'), 8: ('PWDN', 'GND'), 9: ('HREF', 'CAM_HREF'), 10: ('DVDD', 'CAM_1V5'), 11: ('DOVDD', 'CAM_2V8'), 12: ('D7', 'CAM_D7'),
    13: ('XCLK', 'CAM_XCLK'), 14: ('D6', 'CAM_D6'), 15: ('DGND', 'GND'), 16: ('D5', 'CAM_D5'), 17: ('PCLK', 'CAM_PCLK'), 18: ('D4', 'CAM_D4'),
    19: ('D0', 'CAM_D0'), 20: ('D3', 'CAM_D3'), 21: ('D1', 'CAM_D1'), 22: ('D2', 'CAM_D2'), 23: ('AF23', 'CAM_AF23'), 24: ('AF24', 'CAM_AF24')}

# ESP32-S3-WROOM-1 veri sayfası v1.8, çizelge 3-1: modül ucu -> GPIO.
MODULE = {4: 4, 5: 5, 6: 6, 7: 7, 8: 15, 9: 16, 10: 17, 11: 18, 12: 8, 13: 19, 14: 20, 15: 3, 16: 46, 17: 9, 18: 10, 19: 11, 20: 12, 21: 13, 22: 14,
          23: 21, 24: 47, 25: 48, 26: 45, 27: 0, 28: 35, 29: 36, 30: 37, 31: 38, 32: 39, 33: 40, 34: 41, 35: 42, 36: 44, 37: 43, 38: 2, 39: 1}
FORBIDDEN = (35, 36, 37)

FP = {'R': 'Resistor_SMD:R_0402_1005Metric', 'C': 'Capacitor_SMD:C_0402_1005Metric', 'R6': 'Resistor_SMD:R_0603_1608Metric',
      'C6': 'Capacitor_SMD:C_0603_1608Metric', 'SOT23': 'Package_TO_SOT_SMD:SOT-23', 'LDO': 'Package_DFN_QFN:OnSemi_XDFN4-1EP_1.0x1.0mm_EP0.52x0.52mm', 'SOT563': 'Package_TO_SOT_SMD:SOT-563'}

SKETCHES = {  # {ad: [(bacak adı, tür, numara)]}; kaynaklar hardware/v14-anakart/README.md'de
    'WROOM1': [('GND', 'power_in', '1'), ('3V3', 'power_in', '2'), ('EN', 'input', '3')]
              + [(f'IO{g}', 'no_connect' if g in FORBIDDEN else 'bidirectional', str(p)) for p, g in MODULE.items()]
              + [('GND', 'power_in', '40'), ('EP', 'power_in', '41')],
    'BQ24075': [('IN', 'power_in', '13'), ('EN1', 'input', '6'), ('EN2', 'input', '5'), ('/CE', 'input', '4'), ('ILIM', 'passive', '12'), ('ISET', 'passive', '16'),
                ('TMR', 'passive', '14'), ('SYSOFF', 'input', '15'), ('VSS', 'power_in', '8'),
                ('OUT', 'power_out', '10'), ('OUT', 'passive', '11'), ('BAT', 'power_out', '2'), ('BAT', 'passive', '3'), ('TS', 'passive', '1'),
                ('/PGOOD', 'open_collector', '7'), ('/CHG', 'open_collector', '9'), ('EP', 'power_in', '17')],
    'TPS63802': [('VIN', 'power_in', '10'), ('EN', 'input', '1'), ('MODE', 'input', '2'), ('AGND', 'power_in', '3'), ('GND', 'power_in', '8'),
                 ('L1', 'passive', '9'), ('L2', 'passive', '7'), ('VOUT', 'power_out', '6'), ('FB', 'input', '4'), ('PG', 'open_collector', '5')],
    'TPS3422': [('VCC', 'power_in', '4'), ('PB1', 'input', '3'), ('GND', 'power_in', '2'), ('/RST', 'open_collector', '1'), ('TS', 'input', '5'), ('TST', 'input', '6')],
    'LDO_1x1': [('IN', 'power_in', '4'), ('EN', 'input', '3'), ('GND', 'power_in', '2'), ('OUT', 'power_out', '1'), ('EP', 'power_in', '5')],
    'MAX98357A': [('VDD', 'power_in', '7'), ('VDD', 'power_in', '8'), ('SD_MODE', 'input', '4'), ('GAIN', 'input', '2'), ('BCLK', 'input', '16'), ('LRCLK', 'input', '14'),
                  ('DIN', 'input', '1'), ('NC', 'no_connect', '5'), ('NC', 'no_connect', '6'), ('OUTP', 'output', '9'), ('OUTN', 'output', '10'), ('GND', 'power_in', '3'),
                  ('GND', 'power_in', '11'), ('GND', 'power_in', '15'), ('EP', 'passive', '17'), ('NC', 'no_connect', '12'), ('NC', 'no_connect', '13')],
    'DRV2605L': [('VDD', 'power_in', '10'), ('EN', 'input', '5'), ('SCL', 'input', '2'), ('SDA', 'bidirectional', '3'), ('IN/TRIG', 'input', '4'),
                 ('REG', 'power_out', '1'), ('OUT+', 'output', '7'), ('OUT-', 'output', '9'), ('GND', 'power_in', '8'), ('VDD/NC', 'passive', '6')],
    'LSM6DS3TR_C': [('VDD', 'power_in', '8'), ('VDDIO', 'power_in', '5'), ('CS', 'input', '12'), ('SCL', 'input', '13'), ('SDA', 'bidirectional', '14'), ('SA0', 'input', '1'),
                    ('SDX', 'input', '2'), ('SCX', 'input', '3'), ('INT1', 'output', '4'), ('INT2', 'output', '9'), ('GND', 'power_in', '6'), ('GND', 'power_in', '7'),
                    ('NC', 'no_connect', '10'), ('NC', 'no_connect', '11')],
    'MSM261DHP006': [('VDD', 'power_in', '1'), ('L/R', 'input', '2'), ('CLK', 'input', '3'), ('DATA', 'tri_state', '4'),
                     ('GND', 'power_in', '5'), ('GND', 'passive', '6'), ('GND', 'passive', '7'), ('GND', 'passive', '8')],
    'Kamera24': [(f'{n} {CAMERA[n][0]}', 'passive', str(n)) for n in range(1, 25)] + [('TUTUCU', 'passive', 'MP')],
    'Tus': [('1', 'passive', '1'), ('2', 'passive', '2')],
    'PMOS': [('G', 'input', '1'), ('S', 'passive', '2'), ('D', 'passive', '3')],
    'NP_cift': [('G_N', 'input', '2'), ('S_N', 'passive', '1'), ('D_N', 'passive', '6'), ('G_P', 'input', '5'), ('S_P', 'passive', '4'), ('D_P', 'passive', '3')],
    'TVS': [('K', 'passive', '1'), ('A', 'passive', '2')],
    'Uclar2': [('1', 'passive', '1'), ('2', 'passive', '2')],
    'Uclar3': [('1', 'passive', '1'), ('2', 'passive', '2'), ('3', 'passive', '3')],
    'Uclar4': [(str(n), 'passive', str(n)) for n in range(1, 5)],
    'Uc': [('1', 'passive', '1')],
    'MAX_M10S': [('GND', 'power_in', '1'), ('TXD', 'output', '2'), ('RXD', 'input', '3'), ('TIMEPULSE', 'output', '4'), ('EXTINT', 'input', '5'), ('V_BCKP', 'passive', '6'),
                 ('V_IO', 'power_in', '7'), ('VCC', 'power_in', '8'), ('RESET_N', 'input', '9'), ('GND', 'power_in', '10'), ('RF_IN', 'passive', '11'), ('GND', 'power_in', '12'),
                 ('LNA_EN', 'output', '13'), ('VCC_RF', 'passive', '14'), ('VIO_SEL', 'input', '15'), ('SDA', 'bidirectional', '16'), ('SCL', 'input', '17'), ('SAFEBOOT_N', 'input', '18')],
    'TPS22916': [('VIN', 'power_in', 'A2'), ('ON', 'input', 'B2'), ('GND', 'power_in', 'B1'), ('VOUT', 'power_out', 'A1')],
    'SAW5': [('ANTEN', 'passive', '1'), ('GND', 'passive', '2'), ('GND', 'passive', '3'), ('ALICI', 'passive', '4'), ('GND', 'passive', '5')],
    'N_cift': [('G1', 'input', '2'), ('S1', 'passive', '1'), ('D1', 'passive', '6'), ('G2', 'input', '5'), ('S2', 'passive', '4'), ('D2', 'passive', '3')],
    'MAX30101': [('VLED+', 'power_in', '9'), ('VLED+', 'power_in', '10'), ('VDD', 'power_in', '11'), ('SCL', 'input', '2'), ('SDA', 'bidirectional', '3'), ('/INT', 'open_collector', '13'),
                 ('PGND', 'power_in', '4'), ('GND', 'power_in', '12')] + [('NC', 'no_connect', str(n)) for n in (1, 5, 6, 7, 8, 14)],
    'RT9078': [('VIN', 'power_in', '1'), ('EN', 'input', '3'), ('GND', 'power_in', '2'), ('VOUT', 'power_out', '5'), ('NC', 'no_connect', '4')],
    'Uclar8': [(str(n), 'passive', str(n)) for n in range(1, 9)],
}


def uid(tag):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'https://rehber.local/v14/' + tag))


def q(text):
    return json.dumps(str(text), ensure_ascii=False)


def sketch(name, pins):
    """Kutu sembol: [(bacak adı, tür, numara)]; ilk yarısı solda, kalanı sağda."""
    half = (len(pins) + 1) // 2
    top = (half - 1) * 1.27
    rows = []
    for i, (label, kind, number) in enumerate(pins):
        left = i < half
        y = top - 2.54 * (i if left else i - half)
        rows.append(f'(pin {kind} line (at {-15.24 if left else 15.24} {y:g} {0 if left else 180}) (length 5.08) '
                    f'(name {q(label)} (effects (font (size 1 1)))) (number {q(number)} (effects (font (size 1 1)))))')
    return parse(f'(symbol {q(name)} (exclude_from_sim no) (in_bom yes) (on_board yes) '
                 f'(property "Reference" "U" (at 0 {top + 5:g} 0) (effects (font (size 1 1)))) '
                 f'(property "Value" {q(name)} (at 0 {top + 3:g} 0) (effects (font (size 1 1)))) '
                 f'(symbol {q(name + "_0_1")} (rectangle (start -10.16 {top + 2:g}) (end 10.16 {-top - 2:g}) '
                 f'(stroke (width 0.2) (type default)) (fill (type background)))) '
                 f'(symbol {q(name + "_1_1")} {" ".join(rows)}))')


def load_symbol(libid):
    lib, name = libid.split(':')
    if lib == MINE:
        sym = sketch(name, SKETCHES[name])
    else:
        source = parse((SYMBOLS / f'{lib}.kicad_sym').read_text(encoding='utf-8'))
        sym = copy.deepcopy(next(s for s in children(source, 'symbol') if s[1] == name))
    sym[1] = libid
    return sym


def signals(pinmap):
    """{gpio: hat}; izin listesine uymayan ya da iki kez kullanılan bacakta durur."""
    nets = {gpio: name for name, gpio in pinmap['sabit'].items()}
    for name, item in pinmap['sinyaller'].items():
        gpio, rule = item['gpio'], pinmap['kurallar'][item['kural']]
        if gpio not in rule['gpio']:
            raise ValueError(f"{name}: GPIO{gpio} olmaz. {rule['neden']}")
        if gpio in nets:
            raise ValueError(f'GPIO{gpio} iki işe verildi: {nets[gpio]}, {name}')
        nets[gpio] = name
    return nets


class Parts(list):
    """Parça listesi: {sheet, grup, ref, value, lib, footprint, lcsc, mpn, pins, note, dnp}."""

    def grup(self, sheet, text):
        self.sheet, self.group = sheet, text

    def add(self, ref, value, lib, fp, pins, lcsc='', mpn='', note='', dnp=False):
        self.append({'sheet': self.sheet, 'grup': self.group, 'ref': ref, 'value': value, 'lib': lib if ':' in lib else f'{MINE}:{lib}', 'footprint': fp,
                     'lcsc': lcsc, 'mpn': mpn, 'pins': {str(k): v for k, v in pins.items()}, 'note': note, 'dnp': dnp})

    def r(self, ref, value, a, b, note='', dnp=False, big=False):
        self.add(ref, value, 'Device:R', FP['R6' if big else 'R'], {1: a, 2: b}, *RES[value], note, dnp)

    def c(self, ref, value, a, note='', b='GND', dnp=False):
        code, mpn, big = CAP[value]
        self.add(ref, value, 'Device:C', FP['C6' if big else 'C'], {1: a, 2: b}, code, mpn, note, dnp)


def circuit(pinmap):
    """Anakartın bütün parçaları."""
    parts = Parts()
    grup, add, r, c = parts.grup, parts.add, parts.r, parts.c

    # ------------------------------------------------------------------ guc
    grup('guc', 'Şarj girişi')
    add('J1', 'Şarj teli − + −', 'Uclar3', f'{MINE}:Tel_1x3', {1: 'GND', 2: 'CHARGE_5V', 3: 'GND'},
        note='Alt yüzde. LK-3PIN-1700404 konnektörünün üç ucuna. Orta uç +5 V, yanlar eksi: ters çevrilse de aynı.')
    add('D1', 'ESD56281N05', 'TVS', 'Diode_SMD:D_SOD-882', {1: 'CHARGE_5V', 2: 'GND'}, 'C5140547', 'ESD56281N05-2/TR', 'Açık şarj ucuna gelen statik elektriği keser. Yonganın girişi 28 V\'a dayanır.')
    c('C1', '10uF 25V', 'CHARGE_5V', 'Şarj girişi; takılma anındaki tepeye dayansın diye 25 V.')
    r('R1', '10k', 'CHARGE_5V', 'DOCK', 'İstasyon ucu: 5 V iken 3,2 V.')
    r('R2', '18k', 'DOCK', 'GND', 'Saat istasyonda değilken açıktaki +5 V ucunu da 0 V\'a çeker.')

    grup('guc', 'Şarj ve güç yolu')
    add('U2', 'BQ24075RGTR', 'BQ24075', 'Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm',
        {1: 'TS', 2: 'VBAT', 3: 'VBAT', 4: 'GND', 5: 'GND', 6: 'DOCK', 7: None, 8: 'GND', 9: 'CHG_N', 10: 'VSYS', 11: 'VSYS', 12: 'ILIM', 13: 'CHARGE_5V',
         14: None, 15: 'SYSOFF', 16: 'ISET', 17: 'GND'}, 'C15464', 'BQ24075RGTR',
        'EN2=0, EN1=DOCK: istasyonda 500 mA sınırı. İstasyon dışında EN1 0 V olduğu için pilden akım çekmez. Yedek BQ24074 (C54313) da oturur.')
    r('R3', '4.7k', 'ILIM', 'GND', 'Boş kalırsa şarj hiç başlamaz (izin verilen 1,1–8 kΩ). EN2 = 0 iken akımı bu direnç belirlemez: sınır 500 mA\'dir.')
    r('R4', '4.7k', 'ISET', 'GND', 'Şarj akımı 890/4,7k = 189 mA (170-207); 450 mAh pilde en çok 0,46C.')
    r('R5', '4.7k', 'SYSOFF', 'GND', 'BQ24075\'te pili bağlı tutar; BQ24074 takılırsa bitiş akımını ≈30 mA\'e kurar.')
    add('TH1', '10k NTC', 'Device:R', FP['R'], {1: 'TS', 2: 'GND'}, 'C236281', 'ERTJ0ER103H', 'Boş kalır: kartı ölçer, pili değil. J2 ucundaki NTC takılıyken bu da takılırsa şarj ≈30 °C’de durur, soğuk sınırı ≈−10 °C’ye kayar.', dnp=True)
    c('C2', '10uF 10V', 'VBAT', 'BAT ucuna bitişik.')
    c('C3', '10uF 10V', 'VSYS', 'OUT ucuna bitişik.')

    grup('guc', 'Pil')
    add('J2', 'Pil teli + NTC −', 'Uclar3', f'{MINE}:Tel_1x3', {1: 'BAT_RAW', 2: 'TS', 3: 'GND'}, note='Alt yüzde, pilin bittiği yerde. Orta uçla eksi arasına pile yapışık 10k NTC (B25/50 4250 K); bağlanmazsa şarj hiç başlamaz.')
    add('Q1', 'AO3401A', 'PMOS', FP['SOT23'], {1: 'GND', 2: 'VBAT', 3: 'BAT_RAW'}, 'C15127', 'AO3401A', 'Pil ters lehimlenirse devreyi ayırır. Şarj ve boşalma iki yönde de geçer.')

    grup('guc', '3V3 çevirici (3,24 V)')
    add('U3', 'TPS63802DLAR', 'TPS63802', f'{MINE}:TPS63802_DLA0010A',
        {1: 'VSYS', 2: 'GND', 3: 'GND', 4: 'FB_3V3', 5: 'RST_N', 6: '3V3', 7: 'LX2', 8: 'GND', 9: 'LX1', 10: 'VSYS'}, 'C2845237', 'TPS63802DLAR',
        'PG çıkışı 3,3 V düşükken işlemciyi sıfırda tutar.')
    add('L1', '0.47uH', 'Device:L', f'{MINE}:Murata_DFE201612E', {1: 'LX1', 2: 'LX2'}, 'C668312', 'DFE201612E-R47M=P2')
    c('C4', '22uF 6.3V', 'VSYS', 'VIN ucuna bitişik. 10 µF\'lık parçadan gerilim altında 2,8-3,5 µF kalır, yonga en az 4 ister.')
    c('C5', '22uF 6.3V', '3V3', 'VOUT ucuna bitişik.')
    r('R6', '220k', '3V3', 'FB_3V3', '0,5 V × (1 + 220/40,2) = 3,24 V (3,15-3,32). 3,3 V değil: kameranın 2,8 V\'luk çıkışları işlemcinin 0,75 × besleme eşiğini böyle daha rahat geçer.')
    r('R7', '40.2k', 'FB_3V3', 'GND')

    grup('guc', 'Pil ölçümü')
    r('R8', '220k', 'VBAT', 'CELL', 'Açılışta ölçüm ucu 1,4–2,0 V arasında kalamaz: 4,2 V pilde 1,31 V.')
    r('R9', '100k', 'CELL', 'GND')
    c('C7', '100nF', 'CELL', 'İşlemcinin ölçüm ucuna bitişik.')

    grup('guc', 'Takılınca sıfırlama')
    add('U4', 'TPS3422EGDRYR', 'TPS3422', 'Package_SON:Texas_USON-6_1x1.45mm_P0.5mm_SMD', {1: 'RST_N', 2: 'GND', 3: 'PB1', 4: '3V3', 5: 'GND', 6: 'GND'},
        'C70288', 'TPS3422EGDRYR', 'DUR 7,5 s (6–9 s) basılı kalırsa 0,4 s sıfırlar.')
    c('C8', '100nF', '3V3', 'VCC ucuna bitişik.')
    add('Q2', 'NTZD3155CT1G', 'NP_cift', FP['SOT563'], {2: 'LIGHT', 1: 'GND', 6: 'LED_K', 5: 'KEY_READ_N', 4: '3V3', 3: 'PB1'}, 'C236117', 'NTZD3155CT1G',
        'P yarısı: OKU da basılıysa sayacı durdurur, iki tuşla verilen acil çağrı saati sıfırlamaz. N yarısı: okuma ışığının anahtarı.')
    r('R10', '10k', 'KEY_STOP_N', 'PB1')

    # -------------------------------------------------------------- islemci
    nets = signals(pinmap)
    pins = {1: 'GND', 2: '3V3', 3: 'EN', 40: 'GND', 41: 'GND'}
    pins.update({pad: None if gpio in FORBIDDEN else nets.get(gpio) for pad, gpio in MODULE.items()})
    grup('islemci', 'Modül')
    add('U1', 'ESP32-S3-WROOM-1-N16R8', 'WROOM1', f'{MINE}:ESP32-S3-WROOM-1', pins, 'C2913202', 'ESP32-S3-WROOM-1-N16R8',
        'N16R16VA takılmaz: GPIO47 ve 48 orada 1,8 V olur.')
    c('C10', '22uF 6.3V', '3V3', 'Modülün yanında. 2 numaralı uca bitişik yer yok; akım 3,3 V ve toprak düzleminden gelir.')
    c('C11', '100nF', '3V3', 'Modülün yanında.')
    c('C13', '22uF 6.3V', '3V3', 'Alt yüzde, modülün 2 numaralı ucunun dibinde. Fabrikadan boş: ölçümde 3,3 V çökerse elle takılır.', dnp=True)
    r('R11', '10k', '3V3', 'RST_N')
    r('R12', '4.7k', 'RST_N', 'EN', 'C12 boşalırken PG ve sıfırlayıcının çıkışından ≈0,7 mA geçer.')
    c('C12', '1uF 25V', 'EN')
    r('R13', '10k', '3V3', 'BOOT_N')

    grup('islemci', 'Tuşlar')
    add('SW1', 'OKU', 'Tus', f'{MINE}:TS-1088R', {1: 'KEY_READ_N', 2: 'GND'}, 'C455280', 'TS-1088R-02026', '2,55 N, boy 2,0 mm. Yedek SKRKAEE020 (C115357) aynı pedlere oturur.')
    add('SW2', 'DUR', 'Tus', f'{MINE}:TS-1088R', {1: 'KEY_STOP_N', 2: 'GND'}, 'C455280', 'TS-1088R-02026', '2,55 N, boy 2,0 mm. Yedek SKRKAEE020 (C115357) aynı pedlere oturur.')
    r('R14', '100k', '3V3', 'KEY_READ_N')
    r('R15', '100k', '3V3', 'KEY_STOP_N')

    grup('islemci', 'Okuma ışığı')
    add('J5', 'Işık teli + −', 'Uclar2', f'{MINE}:Tel_1x2', {1: 'LED_A', 2: 'LED_K'}, note='Alt yüzde. Kameranın yanındaki 3 mm beyaz LED.')
    r('R16', '47R', 'VBAT', 'LED_A', 'Pilden beslenir: istasyonda VSYS 5 V\'a çıkınca LED yanmasın. 3,7 V\'ta ≈17 mA, 4,2 V\'ta en çok 30 mA.', big=True)
    r('R17', '100k', 'LIGHT', 'GND', 'Açılışta ışık kapalı kalsın.')

    grup('islemci', 'Şarj durumu ve deneme uçları')
    r('R18', '18k', 'CHG_N', 'DOCK', 'Şarj sürerken DOCK 3,2 V\'tan ≈2,4 V\'a iner (5 V istasyonda): tek ölçümle hem istasyon hem şarj anlaşılır.')
    add('J7', '3V3 GND D− D+ EN BOOT TX RX', 'Uclar8', f'{MINE}:Deneme_1x8_P2.54',
        {1: '3V3', 2: 'GND', 3: 'USB_DM', 4: 'USB_DP', 5: 'EN', 6: 'BOOT_N', 7: 'GPS_RX', 8: 'I2S_DIN'},
        note='İlk yazılım buradan, arka kapak kapanmadan yüklenir. O sırada kart pilden ya da J1\'den beslenir: 1. uç yalnız ölçüm içindir, buradan 3,3 V verilmez. TX = GPS_RX hattı, RX = I2S_DIN hattı. Yüklemede önce EN, sonra BOOT toprağa çekilir: çalışan yazılım BOOT ucunu sürüyor olabilir.')

    # --------------------------------------------------------------- kamera
    grup('kamera', 'Kamera konnektörü')
    add('J4', 'FPC 24 uç alttan temas', 'Kamera24', f'{MINE}:FPC_24_P0.5_H1.0_alt', {**{n: CAMERA[n][1] for n in CAMERA}, 'MP': 'GND'}, 'C561390', 'AFC05-S24FIA-00',
        'Ped numarası kameranın kendi uç numarasıdır (mercek karttan uzağa). Yedek F0502-B-24-10G-R (C512913) aynı pedlere oturur.')
    for ref, a, b, note in (('R31', 'CAM_AF24', 'CAM_2V8', 'A ailesi (24 = odak +)'), ('R32', 'CAM_AF23', 'GND', 'A ailesi (23 = odak −)'),
                            ('R33', 'CAM_AF23', 'CAM_2V8', 'B ailesi (23 = odak +)'), ('R34', 'CAM_AF24', 'GND', 'B ailesi (24 = odak −)')):
        r(ref, '0R', a, b, note + '. Fabrikadan boş; modül ölçülünce yalnız bir aile takılır.', dnp=True)

    grup('kamera', 'Kamera beslemesi')
    add('U5', 'ETA5055V280DD1E', 'LDO_1x1', FP['LDO'], {1: 'CAM_2V8', 2: 'GND', 3: 'CAM_EN', 4: '3V3', 5: 'GND'}, 'C5777771', 'ETA5055V280DD1E',
        '500 mA; odakla birlikte en çok 277 mA gerekir. Kapanınca çıkışını 90 Ω ile boşaltır: kamera yeniden açılırken sıfırlama ucu gerçekten düşükten başlar.')
    add('U6', 'NCP115CMX150TCG', 'LDO_1x1', FP['LDO'], {1: 'CAM_1V5', 2: 'GND', 3: 'CAM_1V5_EN', 4: 'CAM_2V8', 5: 'GND'}, 'C892059', 'NCP115CMX150TCG',
        '300 mA; en çok 125 mA gerekir. 2,8 V\'tan beslenir: ısı iki regülatöre bölünür (en çok ≈0,16 W + 0,10 W; odak motoru takılınca U5 de ≈0,16 W) ve 1,5 V, 2,8 V\'tan önce gelemez.')
    c('C20', '4.7uF 10V', '3V3', 'U5 girişi.')
    c('C21', '4.7uF 10V', 'CAM_2V8', 'U5 çıkışı.')
    c('C29', '1uF 25V', 'CAM_2V8', 'U6 girişine bitişik.')
    c('C22', '4.7uF 10V', 'CAM_1V5')
    r('R20', '100k', 'CAM_EN', 'GND', 'Açılışta kamera kapalı kalsın.')
    r('R21', '10k', 'CAM_2V8', 'CAM_1V5_EN', '1,5 V, 2,8 V\'tan ≈0,3 ms sonra açılır: kameranın istediği sıra.')
    c('C23', '100nF', 'CAM_1V5_EN')
    add('FB1', '120R 100MHz', 'Device:L', 'Inductor_SMD:L_0603_1608Metric', {1: 'CAM_2V8', 2: 'CAM_AVDD'}, 'C14709', 'BLM18PG121SN1D')
    c('C24', '2.2uF 6.3V', 'CAM_AVDD')
    c('C25', '100nF', 'CAM_AVDD', 'J4-4 ucuna bitişik.')
    c('C26', '100nF', 'CAM_1V5', 'J4-10 ucuna bitişik.')
    c('C27', '100nF', 'CAM_2V8', 'J4-11 ucuna bitişik.')

    grup('kamera', 'Kamera hatları')
    r('R22', '4.7k', 'CAM_2V8', 'CAM_SDA', '2,8 V\'a çekilir: kamera kapalıyken bacağından akım kaçmaz.')
    r('R23', '4.7k', 'CAM_2V8', 'CAM_SCL')
    r('R24', '18k', 'CAM_2V8', 'CAM_RESET_N', 'Beslemeden sonra sıfırlamayı 7-57 ms tutar (kamera en az 6 ms ister); yazılım 80 ms bekler.')
    c('C28', '2.2uF 6.3V', 'CAM_RESET_N')
    r('R25', '22R', 'CAM_XCLK_M', 'CAM_XCLK', 'İşlemciye yakın.')
    r('R26', '22R', 'CAM_PCLK', 'CAM_PCLK_M', 'Konnektöre yakın.')

    # ---------------------------------------------------------- ses_dokunma
    grup('ses_dokunma', 'Ses yükselteci')
    add('U7', 'MAX98357AETE+T', 'MAX98357A', f'{MINE}:MAX98357_T1633_4',
        {1: 'I2S_DIN', 2: 'VSYS', 3: 'GND', 4: 'AMP_SD_R', 5: None, 6: None, 7: 'VSYS', 8: 'VSYS', 9: 'SPK_P', 10: 'SPK_N', 11: 'GND', 12: None, 13: None, 14: 'I2S_LRCLK',
         15: 'GND', 16: 'I2S_BCLK', 17: 'GND'}, 'C910544', 'MAX98357AETE+T', 'Kazanç 6 dB (GAIN = VDD): 3,7 V pilde kırpmaz.')
    r('R45', '4.7k', 'AMP_SD', 'AMP_SD_R', 'VSYS, 3V3\'ün altına düşerse izin ucundan akım girmesin (veri sayfası en az 2k ister). Yonganın içinde 100k aşağı çekme var.')
    c('C40', '10uF 10V', 'VSYS', 'VDD uçlarına bitişik.')
    c('C41', '100nF', 'VSYS', 'VDD uçlarına bitişik.')
    add('J3', 'Hoparlör teli', 'Uclar2', f'{MINE}:Tel_1x2', {1: 'SPK_P', 2: 'SPK_N'}, note='Üst yüzde, hoparlörün yanında. 24 × 15 mm, 8 Ω, 1 W.')

    grup('ses_dokunma', 'Titreşim')
    add('U8', 'DRV2605LDGSR', 'DRV2605L', 'Package_SO:VSSOP-10_3x3mm_P0.5mm',
        {1: 'DRV_REG', 2: 'I2C_SCL', 3: 'I2C_SDA', 4: 'GND', 5: '3V3', 6: '3V3', 7: 'MOT_P', 8: 'GND', 9: 'MOT_N', 10: '3V3'}, 'C527464', 'DRV2605LDGSR')
    c('C42', '1uF 25V', 'DRV_REG', 'REG ucuna bitişik.')
    c('C43', '1uF 25V', '3V3', 'VDD ucuna bitişik.')
    add('J6', 'Motor teli', 'Uclar2', f'{MINE}:Tel_1x2', {1: 'MOT_P', 2: 'MOT_N'}, note='Alt yüzde. Arka kapaktaki Ø10 mm titreşim motoru.')

    grup('ses_dokunma', 'Hareket algılayıcısı')
    add('U9', 'LSM6DS3TR-C', 'LSM6DS3TR_C', 'Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y',
        {1: 'GND', 2: '3V3', 3: '3V3', 4: 'IMU_INT', 5: '3V3', 6: 'GND', 7: 'GND', 8: '3V3', 9: None, 10: None, 11: None, 12: '3V3', 13: 'I2C_SCL', 14: 'I2C_SDA'},
        'C967633', 'LSM6DS3TR-C', 'Adres 0x6A. BMI270 aynı pedlere oturur ama adresi 0x68, eksenleri dönüktür: yazılım değişmeden takılmaz.')
    c('C44', '100nF', '3V3', 'VDD (8) ucuna bitişik.')
    c('C45', '100nF', '3V3', 'VDDIO (5) ucuna bitişik.')
    r('R40', '2.2k', '3V3', 'I2C_SDA', 'Yükselteç açıkken Q3 nabız kartının telini de hatta katar; 4,7k ile yükselme 300 ns sınırını aşardı (hesap).')
    r('R41', '2.2k', '3V3', 'I2C_SCL')

    grup('ses_dokunma', 'Mikrofon')
    add('MK1', 'MSM261DHP006', 'MSM261DHP006', f'{MINE}:MSM261DHP006', {1: 'MIC_VDD', 2: 'GND', 3: 'MIC_CLK', 4: 'MIC_DAT_R', 5: 'GND', 6: 'GND', 7: 'GND', 8: 'GND'},
        'C22390138', 'MSM261DHP006', 'Üstten delikli PDM mikrofon. L/R = GND: yazılım yalnız bu kanalı okur. MP34DT05TR-A takılmaz: halka toprağı sinyal yollarının üstüne gelir.')
    r('R42', '100R', '3V3', 'MIC_VDD')
    c('C46', '1uF 25V', 'MIC_VDD')
    c('C47', '100nF', 'MIC_VDD', 'Mikrofonun VDD ucuna bitişik.')
    r('R43', '22R', 'MIC_CLK_M', 'MIC_CLK', 'İşlemciye yakın.')
    r('R44', '100R', 'MIC_DAT_R', 'MIC_DATA', 'Mikrofona yakın.')

    # ---------------------------------------------------------- konum_nabiz
    grup('konum_nabiz', 'Konum alıcısının beslemesi')
    add('U11', 'TPS22916CYFPR', 'TPS22916', f'{MINE}:Texas_YFP0004', {'A1': '3V3_GPS', 'A2': '3V3', 'B1': 'GND', 'B2': 'RST_N'}, 'C2680319', 'TPS22916CYFPR',
        'Alıcı, beslemesi 1 V başına 25 µs\'den hızlı yükselirse bozulur; 3V3 ≈15 µs\'de çıkar. Bu anahtar ≈300 µs\'ye yavaşlatır. İzin ucu RST_N\'de: DUR 7,5 s basılınca alıcının beslemesi de kesilir, kilitlenmişse kurtulur.')
    c('C50', '1uF 25V', '3V3', 'U11 girişine bitişik.')
    c('C51', '10uF 6.3V', '3V3_GPS', 'U10\'un 7 ve 8 numaralı uçlarının üstünde.')
    c('C52', '100nF', '3V3_GPS', 'U10\'un 8 numaralı ucunun üstünde.')
    c('C53', '33pF', '3V3_GPS', 'U10\'un 8 numaralı ucunun üstünde: telsizin sesini besleme yolunda keser.')

    grup('konum_nabiz', 'Konum alıcısı')
    add('U10', 'MAX-M10S-00B', 'MAX_M10S', 'RF_GPS:ublox_MAX',
        {1: 'GND', 2: 'GPS_TXD', 3: 'GPS_RXD', 4: None, 5: None, 6: None, 7: '3V3_GPS', 8: '3V3_GPS', 9: None, 10: 'GND', 11: 'RF_IN', 12: 'GND', 13: None, 14: None, 15: None,
         16: None, 17: None, 18: None}, 'C4153167', 'MAX-M10S-00B',
        'Alt yüzde, elle lehimlenir. Yalnız UART bağlıdır: ortak I2C hattı kilitlenirse düşme algısı susardı. 9 numaralı uca kondansatör konmaz. Yol geçerken kullanılmaz: açık havada bile metrelerce yanılır.')
    r('R50', '2.2k', 'GPS_TXD', 'GPS_RX', 'Açılışta işlemci de bu hattı sürer; iki çıkış çatışınca akım 1,5 mA\'de kalır.')
    add('D2', 'BAT54LP-7', 'TVS', 'Diode_SMD:D_SOD-882', {1: 'BOOT_N', 2: 'GPS_RXD'}, 'C134410', 'BAT54LP-7',
        'Yalnız aşağı çeker (alıcının içindeki direnç yukarı çeker). Alıcı beslemesizken BOOT_N\'yi düşürmesin diye: yoksa saat yükleme kipinde açılırdı.')

    grup('konum_nabiz', 'Anten yolu (50 Ω)')
    add('J8', 'Anten yayı 3,2 mm', 'Uc', f'{MINE}:Yay_BW0019', {1: 'ANT'}, 'C2826517', 'BW0019CG-L3.5W1.5H4.3', 'Üst kabuğun altındaki bakır şeride basar: serbest boy 4,3, çalışma boyu 3,0-3,5 mm.')
    c('C56', '100nF', 'ANT', 'Eşleme yeri, antenin yanında. Fabrikadan boş.', dnp=True)
    r('R53', '0R', 'ANT', 'ANT_F', 'Eşleme yeri, seri.')
    add('L2', '1.5nH', 'Device:L', FP['C'], {1: 'ANT_F', 2: 'GND'}, 'C77106', 'LQG15HS1N5S02D', 'Anten eşlemesi: benzetimdeki 3,9−j19 Ω antenin 50 Ω olması için. İlk kartta ölçülüp düzeltilir.')
    add('FL1', 'SAFFB1G56AC0F0AR1X', 'SAW5', 'Filter:Filter_1109-5_1.1x0.9mm', {1: 'ANT_F', 2: 'GND', 3: 'GND', 4: 'RF_IN', 5: 'GND'}, 'C910729', 'SAFFB1G56AC0F0AR1X',
        'Aynı kutudaki Wi-Fi vericisi alıcıyı sağır etmesin.')

    grup('konum_nabiz', 'Nabız kartının ucu')
    add('F1', '0.1A 12V', 'Device:R', FP['R'], {1: 'VSYS', 2: 'NABIZ_V'}, 'C52748013', '0402L010/12SRL', 'Kendini toparlayan sigorta: deriye bakan kartta kısa devre ısı yapmasın. 0,1 A taşır, 0,3 A\'de atar.')
    add('Q3', 'NTZD3154NT1G', 'N_cift', FP['SOT563'], {1: 'NABIZ_SDA', 2: 'AMP_SD', 3: 'I2C_SCL', 4: 'NABIZ_SCL', 5: 'AMP_SD', 6: 'I2C_SDA'}, 'C145189', 'NTZD3154NT1G',
        'Nabız kartını ortak hattan ayırır; yalnız ses yükselteci açıkken bağlar. Pencereden su girerse düşme algısı ve titreşim çalışmaya devam eder. 2N7002 türü olmaz: hattı yeterince yukarı çıkaramaz.')
    add('J9', 'Nabız kartı: V GND SDA SCL', 'Uclar4', f'{MINE}:Tel_1x4', {1: 'NABIZ_V', 2: 'GND', 3: 'NABIZ_SDA', 4: 'NABIZ_SCL'},
        note='Alt yüzde. Pil geriliminin tek komşusu GND\'dir: kayan tel işlemciye pil gerilimi veremez. Kart takılmazsa boş kalır, saat aynen çalışır.')
    return parts


def wrist():
    """Arka kapaktaki nabız kartının parçaları; hepsi deriye bakan yüzde, tel pedleri öbür yüzde."""
    parts = Parts()
    grup, add, c = parts.grup, parts.add, parts.c
    grup('nabiz', 'Algılayıcı')
    add('U20', 'MAX30101EFD+T', 'MAX30101', 'OptoDevice:Maxim_OLGA-14_3.3x5.6mm_P0.8mm',
        {**{n: None for n in (1, 5, 6, 7, 8, 13, 14)}, 2: 'NABIZ_SCL', 3: 'NABIZ_SDA', 4: 'GND', 9: 'NABIZ_V', 10: 'NABIZ_V', 11: '1V8', 12: 'GND'}, 'C2859066', 'MAX30101EFD+T',
        'Adres 0x57. Deriye saydam pencereden bakar. Yıkanmaz, kaplanmaz.')
    c('C60', '4.7uF 10V', 'NABIZ_V', 'Işık akımı ve regülatör girişi için. Büyütülmez: şarj yongasının çıkışında toplam 47 µF sınırı var.')
    c('C61', '100nF', 'NABIZ_V', 'U20\'nin 9 ve 10 numaralı uçlarına bitişik.')
    c('C63', '100nF', '1V8', 'U20\'nin 11 numaralı ucuna bitişik.')
    grup('nabiz', '1,8 V')
    add('U21', 'RT9078-18GJ5', 'RT9078', 'Package_TO_SOT_SMD:TSOT-23-5', {1: 'NABIZ_V', 2: 'GND', 3: 'NABIZ_V', 4: None, 5: '1V8'}, 'C250433', 'RT9078-18GJ5', 'Boşta 2 µA.')
    c('C62', '4.7uF 10V', '1V8', 'U21 çıkışı.')
    grup('nabiz', 'Ana karta teller')
    add('J20', 'V GND SDA SCL', 'Uclar4', f'{MINE}:Tel_1x4', {1: 'NABIZ_V', 2: 'GND', 3: 'NABIZ_SDA', 4: 'NABIZ_SCL'}, note='Ana karta bakan yüzde; J9 ile aynı sırada, ≈50 mm.')
    return parts


# LCSC kodları 25 Aralık 2026'da JLCPCB ve LCSC sayfalarından okundu (hardware/v14-anakart/bom.json).
RES = {'0R': ('C17168', '0402WGF0000TCE'), '22R': ('C25092', '0402WGF220JTCE'), '47R': ('C23182', '0603WAF470JT5E'), '100R': ('C25076', '0402WGF1000TCE'), '2.2k': ('C25879', '0402WGF2201TCE'),
       '4.7k': ('C25900', '0402WGF4701TCE'), '10k': ('C25744', '0402WGF1002TCE'), '18k': ('C25762', '0402WGF1802TCE'),
       '40.2k': ('C25893', '0402WGF4022TCE'), '100k': ('C25741', '0402WGF1003TCE'), '220k': ('C25767', '0402WGF2203TCE')}
CAP = {'33pF': ('C1562', '0402CG330J500NT', False), '10uF 6.3V': ('C15525', 'CL05A106MQ5NUNC', False), '100nF': ('C1525', 'CL05B104KO5NNNC', False), '1uF 25V': ('C52923', 'CL05A105KA5NQNC', False), '2.2uF 6.3V': ('C12530', 'CL05A225MQ5NSNC', False),
       '4.7uF 10V': ('C23733', 'CL05A475MP5NRNC', False), '10uF 10V': ('C19702', 'CL10A106KP8NNNC', True), '10uF 25V': ('C96446', 'CL10A106MA8NRNC', True),
       '22uF 6.3V': ('C59461', 'CL10A226MQ8NRNC', True)}

FLAGS = {'guc': ['CHARGE_5V', 'GND', 'BAT_RAW'], 'kamera': ['CAM_AVDD'], 'ses_dokunma': ['MIC_VDD']}
WRIST_SHEETS = [('nabiz', 'Nabız algılayıcısı', 'Tıbbi cihaz olarak sunulmaz. Üst taraf saydam pencereye yapışır; teller öbür yüzdedir.')]
FX = '(effects (font (size 1 1)))'

# Kart denetiminin sınırları (v14_board.py make_board ile aynı): üreticinin yapabildiği en dar ölçüler. Proje dosyasında durmazsa KiCad kendi varsayılanıyla denetler.
RULES = {'max_error': 0.005, 'min_clearance': 0.12, 'min_connection': 0.12, 'min_copper_edge_clearance': 0.2, 'min_groove_width': 0.0, 'min_hole_clearance': 0.2, 'min_hole_to_hole': 0.2,
         'min_microvia_diameter': 0.2, 'min_microvia_drill': 0.1, 'min_resolved_spokes': 1, 'min_silk_clearance': 0.0, 'min_text_height': 0.8, 'min_text_thickness': 0.08, 'min_through_hole_diameter': 0.3,
         'min_track_width': 0.127, 'min_via_annular_width': 0.07, 'min_via_diameter': 0.4, 'solder_mask_to_copper_clearance': 0.0, 'use_height_for_length_calcs': True}
NET_CLASS = {'bus_width': 12, 'clearance': 0.12, 'diff_pair_gap': 0.25, 'diff_pair_via_gap': 0.25, 'diff_pair_width': 0.2, 'line_style': 0, 'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'name': 'Default', 'pcb_color': 'rgba(0, 0, 0, 0.000)', 'priority': 2147483647, 'schematic_color': 'rgba(0, 0, 0, 0.000)', 'track_width': 0.2, 'via_diameter': 0.6, 'via_drill': 0.3, 'wire_width': 6}


# ------------------------------------------------------------------ kılıflar
def _pad(number, kind, shape, x, y, w, h, layers, drill=None, extra=''):
    hole = f' (drill {drill:g})' if drill else ''
    return f'(pad {q(number)} {kind} {shape} (at {x:g} {y:g}) (size {w:g} {h:g}){hole} (layers {layers}){extra})'


SMD = '"F.Cu" "F.Mask" "F.Paste"'
BARE = '"F.Cu" "F.Mask"'


def _footprint(name, descr, body, court, pads, attr='smd', silk='', drawn=True):
    def box(b, layer, width):
        x0, y0, x1, y1 = b
        return f'(fp_rect (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) (stroke (width {width}) (type solid)) (fill no) (layer {q(layer)}))'
    return (f'(footprint {q(name)} (version 20241229) (generator "rehber") (layer "F.Cu") (descr {q(descr)}) (attr {attr}) '
            f'(property "Reference" "REF**" (at 0 {court[1] - 0.8:g} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12)))) '
            f'(property "Value" {q(name)} (at 0 {court[3] + 0.8:g} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12)))) '
            + box(body, 'F.Fab', 0.1) + ' ' + box(court, 'F.CrtYd', 0.05) + ' ' + silk + ' ' + ' '.join(pads) + ' (embedded_fonts no))\n')


def _dot(x, y):
    return f'(fp_circle (center {x:g} {y:g}) (end {x + 0.15:g} {y:g}) (stroke (width 0.15) (type solid)) (fill yes) (layer "F.SilkS"))'


def footprints():
    """{dosya: metin}; üreticinin ölçülü çizimlerinden."""
    out = {}
    # AFC05-S24FIA-00 Rev A ve F0502-B-xx-10G-R Rev A1: aynı ped çizimi. Kablo +y yanından girer.
    # Ped n = kameranın n. ucu: ağız kuzeyde, mercek karttan uzaktayken 1. uç batıdadır.
    pads = [_pad(n, 'smd', 'rect', 5.75 - 0.5 * (n - 1), 0, 0.30, 0.65, SMD) for n in range(1, 25)]
    pads += [_pad('MP', 'smd', 'rect', s * 6.635, 0.325 + 1.91 + 0.575, 0.30, 1.15, SMD) for s in (-1, 1)]
    out['FPC_24_P0.5_H1.0_alt'] = _footprint('FPC_24_P0.5_H1.0_alt', 'JUSHUO AFC05-S24FIA-00 / XFCN F0502-B-24-10G-R, 24 uc 0,5 mm, alttan temas, 1,0 mm; ped n = kamera ucu n',
                                             (-6.885, 0.435, 6.885, 3.785), (-7.15, -0.6, 7.15, 4.05), pads, silk=_dot(-6.5, -0.1))    # nokta: konnektörün kendi 1. ucu (üretici çizimi), kameranınki değil
    # MEMSensing MSM261DHP006 V1.0 s.9 paket pedleri (üretici kart çizimi vermiyor); ses deliği parçanın üstünde (0; −0,78).
    xy = {1: (0.425, 0.675), 2: (0.425, -0.675), 3: (-0.425, -0.675), 4: (-0.425, 0.675)}
    pads = [_pad(n, 'smd', 'rect', x, y, 0.45, 0.95, SMD) for n, (x, y) in xy.items()]
    pads += [_pad(n, 'smd', 'rect', x, y, w, h, SMD) for n, x, y, w, h in ((5, 0, 1.725, 1.30, 0.35), (6, 1.225, 0, 0.35, 2.30), (7, 0, -1.725, 1.30, 0.35), (8, -1.225, 0, 0.35, 2.30))]
    out['MSM261DHP006'] = _footprint('MSM261DHP006', 'MEMSensing MSM261DHP006 PDM mikrofon, ustten delikli, 3,0 x 4,0 x 1,0 mm; delik (0; -0,78)',
                                     (-1.5, -2.0, 1.5, 2.0), (-1.75, -2.25, 1.75, 2.25), pads,
                                     silk=_dot(1.65, 1.95) + ' (fp_circle (center 0 -0.78) (end 0.3 -0.78) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))')
    pads = [_pad(i + 1, 'smd', 'rect', (-2.225, 2.225)[i], 0, 1.05, 2.0, SMD) for i in (0, 1)]    # XUNPU TS-1088R Rev A; ALPS SKRKAEE020'nin pedlerini de kapsar
    out['TS-1088R'] = _footprint('TS-1088R', 'XUNPU TS-1088R-02026 tus, 3,9 x 3,0 x 2,0 mm, 2,55 N; dugme ortada O1,8', (-2.075, -1.625, 2.075, 1.625), (-3.0, -1.9, 3.0, 1.9), pads)
    for count in (2, 3, 4):                             # elle lehimlenen teller: 2,54 mm aralık, 1,5 x 2,2 mm; kâğıt üstünde F.Cu, kartta çoğu alt yüze çevrilir
        half = 1.27 * (count - 1) + 0.75
        court = (-half - 0.25, -1.35, half + 0.25, 1.35)
        pads = [_pad(i + 1, 'smd', 'rect', 1.27 * (2 * i - count + 1), 0, 1.5, 2.2, BARE) for i in range(count)]
        out[f'Tel_1x{count}'] = _footprint(f'Tel_1x{count}', f'{count} tel, elle yuzey lehimi, 2,54 mm aralik', court, court, pads, attr='smd exclude_from_pos_files')
    # TI 4223507/A: 0,4 mm aralık, Ø0,23 mm ped, 0,25 mm köşesi yuvarlak lehim açıklığı; A1 sol üstte.
    pads = [_pad(name, 'smd', 'circle', x, y, 0.23, 0.23, SMD, extra=' (solder_paste_margin 0.01)') for name, x, y in (('A1', -0.2, -0.2), ('A2', 0.2, -0.2), ('B1', -0.2, 0.2), ('B2', 0.2, 0.2))]
    out['Texas_YFP0004'] = _footprint('Texas_YFP0004', 'TI YFP0004 DSBGA-4, 0,78 x 0,78 x 0,5 mm, 0,4 mm aralik', (-0.39, -0.39, 0.39, 0.39), (-0.64, -0.64, 0.64, 0.64), pads, silk=_dot(-0.72, -0.2))
    # Bat Wireless 681-0019C: ped 2,1 x 1,5; yay ucu ped ortasından +0,15 mm, gövde pedden 1,4 mm taşar.
    out['Yay_BW0019'] = _footprint('Yay_BW0019', 'Bat Wireless BW0019CG anten yayi, 3,5 x 1,5 mm, serbest boy 4,3, calisma 3,0-3,5 mm; uc (0,15; 0)', (-2.45, -0.75, 1.05, 0.75), (-2.7, -1.0, 1.3, 1.0),
                                   [_pad(1, 'smd', 'rect', 0, 0, 2.1, 1.5, SMD)],
                                   silk=' '.join(f'(fp_line (start {a:g} {b:g}) (end {c:g} {d:g}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))'      # gövdenin pedden taştığı yan
                                                 for a, b, c, d in ((-1.3, -0.87, -2.57, -0.87), (-2.57, -0.87, -2.57, 0.87), (-2.57, 0.87, -1.3, 0.87))))
    pads = [_pad(n, 'smd', 'rect' if n == 1 else 'circle', -8.89 + 2.54 * (n - 1), 0, 1.3, 1.3, BARE) for n in range(1, 9)]
    court = (-9.8, -0.9, 9.8, 0.9)
    out['Deneme_1x8_P2.54'] = _footprint('Deneme_1x8_P2.54', '8 deneme ucu, 2,54 mm aralik (yayli uclu deneme kiskaci)', court, court, pads, attr='smd exclude_from_pos_files exclude_from_bom')
    return out


COPIES = {  # resmî ya da depoda gözden geçirilmiş kılıflar: hedef -> kaynak
    'Diode_SMD:D_SOD-882': None, 'Package_TO_SOT_SMD:SOT-563': None, FP['LDO']: None, 'Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm': None, 'Package_SON:Texas_USON-6_1x1.45mm_P0.5mm_SMD': None,
    'Package_SO:VSSOP-10_3x3mm_P0.5mm': None,
    'Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y': None, 'Package_TO_SOT_SMD:SOT-23': None,
    'Resistor_SMD:R_0402_1005Metric': None, 'Resistor_SMD:R_0603_1608Metric': None, 'Capacitor_SMD:C_0402_1005Metric': None, 'Capacitor_SMD:C_0603_1608Metric': None,
    'Inductor_SMD:L_0603_1608Metric': None, 'RF_GPS:ublox_MAX': None, 'Filter:Filter_1109-5_1.1x0.9mm': None, 'OptoDevice:Maxim_OLGA-14_3.3x5.6mm_P0.8mm': None,
    'Package_TO_SOT_SMD:TSOT-23-5': None,
    f'{MINE}:TPS63802_DLA0010A': 'hardware/v10/research/vdd-filter-route/RehberLid.pretty/TPS63802_DLA0010A_REVIEW.kicad_mod',
    f'{MINE}:Murata_DFE201612E': 'hardware/v12-hissedilmez/kicad/footprints/RehberPower.pretty/Murata_DFE201612E.kicad_mod',
    f'{MINE}:MAX98357_T1633_4': 'hardware/v10/electrical/footprints/RehberAudio.pretty/MAX98357_T1633_4_EP1p23.kicad_mod',
    f'{MINE}:ESP32-S3-WROOM-1': 'RF_Module.pretty',
}


BELOW = {  # dizgide yönü gösteren nokta: kaynak kılıflarda yalnız çizim katmanında ya da hiç yok
    f'{MINE}:MAX98357_T1633_4': _dot(-1.70, -1.40), f'{MINE}:TPS63802_DLA0010A': _dot(-1.30, -1.55),
    'Package_SO:VSSOP-10_3x3mm_P0.5mm': _dot(-3.20, -1.00),    # kılıfın kendi üçgeni komşu kondansatörün pedine denk gelip silinir
    # ST TN0018 Rev 8 §3.2 ve §3.9: algılayıcının altında üst yüzde iz, geçiş ve dolgu olmaz; yoksa sıfır noktası kayar.
    'Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y':
        '(zone (net 0) (net_name "") (layers "F.Cu") (name "algilayici alti") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.1) '
        '(keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed)) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) '
        '(polygon (pts (xy -0.8 -0.55) (xy 0.8 -0.55) (xy 0.8 0.55) (xy -0.8 0.55))))',
}

CHANGED = {  # resmî kılıfta üreticinin sınırına takılan ölçüler: (eski, yeni)
    FP['LDO']: ('(size 0.52 0.52)', '(size 0.48 0.48)'),        # orta ped ile bacak arası 0,132 → 0,152 mm (JLCPCB: farklı hatlı pedler ≥0,15)
    'Filter:Filter_1109-5_1.1x0.9mm': ('(layers "F.Cu" "F.Mask" "F.Paste")', '(layers "F.Cu" "F.Mask" "F.Paste")\n\t\t(solder_paste_margin 0.025)'),    # 0,18 x 0,25 mm açıklıktan macun çıkmaz
}


def below(target, text):
    if target in CHANGED:
        assert CHANGED[target][0] in text, f'{target}: kılıf değişmiş'
        text = text.replace(*CHANGED[target])
    if target not in BELOW:
        return text
    end = text.rstrip()
    assert end.endswith(')')
    return end[:-1] + '\t' + BELOW[target] + '\n)\n'


def without_holes(text):
    """Kılıfın hazır 0,2 mm'lik ısı delikleri çıkarılır: kartı pahalı delik sınıfına sokar. Yerlerine v14_board.py 0,3 mm'lik delik koyar."""
    count = 0
    while (start := text.find('(pad "41" thru_hole')) >= 0:
        depth, end = 0, start
        while True:
            depth += {'(': 1, ')': -1}.get(text[end], 0)
            end += 1
            if not depth:
                break
        text, count = text[:start].rstrip() + text[end:], count + 1
    assert count == 12, 'modül kılıfı değişmiş'
    return text


def footprint_files(board):
    """Kartın kullandığı kılıflar {yol: metin}. Resmî kütüphane yoksa klasördeki kopya kalır."""
    files, mine, official = {}, footprints(), os.environ.get('KFP')
    for target in sorted({p['footprint'] for p in board.parts()}):
        lib, name = target.split(':')
        dest = f'footprints/{lib}.pretty/{name}.kicad_mod'
        if lib == MINE and name in mine:
            files[dest] = mine[name]
            continue
        source = COPIES[target]
        path = ROOT / source if source and not source.endswith('.pretty') else Path(official) / (source or f'{lib}.pretty') / f'{name}.kicad_mod' if official else None
        if path is None:
            if not (board.out / dest).is_file():
                raise FileNotFoundError(f'{target}: KFP ortam değişkeni verilmedi, klasörde kopyası da yok')
            continue
        text = path.read_text(encoding='utf-8')
        files[dest] = without_holes(text) if name == 'ESP32-S3-WROOM-1' else below(target, text.replace(f'(footprint "{path.stem}"', f'(footprint "{name}"', 1))
    return files


# -------------------------------------------------------------------- çizim
def pins_of(sym):
    return [pin for unit in children(sym, 'symbol') for pin in children(unit, 'pin')]


def sheet_text(board, name, title, warning, parts, libs, rootid):
    uid, PROJECT = board.uid, board.project
    sid = uid('sheet-' + name)
    subset = [p for p in parts if p['sheet'] == name]
    used = sorted({p['lib'] for p in subset} | ({'power:PWR_FLAG'} if name in board.flags else set()))
    out = [f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {uid("screen-" + name)}) (paper "A2") '
           f'(title_block (title {q(board.title + " / " + title)}) (rev "1") (comment 1 "Tasarım; kart üretilmedi"))',
           '(lib_symbols ' + ' '.join(emit(libs[u]) for u in used) + ')']

    def note(text, x, y, size, tag):
        out.append(f'(text {q(text)} (at {x:g} {y:g} 0) (effects (font (size {size} {size})) (justify left)) (uuid {uid(name + tag)}))')

    big_y, small, last = 45.72, 0, None
    for p in subset:
        pins = pins_of(libs[p['lib']])
        ys = [float(child(pin, 'at')[2]) for pin in pins]
        if len(pins) >= 5:
            half = max(max(ys), -min(ys))
            sx, sy = 76.2, round((big_y + half) / 1.27) * 1.27
            big_y = sy + half + 22.86
        else:
            sx, sy = round((187.96 + (small // 10) * 88.9) / 1.27) * 1.27, 43.18 + (small % 10) * 33.02
            small += 1
        if p['grup'] != last:
            note(p['grup'], sx - 25, sy - max(ys) - 12, 2, 'grup' + p['ref'])
            last = p['grup']
        assert sx < 560 and sy < 400, (name, p['ref'], sx, sy)
        ref, top = p['ref'], max(ys) + 7
        out.append(f'(symbol (lib_id {q(p["lib"])}) (at {sx:g} {sy:g} 0) (unit 1) (in_bom yes) (on_board yes) (dnp {"yes" if p["dnp"] else "no"}) (uuid {uid(ref)})')
        side = (-3.81, 'right') if p['lib'].startswith('Device:') else None
        rows = [('Reference', ref, 0), ('Value', p['value'], 1), ('Footprint', p['footprint'], 2), ('Datasheet', '', 2), ('LCSC', p['lcsc'], 2), ('MPN', p['mpn'], 2), ('Not', p['note'], 2)]
        for prop, value, row in rows:
            hide = ' (hide yes)' if row == 2 else ''
            tx, ty, just = (sx + side[0], sy - 1.27 + 2.54 * min(row, 1), f' (justify {side[1]})') if side else (sx, sy - top + 2.54 * min(row, 1), '')
            out.append(f'(property {q(prop)} {q(value)} (at {tx:g} {ty:g} 0) (effects (font (size 1 1)){just}{hide}))')
        out.append(f'(instances (project {q(PROJECT)} (path "/{rootid}/{sid}" (reference {q(ref)}) (unit 1)))))')
        for pin in pins:
            num, at = child(pin, 'number')[1], child(pin, 'at')
            angle = int(float(at[3]))
            px, py = round(sx + float(at[1]), 4), round(sy - float(at[2]), 4)
            net = p['pins'].get(num)
            if net is None:
                out.append(f'(no_connect (at {px:g} {py:g}) (uuid {uid(ref + num + "nc")}))')
                continue
            dx, dy = {0: (-3.81, 0), 180: (3.81, 0), 90: (0, 3.81), 270: (0, -3.81)}[angle]
            ex, ey = round(px + dx, 4), round(py + dy, 4)
            out.append(f'(wire (pts (xy {px:g} {py:g}) (xy {ex:g} {ey:g})) (stroke (width 0) (type default)) (uuid {uid(ref + num + "w")}))')
            out.append(f'(global_label {q(net)} (shape input) (at {ex:g} {ey:g} {180 if angle == 0 else 0}) '
                       f'(effects (font (size 0.9 0.9)) (justify {"right" if angle == 0 else "left"})) (uuid {uid(ref + num + "l")}))')
    for i, net in enumerate(board.flags.get(name, [])):
        ref, x, y = f'#FLG{name}{i}', 25.4 + 30.48 * i, 386.08
        out.append(f'(symbol (lib_id "power:PWR_FLAG") (at {x:g} {y:g} 0) (unit 1) (in_bom no) (on_board yes) (dnp no) (uuid {uid(ref)}) '
                   f'(property "Reference" {q(ref)} (at {x:g} {y - 8:g} 0) (effects (font (size 1 1)) (hide yes))) (property "Value" "PWR_FLAG" (at {x:g} {y - 4:g} 0) {FX}) '
                   f'(instances (project {q(PROJECT)} (path "/{rootid}/{sid}" (reference {q(ref)}) (unit 1)))))')
        out.append(f'(global_label {q(net)} (shape input) (at {x:g} {y:g} 0) (effects (font (size 0.9 0.9)) (justify left)) (uuid {uid(ref + "l")}))')
    note(warning, 15, 400, 2, 'uyari')
    out.append('(embedded_fonts no))')
    return '\n'.join(out) + '\n'


class Board:
    """Bir kartın şeması: KiCad projesi, klasörü, sayfaları, güç bayrakları ve parçaları."""

    def __init__(self, key, folder, title, sheets, flags, parts):
        self.project, self.out, self.title, self.sheets, self.flags, self.parts = PROJECT + key, BASE / folder, title, sheets, flags, parts
        self.uid = lambda tag: uid(key + tag)


def build(board):
    """{dosya adı: metin}; dosya yazmaz. Kılıflar ayrı: footprint_files()."""
    uid, PROJECT, parts = board.uid, board.project, board.parts()
    refs = [p['ref'] for p in parts]
    assert len(refs) == len(set(refs)), 'aynı parça adı iki kez kullanılmış'
    libs = {name: load_symbol(name) for name in sorted({p['lib'] for p in parts} | {'power:PWR_FLAG'})}
    for p in parts:
        names = {child(pin, 'number')[1] for pin in pins_of(libs[p['lib']])}
        assert set(p['pins']) == names, (p['ref'], sorted(names ^ set(p['pins'])))
    rootid, files = uid('root'), {}
    root = [f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A4") (lib_symbols)',
            f'(title_block (title {q(board.title)}) (rev "1") (comment 1 "Tasarım; kart üretilmedi"))']
    for i, (name, title, warning) in enumerate(board.sheets):
        y = 30 + i * 36
        root.append(f'(sheet (at 25 {y}) (size 95 24) (stroke (width 0.1524) (type default)) (fill (color 0 0 0 0)) (uuid {uid("sheet-" + name)}) '
                    f'(property "Sheetname" {q(name)} (at 25 {y - 1} 0) {FX}) (property "Sheetfile" {q(name + ".kicad_sch")} (at 25 {y + 26} 0) {FX}) '
                    f'(instances (project {q(PROJECT)} (path "/{rootid}" (page "{i + 2}")))))')
        files[name + '.kicad_sch'] = sheet_text(board, name, title, warning, parts, libs, rootid)
    root.append(f'(text "Tasarım. Kart yok, ölçüm yok. ERC yalnız bağlantı hatası arar." (at 20 185 0) (effects (font (size 1.5 1.5)) (justify left)) (uuid {uid("note")}))')
    root.append('(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
    files[PROJECT + '.kicad_sch'] = '\n'.join(root) + '\n'
    files[PROJECT + '.kicad_pro'] = json.dumps({'board': {'design_settings': {'rules': RULES}}, 'meta': {'filename': PROJECT + '.kicad_pro', 'version': 1},
                                                    'net_settings': {'classes': [NET_CLASS], 'meta': {'version': 4}}}, indent=2) + '\n'
    by_lib = {}
    for libid, sym in libs.items():
        lib, name = libid.split(':')
        local = copy.deepcopy(sym)
        local[1] = name
        by_lib.setdefault(lib, []).append(emit(local))
    for lib, symbols in by_lib.items():
        files[f'libraries/{lib}.kicad_sym'] = '(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") ' + ' '.join(symbols) + ')\n'
    files['sym-lib-table'] = '(sym_lib_table (version 7) ' + ' '.join(
        f'(lib (name {q(lib)}) (type "KiCad") (uri "${{KIPRJMOD}}/libraries/{lib}.kicad_sym") (options "") (descr "Yerel kopya"))' for lib in by_lib) + ')\n'
    fp_libs = sorted({p['footprint'].split(':')[0] for p in parts})
    files['fp-lib-table'] = '(fp_lib_table (version 7) ' + ' '.join(
        f'(lib (name {q(lib)}) (type "KiCad") (uri "${{KIPRJMOD}}/footprints/{lib}.pretty") (options "") (descr "Yerel kopya"))' for lib in fp_libs) + ')\n'
    files['design.json'] = json.dumps(parts, ensure_ascii=False, indent=1) + '\n'
    return files


def digest(files):
    h = hashlib.sha256()
    for name in sorted(files):
        if name.endswith(('.kicad_sch', '.kicad_sym')):
            h.update(name.encode() + b'\0' + files[name].encode())
    return h.hexdigest()


def netlist(board):
    """KiCad'in şemadan çıkardığı bağlantı listesi: {(parça, bacak): hat adı}; boş bacakların adı 'unconnected-…'."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'net.xml'
        subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml', '--output', str(out), str(board.out / (board.project + '.kicad_sch'))],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {(n.get('ref'), n.get('pin')): net.get('name').lstrip('/') for net in ET.parse(out).iter('net') for n in net.iter('node')}


def run_erc(board, files, record=True):
    cli = shutil.which('kicad-cli')
    if not cli:
        print('kicad-cli bulunamadı; ERC koşulmadı.')
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / 'erc.json'
        subprocess.run([cli, 'sch', 'erc', '--format', 'json', '--severity-all', '--output', str(report), str(board.out / (board.project + '.kicad_sch'))],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        raw = json.loads(report.read_text(encoding='utf-8'))
    drawn = netlist(board)
    wanted = {(p['ref'], pin): net for p in json.loads(files['design.json']) for pin, net in p['pins'].items() if net}
    wrong = sorted(k for k in set(drawn) | set(wanted) if drawn.get(k) != wanted.get(k) and not (k not in wanted and drawn[k].startswith('unconnected-')))
    found = [{'sayfa': s['path'], 'tur': v['type'], 'onem': v['severity'], 'aciklama': v['description'],
              'yer': [i['description'] for i in v['items']]} for s in raw['sheets'] for v in s['violations']]
    data = {'kicad': raw['kicad_version'], 'sema_sha256': digest(files), 'baglanti_listesi_bacak': len(wanted),
            'baglanti_listesi_farki': [f'{ref}.{pin}' for ref, pin in wrong], 'hata': sum(f['onem'] == 'error' for f in found),
            'uyari': sum(f['onem'] == 'warning' for f in found), 'bulgular': found}
    if record:
        (board.out / 'erc.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f"{board.project}: {len(json.loads(files['design.json']))} parça; ERC {data['hata']} hata, {data['uyari']} uyarı; bağlantı listesi {len(wanted)} bacak, {len(wrong)} fark")
    for f in found:
        print(' ', f['onem'], f['sayfa'], f['tur'], f['yer'][:2])
    return 1 if data['hata'] or wrong else 0


BOARDS = {
    'ana': Board('', 'kicad', 'REHBER v14 anakart', SHEETS, FLAGS, lambda: circuit(json.loads(PINMAP.read_text(encoding='utf-8')))),
    'nabiz': Board('-nabiz', 'kicad-nabiz', 'REHBER v14 nabız kartı', WRIST_SHEETS, {'nabiz': ['NABIZ_V', 'GND']}, wrist),
}


def main(argv=None):
    ap = argparse.ArgumentParser(description='v14 kartlarının şeması')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--erc', action='store_true')
    args = ap.parse_args(argv)
    bad = 0
    for board in BOARDS.values():
        files = {**build(board), **footprint_files(board)}
        if args.check:
            stale = [n for n, text in files.items() if not (board.out / n).exists() or (board.out / n).read_text(encoding='utf-8') != text]
            print(f'{board.project}: ' + ('şema üreticiyle aynı.' if not stale else f'HATA, farklı dosyalar {stale}'))
            bad |= bool(stale)
            continue
        for name, text in files.items():
            (board.out / name).parent.mkdir(parents=True, exist_ok=True)
            (board.out / name).write_text(text, encoding='utf-8')
        bad |= run_erc(board, files) if args.erc else 0
    return int(bad)


if __name__ == '__main__':
    sys.exit(main())
