#!/usr/bin/env python3
"""Modüllü saatin ısı hesabı: canlı bakışta ve şarjda bilek yüzü, pil ve kart kaç dereceye çıkar?

  python3 scripts/hardware/v13_heat.py            kaydı okur, tabloyu basar
  python3 scripts/hardware/v13_heat.py --record   isi-sonuc.json'u yeniden üretir (≈1 dk)
Yazılımın akımı değişince ya da ölçülünce yalnız isi.json'daki 'akimlar' değişir ("onceki" ve "bugunku" yazılım yan yana).
HESAPTIR, ölçüm değildir: dokuz düğümlü ısı ağı. Önce Seeed'in açık havadaki iki ölçümüne oturtulur, sonra aynı kart kasanın
içine konur. Girdiler hardware/v13-modullu/isi.json'da düşük, orta, yüksek; ölçüler dizme.json'da. Hesaba katılmayan: güneş,
derinin ısı sığası, kasadaki hava akımı, kartın üstündeki sıcaklık farkları.
"""
import hashlib
import json
import math
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_fit as fit  # noqa: E402

DATA, OUT = ROOT / 'hardware' / 'v13-modullu' / 'isi.json', ROOT / 'hardware' / 'v13-modullu' / 'isi-sonuc.json'
NODES = ('yonga', 'kart', 'arka_sicak', 'arka_kart', 'arka_pil', 'arka_sensor', 'pil', 'ust_kart', 'ust_pil')
ROOM, WRIST = 'oda', 'bilek'
AIR, CELL_V, USB_V, CU = 0.026, 3.8, 5.0, 390.0        # hava ve bakır W/mK
WIRE_M2, RAD = 5.07e-8, 5.0                            # 30 AWG telin kesiti; kasa içindeki ışıma, W/m²K
FACE = ('arka_sicak', 'arka_kart', 'arka_pil', 'arka_sensor')      # bileğe değen yüz


def load(path=DATA):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def modes(isi):
    """'akimlar'daki satırlar: {'canli.onceki': [düşük, orta, yüksek], ...}"""
    return {f'{k}.{soft}': v[soft] for k, v in isi['akimlar'].items() if k != 'aciklama' for soft in ('onceki', 'bugunku')}


def middle(isi):
    return {k: v['deger'][1] for k, v in isi['girdiler'].items()} | {k: v[1] for k, v in modes(isi).items()}


# ---- Seeed'in açık havadaki ölçümüne oturtma
def calibrate(isi, x):
    """(işlemci–kart direnci K/W, kart–hava iletkenliği W/K, kartın odadan farkı K). İki ölçüm iki bilinmeyeni verir; soğutucunun yüzeyi varsayımdır."""
    m = isi['acik_hava_deneyi']
    bare, cooled = m['soguyucusuz_c'] - m['oda_c'], m['soguyuculu_c'] - m['oda_c']
    s, f = x['sogutucu_orani'], x['yonga_payi']
    if bare <= cooled * (1 + s):
        raise ValueError('soğutucu bu kadar büyük olamaz: ölçüme oturmuyor')
    board = s * cooled * bare / (f * (bare - cooled * (1 + s)) + s * cooled)
    return (bare - board) / (f * x['deney_gucu_w']), x['deney_gucu_w'] / board, board


def open_air(isi, x, heatsink):
    """Oturtulan modelin açık hava deneyinde verdiği arka yüz sıcaklığı."""
    r, g, _ = calibrate(isi, x)
    p, f, s = x['deney_gucu_w'], x['yonga_payi'], x['sogutucu_orani'] * g if heatsink else 0.0
    # yonga: f·p = (Y−K)/r + s·Y;  kart: (1−f)·p + (Y−K)/r = g·K
    k = (p - s * f * p * r / (1 + s * r)) / (g + s / (1 + s * r))
    return isi['acik_hava_deneyi']['oda_c'] + (k + f * p * r) / (1 + s * r)


# ---- kasanın içi
def lateral(width_m, k, thick_m, h):
    """Reçinenin içinde yana giden ısı: genişlik × kalınlık × k / ısının yayıldığı boy."""
    return width_m * math.sqrt(k * thick_m * h)


def series(*g):
    return 1 / sum(1 / v for v in g)


