#!/usr/bin/env python3
"""Modüllü saat: parça kutuları iç boşluğa sığıyor mu, bacak ve pil yetiyor mu? Kutu denetimidir; kasa çizimi değildir."""
import itertools
import json
import math
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / 'hardware' / 'v13-modullu' / 'dizme.json'
RTC = set(range(0, 22))
ADC1 = set(range(1, 11))
PADS = {1: 'D0', 2: 'D1', 3: 'D2', 4: 'D3', 5: 'D4', 6: 'D5', 43: 'D6', 44: 'D7', 7: 'D8', 8: 'D9', 9: 'D10'}      # Seeed'in bacak çizimi
WIRE_MM = 0.6                                           # 30 AWG ince tel, kılıfıyla en çok (varsayım)
RAIL_V, LOW_V, HIGH_V, PIN_MAX_V = 3.3, 0.25 * 3.3, 0.75 * 3.3, 3.6   # ESP32-S3 belgesi: giriş sınırları ve en çok gerilim


def load(path=DATA):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _gaps(a, b):
    """Her eksende iki kutu arası boşluk (eksi: örtüşme)."""
    return [max(a['kose'][i] - b['kose'][i] - b['boyut'][i], b['kose'][i] - a['kose'][i] - a['boyut'][i]) for i in range(3)]


def bodies(p):
    """Parçanın gerçek gövdeleri; yazılmamışsa tek kutusu."""
    return [{'kose': a, 'boyut': b} for a, b in p['govdeler']] if 'govdeler' in p else [p]


def part_gap(a, b):
    """İki parça arası boşluk: gövdelerin en yakın çifti (eksi: örtüşme)."""
    return min(max(_gaps(p, q)) for p in bodies(a) for q in bodies(b))


def layout_errors(d):
    out, parts, room = [], d['parcalar'], d['ic_mm']
    for name, p in parts.items():
        for i, axis in enumerate('xyz'):
            low, high = p['kose'][i], p['kose'][i] + p['boyut'][i]
            if low < -1e-9 or (high > room[i] + 1e-9 and not (axis == 'z' and p.get('kapaktan_cikar'))):
                out.append(f'{name} {axis} ekseninde disari tasiyor ({low:.1f}…{high:.1f}, iç {room[i]:.1f})')
    for (na, a), (nb, b) in itertools.combinations(parts.items(), 2):
        gap = part_gap(a, b)
        need = 0.0 if nb in a.get('temas', ()) or na in b.get('temas', ()) else d['en_az_aralik_mm']      # temas: bilerek yapışık
        if gap < need - 1e-9:
            out.append(f'{na} ile {nb} arası {gap:.2f} mm')
    return out


def cable_slack_mm(d):
    """Kabloda kalan pay: soket ağzından SD yuvasının üstüne çıkıp başın yakın kenarına varan en kısa yol."""
    c = d['kamera_kablosu']
    free = c['toplam_mm'] - c['bas_mm'] - c['sokete_giren_mm']
    (x0, z0), (x1, z1) = c['soket_agzi_xz_mm'], c['yuva_ustu_xz_mm']
    return free - math.hypot(x1 - x0, z1 - z0) - max(0.0, d['parcalar']['kamera']['kose'][0] - x1)


def route(points, radius=0.0, step=0.4):
    """Kablonun orta çizgisi: köşeler verilen yarıçapla döner. (noktalar, boy, sığmayan köşeler)"""
    def minus(a, b):
        return [x - y for x, y in zip(a, b)]

    def along(p, u, s):
        return [x + s * y for x, y in zip(p, u)]
    legs = [minus(b, a) for a, b in zip(points, points[1:])]
    size = [math.hypot(*v) for v in legs]
    unit = [[x / n for x in v] for v, n in zip(legs, size)]
    turn = [math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))) for a, b in zip(unit, unit[1:])]
    cut = [0.0] + [radius * math.tan(t / 2) for t in turn] + [0.0]
    tight = [i for i, n in enumerate(size) if cut[i] + cut[i + 1] > n + 1e-9]
    out, total = [points[0]], 0.0
    for i, n in enumerate(size):
        a, b = along(points[i], unit[i], cut[i]), along(points[i + 1], unit[i], -cut[i + 1])
        straight = math.dist(a, b)
        total += straight
        out += [along(a, unit[i], straight * k / max(1, math.ceil(straight / step))) for k in range(1, max(1, math.ceil(straight / step)) + 1)]
        if i < len(turn) and cut[i + 1] > 0:
            inward = minus(unit[i + 1], along([0, 0, 0], unit[i], math.cos(turn[i])))
            inward = [x / math.sin(turn[i]) for x in inward]
            total += radius * turn[i]
            steps = max(1, math.ceil(radius * turn[i] / step))
            for k in range(1, steps + 1):
                t = turn[i] * k / steps
                out.append(along(along(b, unit[i], radius * math.sin(t)), inward, radius * (1 - math.cos(t))))
    return out, total, tight


