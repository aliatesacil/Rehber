#!/usr/bin/env python3
"""Bileklik giyim konforu (hissedilmezlik) karşılaştırma betiği.

PoC v82, normal v83 ve hissedilmez v84 gövdelerini aynı bilek modelleri üzerinde
karşılaştırır. Her tasarım için:

* Bilek kesiti: ANSUR II bilek çevresinden (yaklaşık) elde edilen elips
  (derinlik/genişlik = 0,70); önkol ekseni boyunca sabit kesit.
* Oturma: gövde bileğin üstüne simetrik indirilir; alt yüz ile cilt arasındaki
  boşluk haritası çıkarılır.
* Basınç: kayış gerginliği T'nin kayış pimlerinden bileğe teğet çekişinin
  düşey bileşeni gövdeyi bastırır; doku Winkler yatağı (k kPa/mm) ile temas
  alanı, ortalama ve tepe basınç bulunur.
* Sallanma: yürüyüşte yanal ivme (a) ağırlık merkezi yüksekliğiyle devirme
  momenti üretir; temas yaması kenarı kalkmadan taşınabilecek moment
  (F * c / 3, dikdörtgen Winkler çekirdeği) ile oranlanır.
* Bilek bükümü: kayış ekseni bilek çizgisinin 20 mm gerisindeyken distal kenarın
  çizgiye uzaklığı; "bir parmak eni" (15 mm) kuralına uymak için kayışın ve
  proksimal kenarın önkolda ne kadar yukarı çıkması gerektiği.
* Yen/kazak takılması: cilt üzerinden en büyük yükseklik ve çevresel kenar yüksekliği.

Sayılar karşılaştırma içindir; mutlak konfor kanıtı değildir (doku sertliği,
kayış gerginliği ve bilek kesiti varsayımdır). Varsayımlar rapora yazılır.

Kullanım:
  .tools/placement-python/bin/python scripts/mechanical/wear_comfort_check.py
Çıktı: mechanical/v84-hissedilmez/wear-comfort.json ve preview/wear_sections.svg
"""
import sys as _rehber_sys
from pathlib import Path as _RehberPath

_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [
    str(_rehber_scripts / _n)
    for _n in ('common', 'hardware', 'mechanical', 'firmware', 'release', 'tests', 'android')
]
from script_paths import script_path as _script_path  # noqa: E402,F401

import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
V83 = ROOT / 'mechanical' / 'v83-normal-ergo'
V84 = ROOT / 'mechanical' / 'v84-hissedilmez'
OUT_JSON = V84 / 'wear-comfort.json'
OUT_SVG = V84 / 'preview' / 'wear_sections.svg'

GRID = 0.25  # mm

# ---- Varsayımlar (raporla birlikte yazılır) ----
ASSUMPTIONS = {
    'wrist_circumference_mm': {
        'F_P5': 142.3, 'F_P50': 154.0, 'M_P50': 176.0, 'M_P95': 191.0,
        'source': 'ANSUR II (2012) kamu veri tabanından derlenen ikincil tablo; birincil tabloyla doğrulanmalı',
    },
    'wrist_depth_to_breadth': 0.70,
    'wrist_depth_to_breadth_sensitivity': [0.62, 0.78],
    'tissue_winkler_kPa_per_mm': 15.0,
    'strap_tension_N': {'rahat': 1.5, 'siki': 3.0},
    'walking_lateral_accel_m_s2': 15.0,
    'skin_strap_friction': 0.4,
    'strap_center_proximal_to_wrist_crease_mm': 20.0,
    'finger_width_clearance_mm': 15.0,
    'finger_rule_note': 'üreticilerin "bilek kemiğinin bir parmak eni üstü" önerisi; distal kenar ile dorsal bilek çizgisi arası',
    'pressure_limits_kPa': {
        'gunluk_hedef_ortalama': 2.7,
        'kilcal_kapanma_tepe': 4.3,
        'not': '20 mmHg ortalama hedef; 32 mmHg (Landis) kılcal kapanma basıncı tepe sınırı olarak kullanıldı',
    },
    'height_definition': 'üst yüzün bilek elipsine dik (en kısa) uzaklığı',
    'gap_definition': 'cilde bakan alt yüzde düşey boşluk (kayış kulağı/yuvası hariç); P95 ve en dış 1 mm şeritte en büyük',
}


def wrist_from_circumference(c_mm, ratio):
    """Ramanujan çevre yaklaşımıyla elips yarı eksenleri (a: yarı genişlik, b: yarı derinlik)."""
    def perim(a):
        b = ratio * a
        return math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))
    lo, hi = 5.0, 80.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if perim(mid) < c_mm:
            lo = mid
        else:
            hi = mid
    a = 0.5 * (lo + hi)
    return a, ratio * a


def normal_height(px, pz, a, b, n=4000):
    """Noktaların bilek elipsine dik (en kısa) uzaklığı; yanlarda düşey ölçüm yanıltıcıdır.

    Elips simetrisiyle birinci çeyreğe katlanıp 6 güvenli Newton adımıyla tam normal ayağı bulunur
    (4000 noktalı kaba taramayla < 0,001 mm içinde aynı, ~200x hızlı).
    """
    X = np.abs(np.asarray(px, dtype=float))
    Y = np.abs(np.asarray(pz, dtype=float) + b)
    t = np.arctan2(a * Y, b * X)
    c2 = a * a - b * b
    for _ in range(6):
        st = np.sin(t)
        ct = np.cos(t)
        g = a * X * st - b * Y * ct - c2 * st * ct
        gp = a * X * ct + b * Y * st - c2 * (ct * ct - st * st)
        step = np.where(np.abs(gp) > 1e-12, g / np.where(np.abs(gp) > 1e-12, gp, 1.0), 0.0)
        t = np.clip(t - np.clip(step, -0.35, 0.35), 0.0, 0.5 * math.pi)
    d = np.hypot(X - a * np.cos(t), Y - b * np.sin(t))
    d0 = np.hypot(X - a, Y)
    d1 = np.hypot(X, Y - b)
    return np.minimum(d, np.minimum(d0, d1))


def skin_z(x, a, b):
    """Cilt üst yüzü: tepe z=0 (x=0), elips merkezi (0,-b)."""
    x = np.asarray(x, dtype=float)
    out = np.full(x.shape, -1e9)
    inside = np.abs(x) < a
    out[inside] = b * np.sqrt(1.0 - (x[inside] / a) ** 2) - b
    return out


# ---- Yükseklik haritaları ----
def raster_heightmaps(meshes, xs, ys):
    bottom = np.full((len(ys), len(xs)), np.inf)
    top = np.full((len(ys), len(xs)), -np.inf)
    x0, y0 = xs[0], ys[0]
    for m in meshes:
        tris = np.asarray(m.triangles, dtype=float)
        for t in tris:
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
            det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(det) < 1e-12:
                continue
            i0 = max(0, int(math.floor((min(ax, bx, cx) - x0) / GRID)))
            i1 = min(len(xs) - 1, int(math.ceil((max(ax, bx, cx) - x0) / GRID)))
            j0 = max(0, int(math.floor((min(ay, by, cy) - y0) / GRID)))
            j1 = min(len(ys) - 1, int(math.ceil((max(ay, by, cy) - y0) / GRID)))
            if i1 < i0 or j1 < j0:
                continue
            gx, gy = np.meshgrid(xs[i0:i1 + 1], ys[j0:j1 + 1])
            l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / det
            l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / det
            l3 = 1.0 - l1 - l2
            inside = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
            if not inside.any():
                continue
            z = l1 * az + l2 * bz + l3 * cz
            sub_b = bottom[j0:j1 + 1, i0:i1 + 1]
            sub_t = top[j0:j1 + 1, i0:i1 + 1]
            np.minimum(sub_b, np.where(inside, z, np.inf), out=sub_b)
            np.maximum(sub_t, np.where(inside, z, -np.inf), out=sub_t)
    bottom[~np.isfinite(bottom)] = np.nan
    top[~np.isfinite(top)] = np.nan
    return bottom, top