def shape(d):
    """dizme.json'dan alanlar ve boşluklar (mm)."""
    p, (rx, ry, rz) = d['parcalar'], d['ic_mm']
    body = dict(zip(p['xiao']['govde_adlari'], p['xiao']['govdeler']))
    (bx, by, bz), (bw, bd, bh) = body['ana kart']
    (ex, ey, ez), (ew, ed, eh) = body['genişletme kartı']
    usb, cell, switch = body['USB-C yuvası'], p['pil'], p['isi_anahtari']
    split = (cell['kose'][0] + cell['boyut'][0] + bx) / 2
    w = d['duvar_mm']
    return {'kart': (bw, bd), 'kopuk': bz, 'taban': d['taban_mm'], 'kapak': d['kapak_mm'],
            # kartın kabuğa bakan yüzleri: (en, boy, aradaki hava). SD ve kamera yuvası üstteki boşluğun 1,6 mm'sini doldurur sayıldı
            'kabuga': [(bw, bh, by), (ew, eh, ey), (usb[1][1], usb[1][2], rx - usb[0][0] - usb[1][0]), (ew, ed, rz - ez - eh - 1.6)],
            'pil': (cell['boyut'][0], cell['boyut'][1]), 'pil_yan': (bd * bh, bx - cell['kose'][0] - cell['boyut'][0]),
            'anahtar': (ed * (eh + 1.0), ex - switch['kose'][0] - switch['boyut'][0]), 'pil_ustu': rz - cell['kose'][2] - cell['boyut'][2],
            'sensor': (rx - bx, ry - by - bd), 'bol': split,
            'ust_kart': (rx + w - split) * (ry + 2 * w) + (2 * (rx + w - split) + ry + 2 * w) * o_h(d),
            'ust_pil': (split + w) * (ry + 2 * w) + (2 * (split + w) + ry + 2 * w) * o_h(d), 'kesit': ry + 2 * w + 2 * o_h(d)}


def o_h(d):
    return d['ic_mm'][2] + d['taban_mm'] + d['kapak_mm']


def network(isi, d, x, worn, fix=()):
    """({(düğüm, düğüm ya da sınır): W/K}, {düğüm: J/K})"""
    s, (r, _, _) = shape(d), calibrate(isi, x)
    mm, k, air = 1e-3, x['recine_w_mk'], x['hava_yolu']
    down = x['bilek_h'] if worn else x['masa_h']
    under, back = s['kopuk'] * mm / x['kopuk_w_mk'], s['taban'] * mm
    board = s['kart'][0] * s['kart'][1] * 1e-6
    hot = x['sicak_alan_cm2'] * 1e-4
    layers = 1 / (under + back / k)
    rest = (board - hot) * layers                            # kartın işlemci dışındaki alanından arka kapağa, W/K
    if 'hava_cebi' in fix:                                  # arka kapağın içi kartın altında oyulur, dışı aynı kalır; kart cebin kenarına oturur
        cut = isi['onlemler']
        pocket, rim = cut['hava_cebi_mm'] * mm, max(0.0, board - max(hot, cut['hava_cebi_alani_mm'][0] * cut['hava_cebi_alani_mm'][1] * 1e-6))
        back -= pocket
        rest = rim * layers
        layers = 1 / (under + 1 / (AIR / pocket + RAD) + back / k)
        rest += (board - hot - rim) * layers
    cell, sensor = s['pil'][0] * s['pil'][1] * 1e-6, s['sensor'][0] * s['sensor'][1] * 1e-6
    wires = lambda n, long_mm: n * CU * WIRE_M2 / (long_mm * mm)      # noqa: E731
    gap = lambda a_mm2, g_mm: a_mm2 * 1e-6 * (AIR / (g_mm * mm) + RAD)  # noqa: E731
    side = lambda w_mm, h: lateral(w_mm * mm, k, back, h)              # noqa: E731
    spot = lambda a, b: a * b * 1e-6 * x['oda_h'] + lateral(2 * (a + b) * mm, k, s['kapak'] * mm, x['oda_h'])      # noqa: E731  ısı kabukta bu lekeden yayılır
    g = {('yonga', 'kart'): 1 / r,
         ('yonga', 'arka_sicak'): hot * layers, ('kart', 'arka_kart'): rest,
         ('arka_sicak', 'arka_kart'): side(4 * math.sqrt(hot) / mm, down + layers),
         ('arka_kart', 'arka_pil'): side(s['kart'][1], down + layers) / 2, ('arka_kart', 'arka_sensor'): side(s['kart'][0], down + layers) / 2,
         ('arka_kart', 'ust_kart'): side(s['kart'][0] + s['kart'][1], down + layers) / 2,
         ('kart', 'ust_kart'): air * (sum(series(gap(a * b, max(q, 0.1)), spot(a, b)) for a, b, q in s['kabuga']) + series(wires(7, 25), 2 * spot(12, 7))),
         ('kart', 'pil'): air * (gap(*s['pil_yan']) + gap(*s['anahtar']) + wires(2, 15)),
         ('kart', 'arka_sensor'): air * wires(4, 30),
         ('pil', 'arka_pil'): cell / (0.1 * mm / AIR + s['taban'] * mm / k), ('pil', 'ust_pil'): gap(cell * 1e6, s['pil_ustu'] / 2),
         ('ust_kart', 'ust_pil'): lateral(s['kesit'] * mm, k, s['kapak'] * mm, x['oda_h']) / 2,
         ('ust_kart', ROOM): s['ust_kart'] * 1e-6 * x['ust_etkin'] * x['oda_h'], ('ust_pil', ROOM): s['ust_pil'] * 1e-6 * x['ust_etkin'] * x['oda_h']}
    if 'folyo' in fix:
        g['yonga', 'ust_kart'] = x.get('folyo', isi['onlemler']['folyo_w_k']['deger'][1])
    out = WRIST if worn else ROOM
    for n, a in (('arka_sicak', hot), ('arka_kart', board - hot), ('arka_pil', cell), ('arka_sensor', sensor)):
        g[n, out] = a * down
    c, vol = x['isi_sigasi'], 1.2e3 * 1700                  # reçine J/m³K
    heat = {'yonga': 0.5, 'kart': 4.0 * 0.9, 'arka_sicak': hot * s['taban'] * mm * vol, 'arka_kart': (board - hot) * s['taban'] * mm * vol,
            'arka_pil': cell * s['taban'] * mm * vol, 'arka_sensor': sensor * s['taban'] * mm * vol + 1.0, 'pil': 10 * 1.1 + 2.0,
            'ust_kart': s['ust_kart'] * 1e-6 * s['kapak'] * mm * vol + 2.0, 'ust_pil': s['ust_pil'] * 1e-6 * s['kapak'] * mm * vol + 6.0}
    return g, {n: v * c for n, v in heat.items()}