def section(c):
    """Kablo kutusunun x, y, z ölçüsü; iki sayı yazılmışsa yatay × düşey."""
    s = c['kesit_mm']
    return tuple(s) if len(s) == 3 else (s[0], s[0], s[1])


def cable_boxes(c):
    line = route(c['yol'], c.get('en_az_yaricap_mm', 0.0))[0]
    return [{'kose': [v - s / 2 for v, s in zip(p, section(c))], 'boyut': list(section(c))} for p in line]


def wire_room(c):
    """Yolun her parçasında kesite kaç ince tel sığar? Teller, parçanın uzandığı eksene dik iki ölçüye yan yana dizilir."""
    out = []
    for a, b in zip(c['yol'], c['yol'][1:]):
        along = max(range(3), key=lambda i: abs(b[i] - a[i]))
        out.append(math.prod(int(s / c.get('tel_mm', WIRE_MM) + 1e-6) for i, s in enumerate(section(c)) if i != along))
    return out


def pad_errors(d):
    """Kullanılan her deliğin çizilmiş bir teli var mı, o tel deliğin üstünden, kartın en çok 0,5 mm yukarısından geçiyor mu?"""
    holes, out = d['parcalar'].get('xiao', {}).get('delik_xy_mm'), []
    if not holes or 'kablolar' not in d:
        return out
    board = bodies(d['parcalar']['xiao'])[0]
    top = board['kose'][2] + board['boyut'][2]
    owner = {p: n for n, c in d['kablolar'].items() if n != 'aciklama' for p in c.get('pedler', ())}
    for pad in ('5V', 'GND', *(PADS[b['gpio']] for b in d['bacaklar'].values())):
        if pad not in owner:
            out.append(f'{pad}: teli çizilmedi')
        elif not any(all(b['kose'][i] - 1e-9 <= holes[pad][i] <= b['kose'][i] + b['boyut'][i] + 1e-9 for i in (0, 1)) and b['kose'][2] <= top + 0.5 for b in cable_boxes(d['kablolar'][owner[pad]])):
            out.append(f'{owner[pad]} kablosu: {pad} deliğinin üstünden geçmiyor')
    return out


def antenna_boxes(d):
    """Yapıştırılan anten: yan duvardaki yüzü ile tavana kıvrılan yüzü, 0,3 mm kalın sayılır."""
    a, (_, y, z) = d['anten'], d['ic_mm']
    (x0, x1), high, wide = a['x_mm'], a['duvardaki_yukseklik_mm'], a['boyut_mm'][1]
    return [{'kose': [x0, y - 0.3, z - high], 'boyut': [x1 - x0, 0.28, high - 0.02]},
            {'kose': [x0, y - wide + high, z - 0.3], 'boyut': [x1 - x0, wide - high - 0.02, 0.28]}]


def solids(d):
    """Kabloların değmemesi gerekenler: parçaların gövdeleri, arka kapağın çıtaları, tuş duvarları, anten."""
    k = d.get('kasa', {}).get('olcu', {})
    out = {n: bodies(p) for n, p in d['parcalar'].items()}
    out |= {n: [{'kose': [w[0], w[1], 0.0], 'boyut': [w[2] - w[0], w[3] - w[1], w[4]]}] for n, w in k.items() if n in ('pil_citasi', 'pil_takozu', 'reed_citasi', 'xiao_takozu')}
    if 'tus_duvarlari' in k:
        low = d['parcalar']['tus_oku']['kose'][2]
        out['tuş duvarları'] = [{'kose': [w[0], w[1], low], 'boyut': [w[2] - w[0], w[3] - w[1], d['ic_mm'][2] - low]} for w in k['tus_duvarlari']]
        out['anten gövdesi'] = antenna_boxes(d)
    return out