def load_stl_design(paths, x_shift=0.0):
    import trimesh
    meshes = []
    for p in paths:
        m = trimesh.load(p, force='mesh')
        m.apply_translation([x_shift, 0.0, 0.0])
        meshes.append(m)
    lo = np.min([m.bounds[0] for m in meshes], axis=0)
    hi = np.max([m.bounds[1] for m in meshes], axis=0)
    xs = np.arange(math.floor(lo[0]) - 1, math.ceil(hi[0]) + 1 + 1e-9, GRID)
    ys = np.arange(math.floor(lo[1]) - 1, math.ceil(hi[1]) + 1 + 1e-9, GRID)
    bottom, top = raster_heightmaps(meshes, xs, ys)
    return xs, ys, bottom, top


def box_design(body_x, body_y, height, lug_x, lug_y, lug_h):
    xs = np.arange(-body_x / 2 - lug_x - 1, body_x / 2 + lug_x + 1 + 1e-9, GRID)
    ys = np.arange(-1, body_y + 1 + 1e-9, GRID)
    gx, gy = np.meshgrid(xs, ys)
    body = (np.abs(gx) <= body_x / 2) & (gy >= 0) & (gy <= body_y)
    lug = (
        (np.abs(gx) > body_x / 2) & (np.abs(gx) <= body_x / 2 + lug_x)
        & (np.abs(gy - body_y / 2) <= lug_y / 2)
    )
    bottom = np.where(body | lug, 0.0, np.nan)
    top = np.where(body, height, np.where(lug, lug_h, np.nan))
    return xs, ys, bottom, top


# ---- Bilek üzerinde değerlendirme ----
def strap_tangent_dir(px, pz, a, b, side):
    """Pimden (px,pz) elipse teğet giden kayış yönü (analitik tam çözüm, birim vektör)."""
    u = px / a
    v = (pz + b) / b
    r2 = u * u + v * v
    if r2 <= 1.0 + 1e-12:
        return None
    alpha = math.atan2(v, u)
    delta = math.acos(1.0 / math.sqrt(r2))
    cands = []
    for t in (alpha + delta, alpha - delta):
        ct = math.cos(t)
        if (side > 0 and ct >= -1e-9) or (side < 0 and ct <= 1e-9):
            cands.append((-b + b * math.sin(t), a * ct))
    if not cands:
        return None
    # Kayış dışarıdan aşağı sarılır: en alttaki teğet noktası.
    qz_best, qx_best = min(cands)
    vx, vz = qx_best - px, qz_best - pz
    n = math.hypot(vx, vz)
    return (vx / n, vz / n) if n > 1e-9 else None


def evaluate(design, wrist_c, ratio, tension, a_ws=ASSUMPTIONS):
    xs, ys, bottom, top = design['xs'], design['ys'], design['bottom'], design['top']
    a, b = wrist_from_circumference(wrist_c, ratio)
    zw = skin_z(xs, a, b)[None, :].repeat(len(ys), axis=0)
    mat = np.isfinite(bottom)
    over_skin = mat & (zw > -1e8)
    shift = float(np.nanmax(np.where(over_skin, zw - bottom, -np.inf)))
    gap = np.where(over_skin, bottom + shift - zw, np.nan)
    da = GRID * GRID

    # Kayış bastırma kuvveti
    fz = 0.0
    for side, (px, pz) in ((-1, design['pins'][0]), (1, design['pins'][1])):
        d = strap_tangent_dir(px, pz + shift, a, b, side)
        if d is None:
            continue
        fz += -tension * d[1]
    force = max(fz, 1e-6)

    # Winkler yatağı: F = k * sum(max(0, s-gap)) dA
    k_n_per_mm3 = a_ws['tissue_winkler_kPa_per_mm'] * 1e-3  # 1 kPa = 1e-3 N/mm^2
    # Yaylı (yüzer) PPG adası: dinlenmede alt yüzden 'proud' mm dışarıda, kuvveti yayla sınırlı.
    island = np.zeros_like(gap, dtype=bool)
    cap = np.inf
    fp = design.get('floating_ppg')
    if fp:
        gx, gy = np.meshgrid(xs, ys)
        island = np.isfinite(gap) & (np.hypot(gx - fp['center'][0], gy - fp['center'][1]) <= fp['radius'])
        gap = np.where(island, gap - fp['proud_mm'], gap)
        cap = fp['cap_kPa'] * 1e-3
    valid = np.isfinite(gap)
    g = gap[valid].ravel()
    isl = island[valid].ravel()

    def press(s_):
        p_ = k_n_per_mm3 * np.clip(s_ - g, 0, None)
        return np.where(isl, np.minimum(p_, cap), p_)

    lo, hi = 0.0, 30.0
    for _ in range(80):
        s = 0.5 * (lo + hi)
        f = np.sum(press(s)) * da
        if f < force:
            lo = s
        else:
            hi = s
    s = 0.5 * (lo + hi)
    p_all = press(s)
    contact = np.zeros_like(valid)
    contact[valid] = p_all > 0
    a_contact = float(np.sum(contact) * da)
    p_peak_kpa = float(np.max(p_all)) * 1e3 if p_all.size else 0.0
    island_contact = bool(np.any(p_all[isl] > 0)) if isl.any() else None
    p_mean_kpa = (force / a_contact) * 1e3 if a_contact > 0 else float('inf')
    footprint = float(np.sum(over_skin) * da)

    # Temas yaması yarı genişliği (çevresel)
    cols = np.where(contact.any(axis=0))[0]
    c_half = 0.5 * (xs[cols[-1]] - xs[cols[0]]) if len(cols) else 0.0

    # Sallanma / dönme güvenlik katsayıları
    m_kg = design['mass_g'] * 1e-3
    cx, cy, cz = design['cog']
    h_cg = cz + shift - float(skin_z(np.array([cx]), a, b)[0])
    m_tip = m_kg * a_ws['walking_lateral_accel_m_s2'] * h_cg * 1e-3  # N*m
    m_lift = force * c_half * 1e-3 / 3.0
    sf_rock = m_lift / m_tip if m_tip > 0 else float('inf')
    r_mean = wrist_c / (2 * math.pi)
    sf_spin = (a_ws['skin_strap_friction'] * 2 * math.pi * tension * r_mean) / (m_kg * 9.81 * (b + h_cg))

    # Yükseklikler: üst yüzün cilde dik uzaklığı (her 4. satır)
    above = np.where(np.isfinite(top) & (zw > -1e8), top + shift - zw, np.nan)   # düşey (yalnız profil için)
    gx_all = np.broadcast_to(xs[None, :], top.shape)
    tops_x, tops_z, edge_x, edge_z = [], [], [], []
    edge_gap = []
    for j in range(0, len(ys), 4):
        row = np.where(np.isfinite(top[j]))[0]
        if len(row) < 2:
            continue
        tops_x.append(gx_all[j, row])
        tops_z.append(top[j, row] + shift)
        for k in (row[0], row[-1]):
            edge_x.append(xs[k])
            edge_z.append(top[j, k] + shift)
    hn = normal_height(np.concatenate(tops_x), np.concatenate(tops_z), a, b)
    he = normal_height(np.array(edge_x), np.array(edge_z), a, b)
    h_max = float(np.max(hn))
    h_edge = float(np.max(he))
    # Oturma boşluğu yalnız cilde bakan alt yüzde ölçülür; kayış bağlantı bölgesi (kulak, yaylı pim yuvası)
    # kayış ucuyla dolduğu için dışarıda bırakılır.
    hx = design['skin_half_x']
    skin_face = np.isfinite(gap) & (np.abs(gx_all) <= hx)
    rim = skin_face & (np.abs(gx_all) >= hx - 1.0)
    gap_p95 = float(np.percentile(gap[skin_face], 95))
    gap_edge = float(np.max(gap[rim])) if rim.any() else float('nan')

    # Bilek ekstansiyonu: "bilek kemiğinin bir parmak eni üstü" kuralı.
    rows = np.where(np.isfinite(bottom).any(axis=1))[0]
    y_dist = float(ys[rows[-1]])
    y_prox = float(ys[rows[0]])
    finger = a_ws['finger_width_clearance_mm']
    y_crease = design['strap_center_y'] + a_ws['strap_center_proximal_to_wrist_crease_mm']
    clearance = y_crease - y_dist
    strap_needed = (y_dist - design['strap_center_y']) + finger
    prox_edge = strap_needed + (design['strap_center_y'] - y_prox)

    return {
        'wrist_semi_axes_mm': [round(a, 2), round(b, 2)],
        'dorsal_radius_mm': round(a * a / b, 1),
        'press_force_N': round(force, 3),
        'footprint_mm2': round(footprint, 1),
        'contact_mm2': round(a_contact, 1),
        'contact_fraction': round(a_contact / footprint, 3) if footprint else 0.0,
        'p_mean_kPa': round(p_mean_kpa, 2),
        'p_peak_kPa': round(p_peak_kpa, 2),
        'ppg_island_in_contact': island_contact,
        'gap_p95_mm': round(gap_p95, 2),
        'gap_edge_max_mm': round(gap_edge, 2),
        'height_max_above_skin_mm': round(h_max, 2),
        'height_edge_above_skin_mm': round(h_edge, 2),
        'cog_height_above_skin_mm': round(h_cg, 2),
        'rock_safety_factor': round(sf_rock, 2),
        'spin_safety_factor': round(sf_spin, 1),
        'distal_clearance_at_standard_mm': round(clearance, 2),
        'strap_center_from_crease_by_finger_rule_mm': round(strap_needed, 2),
        'proximal_edge_from_crease_by_finger_rule_mm': round(prox_edge, 2),
    }


