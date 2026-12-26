#!/usr/bin/env python3
"""IP (IEC 60529) dayanıklılık hesabı: v84 bileklik gövdesi ve v85 PoC kasası.

Bir IP sınıfı yalnız deneyle kazanılır. Bu betik deneyden önce yapılabilecek hesabı yapar:

1. Geometri (OpenSCAD + trimesh): kasadaki her açıklık iç boşluğa ulaşıyor mu, bütün açıklıklar
   tıkanınca iç boşluk kapalı bir hacim mi (envanter eksiksiz mi), her açıklık yalnız çizimdeki
   kendi kapatıcısıyla (conta, zar, bant, pencere) kapanıyor mu ve bütün kapatıcılar birlikte iç
   boşluğu kapatıyor mu. Conta yüzeylerinin değdiği ışın izlemeyle de ölçülür.
2. Birinci hane: IEC 60529 katı cisim sondaları (50 / 12,5 / 2,5 / 1,0 mm) açıklıklardan
   iç boşluğa geçebiliyor mu.
3. İkinci hane: her kapatıcı parçanın belgeli dayanımı ile su yükleri (IPX7 1 m, bilekten
   soğuk suya giriş, yüzme, 2 m, IPX5/IPX6 lüle çıkışı, uçak kabini) arasındaki pay.

Sonuç iki ayrı satırdır: "çizildiği hâliyle" (bugünkü CAD) ve "gerekli contalar eklenince"
(belgeli parça dayanımlarının üst sınırı). İkisi de deney yerine geçmez. v84'ün contaları ve
zarları 15 Aralık 2026'da çizildi; o günden beri iki satır aynı üst sınırı verir, bant kuralı
dışında kalan parçalar ayrıca listelenir.

Kullanım:
  OPENSCAD=<openscad> .tools/placement-python/bin/python scripts/mechanical/ip_estimate.py
      ölçer, hesaplar, mechanical/v84-hissedilmez/ip-estimate.json ve
      mechanical/v85-poc-ses/ip-estimate.json yazar (23 çizim; ≈15 dk, 16 çekirdekte).
  .tools/placement-python/bin/python scripts/mechanical/ip_estimate.py --check
      OpenSCAD'siz: kayıtlı ölçülerden yeniden hesaplar, kayıtlı sonuçla aynı mı bakar.
"""
import sys as _rehber_sys
from pathlib import Path as _RehberPath

_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [
    str(_rehber_scripts / _n)
    for _n in ('common', 'hardware', 'mechanical', 'firmware', 'release', 'tests', 'android')
]
from script_paths import script_path as _script_path  # noqa: E402,F401

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
V84 = ROOT / 'mechanical' / 'v84-hissedilmez'
V85 = ROOT / 'mechanical' / 'v85-poc-ses'
V84_SCAD = V84 / 'hissedilmez84.scad'
V85_SCAD = V85 / 'poc85.scad'
V84_OUT = V84 / 'ip-estimate.json'
V85_OUT = V85 / 'ip-estimate.json'

# ---------------------------------------------------------------- fizik
RHO = 998.2          # kg/m³, tatlı su 20 °C
G = 9.80665          # m/s²
P0 = 101.325         # kPa, deniz seviyesi
GAMMA = 0.0728       # N/m, su–hava yüzey gerilimi 20 °C
T_SKIN = 33.0        # °C, bilekte cihaz (cilt sıcaklığına yakın)


def hydrostatic_kpa(depth_m):
    return RHO * G * depth_m / 1000.0


def depth_m(kpa):
    return kpa * 1000.0 / (RHO * G)


def thermal_kpa(t_from_c, t_to_c):
    """Kapalı hava t_from'dan t_to'ya geçince iç basınç değişimi (kPa). Soğuma: pozitif = içe doğru yük."""
    return P0 * (1.0 - (t_to_c + 273.15) / (t_from_c + 273.15))


def dynamic_kpa(speed_mps):
    return 0.5 * RHO * speed_mps * speed_mps / 1000.0


def nozzle(l_per_min, d_mm):
    """Lüle çıkış hızı (m/s) ve durma basıncı (kPa): jetin cihaza değdiği yerdeki üst sınır."""
    v = (l_per_min / 60000.0) / (math.pi * (d_mm / 2000.0) ** 2)
    return v, dynamic_kpa(v)


def isa_kpa(alt_m):
    return P0 * (1.0 - 2.25577e-5 * alt_m) ** 5.25588


def capillary_hold_kpa(gap_mm, contact_angle_deg):
    """Contasız düz yarığın tutabildiği su basıncı (Laplace, 2γ|cosθ|/w). θ ≤ 90°: tutmaz (0)."""
    c = math.cos(math.radians(contact_angle_deg))
    return max(0.0, -2.0 * GAMMA * c / (gap_mm / 1000.0)) / 1000.0


def load_cases():
    """Su yükleri. inward_kpa > 0: su içeri iter. outward_kpa > 0: içteki hava kapakları dışarı iter."""
    swim_v = 2.5
    ipx5_v, ipx5_q = nozzle(12.5, 6.3)
    ipx6_v, ipx6_q = nozzle(100.0, 12.5)
    cabin_m = 2438.0
    cases = [
        {'id': 'ipx7', 'ad': 'IPX7 deneyi: en alt nokta 1 m, 30 dk',
         'inward_kpa': hydrostatic_kpa(1.0), 'sure_dk': 30, 'iec': 'X7',
         'not': 'IEC 60529: su sıcaklığı cihazınkinden en çok 5 K farklı; ısıl vakum denemeye girmez.'},
        {'id': 'ipx7_soguk', 'ad': f'Bilekten ({T_SKIN:.0f} °C) 15 °C suya, 1 m',
         'inward_kpa': hydrostatic_kpa(1.0) + thermal_kpa(T_SKIN, 15.0), 'sure_dk': 30, 'iec': None,
         'not': 'İçteki hava soğuyunca vakum oluşur; su altında zar hava geçirmez, basınç dengelenmez.'},
        {'id': 'yuzme', 'ad': 'Havuzda yüzme: 0,5 m + kol hızı 2,5 m/s + 33→26 °C',
         'inward_kpa': hydrostatic_kpa(0.5) + dynamic_kpa(swim_v) + thermal_kpa(T_SKIN, 26.0), 'sure_dk': 60,
         'iec': None, 'not': 'Kol hızı ve su sıcaklığı varsayım; yük her kulaçta tekrarlanır (yorulma hesaba girmedi).'},
        {'id': 'ipx8_2m', 'ad': '2 m, 1 sa (Gore\'un IP68 deneme koşulu)',
         'inward_kpa': hydrostatic_kpa(2.0), 'sure_dk': 60, 'iec': 'X8',
         'not': 'IPX8 derinliği üretici ile kullanıcı arasında anlaşılır; burada Gore\'un yayımladığı koşul alındı.'},
        {'id': 'ipx5', 'ad': 'IPX5 lüle çıkışı (12,5 L/dk, Ø6,3 mm)', 'inward_kpa': ipx5_q, 'sure_dk': 3,
         'iec': 'X5', 'not': f'Çıkış hızı {ipx5_v:.2f} m/s; denemede lüle 2,5–3 m uzakta, yük bundan küçük ama kısa ve yerel.'},
        {'id': 'ipx6', 'ad': 'IPX6 lüle çıkışı (100 L/dk, Ø12,5 mm)', 'inward_kpa': ipx6_q, 'sure_dk': 3,
         'iec': 'X6', 'not': f'Çıkış hızı {ipx6_v:.2f} m/s; aynı uyarı.'},
        {'id': 'ucak', 'ad': 'Uçak kabini 2438 m (8000 ft), basınç deliği çalışmıyorsa',
         'outward_kpa': P0 - isa_kpa(cabin_m), 'sure_dk': 600, 'iec': None,
         'not': 'Deniz seviyesinde kapanmış hava; ISA atmosferi.'},
        {'id': 'sicak_dus', 'ad': 'Sıcak duş: 20 → 40 °C, basınç deliği çalışmıyorsa',
         'outward_kpa': -thermal_kpa(20.0, 40.0), 'sure_dk': 15, 'iec': None, 'not': ''},
    ]
    for c in cases:
        for k in ('inward_kpa', 'outward_kpa'):
            if k in c:
                c[k] = round(c[k], 3)
                c['esdeger_derinlik_m'] = round(depth_m(c[k]), 3)
    return cases


