#!/usr/bin/env python3
"""v14 anakartı bir şarjla kaç saat çalışır? HESAP: hiçbir akım ölçülmedi, kart yok. Bugünkü yazılımın düzeni: bilek kıpırdadıkça
saat uyanık ve Wi-Fi bağlı; iki dakika kıpırtısızlıktan sonra 100 ms'lik dilimlerle uyur (firmware/poc/RestSleep.h)."""
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / 'hardware' / 'v14-anakart' / 'guc.json'
CELL_V, RAIL_V, EFF = 3.7, 3.24, 0.92                   # TPS63802; verim varsayım
PIL_MAH = 450
CASES = {
    'beklenen': {
        'kullanilir_pay': 0.85, 'uyanik_saat': 8, 'uyanik_islemci_ma': 44, 'uykuda_islemci_ma': 3.0,
        'okuma_ma_s': [[200, 3], [110, 2], [120, 20]], 'okuma': 30, 'konum': 3, 'konum_s': 30, 'nabiz': 3, 'alici_uyku_ma': 0.047},
    'kotu': {
        'kullanilir_pay': 0.70, 'uyanik_saat': 14, 'uyanik_islemci_ma': 60, 'uykuda_islemci_ma': 6.0,
        'okuma_ma_s': [[300, 6], [150, 5], [250, 30]], 'okuma': 30, 'konum': 10, 'konum_s': 60, 'nabiz': 10, 'alici_uyku_ma': 0.100},
}
SOURCES = {
    'uyanik_islemci_ma': 'Wi-Fi bağlı, modem uykusunda 44 mA: aynı yonganın kartı, wiki.seeedstudio.com/xiao_esp32s3_getting_started; kötü değer tahmin',
    'uykuda_islemci_ma': "Hafif uyku 0,24 mA (ESP32-S3-WROOM-1 v1.8) + her 100 ms'de birkaç ms uyanma; tahmin",
    'uyanik_saat': 'Bileğin kıpırdadığı saatler; tahmin, ölçülmüş kullanıcı yok',
    'okuma_ma_s': "v13 dizme.json ile aynı bütçe (pilden, mA × saniye)",
    'IMU_MA': 'LSM6DS3TR-C, ivme + dönme, yüksek başarım 0,90 mA',
    'GNSS_MA': 'MAX-M10S, UBX-22028884: arama 13,8 mA, uyku 46 µA',
    'NABIZ_MA': "MAX30101: 0,6 mA + ışık 34 mA × 411 µs × 100/s, pilden; boştaki yükselteç 2,4 mA",
}
IMU_MA, GNSS_MA, NABIZ_MA, SMALL_MA = 0.90, 13.8, 0.6 + 34 * 0.0411 + 2.4, 0.08    # SMALL: bölücüler, düzenleyiciler, kapalı yükselteç
NABIZ_S = 30


def from_cell(ma):
    return ma * RAIL_V / (EFF * CELL_V)


def day(c):
    awake = from_cell(c['uyanik_islemci_ma'] + IMU_MA) + SMALL_MA
    asleep = from_cell(c['uykuda_islemci_ma'] + IMU_MA) + SMALL_MA
    rows = {
        'uyanik': awake * c['uyanik_saat'],
        'uykuda': asleep * (24 - c['uyanik_saat']),
        'okuma': sum(ma * s for ma, s in c['okuma_ma_s']) / 3600 * c['okuma'],
        'konum': from_cell(GNSS_MA) * c['konum_s'] / 3600 * c['konum'],
        'nabiz': NABIZ_MA * NABIZ_S / 3600 * c['nabiz'],
        'alici_uykuda': from_cell(c['alici_uyku_ma']) * 24,
    }
    total, have = sum(rows.values()), PIL_MAH * c['kullanilir_pay']
    return {'uyanik_ma': round(awake, 1), 'uykuda_ma': round(asleep, 1), 'gunluk_mah': {k: round(v, 2) for k, v in rows.items()},
            'toplam_mah': round(total, 1), 'pilden_alinan_mah': round(have, 1), 'saat': round(have / total * 24, 1)}


def result():
    return {'durum': 'HESAP; hiçbir akım ölçülmedi, kart yok', 'pil_mah': PIL_MAH, 'girdiler': CASES, 'kaynak': SOURCES,
            **{k: day(c) for k, c in CASES.items()},
            'acil_cagrida_10_dakika_arama_mah': round(from_cell(GNSS_MA) / 6, 2),
            'alici_hep_acik_mah': round(from_cell(GNSS_MA) * 24, 1)}


if __name__ == '__main__':
    if '--record' in sys.argv:
        OUT.write_text(json.dumps(result(), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for case in CASES:
        r = result()[case]
        print(case, r['saat'], 'saat;', r['gunluk_mah'])
