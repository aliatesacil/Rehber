#!/usr/bin/env python3
"""v84'te kartı gövdede tutan parçaların denemesi (FINAL_URUN.md, "Gövdenin bir sonraki düzeltmesi").

Üç şarj yayı kartı yukarı iter. Yayın çalışma boyu kart altı ile ped ucu arasında 1,40-1,70 mm'dir. Deneme: tabandan iki
kanca (kartın üst yüzünü tutar), tabandan dört dayanak, kapaktan iki baskı. Ana çizim değişmez.
Hesaplananlar: tek yönlü temaslarla kuvvet dengesi, yüksekliğin sapma zinciri, kancaların altındaki kart parçaları;
OpenSCAD ile yedi bedende komşularla çakışma ve kartın eğilerek yerine konması.

  .tools/placement-python/bin/python scripts/mechanical/v84_board_holder.py           ölçer, sonuc.json yazar (openscad PATH'te)
  .tools/placement-python/bin/python scripts/mechanical/v84_board_holder.py --check   OpenSCAD'siz: kayıt bugünkü girdilere mi ait?

Bu bir çizim hesabıdır: parça basılmadı, kuvvet ölçülmedi. ASSUMED sözlüğündeki değerler varsayımdır.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import functools
import itertools
import json
import math
import sys

import numpy as np

import v84_pad_tips as tips
from v84_pad_tips import body, budget

FOLDER = budget.SCAD.parent / 'kart-tutucu-denemesi'
TRIAL, RESULT = FOLDER / 'kart_tutucu84.scad', FOLDER / 'sonuc.json'
TEXT = TRIAL.read_text(encoding='utf-8')
AREAS = {k: tips.scad_value(TEXT, k) for k in ('KANCALAR', 'DAYANAKLAR', 'BASKILAR')}
HOOK_T, REST_GAP, POST_GAP = (tips.scad_value(TEXT, k) for k in ('KANCA_T', 'DAYANAK_BOSLUK', 'BASKI_BOSLUK'))
PCB = budget.geometry()['pcb']
TOP = PCB['z0'] + PCB['t']
SPRING_ROOM = 0.15                                      # mm: 1,55'in iki yanı (1,40-1,70)
ROOM = 0.20                                             # mm: kart parçaları ile tutucular arası, x ve y'de
AIR = 0.15                                              # mm: tutucular ile gövdedeki komşular arası, x ve y'de
SPEAKER = (2.6, 1.6, 8.1, 13.6)
ASSUMED = {
    'yay_n': (0.39, 1.00),                              # en azı üreticinin (1,70 mm'de); en çoğu varsayım, üretici vermiyor
    'bot_n': (0.0, 0.50),                               # mikrofon botu: 0,3 mm ezilme, 30 Shore A; 0 = tümüyle gevşemiş
    'sapma_mm': {
        'ped ucu': 0.05, 'kanca altı': 0.05, 'kart kalınlığı (%10)': 0.08,
        'taban ek yeri yüzü': 0.05, 'ek yeri bandı': 0.05, 'kapaktaki ayak': 0.10,
    },
}
CHAINS = {'taban': ('ped ucu', 'kanca altı', 'kart kalınlığı (%10)'),
          'kapak': ('ped ucu', 'taban ek yeri yüzü', 'ek yeri bandı', 'kapaktaki ayak', 'kart kalınlığı (%10)')}


# ---------------------------------------------------------------- kuvvet dengesi
@functools.lru_cache(maxsize=None)
def triples(rows):
    """Denge denklemleri [işaret, işaret·x, işaret·y] satırlarından en çok üçlü seçimler ve sözde tersleri."""
    m = np.array(rows, float)
    out = []
    for n in range(1, min(3, len(m)) + 1):
        pick = np.array(list(itertools.combinations(range(len(m)), n)))
        a = m[pick].transpose(0, 2, 1)                  # (seçim, 3 denklem, n kuvvet)
        out.append((pick, a, np.linalg.pinv(a)))
    return out


def balance(loads, contacts):
    """Yükler [((x, y), +yukarı N)], temaslar [(ad, (x, y), yön)]; yön -1: kartı yalnız aşağı iter, +1: yalnız yukarı.
    Denge varsa en çok üç temasla da vardır (Carathéodory): hepsi denenir, en büyük kuvveti en küçük olan {ad: N} döner; yoksa None."""
    want = -np.array([sum(n for _, n in loads), sum(p[0] * n for p, n in loads), sum(p[1] * n for p, n in loads)])
    best, least = None, math.inf
    for pick, a, inverse in triples(tuple((s, s * p[0], s * p[1]) for _, p, s in contacts)):
        force = inverse @ want
        good = (force > -1e-9).all(axis=1) & (np.abs(np.einsum('kij,kj->ki', a, force) - want).max(axis=1) < 1e-7)
        if good.any():
            k = np.flatnonzero(good)[force[good].max(axis=1).argmin()]
            if force[k].max() < least - 1e-9:
                best, least = (pick[k], force[k]), force[k].max()
    if best is None:
        return None
    out = {name: 0.0 for name, _, _ in contacts}
    for i, f in zip(*best):
        out[contacts[i][0]] += max(0.0, float(f))
    return out


def corners(k):
    return [(k[0], k[1]), (k[2], k[1]), (k[0], k[3]), (k[2], k[3])]


def on_board(k):
    """Alanın kartla örtüşen bölümü."""
    return [max(k[0], -PCB['x']), max(k[1], PCB['y0']), min(k[2], PCB['x']), min(k[3], PCB['y1'])]


def contacts(speaker, without=()):
    out = []
    for kind, key, sign in (('kanca', 'KANCALAR', -1), ('dayanak', 'DAYANAKLAR', 1), ('baski', 'BASKILAR', -1)):
        if kind not in without:
            out += [(f'{kind} {i}', p, sign) for i, k in enumerate(AREAS[key], 1) for p in corners(on_board(k))]
    return out + ([('hoparlör', p, -1) for p in corners(SPEAKER)] if speaker else [])


def spring_points():
    """Yayların kartı ittiği yer: pede değen uçlar (x, y)."""
    return [s['degme'] for s in budget.springs(budget.geometry())]


def cases(speaker, without=()):
    """Her yayın ve her botun en az ve en çok kuvvetiyle bütün birleşimler."""
    springs, boots = spring_points(), tips.scad_value(tips.MAIN_TEXT, 'MIC_XY')
    hold = contacts(speaker, without)
    rows = []
    for values in itertools.product(*[ASSUMED['yay_n']] * len(springs), *[ASSUMED['bot_n']] * len(boots)):
        loads = [(p, n) for p, n in zip(springs, values)] + [(tuple(p), -n) for p, n in zip(boots, values[len(springs):])]
        rows.append({'yuk': list(values), 'kuvvet': balance(loads, hold)})
    return rows


def hook_stress(newton, k):
    """Kancanın duvardaki kökünde eğilme gerilmesi (MPa); kuvvet kancanın ucunda sayılır (en kötü yer)."""
    wall = tips.scad_value(tips.MAIN_TEXT.replace('; FLOOR', ';\nFLOOR'), 'WALL')
    return 6 * newton * (k[3] - wall) / ((k[2] - k[0]) * HOOK_T ** 2)


# ---------------------------------------------------------------- yükseklik
def chain(kind):
    parts = {k: ASSUMED['sapma_mm'][k] for k in CHAINS[kind]}
    worst = round(sum(parts.values()), 3)
    return {'paylar_mm': parts, 'rss_mm': round(math.sqrt(sum(v * v for v in parts.values())), 4), 'en_kotu_mm': worst, 'en_kotu_sigar': worst <= SPRING_ROOM}


def play(speaker):
    """Bütün parçalar anma ölçüsündeyken boşluklar yüzünden yayların hizasında kart en çok ne kadar kalkabilir (mm, üç yay).
    Kart katı bir düzlemdir: kancalarda en çok 0, baskılarda en çok BASKI_BOSLUK, dayanaklarda en az -DAYANAK_BOSLUK.
    En büyük değer, üç temasın birden değdiği bir duruştadır; hepsi denenir."""
    hold = contacts(speaker)
    rows = np.array([(1.0, *p) for _, p, _ in hold])
    limit = np.array([-REST_GAP if s > 0 else POST_GAP if n.startswith('baski') else 0.0 for n, _, s in hold])
    sign = np.array([s for _, _, s in hold])
    pick = np.array(list(itertools.combinations(range(len(hold)), 3)))
    pick = pick[np.abs(np.linalg.det(rows[pick])) > 1e-9]
    planes = np.linalg.solve(rows[pick], limit[pick][..., None])[..., 0]
    planes = planes[((planes @ rows.T - limit) * sign > -1e-9).all(axis=1)]
    out = []
    for x, y in spring_points():
        if balance([((x, y), 1.0)], hold) is None:
            raise ValueError('kart serbest: temaslar yüksekliği sınırlamıyor')
        out.append(round(float((planes @ np.array([1.0, x, y])).max()), 3) + 0.0)
    return out


def slots():
    """Kartın üst ve alt temasları arasındaki aralık (mm)."""
    return {'kanca-dayanak': round(PCB['t'] + REST_GAP, 3), 'baskı-dayanak': round(PCB['t'] + REST_GAP + POST_GAP, 3)}


# ---------------------------------------------------------------- kart parçaları
def crowded(boxes=None):
    """Tutucuya x ve y'de ROOM'dan yakın duran parçalar: [(ref, tutucu)]; boşsa yerleşim uygundur."""
    if boxes is None:
        boxes = {r: b['kutu'] for r, b in body.boxes().items() if r != 'kart'}
    out = []
    for kind, key, top in (('kanca', 'KANCALAR', True), ('dayanak', 'DAYANAKLAR', False), ('baski', 'BASKILAR', True)):
        for i, k in enumerate(AREAS[key], 1):
            for ref, b in sorted(boxes.items()):
                same = b[2] >= TOP - 1e-6 if top else b[5] <= PCB['z0'] + 1e-6
                if same and b[0] < k[2] + ROOM - 1e-6 and b[3] > k[0] - ROOM + 1e-6 and b[1] < k[3] + ROOM - 1e-6 and b[4] > k[1] - ROOM + 1e-6:
                    out.append((ref, f'{kind} {i}'))
    return out


# ---------------------------------------------------------------- montaj
PIVOT = (PCB['y0'], TOP)                                # kartın dirsek kenarının üst köşesi (y, z)


def pose(angle, slide):
    """Kart `angle` derece eğik (kameraya bakan uç yukarıda), `slide` mm kameraya doğru; üst yüz kancanın iç kenarının altından geçer."""
    edge = max(k[3] for k in AREAS['KANCALAR'])
    drop = max(0.0, edge - PCB['y0'] - slide) * math.tan(math.radians(angle))
    return angle, slide, -drop - (0.01 if drop else 0.0)


POSES = [pose(5.0, s) for s in (1.2, 0.8, 0.4, 0.0)] + [pose(a, 0.0) for a in (3.5, 2.0, 1.0, 0.4)] + [(0.0, 0.0, 0.0)]


def moved(point, p):
    angle, slide, lift = p
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    y, z = point[1] - PIVOT[0], point[2] - PIVOT[1]
    return point[0], PIVOT[0] + slide + y * c - z * s, PIVOT[1] + lift + y * s + z * c


def top_at(y, p):
    """Eğik kartın üst yüzünün y'deki yüksekliği."""
    return PIVOT[1] + p[2] + (y - PIVOT[0] - p[1]) * math.tan(math.radians(p[0]))