# ---------------------------------------------------------------- varsayımlar ve kaynaklar
ASSUMPTIONS = {
    'psa_land_rule_mm': {
        'deger': 0.8,
        'kaynak': 'Proje kuralı: docs/incidents/2026-11-28-normal-kasa-incelemesi.md (kesintisiz ≥ 0,80 mm IP67 yapışma bandı)'},
    'psa_allow_kpa': {
        'deger': 85.0,
        'kaynak': 'Akrilik köpük PSA için kısa süreli tasarım gerilimi ≈ 12 psi (3M VHB tasarım kılavuzlarında geçen '
                  'dinamik yük değeri). 15 Ara 2026\'da 3m.com 403 verdi; değer doğrulanmadı, varsayımdır.'},
    'contact_angle_pc_deg': {
        'deger': 82.0,
        'kaynak': 'PC/PETG yüzeyde su temas açısı 75–85° aralığında alınır (varsayım; ter ve sabun açıyı düşürür).'},
    'contact_angle_coated_deg': {
        'deger': 150.0,
        'kaynak': 'Süper su itici kaplama için en iyi durum (varsayım).'},
    'dome_trip_n': {
        'deger': [1.0, 1.6, 2.5],
        'kaynak': '1,0 N: Panasonic EVPBB1AAE000 adayı (hardware/v10/research/tactile-evpbb-candidate); '
                  '1,6 N: yaygın metal kubbe; 2,5 N: v53 kaldıraçlı tuş. v84 kubbesi seçilmedi.'},
    'island_spring_n': {
        'deger': 0.15,
        'kaynak': 'mechanical/v84-hissedilmez/README.md: yaylı PPG adası hedef kuvveti ≈0,15 N.'},
}

# Kapatıcı parçaların belgeli dayanımı (deneme koşulu; patlama değeri değil)
PART_RATINGS = {
    'gore_ve8_ic': {
        'parca': 'GORE VE8 serisi yapışkan basınç dengeleme zarı (içten montaj)',
        'listelenen': ['IP64', 'IP67'], 'derinlik_m': 1.0, 'sure_dk': 30,
        'kaynak': 'hardware/v10/research/v57-decisions/sources/gore-ptv-adhesive-series-datasheet-en.pdf, s. 2 '
                  '(VE8 içten: IP64 ve IP67 işaretli; IP65, IP66, IP68 işaretsiz).'},
    'gore_ve7_ve9_ic': {
        'parca': 'GORE VE7/VE9 serisi (içten montaj)', 'listelenen': ['IP64', 'IP67', 'IP68'],
        'derinlik_m': 2.0, 'sure_dk': 60,
        'kaynak': 'Aynı veri sayfası s. 2–3 (IP68: 2 m, 1 sa). Daha az hava geçirir (290/1150 ml/dk/cm²).'},
    'pui_as01208': {
        'parca': 'PUI AS01208MS-SC12-WP-R hoparlör', 'listelenen': ['IPX8'], 'derinlik_m': 1.0, 'sure_dk': 30,
        'kaynak': 'PUI veri sayfası: IPX8; "1 m\'den derin suda 30 dk, doğru monte edilirse"; ön yüz çift taraflı '
                  'bantla monte edilir (api.puiaudio.com/filename/AS01208MS-SC12-WP-R.pdf, 15 Ara 2026).'},
    'akustik_zar': {
        'parca': 'ePTFE akustik zar (mikrofon portu; parça seçilmedi)', 'listelenen': ['IP67'],
        'derinlik_m': 1.0, 'sure_dk': 30,
        'kaynak': 'Varsayım: GORE akustik zar ailesinden IP67 sınıfı bir parça (docs/mechanical/KASA_KORDON.md). '
                  'Seçilen parçanın veri sayfasıyla değiştirilmeli.'},
}

IEC_PROBES = [  # (birinci hane, sonda çapı mm, sonda)
    ('1', 50.0, '50 mm küre'),
    ('2', 12.5, '12,5 mm küre'),
    ('3', 2.5, '2,5 mm çubuk'),
    ('4', 1.0, '1,0 mm tel'),
]


def first_digit(openings):
    """Çizildiği hâliyle birinci hane: hiçbir sondanın iç boşluğa geçemediği en yüksek hane (4'e kadar).

    Bir açıklık sondayı iç boşluğa geçirir: açıklığın iç teğet çapı ≥ sonda çapı ve açıklık iç boşluğa
    açıksa (kapatıcı parça çizilmemiş ya da açıklık kapalı değil). 5 ve 6 toz denemesi ister; hesapla verilmez.
    """
    digit = '4'
    gecen = []
    for d, size, name in reversed(IEC_PROBES):
        passing = [o['id'] for o in openings
                   if o['ic_teget_mm'] >= size and o['ice_acik_cizimde']]
        if passing:
            gecen.append({'hane': d, 'sonda': name, 'acikliklar': passing})
            digit = str(int(d) - 1)
    return digit, gecen


_DECIMAL = re.compile(r'(?<=\d)\.(?=\d)')


