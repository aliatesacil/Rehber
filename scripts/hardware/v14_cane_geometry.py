#!/usr/bin/env python3
"""Bastonla kullanımda bilekteki kameranın ve mikrofonun yeri (hardware/v14-anakart/durus.json).

Soru: öbür elde baston varken kamera hangi yöne eğik dursun ki okuma için kol rahat kalsın ve kol sarkıkken de yol
görünsün? Mikrofon hangi kenarda ağza en yakın, giysi koluna en az kapalı? Betik kolu (omuz, dirsek, önkol dönüşü)
çubuk modelle kurar, her iş için hedefi kadraja alan en rahat duruşu arar, aday yönleri karşılaştırır.

Hesaptır: gerçek kolda ölçüm yok. Duruş sayıları durus.json'da, her biri kaynağıyla ya da "varsayım" diye yazılı.

Eksenler: x ileri, y sola, z yukarı (mm). Saatin yönleri: f parmaklara, t başparmağa, n elin sırtından dışarı.
Kamera yönü (parmak, basparmak): önce n'den t'ye doğru `basparmak`, sonra f'ye doğru `parmak` derece eğilir.

  .tools/placement-python/bin/python scripts/hardware/v14_cane_geometry.py            özet
  .tools/placement-python/bin/python scripts/hardware/v14_cane_geometry.py --record   durus-sonuc.json yazar (≈1,5 dk)
"""
import argparse
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')       # işlemler süreçlere bölünür, iş parçacığına değil
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parents[2] / 'hardware' / 'v14-anakart'
DATA, RESULT = HERE / 'durus.json', HERE / 'durus-sonuc.json'
JOINTS = ('omuz_ileri', 'omuz_yana', 'omuz_ice', 'dirsek', 'onkol')     # onkol: + avuç aşağı (pronasyon), - avuç yukarı


def load(path=DATA):
    return json.loads(Path(path).read_text(encoding='utf-8'))


# ---------------------------------------------------------------- kol modeli
def chain(q):
    """q: (N, 5) derece. Birim yönler (N, 3): üst kol aşağı, f (parmaklar), t (başparmak), n (elin sırtından dışarı). Sol kol.

    Omuz önce içe döner, sonra yana, sonra öne kalkar; dirsek ve önkol dönüşü ondan sonra gelir.
    """
    a = np.radians(np.atleast_2d(np.asarray(q, float)))
    (ca, cb, cg, ce, cp), (sa, sb, sg, se, sp) = np.cos(a).T, np.sin(a).T

    def turn(x, y, z):
        x, y = x * cg + y * sg, -x * sg + y * cg
        y, z = y * cb - z * sb, y * sb + z * cb
        return np.stack([x * ca - z * sa, y, x * sa + z * ca], -1)

    zero, one = np.zeros(len(a)), np.ones(len(a))
    n0, t0 = turn(zero, one, zero), turn(ce, zero, se)
    # avuç aşağı dönerken elin sırtı başparmağın eski yerine gelir
    return turn(zero, zero, -one), turn(se, zero, -ce), cp[:, None] * t0 - sp[:, None] * n0, cp[:, None] * n0 + sp[:, None] * t0


def body(d, stature, seated=False):
    """Boy oranlarından omuz, kol ve ağız; mm. Omuz sol taraftadır."""
    r = d['oranlar']
    shoulder = stature * r['omuz_yuksekligi']
    if seated:
        shoulder = d['oturma']['oturak_mm'] + stature * r['oturunca_omuz']
    mouth = shoulder + stature * (r['agiz_yuksekligi'] - r['omuz_yuksekligi'])
    return {'omuz': np.array([0.0, stature * r['omuz_yari_genisligi'], shoulder]), 'ust_kol': stature * r['ust_kol'],
            'onkol': stature * r['onkol'], 'el': stature * r['el'], 'boy': stature, 'agiz': np.array([d['agiz']['one_mm'], 0.0, mouth])}


