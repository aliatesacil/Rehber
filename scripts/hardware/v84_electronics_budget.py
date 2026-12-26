#!/usr/bin/env python3
"""v84 gövdesinin elektronik bütçesi: alan, yükseklik, kütle, güç ve tepe akım.

Soru: `mechanical/v84-hissedilmez` gövdesine hangi elektronik gerçekten sığar? İki kademe ve bir
seçenek hesaplanır:

  A     Rev A: ESP32-S3 (Wi-Fi/BLE), kamera, ses, titreşim, güç. LTE/GNSS yok, nabız ölçümü yok.
  A+N   Rev A ve yaylı nabız (PPG) adası.
  B     Rev B: Rev A+N ve nRF9151 (LTE-M/GNSS) ile eSIM.

Geometri doğrudan SCAD dosyasından okunur. Parça ölçülerinin her birinin kaynağı yazılıdır;
depoda kaynağı olmayan değer "teyit edilmedi" diye işaretlenir. Sığmayan FAIL, kararı bir parça
seçimine ya da ölçüme bağlı olan AÇIK yazılır. Hiçbir sayı ölçüm değildir: kart yoktur.

Kullanım (.tools/placement-python/bin/python ile):
  v84_electronics_budget.py           hesaplar, hardware/v12-hissedilmez/electronics-budget.json yazar
  v84_electronics_budget.py --check   yazmaz; kayıtlı JSON hesapla aynı mı bakar
  v84_electronics_budget.py --place   önce Rev A parçalarını karta dizmeyi dener (OR-Tools) ve
                                      placement-revA.json yazar. Bu bir sığma kanıtıdır, yerleşim
                                      tasarımı değildir: iz, RF, ısı ve akım yolu düşünülmez.
"""
import argparse
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
SCAD = ROOT / 'mechanical' / 'v84-hissedilmez' / 'hissedilmez84.scad'
CHECK = ROOT / 'mechanical' / 'v84-hissedilmez' / 'check.json'
OUT = ROOT / 'hardware' / 'v12-hissedilmez'
RESULT = OUT / 'electronics-budget.json'
PLACEMENT = OUT / 'placement-revA.json'

VARIANTS = ('A', 'A+N', 'B')
# Tasarım kuralları (seçimdir, ölçüm değildir).
CLEAR_Z = 0.2        # mm, parça ile gövde arasında bırakılan boşluk
FILL_LIMIT = 0.70    # avlu alanı / kullanılabilir alan; üstünde iz ve geçiş deliğine yer kalmayabilir
# Kamera FPC'sinin yolu: hesap ve çizim v84_camera_flex.py. Geri kıvrımın altında üst yüzde parça olamaz; J4'ün ağzı
# modüle bakar ve kart kenarından uzaklığı kıvrımın düz payını belirler.
FPC_ZONE = (-3.3, 23.8, 3.3, 25.8)
J4_SPOT = {'yuz': 'B', 'dondu': False, 'x': -6.3, 'y': 20.2, 'agiz': '+y'}
R_I = {'3XS': 27.0, 'XXS': 29.5, 'XS': 33.0, 'S': 38.0, 'M': 44.0, 'L': 47.0, 'XL': 54.0}

# Şarj yayı: Harwin S7271-45R, üreticinin çizimi (yayın 3, 10.04.20), mm. Değme noktası gövdenin ortasında değil, bir ucundadır;
# 'degme' ve 'ped' o uçtan ölçülür. 'calisma': üreticinin 1,40-1,70 aralığının ortası. 'govde_z': yayın basılmayan kısmının boyu.
SPRING = {'boy': 3.50, 'en': 1.50, 'serbest': 2.0, 'calisma': 1.55, 'govde_z': 1.15, 'degme': 0.92, 'ped': [(0.0, 0.50), (0.85, 2.95)], 'pay': 0.15}
# Yayların karttaki yeri. Gömülü pedler bileğin yayına diktir: x = ±5,00'teki pedin iç ucu z = 1,05'te bedene göre ±5,12-5,29'dadır.
# Ortadaki yay nabız körüğüne girmesin diye üçü birden 0,15 mm proksimale kayar. SPRING_LONG: uzun ucun baktığı yön.
SPRING_SIDE_X, SPRING_DY, SPRING_LONG = 5.20, -0.15, (-1, -1, 1)

# ---------------------------------------------------------------- parçalar
# Avlu (courtyard) ve yükseklik kaynakları
SRC = {
    'v64': 'mechanical/v64-esp32-host/host64_bodies.scad (KiCad ayak izinden); seçilen pasiflerin yüksekliği parca-secimi.json',
    'v10': 'hardware/v10/power/RehberPower.pretty avlusu; yükseklik hardware/v10/power/README.md',
    'drv': 'RehberSupervisor.pretty/TI_DRV0006 avlusu; yükseklik TI SBVS050 (WSON-6 en çok 0,8 mm)',
    'kicad': 'KiCad 9 ayak izi kütüphanesi avlusu; yükseklik teyit edilmedi',
    'v84': 'mechanical/v84-hissedilmez/hissedilmez84.scad gövdesi + çevresine 0,2 mm',
    'coilcraft': 'KiCad L_0402 avlusu; gövde Coilcraft Doc 1153-1 (en çok 1,11 × 0,66 × 0,65 mm)',
    'harwin': 'Harwin S7271-45R çizimi (yayın 3, 10.04.20); gövdenin çevresine 0,15 mm',
    'tahmin': 'parça ya da bağlantı seçilmedi; alan tahmindir, teyit edilmedi',
}


def part(ref, name, w, h, z, src, variants=VARIANTS, body=None, qty=1, face=None, at=None, rho=2.0):
    """w×h avlu (mm), z yükseklik (mm). body: kütle için gövde ölçüsü. at: avlunun sol-alt köşesi."""
    return dict(ref=ref, name=name, w=w, h=h, z=z, src=src, variants=tuple(variants), qty=qty,
                body=body or (max(w - 0.5, 0.3), max(h - 0.5, 0.3)), face=face, at=at, rho=rho)


def passive(ref, size, note, variants=VARIANTS, qty=1, z=None):
    # Yükseklik: seçilen parçaların belgedeki en çok değeri (parca-secimi.json); 4,7 µF ve 10 µF'lık 0402 0,70 mm'dir.
    w, h, usual, bw, bh, rho = {
        '0201': (1.49, 0.79, 0.33, 0.6, 0.3, 4.0),
        '0402': (1.91, 1.01, 0.60, 1.0, 0.5, 4.5),
        '0603': (3.05, 1.55, 1.05, 1.6, 0.8, 5.0),
    }[size]
    return part(ref, f'{note} ({size})', w, h, z or usual, 'v64', variants, (bw, bh), qty, rho=rho)