def _tr(obj):
    """Sonuç metinlerinde ondalık ayırıcı virgül (Türkçe yazım). Sayısal alanlar ve anahtarlar değişmez."""
    if isinstance(obj, str):
        return _DECIMAL.sub(',', obj)
    if isinstance(obj, list):
        return [_tr(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _tr(v) for k, v in obj.items()}
    return obj


# ---------------------------------------------------------------- v84 değerlendirme
# Açıklık (OpenSCAD'de kabuktan çıkarılan şekil) → değerlendirmedeki adı ve çizimdeki kapatıcısı.
OPENINGS_V84 = {
    'seam_slab': ('ek_yeri', 'ek yeri PSA contası'),
    'key_openings': ('tus_bosluklari', 'LSR tuş eteği (başlığa kalıplı, tavana yapışık)'),
    'speaker_grille': ('hoparlor_izgarasi', 'PUI AS01208MS-SC12-WP-R ön yüz bandı + oturma çerçevesi'),
    'mic_ports': ('mikrofon_portlari', 'ePTFE akustik zar (düz yatakta) + silikon bot'),
    'vent_port': ('basinc_deligi', 'GORE VE80205 içten yapışkan zar (düz yatakta)'),
    'island_open': ('ppg_adasi', 'LSR körük (PC diske ve tabana yapışık)'),
    'pads': ('sarj_pedleri', 'gömülü kalıplanmış düz şarj pedleri'),
    'cam_opening': ('kamera_penceresi', 'iç PC pencere (içten PSA)'),
    'led_opening': ('led_difuzoru', 'buzlu PC difüzör (içten PSA)'),
}


def evaluate_v84(geo):
    """geo: ölçülmüş geometri (measure_v84). Saf hesap; --check bunu yeniden koşturur."""
    A = {k: v['deger'] for k, v in ASSUMPTIONS.items()}
    rule = A['psa_land_rule_mm']
    cases = load_cases()
    inward = [c for c in cases if 'inward_kpa' in c]
    outward = [c for c in cases if 'outward_kpa' in c]
    p = geo['param']
    k_geo = geo['kapalilik']
    per = k_geo['aciklik_basina']
    vent = geo['vent']
    vent_ok = vent['ice_acik'] and vent['yatak_duzlugu_mm'] <= 0.05 and vent['yatak_boslugu_max_mm'] <= 0.005

    openings = []
    elements = []

    def opening(plug, yuz, adet, olcu, teget):
        oid, sealer = OPENINGS_V84[plug]
        closed = bool(per[plug]['cizimdeki_kapaticiyla_ic_bosluk_kapali'])
        openings.append({'id': oid, 'yuz': yuz, 'adet': adet, 'olcu': olcu, 'ic_teget_mm': teget,
                         'kapatici': sealer, 'kapatici_cizimde': True, 'conta_degiyor': closed,
                         'ice_acik_cizimde': not closed})
        return closed

    def closure_line(closed, what):
        return (f"Çizimdeki {what} yolu kapatıyor: öteki açıklıklar tıkalıyken yalnız bu kapatıcıyla iç boşluk "
                "kapalı bir hacim." if closed else
                f"Çizimdeki {what} yolu kapatmıyor: öteki açıklıklar tıkalıyken iç boşluk dışarıya açık.")

    # --- hoparlör
    spk = geo['speaker']
    closed = opening('speaker_grille', 'üst', spk['yarik_adet'],
                     f"{spk['yarik_adet']} × {spk['yarik_uzun_mm']} × {spk['yarik_gen_mm']} mm yarık", spk['yarik_gen_mm'])
    elements.append({
        'id': 'hoparlor', 'tur': 'zar', 'rating': 'pui_as01208',
        'bulgu': [f"Ön yüz {spk['bant_kalinligi_mm']} mm çift taraflı bantla tavanın altındaki düz oturma çerçevesine "
                  f"yapışıyor: bant ile çerçeve arası {spk['tavan_boslugu_min_mm']:.3f}–{spk['tavan_boslugu_max_mm']:.3f} mm "
                  f"({spk['olcum_nokta']} noktada).",
                  f"Izgara izinin çevresinde bant en az {spk['bant_min_mm']:.2f} mm (kural ≥ {rule} mm).",
                  closure_line(closed, 'hoparlör bandı')],
        'cizimde_kapali': closed,
        'bant_min_mm': spk['bant_min_mm'], 'bant_kurali_gecer': spk['bant_min_mm'] >= rule})

    # --- mikrofonlar
    mic = geo['mic']
    closed = opening('mic_ports', 'üst', 2, f"2 × Ø{mic['port_d_mm']} mm", mic['port_d_mm'])
    elements.append({
        'id': 'mikrofon', 'tur': 'zar', 'rating': 'akustik_zar',
        'bulgu': [f"ePTFE akustik zar (Ø{mic['zar_d_mm']} × {mic['zar_t_mm']} mm) tavanın altındaki düz yatağa yapışık: zar ile "
                  f"yatak arası {mic['tavan_boslugu_min_mm']:.3f}–{mic['tavan_boslugu_max_mm']:.3f} mm. Yapışma bandı "
                  f"{mic['bant_mm']:.2f} mm (kural ≥ {rule} mm).",
                  f"Silikon bot takılı hâliyle zara değiyor; serbest boyu {mic['bot_sikistirma_mm']} mm uzun (sıkıştırma payı). "
                  "MK2'nin tavan portu, READ tuşunun eteğine yer bırakmak için "
                  f"{mic['mk2_port_kaymasi_mm']:.3f} mm içeride; bottaki eğik kanal iki portu birleştirir.",
                  closure_line(closed, 'akustik zar')],
        'cizimde_kapali': closed,
        'bant_min_mm': mic['bant_mm'], 'bant_kurali_gecer': mic['bant_mm'] >= rule})

    # --- basınç dengeleme deliği
    closed = opening('vent_port', 'üst', 1, f"Ø{vent['d_mm']} mm", vent['d_mm'])
    elements.append({
        'id': 'basinc_deligi', 'tur': 'zar', 'rating': 'gore_ve8_ic',
        'bulgu': [f"Delik tavandan (x {vent['xy_mm'][0]}, y {vent['xy_mm'][1]}) iç boşluğa iniyor: kesitin "
                  f"%{100 * vent['acik_oran']:.1f}'i açık ({vent['isin_toplam']} ışın). İlk çizimde delik ek yerinin üstündeydi, "
                  "taban dudağı kesitin %99,7'sini kapatıyordu.",
                  f"Zarın yapışacağı Ø{vent['yatak_d_mm']} mm iç yüz düz: zar ile yatak arası "
                  f"{vent['yatak_boslugu_min_mm']:.3f}–{vent['yatak_boslugu_max_mm']:.3f} mm, düzlük {vent['yatak_duzlugu_mm']:.3f} mm. "
                  f"Yatak Ø{vent['oturma_d_mm']} mm (Gore hedef alanı: dış çap + 1,5 mm).",
                  closure_line(closed, 'Gore zarı')],
        'cizimde_kapali': closed, 'calisiyor': vent_ok})

    # --- kamera penceresi ve LED difüzörü: içten yapıştırma, basınç bandı soyar
    for key, plug, name, kind in (('window', 'cam_opening', 'kamera_penceresi', 'Kamera penceresi'),
                                  ('diffuser', 'led_opening', 'led_difuzoru', 'LED difüzörü')):
        w = geo[key]
        closed = opening(plug, 'burun', 1,
                         f"{w['acik_x_mm']} × {w['acik_y_mm']} mm (parça {w['parca_x_mm']} × {w['parca_y_mm']} mm, "
                         f"R{w['parca_r_mm']})", min(w['acik_x_mm'], w['acik_y_mm']))
        land = round(min(w['bant_mm'].values()), 3)
        a_open = w['acik_x_mm'] * w['acik_y_mm']
        a_part = w['parca_x_mm'] * w['parca_y_mm'] - (4.0 - math.pi) * w['parca_r_mm'] ** 2
        a_bond = a_part - a_open
        loads = {}
        for c in inward:
            s = c['inward_kpa'] * a_open / a_bond
            loads[c['id']] = {'bant_gerilimi_kpa': round(s, 2), 'pay': round(A['psa_allow_kpa'] / s, 2)}
        narrow = [k for k, v in w['bant_mm'].items() if v < rule]
        elements.append({
            'id': name, 'tur': 'yapistirma', 'cizimde_kapali': closed,
            'bant_min_mm': land, 'bant_kurali_gecer': land >= rule, 'bant_kenar_mm': w['bant_mm'],
            'acik_alan_mm2': round(a_open, 3), 'bant_alani_mm2': round(a_bond, 3),
            'cep_ustu_tavan_mm': w['cep_ustu_tavan_mm'],
            'bulgu': [f"{kind} içten yapışık: su basıncı parçayı yuvasından iter, bant çekmeye çalışır.",
                      f"Bant genişliği kenarlarda {', '.join(f'{k} {v:.2f}' for k, v in w['bant_mm'].items())} mm "
                      f"(kural ≥ {rule} mm)" + (f": {', '.join(narrow)} kenarı dar. Bu kenar dış köşede tavanın iç eğrisine "
                                                  "çarpıyor; daha geniş bant tavanı pencere cebinin üstündekinden "
                                                  f"({geo['window']['cep_ustu_tavan_mm']:.2f} mm) daha çok inceltir." if narrow else ': geçer.'),
                      f"Bant alanı {a_bond:.2f} mm², açıklık {a_open:.2f} mm² (oran {a_open / a_bond:.2f}).",
                      f"Parça burun iç düzlemine değiyor: yapışma bandında boşluk {w['temas_boslugu_min_mm']:.3f}–"
                      f"{w['temas_boslugu_max_mm']:.3f} mm ({w['temas_nokta']} noktada).",
                      f"Üst kenar için tavanda açılan cebin üstünde en az {w['cep_ustu_tavan_mm']:.2f} mm PC kalıyor (düşey).",
                      closure_line(closed, kind.lower())],
            'yukler': loads})

    # --- tuşlar
    k = geo['keys']
    closed = opening('key_openings', 'üst', 2, f"tuş çevresinde {k['bosluk_mm']} mm (açıklık {k['acik_alan_mm2']:.1f} mm²)",
                     k['bosluk_mm'])
    trips = []
    for f in A['dome_trip_n']:
        need = f / (k['acik_alan_mm2'] * 1e-6) / 1000.0
        trips.append({'kubbe_n': f, 'gereken_kpa': round(need, 3), 'derinlik_m': round(depth_m(need), 3),
                      'kendiliginden_basilan': [c['id'] for c in inward if c['inward_kpa'] >= need and c['iec'] != 'X5'
                                                and c['iec'] != 'X6']})
    elements.append({
        'id': 'tuslar', 'tur': 'elastomer', 'cizimde_kapali': closed,
        'bant_min_mm': k['etek_bant_mm'], 'bant_kurali_gecer': k['etek_bant_mm'] >= rule,
        'kubbe': trips,
        'bulgu': [f"LSR etek ({k['etek_t_mm']} mm) başlığa kalıplı, açıklık çevresinde tavanın iç yüzüne {k['etek_bant_mm']} mm "
                  "bantla yapışık; eski PC tutma flanşının yerine başlığı da tutuyor.",
                  closure_line(closed, 'tuş eteği'),
                  "Etek su basıncını başlığa aktarır: " + '; '.join(
                      f"{t['kubbe_n']} N kubbe {t['derinlik_m']:.2f} m'de kendiliğinden basılır" for t in trips) + '.']})

    # --- PPG adası
    isl = geo['island']
    push = A['island_spring_n'] / (isl['zar_alani_mm2'] * 1e-6) / 1000.0
    closed = opening('island_open', 'alt', 1,
                     f"Ø{isl['acik_d_mm']} mm açıklıkta Ø{isl['ada_d_mm']} mm yüzer ada ({isl['bosluk_mm']:.2f} mm halka)",
                     isl['bosluk_mm'])
    land = min(isl['korukte_disk_bandi_mm'], isl['korukte_taban_bandi_mm'])
    elements.append({
        'id': 'ppg_adasi', 'tur': 'elastomer', 'cizimde_kapali': closed,
        'bant_min_mm': land, 'bant_kurali_gecer': land >= rule,
        'ice_basilma_kpa': round(push, 3), 'ice_basilma_m': round(depth_m(push), 3),
        'bulgu': [f"LSR körük ({isl['koruk_t_mm']} mm) PC diske {isl['korukte_disk_bandi_mm']} mm, tabana "
                  f"{isl['korukte_taban_bandi_mm']} mm bantla yapışık; yay biçimli kıvrım adanın 0,7 mm yolunu alır "
                  "(çizim dinlenme hâli).",
                  closure_line(closed, 'PPG körüğü'),
                  f"Su altında ada {depth_m(push) * 100:.0f} cm derinlikte yayı yener ve tam içeri basılır "
                  f"(yay {A['island_spring_n']} N, alan {isl['zar_alani_mm2']:.1f} mm²); tam basılıda karta 0,25 mm "
                  "kaldığı için zarar beklenmez, su altında nabız okuması anlamsızdır."]})

    # --- şarj pedleri
    pg = geo['pads']
    closed = opening('pads', 'alt', pg['adet'], f"{pg['adet']} × Ø{pg['ped_d_mm']} mm ped (Ø{pg['govde_d_mm']} mm gövde)", 0.0)
    elements.append({
        'id': 'sarj_pedleri', 'tur': 'gomulu', 'cizimde_kapali': closed,
        'bulgu': ["Pedler tabana gömülü kalıplanmış altın kaplı ek parça: tabanda açık delik yok, ped boşluğu tam doldurur "
                  "(v57 kararı: deliksiz düz ped). Karttaki yay temas pedin iç ucuna basar.",
                  closure_line(closed, 'gömülü ped')]})

    # --- ek yeri (PSA)
    sm = geo['seam']
    closed = opening('seam_slab', 'çevre', 1, f"{sm['bosluk_mm']} mm PSA ek yeri", sm['bosluk_mm'])
    seam_loads = {}
    for c in outward:
        s = c['outward_kpa'] * sm['kapali_alan_mm2'] / sm['psa_alani_mm2']
        seam_loads[c['id']] = {'bant_gerilimi_kpa': round(s, 2), 'pay': round(A['psa_allow_kpa'] / s, 3),
                               'cekme_n': round(c['outward_kpa'] * sm['kapali_alan_mm2'] / 1000.0, 2)}
    elements.append({
        'id': 'ek_yeri', 'tur': 'yapistirma', 'cizimde_kapali': closed,
        'bant_min_mm': sm['bant_mm'], 'bant_kurali_gecer': sm['bant_mm'] >= rule,
        'psa_alani_mm2': sm['psa_alani_mm2'], 'kapali_alan_mm2': sm['kapali_alan_mm2'],
        'yukler': seam_loads,
        'bulgu': [f"PSA contası çizildi. Bant genişliği en dar yerde {sm['bant_mm']:.2f} mm (kural ≥ {rule} mm): geçer. "
                  f"Hesap yalnız {sm['cevre_mm']:.0f} mm'lik duvar halkasını ({sm['psa_alani_mm2']:.0f} mm²) alır; "
                  f"kayış yuvası takviyelerinin tepesi de yapıştırılırsa yüz {sm['tum_yuz_alani_mm2']:.0f} mm²'ye çıkar.",
                  closure_line(closed, 'PSA contası'),
                  "Dıştan su basıncı kapağı tabana bastırır (bant sıkışır, iyi yön).",
                  ("Basınç deliği çalıştığı için uçakta ve sıcak duşta içteki hava kapağı itmez. " if vent_ok else
                   "Basınç deliği çalışmıyor: ") +
                  "Delik tıkanırsa içteki hava kapağı dışarı iter: " + '; '.join(
                      f"{c['ad']}: {seam_loads[c['id']]['cekme_n']} N, bantta {seam_loads[c['id']]['bant_gerilimi_kpa']} kPa "
                      f"(pay {seam_loads[c['id']]['pay']})" for c in outward) + '.']})

    # --- birinci hane (sondalar)
    d1, passing = first_digit(openings)

    # --- membran payları
    for e in elements:
        if e['tur'] != 'zar':
            continue
        r = PART_RATINGS[e['rating']]
        rated_kpa = hydrostatic_kpa(r['derinlik_m'])
        e['belgeli_kpa'] = round(rated_kpa, 3)
        e['listelenen'] = r['listelenen']
        e['yukler'] = {}
        for c in inward:
            if c['iec'] in ('X5', 'X6'):
                ok = any(x.endswith(c['iec'][1]) and x.startswith('IP') for x in r['listelenen'])
                e['yukler'][c['id']] = {'belgeli': ok}
            else:
                pay = round(rated_kpa / c['inward_kpa'], 3)
                e['yukler'][c['id']] = {'pay': pay, 'belgeli': pay >= 1.0 and c['sure_dk'] <= r['sure_dk']}

    # --- belgeli parçaların kesişimi: ikinci hanenin üst sınırı
    zar = [e for e in elements if e['tur'] == 'zar']
    covers = {}
    for cid in ('ipx7', 'ipx8_2m', 'ipx5', 'ipx6'):
        covers[cid] = all(e['yukler'][cid]['belgeli'] for e in zar)
    bonds = [e for e in elements if e['tur'] == 'yapistirma' and 'acik_alan_mm2' in e]
    bond_ipx7 = all(e['yukler']['ipx7']['pay'] >= 1.0 for e in bonds)
    second_fixed = '8' if covers['ipx8_2m'] else ('7' if covers['ipx7'] and bond_ipx7 else '4')

    findings = []
    for e in elements:
        for b in e['bulgu']:
            findings.append({'parca': e['id'], 'bulgu': b})

    weakest = {}
    for c in inward:
        best = None
        for e in elements:
            y = e.get('yukler', {}).get(c['id'])
            if y and 'pay' in y and (best is None or y['pay'] < best[1]):
                best = (e['id'], y['pay'])
        if best:
            weakest[c['id']] = {'parca': best[0], 'pay': best[1]}

    missing = [o['id'] for o in openings if o['ice_acik_cizimde']]
    narrow = [e['id'] for e in elements if 'bant_kurali_gecer' in e and not e['bant_kurali_gecer']]
    through = [n for n, v in per.items() if not v['tek_basina_acik_birakilinca_ic_bosluk_kapali']]
    blind = [n for n, v in per.items() if v['tek_basina_acik_birakilinca_ic_bosluk_kapali']]
    cav = k_geo['tum_acikliklar_tikali_ic_bosluk_mm3']
    cav_drawn = k_geo['tum_kapaticilar_cizimde_ic_bosluk_mm3']
    kap = {
        'envanter_tam': cav is not None,
        'ic_bosluk_mm3': cav,
        'ice_acilan': through, 'ice_acilmayan': blind,
        'cizimdeki_kapaticilarla_ic_bosluk_mm3': cav_drawn,
        'aciklama': (f"{len(PLUG_IDS)} açıklık tıkanınca iç boşluk {cav:.0f} mm³'lük kapalı bir hacim oluyor: listede olmayan "
                     f"bir su yolu yok. Her açıklık tek tek açık bırakılınca {len(through)} tanesi iç boşluğu dışarıya "
                     "bağlıyor" + (f"; {', '.join(blind)} bağlamıyor (kör)." if blind else '.')
                     if cav is not None else
                     'Bütün açıklıklar tıkandığı hâlde iç boşluk kapanmıyor: listede olmayan bir yol var.') +
                    (f" Tıkaçlar yerine yalnız çizimdeki kapatıcılar konunca iç boşluk {cav_drawn:.0f} mm³'lük kapalı bir "
                     "hacim: çizimde açık su yolu yok." if cav_drawn is not None else
                     " Tıkaçlar yerine yalnız çizimdeki kapatıcılar konunca iç boşluk kapanmıyor."),
    }
    if (cav_drawn is not None) == bool(missing):
        kap['uyusmazlik'] = 'Bütün kapatıcılarla kapalılık ile tek tek kapatıcı sınaması farklı sonuç verdi.'
    if 'vent_port' in blind:
        kap['uyusmazlik'] = 'Basınç deliği iç boşluğa açılmıyor (kör).'

    sealed = not missing and cav_drawn is not None
    if sealed:
        drawn_code = {
            'kod': f'IP6{second_fixed}',
            'birinci_hane': '6 (toz deneyi gerekir)', 'ikinci_hane': second_fixed,
            'neden': [f"Çizimde açık su yolu yok: {len(openings)} açıklığın her biri çizimdeki kapatıcısıyla kapanıyor ve "
                      "hepsi birlikte iç boşluğu kapalı bir hacim yapıyor.",
                      f"İkinci hane belgeli parçaların üst sınırı: {second_fixed}. Birinci hane 5 ve 6 yalnız toz deneyiyle verilir.",
                      'Bu bir üst sınırdır: hiçbir numune suya ya da toz odasına girmedi.'],
        }
    else:
        drawn_code = {
            'kod': f'IP{d1}0', 'birinci_hane': d1, 'ikinci_hane': '0',
            'neden': [f"Hiçbir sonda iç boşluğa geçmiyor (en geniş açık yol "
                      f"{max(o['ic_teget_mm'] for o in openings if o['ice_acik_cizimde']):.2f} mm): birinci hane {d1}."
                      if not passing else f"Sonda geçiyor: {passing}",
                      f"İç boşluğa açık, kapatıcısı yolu kapatmayan {len(missing)} yol var ({', '.join(missing)}): ikinci hane 0."],
        }
    drawn_code['sonda_gecen'] = passing
    drawn_code['kural_disi'] = narrow
    if narrow:
        drawn_code['neden'].append(f"Kural dışı (bant < {rule} mm): {', '.join(narrow)}. Yol kapalı ve durgun suda pay "
                                   "yeterli, ama proje kuralı karşılanmadan IP67 deneyine girilmemeli.")
    conds = ['Çizimdeki contalar ve zarlar belgedeki gibi takılır; hoparlör, Gore ve akustik zar veri sayfalarıyla '
             'doğrulanır (Gore IP67 için üreticiye danışılmasını istiyor).',
             'Kubbe en az 2,5 N seçilir ya da su altında tuş olayları yok sayılır.']
    if narrow:
        conds.insert(1, f"Dar bantlar ({', '.join(narrow)}) ≥ {rule} mm'ye çıkar, ya da parça 2K kalıplanır ya da dıştan, "
                        "basınçla yuvasına oturan yöne alınır.")
    if not vent_ok:
        conds.insert(0, 'Basınç deliği iç boşluğa açılan, düz yataklı bir yere taşınır.')
    if missing:
        conds.insert(0, f"Açık yollar kapatılır: {', '.join(missing)}.")
    return _tr({
        'cizildigi_haliyle': drawn_code,
        'kapalilik': kap,
        'gerekli_contalarla': {
            'kod': f'IP6{second_fixed}',
            'birinci_hane': '6 (toz deneyi gerekir)', 'ikinci_hane': second_fixed,
            'not': 'IEC 60529\'a göre 7 ve 8, 5 ve 6\'yı kapsamaz; jet dayanımı ayrı denenip çift kodla (ör. IP65/IP67) yazılır.',
            'kosullar': conds,
            'belgeli_kapsam': covers,
            'desteklenmeyen': [c for c, ok in (('IPX5', covers['ipx5']), ('IPX6', covers['ipx6']),
                                              ('IPX8 (2 m)', covers['ipx8_2m'])) if not ok],
            'en_zayif_parca': weakest,
        },
        'deney_yapildi': False,
        'acikliklar': openings,
        'parcalar': elements,
        'bulgular': findings,
        'yukler': cases,
    })


# ---------------------------------------------------------------- v85 PoC değerlendirme
def evaluate_v85(geo):
    p = geo['param']
    openings = []
    sag = p['USB_SAG']
    openings.append({'id': 'usb', 'yuz': 'arka', 'olcu': f"13,8 × {7.2 + sag:.1f} mm",
                     'ic_teget_mm': round(min(13.8, 7.2 + sag), 3), 'ice_acik_cizimde': True})
    w = p['SW_LEV'][0] + 0.6
    h = p['SW_LEV'][1] + p['SW_TRAVEL'] + 0.6
    openings.append({'id': 'guc_anahtari_yarigi', 'yuz': 'sağ', 'olcu': f"{w:.1f} × {h:.1f} mm",
                     'ic_teget_mm': round(min(w, h), 3), 'ice_acik_cizimde': True})
    openings.append({'id': 'hoparlor_delikleri', 'yuz': 'arka', 'olcu': '15 × Ø1,4 mm damla biçimli',
                     'ic_teget_mm': 1.4, 'ice_acik_cizimde': True})
    openings.append({'id': 'ppg_penceresi', 'yuz': 'alt', 'olcu': f"{p['PPG_WIN'][0]} × {p['PPG_WIN'][1]} mm",
                     'ic_teget_mm': min(p['PPG_WIN']), 'ice_acik_cizimde': True})
    openings.append({'id': 'mikrofon_deligi', 'yuz': 'üst', 'olcu': f"Ø{p['MIC_HOLE_D']} mm",
                     'ic_teget_mm': p['MIC_HOLE_D'], 'ice_acik_cizimde': True})
    openings.append({'id': 'tus_bosluklari', 'yuz': 'üst', 'olcu': f"Ø{p['KCAP_D']} başlık çevresinde {p['KCAP_CLR']} mm",
                     'ic_teget_mm': p['KCAP_CLR'], 'ice_acik_cizimde': True})
    strip = geo['tambur_seridi_mm']
    openings.append({'id': 'tambur_yuvasi', 'yuz': 'üst', 'olcu': f"tamburun arkasında {strip:.1f} mm şerit",
                     'ic_teget_mm': strip, 'ice_acik_cizimde': True})
    closed = [o for o in openings]
    dev = openings + [{'id': 'gelistirme_penceresi', 'yuz': 'üst',
                       'olcu': f"{geo['dev_pencere']['en_mm']:.1f} × {geo['dev_pencere']['boy_mm']:.1f} mm "
                               f"(alan {geo['dev_pencere']['alan_mm2']:.0f} mm²)",
                       'ic_teget_mm': geo['dev_pencere']['ic_teget_mm'], 'ice_acik_cizimde': True}]
    res = {}
    for name, ops in (('kapali_kapak', closed), ('gelistirme_kapagi', dev)):
        d1, passing = first_digit(ops)
        res[name] = {'kod': f'IP{d1}0', 'birinci_hane': d1, 'ikinci_hane': '0', 'sonda_gecen': passing,
                     'neden': [f"En geniş açıklık: {max(ops, key=lambda o: o['ic_teget_mm'])['id']} "
                               f"({max(o['ic_teget_mm'] for o in ops):.1f} mm iç teğet).",
                               'Üstte tambur yuvası, tuş boşlukları ve mikrofon deliği açık: dikey damla içeri girer, '
                               'ikinci hane 0. Kasa FDM PETG; katmanlı baskı tek başına su geçirmez sayılmaz.']}
    return _tr({'kapakli': res, 'acikliklar': dev, 'deney_yapildi': False,
                'not': 'PoC masa ve gösteri prototipidir; suya, yağmura ve tere karşı korunmaz.'})


# ---------------------------------------------------------------- OpenSCAD yardımcıları
def resolve_openscad():
    for c in (os.environ.get('OPENSCAD'), '/tmp/rehber-build-tools/kicad/usr/bin/openscad', shutil.which('openscad')):
        if c and Path(c).is_file():
            return str(Path(c))
    raise FileNotFoundError('OpenSCAD bulunamadı; OPENSCAD ortam değişkenini ayarlayın.')


def openscad_env(binary_path):
    prefix = Path(binary_path).resolve().parents[1]
    extra = f'{prefix}/lib:{prefix}/lib/x86_64-linux-gnu'
    old = os.environ.get('LD_LIBRARY_PATH', '')
    return {**os.environ, 'QT_QPA_PLATFORM': 'offscreen', 'LD_LIBRARY_PATH': f'{extra}:{old}' if old else extra}


def run_scad(openscad, env, scad_text, out_path, defines=()):
    src = Path(out_path).with_suffix('.scad')
    src.write_text(scad_text, encoding='utf-8')
    args = [openscad, '-o', str(out_path)]
    for k, v in defines:
        args += ['-D', f'{k}={v}']
    proc = subprocess.run(args + [str(src)], env=env, capture_output=True, text=True, timeout=3600)
    log = proc.stdout + proc.stderr
    if proc.returncode != 0 or 'ERROR:' in log:
        raise RuntimeError(f'OpenSCAD hata verdi ({src.name}):\n{log[-1500:]}')
    return log


def echo_params(openscad, env, scad_path, names, work, defines=()):
    body = f'include <{scad_path}>\n' + ''.join(f'echo(str("IPV|{n}|", {n}));\n' for n in names)
    echo = Path(work) / f'echo_{scad_path.stem}.echo'
    log = run_scad(openscad, env, body, echo, defines=list(defines) + [('part', '"none"')])
    log += echo.read_text(encoding='utf-8', errors='replace') if echo.exists() else ''
    out = {}
    for m in re.finditer(r'IPV\|(\w+)\|([^"\n]*)', log):
        txt = m.group(2).strip()
        try:
            out[m.group(1)] = json.loads(txt)
        except json.JSONDecodeError:
            out[m.group(1)] = txt
    missing = [n for n in names if n not in out]
    if missing:
        raise RuntimeError(f'OpenSCAD değerleri okunamadı: {missing}')
    return out


# ---------------------------------------------------------------- ağ yardımcıları
def ray_first_hit(np, tris, origins, dirs):
    """Her ışın için ilk çarpma uzaklığı (yoksa inf). Möller–Trumbore; rtree/embree gerekmez."""
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    out = np.full(len(origins), np.inf)
    for i, (o, d) in enumerate(zip(origins, dirs)):
        pv = np.cross(d, e2)
        det = (e1 * pv).sum(1)
        ok = np.abs(det) > 1e-12
        inv = np.zeros_like(det)
        inv[ok] = 1.0 / det[ok]
        s = o - v0
        u = (s * pv).sum(1) * inv
        q = np.cross(s, e1)
        v = (q * d).sum(1) * inv
        t = (e2 * q).sum(1) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-7)
        if hit.any():
            out[i] = t[hit].min()
    return out


