#!/usr/bin/env python3
"""v13 (sunulacak, hazır modüllü) saatin kasası ve sürgülü kamera kapağı.

  python3 scripts/hardware/v13_case.py            kaydı denetler (OpenSCAD gerekmez)
  .tools/placement-python/bin/python scripts/hardware/v13_case.py --cad    stl/ ile kasa-sonuc.json'u yeniden üretir
Bütün ölçüler hardware/v13-modullu/dizme.json'dadır: parça kutuları ve "kasa" bölümü. --cad OPENSCAD ve
PRUSA_SLICER ortam değişkenlerini ister (≈2 dk). Hiçbir şey basılmadı, hiçbir parça ölçülmedi.
"""
import hashlib
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_fit as fit  # noqa: E402
import v13_station as station  # noqa: E402
import v13_water as water  # noqa: E402

CASE = ROOT / 'hardware' / 'v13-modullu' / 'kasa'
SCAD, SIZES, DOCK, RESULT, STL = CASE / 'kasa.scad', CASE / 'olcu.scad', CASE / 'istasyon.scad', CASE / 'kasa-sonuc.json', CASE / 'stl'
PETG_INI = ROOT / 'mechanical' / 'v82-poc-dilimlenmis' / 'REHBER-PETG-0.4mm.ini'
ON_SHELL = ('xiao', 'kamera', 'tus_oku', 'tus_dur', 'hoparlor', 'yukseltec', 'motor', 'sarj', 'ara_kart_1')
ON_BACK = ('pil', 'isi_anahtari', 'sifirlama', 'ara_kart_2')
APART = ('led', 'ivme')                                 # kasa.scad'da biçimiyle çizilir
RESIN = {'ust-kabuk': 'shell', 'arka-kapak': 'back'}
PETG = {'kamera-kapagi-seti': 'cover_set', 'kapak-durdurucu': 'stop', 'tus-kalibi': 'mould'}      # sette dört deneme kapağı var, biri takılır
CHOSEN = {'kamera-kapagi': 'cover'}                     # ölçüler tutarsa takılacak olan; resimler ve denetim için
CAST = {'tus-zari-oku': 'mat_read', 'tus-zari-dur': 'mat_stop', 'pencere-kamera': 'window'}
PROBES = ('kabuk_arka', 'kabuk_parca', 'arka_parca', 'parca_anten', 'zar_parca', 'kablo', 'kayis', 'kapak_kapali', 'kapak_acik', 'kapak_yolu', 'gorus_acik',
          'gorus_kapali', 'yol_kabuk', 'yol_konnektor', 'yol_parca', 'yol_arka', 'kablo_anten', 'yol_kablo')
HOLDS = ('tutar_yukari', 'tutar_yan', 'tutar_on', 'tutar_arka', 'tutar_dil')      # boş çıkarsa kapak yuvasından çıkıyor ya da dil onu tutmuyor demektir
DOCKED = ('istasyon_acik', 'istasyon_kapali', 'istasyon_yolu')
# Baskı sınırları: jlc3dp.com SLA tasarım rehberi (25 Aralık 2026'da okundu; v14_case.py ile aynı)
LIMITS = {'duvar_mm': 0.8, 'kucuk_yer_mm': 0.5, 'delik_mm': 1.0, 'direk_mm': 1.0, 'birlesen_bosluk_mm': 0.2}
EPOXY_MPA = 5.0                                         # epoksinin kayma dayanımı: varsayım, ürün belgesiyle değiştirilir
HOLD_MIN_MM3 = {'tutar_dil': 0.05}                      # bundan azı, sondanın 0,02 mm'lik payıdır
HOLD_MM = 0.25                                          # kendi kuralımız: seçilen kapak en çok kalktığında bile dil bu kadar esnesin
MIC_CLEAR_MM = 0.3                                      # mikrofon deliğinin kenarı kapağın yolundan bu kadar uzak olsun
SOFT_EDGE_MM = 1.0                                      # kapakta ve durdurucuda elin değdiği, ≥80°'lik kenarların toplamı en çok bu kadar olabilir (çizim yuvarlaması)
LEAD_N, EASY_N = 22.2, (2.5, 5.0)                       # EN 301 549 V3.2.1 m. 8.4.2.2 ve notu (etsi.org; ISO 21542'yi anıyor)
ISO_DOT, ISO_BAR = {'cap': (0.8, 2.0), 'yukseklik': (0.4, 0.8)}, {'en': (0.8, 2.0), 'boy_kati': (5, 10), 'yukseklik': (0.4, 0.8)}   # ISO 24503:2011 Tablo 1 ve 2 (açık önizleme)


def _late(name):
    def change(d):
        order = d['montaj']['kabuk']
        order.append(order.pop(order.index(name)))
    return change


def _old_light(d):
    d['parcalar']['led']['kose'][1] = 18.9
    d['kablolar']['led_teli']['yol'] = [[53.4, 20.5, 7.5], [53.4, 20.5, 5.5]]


def _wires_through_usb(d):
    d['kablolar']['duvar_teli']['yol'] = [[35.4, 1.72, 3.2], [50.0, 1.72, 3.2], [50.0, 18.6, 3.2]]


def _edge_wires(axis, by):
    def change(d):
        for p in d['kablolar']['kenar_teli']['yol']:
            p[axis] += by
    return change


def _dock_wire_over_connector(d):
    d['kablolar']['istasyon_teli']['yol'] = [[50.6, 17.06, 2.1], [50.6, 17.06, 8.2], [52.6, 20.0, 8.2]]