# ---- Tasarımlar ----
def designs():
    out = []
    # PoC v82: düz tabanlı 70 x 63 x 33 mm kutu; kayış X uçlarında 22,5 mm yuvalar.
    xs, ys, bottom, top = box_design(70.0, 63.0, 33.0, 5.8, 26.5, 5.0)
    out.append({
        'key': 'v82_poc', 'name': 'PoC v82 (70 × 63 × 33 mm, düz taban)',
        'xs': xs, 'ys': ys, 'bottom': bottom, 'top': top,
        'pins': [(-37.55, 1.25), (37.55, 1.25)], 'strap_w': 22.0, 'skin_half_x': 35.0,
        'mass_g': 120.0, 'mass_note': 'tahmin: 49,6 g basılı kasa + ≈70 g modül/pil/kablo',
        'cog': (0.0, 31.5, 14.0), 'strap_center_y': 31.5,
    })
    # Normal v83: STL'lerden (X 0..41 -> -20,5..20,5).
    stls = [V83 / 'stl' / n for n in ('base.stl', 'top.stl', 'drum.stl')]
    if all(p.exists() for p in stls):
        xs, ys, bottom, top = load_stl_design(stls, x_shift=-20.5)
        chk = json.loads((V83 / 'check.json').read_text(encoding='utf-8'))
        mc = chk['mass_and_cog_estimate']
        out.append({
            'key': 'v83_normal', 'name': 'Normal v83 (41 × 47 mm, düz taban + PPG kubbesi)',
            'xs': xs, 'ys': ys, 'bottom': bottom, 'top': top,
            'pins': [(-21.9, 2.2), (21.9, 2.2)], 'strap_w': 22.0, 'skin_half_x': 20.5,
            'mass_g': mc['body_mass_g'], 'mass_note': 'v83 check.json kütle tablosu',
            'cog': (mc['cog_mm'][0] - 20.5, mc['cog_mm'][1], mc['cog_mm'][2]),
            'strap_center_y': 23.5,
        })
    for size, worn, chk_path in (('M', V84 / 'stl' / 'worn.stl', V84 / 'check.json'),
                                 ('3XS', V84 / 'stl' / '3XS' / 'worn.stl', V84 / 'check-3XS.json'),
                                 ('XXS', V84 / 'stl' / 'XXS' / 'worn.stl', V84 / 'check-XXS.json'),
                                 ('XS', V84 / 'stl' / 'XS' / 'worn.stl', V84 / 'check-XS.json'),
                                 ('S', V84 / 'stl' / 'S' / 'worn.stl', V84 / 'check-S.json'),
                                 ('L', V84 / 'stl' / 'L' / 'worn.stl', V84 / 'check-L.json'),
                                 ('XL', V84 / 'stl' / 'XL' / 'worn.stl', V84 / 'check-XL.json')):
        if not (worn.exists() and chk_path.exists()):
            continue
        chk = json.loads(chk_path.read_text(encoding='utf-8'))
        mc = chk['mass_and_cog_estimate']
        env = chk['envelope_mm']
        xs, ys, bottom, top = load_stl_design([worn])
        out.append({
            'key': f'v84_{size}', 'name': f'v84 {size} (alt yüz R {env["skin_radius"]:g} mm)',
            'size': size, 'xs': xs, 'ys': ys, 'bottom': bottom, 'top': top,
            'pins': [tuple(env['strap_pin_xz'][0]), tuple(env['strap_pin_xz'][1])], 'strap_w': 22.0,
            'skin_half_x': env['chord_at_skin'] / 2,
            'mass_g': mc['body_mass_g'], 'mass_note': f'v84 {size} check kütle tablosu',
            'cog': tuple(mc['cog_mm']), 'strap_center_y': env['strap_center_y'],
            # Yaylı PPG adası: Ø10 mm disk, 0,7 mm dışarıda, yay kuvveti ≈0,15 N -> ≈1,9 kPa üst sınır.
            'floating_ppg': {'center': (0.0, 11.5), 'radius': 5.0, 'proud_mm': 0.7, 'cap_kPa': 1.9},
        })
    return out


# ---- Alt yüz eğriliği taraması (beden kararı) ----
def synthetic_pod(r_under, half=23.0, length=35.0, t=9.5, ski=(0.4, 2.5), grooves=(-21, 21), groove_w=1.4):
    """v84 biçiminde sentetik gövde: R yarıçaplı alt yüz, karesel uç kalkışı, boyuna kanallar,
    yaylı PPG adası (Ø11,2 açıklık), yan yaylı pimler. Gerçek STL ile ±0,2 kPa içinde (M için denetlendi)."""
    xs = np.arange(-26, 26.001, GRID)
    ys = np.arange(-1, length + 1.001, GRID)
    gx, gy = np.meshgrid(xs, ys)
    inside = (np.abs(gx) <= half) & (gy >= 0) & (gy <= length)
    zb = np.sqrt(r_under ** 2 - gx ** 2) - r_under
    if ski and ski[0] > 0:
        u0 = np.clip(1 - gy / ski[1], 0, 1)
        u1 = np.clip(1 - (length - gy) / ski[1], 0, 1)
        zb = zb + ski[0] * (u0 ** 2 + u1 ** 2)
    for ph in grooves:
        xc = r_under * math.sin(math.radians(ph))
        inside &= ~(np.abs(gx - xc) <= groove_w / 2 / math.cos(math.radians(ph)))
    ring = np.hypot(gx, gy - 11.5)
    inside &= ~((ring > 5.0) & (ring <= 5.6))
    ph = math.asin(half / r_under) - math.radians(3.0)
    rp = r_under + 2.25
    return {
        'key': f'R{r_under:g}', 'name': f'R{r_under:g}', 'xs': xs, 'ys': ys,
        'bottom': np.where(inside, zb, np.nan), 'top': np.where(inside, zb + t, np.nan),
        'pins': [(-rp * math.sin(ph), rp * math.cos(ph) - r_under), (rp * math.sin(ph), rp * math.cos(ph) - r_under)],
        'strap_w': 22.0, 'skin_half_x': half, 'mass_g': 16.6, 'mass_note': 'sentetik',
        'cog': (0.0, length / 2, 2.5), 'strap_center_y': length / 2,
        'floating_ppg': {'center': (0.0, 11.5), 'radius': 5.0, 'proud_mm': 0.7, 'cap_kPa': 1.9},
    }