def cable_gaps(d):
    """{(kablo, parça): en yakın aralık, mm}; kablonun ucundan başladığı parça sayılmaz. Anten kablosu öbür tellerle de ölçülür: '<tel> (tel)'."""
    out, solid = {}, solids(d)
    wires = {f'{n} (tel)': cable_boxes(c) for n, c in d.get('kablolar', {}).items() if n not in ('aciklama', 'anten')}
    for name, c in d.get('kablolar', {}).items():
        if name != 'aciklama':
            laid = cable_boxes(c)
            near = solid | wires if name == 'anten' else solid
            out |= {(name, n): round(min(max(_gaps(b, q)) for b in laid for q in boxes), 4) for n, boxes in near.items() if n not in c.get('icinden', ())}
    return out


def cable_errors(d):
    """Kablolar kutu olarak: odanın içinde mi, bir parçaya, çıtaya ya da başka kabloya giriyor mu, boyu ve dönüşü yetiyor mu?"""
    out, room, k, gaps = pad_errors(d), d['ic_mm'], d.get('kasa', {}).get('olcu', {}), cable_gaps(d)
    every = {n: c for n, c in d.get('kablolar', {}).items() if n != 'aciklama'}
    laid = {n: cable_boxes(c) for n, c in every.items()}
    for name, c in every.items():
        _, length, tight = route(c['yol'], c.get('en_az_yaricap_mm', 0.0))
        if 'boy_mm' in c and abs(length - c['boy_mm']) > 0.5:
            out.append(f"{name} kablosu: yolu {length:.1f} mm, kablo {c['boy_mm']} mm")
        if tight:
            out.append(f"{name} kablosu: {c['en_az_yaricap_mm']} mm yarıçapla dönemiyor (yolun {tight[0] + 1}. parçası kısa)")
        if 'teller' in c and (len(c['teller']) != c['adet'] or min(wire_room(c)) < len(c['teller'])):
            out.append(f"{name} kablosu: {len(c['teller'])} tel yazılı (adet {c['adet']}), kesitinin en dar yerine {min(wire_room(c))} tel sığıyor")
        hits = set()
        for b in laid[name]:
            deep = any(b['kose'][0] >= q[0] - 1e-9 and b['kose'][1] >= q[1] - 1e-9 and b['kose'][0] + b['boyut'][0] <= q[2] + 1e-9
                       and b['kose'][1] + b['boyut'][1] <= q[3] + 1e-9 for q in k.get('kablo_kanali', []))
            low = [0.0, 0.0, -k.get('kanal_derinligi', 0.0) if deep else 0.0]
            if any(b['kose'][i] < low[i] - 1e-6 or b['kose'][i] + b['boyut'][i] > room[i] + 1e-6 for i in range(3)):
                hits.add('kasanın dışı')
            hits |= {n for n, other in laid.items() if n != name and n not in c.get('bulusur', ()) and name not in every[n].get('bulusur', ())
                     and any(max(_gaps(b, q)) < -1e-6 for q in other)}
        hits |= {n for (cable, n), gap in gaps.items() if cable == name and gap < -1e-6 and not n.endswith(' (tel)')}
        out += [f"{name} kablosu: {n} ile arası {gap:.2f} mm (en az {c['en_az_aralik_mm']})" for (cable, n), gap in gaps.items()
                if cable == name and -1e-6 <= gap < c.get('en_az_aralik_mm', 0.0)]
        out += [f'{name} kablosu: {n} ile çakışıyor' for n in sorted(hits)]
    return out


def out_of_case_mm(d):
    """Kart, anteni içeride yapışıkken arka ağızdan ne kadar dışarıda durabilir? Kablonun iki ucu arası düz çizgi."""
    c = d['kablolar']['anten']
    (x0, y0, _), (x1, y1, z1) = c['yol'][0], c['yol'][-1]
    return math.sqrt(max(0.0, c['boy_mm'] ** 2 - math.hypot(x1 - x0, y1 - y0) ** 2)) - z1 - d['taban_mm']