def solve(a, b):
    """Gauss yok etme; a kare liste, b sütun listesi (çok sütunlu olabilir)."""
    n, m = len(a), [row[:] + right[:] for row, right in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda j: abs(m[j][i]))
        m[i], m[p] = m[p], m[i]
        m[i] = [v / m[i][i] for v in m[i]]
        for j in range(n):
            if j != i and m[j][i]:
                q = m[j][i]
                m[j] = [v - q * w for v, w in zip(m[j], m[i])]
    return [row[n:] for row in m]


def matrix(g):
    """Isı ağının matrisi: satır, düğümden çıkan ısı; sınır düğümleri sağ tarafa gider."""
    at, a = {n: i for i, n in enumerate(NODES)}, [[0.0] * len(NODES) for _ in NODES]
    edge = {ROOM: [0.0] * len(NODES), WRIST: [0.0] * len(NODES)}
    for (p, q), v in g.items():
        a[at[p]][at[p]] += v
        if q in at:
            a[at[q]][at[q]] += v
            a[at[p]][at[q]] -= v
            a[at[q]][at[p]] -= v
        else:
            edge[q][at[p]] += v
    return a, edge


def heat_in(x, board_w, cell_w=0.0):
    q = {'yonga': x['yonga_payi'] * board_w, 'kart': (1 - x['yonga_payi']) * board_w, 'pil': cell_w}
    return [q.get(n, 0.0) for n in NODES]