# Bilinçli bozmalar: ölçü değişince denetim gerçekten hata veriyor mu? (kasa.scad değişkenleri ya da dizme.json'u değiştiren iş, bakılacak sonda, beklenen)
BREAKS = {
    'kapak yolu 3 mm kısa: açıkken görüşü keser': ({'SURGU_YOL': 8.6}, 'gorus_acik', 'dolu'),
    'kapak 3 mm geride kapanıyor: pencere tam örtülmez': ({'SURGU_KAPALI_ON': 51.6}, 'gorus_kapali', 'dolu'),
    'konnektörün burun yarığı 1 mm dar': ({'BURUN_PAYI': -1.0}, 'kabuk_parca', 'dolu'),
    'tırnak oluğa girmiyor: kapak yukarı çıkar': ({'SURGU_TIRNAK': [6.1, 1.3]}, 'tutar_yukari', 'bos'),
    'burun yukarı oyun kadar (ilk çizim): kapak kalkınca dil tutmaz': ({'SURGU_TIRNAK': [5.4, 0.8], 'DIL_BURNU': [0.9, 0.3, 40, 3]}, 'tutar_dil', 'bos'),
    'kulakların arası 20 mm: 22 mm kayış girmez': ({'KULAK_ARA': 20.0}, 'kayis', 'dolu'),
    'kamera penceresi takılmamış: su yolu açık': ({'LEAK': 1}, 'su', 'acik'),
    'konnektör DUR tuşundan sonra takılıyor: yolu kapalı': (_late('sarj'), 'yol_parca', 'dolu'),
    'anten yükselteç, motor ve küçük karttan sonra yapışıyor': (_late('anten'), 'yol_parca', 'dolu'),
    'LED konnektörün üstünde: bacakları metale iner': (_old_light, 'kablo', 'dolu'),
    'duvar tarafındaki teller USB yuvasının içinden': (_wires_through_usb, 'kablo', 'dolu'),
    'öbür kenarın telleri 0,2 mm yüksek: anten kablosuna dayanır': (_edge_wires(2, 0.2), 'kablo_anten', 'dolu'),
    'öbür kenarın telleri işlemcinin metal kapağının içinden': (_edge_wires(1, -1.5), 'kablo', 'dolu'),
    'istasyon algısının teli konnektörün üstünden: kart inerken takılır': (_dock_wire_over_connector, 'yol_kablo', 'dolu'),
    'pil teli kanalı açılmamış: tel arka kapağa batar': ({'KANAL_DERINLIGI': 0.01}, 'kablo', 'dolu'),
    'sensörün pimi deliğinden 1 mm kaçık: karta batar': ({'PIMLER': [[36.55, 21.2], [51.05, 21.2]]}, 'arka_parca', 'dolu'),
}


def broken_values(d, change):
    """BREAKS'teki değişikliği kasa.scad değişkenlerine çevirir."""
    if isinstance(change, dict):
        return change
    other = json.loads(json.dumps(d))
    change(other)
    good, bad = scad_values(d), scad_values(other)
    return {k: v for k, v in bad.items() if v != good[k]}


def case(d):
    return d['kasa']['olcu']


def thin_ok(d):
    """Bilerek ince bırakılan yerler (kutu): burada sınır 0,8 değil 0,5 mm."""
    k, (x, y, top) = case(d), lens(d)
    rt, r = top + k['mercek_halkasi'] + k['pencere_yuvasi'][1], k['surgu_kapali_on'] - k['surgu_boy']
    pocket = [r + k['dil_burnu'][0] + 0.3 - s for s in (0.0, k['surgu_yol'])]
    slit, end, low, high = (k['dil'][1] + k['dil_yarigi']) / 2, r + k['dil'][0], rt - 0.2, rt + 0.2 + k['surgu_et'] + 0.3
    cover_ = [((r - 0.1, y + m * slit - 0.75, low), (end + 0.4, y + m * slit + 0.75, high)) for m in (-1, 1)] + [((r - 0.1, y - slit, low), (r + 0.45, y + slit, high))]      # dilin yanındaki yarığın ve ucunun pahlı kenarı
    return {'ust-kabuk': [((x - 4.6, y - 4.6, top - 0.1), (x + 4.6, y + 4.6, top + 0.7)),      # merceğin dayandığı halka: 0,6 mm, üstünde pencere yapışık
                          ((min(pocket) - 1.3, y - 2.1, rt - k['sirt_tavan'] - 0.1), (max(pocket) + 1.3, y + 2.1, rt + 0.1))],     # dilin oturduğu iki çukurun dibi
            'kapak': cover_, 'kamera-kapagi': cover_}


def scad_values(d):
    """kasa.scad'ın bütün değişkenleri; tek kaynak dizme.json."""
    P = d['parcalar']
    one = lambda n: [P[n]['kose'], P[n]['boyut']]  # noqa: E731
    boxes = lambda n: [[b['kose'], b['boyut']] for b in (fit.antenna_boxes(d) if n == 'anten' else fit.bodies(P[n]))]  # noqa: E731
    cables = [(c, [list(fit.section(c)), bends(c)]) for n, c in d['kablolar'].items() if n != 'aciklama']
    coax = d['kablolar']['anten']
    v = {'ROOM': d['ic_mm'], 'WALL': d['duvar_mm'], 'LID': d['kapak_mm'], 'BACK': d['taban_mm']}
    v |= {k.upper(): x for k, x in case(d).items()}
    v |= {n.upper(): one(n) for n in (*ON_SHELL, *APART)}
    v |= {'ON_SHELL': [b for n in ON_SHELL for b in boxes(n)], 'ON_BACK': [b for n in ON_BACK for b in boxes(n)], 'LED_FLANS': 3.8,
          'OKU_CAP': P['tus_oku']['baslik_mm'][0], 'DUR_EN': P['tus_dur']['baslik_mm'],
          'SIRA': [boxes(n) for n in d['montaj']['kabuk']], 'GERIDE': next([d['montaj']['kabuk'].index(n), v] for n, v in d['montaj']['geride_iner_mm'].items()),
          'KAYIS_EN': station.load()['kayis']['en_mm'], 'KABLOLAR': [b for _, b in cables],
          'KABUK_KABLOLARI': [b for c, b in cables if c.get('yer') == 'kabuk'], 'ANTEN': boxes('anten'),
          'ANTEN_KABLOSU': next(b for c, b in cables if c is coax), 'ANTEN_ARALIK': coax['en_az_aralik_mm'], 'OBUR_KABLOLAR': [b for c, b in cables if c is not coax],
          'INEN_KABLOLAR': [b for c, b in cables if c.get('iner') == 'xiao']}
    return v