def assembly_errors(d):
    """Kabuğa giriş sırası: arkadan düz inen parça, önce takılmış olana değmemeli (kasa.scad'daki yol_parca'nın kutu hesabı)."""
    order, back, out, placed = d['montaj']['kabuk'], d['montaj']['geride_iner_mm'], [], []
    if 'anten' not in order:
        out.append('montaj: anten sırada yok')
    for name in order:
        boxes = antenna_boxes(d) if name == 'anten' else bodies(d['parcalar'][name])
        paths = [{'kose': [b['kose'][0] - back.get(name, 0.0), b['kose'][1], -99.0],
                  'boyut': [b['boyut'][0] + back.get(name, 0.0), b['boyut'][1], b['kose'][2] + b['boyut'][2] + 99.0]} for b in boxes]
        out += [f'montaj: {name} inerken önce takılan {n} parçasına değiyor' for n, there in placed
                if any(max(_gaps(p, q)) < -1e-6 for p in paths for q in there)]
        if name == 'xiao' and 'tus_duvarlari' in d.get('kasa', {}).get('olcu', {}):
            before = [*placed, ('tuş duvarları', solids(d)['tuş duvarları'])]
            for wire, c in d['kablolar'].items():                    # karta dışarıda lehimlenen teller onunla birlikte iner
                if wire != 'aciklama' and c.get('iner') == name:
                    down = [{'kose': [*b['kose'][:2], -99.0], 'boyut': [*b['boyut'][:2], b['kose'][2] + b['boyut'][2] + 99.0]} for b in cable_boxes(c)]
                    out += [f'montaj: {wire} kartla inerken önce takılan {n} parçasına değiyor' for n, there in before if any(max(_gaps(p, q)) < -1e-6 for p in down for q in there)]
        placed.append((name, boxes))
    if out_of_case_mm(d) < d['montaj']['disarida_en_az_mm']:
        out.append(f"montaj: anten yapışıkken kart ancak {out_of_case_mm(d):.0f} mm dışarıda durabiliyor (en az {d['montaj']['disarida_en_az_mm']:.0f}): kablosu dışarıda takılamaz")
    return out


def cable_cm3(d):
    return sum(route(c['yol'], c.get('en_az_yaricap_mm', 0.0))[1] * c['kesit_mm'][0] * c['kesit_mm'][-1] for n, c in d.get('kablolar', {}).items() if n != 'aciklama') / 1000


def free_cm3(d):
    """Parçalardan ve çizilen kablolardan kalan boşluk (çıtalar sayılmadı); kabuğun içindeki öbür ince teller buradan geçer."""
    inside = sum(math.prod(p['boyut'][:2]) * (min(p['kose'][2] + p['boyut'][2], d['ic_mm'][2]) - p['kose'][2]) for p in d['parcalar'].values())
    return (math.prod(d['ic_mm']) - inside) / 1000 - cable_cm3(d)


def pin_errors(d):
    out, seen = [], {}
    for name, p in d['bacaklar'].items():
        g = p['gpio']
        if g not in d['bos_gpio']:
            out.append(f'{name}: GPIO{g} boş değil')
        if g in seen:
            out.append(f'{name} ve {seen[g]} aynı bacakta')
        seen[g] = name
        need = p.get('gerekli')
        if need == 'rtc' and g not in RTC:
            out.append(f'{name}: GPIO{g} derin uykudan uyandıramaz')
        if need == 'adc1' and g not in ADC1:
            out.append(f'{name}: GPIO{g} ADC1 değil')
        if str(g) in d['cekili_gpio'] and p.get('bosta') != 'yuksek':
            out.append(f'{name}: GPIO{g} kartta 3,3 V\'a çekili, bu hat boşta düşük durmalı')
    return out


