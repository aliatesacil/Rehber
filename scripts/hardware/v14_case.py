#!/usr/bin/env python3
"""v14 saatinin kasası: ölçüleri v14_fit.py'den alıp hardware/v14-anakart/kasa/olcu.scad'a yazar, OpenSCAD ile parçaları üretir ve denetler.

  python scripts/hardware/v14_case.py [--cad]    --cad: stl/ ile kasa-sonuc.json'u yeniden üretir (OPENSCAD ortam değişkeni; ≈1 dk)
Denetlenen: iç içe geçme (parça × kasa), kameranın görüşü, ağın kapalılığı, en ince duvar, su yolları. Hiçbir şey basılmadı, ölçülmedi.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v13_water as v13w  # noqa: E402
import v14_fit as fit  # noqa: E402

CASE = fit.BASE / 'kasa'
SCAD, SIZES, RESULT, STL = CASE / 'kasa.scad', CASE / 'olcu.scad', CASE / 'kasa-sonuc.json', CASE / 'stl'
DOCK, DOCK_V13 = CASE / 'istasyon.scad', fit.BASE.parent / 'v13-modullu' / 'istasyon.scad'
LID, WALL = fit.LID, fit.WALL
PACK, SPEAKER, PULSE = (6.9, 5.5, 37.9, 35.5), (6.9, 20.6, 30.9, 35.6), (38.3, 13.3, 48.7, 19.3)
VIEW_DEG = 69.0                                         # köşegen görüş açısı (iki modülün büyüğü)
S = {
    'ROOM': fit.ROOM, 'WALL': fit.WALL, 'LID': fit.LID, 'BACK': fit.BACK, 'CORNER': 4.0, 'EDGE': 1.2, 'FOOT': 0.2,
    'LIP': 1.0, 'SEAM': 0.2,                            # arka kapak basamağı: dışta kalan duvar; silikon boşluğu
    'CARD_LOW': fit.CARD_Z[0], 'CARD_TOP': fit.CARD_Z[1],
    'HOLES': fit.HOLES, 'BOSS_R': 1.6, 'WALL_BOSS': fit.WALL_BOSS, 'PILOT': 1.3,
    # kamera: 21 mm kablolu, otomatik odaklı OV5640 (DCX FD5640 500W-V11 çizimi: baş 8,5, arka sac 8,7 ± 0,2, boy 5,25 ± 0,2) ve sünger
    'TILT': fit.TILT, 'CAM': 9.1, 'CAM_HEAD': (8.7, fit.DEEP), 'CAM_A': 9.19, 'CAM_Z': 5.3, 'FACE': 2.8, 'FACET': 4.7,
    'CAM_CLEAR': 6.6, 'CAM_GLASS': (8.2, 1.0), 'LENS_D': 2.6, 'LENS_R': 1.0, 'VIEW': VIEW_DEG,
    'WEDGE': [(9.0, -0.01), (9.0, 0.0), (13.3, 5.12), (14.2, 5.12), (14.7, -0.01)],
    'LED': (2.5, 7.0), 'LED_D': 3.0, 'LED_FLANGE': 3.8, 'LED_SEAT': 0.2,
    'MIC': fit.MIC, 'VENT': (37.0, 6.5), 'PORT': 1.2, 'PORT_WALL': 1.2, 'DISH': 5.0, 'FILM': (4.2, 0.2), 'SLEEVE_R': fit.SLEEVE_R, 'SLEEVE_H': 2.7,
    'SPK': SPEAKER, 'SPK_TOP': 9.4, 'GRILLE': (3.0, 4.6, 4.2), 'SPK_FILM': 1.5,
    # DUR anahtarın tam üstündedir; eni ve boyu, esneyen halkası anten şeridinin altına girmesin diye bu kadardır. OKU 0,2 mm kaçıktır
    'NUBS': list(fit.KEYS.values()), 'KEY_READ': (39.5, 29.1), 'KEY_STOP': fit.KEYS['DUR'], 'KEY_D': 6.8, 'KEY_S': (3.8, 6.4), 'KEY_GAP': 0.35, 'KEY_UP': 0.8, 'NUB_LOW': 9.2,
    # zarın yapışan bandı MAT_T kalınlığında: kapak orada LID - MAT_T kalır. Halkanın üstünde WEB_UP boşluk: taşan yapıştırıcı halkayı tutmaz
    'MAT_T': 0.6, 'WEB': 1.0, 'WEB_T': 0.4, 'WEB_UP': 0.4, 'BAND': 1.2, 'MAT_END': 55.2, 'MOULD_VENT': 1.2, 'FACE_WALL': 0.8,
    'PLUG': fit.PLUG, 'NOSE': (15.0, 4.0),              # burun: eni, yüksekliği (satıcının çizimi; 2,0 mm dışarı çıkar)
    'LUG_GAP': 22.5, 'LUG_X': 27.7, 'LUG_T': 3.0, 'LUG_R': 1.9, 'LUG_TOP': 5.0, 'BAR_OUT': 2.6, 'BAR_Z': 1.5, 'BAR_HOLE': 1.2,
    'POSTS': list(fit.POSTS.values()), 'POST_R': fit.POST_R, 'PACK': PACK, 'MOTOR': (44.75, 30.8, 10.0), 'MOTOR_PIT': 0.3,
    'STRIP': fit.STRIP, 'STRIP_W': fit.STRIP_W, 'PULSE': PULSE, 'PULSE_Z': 0.4, 'PULSE_PIT': 0.3, 'PULSE_REG': 0.7,
    'EYE': (41.54, 16.68), 'EYE_GLASS': (9.2, 7.0, 1.0), 'EYE_IN': 0.3, 'RING': 0.7, 'CHIP': (5.6, 3.3),
}
PRINT = {'ust-kabuk': 'shell', 'arka-kapak': 'back', 'kalip-ust': 'mould_top', 'kalip-alt': 'mould_bottom'}    # basılacaklar
OTHER = {'tus-zari': 'keymat', 'mikrofon-kilifi': 'sleeve', 'pencere-kamera': 'window_cam', 'pencere-nabiz': 'window_pulse'}    # dökülen ve kesilen
STATION = {'istasyon-taban': 'base', 'istasyon-yuva': 'nest'}
STATION_PROBES = ('probe_docked', 'probe_path', 'probe_print')
PROBES = ('probe_shell_back', 'probe_shell_parts', 'probe_back_parts', 'probe_view', 'probe_card_path', 'probe_camera_path', 'probe_face', 'probe_ring')
BENT = ('kamera', 'anten yayı', 'mikrofon kılıfı')      # kasa.scad'da ayrı çizilen ya da bastırılınca kısalanlar
OWN = ('vida yuvası', 'direği')                         # kasanın kendi parçaları
CHIPS = {'nabız yongası': ((38.74, 15.03, 44.34, 18.33), -1.15, 0.4), 'nabız regülatörü': ((45.18, 14.0, 48.08, 16.9), -0.6, 0.4),
         'nabız kartı': (PULSE, 0.4, 2.0)}              # v14_wrist.py yerleşimi; kart→kasa x = 48,7 − u, y = 13,3 + v

# Reçine baskı servisinin yazdığı sınırlar (jlc3dp.com, SLA tasarım rehberi, 25 Aralık 2026'da okundu); duvar parçanın boyuna göre değişir
LIMITS = {'duvar_mm': 0.8, 'kucuk_yer_mm': 0.5, 'delik_mm': 1.0, 'direk_mm': 1.0, 'birlesen_bosluk_mm': 0.2}
THIN_OK = {'arka-kapak': [((44.0, 13.0, -1.35), (49.0, 17.2, -0.6))],    # nabız regülatörünün çukuru: 1,6 × 3,2 mm'lik yer, dışında pencere yapışık
           'ust-kabuk': [((38.5, 32.2, 9.2), (55.5, 36.0, 9.9)),         # vida deliklerinin dibi (Ø1,3)
                         ((55.3, 13.5, -0.1), (56.6, 31.5, 0.7))]}      # konnektör yarığının altı: dış yarısı 2,2 mm, iç yarısını epoksi doldurur
# 21 mm'lik modül ve J4 (AFC05-S24FIA-00): ağız ped ortasından 3,785 mm önde, kablo 2,32 mm girer
MODULE = {'boy': 21.0, 'bas': 8.5, 'kalinlik': 5.1, 'sac': 0.2, 'sert_uc': 4.5, 'pay_mm': 0.6}
MOUTH, ENTER, BEND, FOAM = 3.785, 2.32, 1.5, 0.3
RTV_MPA, E_MPA, KEY_N = 1.0, 2000.0, 2.55              # silikonun dayanımı ve reçinenin esnekliği varsayım (v13 su.json); tuşun kuvveti belgeden


SWITCH = {'boy': 2.0, 'boy_payi': 0.25, 'dugme_r': 0.9, 'en_az_n': 2.06, 'strok': 0.2}      # TS-1088R çizimi (arastirma/bom/kucuk.json)
PRINT_TOL, MOULD_TOL, GLUE = 0.2, 0.2, 0.2              # kabuk ve zarın kalıbı ayrı basılır: ikisi de ±0,2 mm (jlc3dp.com SLA sayfası); yapıştırıcı zarı en çok 0,2 mm aşağı iter (varsayım)
SHORE, ASKED = (30, 40, 50), 40                         # hesaplanan sertlikler; istenen: 50'de paylar tuşu basılı tutabilir, 30'da uç ezilir


def keys():
    """Tuş ucu ile anahtar arası: paylar üst üste binerse tuş kendiliğinden basılır mı, parmak ne kadar iter? {sertlik: ...}. Hesap; hiçbir zar dökülmedi.

    Silikonun esnekliği sertlikten (Gent bağıntısı), halka iki ucu dönmeyen şerit (eğilme + kesme), uç ise Ø1,8 düz zımba altında yumuşak blok sayıldı."""
    gap, spread = S['NUB_LOW'] - S['CARD_TOP'] - SWITCH['boy'], SWITCH['boy_payi'] + PRINT_TOL + MOULD_TOL
    low, high = gap - spread - GLUE, gap + spread
    # 1 m suda üst kabuk zarı aşağı, arka kapak tuşun altındaki direkle kartı yukarı iter; kart hiç direnmez sayıldı
    sink = max(sum(v13w.lid_sag_mm({'ic_mm': fit.ROOM, 'kapak_mm': t}, E_MPA, *at) for t in (fit.LID, fit.BACK)) for at in fit.KEYS.values())
    w, h = S['KEY_S']
    rim = max(math.pi * (S['KEY_D'] + S['WEB']), 2 * (w + h - 4) + 2 * math.pi * (1 + S['WEB'] / 2))
    out = {}
    for a in SHORE:
        e = 0.0981 * (56 + 7.62336 * a) / (0.137505 * (254 - 2.54 * a))
        bend, shear = e / 0.75 * rim * (S['WEB_T'] / S['WEB']) ** 3, 5 / 6 * e / 3 * rim * S['WEB_T'] / S['WEB']
        ring, nub = 1 / (1 / bend + 1 / shear), 2 * SWITCH['dugme_r'] * e / 0.75
        travel, far = (v + KEY_N / nub + SWITCH['strok'] for v in (gap, high))
        out[a] = {'e_mpa': round(e, 2), 'aralik_mm': [round(low, 2), round(high, 2)], 'en_dar_itme_n': round(max(0, -low) / (1 / ring + 1 / nub), 2),
                  'suda_itme_n': round(max(0, sink - low) / (1 / ring + 1 / nub) + water()['tusu_su_iter_n'], 2),
                  'inis_mm': round(travel, 2), 'parmak_n': round(KEY_N + ring * travel, 1), 'en_uzak_inis_mm': round(far, 2), 'en_uzak_parmak_n': round(KEY_N + ring * far, 1)}
    return out


def cable():
    """Kamera kablosunun yolu, köşegen (a) boyunca: başın üst kenarından çıkar, 1,5 mm yarıçapla yatar, J4'e girer."""
    j4 = next(r for r in json.loads((fit.BASE / 'yerlesim.json').read_text(encoding='utf-8'))['parcalar'] if r['ref'] == 'J4')
    t, plane = math.radians(fit.TILT), S['FACE'] - FOAM - MODULE['kalinlik'] + MODULE['sac']
    a = S['CAM_A'] - plane * math.sin(t) + MODULE['bas'] / 2 * math.cos(t)
    z = S['CAM_Z'] + plane * math.cos(t) + MODULE['bas'] / 2 * math.sin(t)
    flat, height = a + BEND * math.sin(t), z + BEND * (1 - math.cos(t))
    mouth = (fit.ROOM[0] - j4['x'] + j4['y']) / math.sqrt(2) - MOUTH
    need = BEND * t + mouth + ENTER - flat
    slack = MODULE['boy'] - MODULE['bas'] - need
    free = mouth - (MODULE['sert_uc'] - ENTER) - flat
    return {'gereken_mm': round(need, 2), 'eldeki_mm': MODULE['boy'] - MODULE['bas'], 'pay_mm': round(slack, 2), 'yattigi_z_mm': round(height, 2),
            'tumsek_ust_z_mm': round(height + math.sqrt(max(0.0, 3 / 8 * free * slack)), 2)}