def board_solids():
    """Montajda kartla birlikte hareket eden kutular; hoparlör kapağa yapışıktır, sayılmaz."""
    return '\n'.join(body.shape(r, body.grow(b['kutu'], -0.01)) for r, b in body.boxes().items() if r != 'LS1')


def posed(p):
    angle, slide, lift = p
    return (f'translate([0, {PIVOT[0] + slide:.4f}, {PIVOT[1] + lift:.4f}]) rotate([{angle:g}, 0, 0]) translate([0, {-PIVOT[0]:.4f}, {-PIVOT[1]:.4f}]) kartlik();')


# ---------------------------------------------------------------- OpenSCAD
def around(*own):
    """Tutucunun bağlı olmadığı bütün komşular."""
    skip = set(own) | {'sarj_yaylari'}                  # Rev A'nın yayları kart parçasıdır: crowded() bakar
    return ' '.join(code for name, code in body.neighbours().items() if name not in skip)


CHECKS = {                                              # ad -> tutucu; hepsi x ve y'de AIR kadar büyütülmüş
    'kancalar': ('kancalar();', ('taban_tepsisi',)),
    'dayanaklar': ('dayanaklar();', ('taban_tepsisi',)),
    'baskilar': ('baskilar();', ('ust_kapak', 'ek_yeri_bandi')),
}