PARTS = [
    # İşlemci
    part('U1', 'ESP32-S3FH4R2 QFN56', 8.29, 8.29, 0.90, 'v64', body=(7.0, 7.0)),
    part('Y1', '40 MHz kristal 2016', 2.69, 3.09, 0.55, 'v64', body=(2.0, 1.6), rho=3.0),
    passive('C100', '0603', 'işlemci besleme deposu'),
    passive('C101-C103', '0402', 'RF beslemesi, VDD_SPI, EN', qty=3),
    passive('C113', '0402', 'RF bobini çıkışı 10 µF', z=0.70),
    passive('C114-C115', '0402', 'RF bobini girişi, VDDA', qty=2),
    passive('C104-C107', '0201', 'besleme bacakları', qty=4),
    passive('C112', '0201', 'VDD_SPI yüksek frekans'),
    part('L100', '0402DC-2N0XJRW RF besleme bobini (0402)', 1.91, 1.01, 0.65, 'coilcraft', body=(1.11, 0.66), rho=4.5),
    passive('R100-R113', '0201', 'EN, I2C, IRQ, tuşlar, açılış bacakları, günlük, gerilim eşiği', qty=14),
    part('U14', 'TPS3808G01 gerilim denetçisi WSON-6', 2.85, 2.55, 0.80, 'drv', body=(2.0, 2.0)),
    passive('C116-C117', '0201', 'gerilim denetçisi', qty=2),
    passive('C108-C111', '0201', 'kristal ve anten uyumu', qty=4),
    passive('L101', '0201', 'anten uyumu, seri'),
    part('J5', 'Wi-Fi/BLE anten konnektörü (MHF4)', 5.04, 3.24, 1.40, 'v64', body=(3.0, 2.0), rho=4.0),
    part('TP1-TP5', 'servis pedi 1 mm', 2.09, 2.09, 0.05, 'v64', body=(1.0, 1.0), qty=5),
    # Güç
    part('U2', 'BQ25628 şarj ve güç yolu', 3.90, 3.50, 1.00, 'v10', body=(2.5, 3.0)),
    part('L1', '1 µH XGL3512', 3.85, 4.15, 1.20, 'v10', body=(3.35, 3.65), rho=5.5),
    passive('C200-C203', '0603', 'PMID, SYS, BAT', qty=4),
    passive('C204', '0402', 'VBUS'),
    passive('C205', '0402', 'REGN 4,7 µF', z=0.70),
    passive('C206-C207', '0201', 'BTST, PMID yüksek frekans', qty=2),
    passive('R200-R206', '0201', 'ILIM, NTC bölücü, CE, kapı', qty=7),
    part('Q1', 'şarj izni N-MOSFET SOT-883', 1.49, 1.09, 0.50, 'v64', body=(1.0, 0.6)),
    part('D1', '5 V girişi koruma diyodu SOD-882', 1.60, 1.20, 0.50, 'kicad', body=(1.0, 0.6)),
    part('D2', 'STOP tuşu ile şarj yongası arası Schottky SOD-882', 1.60, 1.20, 0.53, 'kicad', body=(1.0, 0.6)),
    part('U3', 'TPS62840 3,2 V düşürücü', 2.40, 2.50, 1.00, 'v10', body=(1.5, 2.0)),
    part('L2', '2,2 µH DFE201612E', 2.90, 2.30, 1.20, 'v10', body=(2.0, 1.6), rho=5.5),
    passive('C210', '0603', '3,2 V çıkış'),
    passive('C211', '0402', '3,2 V düşürücü girişi 4,7 µF', z=0.70),
    passive('R210', '0201', 'gerilim ayarı 102 kΩ'),
    part('J1', 'şarj yay teması', SPRING['boy'] + 2 * SPRING['pay'], SPRING['en'] + 2 * SPRING['pay'], SPRING['serbest'], 'harwin', body=(3.5, 1.5), qty=3, face='B', at='POGO'),
    part('J2-J3', 'pil lehim pedleri (artı, eksi, NTC)', 5.0, 2.5, 0.60, 'tahmin', qty=2, body=(4.0, 1.0)),
    # Kamera
    part('J4', '24 pin kamera konnektörü 503480-2400', 14.59, 4.94, 1.20, 'v64', body=(13.6, 3.4), rho=1.6),
    part('U4-U5', 'kamera LDO X2SON 2,8 V ve 1,5 V', 1.91, 1.59, 0.40, 'v64', body=(1.0, 1.0), qty=2),
    passive('C400-C403', '0402', 'kamera beslemesi', qty=4),
    passive('C405-C406', '0402', 'kamera RESET gecikmesi ve analog besleme', qty=2),
    passive('C404', '0201', '1,5 V gecikmesi'),
    passive('FB400', '0201', 'analog besleme ferriti'),
    passive('R400-R404', '0201', 'SCCB ve RESET çekme, XCLK seri, 1,5 V gecikmesi', qty=5),
    # Ses
    part('LS1', 'hoparlör AS01208MS-SC12-WP-R', 5.9, 12.4, 3.0, 'v84', body=(5.5, 12.0), face='F', at='LS1', rho=None),
    part('U6', 'MAX98357A ses yükselteci WLP', 2.05, 1.96, 0.64, 'v64', body=(1.4, 1.4)),
    passive('C600', '0603', 'yükselteç besleme deposu'),
    passive('C601', '0201', 'yükselteç besleme'),
    passive('R600-R604', '0201', 'SD çekme, saat seri, kazanç, mikrofon hattı', qty=5),
    part('MK1', 'mikrofon (üstten portlu, seçilecek)', 3.16, 4.0, 1.10, 'kicad', body=(2.65, 3.5), face='F', at='MK1'),
    part('MK2', 'mikrofon (üstten portlu, seçilecek)', 3.16, 4.0, 1.10, 'kicad', body=(2.65, 3.5), face='F', at='MK2'),
    passive('C610-C611', '0201', 'mikrofon besleme', qty=2),
    # Titreşim
    part('U7', 'DRV2605L titreşim sürücüsü DSBGA-9', 3.48, 3.48, 0.65, 'kicad', body=(1.5, 1.5)),
    passive('C700-C701', '0402', 'sürücü beslemesi ve REG', qty=2),
    part('J7', 'titreşim motoru telleri', 3.6, 1.8, 0.60, 'tahmin', body=(2.5, 1.0)),
    part('M1', 'Z ekseni titreşim motoru Ø7 (kart üstünde)', 7.4, 7.4, 2.0, 'v84', ('A', 'A+N'), (7.0, 7.0),
         face='F', at='M1', rho=None),
    # Algılayıcılar ve ışık
    part('U8', 'LIS2DW12 ivmeölçer', 2.69, 2.69, 0.70, 'v64', body=(2.0, 2.0)),
    part('U9', 'TMAG5273 kapak Hall algılayıcısı', 3.49, 4.19, 1.10, 'v64', body=(2.8, 2.9), face='F', at='U9'),
    passive('C800-C802', '0201', 'algılayıcı beslemesi', qty=3),
    part('Q2', 'aydınlatma LED anahtarı SOT-883', 1.49, 1.09, 0.50, 'v64', body=(1.0, 0.6)),
    passive('R800', '0402', 'LED akım direnci'),
    passive('R801', '0201', 'LED kapı direnci'),
    part('J6', 'tuş ve LED esnek devresi lehim pedleri', 5.0, 3.0, 0.60, 'tahmin', body=(4.0, 2.0)),
    # Nabız adası
    part('J8', 'nabız adası esnek devresi lehim pedleri', 5.0, 3.0, 0.60, 'tahmin', ('A+N', 'B'), (4.0, 2.0)),
    part('U10', 'MAX30101 için 1,8 V LDO X2SON', 1.91, 1.59, 0.40, 'v64', ('A+N', 'B'), (1.0, 1.0)),
    passive('C900-C901', '0402', '1,8 V', ('A+N', 'B'), 2),
    part('U11', 'nabız LED beslemesi yükselticisi (seçilecek)', 2.5, 2.5, 0.80, 'tahmin', ('A+N', 'B'), (2.0, 2.0)),
    part('L3', 'yükseltici bobini (seçilecek)', 2.9, 2.3, 1.20, 'tahmin', ('A+N', 'B'), (2.0, 1.6), rho=5.5),
    passive('C902-C903', '0402', 'yükseltici giriş ve çıkış', ('A+N', 'B'), 2),
    # LTE/GNSS
    part('U12', 'nRF9151 SiP', 12.74, 11.74, 1.04, 'v64', ('B',), (12.1, 11.1), face='F', rho=3.0),
    part('U13', 'ST4SIM-200M eSIM MFF2', 6.89, 5.89, 0.90, 'v64', ('B',), (6.0, 5.0)),
    part('J9-J10', 'LTE ve GNSS anten konnektörü (MHF4)', 5.04, 3.24, 1.40, 'v64', ('B',), (3.0, 2.0), 2, rho=4.0),
    passive('C950', '0603', 'modem besleme deposu', ('B',)),
    passive('C951-C955', '0201', 'modem ve SIM beslemesi', ('B',), 5),
    passive('Z1-Z6', '0201', 'LTE ve GNSS anten uyumu', ('B',), 6),
]