def arm(b, q, watch, links=None):
    """Saatin merkezi ve f, t, n yönleri (N, 3); mm. Sağ kol y'de aynasıdır."""
    down, f, t, n = links or chain(q)
    return b['omuz'] + b['ust_kol'] * down + (b['onkol'] - watch['bilekten_mm']) * f + watch['eksenden_mm'] * n, f, t, n


def look(f, t, n, finger, thumb):
    p, q = math.radians(finger), math.radians(thumb)
    return math.cos(p) * (math.cos(q) * n + math.sin(q) * t) + math.sin(p) * f


# ---------------------------------------------------------------- rahatlık
def strain(d, b, q, links=None):
    """Duruşun zorluğu: eklemlerin rahat aralıktan uzaklığı (sınıra oran, kare) ve omzun taşıdığı yük (kare). 0 = sarkık kol."""
    q = np.atleast_2d(np.asarray(q, float))
    total = np.zeros(len(q))
    for i, name in enumerate(JOINTS):
        j = d['eklemler'][name]
        (low, high), (lo, hi) = j['sinir'], j['rahat']
        off = np.maximum(q[:, i] - hi, 0) / max(high - hi, 1) + np.maximum(lo - q[:, i], 0) / max(lo - low, 1)
        total += j['agirlik'] * off ** 2
    m, (down, f, _, _) = d['kutle_orani'], links or chain(q)
    upper, lower = b['ust_kol'] * (m['ust_kol'] * 0.436 + m['onkol_el']), b['onkol'] * 0.682 * m['onkol_el']
    lever = upper * down[:, :2] + lower * f[:, :2]
    return total + d['omuz_yuku_agirligi'] * np.sum(lever ** 2, 1) / (upper + lower) ** 2


# ---------------------------------------------------------------- işler
def _angle(u, v):
    return np.degrees(np.arccos(np.clip(np.sum(u * v, -1), -1, 1)))


def miss(task, b, d, links, spot, finger, thumb):
    """Duruşun işi ne kadar kaçırdığı (0 = hedef kadrajın ortasında, izinli uzaklık ve açıda). spot: hedefin kutusunda 0-1."""
    centre, f, t, n = arm(b, None, d['saat'], links)
    ray, out = look(f, t, n, finger, thumb), np.zeros(len(f))

    def over(value, low, high, scale):
        return (np.maximum(0, np.maximum(low - value, value - high)) / scale) ** 2

    if 'yon' in task:                                   # uzaktaki hedef: yalnız bakış yönü
        up, side = np.degrees(np.arcsin(np.clip(ray[:, 2], -1, 1))), np.degrees(np.arctan2(ray[:, 1], ray[:, 0]))
        out += over(up, *task['yon']['yukseklik'], 10) + over(side, -task['yon']['yana'], task['yon']['yana'], 10)
    else:
        box = np.array([task['yer'][k] for k in 'xyz'], float)
        to = box[:, 0] + spot * (box[:, 1] - box[:, 0]) - centre
        dist = np.linalg.norm(to, axis=1)
        out += over(_angle(ray, to / dist[:, None]), 0, d['nisan_payi_derece'], 10) + over(dist, *task['uzaklik'], 50)
        if 'yuz' in task:                               # yüzü serbest olan hedef (elde tutulan) kameraya çevrilir
            face = np.array(task['yuz'], float) / np.linalg.norm(task['yuz'])
            out += over(_angle(-ray, face), 0, task['en_cok_egik'], 10)
    # saat gövdenin içinde ya da arkasında olamaz
    inside = np.minimum(d['govde_onu_mm'] - centre[:, 0], b['omuz'][1] - np.abs(centre[:, 1]))
    return out + (np.maximum(0, inside) / 50) ** 2