def water():
    """Suyu tutan yerler: yapışma eni, tuşun ve kapağın yükü. Hesap; hiçbir numune suya girmedi."""
    load, (x, y, _) = v13w.loads(), fit.ROOM
    step = fit.WALL - S['LIP'] - S['SEAM']
    rim = 2 * (x + y + 2 * fit.WALL)
    sag = v13w.lid_sag_mm({'ic_mm': fit.ROOM, 'kapak_mm': fit.LID}, E_MPA)
    corner = S['CORNER'] - S['LIP'] - S['SEAM'] - 1 - math.sqrt(2) * (S['CORNER'] - fit.WALL - 1)       # köşede basamak daralır: iki yayın ortaları kaçık
    band = {'ek yeri (taban + kenar)': step + fit.BACK, 'ek yeri köşelerde': corner + fit.BACK, 'hoparlör zarı': S['SPK_FILM'], 'kamera penceresi': (S['CAM_GLASS'][0] - S['CAM_CLEAR']) / 2,
            'nabız penceresi': min(S['EYE_GLASS'][i] - S['CHIP'][i] - 0.4 for i in (0, 1)) / 2,
            'tuş zarı': min(S['BAND'], S['MAT_END'] - S['KEY_STOP'][0] - S['KEY_S'][0] / 2 - S['WEB']),
            'mikrofon ve hava deliği zarı': (S['FILM'][0] - S['PORT']) / 2, 'şarj konnektörü (epoksi)': fit.WALL, 'okuma ışığı (epoksi)': S['FACET'] - S['FACE']}
    return {'yuk_kpa': {k: round(v, 1) for k, v in load.items()}, 'yapisma_eni_mm': {k: round(v, 2) for k, v in band.items()},
            'ek_yeri_mpa': round(load['disa'] / 1000 * x * y / (rim * (step + fit.BACK)), 3),
            'tusu_su_iter_n': round(load['ice'] / 1000 * max(math.pi * (S['KEY_D'] + S['WEB']) ** 2 / 4, (S['KEY_S'][0] + S['WEB']) * (S['KEY_S'][1] + S['WEB'])), 2), 'tus_n': KEY_N,
            'kapak_cokmesi_mm': round(sag, 2), 'islemci_ustundeki_bosluk_mm': round(fit.ROOM[2] - fit.parts()['işlemci modülü'][2], 2)}