# Kütlesi v84 kütle tablosunda ayrı satır olan parçalar: "Yongalar + pasifler" satırına girmez.
MASS_ELSEWHERE = {'LS1', 'M1', 'MK1', 'MK2', 'J1'}

# ---------------------------------------------------------------- güç
# (düşük, beklenen, yüksek), kaynak, durum
REPO, DATASHEET, GUESS = 'depoda kaynak var', 'üretici belgesinden okundu, depoda kopyası yok', 'teyit edilmedi'
LOADS_MA = {
    'derin_uyku_islemci': ((0.008, 0.008, 0.020), 'hardware/v10/research/v62-cost-down/README.md: ≈8 µA', REPO),
    'derin_uyku_digerleri': ((0.025, 0.040, 0.110), 'algılayıcı, güç yolu ve kaçak payı; içinde gerilim denetçisi ≈0,010 mA; parça toplamı yapılmadı', GUESS),
    'wifi_modem_uykusu': ((19.5, 22.0, 40.1), 'ESP32-S3 veri sayfası v2.2 Tablo 5-9: 80 MHz boşta 22,0 mA; ESP-IDF Wi-Fi düşük güç tablosu: frekans düşürme '
                          'ile 19,5 (DTIM 10), 160 MHz sabit 40,1 (DTIM 1). Bugünkü PoC bu kipte: Arduino çekirdeğinde CONFIG_PM_ENABLE kapalı', DATASHEET),
    'wifi_hafif_uyku': ((0.93, 2.45, 8.0), 'ESP-IDF Wi-Fi düşük güç tablosu, otomatik hafif uyku: DTIM 10 0,93, DTIM 1 2,45 mA (yalnız yonga, ekranlı kutu). '
                        'Kötü değer kalabalık ev ağı için tahmin. ESP-IDF ile derlenmiş yazılım gerekir', DATASHEET),
    'dinleme_bileklikte': ((30.0, 45.0, 90.0), 'işlemci ve iki mikrofon sürekli açık; bileklikte uyandırma sözcüğü yazılımı yok', GUESS),
    'dinleme_sunucuya_akis': ((80.0, 110.0, 150.0), 'ses sürekli Wi-Fi ile sunucuya gider (bugünkü masa köprüsünün yolu)', GUESS),
    'goruntu_ve_gonderme': ((150.0, 200.0, 300.0), 'OV3660 modülü 98 mA (camera-protected-power) + Wi-Fi etkin; toplamı ölçülmedi', GUESS),
    'cevap_bekleme': ((80.0, 110.0, 150.0), 'Wi-Fi etkin, ölçülmedi', GUESS),
    'konusma': ((60.0, 120.0, 250.0), 'v08 ses 60 mA; ESIM.md 120 mA; LoadArbiter.h 250 mA', REPO),
    'titresim': ((60.0, 60.0, 90.0), 'ESIM.md 60 mA; LoadArbiter.h 90 mA', REPO),
    'lte_gonderme': ((200.0, 450.0, 500.0), 'ESIM.md 450 mA; nRF9151 tepe ≈500 mA (Nordic nwp_056)', REPO),
    'lte_bagli_bekleme': ((1.5, 3.0, 6.0), 'v08 boşta 1,5–3 mA; ESIM.md taban 3 mA', REPO),
}
READ_S = {   # bir okumanın süreleri, saniye
    'goruntu_ve_gonderme': ((2.0, 3.0, 6.0), 'bağlanma dahil; ölçülmedi'),
    'cevap_bekleme': ((1.0, 2.0, 5.0), 'services/ocr/README.md ajan 0,6–2,6 s (duman denemesi)'),
    'konusma': ((8.0, 20.0, 30.0), 'ESIM.md okuma başına 20 s ses'),
    'lte_gonderme': ((10.0, 30.0, 60.0), 'ESIM.md okuma başına 30 s LTE'),
}
CELL_MAH = {'3XS-L': 120.0, 'XL': 100.0}    # v84 README: 451230 / 401230 sınıfı; hücre seçilmedi
USABLE = 0.80                               # v08_power_budget.py kullanılabilir pay
TARGET_H = 72.0                             # docs/competition/RAKIP_ANALIZI.md: pil hedefi ≥ 72 saat
HAPTIC_S_DAY = 300 * 0.22                   # ESIM.md: günde 300 darbe × 0,22 s

PROFILES = [
    # ad, sürüm, taban yük, günde okuma, dinleme (yük, saat/gün), LTE?
    ('Bekleme, derin uyku (tuşla uyanır, Wi-Fi kapalı)', 'A', 'uyku', 0, None, False),
    ('Bekleme, Wi-Fi bağlı, modem uykusu (bugünkü Arduino yazılımı)', 'A', 'wifi_modem_uykusu', 0, None, False),
    ('Bekleme, Wi-Fi bağlı, otomatik hafif uyku (ESP-IDF gerekir)', 'A', 'wifi_hafif_uyku', 0, None, False),
    ('Günde 30 okuma, arada derin uyku', 'A', 'uyku', 30, None, False),
    ('Günde 30 okuma, Wi-Fi hep bağlı, modem uykusu', 'A', 'wifi_modem_uykusu', 30, None, False),
    ('Günde 30 okuma, Wi-Fi hep bağlı, otomatik hafif uyku', 'A', 'wifi_hafif_uyku', 30, None, False),
    ('Günde 30 okuma + 2 saat eller serbest (bileklikte), otomatik hafif uyku', 'A', 'wifi_hafif_uyku', 30, ('dinleme_bileklikte', 2.0), False),
    ('Sürekli eller serbest (bileklikte)', 'A', 'uyku', 0, ('dinleme_bileklikte', 24.0), False),
    ('Sürekli eller serbest (ses sunucuya akar)', 'A', 'uyku', 0, ('dinleme_sunucuya_akis', 24.0), False),
    ('Günde 30 okuma, LTE ile', 'B', 'lte_bagli_bekleme', 30, None, True),
]

PEAK = {
    'esp_wifi_ma': (500.0, 'ESP32-S3 veri sayfası v2.2: besleme en az 500 mA verebilmeli (gönderme tepesi 340 mA)', DATASHEET),
    'hat_digerleri_ma': (5.0, '3,2 V hattındaki mikrofon, algılayıcı ve çekme dirençleri', GUESS),
    'kamera_ma': (98.0, 'camera-protected-power: OV3660 modülü 98 mA; LDO üzerinden VSYS hattından', REPO),
    'led_ma': (40.0, 'az ışık LED’i, kesme gerilimindeki pilde (3,66 − 2,78) V / 22 Ω; LED eğrisi Cree CLJ-DS44 (JB2016); dolu pilde ≈61 mA', DATASHEET),
    'titresim_ma': (90.0, 'LoadArbiter.h Haptic; DRV2605L VSYS hattından', REPO),
    'modem_ma': (500.0, 'nRF9151 ≈ 500 mA tepe, 3,7 V (battery-source-screen.json)', REPO),
    'taban_ma': (90.0, 'LoadArbiter.h Base', REPO),
    'hoparlor_w': (0.5, 'hardware/v10/research/compact-speaker/README.md azami güç; 3 dB kazançta yükselteç ≈0,41 W verebilir', REPO),
    'yukselteç_verimi': (0.80, 'D sınıfı verim', GUESS),
    'dusuk_vsys_v': (3.4, 'yükseltecin akımı bu gerilimde hesaplanır', GUESS),
    'dusurucu_sinir_ma': (750.0, 'TPS62840 çıkış akımı', REPO),
    'dusurucu_anahtar_ohm': (0.60, 'tps62840.txt: DLC kılıfı üst anahtar RDS(on) en çok, VIN 3,6 V', REPO),
    'bobin_ohm': (0.116, 'DFE201612E-2R2M DC direnci en çok (dağıtıcı kayıtları)', DATASHEET),
    'radyo_bobini_ohm': (0.035, 'L100: Coilcraft 0402DC-2N0, DC direnci en çok 35 mΩ (25 °C), Doc 1153-2, 11/09/23, https://www.coilcraft.com/pdfs/0402dc.pdf. '
                                'ESP32-S3 akımının hepsi üzerinden geçiyor sayıldı: radyo bacaklarının payı yayımlanmıyor', DATASHEET),
    'islemci_en_az_v': (3.0, 'ESP32-S3 veri sayfası v2.2: VDD en az 3,0 V', DATASHEET),
    'pil_bos_devre_v': (3.6, 'zayıf pil; CellGauge.h genel eğrisinde ≈%5 doluluk', GUESS),
    'hucre_ohm': ((0.10, 0.20, 0.60), 'hücre seçilmedi; üst değer soğuk hava için', GUESS),
    'koruma_ohm': (0.05, 'koruma devresi, hücre başına', GUESS),
    'yol_ohm': (0.05, 'güç yolu, kablo ve lehim', GUESS),
}
V_RAIL = 3.2                                # TPS62840DLC, R210 = 102 kΩ
RULES = {'hucre_ohm': 0.50, 'pil_v': 3.66}  # gerilim ölçütünün geçtiği koşullar (seçim ve yazılım gereği)
OLD_CUTOFF_V = 3.60                         # L100 direnci hesaba girince yetmeyen eski kesme gerilimi
TARGET_V = 3.05                             # koşullarla aranan değer: 3,0 V sınırına 50 mV pay (tasarım kuralı)