SIZE_GRID = [142.3, 148.0, 154.0, 160.0, 165.0, 170.0, 176.0, 183.0, 191.0]
SHAPE_GRID = [0.62, 0.66, 0.70, 0.74, 0.78]
ADULT_SIZES = ('XS', 'S', 'M', 'L', 'XL')
CHILD_SIZES = ('3XS', 'XXS')
SIZE_ORDER = CHILD_SIZES + ADULT_SIZES
# Çocuk bilekleri: Kayseri'de 6-17 yaş Türk çocuklarında ortalama bilek çevresi erkeklerde 13,0-16,8 cm,
# kızlarda 12,5-15,5 cm (Öztürk vd. 2017). 6 yaş ortalaması ≈125-130 mm; ince bilekli 6 yaş için 115 mm
# alt uç olarak alındı (yüzdelik tablosu doğrulanmalı).
CHILD_GRID = [115.0, 120.0, 125.0, 130.0, 135.0, 140.0]
# İleri yaşta deri altı doku incelir: aynı gövde kemiğe daha yakın, daha sert bir yatağa basar.
FRAGILE_TISSUE_KPA_PER_MM = 25.0
LOOSE_TENSION_N = 1.0


def size_matched(ds, circumferences=None, allowed=ADULT_SIZES, a_ws=ASSUMPTIONS, tension=None):
    """Her bilek (çevre x kesit biçimi) için en iyi oturan beden: beden tarağının yaptırdığı seçim.

    Beden bilek çevresine göre değil, bilek sırtının eğriliğine göre seçilir; bu yüzden aynı çevrede
    basık ve yuvarlak bilekler farklı beden alabilir.
    """
    by_size = {d['size']: d for d in ds if d.get('size') and d['size'] in allowed}
    if len(by_size) < 2:
        return None
    rahat = ASSUMPTIONS['strap_tension_N']['rahat'] if tension is None else tension
    rows = []
    for c in (SIZE_GRID if circumferences is None else circumferences):
        for ratio in SHAPE_GRID:
            a, b = wrist_from_circumference(c, ratio)
            ev = {sz: evaluate(d, c, ratio, rahat, a_ws) for sz, d in by_size.items()}
            best = min(ev, key=lambda k: ev[k]['p_peak_kPa'])
            tight = evaluate(by_size[best], c, ratio, ASSUMPTIONS['strap_tension_N']['siki'], a_ws)
            e = ev[best]
            rows.append({'wrist_mm': c, 'depth_to_breadth': ratio, 'dorsal_radius_mm': round(a * a / b, 1),
                         # Gövdenin alt yüz yarı kirişi bileğin yarı genişliğinden büyükse gövde bileğin
                         # yanlarından taşar (pozitif değer, tek yanda mm).
                         'wrist_half_width_mm': round(a, 1),
                         'body_overhang_mm': round(by_size[best]['skin_half_x'] - a, 1),
                         'size': best, 'p_peak_kPa': e['p_peak_kPa'], 'p_mean_kPa': e['p_mean_kPa'],
                         'p_peak_tight_kPa': tight['p_peak_kPa'], 'gap_p95_mm': e['gap_p95_mm'],
                         'height_edge_above_skin_mm': e['height_edge_above_skin_mm'],
                         'ppg_island_in_contact': e['ppg_island_in_contact'],
                         'all_sizes_peak_kPa': {k: v['p_peak_kPa'] for k, v in ev.items()}})
    limit = ASSUMPTIONS['pressure_limits_kPa']['kilcal_kapanma_tepe']
    bands = {}
    for r in rows:
        bands.setdefault(r['size'], []).append(r['dorsal_radius_mm'])
    central = [r for r in rows if 0.66 <= r['depth_to_breadth'] <= 0.74]
    return {
        'sizes': [z for z in SIZE_ORDER if z in by_size],
        'rows': rows,
        'dorsal_radius_band_by_size_mm': {k: [min(v), max(v)] for k, v in sorted(bands.items())},
        'worst_peak_kPa': max(r['p_peak_kPa'] for r in rows),
        'worst_mean_kPa': max(r['p_mean_kPa'] for r in rows),
        'worst_peak_central_shapes_kPa': max(r['p_peak_kPa'] for r in central),
        'within_peak_limit': sum(1 for r in rows if r['p_peak_kPa'] <= limit),
        'count': len(rows),
        'over_limit': [{k: r[k] for k in ('wrist_mm', 'depth_to_breadth', 'dorsal_radius_mm', 'size', 'p_peak_kPa')}
                       for r in rows if r['p_peak_kPa'] > limit],
        'all_islands_in_contact': all(r['ppg_island_in_contact'] for r in rows),
    }


def child_wrists(ds):
    """Çocuk bilekleri (115-140 mm): yalnız yetişkin bedenleriyle ve çocuk bedenleri eklenince.

    Basınç tek ölçüt değildir: gövdenin alt yüz kirişi (≈46 mm) bileğin genişliğini aşarsa gövde yanlardan
    taşar; taşan bilekler ayrıca sayılır. Bu bileklerde bileklik önkolun daha geniş yerine takılmalıdır.
    """
    have = {d['size'] for d in ds if d.get('size')}
    if not set(CHILD_SIZES) <= have:
        return None
    adult = size_matched(ds, CHILD_GRID, ADULT_SIZES)
    full = size_matched(ds, CHILD_GRID, SIZE_ORDER)
    limit = ASSUMPTIONS['pressure_limits_kPa']['kilcal_kapanma_tepe']
    by_c = {}
    for r_a, r_f in zip(adult['rows'], full['rows']):
        e = by_c.setdefault(str(int(r_f['wrist_mm'])), {'adult_only_worst_peak_kPa': 0.0, 'with_child_sizes_worst_peak_kPa': 0.0,
                                                         'within_limit': 0, 'count': 0, 'max_overhang_mm': -99.0})
        e['adult_only_worst_peak_kPa'] = max(e['adult_only_worst_peak_kPa'], r_a['p_peak_kPa'])
        e['with_child_sizes_worst_peak_kPa'] = max(e['with_child_sizes_worst_peak_kPa'], r_f['p_peak_kPa'])
        e['within_limit'] += r_f['p_peak_kPa'] <= limit
        e['count'] += 1
        e['max_overhang_mm'] = max(e['max_overhang_mm'], r_f['body_overhang_mm'])
    fits = [r for r in full['rows'] if r['p_peak_kPa'] <= limit and r['body_overhang_mm'] <= 0.0]
    # +25 mm önkola kaydırılmış çocuk takma modeli: bilek çizgisinden ~25 mm yukarıda önkol çevresi
    # çocuklarda tipik +%12 daha geniştir (konservatif koniklik varsayımı); bu konumda taşma ve basınç azalır.
    forearm_grid = [round(c * 1.12, 1) for c in CHILD_GRID]
    forearm_full = size_matched(ds, forearm_grid, SIZE_ORDER)
    forearm_fits = [r for r in forearm_full['rows'] if r['p_peak_kPa'] <= limit and r['body_overhang_mm'] <= 0.0]
    return {
        'source': 'Öztürk A. vd. (2017), J Clin Res Pediatr Endocrinol 9(4):329-336: 6-17 yaş ortalama bilek çevresi '
                  'erkek 13,0-16,8 cm, kız 12,5-15,5 cm',
        'grid_mm': CHILD_GRID, 'shapes': SHAPE_GRID, 'count': full['count'],
        'adult_sizes_only': {k: adult[k] for k in ('within_peak_limit', 'worst_peak_kPa', 'worst_mean_kPa')},
        'with_child_sizes': {k: full[k] for k in ('within_peak_limit', 'worst_peak_kPa', 'worst_mean_kPa',
                                                  'dorsal_radius_band_by_size_mm', 'all_islands_in_contact')},
        'within_limit_and_no_overhang': len(fits),
        'forearm_shift_25mm': {
            'assumption': 'Önkol +25 mm proksimalde çevre +%12 genişler (varsayım, fiziksel ölçümle doğrulanmalı)',
            'effective_circumference_grid_mm': forearm_grid,
            'within_peak_limit': forearm_full['within_peak_limit'],
            'within_limit_and_no_overhang': len(forearm_fits),
            'count': forearm_full['count'],
            'worst_peak_kPa': forearm_full['worst_peak_kPa'],
            'worst_mean_kPa': forearm_full['worst_mean_kPa'],
            'max_overhang_mm': max(r['body_overhang_mm'] for r in forearm_full['rows']),
            'max_edge_height_mm': max(r['height_edge_above_skin_mm'] for r in forearm_full['rows']),
        },
        'breakaway_safety_spec': {
            'applies_to': ['3XS', 'XXS'],
            'target_release_force_N': [15.0, 25.0],
            'normal_wear_tension_N': ASSUMPTIONS['strap_tension_N']['rahat'],
            'static_retention_sf': round(15.0 / ASSUMPTIONS['strap_tension_N']['rahat'], 1),
            'play_shock_30m_s2_N': round(0.0175 * 30.0, 2),
            'dynamic_retention_sf': round(15.0 / (0.0175 * 30.0), 1),
            'mechanism': 'Kalibreli hızlı ayrılan (breakaway) manyetik/cırt bağlantı; oyun alanı/kapı kolu takılmasında '
                         'bilek sıkışmasını önler (EN 14682 / ASTM F1816 ilkesi; dinamometreyle doğrulanmalı)',
        },
        'by_circumference': by_c,
        'rows': full['rows'],
    }