def easiest(d, b, task, finger, thumb, seed=1):
    """(zorluk, duruş): işi gören en rahat duruş; bulunamazsa (inf, None)."""
    s, rng = d['arama'], np.random.default_rng(seed)
    lim = np.array([d['eklemler'][n]['sinir'] for n in JOINTS] + [[0, 1]] * 3, float)
    mean, spread = lim.mean(1), (lim[:, 1] - lim[:, 0]) / 2
    best = (math.inf, None)
    pool = lim[:, 0] + rng.random((s['ilk'], 8)) * (lim[:, 1] - lim[:, 0])
    for turn in range(s['tur']):
        links = chain(pool[:, :5])
        cost = strain(d, b, pool[:, :5], links)
        off = miss(task, b, d, links, pool[:, 5:], finger, thumb)
        good = np.where(off < 1e-3, cost, np.inf)
        i = int(np.argmin(good))
        if good[i] < best[0]:
            best = float(good[i]), pool[i, :5].copy()
        top = pool[np.argsort(cost + s['ceza'] * off)[:s['secilen']]]
        mean, spread = top.mean(0), np.maximum(top.std(0), 1e-4 * (lim[:, 1] - lim[:, 0]))
        pool = np.clip(mean + spread * 1.15 * rng.standard_normal((s['aday'], 8)), lim[:, 0], lim[:, 1])
    return best


# ---------------------------------------------------------------- yürürken görülen yol
def _halton(count, dims):
    out = np.empty((count, dims))
    for j, base in enumerate((2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61)[:dims]):
        i, r, f = np.arange(1, count + 1), np.zeros(count), 1.0
        while i.any():
            f /= base
            r += f * (i % base)
            i //= base
        out[:, j] = r
    return out


def _normal(u):
    """Ters normal dağılım (Acklam yerine: iki düzgün sayıdan Box-Muller)."""
    return np.sqrt(-2 * np.log(1 - u[:, 0] * 0.999999)) * np.cos(2 * np.pi * u[:, 1])


def holding(b, spot, yana, onkol, turns=60):
    """Eli (kapalı avucun ortası) `spot` (N, 3) noktasında tutan duruşlar; ulaşamadığında en yakını. omuz_ileri, omuz_ice, dirsek aranır."""
    q = np.stack([np.full(len(spot), 10.0), yana, np.full(len(spot), 5.0), np.full(len(spot), 60.0), onkol], 1)
    free, reach = (0, 2, 3), b['onkol'] + b['el'] / 2

    def hand_at(v):
        down, f, _, _ = chain(v)
        return b['omuz'] + b['ust_kol'] * down + reach * f

    for _ in range(turns):
        off, slope = hand_at(q) - spot, np.empty((len(q), 3, 3))
        for k, j in enumerate(free):
            step = q.copy()
            step[:, j] += 0.1
            slope[:, :, k] = (hand_at(step) - spot - off) / 0.1
        up = slope.transpose(0, 2, 1)                   # sönümlü en küçük kareler; omuz_ice belirsiz kalınca 10° çevresinde durur
        pull = np.zeros((len(q), 3))
        pull[:, 1] = 0.02 * (10 - q[:, 2])
        move = np.linalg.solve(up @ slope + 0.05 * np.eye(3), (up @ -off[..., None] + pull[..., None]))[..., 0]
        q[:, free] += np.clip(move, -10, 10)
        q[:, 2], q[:, 3] = np.clip(q[:, 2], -46, 91), np.clip(q[:, 3], 2, 148)
    return q