# ---------------------------------------------------------------- geometri
def scad_vars(text):
    """SCAD'deki sayısal atamalar (basit ad = sayı; ve [a, b, c])."""
    found = {}
    for name, value in re.findall(r'\b([A-Z][A-Z0-9_]*)\s*=\s*(-?\d+(?:\.\d+)?)\s*;', text):
        found.setdefault(name, float(value))
    for name, value in re.findall(r'\b([A-Z][A-Z0-9_]*)\s*=\s*\[([-\d., ]+)\]\s*;', text):
        found.setdefault(name, [float(v) for v in value.split(',')])
    return found


def geometry(text=None):
    text = text if text is not None else SCAD.read_text(encoding='utf-8')
    v = scad_vars(text)
    ics = re.search(r'module top_ics\(\) \{(.*?)\n\}', text, re.S).group(1)

    def corner(tag, height=r'PCB_Z1'):
        m = re.search(r'translate\(\[(-?[\d.]+), (-?[\d.]+), ' + height + r'\]\) cube\(\[([\d.]+), ([\d.]+), ([\d.]+)\]\);\s*// ' + tag, ics)
        return [float(x) for x in m.groups()]

    lra = re.search(r'translate\(\[(-?[\d.]+), (-?[\d.]+), PCB_Z1 \+ [\d.]+\]\) cylinder\(d = ([\d.]+), h = ([\d.]+)\)', ics)
    pogo_y = v['POGO_Y']
    return {
        'pcb': {'x': v['PCB_X'], 'y0': v['PCB_Y0'], 'y1': v['PCB_Y1'], 'z0': v['PCB_Z0'], 't': v['PCB_T']},
        'r_ref': v['R_REF'], 't_c': v['T_C'], 'r_o': v['R_O'], 'wall': v['WALL'], 'floor': v['FLOOR'],
        're': v['RE'], 'body_l': v['L'],
        'pogo': [[x, pogo_y] for x in v['POGO_XS']],
        'island': {'c': v['ISL_C'], 'd': v['ISL_D'], 'open': v['ISL_OPEN'], 'proud': v['ISL_PROUD']},
        'speaker': v['SPK_O'] + v['SPK_SZ'],
        'mk1': corner('MK1'), 'mk2': corner('MK2'), 'hall': corner('U7'), 'sip': corner('U2'),
        'lra': [float(x) for x in lra.groups()],
        'cell': v['CELL_SZ'] if 'CELL_SZ' in v else None,
    }


def ceiling_z(g, x, y):
    """Kart üstündeki iç tavanın en düşük yüksekliği (mm); uç yuvarlatması dahil."""
    r = g['r_o'] - g['wall']
    z = (g['t_c'] - g['r_o']) + math.sqrt(r * r - x * x)
    re_in = g['re'] - g['wall']
    d = min(y - g['wall'], g['body_l'] - g['wall'] - y)
    if d < re_in:
        z -= re_in - math.sqrt(max(re_in ** 2 - (re_in - d) ** 2, 0.0))
    return z


def floor_z(g, x, r_i):
    return -r_i + math.sqrt((r_i + g['floor']) ** 2 - x * x)


ISLAND_LOW = 0.85      # mm: körüğün kıvrım tepesi z ≈ 1,75 ile kart altı 2,6 arası (SCAD kesiti)
ISLAND_R = 6.4         # mm: körüğün dış bandının yarıçapı (SCAD)
SENSOR = (5.6, 3.3)    # MAX30101; basılıyken karta 0,25 mm kalır


def zones(g):
    """Alt yüzdeki yükseklik bölgeleri: (x0, y0, x1, y1, izin verilen parça yüksekliği)."""
    cx, cy = g['island']['c']
    out = [(cx - SENSOR[0] / 2 - 0.2, cy - SENSOR[1] / 2 - 0.2, cx + SENSOR[0] / 2 + 0.2, cy + SENSOR[1] / 2 + 0.2, 0.0)]
    n = 6                                 # daireyi örten yatay şeritler (dıştan: güvenli taraf)
    for i in range(n):
        a, b = -ISLAND_R + 2 * ISLAND_R * i / n, -ISLAND_R + 2 * ISLAND_R * (i + 1) / n
        near = 0.0 if a < 0 < b else min(abs(a), abs(b))
        half = math.sqrt(ISLAND_R ** 2 - near ** 2)
        out.append((cx - half, cy + a, cx + half, cy + b, round(ISLAND_LOW - CLEAR_Z, 3)))
    return out


def heights(g):
    """En kötü (en alçak) nokta: üstte kart kenarı ve uçlar, altta orta çizgi, 7 beden."""
    p = g['pcb']
    z1 = p['z0'] + p['t']
    xs = [-p['x'] + 0.1 * i for i in range(int(round(20 * p['x'])) + 1)]
    ys = [p['y0'] + 0.1 * i for i in range(int(round(10 * (p['y1'] - p['y0']))) + 1)]
    top = min(ceiling_z(g, x, y) - z1 for x in xs for y in ys)
    return {
        'ust_yuz_en_az_mm': round(top, 2),
        'ust_yuz_orta_mm': round(ceiling_z(g, 0.0, 13.5) - z1, 2),
        'alt_yuz_en_az_mm': {size: round(min(p['z0'] - floor_z(g, x, r) for x in xs), 2) for size, r in R_I.items()},
        'alt_yuz_kenar_mm': {size: round(p['z0'] - floor_z(g, p['x'], r), 2) for size, r in R_I.items()},
        'nabiz_adasi_korugu_mm': ISLAND_LOW,
        'nabiz_algilayicisi_ustu_mm': 0.25,
        'bosluk_kurali_mm': CLEAR_Z,
    }


def springs(g):
    """Üç şarj yayı kart ekseninde: değme noktası, gövde, avlu (gövde + pay) ve lehim pedleri; dikdörtgenler (x0, y0, x1, y1)."""
    out, half = [], SPRING['en'] / 2
    for i, ((px, py), way) in enumerate(zip(g['pogo'], SPRING_LONG)):
        x, y = math.copysign(SPRING_SIDE_X, px) if px else 0.0, py + SPRING_DY
        end = x - way * SPRING['degme']                 # değme noktasına yakın uç

        def box(a, b, m=0.0):
            lo, hi = sorted((end + way * a, end + way * b))
            return round(lo - m, 3), round(y - half - m, 3), round(hi + m, 3), round(y + half + m, 3)
        out.append({'bacak': str(i + 1), 'degme': (x, y), 'govde': box(0.0, SPRING['boy']), 'avlu': box(0.0, SPRING['boy'], SPRING['pay']),
                    'pedler': [box(*p) for p in SPRING['ped']]})
    return out