def free_extension_angle_deg(design, y_crease, a, b):
    """Dorsal el sırtının bilek çizgisinden (y_crease, z=0) yukarı doğru bükülürken gövdenin distal
    profiline ilk değdiği serbest ekstansiyon açısı (derece).

    El sırtı y_crease noktasından yukarı-proksimale doğru z = (y_crease - y) * tan(theta) düzlemiyle
    yaklaşır (küçük/orta açılarda muhafazakâr üst-profil çarpışma sınırı; yumuşak doku katlanması dahil değildir).
    """
    xs, ys, bottom, top = design['xs'], design['ys'], design['bottom'], design['top']
    zw = skin_z(xs, a, b)[None, :].repeat(len(ys), axis=0)
    over_skin = np.isfinite(bottom) & (zw > -1e8)
    shift = float(np.nanmax(np.where(over_skin, zw - bottom, -np.inf)))
    # Merkez eksen şeridi (|x| <= 12 mm): el sırtı ekstansiyonda ilk buraya temas eder
    mid_cols = np.abs(xs) <= 12.0
    sub_top = top[:, mid_cols]
    valid = np.isfinite(sub_top)
    if not valid.any():
        return 90.0
    gy = np.broadcast_to(ys[:, None], sub_top.shape)[valid]
    gz = (sub_top + shift)[valid]
    # Gövde bilek çizgisini geçiyorsa nötr konumda (0°) bile el sırtına taşar
    if np.any(gy >= y_crease):
        return 0.0
    dy = y_crease - gy
    # Yalnız cildin üstündeki noktalar (gz > 0) ekstansiyonu sınırlar
    pos = gz > 0.0
    if not np.any(pos):
        return 90.0
    # Rijit eklem-merkezli kinematik: eklem merkezi (y_crease, -b); el sırtı nötrde (theta=0)
    # y_crease'ten +Y'ye gider. theta ekstansiyonda dorsal el yüzünün z yüksekliğindeki en proksimal
    # y konumu y_hand(z) = y_crease + (z + b)/tan(theta) - b/sin(theta) olur.
    # Temas koşulu: y_hand(gz) <= gy  <=>  b/sin(theta) - (gz + b)/tan(theta) >= y_crease - gy.
    du = y_crease - gy[pos]
    zp = gz[pos] + b
    for deg in range(1, 91):
        th = math.radians(deg)
        lhs = b / math.sin(th) - zp / math.tan(th)
        if np.any(lhs >= du):
            return float(deg - 1)
    return 90.0


def wrist_kinematics_analysis(ds):
    """Ulna başı (ulnar styloid) açıklığı, beyaz baston/klavye ekstansiyon açısı ve yen takılma analizi.

    Not: Eklem-merkezli rijit kinematik modeldir (ekstansiyonda yumuşak doku katlanması ayrıca ölçülmemiştir).
    """
    c_ref = ASSUMPTIONS['wrist_circumference_mm']['F_P50']
    a_ref, b_ref = wrist_from_circumference(c_ref, ASSUMPTIONS['wrist_depth_to_breadth'])
    # Ulna başı (ulnar styloid): yetişkinde dorsal bilek çizgisinden ~11-13 mm proksimalde, ulnar kenarda (~0,75-0,95 a)
    ulnar_styloid_from_crease_mm = round(0.075 * c_ref, 1)  # P50 kadın: 11,6 mm
    by_design = {}
    for d in ds:
        rows = np.where(np.isfinite(d['bottom']).any(axis=1))[0]
        y_dist = float(d['ys'][rows[-1]])
        y_prox = float(d['ys'][rows[0]])
        # 1) Standart takma: kayış ekseni bilek çizgisinden 20 mm proksimalde
        y_crease_std = d['strap_center_y'] + ASSUMPTIONS['strap_center_proximal_to_wrist_crease_mm']
        ext_std = free_extension_angle_deg(d, y_crease_std, a_ref, b_ref)
        # 2) Bir parmak eni kuralı: distal kenar bilek çizgisinden 15 mm proksimalde
        y_crease_finger = y_dist + ASSUMPTIONS['finger_width_clearance_mm']
        ext_finger = free_extension_angle_deg(d, y_crease_finger, a_ref, b_ref)
        # Ulna başı açıklığı: bir parmak kuralıyla distal kenar ulna başının gerisinde kalır
        ulnar_clear_finger_mm = round(ASSUMPTIONS['finger_width_clearance_mm'] - ulnar_styloid_from_crease_mm, 1)
        ev = evaluate(d, c_ref, ASSUMPTIONS['wrist_depth_to_breadth'], ASSUMPTIONS['strap_tension_N']['rahat'])
        by_design[d['key']] = {
            'body_length_mm': round(y_dist - y_prox, 1),
            'distal_clearance_standard_mm': round(y_crease_std - y_dist, 1),
            'free_extension_standard_deg': ext_std,
            'free_extension_finger_rule_deg': ext_finger,
            'clears_typing_20deg_finger_rule': ext_finger >= 20.0,
            'clears_white_cane_25deg_finger_rule': ext_finger >= 25.0,
            'clears_chair_pushup_60deg_finger_rule': ext_finger >= 60.0,
            'ulnar_styloid_clearance_finger_rule_mm': ulnar_clear_finger_mm,
            'height_max_above_skin_mm': ev['height_max_above_skin_mm'],
            'height_edge_above_skin_mm': ev['height_edge_above_skin_mm'],
            'sleeve_glide_pass': ev['height_max_above_skin_mm'] <= 11.0 and ev['height_edge_above_skin_mm'] <= 8.5,
        }
    return {
        'model_note': 'Rijit bilek eklemi kinematik modeli (P50 kadın 154 mm bilek, b=20,0 mm); fiziksel gonyometre ölçümü değildir.',
        'reference_wrist_mm': c_ref,
        'ulnar_styloid_assumed_from_crease_mm': ulnar_styloid_from_crease_mm,
        'activity_extension_targets_deg': {
            'typing_keyboard': 20.0,
            'white_cane_grip_and_sweep': 25.0,
            'elderly_chair_pushup': 60.0,
        },
        'volar_typing_comfort': {
            'recommended_strap': '22 mm nefes alan örgü cırtlı kayış (sport loop) veya düz manyetik halka; metal toka yok',
            'volar_stack_thickness_mm': 1.6,
            'hard_buckle_thickness_mm': 0.0,
            'traditional_tang_buckle_mm': 4.8,
            'carpal_tunnel_point_load_avoided': True,
        },
        'by_design': by_design,
    }