class Watch:
    """Bir girdi takımıyla kurulan saat; steady kararlı hâli, run zamanla ısınmayı verir."""
    STEP = 5.0

    def __init__(self, isi, d, x, room_c, worn, fix=()):
        self.x, self.g, self.c = x, *network(isi, d, x, worn, fix)
        a, edge = matrix(self.g)
        wrist = x['bilek_c']
        self.out = [edge[ROOM][i] * room_c + edge[WRIST][i] * wrist for i in range(len(NODES))]
        self.edge, self.room, self.wrist, self.a = edge, room_c, wrist, a
        n, size = [self.c[k] / self.STEP for k in NODES], len(NODES)
        eye = [[float(i == j) for j in range(size)] for i in range(size)]
        self.inv = solve([[a[i][j] + (n[i] if i == j else 0.0) for j in range(size)] for i in range(size)], eye)
        self.n = n

    def steady(self, board_w, cell_w=0.0):
        q = heat_in(self.x, board_w, cell_w)
        return [r[0] for r in solve(self.a, [[u + v] for u, v in zip(q, self.out)])]

    def run(self, t, seconds, board_w, cell_w=0.0):
        """Geri Euler, 5 saniyelik adım; her adımın sıcaklıkları."""
        q, path = heat_in(self.x, board_w, cell_w), []
        for _ in range(round(seconds / self.STEP)):
            b = [n * v + u + w for n, v, u, w in zip(self.n, t, q, self.out)]
            t = [sum(p * w for p, w in zip(row, b)) for row in self.inv]
            path.append(t)
        return path

    def lost_w(self, t):
        """Kasadan çıkan ısı; kararlı hâlde giren güce eşit olmalı."""
        return sum(self.edge[ROOM][i] * (v - self.room) + self.edge[WRIST][i] * (v - self.wrist) for i, v in enumerate(t))


def show(t):
    v = dict(zip(NODES, t))
    return {'bilek_yuzu': max(v[n] for n in FACE), 'pil': v['pil'], 'kart': v['yonga'], 'sensor': v['arka_sensor'], 'ust_kabuk': v['ust_kart']}


def peak(path):
    rows = [show(t) for t in path]
    return {k: max(r[k] for r in rows) for k in rows[0]}


def watts(x, mode, soft, fix=(), isi=None):
    """Kipin pilden çektiği güç."""
    ma = x[f'{mode}.{soft}']
    return (min(ma, isi['onlemler']['dusuk_guc_ma']) if 'dusuk_guc' in fix and mode == 'canli' else ma) / 1000 * CELL_V


def one_read(d, x, isi):
    """Tek okuma: (W, s). dizme.json'daki beklenen ve kötü bütçenin arası, canlı bakış akımının kendi aralığındaki yerine göre."""
    low, _, high = isi['akimlar']['canli']['onceki']
    p = (x['canli.onceki'] - low) / (high - low) if high > low else 0.5
    a, b = ((sum(m * s for m, s in v) / sum(s for _, s in v), sum(s for _, s in v)) for v in (d['guc']['okuma_ma_s'][k] for k in ('beklenen', 'kotu')))
    return (a[0] + p * (b[0] - a[0])) / 1000 * CELL_V, a[1] + p * (b[1] - a[1])


def scenario(isi, d, x, mode, room, worn=True, soft='onceki', fix=(), work=None, rest=None, rest_mode='uyanik'):
    """Kip: uyku, uyanik, dinleme (saatlerce), okuma (tek, ardından 2 dakika uyanık), canli (10 dk kesintisiz), dongu (çalış/dinlen, son tur),
    istasyon ve istasyon_uyanik (şarj). soft: isi.json 'akimlar'daki yazılım."""
    w, s = Watch(isi, d, x, room, worn, fix), isi['sureler_s']
    if mode.startswith('istasyon'):
        return show(w.steady(x[f'{mode}.{soft}'], x['sarj_pil_w']))
    if mode in ('uyku', 'uyanik', 'dinleme'):
        return show(w.steady(watts(x, mode, soft)))
    t, live = w.steady(watts(x, 'uyku', soft)), watts(x, 'canli', soft, fix, isi)
    if mode == 'canli':
        return peak(w.run(t, s['canli'], live))
    if mode == 'okuma':
        p, sec = one_read(d, x, isi)
        path = w.run(t, sec, p)
        return peak(path + w.run(path[-1], s['okuma_ardi'], watts(x, 'okuma_sonrasi', soft)))
    last = []
    for _ in range(max(1, round(s['dongu'] / (work + rest)))):
        last = w.run(t, work, live)
        last += w.run(last[-1], rest, watts(x, rest_mode, 'bugunku'))        # dinlenirken kamera iki yazılımda da kapalı
        t = last[-1]
    return peak(last)