def fixed_at(g):
    """SCAD'de yeri belli parçaların avlu köşeleri (kart içine kırpılmadan)."""
    pad = 0.2
    x0, y0 = g['speaker'][:2]
    lx, ly, ld = g['lra'][:3]
    out = {'LS1': (x0 - pad, y0 - pad), 'M1': (lx - ld / 2 - pad, ly - ld / 2 - pad)}
    for key, ref in (('mk1', 'MK1'), ('mk2', 'MK2')):
        x, y, w, h = g[key][:4]
        out[ref] = (x + w / 2 - 3.16 / 2, y + h / 2 - 4.0 / 2)
    x, y, w, h = g['hall'][:4]
    out['U9'] = (g['pcb']['x'] - 3.49, y + h / 2 - 4.19 / 2)
    out['POGO'] = [s['avlu'][:2] for s in springs(g)]
    return out


def clip(rect, p):
    x0, y0, x1, y1 = rect
    return max(x0, -p['x']), max(y0, p['y0']), min(x1, p['x']), min(y1, p['y1'])


def fixed_rects(g, variant):
    """[(ref, yüz, dikdörtgen)]; mikrofon ve hoparlör avluları kart kenarını aşabilir, kart içi kısmı sayılır."""
    where, out = fixed_at(g), []
    for q in PARTS:
        if variant not in q['variants'] or q['at'] is None:
            continue
        spots = where['POGO'] if q['at'] == 'POGO' else [where[q['at']]]
        for i, (x, y) in enumerate(spots):
            ref = q['ref'] if len(spots) == 1 else f"{q['ref']}.{i + 1}"
            out.append((ref, q['face'], clip((x, y, x + q['w'], y + q['h']), g['pcb'])))
    return out


# ---------------------------------------------------------------- (a) alan, (b) yükseklik
def overlap(a, b):
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def area(g, variant):
    p = g['pcb']
    face = 2 * p['x'] * (p['y1'] - p['y0'])
    chosen = [q for q in PARTS if variant in q['variants']]
    total = sum(q['w'] * q['h'] * q['qty'] for q in chosen)
    low = round(ISLAND_LOW - CLEAR_Z, 3)
    tall = sum(q['w'] * q['h'] * q['qty'] for q in chosen if q['z'] > low)
    sensor = (SENSOR[0] + 0.4) * (SENSOR[1] + 0.4)
    island = math.pi * ISLAND_R ** 2
    usable, usable_tall = 2 * face - sensor, 2 * face - island
    reserve = (FPC_ZONE[2] - FPC_ZONE[0]) * (FPC_ZONE[3] - FPC_ZONE[1])
    fill, fill_tall = total / usable, tall / usable_tall
    worst = max(fill, fill_tall)
    verdict = 'FAIL' if worst > 1.0 else ('RİSK' if worst > FILL_LIMIT else 'PASS')
    extra = max(0.0, total / FILL_LIMIT - usable, tall / FILL_LIMIT - usable_tall)
    return {
        'kart_yuzu_mm2': round(face, 1), 'parca_sayisi': sum(q['qty'] for q in chosen),
        'avlu_toplami_mm2': round(total, 1), 'kullanilabilir_mm2': round(usable, 1),
        'doluluk': round(fill, 3),
        'kamera_fpc_payi_mm2': round(reserve, 1), 'doluluk_fpc_payi_dusulunce': round(total / (usable - reserve), 3),
        'yuksek_parca_avlusu_mm2': round(tall, 1), 'yuksek_parca_alani_mm2': round(usable_tall, 1),
        'yuksek_parca_dolulugu': round(fill_tall, 3), 'sinir': FILL_LIMIT,
        'sinira_inmek_icin_kart_uzamasi_mm': round(extra / (4 * p['x']), 1),
        'sonuc': verdict,
    }


def height_stack(g, variant):
    """Her parça, izin verildiği yüzlerden en az birine yükseklikçe sığıyor mu?"""
    h = heights(g)
    top = h['ust_yuz_en_az_mm'] - CLEAR_Z
    bottom = min(h['alt_yuz_en_az_mm'].values()) - CLEAR_Z
    rows = []
    for q in PARTS:
        if variant not in q['variants'] or q['at'] == 'POGO':      # yay teması boşluğu bilerek doldurur
            continue
        faces = [f for f, room in (('üst', top), ('alt', bottom)) if q['z'] <= room and (q['face'] in (None, 'F' if f == 'üst' else 'B'))]
        rows.append({'ref': q['ref'], 'yukseklik_mm': q['z'], 'sigdigi_yuz': faces})
    bad = [r['ref'] for r in rows if not r['sigdigi_yuz']]
    stack = {}
    if variant == 'B':                     # SCAD yığını: titreşim motoru SiP kalkanının üstünde
        stack = {'sip_ve_titresim_motoru_mm': round(1.04 + g['lra'][3], 2), 'yer_mm': round(top, 2)}
        if stack['sip_ve_titresim_motoru_mm'] > stack['yer_mm']:
            bad.append('U12+M1')
    return {'ust_yuz_siniri_mm': round(top, 2), 'alt_yuz_siniri_mm': round(bottom, 2),
            'yalniz_uste_sigan': [r['ref'] for r in rows if r['sigdigi_yuz'] == ['üst']],
            'sigmayan': bad, **stack, 'sonuc': 'FAIL' if bad else 'PASS'}


def scad_layout(g):
    """SCAD'deki çizimin kendisi: komşu avlular çakışıyor mu, kart kenarı aşılıyor mu?"""
    p = g['pcb']
    out = []
    sx, sy, sw, sh = g['sip'][:4]
    # SCAD'de SiP 11,1 × 12,1 (dik) durur: avlu da dik alınır.
    sip = (sx + sw / 2 - 11.74 / 2, sy + sh / 2 - 12.74 / 2, sx + sw / 2 + 11.74 / 2, sy + sh / 2 + 12.74 / 2)
    for ref, face, rect in fixed_rects(g, 'B'):
        if face == 'F' and overlap(sip, rect) > 0:
            out.append(f'nRF9151 avlusu {ref} avlusuna {overlap(sip, rect):.1f} mm² giriyor')
    x, _, w, _ = g['hall'][:4]
    if x + w > p['x']:
        strip = p['x'] - (sx + sw)
        out.append(f"TMAG5273 gövdesi kart kenarını {x + w - p['x']:.2f} mm aşıyor; nRF9151 ile kenar arası {strip:.2f} mm, parça {w:.2f} mm: "
                   + ('kaydırarak düzelir' if strip >= w else 'kaydırınca nRF9151 gövdesine girer, ancak nRF9151 çizimden çıkınca düzelir'))
    if overlap((sx, sy, sx + sw, sy + sh), FPC_ZONE) > 0:
        out.append('nRF9151 kart kenarına kadar uzanıyor: kamera FPC’sinin geri kıvrımına yer bırakmıyor (hesap: kamera-fpc.json)')
    if g['mk1'][0] <= -p['x'] or g['mk2'][0] + g['mk2'][2] >= p['x']:
        out.append('iki mikrofonun gövdesi kart kenarına sıfır')
    left = g['mk1'][0] + g['mk1'][2]
    gap = g['hall'][0] - left
    if gap < 14.59:
        out.append(f'kamera konnektörü (14,59 mm) üst yüzün uzak kenarında mikrofon ile Hall arasına ({gap:.1f} mm) sığmıyor; alt yüze konmalı')
    return out


# ---------------------------------------------------------------- yerleşim (sığma kanıtı)
def movable(variant):
    out = []
    for q in PARTS:
        if variant in q['variants'] and q['at'] is None:
            for i in range(q['qty']):
                out.append((q['ref'] if q['qty'] == 1 else f"{q['ref']}#{i + 1}", q))
    return out