def walking(d, b, who, people=256, phases=24):
    """Yürüyen kolun duruşları (kişi, evre): salınım düzgün, kişiden kişiye değerler normal dağılır. Omuz ve dirsek aynı evrede."""
    w, u = d['yuruyus'][who], _halton(people, 18)
    phase = np.tile(2 * np.pi * np.arange(phases) / phases, people)
    own = iter([np.repeat(_normal(u[:, i:i + 2]), phases) for i in range(0, 18, 2)])
    q = np.zeros((people * phases, 5))
    if 'el_yeri' in w:                                  # baston eli: elin yeri bilinir, eklemler ondan çıkar
        e = w['el_yeri']
        z, dz = (v * b['boy'] for v in e['z_boy_orani'])
        spot = np.stack([e['x'][0] + e['x'][1] * next(own), e['y'][0] + e['y'][1] * next(own), z + dz * next(own)], 1)
        q = holding(b, spot, w['omuz_yana']['orta'] + w['omuz_yana']['kisi'] * next(own), np.zeros(len(q)))
    for i, name in enumerate(JOINTS):
        j = w.get(name, {})
        if name == 'omuz_yana' and 'el_yeri' in w:
            continue
        q[:, i] += j.get('orta', 0) + (j['kisi'] * next(own) if 'kisi' in j else 0)
        if 'salinim' in j:
            q[:, i] += np.maximum(0, j['salinim'] + j['salinim_kisi'] * next(own)) * np.sin(phase)
    q[:, 3] = np.clip(q[:, 3], 0, 148)
    return q, (people, phases)


def path_seen(d, b, who, finger, thumb):
    """{nokta: [kadrajda kaldığı an oranı, salınımda en az bir kez gören kişi oranı]}"""
    q, shape = walking(d, b, who)
    centre, f, t, n = arm(b, q, d['saat'])
    ray, half, out = look(f, t, n, finger, thumb), d['kamera']['koni'], {}
    for name, p in d['yol_noktalari'].items():
        v = np.array(p, float) - centre
        seen = (_angle(v / np.linalg.norm(v, axis=1)[:, None], ray) <= half).reshape(shape)
        out[name] = [float(seen.mean()), float(seen.any(1).mean())]
    return out


# ---------------------------------------------------------------- el kadraja giriyor mu
def hand(d, pose):
    """Elin kaba modeli: [(uç, uç, yarıçap)] kapsüller, kameraya göre (f, t, n) mm. pose: bilek bükme (+ geri), yana (+ başparmağa), başparmak açma, parmak bükme; derece."""
    h, (back, side, open_, curl) = d['el'], np.radians(pose)
    wrist = np.array([d['saat']['bilekten_mm'] - h['kamera_f_mm'], -h['kamera_t_mm'], -h['kamera_cilt_mm'] - h['bilek_yari_kalinlik_mm']])

    def turn(v):
        f, t, n = v
        f, n = f * math.cos(back) - n * math.sin(back), f * math.sin(back) + n * math.cos(back)
        return wrist + np.array([f * math.cos(side) - t * math.sin(side), f * math.sin(side) + t * math.cos(side), n])

    out, r = [], h['avuc_yari_kalinlik_mm']
    for t in np.linspace(-1, 1, 5) * (h['avuc_eni_mm'] / 2 - r):                              # avuç: yan yana beş kapsül
        out.append((turn((r, t, 0)), turn((h['avuc_boyu_mm'], t, 0)), r))
        tip = h['avuc_boyu_mm'] + h['parmak_boyu_mm'] * math.cos(curl), t, -h['parmak_boyu_mm'] * math.sin(curl)
        out.append((turn((h['avuc_boyu_mm'], t, 0)), turn(tip), h['parmak_yaricap_mm']))
    root = np.array([25.0, h['avuc_eni_mm'] / 2 - 12, -6.0])
    tip = root + h['basparmak_boyu_mm'] * np.array([math.cos(open_), math.sin(open_), -0.15])
    return out + [(turn(root), turn(tip), h['basparmak_yaricap_mm'])]