def dock_volts(d):
    """İstasyon algısı bacağında gerilim: istasyon dışında, istasyonda en az, istasyonda en çok (hesap)."""
    a, up = d['istasyon_algisi'], d['cekili_gpio'].get(str(d['bacaklar']['SARJ_VAR']['gpio']))
    pull = 1 / up if up else 0.0

    def volts(line, inner):
        series = 1 / a['seri_ohm'] if line else 0.0          # istasyon dışında uç açıktadır
        down = 1 / a['toprak_ohm'] + (1 / inner if inner else 0.0)
        return (line * series + RAIL_V * pull) / (series + pull + down)
    low, high = a['hat_v']
    return volts(0, None), volts(low, a['ic_direnc_en_az_ohm']), volts(high, None)   # açılışta iç direnç daha bağlı değildir


def dock_errors(d):
    out, low, high = dock_volts(d)
    return ([f'İstasyon dışında {out:.2f} V: "istasyonda değil" sınırı {LOW_V:.2f} V'] if out > LOW_V else []) + (
        [f'istasyonda {low:.2f} V: "istasyonda" sınırı {HIGH_V:.2f} V'] if low < HIGH_V else []) + (
        [f'istasyonda {high:.2f} V: bacak en çok {PIN_MAX_V} V kaldırır'] if high > PIN_MAX_V else [])


def battery_hours(d, arm=False):
    """Yalnız tasarım karşılaştırması: arada derin uyku (yazılımda yok) ya da arm: sensör + hafif uyku. Bugünkü yazılımın pil ömrü: v13_heat.battery."""
    g, out = d['guc'], {}
    for case in ('beklenen', 'kotu'):
        read = sum(ma * s for ma, s in g['okuma_ma_s'][case]) / 3600 * g['gunluk_okuma']
        idle = sum(g['kol_komutu']['ma'][case].values()) if arm else g['uyku_ma'][case]
        out[case] = g['pil_mah'] * g['kullanilir_pay'][case] / (idle * 24 + read) * 24
    return out


def antenna_gap_mm(d):
    """Yan duvardaki antenle en yakın metal parça arası (kıvrılan üst kenar sayılmadı)."""
    x0, x1 = d['anten']['x_mm']
    wall = d['ic_mm'][1]
    return min(wall - p['kose'][1] - p['boyut'][1] for p in d['parcalar'].values()
               if p.get('metal') and p['kose'][0] < x1 and p['kose'][0] + p['boyut'][0] > x0)


def swelling_mm(d):
    """Pilin üstünde, bant hariç kalan şişme payı."""
    p = d['parcalar']['pil']
    return p['boyut'][2] - p['hucre_kalinligi_mm'] - p['bant_mm']


def battery_errors(d):
    """Kendi kuralımız: hücre kalınlığının en az %10'u kadar şişme payı; ısı anahtarı pilin geniş yüzüne değer."""
    p, s, out = d['parcalar']['pil'], d['parcalar'].get('isi_anahtari'), []
    if swelling_mm(d) < 0.1 * p['hucre_kalinligi_mm'] - 1e-9:
        out.append(f"pil: şişme payı bant hariç {swelling_mm(d):.2f} mm (en az {0.1 * p['hucre_kalinligi_mm']:.2f})")
    if s is None:
        return out + ['pil: şarjı sıcakta kesen ısı anahtarı yok']
    over = [min(p['kose'][i] + p['boyut'][i], s['kose'][i] + s['boyut'][i]) - max(p['kose'][i], s['kose'][i]) for i in (0, 1)]
    if abs(s['kose'][2] - p['kose'][2] - p['boyut'][2]) > 0.05 or min(over) <= 0 or over[0] * over[1] < 0.8 * s['boyut'][0] * s['boyut'][1]:
        out.append('ısı anahtarı pilin üstüne yatmıyor')
    return out


def camera_top_mm(d):
    """Kamera başının üstündeki pencere ile kapalı kamera kapağının kalınlığı."""
    if 'kasa' not in d:
        return d['pencere_ve_payi_mm']
    k = d['kasa']['olcu']
    return k['mercek_halkasi'] + k['pencere_yuvasi'][1] + k['surgu_bosluk'] + k['surgu_et']