def errors(r):
    """Basıma engel olanlar."""
    out = [] if r.get('imza') == fingerprint() else ['katı model eski: v14_case.py --cad ile yeniden üretin']
    for n, p in r.get('parcalar', {}).items():
        if not p['kapali_ag'] or p['govde_sayisi'] != 1:
            out.append(f'{n}: kapalı tek gövde değil')
        for t, at in p.get('en_ince_mm', []):
            small = any(all(lo[i] <= at[i] <= hi[i] for i in range(3)) for lo, hi in THIN_OK.get(n, []))
            if t < LIMITS['kucuk_yer_mm' if small else 'duvar_mm'] - 0.005:
                out.append(f'{n}: {t} mm duvar, yer {at}')
        far, at = p.get('disari_tasan_mm', (0, None))
        if far > 0.02:
            out.append(f'{n}: kasanın kenarından {far} mm dışarı taşıyor, yer {at}')
    out += [f'{n}: {v} mm³ iç içe' for n, v in r.get('cakisma_mm3', {}).items() if v > 0.001]
    if min(S['PORT'], S['PILOT'], S['BAR_HOLE'], S['MOULD_VENT']) < LIMITS['delik_mm'] or 2 * S['POST_R'] < LIMITS['direk_mm'] or S['SEAM'] < LIMITS['birlesen_bosluk_mm']:
        out.append('delik, direk ya da boşluk baskı sınırının altında')
    c, w = cable(), water()
    if c['pay_mm'] < MODULE['pay_mm'] or c['tumsek_ust_z_mm'] > fit.ROOM[2] - 0.5:
        out.append(f'kamera kablosu: {c}')
    out += [f'{k}: yapışma eni {v} mm' for k, v in w['yapisma_eni_mm'].items() if v < 0.8]
    if w['ek_yeri_mpa'] * 3 > RTV_MPA or w['tusu_su_iter_n'] * 1.5 > KEY_N or w['kapak_cokmesi_mm'] >= w['islemci_ustundeki_bosluk_mm']:
        out.append(f'su yükü: {w}')
    for name, at in (('OKU', 'KEY_READ'), ('DUR', 'KEY_STOP')):
        if (off := math.dist(S[at], fit.KEYS[name])) > SWITCH['dugme_r'] / 2:
            out.append(f'{name} tuşu anahtarından {off:.2f} mm kaçık')
    k = keys()[ASKED]
    if max(k['en_dar_itme_n'] * 2, k['suda_itme_n']) > SWITCH['en_az_n']:
        out.append(f'paylar tuşu kendiliğinden basabilir (Shore A {ASKED}): {k}')
    return out