def guarded(isi, d, x, room, worn=True, soft='bugunku', rest_mode='uyku', bias=0.0, limits=None, fix=()):
    """Canlı bakışı kullanıcı bir saat bırakmasa: işlemci sınıra gelince kamera kapanır (5 s'de bir bakılır); ikinci sınırın altında ya da
    dinlenme süresi dolunca okuma sınırının altındaysa açılır (comfortStep). bias: işlemcinin gösterdiği − arka yüzünün sıcaklığı."""
    w, (hot, cool) = Watch(isi, d, x, room, worn, fix), limits or isi['kurallar'][soft]['islemci']
    live, idle, total = watts(x, 'canli', soft), watts(x, rest_mode, 'bugunku'), isi['sureler_s']['dongu']
    t, on, worked, first, path, rest, rule = w.steady(watts(x, 'uyku', soft)), True, 0, None, [], 0.0, isi['kurallar'][soft]
    for i in range(round(total / w.STEP)):
        t = w.run(t, w.STEP, live if on else idle)[0]
        path.append(t)
        worked, rest = worked + on, rest + w.STEP
        seen = t[0] + bias
        if on and seen >= hot:
            on, first, rest = False, first or (i + 1) * w.STEP, 0.0
        elif not on and (seen < cool or (rest >= rule['saat'][1] and seen < min(hot, rule['okuma']))):
            on = True
    return peak(path) | {'calisma_payi': worked * w.STEP / total, 'ilk_calisma_s': first or total}


def reads_in_a_row(isi, d, x, room, soft, bias=0.0, fix=()):
    """Yarım saat durmadan tek okuma isteyen biri. Okuma işlemci 'okuma' sınırının altındayken başlar, yarıda kesilmez. Dinlenme (süre işten sonra
    başlar) soğutmazsa 'tek_hak'ın altında bir okuma açılır (comfortStep). okuma_sayisi: başlayan okumalar."""
    w, (p, sec), rule = Watch(isi, d, x, room, True, fix), one_read(d, x, isi), isi['kurallar'][soft]
    t, path, idle, count = w.steady(watts(x, 'uyku', soft)), [], watts(x, 'uyanik', 'bugunku'), 0
    resting, left, once, (hot, cool) = False, 0.0, False, rule['islemci']
    while len(path) * w.STEP < isi['sureler_s']['ard_arda']:
        seen = t[0] + bias
        if resting and (seen < cool or (left <= 0 and seen < rule['okuma'])):
            resting = once = False
        elif not resting and seen >= rule['okuma']:
            resting, left = True, rule['saat'][1]
        elif resting and left <= 0 and seen < rule['tek_hak']:
            once = True
        if seen < (rule['tek_hak'] if once else rule['okuma']) and not (resting and soft == 'onceki'):      # önceki kod dinlenirken hiç okumuyordu
            path += w.run(t, sec, p)
            count, once = count + 1, False
            resting, left = resting or path[-1][0] + bias >= hot, rule['saat'][1]
        else:
            path += w.run(t, w.STEP, idle)
            left -= w.STEP
        t = path[-1]
    return peak(path) | {'okuma_sayisi': count}


def at_limit(isi, d, x, room, limit):
    """Bilek yüzü sınıra geldiği anda işlemci ve hareket sensörü kaç derece, kaç saniye geçti? Bir saatte gelmezse None."""
    w = Watch(isi, d, x, room, True)
    for i, t in enumerate(w.run(w.steady(watts(x, 'uyku', 'onceki')), isi['sureler_s']['dongu'], watts(x, 'canli', 'onceki'))):
        v = show(t)
        if v['bilek_yuzu'] >= limit:
            return {'islemci': v['kart'], 'sensor': v['sensor'], 'sure_s': (i + 1) * w.STEP}
    return None


def cut_share(cells, opens):
    """Anahtar bu aralıkta eşit olasılıkla açıyorsa, sağlam pille normal şarjı kesme payı (%)."""
    low, high = opens
    return round(100 * sum(min(1.0, max(0.0, (c - low) / (high - low))) for c in cells) / len(cells), 1)


# ---- aralık
def triangle(u, low, mid, high):
    """Üçgen dağılımın u'uncu değeri (0–1)."""
    if high == low:
        return low
    c = (mid - low) / (high - low)
    return low + math.sqrt(u * (high - low) * (mid - low)) if u < c else high - math.sqrt((1 - u) * (high - low) * (high - mid))