def thermal_and_microclimate():
    """Analitik cilt temas sıcaklığı (Delta-T), ısıl efüzivite (soğuk şok) ve ter mikroiklim modeli.

    Dürüstlük notu: Toplu dirençli (lumped-parameter) analitik ısı modelidir; fiziksel termokupl
    veya iklim odası ölçümü yapılmamıştır.
    """
    # Gövde ısı yolları: alt yüz A_skin = 14,5 cm², üst/yan ortam A_amb = 20,0 cm²
    a_skin = 14.5e-4          # m²
    a_amb = 20.0e-4           # m²
    h_amb = 10.5              # W/(m²·K) doğal taşınım + ışınım
    r_top_wall = 2.5          # K/W (1,0 mm PC üst kapak + iç yayılım)
    r_to_amb = r_top_wall + 1.0 / (h_amb * a_amb)  # ≈50,1 K/W
    r_pcb_to_floor = 16.0     # K/W (PCB-taban hava aralığı + 1,0 mm PC taban + yan iletim)
    h_skin_perf = 38.0        # W/(m²·K) bilek derisi kanlanma ısı transferi (varsayım)
    r_skin_blood = 1.0 / (h_skin_perf * a_skin)    # ≈18,1 K/W
    # Paralel ısı bölüşümü: P_down = P * R_to_amb / (R_to_amb + R_pcb_to_floor + R_skin_blood)
    down_frac = r_to_amb / (r_to_amb + r_pcb_to_floor + r_skin_blood)
    r_skin_eff = down_frac * r_skin_blood  # K/W (cilt yüzeyi sıcaklık artışı / toplam güç)

    scenarios_w = {
        'idle_ble_ppg_35mW': 0.035,
        'daily_reading_1_per_min_180mW': 0.180,
        'heavy_lte_camera_unthrottled_650mW': 0.650,
        'heavy_lte_with_comfort_guard_340mW': 0.340,
    }
    ambients = {
        'indoor_23C': {'t_amb_C': 23.0, 't_skin_base_C': 33.5},
        'summer_30C': {'t_amb_C': 30.0, 't_skin_base_C': 35.0},
    }
    thermal_rows = {}
    for amb_k, amb in ambients.items():
        per = {}
        for sk, p_w in scenarios_w.items():
            dt = p_w * r_skin_eff
            t_skin = amb['t_skin_base_C'] + dt
            per[sk] = {
                'power_mW': round(p_w * 1000.0, 1),
                'delta_T_skin_C': round(dt, 2),
                't_skin_steady_C': round(t_skin, 2),
                'imperceptible_under_2C_rise': dt < 2.0,
                'below_comfort_guard_warm_40C': t_skin < 40.0,
                'below_iec_62368_43C': t_skin < 43.0,
            }
        thermal_rows[amb_k] = per

    # Isıl efüzivite e = sqrt(k * rho * cp) [W·s^0.5/(m²·K)] — ilk takışta soğukluk algısı
    e_skin = 1200.0
    t_skin_init = 33.5
    t_mat_init = 20.0
    materials = {
        'aluminum_6061': {'k': 167.0, 'rho': 2700.0, 'cp': 896.0},
        'stainless_316L': {'k': 15.0, 'rho': 8000.0, 'cp': 500.0},
        'polycarbonate_matte_v84': {'k': 0.20, 'rho': 1200.0, 'cp': 1200.0},
        'lsr_40A_ppg_membrane': {'k': 0.16, 'rho': 1130.0, 'cp': 1460.0},
        'woven_nylon_sport_loop': {'k': 0.08, 'rho': 600.0, 'cp': 2000.0},
    }
    effusivity = {}
    for mk, prop in materials.items():
        e_m = math.sqrt(prop['k'] * prop['rho'] * prop['cp'])
        t_contact = (e_skin * t_skin_init + e_m * t_mat_init) / (e_skin + e_m)
        effusivity[mk] = {
            'effusivity_Ws05_m2K': round(e_m, 1),
            'initial_contact_T_C': round(t_contact, 2),
            'cold_shock_delta_C': round(t_contact - t_skin_init, 2),
            'low_cold_shock': (t_skin_init - t_contact) < 4.5,
        }

    return {
        'model_note': 'Analitik toplu dirençli (lumped-parameter) ısı ve efüzivite modeli; fiziksel ısıl ölçüm değildir.',
        'thermal_resistance_K_per_W': {
            'R_to_ambient': round(r_to_amb, 2),
            'R_pcb_to_floor': r_pcb_to_floor,
            'R_skin_to_blood': round(r_skin_blood, 2),
            'downward_heat_fraction': round(down_frac, 3),
            'effective_skin_rise_K_per_W': round(r_skin_eff, 2),
        },
        'limits_C': {
            'warm_perception_rise_C': 2.0,
            'comfort_guard_warm_C': 40.0,
            'comfort_guard_hot_C': 41.0,
            'comfort_guard_critical_C': 42.0,
            'iec_62368_1_over_8h_C': 43.0,
        },
        'steady_state_scenarios': thermal_rows,
        'contact_effusivity_20C_band_on_33_5C_skin': effusivity,
        'skin_contact_material_spec': {
            'underside': 'Mat saten mikro-dokulu (Ra 1,6-3,2 µm) biyouyumlu PC veya PA12 (ISO 10993 değerlendirmesi gerekir); nikel ve kaplama boyası yok',
            'ppg_membrane': 'Platin kürlü 40 Shore A LSR (ör. WACKER SILPURAN 6000/40 adayı, son parça testi gerekir)',
            'strap': 'Yıkanabilir, nefes alan örgü naylon cırtlı kayış (sport loop); metal toka yok',
            'sweat_channels': {
                'count': 2,
                'profile': 'yarı-eliptik yumuşak kenarlı (±21°)',
                'width_mm': 1.52,
                'depth_mm': 0.35,
                'combined_cross_section_mm2': round(2 * 0.5 * math.pi * 0.76 * 0.35, 3),
                'vented_width_fraction': round((2 * 1.52) / 46.0, 3),
                'open_ends_mm': 0.4,
            },
        },
    }