def contents():
    """[(çokgen, alt, üst)]: kasaya konan parçalar."""
    out = [(list(s.exterior.coords)[:-1], lo, hi) for n, (s, lo, hi) in fit.parts().items()
           if n not in BENT and n not in CHIPS and not any(o in n for o in OWN)]
    return out + [([(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])], lo, hi) for b, lo, hi in CHIPS.values()]


def num(v):
    if isinstance(v, (list, tuple)):
        return '[' + ', '.join(num(x) for x in v) + ']'
    return f'{round(float(v), 4):g}'


def sizes():
    rows = [f'{k} = {num(v)};' for k, v in S.items()] + [f'PARTS = {num(contents())};']
    return '// v14_case.py yazar; elle değiştirmeyin.\n' + '\n'.join(rows) + '\n'


def fingerprint():
    return hashlib.sha256((sizes() + ''.join(p.read_text(encoding='utf-8') for p in (SCAD, DOCK, DOCK_V13))).encode()).hexdigest()


def render(part, target, scad=SCAD, name='part'):
    r = subprocess.run([os.environ.get('OPENSCAD', 'openscad'), '-o', str(target), '-D', f'{name}="{part}"', str(scad)], capture_output=True, text=True, timeout=600)
    empty = 'Current top level object is empty' in r.stderr
    if (r.returncode and not empty) or 'WARNING' in r.stderr or 'ERROR' in r.stderr:
        raise RuntimeError(f'{part}: {r.stderr[-600:]}')
    return None if empty else target