def bends(c):
    """Kablonun orta çizgisi, çizime yetecek kadar seyrek noktayla."""
    line = fit.route(c['yol'], c.get('en_az_yaricap_mm', 0.0), step=1.5)[0]
    keep = [line[0]]
    for a, b, c_ in zip(line, line[1:], line[2:]):
        u, v = [y - x for x, y in zip(a, b)], [y - x for x, y in zip(b, c_)]
        if math.dist([x / math.hypot(*u) for x in u], [x / math.hypot(*v) for x in v]) > 1e-6:
            keep.append(b)
    return keep + [line[-1]]


def num(v):
    if isinstance(v, (list, tuple)):
        return '[' + ', '.join(num(x) for x in v) + ']'
    return f'{round(float(v), 4):g}'


def sizes(d):
    return '// v13_case.py, dizme.json\'dan yazar; elle değiştirmeyin.\n' + '\n'.join(f'{k} = {num(v)};' for k, v in scad_values(d).items()) + '\n'


def fingerprint(d, ist):
    text = sizes(d) + SCAD.read_text(encoding='utf-8') + DOCK.read_text(encoding='utf-8') + station.fingerprint(ist, d)
    return hashlib.sha256(text.encode()).hexdigest()


def lens(d):
    p = d['parcalar']['kamera']
    return [p['kose'][i] + p['boyut'][i] / 2 for i in (0, 1)] + [p['kose'][2] + p['boyut'][2]]


def cone_r(d, z):
    k = case(d)
    return k['mercek_r'] + (z - lens(d)[2]) * math.tan(math.radians(k['gorus_derece'] / 2))


def cover(d):
    """Sürgünün yerleri ve tutma kuvveti. Kuvvet hesaptır: PETG'nin esnekliği ve sürtünmesi varsayım.

    Kapak sırtla oluk arasında yukarı aşağı oynar. Dil ancak burnu bu oyundan uzunsa esner; kuvvet, kapak en yukarıdayken (en az esneme) hesaplanır.
    Aralık: dört kapaktan seçilenin en çok oyunu, en ince dil ve en esnek plastik ile parmakla bastırılmış, en kalın dil ve en sert plastik."""
    k, h = case(d), d['kasa']['surgu_hesabi']
    x, y, top = lens(d)
    ridge = top + k['mercek_halkasi'] + k['pencere_yuvasi'][1]
    low, high = ridge + k['surgu_bosluk'], ridge + k['surgu_bosluk'] + k['surgu_et']
    shut, free = k['surgu_kapali_on'], k['surgu_kapali_on'] - k['surgu_yol']
    half = k['sirt_bas'] + k['surgu_bosluk'] + k['surgu_etek']
    length, width, thick = k['dil']
    back, nose, slope, _ = k['dil_burnu']
    arm, spread, reach = length - back, h['dil_payi_mm'], nose + k['surgu_bosluk']
    play, loose = play_mm(d, k['surgu_tirnak'][1]), max(r['oyun'] for r in cover_choice(d))
    t, mu = math.tan(math.radians(slope)), h['surtunme']

    def push(bend, e_mpa, thick_):
        return max(0.0, bend) * e_mpa * width * thick_ ** 3 / (4 * arm ** 3) * (mu + t) / (1 - mu * t)
    least = push(reach - loose, h['e_en_az_mpa'], thick - spread)
    grams = max([p['hacim_cm3'] for p in result().get('kapaklar', {}).values()], default=0.0) * h['yogunluk_g_cm3']
    return {'sirt_ustu_z': ridge, 'ust_z': high, 'y': (y - half, y + half), 'x_acik': (free - k['surgu_boy'], free), 'x_kapali': (shut - k['surgu_boy'], shut),
            'acikken_pay_mm': x - cone_r(d, high) - free, 'kapaliyken_pay_mm': min(shut - x - cone_r(d, low), half - cone_r(d, low)),
            'yarik_payi_mm': x - cone_r(d, low) - (shut - k['surgu_boy'] + length),
            'oyun_mm': play, 'en_cok_oyun_mm': loose, 'esneme_mm': reach - play, 'en_az_esneme_mm': reach - loose, 'en_cok_esneme_mm': reach,
            'itme_n': push(reach - play, h['e_mpa'], thick), 'itme_en_az_n': least, 'itme_en_cok_n': push(reach, h['e_mpa'], thick + spread),
            'gerinim': 3 * (thick + spread) * reach / (2 * arm ** 2), 'kutle_g': grams,
            'kendi_agirliginin_kati': least / (grams / 1000 * 9.81) if grams else 0.0, 'tirnak_mm': k['sirt_bas'] - k['surgu_tirnak'][0] - k['surgu_bosluk']}


def play_mm(d, tab, off=0.0):
    """Tırnağı `tab` mm olan kapağın bütün yukarı aşağı oyunu; off: iki baskının birlikte açtığı (+) ya da daralttığı (-) yer."""
    k = case(d)
    return k['sirt_boyun_h'] + k['surgu_tirnak'][0] - k['sirt_boyun'] - tab + off


