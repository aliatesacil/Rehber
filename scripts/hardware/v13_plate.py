#!/usr/bin/env python3
"""v13'ün arka kapağı: suyun ve parmağın altında ne kadar çöker, plastiğin gerilmesi ne olur? HESAP; hiçbir kapak basılmadı, zorlanmadı.

Kapak, iç boşluğun kenarından serbest oturan, kalınlığı yer yer değişen ince bir levhadır (tel kanalı ve hava cebi: dizme.json 'kasa'). Kenarı
gerçekte silikonla tutulur; serbest saymak çökmeyi ve ortadaki gerilmeyi büyütür, yani güvenli taraftır. Çözüm Ritz yöntemidir: çökme, sinüslerin
toplamı olarak aranır. Keskin iç köşede gerilmenin yığılması levha hesabında görünmez; üç kat pay bunun için de bırakıldı.

  python3 scripts/hardware/v13_plate.py            kaydı denetler
  python3 scripts/hardware/v13_plate.py --record   levha.json'u yeniden hesaplar (≈1 dk)
Yükler: 1 m soğuk su (v13_water.loads) ve arka kapağın herhangi bir yerine basan parmak (su.json 'parmak').
"""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
import hashlib
import json
import math
from operator import mul
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_fit as fit  # noqa: E402
import v13_water as water  # noqa: E402

OUT = water.DATA.with_name('levha.json')
NU = 0.35
TERMS = 26                                                # her yönde sinüs sayısı; 30 ile gerilme en çok %6 oynar
MARGIN = 3.0                                              # gerilme, reçinenin belgesindeki eğilme dayanımının üçte birini geçmesin


def thin_spots(d):
    """[(x0, y0, x1, y1, derinlik)]: arka kapağın içten oyulan yerleri."""
    k = d.get('kasa', {}).get('olcu', {})
    out = [(*w, k['kanal_derinligi']) for w in k.get('kablo_kanali', [])]
    return tuple(out + ([(*k['hava_cebi'], k['hava_cebi_derinligi'])] if k.get('hava_cebi') else []))


def _pairs(size, low, high, n):
    """∫sin·sin ve ∫cos·cos, [low, high] arasında, her terim çifti için."""
    p = math.pi / size
    f = lambda m: (high - low) if m == 0 else (math.sin(m * p * high) - math.sin(m * p * low)) / (m * p)      # noqa: E731  ∫cos(m p x)
    c = [f(m) for m in range(2 * n + 1)]
    return ([[(c[abs(i - j)] - c[i + j]) / 2 for j in range(1, n + 1)] for i in range(1, n + 1)],
            [[(c[abs(i - j)] + c[i + j]) / 2 for j in range(1, n + 1)] for i in range(1, n + 1)])