def draws(isi, count=None):
    """Her girdi kendi aralığından rastgele (üçgen dağılım). Her girdinin tohumu kendi adıdır: birini değiştirmek öbürlerinin sırasını bozmaz.
    Bir kipin iki yazılımdaki akımı aynı sıradan çekilir. 'Yüksek' sonuç takımların %95'inin altında kaldığı değerdir, kesin üst sınır değildir."""
    n = count or isi['ornek_sayisi']
    span = {k: v['deger'] for k, v in isi['girdiler'].items()} | {'folyo': isi['onlemler']['folyo_w_k']['deger']} | modes(isi)
    out = [{} for _ in range(n)]
    for k, v in span.items():
        rnd = random.Random('13 ' + k.split('.')[0])
        for x in out:
            x[k] = triangle(rnd.random(), *v)
    return out


def spread(rows, digits=1):
    """Her büyüklük için [düşük %5, orta %50, yüksek %95]."""
    out = {}
    for k in rows[0]:
        v = sorted(r[k] for r in rows)
        out[k] = [round(v[min(len(v) - 1, int(q * len(v)))], digits) for q in (0.05, 0.5, 0.95)]
    return out


def ranged(isi, rows):
    """spread + bilek yüzünün hesaplanan en yükseği + sınırları aşan pay."""
    face = [r['bilek_yuzu'] for r in rows]
    over = {f'{c:.0f}_asan_pay': round(sum(v > c for v in face) / len(face), 2) for c in (isi['sinirlar_c'][k] for k in ('hedef', 'uzun_dokunma', 'kisa_dokunma'))}
    return spread(rows, 2) | {'en_kotu_birlesim': round(max(face), 1)} | over


def worst_corner(isi, d, room):
    """Bütün girdiler aynı anda işlemci sınırının en kötü sonucunu veren uçta: olasılığı çok düşük, ama hesabın en yükseği."""
    x0, bad = middle(isi), {}
    span = {k: v['deger'] for k, v in isi['girdiler'].items()} | {'canli.bugunku': isi['akimlar']['canli']['bugunku']}
    for k, (low, _, high) in span.items():
        bad[k] = max((low, high), key=lambda q: guarded(isi, d, {**x0, k: q}, room)['bilek_yuzu'])
    try:
        return round(guarded(isi, d, x0 | bad, room)['bilek_yuzu'], 1)
    except ValueError:                                                    # soğutucu ucu öbür uçlarla ölçüme oturmuyor
        return round(guarded(isi, d, x0 | bad | {'sogutucu_orani': x0['sogutucu_orani']}, room)['bilek_yuzu'], 1)


CURES = {'hava_cebi': ('hava_cebi',), 'folyo': ('folyo',), 'dusuk_guc': ('dusuk_guc',), 'hava_cebi+dusuk_guc': ('hava_cebi', 'dusuk_guc'), 'hepsi': ('hava_cebi', 'folyo', 'dusuk_guc')}
TURNS = {'180/180 uyanık': (180, 180, 'uyanik'), '60/180 uykuda': (60, 180, 'uyku'), '30/180 uykuda': (30, 180, 'uyku'), '30/180 uyanık': (30, 180, 'uyanik')}
SOFT = {'onceki': '26 Aralık öncesi', 'bugunku': 'bugünkü yazılım'}
MODES = {'uyku': 'Kamera kapalı, hafif uyku', 'uyanik': 'Bilek kıpırdıyor, saat uyanık, iş yok', 'okuma': 'Tek okuma ve sonraki 2 dk, bilek kıpırdarken', 'dinleme': 'Ses dinleme hep açık (alarm, siren, cam)',
         'ard_arda': 'Yarım saat ard arda okuma', 'canli': 'Canlı bakış (önceki 10 dk kesintisiz; bugünkü bir saat, soğudukça yeniden açılarak)'}