def solve_placement(g, variant='A', seconds=240.0, workers=4):
    from ortools.sat.python import cp_model
    p, u = g['pcb'], 10                                     # 0,1 mm ızgara
    width, height = int(2 * p['x'] * u), int(round((p['y1'] - p['y0']) * u))
    m = cp_model.CpModel()
    boxes = {'F': ([], []), 'B': ([], [])}

    def fixed(face, rect):
        x0, y0, x1, y1 = rect
        a, b = math.floor((x0 + p['x']) * u + 1e-6), math.floor((y0 - p['y0']) * u + 1e-6)
        c, d = math.ceil((x1 + p['x']) * u - 1e-6), math.ceil((y1 - p['y0']) * u - 1e-6)
        boxes[face][0].append(m.new_fixed_size_interval_var(a, c - a, ''))
        boxes[face][1].append(m.new_fixed_size_interval_var(b, d - b, ''))

    for _, face, rect in fixed_rects(g, variant):
        fixed(face, rect)
    fixed('F', FPC_ZONE)
    zone_list = zones(g)
    fixed('B', zone_list[0][:4])
    tall = island_strips(m, zone_list, p, u)               # körük: yalnız alçak parçalar girebilir
    h = height_stack(g, variant)
    var = {}
    for ref, q in movable(variant):
        w, l = math.ceil(q['w'] * u - 1e-6), math.ceil(q['h'] * u - 1e-6)
        options = []
        for face in 'FB':
            room = h['ust_yuz_siniri_mm'] if face == 'F' else h['alt_yuz_siniri_mm']
            if q['face'] not in (None, face) or q['z'] > room:
                continue
            for rot in (0, 1):
                a, b = (w, l) if not rot else (l, w)
                if a > width or b > height or ref == 'J4' and (face, bool(rot)) != (J4_SPOT['yuz'], J4_SPOT['dondu']):
                    continue
                on = m.new_bool_var('')
                x, y = m.new_int_var(0, width - a, ''), m.new_int_var(0, height - b, '')
                if ref == 'J4':
                    m.add(x == round((J4_SPOT['x'] + p['x']) * u))
                    m.add(y == round((J4_SPOT['y'] - p['y0']) * u))
                ix = m.new_optional_fixed_size_interval_var(x, a, on, '')
                iy = m.new_optional_fixed_size_interval_var(y, b, on, '')
                boxes[face][0].append(ix)
                boxes[face][1].append(iy)
                if face == 'B' and q['z'] > ISLAND_LOW - CLEAR_Z:
                    tall[0].append(ix)
                    tall[1].append(iy)
                options.append((on, face, rot, x, y))
        if not options:
            return None
        m.add_exactly_one(o[0] for o in options)
        var[ref] = options
    for face in 'FB':
        m.add_no_overlap_2d(*boxes[face])
    m.add_no_overlap_2d(*tall)
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = seconds
    s.parameters.num_workers = workers
    s.parameters.random_seed = 84
    status = s.solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {'durum': s.status_name(status)}
    placed = []
    for ref, options in var.items():
        for on, face, rot, x, y in options:
            if s.value(on):
                placed.append({'ref': ref, 'yuz': face, 'dondu': bool(rot),
                               'x': round(s.value(x) / u - p['x'], 2), 'y': round(s.value(y) / u + p['y0'], 2),
                               **({'agiz': J4_SPOT['agiz']} if ref == 'J4' else {})})
    return {'durum': 'YERLEŞTİ', 'parcalar': placed}


def island_strips(m, zone_list, p, u):
    """Körük şeritleri tam sayı ızgarada, birbirine girmeden (NoOverlap2D sabit kutuların çakışmasını kabul etmez)."""
    edges = [math.floor((zone_list[1][1] - p['y0']) * u)]
    edges += [math.ceil((z[3] - p['y0']) * u) for z in zone_list[1:]]
    xs, ys = [], []
    for i, z in enumerate(zone_list[1:]):
        x0, _, x1, _ = clip(z[:4], p)
        a, c = math.floor((x0 + p['x']) * u), math.ceil((x1 + p['x']) * u)
        xs.append(m.new_fixed_size_interval_var(a, c - a, ''))
        ys.append(m.new_fixed_size_interval_var(edges[i], edges[i + 1] - edges[i], ''))
    return xs, ys


def verify_placement(g, data, variant='A'):
    """Kayıtlı yerleşimi çözücüden bağımsız denetler; hata listesi döndürür (boşsa geçerli)."""
    p, errors = g['pcb'], []
    want = dict(movable(variant))
    rows = {r['ref']: r for r in data.get('parcalar', [])}
    if set(want) != set(rows):
        return [f'parça listesi farklı: {sorted(set(want) ^ set(rows))}']
    h = height_stack(g, variant)
    rects = [(ref, face, rect) for ref, face, rect in fixed_rects(g, variant)] + [('kamera FPC payı', 'F', FPC_ZONE)]
    if any(rows['J4'].get(k) != v for k, v in J4_SPOT.items()):
        errors.append('J4 kamera FPC çizimindeki yerinde değil')
    zone_list = zones(g)
    for ref, r in rows.items():
        q = want[ref]
        w, l = (q['h'], q['w']) if r['dondu'] else (q['w'], q['h'])
        rect = (r['x'], r['y'], r['x'] + w, r['y'] + l)
        if rect[0] < -p['x'] - 1e-6 or rect[2] > p['x'] + 1e-6 or rect[1] < p['y0'] - 1e-6 or rect[3] > p['y1'] + 1e-6:
            errors.append(f'{ref} kart dışında')
        room = h['ust_yuz_siniri_mm'] if r['yuz'] == 'F' else h['alt_yuz_siniri_mm']
        if q['z'] > room:
            errors.append(f'{ref} yükseklikçe sığmıyor')
        if q['face'] not in (None, r['yuz']):
            errors.append(f'{ref} yanlış yüzde')
        if r['yuz'] == 'B':
            for z in zone_list:
                if q['z'] > z[4] and overlap(rect, z[:4]) > 1e-6:
                    errors.append(f'{ref} nabız adası bölgesinde yüksek kalıyor')
                    break
        rects.append((ref, r['yuz'], rect))
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            if a[1] == b[1] and overlap(a[2], b[2]) > 1e-6:
                errors.append(f'{a[0]} ile {b[0]} çakışıyor')
    return errors


# ---------------------------------------------------------------- (c) kütle
def mass(variant):
    """Yonga ve pasiflerin hacim × yoğunluk tahmini, v84 kütle tablosundaki 1,50 g satırıyla karşılaştırılır."""
    table = json.loads(CHECK.read_text(encoding='utf-8'))['mass_and_cog_estimate']
    row = next(i['g'] for i in table['items'] if i['item'].startswith('Yongalar'))
    grams = sum(q['body'][0] * q['body'][1] * min(q['z'], 1.6) * q['qty'] * q['rho'] / 1000
                for q in PARTS if variant in q['variants'] and q['ref'] not in MASS_ELSEWHERE)
    body = table['body_mass_g'] - row + grams
    return {'yonga_ve_pasif_g': round(grams, 2), 'v84_tablosundaki_pay_g': row, 'govde_tahmini_M_g': round(body, 1),
            'v84_govde_M_g': table['body_mass_g'], 'durum': 'yoğunluklar teyit edilmedi; tartım yok',
            'sonuc': 'PASS' if grams <= row else 'FAIL'}


