#!/usr/bin/env python3
"""Rev A şemasını (KiCad 9) hardware/v12-hissedilmez/pinmap.json'dan üretir.

Çıktı: hardware/v12-hissedilmez/kicad/ (kök + 4 sayfa, yerel semboller, design.json).
Semboller depodaki gözden geçirilmiş kütüphanelerden kopyalanır. DRV2605L'nin sembolü burada, TI
SLOS854D bacak tablosundan kurulur. Mikrofon seçilmediği için numarasız taslak semboldür: bacak
"numarası" işlevin adıdır, ayak izi yoktur, yani yanlışlıkla karta geçemez.

Kamera konnektörünün bacak eşlemesi pinmap.json içindeki kamera_fpc.yon değerinden gelir; değeri
v84_camera_flex.py hesaplar. Şemadaki "SİPARİŞ ENGELİ" notu satıcının çizimi görülene kadar kalır.

  .tools/placement-python/bin/python scripts/hardware/v84_rev_a_schematic.py           üretir
  .tools/placement-python/bin/python scripts/hardware/v84_rev_a_schematic.py --check   yazmaz, karşılaştırır
  ... --erc   üretilen şemada kicad-cli ERC koşar ve erc.json yazar (kicad-cli PATH'te olmalı)

Bu bir devre taslağıdır: ERC bağlantı hatası arar, devrenin çalıştığını göstermez.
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

BASE = ROOT / 'hardware' / 'v12-hissedilmez'
OUT = BASE / 'kicad'
PINMAP = BASE / 'pinmap.json'
PROJECT = 'rehber-v12-rev-a'
V10 = 'hardware/v10/electrical/libraries/'
HOST = 'hardware/v10/research/no-wake-button/host/'
SYMBOL_FILES = {
    'Device': V10 + 'Device.kicad_sym', 'power': V10 + 'power.kicad_sym', 'Connector': V10 + 'Connector.kicad_sym',
    'Connector_Generic': V10 + 'Connector_Generic.kicad_sym', 'Transistor_FET': V10 + 'Transistor_FET.kicad_sym',
    'RehberMCU': V10 + 'RehberMCU.kicad_sym', 'RehberPower': V10 + 'RehberPower.kicad_sym',
    'RehberLid': HOST + 'RehberLid.kicad_sym', 'RehberVitalsMotion': HOST + 'RehberVitalsMotion.kicad_sym',
    'RehberAudioSmall': HOST + 'project-libraries/RehberAudioSmall.kicad_sym',
    'RehberMotorSmall': HOST + 'project-libraries/RehberMotorSmall.kicad_sym',
    'RehberMolex': HOST + 'project-libraries/RehberMolex.kicad_sym',
    'RehberRadio': HOST + 'project-libraries/RehberRadio.kicad_sym',
    'RehberSequence': HOST + 'project-libraries/RehberSequence.kicad_sym',
}
FP = {
    '0201R': 'Resistor_SMD:R_0201_0603Metric', '0201C': 'Capacitor_SMD:C_0201_0603Metric',
    '0402R': 'Resistor_SMD:R_0402_1005Metric', '0402C': 'Capacitor_SMD:C_0402_1005Metric',
    '0402L': 'Inductor_SMD:L_0402_1005Metric', '0603C': 'Capacitor_SMD:C_0603_1608Metric',
}
SHEETS = [
    ('guc', 'Güç: şarj, güç yolu, 3,2 V', 'Şarj varsayılan KAPALI: R204 (0R) takılmaz, Q1 kapısı aşağı çekili. Hücre seçilmeden R204 takılmaz.'),
    ('islemci', 'İşlemci: ESP32-S3FH4R2', 'Bacaklar pinmap.json dosyasından gelir. GPIO1,3,5,6,8,9 Rev B modemi için boş bırakıldı.'),
    ('kamera', 'Kamera: OV3660, 24 pin', 'Modül siparişinde bacak sırası, 2,8 V giriş/çıkış ve 1,5 V çekirdek gerilimi üretici çiziminden teyit edilmeli.'),
    ('ses_dokunma', 'Ses, titreşim, algılayıcı, tuş', 'MK1 ve MK2 taslak semboldür: bacak numarası ve ayak izi yok. Hoparlör uçlarının ikisi de yükselteç çıkışıdır.'),
]

# Kamera modülünün 24 bacağı (yaygın OV2640/OV3660 sırası; v10 molex-camera-candidate sözleşmesi).
CAMERA = {2: ('AGND', 'GND'), 3: ('SIO_D', 'CAM_SDA'), 4: ('AVDD', 'CAM_AVDD'), 5: ('SIO_C', 'CAM_SCL'), 6: ('RESET', 'CAM_RESET_N'),
          7: ('VSYNC', 'CAM_VSYNC'), 8: ('PWDN', 'CAM_PWDN'), 9: ('HREF', 'CAM_HREF'), 10: ('DVDD', 'CAM_1V5'), 11: ('DOVDD', 'CAM_2V8'),
          12: ('D7', 'CAM_D7'), 13: ('XCLK', 'CAM_XCLK_S'), 14: ('D6', 'CAM_D6'), 15: ('DGND', 'GND'), 16: ('D5', 'CAM_D5'), 17: ('PCLK', 'CAM_PCLK'),
          18: ('D4', 'CAM_D4'), 19: ('D0', 'CAM_D0'), 20: ('D3', 'CAM_D3'), 21: ('D1', 'CAM_D1'), 22: ('D2', 'CAM_D2')}


def camera_flex(pinmap):
    """(ped → hat, sembol, sipariş engeli notu); yön pinmap.json'dan gelir. Yön çizilince not kalkmaz, nedeni değişir."""
    fpc = pinmap['kamera_fpc']
    if fpc['yon'] not in (None, 'karta', 'karttan_uzaga'):
        raise ValueError(f"kamera_fpc.yon bilinmiyor: {fpc['yon']}")
    straight = fpc['yon'] == 'karttan_uzaga'
    pads = {n if straight else 25 - n: CAMERA.get(n, (None, None))[1] for n in range(1, 25)}
    side = f"açık temasları {'karttan uzağa' if straight else 'karta'} bakan FPC (ped n = kamera {'n' if straight else '25 - n'})"
    if fpc['yon'] and fpc['kanit'] and (ROOT / fpc['kanit']).is_file():
        note = ('SİPARİŞ ENGELİ: kamera FPC için yön çizildi; satıcı çizimi bu çizimle karşılaştırılmadan sipariş verilmez. '
                f"J4'ün eşlemesi: {side}. Çizim: {fpc['kanit']}.")
    else:
        note = (f'SİPARİŞ ENGELİ: kamera FPC yönü çizilmedi. J4 şimdilik şuna göre eşlendi: {side}. Ters yönde 1,5 V modülün toprağına gider. '
                'pinmap.json kamera_fpc.yon ve kanit yazılmadan kart sipariş edilmez.')
    return pads, 'RehberV12:Camera24_DUZ' if straight else 'RehberMolex:Camera24_ReverseContract', note