def thickness(mesh, count=6000, seed=14):
    """Yüzeyden rastgele noktalarda içeri doğru bakıp karşı yüzeye uzaklık: [(mm, nokta)] küçükten büyüğe."""
    import numpy as np
    rng = np.random.default_rng(seed)
    tri = mesh.triangles
    real = np.flatnonzero(mesh.area_faces > 1e-3)       # kıymık üçgenlerin yönü anlamsızdır
    pick = rng.choice(len(tri), count, p=mesh.area_faces / mesh.area_faces.sum())
    a, b = np.sqrt(rng.random(count)), rng.random(count)
    pick, a, b = (np.concatenate(p) for p in ((pick, real), (a, np.full(len(real), 2 / 3)), (b, np.full(len(real), 0.5))))    # her üçgenin ortası da
    count = len(pick)
    pts = ((1 - a)[:, None] * tri[pick, 0] + (a * (1 - b))[:, None] * tri[pick, 1] + (a * b)[:, None] * tri[pick, 2])
    way = -mesh.face_normals[pick]
    e1, e2, out, normal = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0], np.full(count, np.inf), mesh.face_normals
    for i in range(count):                              # Möller–Trumbore, bütün üçgenler
        h = np.cross(way[i], e2)
        det = (e1 * h).sum(1)
        ok = np.abs(det) > 1e-9
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        s = pts[i] - tri[:, 0]
        u = (s * h).sum(1) * inv
        q = np.cross(s, e1)
        v = q @ way[i] * inv
        t = (e2 * q).sum(1) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
        if hit.any():
            j = np.flatnonzero(hit)[t[hit].argmin()]
            if normal[j] @ way[i] > 0.7:                # karşı yüzey aşağı yukarı koşut: duvar. Değilse köşedir
                out[i] = t[j]
    order = np.argsort(out)
    return [(float(out[i]), [round(float(c), 2) for c in pts[i]]) for i in order]