def haptic_optical_and_dock(ds):
    """Haptik/akustik aktarım, az ışık parlama-önleyici optik ve tek elle görmeden şarj beşiği analizi."""
    # Z-LRA (180 Hz rezonans, tepe kuvveti ≈0,35 N tipik varsayım): gövde hafifledikçe bileğe aktarılan ivme artar
    f_lra_n = 0.35
    haptic_by_design = {}
    for d in ds:
        a_g = f_lra_n / (d['mass_g'] * 1e-3 * 9.81)
        haptic_by_design[d['key']] = {
            'mass_g': round(d['mass_g'], 2),
            'estimated_peak_body_accel_g': round(a_g, 2),
        }

    # Az ışık parlama-önleyici optik geometri (hissedilmez84.scad)
    led_sep_mm = 5.2
    diffuser_area_mm2 = 2.6 * 2.8  # görünür açıklık 7,28 mm² (iç difüzör 3,1x3,2 = 9,92 mm²)
    bare_die_area_mm2 = 1.0
    recess_depth_mm = 1.6
    cutoff_half_deg = round(math.degrees(math.atan2(1.4, recess_depth_mm)), 1)
    glare_angles = {f'{dist}mm': round(math.degrees(math.atan2(led_sep_mm, 2.0 * dist)), 2) for dist in (150, 200, 300)}

    # Beşik kol çevresi ve tek elle çıkarma kuvveti (check*.json'dan tüm 7 beden)
    dock_sizes = {}
    for sz, p in (('3XS', V84 / 'check-3XS.json'), ('XXS', V84 / 'check-XXS.json'), ('XS', V84 / 'check-XS.json'),
                  ('S', V84 / 'check-S.json'), ('M', V84 / 'check.json'), ('L', V84 / 'check-L.json'),
                  ('XL', V84 / 'check-XL.json')):
        if not p.exists():
            continue
        env = json.loads(p.read_text(encoding='utf-8')).get('envelope_mm', {})
        if 'dock_arm_perimeter_mm' in env:
            dock_sizes[sz] = {
                'arm_perimeter_mm': env['dock_arm_perimeter_mm'],
                'min_wrist_loop_mm': env['dock_min_wrist_loop_mm'],
                'loop_clearance_mm': env['dock_loop_clearance_mm'],
                'fits_closed_loop': env['dock_loop_ok'],
                'strap_pin_height_above_skin_mm': env.get('strap_pin_height_above_skin_mm'),
            }

    return {
        'model_note': 'Analitik mekanik/optik/manyetik model; fiziksel LRA ivmeölçer, optik fotometre ve çekme testi yapılmamıştır.',
        'haptic_and_acoustic': {
            'lra_assumed_peak_force_N': f_lra_n,
            'by_design': haptic_by_design,
            'rattle_isolation_specs': {
                'key_caps': '0,25 mm boşluk + esnek silikon etek sönümlemesi (180 Hz LRA vuruşunda tıkırtı yok)',
                'ppg_island': 'LSR zar + ≈0,15 N yay ön yükü (boşluk/oynama yok)',
                'privacy_shutter': '0,8-1,5 N sürtünme/çentik tutuşu (ceple/yenle kaymaz, titreşimde zırıldamaz)',
                'housing_seam': 'Viskoelastik PSA conta bandı (kabuk tınısını sönümler)',
            },
        },
        'low_light_optical_baffle': {
            'led_to_camera_offset_mm': led_sep_mm,
            'nose_tilt_deg': 40.0,
            'opaque_septum_wall_inner_mm': 1.15,
            'opaque_septum_wall_outer_mm': 1.05,
            'recess_depth_mm': recess_depth_mm,
            'anti_glare_cutoff_half_angle_deg': cutoff_half_deg,
            'visible_diffuser_area_mm2': round(diffuser_area_mm2, 2),
            'peak_luminance_reduction_vs_bare_die_x': round(diffuser_area_mm2 / bare_die_area_mm2, 1),
            'specular_off_axis_angle_deg': glare_angles,
            'visibility_beacon_dual_use': True,
        },
        'blind_donning_and_dock': {
            'pinch_free_fastening': 'Tek elle kapalı halka örgü cırt (0 N ince cımbız kuvveti; artrit/tremor uyumlu)',
            'tactile_orientation': 'Distal 40° kamera/kapak/LED burnu + proksimal 0,55 mm yuvarlatılmış yön işareti + sol STOP çubuk / sağ READ nokta',
            'dock_one_hand_pull_target_N': [2.5, 3.8],
            'dock_arthritis_pull_limit_N': 5.0,
            'dock_pogo_total_force_N': 1.5,
            'dock_net_seating_margin_N': [1.0, 2.3],
            'dock_ballast_plus_body_g': 230.0,
            'dock_silicone_pad_friction_mu': 0.85,
            'dock_horizontal_slip_resistance_N': round(0.230 * 9.81 * 0.85, 2),
            'dock_lead_in_taper_mm': 6.5,
            'dock_sizes': dock_sizes,
            'all_sizes_fit_closed_loop': bool(dock_sizes) and all(v['fits_closed_loop'] for v in dock_sizes.values()),
        },
    }


def fragile_skin(ds):
    """İleri yaş / ince doku duyarlılığı: doku yatağı 15 yerine 25 kPa/mm; rahat (1,5 N) ve gevşek (1,0 N) kayış."""
    stiff = dict(ASSUMPTIONS, tissue_winkler_kPa_per_mm=FRAGILE_TISSUE_KPA_PER_MM)
    out = {'tissue_winkler_kPa_per_mm': FRAGILE_TISSUE_KPA_PER_MM}
    for name, tension in (('rahat_1_5N', ASSUMPTIONS['strap_tension_N']['rahat']), ('gevsek_1_0N', LOOSE_TENSION_N)):
        sm = size_matched(ds, SIZE_GRID, SIZE_ORDER, stiff, tension)
        if sm is None:
            return None
        out[name] = {k: sm[k] for k in ('within_peak_limit', 'count', 'worst_peak_kPa', 'worst_mean_kPa',
                                        'all_islands_in_contact')}
        target = ASSUMPTIONS['pressure_limits_kPa']['gunluk_hedef_ortalama']
        out[name]['mean_within_daily_target'] = sum(1 for r in sm['rows'] if r['p_mean_kPa'] <= target)
    return out


def radius_sweep():
    ratio = ASSUMPTIONS['wrist_depth_to_breadth']
    tension = ASSUMPTIONS['strap_tension_N']['rahat']
    wrists = {k: v for k, v in ASSUMPTIONS['wrist_circumference_mm'].items() if k != 'source'}
    table = {}
    for r in (38, 40, 42, 44, 46, 47, 48):
        d = synthetic_pod(float(r))
        table[str(r)] = {k: {m: evaluate(d, c, ratio, tension)[m] for m in ('p_peak_kPa', 'p_mean_kPa', 'gap_p95_mm')}
                         for k, c in wrists.items()}
    worst = {r: max(v['p_peak_kPa'] for v in per.values()) for r, per in table.items()}
    grid = {}
    for r in (38, 39, 44, 46, 47):
        d = synthetic_pod(float(r))
        grid[str(r)] = {str(c): evaluate(d, c, ratio, tension)['p_peak_kPa'] for c in SIZE_GRID}
    return {'note': 'v84 biçiminde sentetik gövde (kalkış, kanal, ada açıklığı dahil), rahat kayış',
            'single_radius': table, 'worst_peak_by_radius_kPa': worst, 'peak_by_circumference_kPa': grid}


# ---- SVG kesit çizimi ----
def section_svg(ds, wrist_key='F_P50'):
    c = ASSUMPTIONS['wrist_circumference_mm'][wrist_key]
    a, b = wrist_from_circumference(c, ASSUMPTIONS['wrist_depth_to_breadth'])
    scale = 4.0
    panel_w, panel_h = 380, 300
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{panel_w * len(ds)}" height="{panel_h + 40}" '
        f'viewBox="0 0 {panel_w * len(ds)} {panel_h + 40}" font-family="sans-serif">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
    ]
    for i, d in enumerate(ds):
        ox = i * panel_w + panel_w / 2
        oy = 150
        xs, ys, bottom, top = d['xs'], d['ys'], d['bottom'], d['top']
        j = int(np.argmin(np.abs(ys - d['strap_center_y'])))
        zw = skin_z(xs, a, b)
        shift = float(np.nanmax(np.where(np.isfinite(bottom) & (zw[None, :] > -1e8),
                                          zw[None, :] - bottom, -np.inf)))
        # bilek elipsi
        t = np.linspace(0, 2 * math.pi, 240)
        ex = a * np.cos(t)
        ez = -b + b * np.sin(t)
        pts = ' '.join(f'{ox + x * scale:.1f},{oy - z * scale:.1f}' for x, z in zip(ex, ez))
        parts.append(f'<polygon points="{pts}" fill="#f3d9c6" stroke="#b07a5a" stroke-width="1.5"/>')
        # gövde kesiti
        cols = np.where(np.isfinite(bottom[j]) & np.isfinite(top[j]))[0]
        if len(cols):
            upper = [(xs[k], top[j, k] + shift) for k in cols]
            lower = [(xs[k], bottom[j, k] + shift) for k in cols[::-1]]
            poly = ' '.join(f'{ox + x * scale:.1f},{oy - z * scale:.1f}' for x, z in upper + lower)
            parts.append(f'<polygon points="{poly}" fill="#3d4b5c" fill-opacity="0.85" stroke="#1d2530"/>')
        parts.append(f'<text x="{ox:.0f}" y="{panel_h + 10}" text-anchor="middle" font-size="14">{d["name"]}</text>')
    parts.append(f'<text x="10" y="{panel_h + 32}" font-size="12" fill="#555">Kayış ekseni kesiti, '
                 f'bilek çevresi {c:.0f} mm ({wrist_key}), ölçek {scale:.0f} px/mm</text>')
    parts.append('</svg>')
    return '\n'.join(parts) + '\n'