def covered(d, finger, thumb, people=60, rays=160):
    """Kadrajın elle kapanan kısmı: (ortalama, kişilerin %90'ında aşılmayan). Bilek ve parmaklar rahat aralıkta gelişigüzel."""
    h, u = d['el'], _halton(people, 4)
    low, high = np.array(h['durus_alt'], float), np.array(h['durus_ust'], float)
    axis = look(*np.eye(3), finger, thumb)
    a = np.cross(axis, [0.3, 0.2, 0.9])
    a /= np.linalg.norm(a)
    c, k = np.cross(axis, a), np.arange(rays) + 0.5
    off, spin = np.arccos(1 - k / rays * (1 - math.cos(math.radians(d['kamera']['koni'])))), np.pi * (1 + 5 ** 0.5) * k
    ray = np.cos(off)[:, None] * axis + np.sin(off)[:, None] * (np.cos(spin)[:, None] * a + np.sin(spin)[:, None] * c)
    share = []
    for pose in low + u * (high - low):
        hit = np.zeros(rays, bool)
        for p, q, r in hand(d, pose):                   # ışınlar (başlangıç kamera) ile kapsülün ekseni arasındaki en kısa uzaklık
            seg = q - p
            along = ray @ seg
            den = np.maximum(seg @ seg - along ** 2, 1e-9)
            s = np.clip((along * (ray @ p) - seg @ p) / den, 0, 1)
            near = p + s[:, None] * seg
            t = np.maximum(np.sum(near * ray, 1), 0)
            hit |= np.linalg.norm(near - t[:, None] * ray, axis=1) < r
        share.append(hit.mean())
    return float(np.mean(share)), float(np.quantile(share, 0.9))


# ---------------------------------------------------------------- mikrofon
def ports(d):
    """Aday delik yerleri: saatin ortasına göre (f, t, n) mm ve deliğin baktığı yön."""
    return d['mikrofon']['yerler']


def speech(d, b, q, port):
    """Ağızdan deliğe gelen sözün düzeyi (1 m'deki düzeye göre dB): uzaklık, ağzın yönü ve deliğin ağza dönüklüğü."""
    centre, f, t, n = arm(b, q, d['saat'])
    at = centre + port['yer'][0] * f + port['yer'][1] * t + port['yer'][2] * n
    v = at - b['agiz']
    r = np.linalg.norm(v, axis=1)
    v = v / r[:, None]
    m = d['mikrofon']
    off = np.degrees(np.arccos(np.clip(v[:, 0], -1, 1)))
    table = m['agiz_yonu_db']
    mouth = np.interp(off, [p[0] for p in table], [p[1] for p in table])
    face = port['bakis'][0] * f + port['bakis'][1] * t + port['bakis'][2] * n
    turned = -np.sum(face * v, axis=1)                  # 1: delik ağza bakıyor, -1: ters
    shadow = m['golge_db'] * (turned - 1) / 2
    return -20 * np.log10(r / 1000) + mouth + shadow, r


def _heard(args):
    stature, tilt, starts = args
    d, out = load(), {}
    for name, task in d['isler'].items():
        b = body(d, stature, task.get('oturarak', False))
        _, q = min((easiest(d, b, task, *tilt, seed=k) for k in range(1, starts + 1)), key=lambda r: r[0])
        if q is not None:
            out['iş:' + name] = {p: [float(v) for v in speech(d, b, q[None], port)[0]] for p, port in ports(d).items()}
    b = body(d, stature)
    for who in d['yuruyus']:
        q, _ = walking(d, b, who)
        out['yol:' + who] = {p: [float(np.mean(v)), float(np.quantile(v, 0.1))] for p, port in ports(d).items() for v in [speech(d, b, q, port)[0]]}
    return out


def heard(d, tilt, starts=3):
    """{duruş: {delik yeri: [ortalama, en kötü %10]}}: 1 m öndeki düzeye göre dB. Kol, okuma için kalkmış ya da yürürken sallanıyor."""
    with ProcessPoolExecutor() as pool:
        got = list(pool.map(_heard, [(s, tilt, starts) for s in d['boylar_mm']]))
    rows = {}
    for pose in dict.fromkeys(k for g in got for k in g):
        have = [g[pose] for g in got if pose in g]
        rows[pose] = {p: [round(float(np.mean([h[p][0] for h in have])), 1), round(min(h[p][-1] for h in have), 1)] for p in ports(d)}
    return rows


# ---------------------------------------------------------------- tarama
def grid(d):
    g = d['tarama']
    return [(a, b) for a in g['parmak'] for b in g['basparmak']]