def surface_components(trimesh, np, mesh):
    """Kenar paylaşan yüzlerden bağlı yüzey kabukları (networkx/scipy gerekmez). (hacim, kapalı mı) listesi."""
    parent = np.arange(len(mesh.faces))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in mesh.face_adjacency:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    roots = np.array([find(i) for i in range(len(parent))])
    comps = []
    for r in np.unique(roots):
        sub = mesh.submesh([np.where(roots == r)[0]], append=True)
        comps.append({'hacim_mm3': round(float(sub.volume), 2), 'kapali': bool(sub.is_watertight),
                      'sinir_mm': [[round(float(x), 2) for x in row] for row in sub.bounds]})
    return sorted(comps, key=lambda c: c['hacim_mm3'])


V84_PARAMS = ['WALL', 'FLOOR', 'SEAM', 'SPLIT', 'R_REF', 'L', 'PCB_Z1', 'KEY_W', 'KEY_L', 'KEY_CLR',
              'ISL_D', 'ISL_OPEN', 'POGO_XS', 'POGO_Y', 'CAM_O', 'CAM_TILT', 'LED_X', 'LED_AP_W', 'LED_AP_H',
              'LED_DIF_W', 'LED_DIF_Y', 'LED_DIF_R', 'WIN_W', 'WIN_H', 'WIN_R', 'WIN_T', 'SEAL_LAND',
              'SPK_O', 'SPK_SZ', 'SPK_TAPE', 'SPK_SEAT_Z', 'SPK_SEAT_X1', 'GRILLE_X', 'GRILLE_Y0', 'GRILLE_N',
              'GRILLE_P', 'GRILLE_W', 'MIC_XY', 'MIC_PORT_XY', 'MIC_PORT_D', 'MIC_SEAT_Z', 'MIC_MEM_D', 'MIC_MEM_T',
              'MIC_BOOT_SQUEEZE', 'VENT_XY', 'VENT_D', 'VENT_SEAT_Z', 'VENT_SEAT_D', 'VENT_MEM_D', 'VENT_MEM_T',
              'KEY_SKIN_T', 'ISL_SEAL_T', 'ISL_SEAL_IN', 'ISL_SEAL_OUT', 'PAD_D', 'PAD_STEM_D']