def uid(tag):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'https://rehber.local/v12/' + tag))


def q(text):
    return json.dumps(str(text), ensure_ascii=False)


def sketch(name, pins):
    """Kutu sembol: [(bacak adı, tür, numara)]; numara yoksa taslaktır ve numara = ad olur."""
    half = (len(pins) + 1) // 2
    top = (half - 1) * 1.27
    rows = []
    for i, (label, kind, *number) in enumerate(pins):
        left = i < half
        y = top - 2.54 * (i if left else i - half)
        rows.append(f'(pin {kind} line (at {-15.24 if left else 15.24} {y:g} {0 if left else 180}) (length 5.08) '
                    f'(name {q(label)} (effects (font (size 1 1)))) (number {q(number[0] if number else label)} (effects (font (size 1 1)){"" if number else " (hide yes)"})))')
    return parse(f'(symbol {q(name)} (exclude_from_sim no) (in_bom yes) (on_board yes) '
                 f'(property "Reference" "U" (at 0 {top + 5:g} 0) (effects (font (size 1 1)))) '
                 f'(property "Value" {q(name)} (at 0 {top + 3:g} 0) (effects (font (size 1 1)))) '
                 f'(symbol {q(name + "_0_1")} (rectangle (start -10.16 {top + 2:g}) (end 10.16 {-top - 2:g}) '
                 f'(stroke (width 0.2) (type default)) (fill (type background)))) '
                 f'(symbol {q(name + "_1_1")} {" ".join(rows)}))')


SKETCHES = {
    # TI SLOS854D "Pin Functions", YZF (DSBGA-9)
    'RehberV12:DRV2605L_YZF': [('VDD', 'power_in', 'C2'), ('EN', 'input', 'A1'), ('SCL', 'input', 'C1'), ('SDA', 'bidirectional', 'B2'), ('IN/TRIG', 'input', 'B1'),
                               ('REG', 'passive', 'A2'), ('OUT+', 'output', 'A3'), ('OUT-', 'output', 'C3'), ('GND', 'power_in', 'B3')],
    'RehberV12:Camera24_DUZ': [(f'CAM{n}_{CAMERA[n][0] if n in CAMERA else "NC"}', 'passive', str(n)) for n in range(1, 25)],
    'RehberTaslak:MIKROFON_I2S_TASLAK': [('VDD', 'power_in'), ('GND', 'power_in'), ('LR', 'input'), ('SCK', 'input'), ('WS', 'input'), ('SD', 'tri_state')],
}