# ---------------------------------------------------------------- (d) güç
def day_mah(profile, k):
    """Günlük tüketim, mAh. k: 0 düşük, 1 beklenen, 2 yüksek."""
    _, _, base, reads, listen, lte = profile
    ma = lambda name: LOADS_MA[name][0][k]
    sleep = ma('derin_uyku_islemci') + ma('derin_uyku_digerleri')
    hours = 24.0 - (listen[1] if listen else 0.0)
    total = (sleep if base == 'uyku' else ma(base) + sleep) * hours
    if listen:
        total += ma(listen[0]) * listen[1]
    steps = ['goruntu_ve_gonderme', 'cevap_bekleme', 'konusma']
    if lte:
        steps[0] = 'lte_gonderme'
        total += reads * ma('goruntu_ve_gonderme') * 1.0 / 3600         # çekim 1 s, gönderme LTE satırında
    total += reads * sum(ma(s) * READ_S[s][0][k] for s in steps) / 3600
    if reads:
        total += ma('titresim') * HAPTIC_S_DAY / 3600
    return total


def power():
    rows = []
    for profile in PROFILES:
        mah = [day_mah(profile, k) for k in range(3)]
        hours = {size: [round(2 * cell * USABLE / m * 24, 1) for m in mah] for size, cell in CELL_MAH.items()}
        low, mid, high = hours['3XS-L']
        verdict = 'PASS' if high >= TARGET_H else ('FAIL' if low < TARGET_H else 'AÇIK')
        rows.append({'profil': profile[0], 'surum': profile[1],
                     'gunluk_mah_dusuk_beklenen_yuksek': [round(m, 1) for m in mah],
                     'sure_saat_iyi_beklenen_kotu': hours, 'hedef_saat': TARGET_H,
                     'beklenen_degerle': 'PASS' if mid >= TARGET_H else 'FAIL', 'sonuc': verdict})
    return {'pil': '2 × 120 mAh (XL 2 × 100 mAh); hücre seçilmedi, kapasite teyit edilmedi',
            'kullanilabilir_pay': USABLE, 'profiller': rows,
            'akimlar_ma': {k: {'dusuk_beklenen_yuksek': list(v[0]), 'kaynak': v[1], 'durum': v[2]} for k, v in LOADS_MA.items()},
            'okuma_sureleri_s': {k: {'dusuk_beklenen_yuksek': list(v[0]), 'kaynak': v[1]} for k, v in READ_S.items()}}


# ---------------------------------------------------------------- (e) tepe akım
ALL_AT_ONCE = 'A: hepsi birden (yazılım yasaklar)'


def peak_events():
    """{olay: (3,2 V hattındaki akım, doğrudan VSYS akımı)}, mA."""
    val = {k: v[0] for k, v in PEAK.items()}
    rail = val['esp_wifi_ma'] + val['hat_digerleri_ma']
    camera = val['kamera_ma'] + val['led_ma']
    speaker = val['hoparlor_w'] / val['yukselteç_verimi'] / val['dusuk_vsys_v'] * 1000
    return {
        'A: çekim + Wi-Fi gönderme': (rail, camera),
        'A: Wi-Fi + hoparlör azami': (rail, speaker),
        'A: Wi-Fi + titreşim': (rail, val['titresim_ma']),
        ALL_AT_ONCE: (rail, camera + speaker + val['titresim_ma']),
        'B: LTE gönderme + taban': (0.0, val['modem_ma'] + val['taban_ma']),
        'B: LTE gönderme + hoparlör azami (yasaklanmalı)': (0.0, val['modem_ma'] + val['taban_ma'] + speaker),
    }


def radio_drop():
    """L100 düşürücüden sonradır; düşümü hat ayardayken de radyo bacaklarına (2, 3) yansır. V."""
    return PEAK['esp_wifi_ma'][0] * PEAK['radyo_bobini_ohm'][0] / 1000


def drop(event, cell_ohm):
    """Boştaki pilden radyo bacaklarına gerilim düşümü, V. Pil zayıfken düşürücü %100 kiptedir: giriş akımı = çıkış akımı."""
    val = {k: v[0] for k, v in PEAK.items()}
    rail, direct = peak_events()[event]
    source = (cell_ohm + val['koruma_ohm']) / 2 + val['yol_ohm']
    return ((rail + direct) * source + rail * (val['dusurucu_anahtar_ohm'] + val['bobin_ohm'])) / 1000 + radio_drop()


def pin_voltage(event, cell_ohm, open_circuit_v):
    return min(V_RAIL - radio_drop(), open_circuit_v - drop(event, cell_ohm))


def charge_percent(volts):
    """firmware/poc/CellGauge.h genel 1S LiPo eğrisi (kalibre edilmedi)."""
    curve = [(int(mv) / 1000, int(pct)) for mv, pct in re.findall(r'\{(\d{4}), (\d+)\}', (ROOT / 'firmware' / 'poc' / 'CellGauge.h').read_text(encoding='utf-8'))]
    for (hi, top), (lo, low) in zip(curve, curve[1:]):
        if lo <= volts <= hi:
            return low + (top - low) * (volts - lo) / (hi - lo)
    raise ValueError(volts)


def single_changes(allowed):
    """Eski koşullardan (0,50 Ω, 3,60 V) yalnız biri değişirse TARGET_V için ne gerekir?"""
    val = {k: v[0] for k, v in PEAK.items()}
    comma = lambda x, n: f'{x:.{n}f}'.replace('.', ',')
    worst = min(allowed, key=lambda n: pin_voltage(n, RULES['hucre_ohm'], OLD_CUTOFF_V))
    gap = TARGET_V - pin_voltage(worst, RULES['hucre_ohm'], OLD_CUTOFF_V)
    rail, direct = peak_events()[worst]
    cutoff = math.ceil(round((OLD_CUTOFF_V + gap) * 100, 6)) / 100
    cell = math.floor(round((RULES['hucre_ohm'] - gap * 2000 / (rail + direct)) * 100, 6)) / 100
    coil = val['bobin_ohm'] - gap * 1000 / rail
    alone = pin_voltage(worst, RULES['hucre_ohm'], OLD_CUTOFF_V) + direct * ((RULES['hucre_ohm'] + val['koruma_ohm']) / 2 + val['yol_ohm']) / 1000
    rows = [
        ('Pil kesme gerilimi', f'{comma(cutoff, 2)} V', True,
         f'yalnız yazılım; kesme anındaki doluluk ≈%{charge_percent(OLD_CUTOFF_V):.0f} yerine ≈%{charge_percent(cutoff):.0f} (kalibre edilmemiş eğri), '
         'pil hesabında zaten kullanılmayan %20 payın içinde'),
        ('Hücre iç direnci (soğukta)', f'≤ {comma(cell, 2)} Ω', True, 'hücre seçimini daraltır; soğuk değeri ölçülmeden bilinmez'),
        ('Wi-Fi gönderirken kamera, LED, hoparlör ve titreşim kapalı', f'{comma(alone, 3)} V verir', alone >= TARGET_V,
         'cevap sunucudan akarken çalınamaz; okuma yavaşlar'),
        ('Hat gerilimi', 'etkisiz', False, 'zayıf pilde düşürücü %100 kipte; hattı pil belirler. 3,2 V üstü ayrıca kamera girişini bozar'),
        ('Düşürücü bobini L2', f'≤ {comma(coil, 3)} Ω', coil >= 0.03, 'bugünkü parça 0,116 Ω; bu kadar düşük dirençli 2,2 µH parça aranmadı, beklenmiyor'),
    ]
    return cutoff, [{'degisiklik': a, 'gereken': b, 'yeter': c, 'bedel': d} for a, b, c, d in rows]