def bulge(points):
    """Kasanın yuvarlatılmış kenarından en çok taşan nokta: (mm, nokta). Kayış kulakları sayılmaz."""
    w, r = fit.WALL, S['CORNER']
    hx, hy = fit.ROOM[0] / 2 + w - r, fit.ROOM[1] / 2 + w - r
    lugs = [S['LUG_X'] - S['LUG_GAP'] / 2 - S['LUG_T'], S['LUG_X'] + S['LUG_GAP'] / 2]
    worst, where = 0.0, None
    for p in points:
        dx, dy = abs(p[0] - fit.ROOM[0] / 2) - hx, abs(p[1] - fit.ROOM[1] / 2) - hy
        if dy > r and any(x - 0.01 <= p[0] <= x + S['LUG_T'] + 0.01 for x in lugs):
            continue
        d = math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - r
        if d > max(worst, 1e-6):
            worst, where = d, list(p)
    return worst, where


def spread(rows, count=8, apart=3.0):
    """En ince yerlerden birbirinden en az 3 mm uzak olanlar."""
    out = []
    for t, at in rows:
        if all(math.dist(at, o[1]) >= apart for o in out):
            out.append((t, at))
            if len(out) == count:
                break
    return out


def cad():
    import trimesh
    SIZES.write_text(sizes(), encoding='utf-8')
    STL.mkdir(exist_ok=True)
    out = {'durum': 'ÇİZİM ve hesap. Hiçbir parça basılmadı.', 'imza': fingerprint(), 'parcalar': {}, 'cakisma_mm3': {}}
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=10) as pool:
        jobs = {n: pool.submit(render, p, STL / f'{n}.stl') for n, p in {**PRINT, **OTHER}.items()}
        cut = pool.submit(render, 'cut_sheet', STL.parent / 'kesim.dxf')
        probes = {p: pool.submit(render, p, Path(tmp) / f'{p}.stl') for p in PROBES}
        jobs |= {n: pool.submit(render, p, STL / f'{n}.stl', DOCK, 'part14') for n, p in STATION.items()}
        probes |= {f'istasyon_{p}': pool.submit(render, p, Path(tmp) / f'i_{p}.stl', DOCK, 'part14') for p in STATION_PROBES}
        for p, job in probes.items():
            f = job.result()
            m = trimesh.load(f) if f else None
            out['cakisma_mm3'][p] = round(abs(float(m.volume)), 3) if m is not None and len(m.faces) else 0.0
            if out['cakisma_mm3'][p] > 0.001:
                out.setdefault('cakisma_yeri', {})[p] = [[round(float(v), 2) for v in c] for c in m.bounds]
        for n, job in jobs.items():
            m = trimesh.load(job.result())
            row = {'kapali_ag': bool(m.is_watertight and m.is_winding_consistent), 'govde_sayisi': None, 'hacim_cm3': round(float(m.volume) / 1000, 3),
                   'boy_mm': [round(float(v), 2) for v in m.extents], 'ucgen': len(m.faces)}
            row['govde_sayisi'] = bodies(m)
            if n in PRINT or n in STATION:
                row['en_ince_mm'] = [[round(t, 2), at] for t, at in spread(thickness(m))]
            if n in PRINT and not n.startswith('kalip'):
                far, at = bulge(m.vertices.tolist())
                row['disari_tasan_mm'] = [round(far, 3), at and [round(v, 2) for v in at]]
            out['parcalar'][n] = row
    cut.result()
    out |= {'kamera_kablosu': cable(), 'su': water(), 'tuslar': {f'Shore A {a}': k for a, k in keys().items()}}
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return out


def bodies(mesh):
    """Birbirine değmeyen gövde sayısı (scipy/networkx yok: birleştirmeli kümeler)."""
    parent = list(range(len(mesh.vertices)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b, c in mesh.faces:
        ra = root(a)
        parent[root(b)] = ra
        parent[root(c)] = ra
    return len({root(i) for i in set(mesh.faces.ravel().tolist())})


def result():
    return json.loads(RESULT.read_text(encoding='utf-8')) if RESULT.exists() else {}


def main():
    r = cad() if '--cad' in sys.argv else result()
    for n, p in r['parcalar'].items():
        print(n, p['boy_mm'], 'mm |', p['hacim_cm3'], 'cm³ | en ince', [t for t, _ in p.get('en_ince_mm', [])])
    print('iç içe mm³', r['cakisma_mm3'], r.get('cakisma_yeri', ''))
    print('kablo', cable())
    print('su', water())
    print('tuşlar', keys())
    bad = errors(r)
    print('\n'.join('HATA: ' + e for e in bad) or 'Basıma engel bulunmadı. Bu bir çizim ve hesaptır; hiçbir parça basılmadı.')
    return int(bool(bad))


if __name__ == '__main__':
    sys.exit(main())