def load_symbol(libid):
    if libid in SKETCHES:
        sym = sketch(libid.split(':')[1], SKETCHES[libid])
    else:
        lib, name = libid.split(':')
        source = parse((ROOT / SYMBOL_FILES[lib]).read_text(encoding='utf-8'))
        sym = copy.deepcopy(next(s for s in children(source, 'symbol') if s[1] == name))
    if libid == 'RehberVitalsMotion:LIS2DW12_I2C':
        # Ortak kesme hattı: INT1 yazılımla açık savak (PP_OD) kurulur; varsayılan itmeli-çekmelidir.
        for unit in children(sym, 'symbol'):
            for pin in children(unit, 'pin'):
                if child(pin, 'number')[1] == '12':
                    pin[1] = 'open_collector'
    sym[1] = libid
    return sym


def circuit(pinmap):
    parts = []

    def add(sheet, ref, value, lib, fp, pins, note='', dnp=False):
        parts.append(dict(ref=ref, value=value, lib=lib, footprint=fp, sheet=sheet, dnp=dnp, note=note,
                          pins={str(k): v for k, v in pins.items()}))

    def r(sheet, ref, value, a, b, note='', size='0201', dnp=False):
        add(sheet, ref, value, 'Device:R', FP[size + 'R'], {1: a, 2: b}, note, dnp)

    def c(sheet, ref, value, a, size='0201', b='GND', note='', dnp=False):
        add(sheet, ref, value, 'Device:C', FP[size + 'C'], {1: a, 2: b}, note, dnp)

    s = 'guc'
    add(s, 'J1', 'Şarj yay temasları (GND/+5V/GND)', 'Connector_Generic:Conn_01x03', '', {1: 'GND', 2: 'CHARGE_5V', 3: 'GND'}, 'v84 tabanındaki 3 gömülü pedin iç ucu')
    add(s, 'D1', 'TPD1E10B06DPYR', 'RehberRadio:ESD_BIDIR', 'RehberV12:TI_DPY0002A_TPD1E10B06_REVIEW', {1: 'CHARGE_5V', 2: 'GND'},
        '5,5 V çalışma, 5 A darbede 14 V kıskaç; beşik kaynağı 5,5 V u aşmamalı')
    add(s, 'J2', 'Sol pil: +, -, NTC', 'Connector_Generic:Conn_01x03', 'RehberLid:SolderWire_1x3_P1.5_REVIEW', {1: 'VBAT', 2: 'GND', 3: 'BAT_NTC'}, 'Korumalı hücre şart; NTC 103AT-2 sınıfı')
    add(s, 'J3', 'Sağ pil: +, -, NTC', 'Connector_Generic:Conn_01x03', 'RehberLid:SolderWire_1x3_P1.5_REVIEW', {1: 'VBAT', 2: 'GND', 3: None}, 'AÇIK: şarj yongasının tek NTC girişi var; ikinci hücrenin sıcaklığı izlenmiyor')
    add(s, 'U2', 'BQ25628RYKR', 'RehberPower:BQ25628RYK', 'RehberPower:TI_RYK0018A_BQ25628_REVIEW', {
        1: 'CHG_BTST', 2: 'CHG_REGN', 3: None, 4: 'CHG_ILIM', 5: 'TS_BIAS', 6: 'BAT_NTC', 7: 'KEY_STOP_K', 8: 'VBAT', 9: 'VSYS', 10: None,
        11: 'IRQ_SHARED', 12: 'I2C_SDA', 13: 'I2C_SCL', 14: 'CHG_CE_N', 15: 'GND', 16: 'CHG_SW', 17: 'CHG_PMID', 18: 'CHARGE_5V'},
        'QON = STOP tuşu: 9,0-14,5 s basılınca bütün beslemeyi ≈0,43 s keser (beşikteyken etkisiz); sevk kipinden ≈1 s basışla çıkar')
    add(s, 'L1', '1uH XGL3512-102MEC', 'Device:L', 'RehberPower:Coilcraft_XGL3512', {1: 'CHG_SW', 2: 'VSYS'})
    c(s, 'C200', '10uF 25V', 'CHG_PMID', '0603')
    c(s, 'C201', '22uF 10V', 'VSYS', '0603')
    c(s, 'C202', '22uF 10V', 'VSYS', '0603')
    c(s, 'C203', '10uF 25V', 'VBAT', '0603')
    c(s, 'C204', '1uF 25V', 'CHARGE_5V', '0402')
    c(s, 'C205', '4.7uF 16V', 'CHG_REGN', '0402')
    c(s, 'C206', '47nF 10V', 'CHG_BTST', b='CHG_SW')
    c(s, 'C207', '100nF 25V', 'CHG_PMID')
    r(s, 'R200', '4.99k 1%', 'CHG_ILIM', 'GND', 'Giriş sınırı 2500 A·Ω / 4,99 kΩ ≈ 0,50 A (katsayı v10 güç şemasından)')
    r(s, 'R201', '5.23k 1%', 'TS_BIAS', 'BAT_NTC')
    r(s, 'R202', '30.1k 1%', 'BAT_NTC', 'GND', 'NTC yerine sabit direnç takılmaz')
    r(s, 'R203', '100k', 'VSYS', 'CHG_CE_N', 'İşlemci sıfırlanınca şarj kapalı')
    r(s, 'R204', '0R / TAKILMAZ', 'CHG_ARM', 'CHG_CE_N', 'Hücrenin şarj akımı, gerilimi ve sıcaklık sınırı onaylanana kadar boş', dnp=True)
    r(s, 'R205', '100R', 'CHARGE_ALLOW', 'CHG_GATE')
    r(s, 'R206', '100k', 'CHG_GATE', 'GND')
    add(s, 'Q1', 'DMN2300UFB4-7B', 'Transistor_FET:2N7002', 'RehberV12:Diodes_X2-DFN1006-3_REVIEW', {1: 'CHG_GATE', 2: 'GND', 3: 'CHG_ARM'})
    add(s, 'U3', 'TPS62840DLCR', 'RehberPower:TPS62840DLC', 'RehberPower:TI_DLC0008B_TPS62840',
        {1: 'GND', 2: 'VSYS', 3: 'GND', 4: 'VSYS', 5: 'BUCK_VSET', 6: 'GND', 7: 'BUCK_SW', 8: '3V2'}, '3,2 V: işlemcinin 3,0 V alt sınırına pay; kamera çıkışı (≈2,48 V) hâlâ yüksek okunur')
    add(s, 'L2', '2.2uH DFE201612E-2R2M', 'Device:L', 'RehberPower:Murata_DFE201612E', {1: 'BUCK_SW', 2: '3V2'})
    c(s, 'C210', '22uF 10V', '3V2', '0603')
    c(s, 'C211', '4.7uF 16V', 'VSYS', '0402')
    r(s, 'R210', '102k 1%', 'BUCK_VSET', 'GND', 'TPS62840DLC Tablo 1: 3,2 V')

    s = 'islemci'
    mcu = {1: 'WIFI_RF', 2: 'MCU_RF_3V2', 3: 'MCU_RF_3V2', 4: 'MCU_EN', 20: '3V2', 28: None, 29: 'MCU_VDD_SPI', 30: None, 31: None, 32: None,
           33: None, 34: None, 35: None, 46: '3V2', 53: 'XTAL_N', 54: 'XTAL_P_IC', 55: '3V2', 56: '3V2', 57: 'GND'}
    for row in pinmap['bacaklar']:
        mcu[row['qfn56']] = row['rev_a']
    add(s, 'U1', 'ESP32-S3FH4R2', 'RehberMCU:ESP32_S3FH4R2', 'RehberMCU:ESP32-S3FH4R2_QFN56_EP5p7_REVIEW', mcu)
    c(s, 'C100', '10uF 25V', '3V2', '0603')
    c(s, 'C101', '1uF 25V', 'MCU_RF_3V2', '0402', note='bacak 2-3 yanına')
    c(s, 'C113', '10uF 6.3V', 'MCU_RF_3V2', '0402', note='L100 çıkışı')
    c(s, 'C114', '1uF 25V', '3V2', '0402', note='L100 girişi')
    c(s, 'C115', '1uF 25V', '3V2', '0402', note='VDDA, bacak 55-56 yanına')
    c(s, 'C102', '1uF 25V', 'MCU_VDD_SPI', '0402')
    c(s, 'C112', '100nF 25V', 'MCU_VDD_SPI', note='bacak 29 yanına')
    c(s, 'C103', '1uF 25V', 'MCU_EN', '0402')
    for i in range(4):
        c(s, f'C{104 + i}', '100nF 25V', '3V2', note='bacak 20, 46, 55, 56 yanına')
    add(s, 'L100', '0402DC-2N0XJRW', 'Device:L', FP['0402L'], {1: '3V2', 2: 'MCU_RF_3V2'}, '2,0 nH ±%5, ≤ 35 mΩ, 1,3 A (85 °C); değer Espressif modül şemasından')
    add(s, 'Y1', '40 MHz ECS-400-10-37B2-CKY-TR', 'Device:Crystal_GND24', 'Crystal:Crystal_SMD_2016-4Pin_2.0x1.6mm', {1: 'XTAL_P', 2: 'GND', 3: 'XTAL_N', 4: 'GND'})
    c(s, 'C108', '15pF 25V C0G (ayarlanacak)', 'XTAL_P', note='10 pF yük = 15/2 + ≈2,5 pF kart payı (varsayım); ilk kartta frekans ölçülerek')
    c(s, 'C109', '15pF 25V C0G (ayarlanacak)', 'XTAL_N', note='C108 ile aynı')
    c(s, 'C110', 'ayarlanacak', 'WIFI_RF', note='anten uyumu ölçülerek seçilir')
    c(s, 'C111', 'ayarlanacak', 'WIFI_ANT', note='anten uyumu ölçülerek seçilir')
    add(s, 'L101', '0R / ayarlanacak', 'Device:L', 'Inductor_SMD:L_0201_0603Metric', {1: 'WIFI_RF', 2: 'WIFI_ANT'})
    add(s, 'J5', '20449-001E-03 (MHF4 anten)', 'Connector:Conn_Coaxial', 'RehberRadio:MHF4', {1: 'WIFI_ANT', 2: 'GND'})
    r(s, 'R100', '10k', 'MCU_EN', '3V2')
    r(s, 'R101', '4.7k', 'I2C_SDA', '3V2')
    r(s, 'R102', '4.7k', 'I2C_SCL', '3V2')
    r(s, 'R103', '10k', 'IRQ_SHARED', '3V2')
    r(s, 'R104', '10k', 'KEY_READ', '3V2')
    r(s, 'R105', '10k', 'KEY_STOP', '3V2')
    r(s, 'R106', '100k', 'AMP_SD', 'GND', 'GPIO46 açılışta düşük; hoparlör sessiz başlar')
    r(s, 'R107', '100k', 'LED_PWM', 'GND', 'GPIO45 açılışta düşük (VDD_SPI 3,3 V seçimi)')
    r(s, 'R108', '100k', 'PPG_EN', 'GND', 'Nabız adası takılmazsa boşta kalmaz')
    r(s, 'R109', '0R / ayarlanacak', 'XTAL_P_IC', 'XTAL_P', 'Espressif donanım kılavuzu ilk değer olarak 24 nH bobin önerir (aynı 0201 ped); ilk kartta ölçülerek')
    r(s, 'R110', '499R', 'LOG_TXD', 'LOG_TXD_S', 'Espressif şema listesi: harmonikleri bastırır')
    r(s, 'R111', '360k 1%', '3V2', 'VMON', 'Eşik 0,405 V × (1 + 360/59) = 2,88 V; direnç sapması ve sıcaklıkla 2,75-3,01 V')
    r(s, 'R112', '59.0k 1%', 'VMON', 'GND')
    r(s, 'R113', '10k', 'I2S_DOUT', '3V2', 'GPIO0 açılışta yüksek: normal açılış')
    add(s, 'U14', 'TPS3808G01DRVR', 'RehberSequence:TPS3808G01_DRV', 'RehberSupervisor:TI_DRV0006_TPS3808_REVIEW', {
        1: '3V2', 2: 'VMON', 3: None, 4: '3V2', 5: 'GND', 6: 'MCU_EN', 7: 'GND'}, 'Açık savak; CT boş: ≈20 ms sıfırlama')
    c(s, 'C116', '100nF 25V', '3V2', note='U14 yanına')
    c(s, 'C117', '1nF 25V', 'VMON', note='denetçi girişi gürültü süzgeci')
    for i, net in enumerate(['USB_DM', 'USB_DP', 'MCU_EN', 'LOG_TXD_S', 'I2S_DOUT'], 1):
        add(s, f'TP{i}', net, 'Connector:TestPoint', 'TestPoint:TestPoint_Pad_D1.0mm', {1: net}, 'GPIO0: sıfırlarken GND, yükleme kipi' if net == 'I2S_DOUT' else '')

    s = 'kamera'
    for ref, value, out, en, ca, cb in (('U4', 'TPS7A02 2,8 V', 'CAM_2V8', 'CAM_PWR_EN', 'C400', 'C401'), ('U5', 'TPS7A02 1,5 V', 'CAM_1V5', 'CAM_DVDD_EN', 'C402', 'C403')):
        add(s, ref, value, 'RehberMotorSmall:TPS7A02_DQN', 'RehberMotorSmall:TI_DQN0004A_TPS7A02_REVIEW', {1: out, 2: 'GND', 3: en, 4: 'VSYS', 5: 'GND'})
        c(s, ca, '1uF 25V', 'VSYS', '0402')
        c(s, cb, '1uF 25V', out, '0402', note='25 V: 10 V luk 1 µF 2,8 V altında 0,41 µF a iner, TPS7A02 en az 0,5 µF ister')
    r(s, 'R400', '4.7k', 'CAM_SDA', 'CAM_2V8')
    r(s, 'R401', '4.7k', 'CAM_SCL', 'CAM_2V8')
    r(s, 'R402', '22R', 'CAM_XCLK', 'CAM_XCLK_S')
    r(s, 'R403', '68k', 'CAM_RESET_N', 'CAM_2V8', 'Donanım sıfırlama bacağı yok; C405 ile sıfırlama, 1,5 V oturduktan en az 6 ms sonra kalkar (kondansatör payları dahil)')
    c(s, 'C405', '1uF 25V', 'CAM_RESET_N', '0402')
    r(s, 'R404', '100k', 'CAM_2V8', 'CAM_DVDD_EN', 'Sıra: DOVDD, AVDD, sonra DVDD (OV3660 bölüm 2.4.2)')
    c(s, 'C404', '100nF 25V', 'CAM_DVDD_EN')
    add(s, 'FB400', 'BLM03AX241SN1D', 'Device:L', 'Inductor_SMD:L_0201_0603Metric', {1: 'CAM_2V8', 2: 'CAM_AVDD'}, 'DC direnci en çok 0,43 Ω; analog hat 28 mA')
    c(s, 'C406', '1uF 25V', 'CAM_AVDD', '0402')
    pads, symbol, block = camera_flex(pinmap)
    add(s, 'J4', 'Molex 503480-2400 / OV3660', symbol, 'RehberMolex:Molex_5034802400_REVIEW', pads, block)

    s = 'ses_dokunma'
    add(s, 'U6', 'MAX98357AEWL+T', 'RehberAudioSmall:MAX98357A_WLP', 'RehberAudioSmall:MAX98357_W91F1', {
        'A1': 'AMP_SD_S', 'A2': 'VSYS', 'A3': 'SPK_P', 'B1': 'I2S_DOUT', 'B2': 'AMP_GAIN', 'B3': 'SPK_N', 'C1': 'I2S_BCLK_S', 'C2': 'GND', 'C3': 'I2S_LRCK_S'})
    c(s, 'C600', '10uF 25V', 'VSYS', '0603')
    c(s, 'C601', '100nF 25V', 'VSYS')
    r(s, 'R600', '2k', 'AMP_SD', 'AMP_SD_S')
    r(s, 'R601', '33R', 'I2S_BCLK', 'I2S_BCLK_S')
    r(s, 'R602', '33R', 'I2S_LRCK', 'I2S_LRCK_S')
    r(s, 'R603', '100k', 'AMP_GAIN', 'VSYS', 'Kazanç 3 dB (MAX98357A: 100 kΩ ile VDD); 8 Ω hoparlörde en çok ≈0,41 W')
    r(s, 'R604', '100k', 'I2S_DIN', 'GND', 'İki mikrofon da hattı bıraktığında yüzmesin')
    add(s, 'LS1', 'AS01208MS-SC12-WP-R', 'Device:Speaker', '', {1: 'SPK_P', 2: 'SPK_N'}, 'v84 yerleşimi için ayak izi sonraki adım')
    for ref, side, cap in (('MK1', 'GND', 'C610'), ('MK2', '3V2', 'C611')):
        add(s, ref, 'Üstten portlu I2S mikrofon (seçilecek)', 'RehberTaslak:MIKROFON_I2S_TASLAK', '',
            {'VDD': '3V2', 'GND': 'GND', 'LR': side, 'SCK': 'I2S_BCLK', 'WS': 'I2S_LRCK', 'SD': 'I2S_DIN'})
        c(s, cap, '100nF 25V', '3V2')
    add(s, 'U7', 'DRV2605LYZFR', 'RehberV12:DRV2605L_YZF', 'Package_BGA:Texas_DSBGA-9_1.4715x1.4715mm_Layout3x3_P0.5mm', {
        'C2': 'VSYS', 'A1': '3V2', 'C1': 'I2C_SCL', 'B2': 'I2C_SDA', 'B1': 'GND', 'A2': 'HAP_REG', 'A3': 'HAP_P', 'C3': 'HAP_N', 'B3': 'GND'},
        'Motor akımı 3V2 hattını yormasın diye VSYS; EN sürekli yüksek, uyku I2C ile')
    c(s, 'C700', '1uF 25V', 'VSYS', '0402')
    c(s, 'C701', '1uF 25V', 'HAP_REG', '0402')
    add(s, 'J7', 'Z titreşim motoru telleri', 'Connector_Generic:Conn_01x02', 'RehberLid:SolderWire_1x2_P1.5_REVIEW', {1: 'HAP_P', 2: 'HAP_N'})
    add(s, 'U8', 'LIS2DW12', 'RehberVitalsMotion:LIS2DW12_I2C', 'RehberVitalsMotion:LIS2DW12_LGA12_PROJECT_CANDIDATE', {
        1: 'I2C_SCL', 2: '3V2', 3: '3V2', 4: 'I2C_SDA', 5: None, 6: 'GND', 7: 'GND', 8: 'GND', 9: '3V2', 10: '3V2', 11: None, 12: 'IRQ_SHARED'},
        'Önce INT1 açık savak ve etkin düşük kurulur, sonra kesme açılır')
    add(s, 'U9', 'TMAG5273A1', 'RehberLid:TMAG5273A1_DBV', 'Package_TO_SOT_SMD:SOT-23-6', {1: 'I2C_SCL', 2: 'GND', 3: 'GND', 4: '3V2', 5: 'IRQ_SHARED', 6: 'I2C_SDA'})
    for ref in ('C800', 'C801', 'C802'):
        c(s, ref, '100nF 25V', '3V2')
    add(s, 'J6', 'Tuş ve LED esnek devresi', 'Connector_Generic:Conn_01x06', '', {1: 'KEY_READ', 2: 'GND', 3: 'KEY_STOP_K', 4: 'GND', 5: 'LED_A', 6: 'LED_K'})
    add(s, 'D2', 'BAT54LP-7', 'Device:D_Schottky', 'RehberV12:Diodes_X1-DFN1006-2_REVIEW', {1: 'KEY_STOP_K', 2: 'KEY_STOP'}, 'QON içeriden 5 V a çekili: işlemci bacağını ayırır')
    r(s, 'R800', '22R 0,2 W', 'VSYS', 'LED_A', size='0402')
    r(s, 'R801', '100R', 'LED_PWM', 'LED_GATE')
    add(s, 'Q2', 'DMN2300UFB4-7B', 'Transistor_FET:2N7002', 'RehberV12:Diodes_X2-DFN1006-3_REVIEW', {1: 'LED_GATE', 2: 'GND', 3: 'LED_K'})
    return parts