def cover_choice(d, step=0.05):
    """İki baskının her sapmasında seçilecek kapak: rahat kayanların en sıkısı. Numara 1'den başlar, 0: hiçbiri sığmaz."""
    h, k = d['kasa']['surgu_hesabi'], case(d)
    n = round(sum(h['baski_payi_mm']) / step)
    rows = []
    for off in (i * step for i in range(-n, n + 1)):
        fits = [i for i, t in enumerate(k['tirnak_serisi']) if play_mm(d, t, off) >= h['kayma_payi_mm'] - 1e-9]
        i = max(fits, key=lambda i: k['tirnak_serisi'][i], default=None)
        play = play_mm(d, k['tirnak_serisi'][i] if fits else min(k['tirnak_serisi']), off)
        rows.append({'pay': off, 'kapak': i + 1 if fits else 0, 'oyun': play, 'esneme': k['dil_burnu'][1] + k['surgu_bosluk'] - play})
    return rows


def tunnel(d, tab):
    """Kapağın sırtı saran iç yüzü: kenarları sırta 0,2 mm; parmak girmez."""
    k, half = case(d), case(d)['sirt_bas'] + case(d)['surgu_bosluk'] + 0.01
    return lens(d)[1] - half, lens(d)[1] + half, cover(d)['ust_z'] - k['surgu_bosluk'] + play_mm(d, tab) / 2 - k['dil'][2] + 0.01


def keys(d):
    k, P = case(d), d['parcalar']
    grow = k['zar_halka'][0] + k['zar_bant']
    out = {}
    for n in ('tus_oku', 'tus_dur'):
        p = P[n]
        at = [p['kose'][i] + p['boyut'][i] / 2 for i in (0, 1)]
        out[n] = {'orta': at, 'yari': [s / 2 for s in p['baslik_mm']], 'zar_yari': [s / 2 + grow for s in p['baslik_mm']],
                  'su_iter_n': water.loads()['ice'] / 1000 * _area(p['baslik_mm'], 2 * k['zar_halka'][0], n == 'tus_oku')}
    a, b = out['tus_oku'], out['tus_dur']
    out['ara_mm'] = math.dist(a['orta'], b['orta'])
    # tuş kartının iki kenarı, 1 mm kalınlığı boyunca epoksiyle duvarlara yapışır; ucun zarın altına uzaklığı
    left, mid, low, high = k['tus_duvarlari']
    boards = {'tus_oku': [min(P['tus_oku']['kose'][1] + P['tus_oku']['boyut'][1], w[3]) - max(P['tus_oku']['kose'][1], w[1]) for w in (left, mid)],
              'tus_dur': [min(P['tus_dur']['kose'][0] + P['tus_dur']['boyut'][0], w[2]) - max(P['tus_dur']['kose'][0], w[0]) for w in (low, high)]}
    out['epoksi_mpa'] = max(LEAD_N / sum(v) for v in boards.values())
    out['uc_boslugu_mm'] = min(d['ic_mm'][2] - k['zar_et'] - P[n]['kose'][2] - P[n]['boyut'][2] for n in ('tus_oku', 'tus_dur'))
    return out


def _area(size, grow, round_):
    a, b = size[0] + grow, size[1] + grow
    return math.pi * a * b / 4 if round_ else a * b


def bands(d):
    """Suyu tutan yapışma eni, çizimden (mm). su.json'daki değer bundan büyük olamaz."""
    k = case(d)
    step = d['duvar_mm'] - k['dis_dudak'] - k['ek_boslugu']
    corner = k['kose_r'] - k['dis_dudak'] - k['ek_boslugu'] - 1 - math.sqrt(2) * (k['kose_r'] - d['duvar_mm'] - 1)
    return {'ek_yeri': corner + d['taban_mm'], 'kamera': k['pencere'][0] / 2 - k['mercek_deligi_r'], 'led': d['kapak_mm'] + k['led_kule'][1],
            'tus_oku': k['zar_bant'], 'tus_dur': k['zar_bant'], 'hoparlor': k['izgara_filmi'],
            'mikrofon': (k['mikrofon_filmi'][0] - k['mikrofon_delik']) / 2, 'sarj': d['duvar_mm'], '_basamak': step}