def peak():
    val = {k: v[0] for k, v in PEAK.items()}
    capacity, need, start = 2 * CELL_MAH['3XS-L'], val['islemci_en_az_v'], val['pil_bos_devre_v']
    rows = {}
    for name, (rail, direct) in peak_events().items():
        ma = round(rail + direct)
        rows[name] = {'pil_akimi_ma': ma, 'c_orani': round(ma / capacity, 2)}
        if name.startswith('A'):
            volts = [pin_voltage(name, r, start) for r in val['hucre_ohm']]
            rows[name].update(islemci_bacagi_v=[round(v, 3) for v in volts], gereken_pil_v=[round(need + drop(name, r), 3) for r in val['hucre_ohm']],
                              sonuc=['PASS' if v >= need else 'FAIL' for v in volts])
    allowed = [n for n in rows if n.startswith('A') and n != ALL_AT_ONCE]
    worst_ma = max(rows[n]['pil_akimi_ma'] for n in allowed)
    plain = all(s == 'PASS' for n in rows if n.startswith('A') for s in rows[n]['sonuc'])
    ruled = min(pin_voltage(n, RULES['hucre_ohm'], RULES['pil_v']) for n in allowed)
    old = min(pin_voltage(n, RULES['hucre_ohm'], OLD_CUTOFF_V) for n in allowed)
    _, options = single_changes(allowed)
    rail = max(r for r, _ in peak_events().values())
    comma = lambda x, n: f'{x:.{n}f}'.replace('.', ',')
    return {
        'olaylar': rows, 'hucre_ohm_sirasi': list(val['hucre_ohm']), 'pil_bos_devre_v': start,
        'dusurucu_yuku_ma': rail, 'dusurucu_siniri_ma': val['dusurucu_sinir_ma'],
        'dusurucu': 'PASS' if rail <= val['dusurucu_sinir_ma'] else 'FAIL',
        'islemci_gerilimi': {
            'olcut_v': need, 'hedef_v': TARGET_V, 'kosulsuz': 'PASS' if plain else 'FAIL',
            'eski_kesmeyle': {'pil_v': OLD_CUTOFF_V, 'en_dusuk_v': round(old, 3), 'sonuc': 'PASS' if old >= need else 'FAIL'},
            'tek_degisiklik': options, 'kosullarla': 'PASS' if ruled >= TARGET_V else 'FAIL',
            'kosullarla_en_dusuk_v': round(ruled, 3),
            'kosullar': [
                'Yazılım: kamera (LED dahil), hoparlör ve titreşimden yalnız biri Wi-Fi gönderimiyle aynı anda çalışır.',
                f"Hücre: iç direnç soğukta da en çok {comma(RULES['hucre_ohm'], 2)} Ω (hücre başına, 2 hücre paralel).",
                f"Yazılım: boştaki pil {comma(RULES['pil_v'], 2)} V altındaysa okuma ve Wi-Fi başlatılmaz; yalnız Wi-Fi kapalıyken konuşma sürer (SOS ayrı).",
            ],
            'dahil_degil': 'Kondansatörlerin (C113, C210) kısa darbeleri yumuşatması, kart izlerinin direnci, düşürücü anahtarının 3,6 V altında artan direnci '
                           '(0,60 Ω 3,6 V içindir; ikisi için bkz. yerlesim-denemesi/) ve pil ölçümünün hatası'},
        'hucre_sinifi': {'1C sınıfı (depodaki benzer ince hücreler)': 'PASS' if worst_ma <= capacity else 'FAIL',
                         '3C sınıfı (aranacak)': 'PASS' if worst_ma <= 3 * capacity else 'FAIL'},
        'gereken_en_az_c': round(worst_ma / capacity, 1),
        'sonuc': 'PASS' if plain else 'FAIL',
        'neden': 'zayıf ya da soğuk pilde işlemci bacağı 3,0 V altına iniyor; koşullar sağlanırsa geçer. Hücre seçilip iç direnci ölçülmeli',
        'degerler': {k: {'deger': list(v[0]) if isinstance(v[0], tuple) else v[0], 'kaynak': v[1], 'durum': v[2]} for k, v in PEAK.items()},
    }


# ---------------------------------------------------------------- toplam
def compute():
    g = geometry()
    data = {
        'durum': 'HESAP; kart üretilmedi, hiçbir değer ölçülmedi',
        'geometri_kaynagi': str(SCAD.relative_to(ROOT)),
        'olcu_kaynaklari': SRC,
        'yukseklik': heights(g), 'cizimdeki_sorunlar': scad_layout(g), 'surumler': {},
    }
    for variant in VARIANTS:
        data['surumler'][variant] = {'alan': area(g, variant), 'yukseklik': height_stack(g, variant), 'kutle': mass(variant)}
    if PLACEMENT.exists():
        errors = verify_placement(g, json.loads(PLACEMENT.read_text(encoding='utf-8')))
        data['surumler']['A']['yerlesim_kaniti'] = {'dosya': PLACEMENT.name, 'hatalar': errors, 'sonuc': 'FAIL' if errors else 'PASS'}
    else:
        data['surumler']['A']['yerlesim_kaniti'] = {'dosya': None, 'hatalar': [], 'sonuc': 'AÇIK'}
    data['guc'], data['tepe_akim'] = power(), peak()
    for variant in VARIANTS:
        v = data['surumler'][variant]
        marks = [v[k]['sonuc'] for k in ('alan', 'yukseklik', 'kutle', 'yerlesim_kaniti') if k in v]
        v['mekanik_sonuc'] = 'FAIL' if 'FAIL' in marks else ('RİSK' if 'RİSK' in marks else ('AÇIK' if 'AÇIK' in marks else 'PASS'))
    data['parcalar'] = [{k: q[k] for k in ('ref', 'name', 'qty', 'w', 'h', 'z', 'src', 'variants')} for q in PARTS]
    return json.loads(json.dumps(data, ensure_ascii=False))


def report(data):
    for variant, v in data['surumler'].items():
        a = v['alan']
        print(f"Rev {variant:4} {v['mekanik_sonuc']:5} alan %{100 * a['doluluk']:.0f} (yüksek parçalar %{100 * a['yuksek_parca_dolulugu']:.0f}, "
              f"sınır %{100 * a['sinir']:.0f}) {a['sonuc']}; yükseklik {v['yukseklik']['sonuc']}; kütle {v['kutle']['govde_tahmini_M_g']} g {v['kutle']['sonuc']}"
              + (f"; yerleşim kanıtı {v['yerlesim_kaniti']['sonuc']}" if 'yerlesim_kaniti' in v else ''))
        if a['sinira_inmek_icin_kart_uzamasi_mm']:
            print(f"          sınıra inmek için kart {a['sinira_inmek_icin_kart_uzamasi_mm']} mm uzamalı")
    for line in data['cizimdeki_sorunlar']:
        print('ÇİZİM    ', line)
    for r in data['guc']['profiller']:
        h = r['sure_saat_iyi_beklenen_kotu']['3XS-L']
        print(f"GÜÇ {r['sonuc']:5} {r['surum']} {r['profil']}: beklenen {h[1]:g} saat (kötü {h[2]:g}, iyi {h[0]:g}); hedef {r['hedef_saat']:g}")
    t = data['tepe_akim']
    print(f"TEPE {t['sonuc']} en az {t['gereken_en_az_c']}C hücre gerekir; düşürücü {t['dusurucu_yuku_ma']:g}/{t['dusurucu_siniri_ma']:g} mA {t['dusurucu']}; "
          f"işlemci gerilimi koşulsuz {t['islemci_gerilimi']['kosulsuz']}, 3,60 V kesmeyle {t['islemci_gerilimi']['eski_kesmeyle']['sonuc']}, "
          f"{RULES['pil_v']:.2f}".replace('.', ',') + f" V kesmeyle {t['islemci_gerilimi']['kosullarla']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description='v84 elektronik bütçesi')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--place', action='store_true')
    args = ap.parse_args(argv)
    if args.place:
        found = solve_placement(geometry())
        if not found or 'parcalar' not in found:
            print('Yerleşim bulunamadı:', found and found['durum'])
            return 1
        PLACEMENT.write_text(json.dumps(found, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    data = compute()
    report(data)
    if args.check:
        same = RESULT.exists() and json.loads(RESULT.read_text(encoding='utf-8')) == data
        print('Kayıtlı JSON hesapla aynı.' if same else 'HATA: kayıtlı JSON hesapla aynı değil.')
        return 0 if same else 1
    RESULT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