def holds(d, b, task, q, finger, thumb, count=400, seed=7):
    """En rahat duruş, eklem başına `nisan_hatasi` kadar şaşınca hedefin kadrajda ve okunur açıda kalma oranı."""
    e, rng = d['nisan_hatasi'], np.random.default_rng(seed)
    many = q + rng.standard_normal((count, 5)) * e['derece']
    centre, f, t, n = arm(b, many, d['saat'])
    ray = look(f, t, n, finger, thumb)
    if 'yon' in task:
        aim = look(*(v[:1] for v in arm(b, q, d['saat'])[1:]), finger, thumb)
        return float(np.mean(_angle(ray, aim) <= d['kamera']['koni'] - e['uzak_pay']))
    eye0, axes = arm(b, q, d['saat'])[0], arm(b, q, d['saat'])[1:]
    box, aim = np.array([task['yer'][k] for k in 'xyz'], float), look(*axes, finger, thumb)[0]
    reach = [np.sort((box[i] - eye0[0, i]) / aim[i]) if abs(aim[i]) > 1e-6 else np.array([-np.inf, np.inf]) for i in range(3)]
    dist = np.clip((max(r[0] for r in reach) + min(r[1] for r in reach)) / 2, *task['uzaklik'])
    spot = eye0[0] + dist * aim
    to = spot - centre
    away = np.linalg.norm(to, axis=1)
    half = np.degrees(np.arctan(e['yazi_yari_boyu_mm'] / away))
    ok = _angle(to / away[:, None], ray) + half <= d['kamera']['koni']
    face = np.array(task['yuz'], float) / np.linalg.norm(task['yuz']) if 'yuz' in task else -aim
    return float(np.mean(ok & (_angle(-ray, face) <= e['en_cok_egik'])))


def cable(f, t, n, finger, thumb):
    """Kameranın kablosunun baştan çıktığı yön (N, 3): görüntü düzleminin en dik çizgisi, yukarı doğru.

    Baş kasanın köşesinde eğik yüze yaslanır, kablo üst kenarından karta döner; görüntünün "yukarı"sı bunun tersidir
    (üreticinin çizimi). Düz bakan kamerada kablo saat boyunca (-f) sayılır.
    """
    d3 = look(*np.eye(3), finger, thumb)
    up = np.array([0, 0, 1.0]) - d3[2] * d3
    v = up / np.linalg.norm(up) if np.linalg.norm(up) > 1e-6 else np.array([-1.0, 0, 0])
    return v[0] * f + v[1] * t + v[2] * n


def roll(d, b, q, finger, thumb, line=(0, -1.0, 0)):
    """Yazı satırının görüntüdeki dönüklüğü (N,), derece: 0 = düz, 90 = saat yönünün tersine yatık, 180 = baş aşağı.

    line: satırın soldan sağa yönü; varsayılan, öne bakan kişinin karşısındaki yazı.
    """
    _, f, t, n = arm(b, q, d['saat'])
    up, ray = -cable(f, t, n, finger, thumb), look(f, t, n, finger, thumb)
    right = np.cross(ray, up)
    return np.degrees(np.arctan2(up @ np.array(line), right @ np.array(line)))


def _study(args):
    stature, tilt, starts = args
    d, out = load(), {}
    for name, task in d['isler'].items():
        b = body(d, stature, task.get('oturarak', False))
        cost, q = min((easiest(d, b, task, *tilt, seed=k) for k in range(1, starts + 1)), key=lambda r: r[0])
        if q is None:
            out[name] = [d['ulasilamaz'], None, 0.0, 90.0, 0.0]
            continue
        lift = math.degrees(math.acos(min(1.0, -float(chain(q)[0][0, 2]))))
        out[name] = [min(cost, d['ulasilamaz']), [round(float(v), 1) for v in q], holds(d, b, task, q, *tilt), lift, float(roll(d, b, q, *tilt)[0])]
    for who in d['yuruyus']:
        out['yol:' + who] = path_seen(d, body(d, stature), who, *tilt)
    return (stature, tilt), out