def program(name):
    """Ölçülecek SCAD metni."""
    head = f'include <{TRIAL}>\n'
    if name in CHECKS:
        own, attached = CHECKS[name]
        return f'{head}PAY = {AIR};\nintersection() {{ {own} union() {{ {around(*attached)} }} }}\n'
    board_head = f'{head}module kartlik() {{ {board_solids()} }}\n'
    if name == 'montaj':
        poses = '\n'.join(posed(p) for p in POSES)
        still = 'base_part(); cells(); pads(); discs(); island_part(0); ppg_seal(); kancalar(); dayanaklar();'
        return f'{board_head}intersection() {{ union() {{ {poses} }} union() {{ {still} }} }}\n'
    if name == 'kanca_alcak':
        return f'{head}KANCA_KAYMA = {tips.BREAK};\nintersection() {{ kancalar(); pcb(); }}\n'
    if name == 'egmeden_montaj':
        return f'{board_head}intersection() {{ union() {{ {posed((0.0, 0.0, 0.5))} }} kancalar(); }}\n'
    raise KeyError(name)


JOBS = (*CHECKS, 'montaj', 'kanca_alcak', 'egmeden_montaj')


def measure_size(size, pool):
    jobs = {n: pool.submit(tips.solve, program(n), size, 'part="none"') for n in JOBS}
    jobs |= {n: pool.submit(tips.solve, TRIAL, size, f'part="{n}_tutuculu"') for n in ('taban', 'kapak')}
    got = {n: j.result() for n, j in jobs.items()}
    row = {'cakisma_mm3': {n: tips.volume(got[n]) for n in CHECKS}, 'montaj_mm3': tips.volume(got['montaj']),
           **{n: tips.solids(got[n])[1] for n in ('taban', 'kapak')},
           'sinama': {f'{n}_mm3': tips.volume(got[n]) for n in ('kanca_alcak', 'egmeden_montaj')}}
    print(size, json.dumps(row, ensure_ascii=False), flush=True)
    return row