class Plate:
    """E = 1 MPa için çözülür: çökme E'ye bölünür, gerilme E'ye bağlı değildir. Uzunluk mm, basınç MPa, kuvvet N."""

    def __init__(self, a, b, thick, spots=(), n=TERMS):
        self.a, self.b, self.t0, self.spots, self.n = a, b, thick, spots, n
        self.p, self.q = [i * math.pi / a for i in range(1, n + 1)], [i * math.pi / b for i in range(1, n + 1)]
        xs = sorted({0.0, a, *(v for s in spots for v in (s[0], s[2]) if 0 < v < a)})
        ys = sorted({0.0, b, *(v for s in spots for v in (s[1], s[3]) if 0 < v < b)})
        size = n * n
        k = [[0.0] * (i + 1) for i in range(size)]
        for x0, x1 in zip(xs, xs[1:]):
            sx, cx = _pairs(a, x0, x1, n)
            for y0, y1 in zip(ys, ys[1:]):
                sy, cy = _pairs(b, y0, y1, n)
                e = self.rigidity((x0 + x1) / 2, (y0 + y1) / 2)
                for r in range(size):
                    i, j = divmod(r, n)
                    p2, q2, row = self.p[i] ** 2, self.q[j] ** 2, k[r]
                    for s in range(r + 1):
                        u, v = divmod(s, n)
                        p3, q3 = self.p[u] ** 2, self.q[v] ** 2
                        row[s] += e * ((p2 * p3 + q2 * q3 + NU * (p2 * q3 + q2 * p3)) * sx[i][u] * sy[j][v]
                                       + 2 * (1 - NU) * self.p[i] * self.p[u] * self.q[j] * self.q[v] * cx[i][u] * cy[j][v])
        for i, row in enumerate(k):                        # Cholesky
            for j in range(i + 1):
                v = row[j] - sum(map(mul, row[:j], k[j][:j]))
                row[j] = math.sqrt(v) if i == j else v / k[j][j]
        self.low = k

    def thickness(self, x, y):
        return self.t0 - max([s[4] for s in self.spots if s[0] <= x <= s[2] and s[1] <= y <= s[3]], default=0.0)

    def rigidity(self, x, y):
        return self.thickness(x, y) ** 3 / (12 * (1 - NU ** 2))

    def press(self, *loads):
        """loads: (x0, y0, x1, y1, MPa) dikdörtgenlere yayılmış yükler. Dönen: sinüslerin katsayıları."""
        n, f = self.n, [0.0] * (self.n ** 2)
        for x0, y0, x1, y1, q in loads:
            u = [(math.cos(p * x0) - math.cos(p * x1)) / p for p in self.p]
            v = [(math.cos(p * y0) - math.cos(p * y1)) / p for p in self.q]
            f = [w + q * u[r // n] * v[r % n] for r, w in enumerate(f)]
        for i, row in enumerate(self.low):
            f[i] = (f[i] - sum(map(mul, row[:i], f))) / row[i]
        for i in range(len(f) - 1, -1, -1):
            f[i] /= self.low[i][i]
            for j, v in enumerate(self.low[i][:i]):
                f[j] -= v * f[i]
        return f

    def _waves(self, x, y):
        return ([math.sin(p * x) for p in self.p], [math.cos(p * x) for p in self.p], [math.sin(q * y) for q in self.q], [math.cos(q * y) for q in self.q])

    def sag(self, c, x, y):
        """Çökme × E (mm · MPa)."""
        sx, _, sy, _ = self._waves(x, y)
        return sum(s * sum(map(mul, c[i * self.n:(i + 1) * self.n], sy)) for i, s in enumerate(sx))

    def stress(self, c, x, y):
        """Yüzeydeki en büyük asal gerilme, MPa."""
        sx, cx, sy, cy = self._waves(x, y)
        xx = yy = xy = 0.0
        for i, (s, o, p) in enumerate(zip(sx, cx, self.p)):
            row = c[i * self.n:(i + 1) * self.n]
            xx -= p * p * s * sum(map(mul, row, sy))
            yy -= s * sum(v * q * q * w for v, q, w in zip(row, self.q, sy))
            xy += p * o * sum(v * q * w for v, q, w in zip(row, self.q, cy))
        e = self.rigidity(x, y)
        mx, my, mt = e * (xx + NU * yy), e * (yy + NU * xx), e * (1 - NU) * xy
        return 6 * (abs(mx + my) / 2 + math.hypot((mx - my) / 2, mt)) / self.thickness(x, y) ** 2

    def points(self, step=1.0):
        """Izgara; ince yerlerin kenarına iki yandan yakın noktalar da eklenir."""
        def axis(size, ends):
            return sorted({step * i for i in range(1, int(size / step))} | {v + o for v in ends for o in (-0.02, 0.02) if 0 < v + o < size})
        return axis(self.a, [v for s in self.spots for v in (s[0], s[2])]), axis(self.b, [v for s in self.spots for v in (s[1], s[3])])

    def worst(self, c, step=1.0):
        """(en büyük çökme × E, en büyük gerilme, gerilmenin yeri)."""
        xs, ys = self.points(step)
        at = max(((self.stress(c, x, y), (round(x, 1), round(y, 1))) for x in xs for y in ys))
        return max(self.sag(c, x, y) for x in xs for y in ys), at[0], at[1]


@lru_cache(maxsize=16)
def plate(a, b, thick, spots, n=TERMS):
    return Plate(a, b, thick, spots, n)


def back(d, n=TERMS):
    return plate(d['ic_mm'][0], d['ic_mm'][1], d['taban_mm'], thin_spots(d), n)


def with_pocket(d, box, deep):
    """Denenen, çizilmeyen önlem: arka kapağın içinden box kadar yerde deep mm oyulsa (isi.json 'onlemler')."""
    k = d['kasa']['olcu'] | {'hava_cebi': box, 'hava_cebi_derinligi': deep}
    return d | {'kasa': d['kasa'] | {'olcu': k}}


def finger(su, a, b, x, y):
    """Parmağın bastığı alan, aynı alanlı bir kare; kapağın dışına taşmaz."""
    f = su['parmak']
    s = math.sqrt(f['alan_mm2']) / 2
    x, y = min(max(x, s), a - s), min(max(y, s), b - s)
    return x - s, y - s, x + s, y + s, f['kuvvet_n'] / f['alan_mm2']


def case(d, su, e_mpa, wet, at, n=TERMS, step=2.0):
    """Bir yük: wet, 1 m su var mı; at, parmağın yeri ya da None. en_dar_mm eksi ise bir kablo ya da parça ezilir."""
    a, b, _ = d['ic_mm']
    p = back(d, n)
    c = p.press(*([(0, 0, a, b, water.loads()['ice'] / 1000)] if wet else []), *([finger(su, a, b, *at)] if at else []))
    deep, stress, where = p.worst(c, step)
    lid = lambda q: water.lid_sag_mm(d, e_mpa, *q) if wet else 0.0      # noqa: E731
    narrow = min((room - p.sag(c, *q) / e_mpa - lid(q), ' / '.join(key)) for key, q, room in water.cable_rooms(d) + water.part_rooms(d))
    return {'cokme_mm': round(deep / e_mpa, 2), 'gerilme_mpa': round(stress, 1), 'yer': list(where), 'parmak': list(at) if at else None, 'en_dar_mm': round(narrow[0], 3), 'en_dar': narrow[1]}


def spots(d, step=3.0):
    a, b, _ = d['ic_mm']
    axis = lambda size: [5.0 + i * (size - 10) / round((size - 10) / step) for i in range(round((size - 10) / step) + 1)]      # noqa: E731
    return [(round(x, 2), round(y, 2)) for x in axis(a) for y in axis(b)]


def scan(d, su, e_mpa, wet, pool):
    """Parmak kapağın her yerinde denenir; en büyük gerilme ve en dar yer ayrı yerlerde çıkabilir."""
    rows = list(pool.map(partial(case, d, su, e_mpa, wet), spots(d), chunksize=4))
    tight, worst = min(rows, key=lambda r: r['en_dar_mm']), max(rows, key=lambda r: r['gerilme_mpa'])
    return worst | {k: tight[k] for k in ('en_dar_mm', 'en_dar')} | {'en_dar_parmak': tight['parmak'], 'ezilen_yer_payi': round(sum(r['en_dar_mm'] < 0 for r in rows) / len(rows), 2)}


def fingerprint(d, su, cut):
    code = Path(__file__).read_text(encoding='utf-8')
    return hashlib.sha256(json.dumps([d, su['govde'], su['parmak'], su['recineler'], cut, code], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def cuts():
    return json.loads(water.DATA.with_name('isi.json').read_text(encoding='utf-8'))['onlemler']['hava_cebi_denenen']


def result(d, su):
    cut, e = cuts(), su['govde']['e_mpa']
    out = {'durum': 'HESAP; hiçbir kapak basılmadı, zorlanmadı. Gerilme MPa, uzunluk mm', 'imza': fingerprint(d, su, cut), 'bugunku': {'su': case(d, su, e, True, None)}, 'hava_cebi': {}}
    with ProcessPoolExecutor() as pool:
        out['bugunku'] |= {'parmak': scan(d, su, e, False, pool), 'su_ve_parmak': scan(d, su, e, True, pool)}
        for deep in cut['derinlik_mm']:
            other, out['hava_cebi'][str(deep)] = with_pocket(d, cut['yer'], deep), {}
            for r in su['recineler']:
                if r['uygun']:
                    row = {'su': case(other, su, r['e_mpa'], True, None), 'parmak': scan(other, su, r['e_mpa'], False, pool)}
                    row['tutuyor'] = all(q['gerilme_mpa'] <= r['egilme_dayanimi_mpa'] / MARGIN and q['en_dar_mm'] >= 0 for q in (row['su'], row['parmak']))
                    out['hava_cebi'][str(deep)][r['ad']] = row
    return out


def errors(r, d, su):
    """Bugünkü arka kapak: su ve parmak ayrı ayrı."""
    if r.get('imza') != fingerprint(d, su, cuts()):
        return ['levha hesabı eski: v13_plate.py --record']
    out, g = [], su['govde']
    for name in ('su', 'parmak'):
        q = r['bugunku'][name]
        if q['gerilme_mpa'] > g['egilme_dayanimi_mpa'] / MARGIN:
            out.append(f"arka kapak ({name}): {q['gerilme_mpa']} MPa, dayanımın üçte biri {g['egilme_dayanimi_mpa'] / MARGIN:.1f}")
        if q['en_dar_mm'] < 0:
            out.append(f"arka kapak ({name}): {q['en_dar']} ezilir, {-q['en_dar_mm']:.2f} mm yer eksik")
    for x in su['recineler']:
        if x['uygun'] != (x['e_mpa'] >= g['e_mpa'] and (x['egilme_dayanimi_mpa'] or 0) >= g['egilme_dayanimi_mpa'] and x['deri']):
            out.append(f"{x['ad']}: 'uygun' yazısı değerleriyle uyuşmuyor")
    return out


def report(r, d, su):
    lines = [f'HATA: {e}' for e in errors(r, d, su)]
    lines += [f"Bugünkü arka kapak, {n}: {q['cokme_mm']} mm çöker, {q['gerilme_mpa']} MPa ({q['yer']}), en dar yer {q['en_dar_mm']} mm ({q['en_dar']})" for n, q in r['bugunku'].items()]
    for deep, rows in r['hava_cebi'].items():
        lines += [f"Hava cebi {deep} mm, {n}: su {q['su']['gerilme_mpa']}, parmak {q['parmak']['gerilme_mpa']} MPa; en dar {q['parmak']['en_dar_mm']} mm: {'tutuyor' if q['tutuyor'] else 'TUTMUYOR'}" for n, q in rows.items()]
    return '\n'.join(lines + ['Hesaptır; hiçbir kapak basılmadı.'])


def main(argv):
    d, su = fit.load(), water.load()
    if '--record' in argv:
        OUT.write_text(json.dumps(result(d, su), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    r = json.loads(OUT.read_text(encoding='utf-8'))
    print(report(r, d, su))
    return 1 if errors(r, d, su) else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