def study(d, tilts, starts):
    """tilts: yönler; starts: aramanın kaç tohumla yinelendiği (en iyisi kalır)."""
    jobs = [(s, t, starts) for t in tilts for s in d['boylar_mm']]
    with ProcessPoolExecutor() as pool:
        return dict(pool.map(_study, jobs))


def summary(d, found):
    """{(parmak, basparmak): {iş: boylara göre ortalama zorluk, 'okuma': ağırlıklı, 'yol:kol': {nokta: [an, kişi]}}}"""
    rows, tasks = {}, d['isler']
    for tilt in dict.fromkeys(t for _, t in found):
        got = [found[s, tilt] for s in d['boylar_mm']]
        r = {k: float(np.mean([g[k][0] for g in got])) for k in tasks}
        r['ulasilamayan'] = sum(g[k][0] >= d['ulasilamaz'] for g in got for k in tasks)
        r['kadrajda'] = sum(t['agirlik'] * float(np.mean([g[k][2] for g in got])) for k, t in tasks.items()) / sum(t['agirlik'] for t in tasks.values())
        r['ust_kol'] = sum(t['agirlik'] * float(np.mean([g[k][3] for g in got])) for k, t in tasks.items()) / sum(t['agirlik'] for t in tasks.values())
        r['satir_egikligi'] = {k: [round(g[k][4]) for g in got] for k in tasks if 'yon' not in tasks[k]}
        r['okuma'] = sum(t['agirlik'] * r[k] for k, t in tasks.items()) / sum(t['agirlik'] for t in tasks.values())
        for who in d['yuruyus']:
            r['yol:' + who] = {p: [float(np.mean([g['yol:' + who][p][i] for g in got])) for i in (0, 1)] for p in d['yol_noktalari']}
        r['el_kapatir'] = covered(d, *tilt)
        rows[tilt] = r
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--record', action='store_true')
    ap.add_argument('--mikrofon', action='store_true', help='delik yerlerine gelen sözün düzeyi; mikrofon.json')
    a = ap.parse_args()
    d = load()
    if a.mikrofon:
        rows = heard(d, next(tuple(t) for k, t in d['adaylar'].items() if k == 'seçilen köşe'))
        for pose, r in rows.items():
            print(f'{pose:22s}', ' '.join(f'{p} {v[0]:6.1f}/{v[1]:6.1f}' for p, v in r.items()))
        (HERE / 'mikrofon.json').write_text(json.dumps({'durum': 'Hesap; hiçbir şey ölçülmedi. 1 m öndeki söz düzeyine göre dB: [ortalama, en kötü %10 (işlerde en kısa/uzun boy)].', 'dereceler': rows}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        return
    chosen, s = {tuple(t): k for k, t in d['adaylar'].items()}, d['arama']
    rows = summary(d, study(d, list(chosen), s['aday_bastan']))
    if a.record:
        rows |= summary(d, study(d, [t for t in grid(d) if t not in chosen], s['izgara_bastan']))
    print('yön | okuma | ' + ' | '.join(d['isler']) + ' | yol boş el: an/kişi')
    for tilt, name in chosen.items():
        r = rows[tilt]
        print(f"{name:20s} {r['okuma']:.2f} tutma {r['kadrajda']:.2f} kol {r['ust_kol']:.0f}° yok {r['ulasilamayan']} |", ' '.join(f'{r[k]:5.2f}' for k in d['isler']), '|',
              ' '.join(f"{k}:{v[0]:.2f}/{v[1]:.2f}" for k, v in r['yol:bos_el'].items()), '| dinlenme', ' '.join(f"{v[0]:.2f}/{v[1]:.2f}" for v in r['yol:bos_el_dinlenme'].values()), '| baston eli', ' '.join(f"{v[0]:.2f}" for v in r['yol:baston_eli'].values()), '| el', ' '.join(f'{v:.2f}' for v in r['el_kapatir']))
    if a.record:
        RESULT.write_text(json.dumps({f'{k[0]},{k[1]}': v for k, v in rows.items()}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