PLUG_IDS = list(OPENINGS_V84)

# Her açıklığın çizimdeki kapatıcısı (OpenSCAD). Elastomer ve yapışkanlar takılı hâlleriyle çizilidir.
# Pencere ve difüzörün yapışma yüzü 40° eğik kamera çerçevesinde: kayan noktalı döndürme yüzünden burun iç
# düzlemiyle bit düzeyinde eş düzlemli değil (1e-15 mm mertebesi). Kapalılık sınamasında bu ikisi optik eksen
# boyunca 1 µm dışa kaydırılır (EPS_BOND_MM); temasın gerçekten sıfır olduğunu ayrı ışın ölçümü gösterir.
EPS_BOND_MM = 0.001
SEAL_SCAD = {
    'seam_slab': 'seam_psa();',
    'key_openings': 'key_caps(); key_skins();',
    'speaker_grille': 'speaker_body(); speaker_tape();',
    'mic_ports': 'mic_membranes();',
    'vent_port': 'vent_membrane();',
    'island_open': 'island_part(0); ppg_seal();',
    'pads': 'pads();',
    'cam_opening': f'translate({EPS_BOND_MM} * CAM_U) window_part();',
    'led_opening': f'translate({EPS_BOND_MM} * CAM_U) led_diffuser_part();',
}