FLAGS = {'guc': ['CHARGE_5V', 'VBAT', 'GND', '3V2'], 'islemci': ['MCU_RF_3V2']}
FX = '(effects (font (size 1 1)))'


def pins_of(sym):
    return [pin for unit in children(sym, 'symbol') for pin in children(unit, 'pin')]


def sheet_text(name, title, warning, parts, libs, rootid):
    sid = uid('sheet-' + name)
    subset = [p for p in parts if p['sheet'] == name]
    used = sorted({p['lib'] for p in subset} | ({'power:PWR_FLAG'} if name in FLAGS else set()))
    out = [f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {uid("screen-" + name)}) (paper "A2") '
           f'(title_block (title {q("REHBER v12 Rev A / " + title + " / TASLAK")}) (rev "0.1"))',
           '(lib_symbols ' + ' '.join(emit(libs[u]) for u in used) + ')']
    big_y, small = 45.72, 0
    for p in subset:
        pins = pins_of(libs[p['lib']])
        ys = [float(child(pin, 'at')[2]) for pin in pins]
        if len(pins) >= 5:
            half = max(max(ys), -min(ys))
            sx, sy = 76.2, round((big_y + half) / 1.27) * 1.27
            big_y = sy + half + 22.86
        else:
            sx, sy = round((187.96 + (small // 11) * 88.9) / 1.27) * 1.27, 38.1 + (small % 11) * 30.48
            small += 1
        assert sx < 560 and sy < 400, (name, p['ref'], sx, sy)
        ref, top = p['ref'], max(ys) + 7
        out.append(f'(symbol (lib_id {q(p["lib"])}) (at {sx:g} {sy:g} 0) (unit 1) (in_bom yes) (on_board yes) (dnp {"yes" if p["dnp"] else "no"}) (uuid {uid(ref)})')
        # Dikey iki uçlularda yazı gövdenin yanına gider; üstte uç etiketiyle çakışır.
        side = {'R': (-3.81, 'right'), 'C': (-3.81, 'right'), 'L': (-3.81, 'right'), 'F': (-3.81, 'right'), 'Q': (7.62, 'left'), 'Y': (7.62, 'left')}.get(ref[0] if ref[:2] != 'LS' else '')
        for prop, value, row in (('Reference', ref, 0), ('Value', p['value'], 1), ('Footprint', p['footprint'], 2), ('Datasheet', '', 2)):
            hide = ' (hide yes)' if row == 2 else ''
            tx, ty, just = (sx + side[0], sy - 1.27 + 2.54 * min(row, 1), f' (justify {side[1]})') if side else (sx, sy - top + 2.54 * min(row, 1), '')
            if ref[0] in 'QY':
                ty += 7.62 if ref[0] == 'Y' else 0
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
    for i, net in enumerate(FLAGS.get(name, [])):
        ref, x, y = f'#FLG{name}{i}', 25.4 + 30.48 * i, 381.0
        out.append(f'(symbol (lib_id "power:PWR_FLAG") (at {x:g} {y:g} 0) (unit 1) (in_bom no) (on_board yes) (dnp no) (uuid {uid(ref)}) '
                   f'(property "Reference" {q(ref)} (at {x:g} {y - 8:g} 0) (effects (font (size 1 1)) (hide yes))) (property "Value" "PWR_FLAG" (at {x:g} {y - 4:g} 0) {FX}) '
                   f'(instances (project {q(PROJECT)} (path "/{rootid}/{sid}" (reference {q(ref)}) (unit 1)))))')
        out.append(f'(global_label {q(net)} (shape input) (at {x:g} {y:g} 0) (effects (font (size 0.9 0.9)) (justify left)) (uuid {uid(ref + "l")}))')
    out.append(f'(text {q(warning)} (at 15 400 0) (effects (font (size 1.5 1.5)) (justify left)) (uuid {uid(name + "note")}))')
    out.append('(embedded_fonts no))')
    return '\n'.join(out) + '\n'


def build(pinmap=None):
    """{dosya adı: metin}; dosya yazmaz."""
    pinmap = pinmap or json.loads(PINMAP.read_text(encoding='utf-8'))
    parts = circuit(pinmap)
    libs = {name: load_symbol(name) for name in sorted({p['lib'] for p in parts} | {'power:PWR_FLAG'})}
    for p in parts:
        names = {child(pin, 'number')[1] for pin in pins_of(libs[p['lib']])}
        assert set(p['pins']) == names, (p['ref'], sorted(names ^ set(p['pins'])))
    rootid, files = uid('root'), {}
    root = [f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A4") (lib_symbols)',
            '(title_block (title "REHBER v12 / v84 gövdesi için Rev A elektroniği / TASLAK") (rev "0.1"))']
    for i, (name, title, warning) in enumerate(SHEETS):
        y = 30 + i * 36
        root.append(f'(sheet (at 25 {y}) (size 95 24) (stroke (width 0.1524) (type default)) (fill (color 0 0 0 0)) (uuid {uid("sheet-" + name)}) '
                    f'(property "Sheetname" {q(name)} (at 25 {y - 1} 0) {FX}) (property "Sheetfile" {q(name + ".kicad_sch")} (at 25 {y + 26} 0) {FX}) '
                    f'(instances (project {q(PROJECT)} (path "/{rootid}" (page "{i + 2}")))))')
        if name == 'kamera':
            warning = f'{camera_flex(pinmap)[2]} {warning}'
        files[name + '.kicad_sch'] = sheet_text(name, title, warning, parts, libs, rootid)
    root.append(f'(text "Devre taslağı. Kart yok, ölçüm yok. ERC yalnız bağlantı hatası arar." (at 20 185 0) (effects (font (size 1.5 1.5)) (justify left)) (uuid {uid("note")}))')
    root.append('(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
    files[PROJECT + '.kicad_sch'] = '\n'.join(root) + '\n'
    files[PROJECT + '.kicad_pro'] = json.dumps({'meta': {'filename': PROJECT + '.kicad_pro', 'version': 1}}, indent=2) + '\n'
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
    fp_libs = sorted({p['footprint'].split(':')[0] for p in parts if p['footprint']})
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


def run_erc(files):
    cli = shutil.which('kicad-cli')
    if not cli:
        print('kicad-cli bulunamadı; ERC koşulmadı.')
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / 'erc.json'
        subprocess.run([cli, 'sch', 'erc', '--format', 'json', '--severity-all', '--output', str(report), str(OUT / (PROJECT + '.kicad_sch'))],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        raw = json.loads(report.read_text(encoding='utf-8'))
        netlist = Path(tmp) / 'net.xml'
        subprocess.run([cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '--output', str(netlist), str(OUT / (PROJECT + '.kicad_sch'))],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        drawn = {(n.get('ref'), n.get('pin')): net.get('name').lstrip('/') for net in ET.parse(netlist).iter('net') for n in net.iter('node')}
    wanted = {(p['ref'], pin): net for p in json.loads(files['design.json']) for pin, net in p['pins'].items() if net}
    # KiCad'in bağlantı listesi design.json ile bacak bacak aynı olmalı (boş bacaklar "unconnected-" adını alır).
    wrong = sorted(k for k in set(drawn) | set(wanted) if drawn.get(k) != wanted.get(k) and not (k not in wanted and drawn[k].startswith('unconnected-')))
    found = [{'sayfa': s['path'], 'tur': v['type'], 'onem': v['severity'], 'aciklama': v['description'],
              'yer': [i['description'] for i in v['items']]} for s in raw['sheets'] for v in s['violations']]
    data = {'kicad': raw['kicad_version'], 'sema_sha256': digest(files), 'baglanti_listesi_bacak': len(wanted),
            'baglanti_listesi_farki': [f'{ref}.{pin}' for ref, pin in wrong], 'hata': sum(f['onem'] == 'error' for f in found),
            'uyari': sum(f['onem'] == 'warning' for f in found), 'bulgular': found}
    (OUT / 'erc.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f"ERC: {data['hata']} hata, {data['uyari']} uyarı; bağlantı listesi {len(wanted)} bacak, {len(wrong)} fark")
    for f in found:
        print(' ', f['onem'], f['sayfa'], f['tur'], f['yer'][:2])
    return 1 if data['hata'] or wrong else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='v12 Rev A şeması')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--erc', action='store_true')
    args = ap.parse_args(argv)
    files = build()
    if args.check:
        stale = [n for n, text in files.items() if not (OUT / n).exists() or (OUT / n).read_text(encoding='utf-8') != text]
        print('Şema üreticiyle aynı.' if not stale else f'HATA: farklı dosyalar {stale}')
        return 1 if stale else 0
    (OUT / 'libraries').mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text, encoding='utf-8')
    print(f"{len(json.loads(files['design.json']))} parça, {len(SHEETS)} sayfa")
    return run_erc(files) if args.erc else 0


if __name__ == '__main__':
    sys.exit(main())