def protrusion(d):
    """Kapağın üstüne çıkanların yeri (iç eksen): kamera sırtı, üstündeki sürgü iki ucunda, durdurucu, ışığın ucu. Kasa çizilmemişse None."""
    if 'kasa' not in d:
        return None
    k, cam, led = d['kasa']['olcu'], d['parcalar']['kamera'], d['parcalar']['led']
    y, half = cam['kose'][1] + cam['boyut'][1] / 2, k['sirt_bas'] + k['surgu_bosluk'] + k['surgu_etek']
    tower = led['kose'][1] + led['boyut'][1] / 2 + (k['led_kule'][0] if k['led_kule'][1] > 0 else led['boyut'][1]) / 2
    return {'x': (min(k['durdurucu_x'][0], k['surgu_kapali_on'] - k['surgu_yol'] - k['surgu_boy']), max(k['sirt_x'][1], k['surgu_kapali_on'])),
            'y': (y - half, max(y + half, tower))}


def outer(d):
    x, y, z = d['ic_mm']
    w = d['duvar_mm']
    top = max(p['kose'][2] + p['boyut'][2] for n, p in d['parcalar'].items() if p.get('kapaktan_cikar') and (n == 'kamera' or 'kasa' not in d))
    return {'uzunluk': x + 2 * w, 'genislik': y + 2 * w, 'kalinlik': z + d['taban_mm'] + d['kapak_mm'],
            'kamera_ustu': d['taban_mm'] + top + camera_top_mm(d)}


def shell_cm3(d):
    o = outer(d)
    solid = o['uzunluk'] * o['genislik'] * o['kalinlik'] - math.prod(d['ic_mm'])
    bump = 12.5 * 16.5 * (o['kamera_ustu'] - o['kalinlik'])  # dolu sayıldı: üst sınır
    return (solid + bump) / 1000


def switch_window(cell_c, hold_c, tol_c):
    """Isı anahtarının uygun anma aralığı (büyük, en çok): payıyla hücre sınırını geçmeden açmalı, deneyde izin verilen sıcaklıkta açmamalı. Yoksa None."""
    low, high = hold_c + tol_c, cell_c - tol_c
    return (low, high) if high > low else None


def main():
    d = load()
    errors = layout_errors(d) + battery_errors(d) + cable_errors(d) + (assembly_errors(d) if 'montaj' in d else []) + pin_errors(d) + dock_errors(d)
    for e in errors:
        print('HATA:', e)
    print('İstasyon algısı: dışarıda {:.2f} V, istasyonda {:.2f}–{:.2f} V'.format(*dock_volts(d)))
    o, h = outer(d), battery_hours(d)
    print('Dış ölçü: {uzunluk:.1f} × {genislik:.1f} × {kalinlik:.1f} mm, kamera çıkıntısında {kamera_ustu:.1f} mm'.format(**o))
    print(f'Kabuk hacmi (kayış kulakları hariç): {shell_cm3(d):.1f} cm³')
    print(f'Kamera kablosunda pay: {cable_slack_mm(d):.1f} mm; anten–metal arası: {antenna_gap_mm(d):.1f} mm')
    if 'kablolar' in d:
        print(f"Kablolar: {cable_cm3(d):.2f} cm³ yer tutuyor, boş kalan {free_cm3(d):.1f} cm³; anten kablosunun yolu {route(d['kablolar']['anten']['yol'], 5.0)[1]:.1f} mm")
        near = {n: min((v, m) for (c, m), v in cable_gaps(d).items() if c == n) for n in d['kablolar'] if n != 'aciklama'}
        print('Kabloların en yakın olduğu yer: ' + ', '.join(f'{n} {v:.2f} mm ({m})' for n, (v, m) in near.items()))
        print(f'Anten yapışıkken kart arka ağızdan {out_of_case_mm(d):.0f} mm dışarıda durabilir')
    print(f"Pil hesabı, arada derin uyku olsaydı (yazılımda yok; bugünkü yazılım: v13_heat.py), günde {d['guc']['gunluk_okuma']} okuma: beklenen {h['beklenen']:.0f} saat, kötü {h['kotu']:.0f} saat")
    h = battery_hours(d, arm=True)
    print(f"Kol çevirme komutu hep açıkken: beklenen {h['beklenen']:.0f} saat, kötü {h['kotu']:.0f} saat")
    return 1 if errors or cable_slack_mm(d) < 0 else 0


if __name__ == '__main__':
    raise SystemExit(main())
