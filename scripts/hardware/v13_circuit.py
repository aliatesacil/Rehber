#!/usr/bin/env python3
"""v13 (modüllü saat): modüllerin arasındaki küçük devre. Her uç bağlı mı, teli çizilmiş mi, karta sığıyor mu, değerler tutuyor mu?

  python3 scripts/hardware/v13_circuit.py        kaydı denetler (ağ ve KiCad gerekmez)
Kayıt: hardware/v13-modullu/devre.json. Hesaptır; hiçbir parça lehimlenmedi, kartta denenmedi.
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_cost as cost  # noqa: E402
import v13_module_fit as fit  # noqa: E402

DATA = ROOT / 'hardware' / 'v13-modullu' / 'devre.json'
SMALL = ('ara_kart_1', 'ara_kart_2', 'kose_yeri', 'kabuk')     # teker teker alınan parçaların yerleri; 'modul' olanlar hazır kart
SPARE = 1                                                      # lehimde bozulan küçük parça için en az bu kadar yedek


def load(path=DATA):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def net_of(c):
    return {u: h for h, v in c['hatlar'].items() for u in v['uclar']}


def net_errors(c):
    """Her parçanın her ucu tam bir hatta; her hat en az iki uçlu; kısa devre yok."""
    every = [f'{n}.{u}' for n, p in c['parcalar'].items() for u in p['uclar']]
    used = Counter(u for h in c['hatlar'].values() for u in h['uclar'])
    out = [f'{u}: hiçbir hatta değil' for u in every if not used[u]] + [f'{u}: {k} hatta birden' for u, k in used.items() if k > 1]
    out += [f'{u}: böyle bir uç yok' for u in used if u not in every] + [f'{h}: tek uçlu hat' for h, v in c['hatlar'].items() if len(v['uclar']) < 2]
    at = net_of(c)
    out += [f'{n}: iki ucu aynı hatta' for n, p in c['parcalar'].items() if len(p['uclar']) == 2 and len({at.get(f'{n}.{u}', u) for u in p['uclar']}) == 1]
    return out


def wire_errors(c, d):
    """Hattın teli dizmede o adla çizilmiş mi; kartın kullanılan bacakları dizme ve yazılımla aynı mı?"""
    wires, out = d['kablolar'], []
    for h, v in c['hatlar'].items():
        out += [f"{h}: '{label}' teli dizme.json {cable} kablosunda yok" for cable, label in v['teller'].items() if label not in wires.get(cable, {}).get('teller', ())]
    pads = {u for u in c['parcalar']['U1']['uclar'] if u.startswith('D')}
    want = {fit.PADS[b['gpio']] for b in d['bacaklar'].values()}
    return out + [f'{p}: devre ile bacak tablosu ayrı' for p in sorted(pads ^ want)]


def _cell(q):
    """SOT-23'ün üç deliği bir karede mi, uçların dönüşü gerçek kılıftaki gibi mi (üstten bakınca 1 → 2 → 3 saat yönünün tersine)?"""
    (ax, ay), (bx, by), (cx, cy) = q
    square = abs(ax - bx) + abs(ay - by) == 1 and max(ax, bx, cx) - min(ax, bx, cx) == 1 and max(ay, by, cy) - min(ay, by, cy) == 1
    return square and (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0


def board_errors(c, d):
    out, y, at = [], c['yerlesim'], net_of(c)
    for card in ('ara_kart_1', 'ara_kart_2'):
        b, room, taken = y[card], d['parcalar'][card]['boyut'], Counter()
        parts = {n for n, p in c['parcalar'].items() if p['yer'] == card}
        out += [f'{card}: {n} yerleştirilmedi ya da fazla' for n in sorted(parts ^ set(b['parcalar']))]
        for n, holes in b['parcalar'].items():
            if n not in parts:
                continue
            for u, hole in zip(c['parcalar'][n]['uclar'], holes):
                if b['delikler'].get(f'{hole[0]},{hole[1]}') != at[f'{n}.{u}']:
                    out.append(f"{card}: {n}.{u} deliği {hole} {at[f'{n}.{u}']} hattında değil")
            if len(holes) == 2:
                if sum(abs(p - q) for p, q in zip(*holes)) != 1:
                    out.append(f'{card}: {n} yan yana olmayan iki deliğe konmuş')
                taken[frozenset(map(tuple, holes))] += 1
            else:
                if not _cell(holes):
                    out.append(f'{card}: {n} SOT-23 gibi oturmuyor')
                x, v = min(h[0] for h in holes), min(h[1] for h in holes)
                for side in (((x, v), (x + 1, v)), ((x + 1, v), (x + 1, v + 1)), ((x + 1, v + 1), (x, v + 1)), ((x, v + 1), (x, v))):
                    taken[frozenset(side)] += 1
        out += [f'{card}: {sorted(e)} arasına iki parça düşüyor' for e, k in taken.items() if k > 1]
        cut = [min(room[i], (b[k] - 1) * y['adim_mm'] + y['halka_mm']) for i, k in enumerate(('sutun', 'satir'))]
        rim = min((w - (b[k] - 1) * y['adim_mm'] - y['delik_mm']) / 2 for w, k in zip(cut, ('sutun', 'satir')))
        tall = y['kart_kalinligi_mm'] + y['parca_yuksekligi_mm'] + y['arka_tel_mm']
        if rim < 0.3:
            out.append(f'{card}: kenar deliğinin çevresinde {rim:.2f} mm bakır kalıyor (en az 0,3)')
        if tall > room[2]:
            out.append(f'{card}: yüksekliği {tall:.2f} mm, yeri {room[2]} mm')
    return out


def ohm(c, name):
    return c['parcalar'][name]['ohm']


def hole_table(c, card):
    """Kartın delikleri (Markdown), bakır yüzünden bakış: her delikte hattı ve ona lehimlenen uçlar. DEVRE.md bunu aynen taşır."""
    b, names = c['yerlesim'][card], {}
    for n, holes in b['parcalar'].items():
        for u, (x, y) in zip(c['parcalar'][n]['uclar'], holes):
            names.setdefault((x, y), []).append(f'{n}.{u}' if len(holes) == 3 or n.startswith('D') else n)
    out = ['| | ' + ' | '.join(str(x + 1) for x in range(b['sutun'])) + ' |', '|---|' + '---|' * b['sutun']]
    for y in reversed(range(b['satir'])):
        cells = [f"**{b['delikler'][f'{x},{y}']}** {' '.join(names.get((x, y), ()))}".strip() if f'{x},{y}' in b['delikler'] else '—' for x in range(b['sutun'])]
        out.append(f"| {'ABC'[y]} | " + ' | '.join(cells) + ' |')
    return '\n'.join(out)


def values(c):
    h = c['hesap']
    high, low_cell, full = h['vdd_v'] * h['voh_en_az_pay'], *h['pil_v']
    m, q, s, i, j = h['motor'], h['anahtar'], h['ses'], h['isik'], h['sarj']
    gate = lambda r: h['vdd_v'] * r / (r + h['ic_cekme_en_az_ohm'])  # noqa: E731
    lamp = lambda vf, pin: max(0.0, 1000 * (h['vdd_v'] - vf) / (ohm(c, 'R11') + pin))  # noqa: E731
    line = ohm(c, 'R4') + ohm(c, 'R5')

    def volts(top):                                            # hoparlörün tepe gerilimi; sesi bölücü sınırlar
        return min(full, s['tepe_v'] * ohm(c, 'R7') / (line + top + ohm(c, 'R7')) * s['modul_kazanci'])
    peak = [volts(t) for t in (ohm(c, 'R6'), s['secenek_ust_ohm'])]
    need = [1000 * u ** 2 / s['yuk_ohm'] / q['verim'] / low_cell for u in peak]      # D sınıfı: beslemeden çekilen tepe akım
    return {
        'motor_baz_ma': 1000 * (high - m['vbe_en_cok_v']) / ohm(c, 'R1'), 'motor_gereken_baz_ma': m['kalkis_ma'] / m['hfe_en_az'],
        'yukseltec_hatti_acilista_v': gate(ohm(c, 'R3')), 'hat_10k_olsaydi_v': gate(10000),
        'yukseltec_tepe_ma': need, 'yukseltec_baz_ma': 1000 * (high - m['vbe_en_cok_v']) / ohm(c, 'R2'),
        'kapaliyken_kacak_ma': 1000 * full / (line + ohm(c, 'R6') + ohm(c, 'R7')),
        'dusumun_sese_payi': q['dusum_v'] * ohm(c, 'R7') / (line + ohm(c, 'R6') + ohm(c, 'R7')) * s['modul_kazanci'] / peak[0],
        'raf_3v3_olsaydi_ma': h['wifi_tepe_ma'] + need[1] * low_cell / h['vdd_v'] + m['kalkis_ma'],
        'ses_w': [u ** 2 / 2 / s['yuk_ohm'] for u in peak], 'suzgec_khz': 1e-3 / (2 * math.pi * ohm(c, 'R4') * c['parcalar']['C1']['f']),
        'isik_ma': (lamp(i['vf_v'][2], i['bacak_ohm'][1]), lamp(i['vf_v'][1], sum(i['bacak_ohm']) / 2), lamp(i['vf_v'][0], i['bacak_ohm'][0])),
        'isik_en_cok_vf': h['vdd_v'] - i['is_gorur_ma'] / 1000 * (ohm(c, 'R11') + i['bacak_ohm'][1]),
        'pil_bacak_v': full * ohm(c, 'R9') / (ohm(c, 'R8') + ohm(c, 'R9')), 'pil_bolucu_ua': 1e6 * full / (ohm(c, 'R8') + ohm(c, 'R9')),
        'sarj_ucta_en_az_v': j['dolu_v'] + j['sarj_pay_v'] + j['diyot_v']}


def value_errors(c, d):
    v, h, out = values(c), c['hesap'], []
    need = [
        (v['motor_baz_ma'] >= 2 * v['motor_gereken_baz_ma'], f"motor transistörü: baz {v['motor_baz_ma']:.2f} mA, en az {2 * v['motor_gereken_baz_ma']:.2f} gerekir"),
        (h['motor']['kalkis_ma'] <= h['motor']['diyot_ma'], 'motorun ters akımı diyotun sınırını aşıyor'),
        (v['yukseltec_hatti_acilista_v'] < h['anahtar']['acilma_v'], f"yükselteç anahtarı açılışta kapalı kalmaz: hat {v['yukseltec_hatti_acilista_v']:.2f} V"),
        (v['yukseltec_baz_ma'] >= 1.5 * max(v['yukseltec_tepe_ma']) / h['anahtar']['hfe_en_az'], f"yükselteç transistörü: baz {v['yukseltec_baz_ma']:.2f} mA, tepe {max(v['yukseltec_tepe_ma']):.0f} mA için az"),
        (v['kapaliyken_kacak_ma'] <= h['anahtar']['kacak_en_cok_ma'], f"yükselteç kapalıyken {v['kapaliyken_kacak_ma']:.2f} mA kaçıyor"),
        (c['hatlar']['YUKSELTEC_EKSI']['uclar'].count('R7.2') == 1 and 'U3.R' in c['hatlar']['YUKSELTEC_EKSI']['uclar'], 'ses bölücüsünün altı yükseltecin kendi eksisinde değil'),
        (max(v['ses_w']) <= h['ses']['hoparlor_en_cok_w'], f"hoparlöre {max(v['ses_w']):.2f} W gidiyor"),
        (v['isik_ma'][2] <= min(h['isik']['bacak_en_cok_ma'], h['isik']['led_en_cok_ma']), f"okuma ışığı {v['isik_ma'][2]:.0f} mA çekebilir"),
        (v['isik_ma'][1] >= h['isik']['is_gorur_ma'], f"okuma ışığı olağan LED'le {v['isik_ma'][1]:.1f} mA: sönük"),
        (v['pil_bacak_v'] < 3.0, 'pil ölçümü bacağın sınırını aşıyor'),
        (h['sarj']['akim_ma'] <= h['sarj']['diyot_en_cok_ma'] / 2, 'şarj diyotu küçük'),
        (ohm(c, 'R12') == d['istasyon_algisi']['seri_ohm'] and ohm(c, 'R13') == d['istasyon_algisi']['toprak_ohm'], 'istasyon algısının dirençleri dizme.json ile ayrı'),
        (c['hatlar']['PIL+']['uclar'].count('M1.+') == 1 and 'U3.VCC' in c['hatlar']['PIL+']['uclar'], 'motor ya da yükselteç pilden beslenmiyor'),
    ]
    return out + [text for ok, text in need if not ok]


def needed(c):
    return Counter(p['kod'] for p in c['parcalar'].values() if p['yer'] in SMALL)


def order_errors(c, money):
    """Devredeki her küçük parçanın bedel listesinde, yedeğiyle birlikte bir satırı var mı; listede devrede olmayan parça var mı?"""
    rows, need, out = Counter(), needed(c), []
    for r in money['kalemler']:
        for code, per in r.get('kodlar', {}).items():
            rows[code] += per * r['adet']
    extra = set(money.get('devre_disi_kodlar', ()))
    for code, k in need.items():
        if rows[code] < k + SPARE:
            out.append(f'{code}: {k} gerekir ({SPARE} yedekle {k + SPARE}), listede {rows[code]}')
    return out + [f'{code}: listede var, devrede yok' for code in rows if code not in need and code not in extra]


def errors(c=None, d=None, money=None):
    c, d, money = c or load(), d or fit.load(), money or cost.load()
    return net_errors(c) or wire_errors(c, d) + board_errors(c, d) + value_errors(c, d) + order_errors(c, money)


def report(c):
    v, h = values(c), c['hesap']
    return '\n'.join([
        f"Küçük parça: {sum(needed(c).values())} adet, {len(needed(c))} çeşit; hat: {len(c['hatlar'])}",
        f"Motor: baz {v['motor_baz_ma']:.2f} mA, gereken {v['motor_gereken_baz_ma']:.2f} mA",
        f"Yükselteç anahtarı: açılışta hat {v['yukseltec_hatti_acilista_v']:.2f} V (10 kΩ ile {v['hat_10k_olsaydi_v']:.2f}; transistör ≈{h['anahtar']['acilma_v']} V'ta açılmaya başlar); yükseltecin tepesi {v['yukseltec_tepe_ma'][0]:.0f} mA (4,7 kΩ ile {v['yukseltec_tepe_ma'][1]:.0f})",
        f"Yükselteç kapalıyken ses süzgecinden en çok {v['kapaliyken_kacak_ma']:.2f} mA kaçar; açıkken transistörün düşümü sesin en çok %{100 * v['dusumun_sese_payi']:.0f}'i kadar bozar",
        f"Besleme 3V3'ten olsaydı tepe {v['raf_3v3_olsaydi_ma']:.0f} mA, ucun sınırı {h['raf_3v3_en_cok_ma']} mA: bu yüzden pilden",
        f"Ses: hoparlöre {v['ses_w'][0]:.2f} W; R6 yerine 4,7 kΩ takılırsa {v['ses_w'][1]:.2f} W; süzgecin her katı {v['suzgec_khz']:.1f} kHz",
        f"Okuma ışığı: {v['isik_ma'][0]:.1f}–{v['isik_ma'][2]:.1f} mA, olağan {v['isik_ma'][1]:.1f}; gelen LED 4 mA'de en çok {v['isik_en_cok_vf']:.2f} V düşürmeli",
        f"Pil ölçümü: bacakta en çok {v['pil_bacak_v']:.2f} V; bölücü sürekli {v['pil_bolucu_ua']:.0f} µA çeker",
        f"Şarj: pil dolsun diye konnektörde, yük altında en az {v['sarj_ucta_en_az_v']:.2f} V gerekir",
        'Hesaptır; hiçbir parça lehimlenmedi, kartta denenmedi.'])


def main():
    c = load()
    bad = errors(c)
    for e in bad:
        print('HATA:', e)
    print(report(c))
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