V84_WRAP = '''include <{scad}>
drop = "";
seal_of = "";
use_plugs = 1;
module outside_cavity() difference() {{ outer_hull(inset = -0.5); cavity(); }}
module seam_slab() difference() {{ axis_cyl(R_REF + SPLIT + SEAM + 0.02); axis_cyl(R_REF + SPLIT - 0.02); }}
module plug(n) {{
{plugs}
}}
module seal(n) {{
{seals}
}}
module plugs() intersection() {{
  union() for (n = {names}) if (n != drop) plug(n);
  outside_cavity();
}}
// Dış zarf: kabuğun dışa bakan yüzleri (iç boşluksuz); cep üstündeki tavan kalınlığı buna göre ölçülür.
module exterior() difference() {{
  pod_outer(); strap_recess(); shutter_groove(); cam_opening(); led_opening(); key_openings(); speaker_grille();
  mic_ports(); vent_port(); vent_grooves();
}}
if (what == "base") base_part();
if (what == "top") top_part();
if (what == "exterior") exterior();
if (what == "sealed") union() {{
  base_part(); top_part();
  if (use_plugs == 1) plugs();
  for (n = {names}) if (seal_of == "*" || n == seal_of) seal(n);
}}
'''


def _rrect_outline(np, w, h, r, n_side=12, n_arc=6):
    """Merkezli w x h, köşe yarıçapı r yuvarlak dikdörtgenin çevresinde noktalar (yerel x, y)."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                       (w / 2 - r, -h / 2 + r, 270)):
        for t in np.linspace(a0, a0 + 90, n_arc):
            pts.append((cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))))
    for x in np.linspace(-w / 2 + r, w / 2 - r, n_side):
        pts += [(x, h / 2), (x, -h / 2)]
    for y in np.linspace(-h / 2 + r, h / 2 - r, n_side):
        pts += [(w / 2, y), (-w / 2, y)]
    return pts


def measure_v84(openscad, env, work, jobs, reuse=False):
    import numpy as np
    import trimesh

    work = Path(work)
    p = echo_params(openscad, env, V84_SCAD, V84_PARAMS, work, defines=[('size', '"M"')])
    names = json.dumps(PLUG_IDS)
    wrap = V84_WRAP.format(
        scad=V84_SCAD, names=names,
        plugs='\n'.join(f'  if (n == "{n}") {n}();' for n in PLUG_IDS),
        seals='\n'.join(f'  if (n == "{n}") {{ {s} }}' for n, s in SEAL_SCAD.items()))

    # (etiket, what, drop, seal_of, use_plugs)
    tasks = [('base', 'base', '', '', 1), ('top', 'top', '', '', 1), ('exterior', 'exterior', '', '', 1),
             ('sealed', 'sealed', '', '', 1), ('drawn_all', 'sealed', '', '*', 0)]
    tasks += [(f'sealed_minus_{n}', 'sealed', n, '', 1) for n in PLUG_IDS]
    tasks += [(f'drawn_{n}', 'sealed', n, n, 1) for n in PLUG_IDS]

    def render(t):
        tag, what, drop, seal_of, use_plugs = t
        out = work / f'v84_{tag}.stl'
        if reuse and out.exists() and out.stat().st_size > 100:
            return tag, out
        run_scad(openscad, env, wrap, out, defines=[('part', '"none"'), ('size', '"M"'), ('what', f'"{what}"'),
                                                    ('drop', json.dumps(drop)), ('seal_of', json.dumps(seal_of)),
                                                    ('use_plugs', str(use_plugs))])
        return tag, out

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        files = dict(ex.map(render, tasks))

    base = trimesh.load(files['base'], force='mesh')
    top = trimesh.load(files['top'], force='mesh')
    ext = trimesh.load(files['exterior'], force='mesh')
    both = np.vstack([base.triangles, top.triangles])
    up = np.array([0.0, 0.0, 1.0])

    # Kapalılık: bütün açıklıklar tıkanınca iç boşluk ayrı (eksi hacimli) bir kabuk olmalı.
    # Küçük kapalı ceplere yanılmamak için en büyük iç kabuk 1000 mm³'ten büyük olmalı (iç boşluk ≈ 10 000 mm³).
    def cavity_of(path):
        comps = surface_components(trimesh, np, trimesh.load(path, force='mesh'))
        inner = [c for c in comps if c['hacim_mm3'] < -1000.0]
        return comps, (-inner[0]['hacim_mm3'] if inner else None)

    sealed_comps, cav = cavity_of(files['sealed'])
    drawn_comps, cav_drawn = cavity_of(files['drawn_all'])
    per_plug = {}
    for n in PLUG_IDS:
        per_plug[n] = {'tek_basina_acik_birakilinca_ic_bosluk_kapali': cavity_of(files[f'sealed_minus_{n}'])[1] is not None,
                       'cizimdeki_kapaticiyla_ic_bosluk_kapali': cavity_of(files[f'drawn_{n}'])[1] is not None}

    def gaps_up(tris, xy, z0):
        """(x, y) noktalarından z0'dan yukarı ilk yüze uzaklık (ışın z0'ın 0,05 mm altından çıkar)."""
        o = np.array([[x, y, z0 - 0.05] for x, y in xy])
        return ray_first_hit(np, tris, o, np.tile(up, (len(o), 1))) - 0.05

    def ring(cx, cy, r0, r1, nr=4, na=24):
        return [(cx + r * math.cos(a), cy + r * math.sin(a)) for r in np.linspace(r0, r1, nr)
                for a in np.linspace(0, 2 * math.pi, na, endpoint=False)]

    # Hoparlör: bant halkası (ön yüz ∩ oturma çerçevesi − ızgara izi) üstünde, bandın üst yüzünden çerçeveye boşluk
    sx0, sy0 = p['SPK_O']
    sx1, sy1 = p['SPK_SEAT_X1'], sy0 + p['SPK_SZ'][1]
    gx0, gx1 = p['GRILLE_X']
    gy0 = p['GRILLE_Y0']
    gy1 = gy0 + (p['GRILLE_N'] - 1) * p['GRILLE_P'] + p['GRILLE_W']
    xy = [(x, y) for x in np.linspace(sx0 + 0.02, sx1 - 0.02, 24) for y in np.linspace(sy0 + 0.02, sy1 - 0.02, 50)
          if not (gx0 - 0.02 <= x <= gx1 + 0.02 and gy0 - 0.02 <= y <= gy1 + 0.02)]
    g = gaps_up(top.triangles, xy, p['SPK_SEAT_Z'])
    speaker = {'yarik_adet': p['GRILLE_N'], 'yarik_uzun_mm': round(gx1 - gx0, 3), 'yarik_gen_mm': p['GRILLE_W'],
               'bant_kalinligi_mm': p['SPK_TAPE'], 'olcum_nokta': len(xy),
               'tavan_boslugu_min_mm': round(float(g.min()), 3) + 0.0, 'tavan_boslugu_max_mm': round(float(g.max()), 3) + 0.0,
               'bant_min_mm': round(min(gx0 - sx0, sx1 - gx1, gy0 - sy0, sy1 - gy1), 3)}

    # Mikrofonlar: zarın yapışma halkası üstünde zardan yatağa boşluk
    g = np.concatenate([gaps_up(top.triangles, ring(cx, cy, p['MIC_PORT_D'] / 2 + 0.05, p['MIC_MEM_D'] / 2 - 0.02),
                                p['MIC_SEAT_Z']) for cx, cy in p['MIC_PORT_XY']])
    mic = {'port_d_mm': p['MIC_PORT_D'], 'zar_d_mm': p['MIC_MEM_D'], 'zar_t_mm': p['MIC_MEM_T'],
           'bant_mm': round((p['MIC_MEM_D'] - p['MIC_PORT_D']) / 2, 3), 'bot_sikistirma_mm': p['MIC_BOOT_SQUEEZE'],
           'mk2_port_kaymasi_mm': round(math.dist(p['MIC_XY'][1], p['MIC_PORT_XY'][1]), 3),
           'tavan_boslugu_min_mm': round(float(g.min()), 3) + 0.0, 'tavan_boslugu_max_mm': round(float(g.max()), 3) + 0.0}

    # Basınç deliği: kesite dışarıdan aşağı ışınlar yatak düzeyinin altına iniyor mu; zar halkasında yatak düz mü
    vx, vy = p['VENT_XY']
    vd, vz = p['VENT_D'], p['VENT_SEAT_Z']
    vr = vd / 2 * math.cos(math.pi / 20) - 0.002        # delik $fn = 20 çokgen: iç teğet daire
    pts = []
    for yy in np.linspace(vy - vr, vy + vr, 30):
        hw = math.sqrt(max(0.0, vr ** 2 - (yy - vy) ** 2))
        for xx in np.linspace(vx - hw + 0.002, vx + hw - 0.002, 15):
            pts.append([xx, yy, 15.0])
    pts = np.array(pts)
    hv = 15.0 - ray_first_hit(np, both, pts, np.tile(-up, (len(pts), 1)))
    reach = hv < vz - 0.01
    gs = gaps_up(top.triangles, ring(vx, vy, vd / 2 + 0.05, p['VENT_MEM_D'] / 2 - 0.02, nr=6), vz)
    vent = {'d_mm': vd, 'xy_mm': [vx, vy], 'yatak_z_mm': vz, 'isin_toplam': int(len(hv)),
            'acik_oran': round(float(reach.mean()), 4), 'ice_acik': bool(reach.mean() >= 0.99),
            'yatak_d_mm': p['VENT_MEM_D'], 'oturma_d_mm': p['VENT_SEAT_D'],
            'yatak_boslugu_min_mm': round(float(gs.min()), 3) + 0.0, 'yatak_boslugu_max_mm': round(float(gs.max()), 3) + 0.0,
            'yatak_duzlugu_mm': round(float(gs.max() - gs.min()), 3) + 0.0}

    # Pencere ve difüzör cepleri: üst (tavan tarafı) kenarda, cebin üst yüzünden dış yüze düşey PC kalınlığı
    tilt = math.radians(p['CAM_TILT'])
    cu = np.array([0.0, math.sin(tilt), math.cos(tilt)])
    cs = np.array([0.0, math.cos(tilt), -math.sin(tilt)])          # yerel +y (aşağı-distal)
    plane_o = np.array(p['CAM_O'], float) - 1.6 * cu

    def bond_gap(cx, cy, w, h, r, ax, ay):
        """Pencere/difüzör yapışma bandında (parça − açıklık) iç düzlemin 0,05 mm altından optik eksen boyunca
        kabuğa uzaklık: 0 ise parça düzleme değiyor."""
        pts = []
        for lx in np.linspace(-w / 2 + 0.05, w / 2 - 0.05, 23):
            for ly in np.linspace(-h / 2 + 0.05, h / 2 - 0.05, 23):
                qx, qy = max(abs(lx) - (w / 2 - r), 0.0), max(abs(ly) - (h / 2 - r), 0.0)
                if qx * qx + qy * qy > (r - 0.05) ** 2:
                    continue                                   # yuvarlak köşenin dışında
                if abs(cx + lx - ax[0]) < ax[1] / 2 + 0.05 and abs(cy + ly - ay[0]) < ay[1] / 2 + 0.05:
                    continue                                   # açıklığın içinde
                pts.append(plane_o + (cx + lx) * np.array([1.0, 0, 0]) + (cy + ly) * cs - 0.05 * cu)
        o = np.array(pts)
        d = ray_first_hit(np, both, o, np.tile(cu, (len(o), 1))) - 0.05
        return len(o), round(float(d.min()), 4) + 0.0, round(float(d.max()), 4) + 0.0

    def pocket_roof(cx, cy, w, h, r):
        pts = [(lx, ly) for lx, ly in _rrect_outline(np, w + 0.1, h + 0.1, r + 0.05) if ly < 0]
        o = np.array([plane_o + (cx + lx) * np.array([1.0, 0, 0]) + (cy + ly) * cs + 0.002 * cu for lx, ly in pts])
        return round(float(ray_first_hit(np, ext.triangles, o, np.tile(up, (len(o), 1))).min()), 3)

    window = {'acik_x_mm': 4.0, 'acik_y_mm': 4.0, 'parca_x_mm': p['WIN_W'], 'parca_y_mm': p['WIN_H'],
              'parca_r_mm': p['WIN_R'],
              'bant_mm': {'sol': round((p['WIN_W'] - 4.0) / 2, 3), 'sağ': round((p['WIN_W'] - 4.0) / 2, 3),
                          'üst': round((p['WIN_H'] - 4.0) / 2, 3), 'alt': round((p['WIN_H'] - 4.0) / 2, 3)},
              'cep_ustu_tavan_mm': pocket_roof(0.0, 0.0, p['WIN_W'], p['WIN_H'], p['WIN_R'])}
    n, g0, g1 = bond_gap(0.0, 0.0, p['WIN_W'], p['WIN_H'], p['WIN_R'], (0.0, 4.0), (0.0, 4.0))
    window.update(temas_nokta=n, temas_boslugu_min_mm=g0, temas_boslugu_max_mm=g1)
    dy0, dy1 = p['LED_DIF_Y']
    diffuser = {'acik_x_mm': p['LED_AP_W'], 'acik_y_mm': p['LED_AP_H'], 'parca_x_mm': p['LED_DIF_W'],
                'parca_y_mm': round(dy1 - dy0, 3), 'parca_r_mm': p['LED_DIF_R'],
                'bant_mm': {'sol': round((p['LED_DIF_W'] - p['LED_AP_W']) / 2, 3),
                            'sağ': round((p['LED_DIF_W'] - p['LED_AP_W']) / 2, 3),
                            'üst': round(-p['LED_AP_H'] / 2 - dy0, 3), 'alt': round(dy1 - p['LED_AP_H'] / 2, 3)},
                'cep_ustu_tavan_mm': pocket_roof(p['LED_X'], (dy0 + dy1) / 2, p['LED_DIF_W'], dy1 - dy0, p['LED_DIF_R'])}
    n, g0, g1 = bond_gap(p['LED_X'], (dy0 + dy1) / 2, p['LED_DIF_W'], dy1 - dy0, p['LED_DIF_R'],
                         (p['LED_X'], p['LED_AP_W']), (0.0, p['LED_AP_H']))
    diffuser.update(temas_nokta=n, temas_boslugu_min_mm=g0, temas_boslugu_max_mm=g1)

    # Ek yeri: taban üst yüzünde, R_REF eksenine R_REF + SPLIT uzaklıkta, dışa bakan yüzler
    rs = p['R_REF'] + p['SPLIT']
    c = base.triangles_center
    rad = np.stack([c[:, 0], np.zeros(len(c)), c[:, 2] + p['R_REF']], 1)
    rr = np.linalg.norm(rad, axis=1)
    nrm = base.face_normals
    on = (np.abs(rr - rs) < 0.02) & ((nrm * rad).sum(1) / rr > 0.98)
    psa_area = float(base.area_faces[on].sum())
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    ring2 = unary_union([Polygon(t[:, :2]) for t in base.triangles[on] if Polygon(t[:, :2]).area > 1e-9])
    ring2 = max(getattr(ring2, 'geoms', [ring2]), key=lambda gg: gg.area)
    outline = float(Polygon(ring2.exterior).area)       # dış kenarın çevrelediği alan (çekme kuvveti için üst sınır)
    perim = float(ring2.exterior.length)
    land = p['WALL'] - 0.01                             # dudak duvarın iç yüzünden 0,01 mm içeride başlar
    seam = {'bosluk_mm': p['SEAM'], 'bant_mm': round(land, 3), 'cevre_mm': round(perim, 1),
            'psa_alani_mm2': round(perim * land, 1),           # yalnız duvar halkası (en dar bant)
            'tum_yuz_alani_mm2': round(psa_area, 1),           # kayış yuvası takviyelerinin tepesi dahil
            'kapali_alan_mm2': round(outline, 1)}

    # Tuş açıklığı: yuvarlak köşeli dikdörtgen (KEY_W + 2·CLR) × (KEY_L + 2·CLR), r = 2,2 + CLR
    kw, kl, kc = p['KEY_W'] + 2 * p['KEY_CLR'], p['KEY_L'] + 2 * p['KEY_CLR'], p['KEY_CLR']
    kr = 2.2 + kc
    keys = {'bosluk_mm': kc, 'acik_alan_mm2': round(kw * kl - (4 - math.pi) * kr * kr, 3),
            'etek_t_mm': p['KEY_SKIN_T'], 'etek_bant_mm': p['SEAL_LAND']}
    island = {'acik_d_mm': p['ISL_OPEN'], 'ada_d_mm': p['ISL_D'],
              'bosluk_mm': round((p['ISL_OPEN'] - p['ISL_D']) / 2.0, 3),
              'zar_alani_mm2': round(math.pi * p['ISL_OPEN'] ** 2 / 4.0, 3),
              'koruk_t_mm': p['ISL_SEAL_T'],
              'korukte_disk_bandi_mm': round(p['ISL_D'] / 2 - p['ISL_SEAL_IN'], 3),
              'korukte_taban_bandi_mm': round(p['ISL_SEAL_OUT'] - p['ISL_OPEN'] / 2, 3)}
    pads = {'adet': len(p['POGO_XS']), 'ped_d_mm': p['PAD_D'], 'govde_d_mm': p['PAD_STEM_D'], 'delik': False}

    return {
        'beden': 'M', 'param': p,
        'kapalilik': {'tum_acikliklar_tikali_ic_bosluk_mm3': cav, 'kabuklar': sealed_comps,
                      'tum_kapaticilar_cizimde_ic_bosluk_mm3': cav_drawn, 'kapaticili_kabuklar': drawn_comps,
                      'aciklik_basina': per_plug},
        'speaker': speaker, 'mic': mic, 'vent': vent, 'seam': seam, 'keys': keys, 'island': island,
        'pads': pads, 'window': window, 'diffuser': diffuser,
    }


V85_PARAMS = ['USB_SAG', 'SW_LEV', 'SW_TRAVEL', 'PPG_WIN', 'MIC_HOLE_D', 'KCAP_D', 'KCAP_CLR', 'AX', 'DR',
              'DEV_WIN', 'MIC_TONGUE', 'L', 'W']


def measure_v85(openscad, env, work):
    from shapely.geometry import Polygon, box
    from shapely.ops import polylabel

    p = echo_params(openscad, env, V85_SCAD, V85_PARAMS, work)
    dw = p['DEV_WIN']
    tg = p['MIC_TONGUE']
    win = box(dw[0], dw[1], dw[2], dw[3]).difference(box(tg[0][0], tg[0][1], tg[1][0], tg[1][1]))
    win = max(getattr(win, 'geoms', [win]), key=lambda g: g.area)
    c = polylabel(win, tolerance=0.01)
    inscribed = 2.0 * win.exterior.distance(c)
    # Kapaktaki tambur kesiği y = −1 .. AX[1] + DR + 3; tambur AX[1] ± DR'yi kaplar → arkasında şerit
    strip = (p['AX'][1] + p['DR'] + 3.0) - (p['AX'][1] + p['DR'])
    return {'param': p, 'tambur_seridi_mm': round(strip, 3),
            'dev_pencere': {'en_mm': dw[2] - dw[0], 'boy_mm': dw[3] - dw[1], 'alan_mm2': round(win.area, 1),
                            'ic_teget_mm': round(inscribed, 2)}}


# ---------------------------------------------------------------- çıktı
def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def summary_lines(v84, v85):
    a = v84['sonuc']['cizildigi_haliyle']
    b = v84['sonuc']['gerekli_contalarla']
    yield f"v84 çizildiği hâliyle: {a['kod']}"
    yield f"v84 gerekli contalarla (üst sınır): {b['kod']}; belgesiz: {', '.join(b['desteklenmeyen'])}"
    yield f"v84 kapalılık: {v84['sonuc']['kapalilik']['aciklama']}"
    for k, v in v85['sonuc']['kapakli'].items():
        yield f"v85 PoC ({k}): {v['kod']}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--check', action='store_true', help='OpenSCAD\'siz: kayıtlı ölçüden yeniden hesapla ve karşılaştır')
    ap.add_argument('--jobs', type=int, default=min(12, os.cpu_count() or 2))
    ap.add_argument('--work', help='ara STL klasörü (varsayılan: geçici)')
    ap.add_argument('--reuse', action='store_true', help='--work içindeki hazır STL\'leri yeniden çizme (yalnız ölçüm değiştiyse)')
    args = ap.parse_args()

    if args.check:
        bad = []
        for path, fn in ((V84_OUT, evaluate_v84), (V85_OUT, evaluate_v85)):
            saved = json.loads(path.read_text(encoding='utf-8'))
            fresh = json.loads(json.dumps(fn(saved['geometri']), ensure_ascii=False))
            if (fresh != saved['sonuc'] or saved['varsayimlar'] != ASSUMPTIONS
                    or saved['parca_dayanimlari'] != PART_RATINGS):
                bad.append(str(path.relative_to(ROOT)))
        if bad:
            print('FARK: kayıtlı sonuç hesapla aynı değil: ' + ', '.join(bad))
            return 1
        for line in summary_lines(json.loads(V84_OUT.read_text()), json.loads(V85_OUT.read_text())):
            print(line)
        print('IP hesabı: kayıtlı sonuçlar hesapla aynı.')
        return 0

    openscad = resolve_openscad()
    env = openscad_env(openscad)
    tmp = None
    if args.work:
        work = Path(args.work)
        work.mkdir(parents=True, exist_ok=True)
    else:
        tmp = tempfile.TemporaryDirectory(prefix='rehber-ip-')
        work = Path(tmp.name)
    try:
        g84 = measure_v84(openscad, env, work, args.jobs, reuse=args.reuse and bool(args.work))
        g85 = measure_v85(openscad, env, work)
    finally:
        if tmp:
            tmp.cleanup()
    common = {'standart': 'IEC 60529', 'tarih': '2026-12-15',
              'uyari': 'Hesap ve geometri denetimidir; IP sınıfı yalnız deneyle kazanılır.',
              'varsayimlar': ASSUMPTIONS, 'parca_dayanimlari': PART_RATINGS}
    v84 = {'tasarim': 'v84-hissedilmez (M beden)', **common, 'geometri': g84, 'sonuc': evaluate_v84(g84)}
    v85 = {'tasarim': 'v85-poc-ses (PoC)', **common, 'geometri': g85, 'sonuc': evaluate_v85(g85)}
    v84 = json.loads(json.dumps(v84, ensure_ascii=False))
    v85 = json.loads(json.dumps(v85, ensure_ascii=False))
    write_json(V84_OUT, v84)
    write_json(V85_OUT, v85)
    for line in summary_lines(v84, v85):
        print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main())