def main():
    ds = designs()
    ratio = ASSUMPTIONS['wrist_depth_to_breadth']
    results = {}
    for d in ds:
        per = {}
        for wk, wc in ASSUMPTIONS['wrist_circumference_mm'].items():
            if wk == 'source':
                continue
            per[wk] = {tn: evaluate(d, wc, ratio, tv) for tn, tv in ASSUMPTIONS['strap_tension_N'].items()}
        sens = {}
        for r in ASSUMPTIONS['wrist_depth_to_breadth_sensitivity']:
            sens[str(r)] = evaluate(d, ASSUMPTIONS['wrist_circumference_mm']['F_P50'], r,
                                    ASSUMPTIONS['strap_tension_N']['rahat'])
        results[d['key']] = {
            'name': d['name'],
            'mass_g': round(d['mass_g'], 2),
            'mass_note': d['mass_note'],
            'footprint_x_mm': round(float(np.nanmax(np.where(np.isfinite(d['bottom']), d['xs'][None, :], np.nan))
                                          - np.nanmin(np.where(np.isfinite(d['bottom']), d['xs'][None, :], np.nan))), 2),
            'footprint_y_along_forearm_mm': round(float(np.nanmax(np.where(np.isfinite(d['bottom']), d['ys'][:, None], np.nan))
                                                        - np.nanmin(np.where(np.isfinite(d['bottom']), d['ys'][:, None], np.nan))), 2),
            'by_wrist': per,
            'ratio_sensitivity_F_P50_rahat': sens,
        }
    report = {'assumptions': ASSUMPTIONS, 'designs': results, 'size_matched': size_matched(ds),
              'size_matched_all_sizes': size_matched(ds, SIZE_GRID, SIZE_ORDER),
              'child_wrists': child_wrists(ds), 'fragile_skin': fragile_skin(ds),
              'wrist_kinematics': wrist_kinematics_analysis(ds),
              'thermal_and_microclimate': thermal_and_microclimate(),
              'haptic_optical_and_dock': haptic_optical_and_dock(ds),
              'underside_radius_sweep': radius_sweep()}
    V84.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SVG.write_text(section_svg([d for d in ds if d['key'] in ('v82_poc', 'v83_normal', 'v84_M')]), encoding='utf-8')

    hdr = f"{'tasarım':18} {'bilek':6} {'g':>6} {'F N':>5} {'temas%':>7} {'pOrt':>6} {'pTepe':>6} " \
          f"{'boşP95':>8} {'Hmax':>6} {'Hkenar':>6} {'sall.':>6} {'distal':>6} {'prox':>5}"
    print(hdr)
    for k, r in results.items():
        for wk, per in r['by_wrist'].items():
            e = per['rahat']
            print(f"{k:18} {wk:6} {r['mass_g']:6.1f} {e['press_force_N']:5.2f} {100 * e['contact_fraction']:6.1f}% "
                  f"{e['p_mean_kPa']:6.2f} {e['p_peak_kPa']:6.2f} {e['gap_p95_mm']:8.2f} "
                  f"{e['height_max_above_skin_mm']:6.2f} {e['height_edge_above_skin_mm']:6.2f} "
                  f"{e['rock_safety_factor']:6.2f} {e['distal_clearance_at_standard_mm']:6.1f} "
                  f"{e['proximal_edge_from_crease_by_finger_rule_mm']:5.1f}")
    sw = report['underside_radius_sweep']
    print('tek beden en kötü tepe (kPa, sentetik):', {r: round(v, 2) for r, v in sw['worst_peak_by_radius_kPa'].items()})
    sm = report['size_matched']
    if sm:
        print(f"beden eşleşmeli (gerçek STL, rahat kayış, {sm['count']} bilek, bedenler {sm['sizes']}):")
        print('  sırt yarıçapı bandı:', sm['dorsal_radius_band_by_size_mm'])
        print(f"  tepe <= sınır: {sm['within_peak_limit']}/{sm['count']}; en kötü tepe {sm['worst_peak_kPa']:.2f} kPa "
              f"(orta biçimler {sm['worst_peak_central_shapes_kPa']:.2f}); en kötü ort {sm['worst_mean_kPa']:.2f} kPa; "
              f"ada hep temasta: {sm['all_islands_in_contact']}")
        for r in sm['over_limit']:
            print('  sınır üstü:', r)
    sa = report['size_matched_all_sizes']
    if sa:
        print(f"çocuk bedenleri dahil ({sa['sizes']}): tepe <= sınır {sa['within_peak_limit']}/{sa['count']}; "
              f"en kötü tepe {sa['worst_peak_kPa']:.2f} kPa")
    cw = report['child_wrists']
    if cw:
        print(f"çocuk bilekleri ({cw['grid_mm'][0]:g}-{cw['grid_mm'][-1]:g} mm, {cw['count']} bilek): yalnız yetişkin bedenleri "
              f"{cw['adult_sizes_only']['within_peak_limit']}/{cw['count']} (en kötü {cw['adult_sizes_only']['worst_peak_kPa']:.2f} kPa); "
              f"çocuk bedenleriyle {cw['with_child_sizes']['within_peak_limit']}/{cw['count']} "
              f"(en kötü {cw['with_child_sizes']['worst_peak_kPa']:.2f} kPa); sınır içinde ve taşmasız "
              f"{cw['within_limit_and_no_overhang']}/{cw['count']}")
        for c, e in cw['by_circumference'].items():
            print(f"  {c} mm: yetişkin {e['adult_only_worst_peak_kPa']:.2f} -> çocuk bedeniyle "
                  f"{e['with_child_sizes_worst_peak_kPa']:.2f} kPa ({e['within_limit']}/{e['count']}); taşma {e['max_overhang_mm']:+.1f} mm")
    fs = report['fragile_skin']
    if fs:
        for k in ('rahat_1_5N', 'gevsek_1_0N'):
            e = fs[k]
            print(f"ince doku ({fs['tissue_winkler_kPa_per_mm']:g} kPa/mm, {k}): tepe <= sınır {e['within_peak_limit']}/{e['count']}, "
                  f"en kötü tepe {e['worst_peak_kPa']:.2f}, ort hedefte {e['mean_within_daily_target']}/{e['count']}, "
                  f"ada temasta: {e['all_islands_in_contact']}")
    if cw and 'forearm_shift_25mm' in cw:
        fa = cw['forearm_shift_25mm']
        print(f"çocuk önkol +25 mm (+%12 çevre): tepe <= sınır {fa['within_peak_limit']}/{fa['count']}, "
              f"taşmasız {fa['within_limit_and_no_overhang']}/{fa['count']}, en kötü tepe {fa['worst_peak_kPa']:.2f} kPa, "
              f"maks taşma {fa['max_overhang_mm']:+.1f} mm")
    wk = report['wrist_kinematics']['by_design']
    if 'v84_M' in wk and 'v83_normal' in wk:
        print(f"bilek ekstansiyonu (bir parmak / standart): v83 {wk['v83_normal']['free_extension_finger_rule_deg']:.0f}°/"
              f"{wk['v83_normal']['free_extension_standard_deg']:.0f}° -> v84_M "
              f"{wk['v84_M']['free_extension_finger_rule_deg']:.0f}°/{wk['v84_M']['free_extension_standard_deg']:.0f}°")
    th = report['thermal_and_microclimate']
    s_read = th['steady_state_scenarios']['indoor_23C']['daily_reading_1_per_min_180mW']
    s_cg = th['steady_state_scenarios']['summer_30C']['heavy_lte_with_comfort_guard_340mW']
    print(f"ısıl model: günlük okuma (23°C) +{s_read['delta_T_skin_C']:.2f}°C -> {s_read['t_skin_steady_C']:.2f}°C; "
          f"yaz 30°C ComfortGuard {s_cg['t_skin_steady_C']:.2f}°C (< 43°C IEC)")
    hod = report['haptic_optical_and_dock']
    dk = hod['blind_donning_and_dock']
    if dk['dock_sizes']:
        print(f"beşik kapalı halka (tüm 7 beden): uygun={dk['all_sizes_fit_closed_loop']} "
              f"(3XS kol {dk['dock_sizes'].get('3XS', {}).get('arm_perimeter_mm')} mm / min 115 mm)")
    return 0


if __name__ == '__main__':
    sys.exit(main())