def jobs():
    """isi-sonuc.json'daki her satır: yeri → (işlev, girdiler)."""
    out = {}
    for room in (25, 35):
        for soft in SOFT:
            for m in MODES:
                key = ('kolda', soft, str(room), m)
                if m == 'ard_arda':
                    out[key] = ('reads_in_a_row', {'room': room, 'soft': soft})
                elif (m, soft) == ('canli', 'bugunku'):
                    out[key] = ('guarded', {'room': room})
                else:
                    out[key] = ('scenario', {'mode': m, 'room': room, 'soft': soft})
        out['masada', str(room), 'canli onceki'] = ('scenario', {'mode': 'canli', 'room': room, 'worn': False})
        out['masada', str(room), 'canli bugunku'] = ('guarded', {'room': room, 'worn': False})
        for n, fix in CURES.items():
            out['onlem', str(room), n] = ('scenario', {'mode': 'canli', 'room': room, 'fix': fix})
        for n, (name, more) in {'canli': ('guarded', {}), 'canli, algilayici 5 dusuk': ('guarded', {'bias': -5.0}), 'ard_arda': ('reads_in_a_row', {'soft': 'bugunku'})}.items():
            out['hava_cebi_bugunku', str(room), n] = (name, {'room': room, 'fix': ('hava_cebi',), **more})
        for n, (work, rest, how) in TURNS.items():
            out['dongu', str(room), n] = ('scenario', {'mode': 'dongu', 'room': room, 'soft': 'bugunku', 'work': work, 'rest': rest, 'rest_mode': how})
        for n, bias in (('algilayici 5 dusuk', -5.0), ('algilayici 8 yuksek', 8.0)):
            out['ard_arda_okuma', str(room), n] = ('reads_in_a_row', {'room': room, 'soft': 'bugunku', 'bias': bias})
        for n, more in {'onceki 70/60': {'limits': (70, 60)}, 'uyanik': {'rest_mode': 'uyanik'}, 'algilayici 5 dusuk': {'bias': -5.0}, 'algilayici 8 yuksek': {'bias': 8.0}, 'kayis gevsek': {}}.items():
            out['islemci_siniri', str(room), n] = ('guarded', {'room': room, **more})
    return out


def run_job(args):
    isi, d, x, (name, kw), loose = args
    return globals()[name](isi, d, {**x, 'bilek_h': loose} if loose else x, **kw)