# ---------------------------------------------------------------- kayıt
def inputs():
    return {'govde_sha256': body.sha(budget.SCAD.read_bytes()), 'ped_ucu_sha256': body.sha(tips.TRIAL.read_bytes()),
            'tutucu_sha256': body.sha(TRIAL.read_bytes()), 'kart_sha256': body.sha(json.dumps(body.measured(), sort_keys=True))}


def stale(record):
    """Kayıt ile bugünkü girdiler arasındaki farklar (boşsa güncel)."""
    out = [k for k, v in inputs().items() if record.get('girdi', {}).get(k) != v]
    return out + ([] if list(record.get('bedenler', {})) == list(budget.R_I) else ['bedenler'])


def calculated():
    """OpenSCAD istemeyen sonuçlar."""
    held = cases(speaker=False)
    peak = {}
    for row in held:
        for name, n in (row['kuvvet'] or {}).items():
            peak[name] = round(max(peak.get(name, 0.0), n), 2)
    return {'varsayim': ASSUMED, 'denge_hoparlorsuz': {'birlesim': len(held), 'tutulan': sum(r['kuvvet'] is not None for r in held), 'en_buyuk_temas_n': peak},
            'kanca_gerilmesi_mpa': [round(hook_stress(peak[f'kanca {i}'], k), 1) for i, k in enumerate(AREAS['KANCALAR'], 1)],
            'yaylarda_oynama_mm': {'hoparlörsüz': play(False), 'hoparlörle': play(True)},
            'yukseklik': {k: chain(k) for k in CHAINS}, 'yayin_payi_mm': SPRING_ROOM, 'araliklar_mm': slots(),
            'engelleyen_parcalar': [list(r) for r in crowded()]}


def assembly(size):
    return tips.volume(tips.solve(program('montaj'), size, 'part="none"'))


def board_again(record, again=assembly, jobs=7):
    """Yalnız kart yerleşimi değiştiyse montajı ve kart hesaplarını yeniler; gövde ya da deneme çizimi değiştiyse ValueError."""
    if [k for k in stale(record) if k != 'kart_sha256']:
        raise ValueError('gövde ya da deneme çizimi değişmiş: hepsi yeniden ölçülmeli')
    with ThreadPoolExecutor(jobs) as pool:
        got = dict(zip(record['bedenler'], pool.map(again, record['bedenler'])))
    return {**record, 'girdi': inputs(), **calculated(), 'bedenler': {s: {**row, 'montaj_mm3': got[s]} for s, row in record['bedenler'].items()}}


def save(data):
    RESULT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--check', action='store_true', help='OpenSCAD’siz: kayıt bugünkü çizime ve yerleşime mi ait')
    a.add_argument('--board', action='store_true', help='yalnız kart yerleşimi değiştiyse: montajı yeniden ölçer')
    a.add_argument('--jobs', type=int, default=6, help='aynı anda çalışan OpenSCAD sayısı')
    a.add_argument('--sizes', nargs='+', choices=list(budget.R_I), help='yalnız bu bedenler; kayıt yazılmaz')
    args = a.parse_args(argv)
    if args.check:
        old = stale(json.loads(RESULT.read_text(encoding='utf-8')) if RESULT.exists() else {})
        print('HATA: kayıt bugünkü girdilere ait değil: ' + ', '.join(old) if old else 'Kayıt güncel.')
        return int(bool(old))
    if args.board:
        save(board_again(json.loads(RESULT.read_text(encoding='utf-8')), jobs=args.jobs))
        return 0
    chosen = args.sizes or list(budget.R_I)
    with ThreadPoolExecutor(args.jobs) as pool, ThreadPoolExecutor(len(chosen)) as sizes:
        rows = dict(zip(chosen, sizes.map(lambda s: measure_size(s, pool), chosen)))
    if not args.sizes:
        data = {'durum': 'ÇİZİM HESABI: parça basılmadı, kart takılmadı, kuvvet ölçülmedi', 'girdi': inputs(), **calculated(), 'bedenler': rows}
        save(data)
    return 0


if __name__ == '__main__':
    sys.exit(main())