def design_errors(d, su, ist):
    """OpenSCAD gerekmeden, ölçülerden: tuşların işareti, kapağın görüşü, kuvveti, su yolu, istasyon, sensörün yönü."""
    out, k, c, key, b = [], case(d), cover(d), keys(d), bands(d)
    # tuşlar
    dot, bar = k['oku_nokta'], k['dur_cubuk']
    if not (ISO_DOT['cap'][0] <= dot[0] <= ISO_DOT['cap'][1] and ISO_DOT['yukseklik'][0] <= dot[1] <= ISO_DOT['yukseklik'][1]):
        out.append(f'OKU noktası {dot}: ISO 24503 Tablo 1 dışında')
    if not (ISO_BAR['en'][0] <= bar[0] <= ISO_BAR['en'][1] and ISO_BAR['boy_kati'][0] <= bar[1] / bar[0] <= ISO_BAR['boy_kati'][1]
            and ISO_BAR['yukseklik'][0] <= bar[2] <= ISO_BAR['yukseklik'][1]):
        out.append(f'DUR çubuğu {bar}: ISO 24503 Tablo 2 dışında')
    if k['oku_cukur'] <= 0 or k['dur_kabarik'] <= 0:
        out.append('OKU çukurda, DUR kabarık olmalı: elle ayrılmaz')
    force = [su['acikliklar'][n]['basma_kuvveti_n'] for n in ('tus_oku', 'tus_dur')]
    if max(force) > LEAD_N:
        out.append(f'tuş {max(force)} N ister (en çok {LEAD_N})')
    out += [f"{n}: su {key[n]['su_iter_n']:.2f} N ile basabilir" for n, f in zip(('tus_oku', 'tus_dur'), force) if key[n]['su_iter_n'] * water.KEY_MARGIN > f]
    if key['epoksi_mpa'] * 1.9 > EPOXY_MPA:
        out.append(f"tuş kartı {LEAD_N} N'luk zorlamada {key['epoksi_mpa']:.1f} MPa ile tutunuyor")
    if not 0 <= key['uc_boslugu_mm'] <= 0.2:
        out.append(f"tuşun ucu zara {key['uc_boslugu_mm']:.2f} mm (0–0,2 olmalı)")
    # kamera kapağı
    if c['acikken_pay_mm'] < 0.1:
        out.append(f"kamera kapağı açıkken görüş konisine {c['acikken_pay_mm']:.2f} mm")
    if c['kapaliyken_pay_mm'] < 0.5:
        out.append(f"kamera kapağı kapalıyken koniyi {c['kapaliyken_pay_mm']:.2f} mm payla örtüyor (en az 0,5)")
    if c['yarik_payi_mm'] < 0:
        out.append('kamera kapağının dil yarıkları görüş konisinin üstüne geliyor')
    if not EASY_N[0] <= c['itme_n'] <= EASY_N[1] or c['itme_en_cok_n'] > EASY_N[1]:
        out.append(f"kamera kapağı {c['itme_n']:.1f} N ile oynuyor, bastırılınca {c['itme_en_cok_n']:.1f} ({EASY_N[0]}–{EASY_N[1]} olmalı)")
    rows = cover_choice(d)
    if c['en_az_esneme_mm'] < HOLD_MM - 1e-9:
        out.append(f"seçilen kapak {c['en_cok_oyun_mm']:.2f} mm oynayabiliyor, dil en çok {c['en_cok_esneme_mm']:.2f} mm iniyor: dil onu tutmaz")
    if not all(r['kapak'] for r in rows) or k['surgu_bosluk'] < LIMITS['birlesen_bosluk_mm']:
        out.append(f"kamera kapağı: baskı {rows[0]['pay']:.2f} mm sıkı çıkarsa hiçbir kapak sığmaz")
    if k['tirnak_serisi'][rows[len(rows) // 2]['kapak'] - 1] != k['surgu_tirnak'][1]:
        out.append('çizilen kamera kapağı, ölçüler tutunca seçilecek olan değil')
    if k['dil_cukuru'] < c['en_cok_esneme_mm'] - 1e-9:
        out.append('kamera kapağının çukuru dilin burnundan sığ: yerine oturmaz')
    # açıkta mı kapalı mı: tırtık yalnız kapak kapalıyken ele gelmeli
    if not (c['x_acik'][0] < k['tirtik'][0] - k['tirtik'][3] and k['tirtik'][1] + k['tirtik'][3] < min(c['x_acik'][1], c['x_kapali'][0])) or k['tirtik'][4] < 0.3:
        out.append('tırtık yalnız kapak kapalıyken hissedilmiyor: kapağın durumu elle ayrılmaz')
    if k['tirtik'][5] < k['dil_burnu'][3] / 2 + 0.3:
        out.append('dilin burnu tırtığa takılır')
    if c['gerinim'] > d['kasa']['surgu_hesabi']['en_cok_gerinim']:
        out.append(f"kamera kapağının dili %{100 * c['gerinim']:.1f} esniyor")
    if c['tirnak_mm'] < 0.25:
        out.append(f"kamera kapağının tırnağı oluğa {c['tirnak_mm']:.2f} mm giriyor")
    if c['x_acik'][0] < k['durdurucu_x'][1] or c['x_kapali'][1] > k['on_durdurucu_x']:
        out.append('kamera kapağı durdurucuların arasına sığmıyor')
    r, (kx, ky) = k['oku_huni'][0] / 2, key['tus_oku']['orta']
    if ky - r - c['y'][1] < 2.0 or key['tus_dur']['orta'][1] - key['tus_dur']['yari'][1] - c['y'][1] < 2.0:
        out.append('kamera kapağı bir tuşa 2 mm\'den yakın geçiyor')
    if k['mercek_halkasi'] < LIMITS['kucuk_yer_mm']:
        out.append(f"merceğin dayandığı halka {k['mercek_halkasi']} mm")
    # mikrofon: delik modülün mikrofonunun üstünde, kapağın yolunun dışında
    mic, at = k['mikrofon'], d['kasa']['mikrofon_yeri']
    if math.dist(mic, at['xy']) > at['en_cok_kayma_mm']:
        out.append(f"mikrofon deliği modülün mikrofonundan {math.dist(mic, at['xy']):.1f} mm uzakta (en çok {at['en_cok_kayma_mm']})")
    if c['x_acik'][0] < mic[0] < c['x_kapali'][1] and mic[1] - k['mikrofon_delik'] / 2 - c['y'][1] < MIC_CLEAR_MM:
        out.append('mikrofon deliği kamera kapağının altında kalıyor')
    # kayış ve sensörün pimleri
    room = k['kulak_ara'] - ist['kayis']['en_mm']
    if not 0.3 <= room <= 1.5:
        out.append(f"kulakların arası {k['kulak_ara']} mm: {ist['kayis']['en_mm']:.0f} mm kayışa {room:.1f} mm pay (0,3–1,5 olmalı)")
    if not 0.4 <= k['ivme_delik_cap'] - 2 * k['ivme_pimi'][0] <= 0.8:
        out.append(f"hareket sensörünün pimi deliğe {k['ivme_delik_cap'] - 2 * k['ivme_pimi'][0]:.1f} mm payla giriyor (0,4–0,8 olmalı)")
    if k['kanal_derinligi'] > 0.4 or d['taban_mm'] - k['kanal_derinligi'] < LIMITS['duvar_mm']:
        out.append('pil teli kanalı derin: arka kapak zayıflar')
    # su
    for n, o in su['acikliklar'].items():
        if o['bant_mm'] > b[n] + 1e-6:
            out.append(f"{n}: su.json {o['bant_mm']} mm bant sayıyor, çizimde {b[n]:.2f} mm")
    if su['tus_zari_mm'] != k['zar_et'] or abs(su['acikliklar']['hoparlor']['delik_capi_mm'] - k['izgara'][0]) > 1e-6 \
            or su['acikliklar']['hoparlor']['arka_bosluk_mm'] > k['izgara_cebi'] or su['acikliklar']['mikrofon']['delik_capi_mm'] != k['mikrofon_delik']:
        out.append('su.json ile kasa ölçüleri ayrı')
    if min(k['mikrofon_delik'], k['mil_delik'], k['izgara'][0]) < LIMITS['delik_mm'] or 2 * k['ivme_pimi'][0] < LIMITS['direk_mm'] or k['ek_boslugu'] < LIMITS['birlesen_bosluk_mm']:
        out.append('delik, pim ya da boşluk baskı sınırının altında')
    # dizme.json'daki parça ile çizim: sensörün delikleri kartın içinde ve doğru kenarda
    p, y = d['parcalar']['ivme'], d['kasa']['ivme_yonu']
    for hole in k['ivme_delikleri']:
        if not all(p['kose'][i] + 1.5 <= hole[i] <= p['kose'][i] + p['boyut'][i] - 1.5 for i in (0, 1)):
            out.append('hareket sensörünün deliği kartın dışında')
        if hole[1] > p['kose'][1] + p['boyut'][1] / 2:
            out.append('hareket sensörünün delikleri başparmak kenarında olmalı: yoksa +Y dirseğe bakar')
    if (y['ele_dogru_cip_ekseni'], y['isaret'], y['kapaga_dogru_cip_ekseni']) != ('Y', 1, 'Z'):
        out.append('hareket sensörünün yönü yazılımdaki eksenlerden farklı (Config.h: REHBER_IMU_TOF_AXIS 1, SIGN 1)')
    return out + fit.layout_errors(d) + fit.battery_errors(d) + fit.cable_errors(d) + fit.assembly_errors(d) + water.errors(su, d) + station.errors(ist, d)


def cad_errors(r, d, ist):
    """Katı modelin kaydındaki hatalar."""
    if r.get('imza') != fingerprint(d, ist):
        return ['katı model eski: v13_case.py --cad ile yeniden üretin']
    out = []
    allowed = thin_ok(d)
    for n, p in [*r['parcalar'].items(), *((f'kapak {n}', p) for n, p in r['kapaklar'].items())]:
        if not p['kapali_ag'] or p['govde_sayisi'] != 1:
            out.append(f'{n}: kapalı tek gövde değil')
        for t, at in p.get('en_ince_mm', []):
            small = any(all(lo[i] <= at[i] <= hi[i] for i in range(3)) for lo, hi in allowed.get(n.split()[0], []))
            if t < LIMITS['kucuk_yer_mm' if small else 'duvar_mm'] - 0.005:
                out.append(f'{n}: {t} mm duvar, yer {at}')
    out += [f"kapak {n}: üstünde {p['nokta']} nokta var" for n, p in r['kapaklar'].items() if str(p['nokta']) != n]
    out += [f'{n}: {v} mm³' for n, v in r['cakisma_mm3'].items() if v > 0]
    out += [f"{n}: elin değdiği yerde {v} mm keskin kenar" for n, v in r['keskin_kenar_mm'].items() if v > SOFT_EDGE_MM]
    out += [f'{n}: kamera kapağını tutan bir şey yok' for n, v in r['tutma_mm3'].items() if v <= HOLD_MIN_MM3.get(n, 0.0)]
    if not r['su_yolu']['kapali']:
        out.append('su yolu açık: iç boşluk dışarıya bağlı')
    out += [f'bilinçli bozma yakalanmadı: {n}' for n, b in r['bilincli_bozma'].items() if not b['yakalandi']]
    if set(r['bilincli_bozma']) != set(BREAKS) or set(r['cakisma_mm3']) != set(PROBES) | set(DOCKED) or len(r['kapaklar']) != len(case(d)['tirnak_serisi']):
        out.append('kayıtta eksik denetim var')
    out += [f'{n}: dilimlenemedi' for n, s in r.get('dilimleme', {}).items() if not s.get('saat')]
    return out


def errors(r, d, su, ist):
    return design_errors(d, su, ist) + cad_errors(r, d, ist)


def result():
    return json.loads(RESULT.read_text(encoding='utf-8')) if RESULT.exists() else {}


# ---- katı model (OpenSCAD, trimesh)
def render(part, target, scad=SCAD, name='part', extra=None):
    args = [a for k, v in (extra or {}).items() for a in ('-D', f'{k}={num(v)}')]
    r = subprocess.run([os.environ.get('OPENSCAD', 'openscad'), '-o', str(target), '-D', f'{name}="{part}"', *args, str(scad)], capture_output=True, text=True, timeout=900)
    probe = part.startswith('probe_') or part in DOCKED
    # iki parça yalnız bir çizgide değerse kesişimin yüzeyi olmaz: hacim 0'dır. Yüzeyi varsa hacmi yine ölçülür.
    empty = 'Current top level object is empty' in r.stderr or (probe and ' Facets:          0' in r.stderr)
    said = '\n'.join(s for s in r.stderr.splitlines() if not (probe and '2-manifold' in s))
    if (r.returncode and not empty) or 'WARNING' in said or 'ERROR' in said:
        raise RuntimeError(f'{part}: {r.stderr[-600:]}')
    return None if empty else target


def surfaces(mesh):
    """Birbirine bağlı olmayan yüzeylerin işaretli hacimleri (mm³); iç boşluk eksi çıkar."""
    import numpy as np
    root = list(range(len(mesh.vertices)))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    for a, b, c in mesh.faces.tolist():
        root[find(a)] = root[find(b)] = find(c)
    tri = mesh.triangles
    each = (np.cross(tri[:, 0], tri[:, 1]) * tri[:, 2]).sum(1) / 6
    out = {}
    for f, v in zip(mesh.faces[:, 0].tolist(), each.tolist()):
        out[find(f)] = out.get(find(f), 0.0) + v
    return sorted(out.values())


def sealed(mesh, d):
    """İç boşluk dıştan ayrı bir yüzeyse su yolu kapalıdır; hacmi iç hacmin yarısından büyük olmalı."""
    inside = [-v for v in surfaces(mesh) if v < 0]
    return {'kapali': bool(inside and max(inside) > 0.3 * math.prod(d['ic_mm'])), 'ic_bosluk_cm3': round(max(inside, default=0.0) / 1000, 2)}


def sharp_mm(mesh, above, tunnel=None):
    """Elin değebildiği, 80°'den dik kenarların toplam boyu: verilen yükseklikten yukarıda, önü açık, sırtın 0,2 mm uzağındaki tünelin (y0, y1, z) dışında."""
    import numpy as np
    ends = mesh.vertices[mesh.face_adjacency_edges]
    mid, size = ends.mean(1), np.linalg.norm(ends[:, 0] - ends[:, 1], axis=1)
    out = mesh.face_normals[mesh.face_adjacency].sum(1)
    steep = (mesh.face_adjacency_angles > math.radians(80)) & mesh.face_adjacency_convex & (mid[:, 2] > above)
    if tunnel:
        steep &= ~((mid[:, 1] > tunnel[0]) & (mid[:, 1] < tunnel[1]) & (mid[:, 2] < tunnel[2]))
    a, e, f = mesh.triangles[:, 0], mesh.triangles[:, 1] - mesh.triangles[:, 0], mesh.triangles[:, 2] - mesh.triangles[:, 0]
    total = 0.0
    for m, n, length in zip(mid[steep], out[steep], size[steep]):       # kenardan dışarı ışın: önünde parçanın kendisi varsa el değmez
        n = n / np.linalg.norm(n)
        o, h = m + 1e-3 * n - a, np.cross(n, f)
        det = (e * h).sum(1)
        with np.errstate(all='ignore'):                                  # ışına koşut yüzler
            u, q = (o * h).sum(1) / det, np.cross(o, e)
            v, t = (q @ n) / det, (f * q).sum(1) / det
            hit = (abs(det) > 1e-12) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
        total += 0.0 if hit.any() else float(length)
    return total


def count_dots(mesh, d):
    """Kapağın üstündeki çukur noktaların sayısı, katı modelden: düz dipleri aynı derinliktedir."""
    k, top = case(d), mesh.bounds[1][2]
    low, deep = k['kapak_noktasi'][1:3]
    seen = []
    for at, up, area in zip(mesh.triangles_center, mesh.face_normals, mesh.area_faces):
        if up[2] > 0.99 and abs(at[2] - top + deep) < 0.02 and abs(at[1] - lens(d)[1] + k['kapak_noktasi'][5]) < low / 2 and area > 1e-4:
            if all(abs(at[0] - x) > low + 0.15 for x in seen) and at[0] < k['surgu_kapali_on'] - 8:      # sonrası parmağın tutunduğu üç çizgi
                seen.append(float(at[0]))
    return len(seen)


def slice_part(path, tmp):
    """PrusaSlicer, PoC'nin PETG ayarıyla: süre ve gram. Dilimleme basmak değildir."""
    tool, out = os.environ.get('PRUSA_SLICER'), Path(tmp) / (path.stem + '.gcode')
    if not tool:
        return None
    r = subprocess.run([tool, '--export-gcode', '--load', str(PETG_INI), '--support-material', '-o', str(out), str(path)], capture_output=True, text=True, timeout=600)
    if r.returncode or not out.exists():
        return {'hata': (r.stderr or r.stdout)[-300:]}
    text = out.read_text(encoding='utf-8', errors='replace')
    find = lambda key: next((line.split('=')[1].strip() for line in text.splitlines() if line.startswith(f'; {key}')), '')  # noqa: E731
    return {'saat': find('estimated printing time (normal mode)'), 'gram': round(float(find('total filament used [g]') or find('filament used [g]') or 0), 1)}


def cad(d, ist):
    import trimesh
    from v14_case import spread, thickness
    SIZES.write_text(sizes(d), encoding='utf-8')
    STL.mkdir(exist_ok=True)
    out = {'durum': 'ÇİZİM ve hesap. Hiçbir parça basılmadı; ölçüler parça gelince doğrulanacak.', 'imza': fingerprint(d, ist), 'parcalar': {}, 'kapaklar': {}, 'cakisma_mm3': {}, 'cakisma_yeri': {},
           'tutma_mm3': {}, 'keskin_kenar_mm': {}, 'su_yolu': {}, 'bilincli_bozma': {}, 'dilimleme': {}}
    dock = station.defines(ist, d)

    def volume(path):
        m = trimesh.load(path) if path else None
        return (abs(float(m.volume)), m) if m is not None and len(m.faces) else (0.0, None)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=12) as pool:
        made = {n: pool.submit(render, p, STL / f'{n}.stl') for n, p in {**RESIN, **PETG, **CHOSEN, **CAST}.items()}
        covers = {i + 1: pool.submit(render, f'cover_{i + 1}', Path(tmp) / f'kapak{i + 1}.stl') for i in range(len(case(d)['tirnak_serisi']))}
        probes = {p: pool.submit(render, f'probe_{p}', Path(tmp) / f'{p}.stl') for p in (*PROBES, *HOLDS, 'su')}
        probes |= {p: pool.submit(render, p, Path(tmp) / f'{p}.stl', DOCK, 'part13', dock) for p in DOCKED}
        broken = {n: pool.submit(render, f'probe_{p}', Path(tmp) / f'b{i}.stl', SCAD, 'part', broken_values(d, change)) for i, (n, (change, p, _)) in enumerate(BREAKS.items())}
        for p, job in probes.items():
            v, m = volume(job.result())
            if p == 'su':
                out['su_yolu'] = sealed(m, d)
            elif p in HOLDS:
                out['tutma_mm3'][p] = round(v, 3)
            else:
                out['cakisma_mm3'][p] = round(v, 3)
                if v > 0.0005:
                    out['cakisma_yeri'][p] = [[round(float(x), 2) for x in c] for c in m.bounds]
        for n, job in broken.items():
            (_, p, want), (v, m) = BREAKS[n], volume(job.result())
            leak = p == 'su' and not sealed(m, d)['kapali']
            out['bilincli_bozma'][n] = {'sonda': p, 'mm3': None if p == 'su' else round(v, 3), 'yakalandi': bool(leak if want == 'acik' else v > 0.001 if want == 'dolu' else v <= HOLD_MIN_MM3.get(p, 0.0))}

        def measured(m, thin=True):
            row = {'kapali_ag': bool(m.is_watertight and m.is_winding_consistent), 'govde_sayisi': len(surfaces(m)), 'hacim_cm3': round(float(m.volume) / 1000, 3),
                   'boy_mm': [round(float(v), 2) for v in m.extents]}
            return {**row, 'en_ince_mm': [[round(t, 2), at] for t, at in spread(thickness(m))]} if thin else row
        above = d['ic_mm'][2] + d['kapak_mm'] + 0.5
        for i, job in covers.items():
            m, tab = trimesh.load(job.result()), case(d)['tirnak_serisi'][i - 1]
            out['kapaklar'][str(i)] = {'tirnak_mm': tab, 'nokta': count_dots(m, d), **measured(m)}
            out['keskin_kenar_mm'][f'kapak {i}'] = round(sharp_mm(m, above, tunnel(d, tab)), 1)
        for n, job in made.items():
            m = trimesh.load(job.result())
            if n == 'kapak-durdurucu':
                out['keskin_kenar_mm'][n] = round(sharp_mm(m, above), 1)
            if n != 'kamera-kapagi-seti':                                    # sette dört ayrı gövde var; teker teker yukarıda ölçüldü
                out['parcalar'][n] = measured(m, n not in CAST)
        for n in (*RESIN, *PETG):
            s = slice_part(STL / f'{n}.stl', tmp)
            if s:
                out['dilimleme'][n] = s
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return out


def report(r, d, su, ist):
    o, c, key, far = fit.outer(d), cover(d), keys(d), fit.protrusion(d)
    lines = [f'HATA: {e}' for e in errors(r, d, su, ist)]
    lines += [f"Dış ölçü {o['uzunluk']:.1f} × {o['genislik']:.1f} × {o['kalinlik']:.1f} mm; kamera sırtında, kapağıyla {o['kamera_ustu']:.1f} mm "
              f"(sırt x {far['x'][0]:.1f}–{far['x'][1]:.1f}, y {far['y'][0]:.1f}–{far['y'][1]:.1f})",
              f"Kamera kapağı {c['itme_n']:.1f} N ile oynar (hesap); dil kalınlığı, plastik ve oyun birlikte {c['itme_en_az_n']:.1f}–{c['itme_en_cok_n']:.1f} N; "
              f"en gevşeğinde kendi ağırlığının ≈{c['kendi_agirliginin_kati']:.0f} katı",
              f"Kapağın oyunu {c['oyun_mm']:.2f} mm (doğru kapak seçilince en çok {c['en_cok_oyun_mm']:.2f}), dil {c['esneme_mm']:.2f} mm esner (en az {c['en_az_esneme_mm']:.2f}); en çok gerinim %{100 * c['gerinim']:.1f}",
              'Baskı sapmasına göre kapak: ' + ', '.join(f"{r['pay']:+.1f} mm → {r['kapak']}" for r in cover_choice(d, 0.1)),
              f"Görüş konisine pay: açıkken {c['acikken_pay_mm']:.2f}, kapalıyken örtme fazlası {c['kapaliyken_pay_mm']:.2f} mm",
              f"Tuş ortaları arası {key['ara_mm']:.1f} mm; {LEAD_N} N'luk zorlamada epoksi {key['epoksi_mpa']:.1f} MPa"]
    for n, p in r.get('parcalar', {}).items():
        lines.append(f"{n}: {p['boy_mm']} mm, {p['hacim_cm3']} cm³, en ince {[t for t, _ in p.get('en_ince_mm', [])][:4]}")
    lines += [f"Çakışma mm³: {r.get('cakisma_mm3')}", f"Su yolu: {r.get('su_yolu')}", f"Dilimleme: {r.get('dilimleme')}",
              'Bu bir çizim ve hesaptır; hiçbir parça basılmadı, ölçüler parça gelince doğrulanacak.']
    return '\n'.join(lines)


def main(argv):
    d, su, ist = fit.load(), water.load(), station.load()
    if '--cad' in argv and not os.environ.get('PRUSA_SLICER'):
        print('HATA: PRUSA_SLICER verilmedi; kayıttaki dilimleme silinirdi, hiçbir şey yazılmadı')
        return 1
    r = cad(d, ist) if '--cad' in argv else result()
    print(report(r, d, su, ist))
    return 1 if errors(r, d, su, ist) else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