def fingerprint(isi, d):
    code = Path(__file__).read_text(encoding='utf-8')
    return hashlib.sha256(json.dumps([isi, shape(d), d['guc']['okuma_ma_s'], code], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def cell(v):
    """[düşük, orta, yüksek] → README'deki yazılışı."""
    return f'{math.floor(v[0])}–{math.ceil(v[2])}, orta {v[1]:.0f}'                  # uçlar dışa yuvarlanır


def station(isi, d, xs, mode, soft):
    """İstasyonda şarjda pil, oda sıcaklığına göre; anahtarın boşuna kesme payı (%): payı olduğu gibi ve elenmiş parçayla."""
    out = {}
    for room in isi['anahtar']['odalar_c']:
        rows = [scenario(isi, d, x, mode, room, False, soft) for x in xs]
        cells = [r['pil'] for r in rows]
        out[str(room)] = {k: v for k, v in spread(rows, 2).items() if k in ('pil', 'bilek_yuzu')} | {
            'bosuna_kesme_yuzde': cut_share(cells, isi['anahtar']['acma_c']), 'elenmis_parcayla': cut_share(cells, isi['anahtar']['elenmis_c'])}
    return out


def battery(isi, d, hours=None):
    """Bugünkü yazılımla bir şarj kaç saat gider? HESAP. {kullanım: {beklenen, kotu}}; hours: günde kıpırdama saati. sarj_saat: bir günde
    harcananı geri koyan süre; istasyondayken saat pilden harcamaz."""
    g, out = d['guc'], {}
    for case, at in (('beklenen', 1), ('kotu', 2)):
        ma = {k: v['bugunku'][at] for k, v in isi['akimlar'].items() if k != 'aciklama'}
        have, read = g['pil_mah'] * g['kullanilir_pay'][case], sum(a * s for a, s in g['okuma_ma_s'][case])
        tail = isi['sureler_s']['okuma_ardi']

        def day(moving, awake='uyanik'):
            after = tail * ((ma['okuma_sonrasi'] - ma[awake]) * moving + (ma['okuma_sonrasi_duruyor'] - ma['uyku']) * (24 - moving)) / 24
            return ma[awake] * moving + ma['uyku'] * (24 - moving) + g['gunluk_okuma'] * (read + after) / 3600
        rows = {'hep_duruyor': day(0), 'gunluk': day(hours if hours is not None else isi['pil']['kipirdama_saat'][case]), 'hep_kipirdiyor': day(24, 'uyanik_wifi'),
                'ses_dinleme': ma['dinleme'] * 24 + g['gunluk_okuma'] * read / 3600, 'canli_kesintisiz': ma['canli'] * 24}
        for k, mah in rows.items():
            out.setdefault(k, {})[case] = {'saat': round(have / mah * 24, 1), 'gunluk_mah': round(mah), 'sarj_saat': round(mah / (isi['pil']['sarj_ma'] + mah / 24), 1)}
    return out


def other_measurement(isi):
    """Seeed wiki'deki daha serin ölçüme (27 °C odada 63,6 °C) oturtulan orta girdiler: sonuç ne kadar oynuyor?"""
    m = isi['acik_hava_deneyi']
    cool = {**isi, 'acik_hava_deneyi': {**m, 'oda_c': m['obur_oda_c'], 'soguyucusuz_c': m['obur_soguyucusuz_c']}}
    return cool, {**middle(isi), 'sogutucu_orani': 0.25}                 # 0,38'den büyük soğutucu bu ölçüme oturmaz


def result(isi, d):
    xs, x0, todo = draws(isi), middle(isi), jobs()
    out = {'durum': "HESAP; hiçbir sıcaklık ölçülmedi. Üç sayı: takımların %5, %50 ve %95 değeri. Bugünkü yazılım kartta denenmedi", 'imza': fingerprint(isi, d),
           'oturtma': spread([dict(zip(('islemci_kart_k_w', 'kart_hava_w_k', 'kart_farki_k'), calibrate(isi, x))) for x in xs], 4)}
    with ProcessPoolExecutor() as pool:
        for key, job in todo.items():
            loose = isi['girdiler']['bilek_h']['deger'][0] if key[-1] == 'kayis gevsek' else None
            at = out
            for k in key[:-1]:
                at = at.setdefault(k, {})
            at[key[-1]] = ranged(isi, list(pool.map(run_job, [(isi, d, x, job, loose) for x in xs], chunksize=20)))
    out['en_kotu_kose'] = {str(room): worst_corner(isi, d, room) for room in (25, 35)}
    out['istasyon'] = {'onceki': station(isi, d, xs, 'istasyon', 'onceki'), 'uyanik': station(isi, d, xs, 'istasyon_uyanik', 'bugunku'), 'bugunku': station(isi, d, xs, 'istasyon', 'bugunku')}
    out['pil_omru'] = battery(isi, d)
    out['sinirda'] = {}
    for room, limit in ((25, 40), (35, 40), (25, 43), (35, 43)):
        rows = [at_limit(isi, d, x, room, limit) for x in xs]
        out['sinirda'].setdefault(str(room), {})[str(limit)] = spread([r for r in rows if r]) | {'gelen_pay': round(sum(map(bool, rows)) / len(rows), 2)}
    cool, x1 = other_measurement(isi)
    out['obur_olcum'] = {n: round(scenario(i, d, x, 'canli', 25)['bilek_yuzu'], 1) for n, i, x in (('77,9', isi, x0), ('63,6', cool, x1))}
    span, ends = {k: v['deger'] for k, v in isi['girdiler'].items()} | {'canli.onceki': isi['akimlar']['canli']['onceki']}, {}
    for k, v in span.items():
        ends[k] = [round(scenario(isi, d, {**x0, k: q}, 'canli', 25)['bilek_yuzu'], 1) for q in (v[0], v[2])]
    out['duyarlilik'] = dict(sorted(((k, v) for k, v in ends.items() if v[0] != v[1]), key=lambda q: -abs(q[1][1] - q[1][0])))
    return out


def report(isi, r):
    print('HESAP; ölçüm değil. Bilek yüzü °C, saat kolda: düşük–yüksek (takımların %5 ve %95 değeri), orta')
    for m, name in MODES.items():
        print(f'{name}: ' + '; '.join(f"{label}, {room} °C oda {cell(r['kolda'][soft][room][m]['bilek_yuzu'])}" for soft, label in SOFT.items() for room in ('25', '35')))
    for name, rooms in r['istasyon'].items():
        print(f'İstasyonda pil ({name}): ' + '; '.join(f"{room} °C oda {cell(v['pil'])}, anahtar boşuna keser %{v['bosuna_kesme_yuzde']:.0f}" for room, v in rooms.items()))
    print('Pil ömrü, bugünkü yazılım (saat, beklenen / kötü):', {k: f"{v['beklenen']['saat']} / {v['kotu']['saat']}" for k, v in r['pil_omru'].items()})
    print('En çok etkileyen girdiler (10 dk canlı bakış, 25 °C):', dict(list(r['duyarlilik'].items())[:5]))


def main(argv):
    isi, d = load(), fit.load()
    if '--record' in argv:
        OUT.write_text(json.dumps(result(isi, d), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    r = json.loads(OUT.read_text(encoding='utf-8'))
    report(isi, r)
    if r['imza'] != fingerprint(isi, d):
        print('HATA: kayıt eski; --record ile yenileyin')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
