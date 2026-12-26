#!/usr/bin/env python3
"""Modüllü saatin şarj istasyonu: saat görmeden, tek elle, tuşa basmadan oturuyor mu?

Ölçüler hardware/v13-modullu/istasyon.json ve dizme.json'dan gelir. `--cad` katı modeli üretir ve çakışmayı
OpenSCAD ile ölçer (OPENSCAD ortam değişkeni); sonuç istasyon-sonuc.json'a yazılır. Hiçbir şey basılmadı.
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / 'hardware' / 'v13-modullu'
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_fit as fit  # noqa: E402

RESULT, SCAD = HERE / 'istasyon-sonuc.json', HERE / 'istasyon.scad'
PETG_G_CM3 = 1.27
CAP_MARGIN = (8.0 - 6.2) / 2          # tuş başlığı Ø8 delikten çıkar
BUMP_MARGIN = 2.0                     # pencere ve yapıştırma bandı (kasası çizilmemiş dizmede)
SMALL_LOOP = 2.0


def load(path=HERE / 'istasyon.json'):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def docked(d):
    """Saat kamera ucu aşağıda dururken yerler: yükseklik uç yüzden, en dış kenardan, derinlik bilek yüzünden."""
    P, (room_x, _, _), wall, floor = d['parcalar'], d['ic_mm'], d['duvar_mm'], d['taban_mm']
    o = fit.outer(d)

    def span(p, margin=0.0):
        y0 = p['kose'][1] + wall
        z0 = room_x + wall - p['kose'][0] - p['boyut'][0]
        return {'y': (y0 - margin, y0 + p['boyut'][1] + margin), 'z': (z0 - margin, z0 + p['boyut'][0] + margin)}

    c, reed = P['sarj'], P['sifirlama']
    def cap(p):                       # dıştaki başlık; kutu, içerideki kartın boyudur
        if 'baslik_mm' not in p:
            return span(p, CAP_MARGIN)
        return span({'kose': [p['kose'][i] + (p['boyut'][i] - p['baslik_mm'][i]) / 2 for i in (0, 1)], 'boyut': p['baslik_mm']}, CAP_MARGIN)

    ridge = fit.protrusion(d)
    if ridge:                         # çizilen kasanın kamera sırtı, sürgüsü iki ucundayken
        bump = {'y': tuple(v + wall for v in ridge['y']), 'z': (room_x + wall - ridge['x'][1], room_x + wall - ridge['x'][0])}
    else:
        cam, led = span(P['kamera'], BUMP_MARGIN), span(P['led'], BUMP_MARGIN)
        bump = {k: (min(cam[k][0], led[k][0]), max(cam[k][1], led[k][1])) for k in 'yz'}
    out = {'olcu': (o['kalinlik'], o['genislik'], o['uzunluk']), 'kamera_x': o['kamera_ustu'],
           'cikinti': bump,
           'tuslar': {n: cap(p) for n, p in P.items() if n.startswith('tus_')},
           'konnektor_yz': (c['kose'][1] + c['boyut'][1] / 2 + wall, c['kose'][2] + c['boyut'][2] / 2 + floor),
           'reed': {**span(reed), 'x': (reed['kose'][2] + floor, reed['kose'][2] + reed['boyut'][2] + floor)}}
    return out


def strap_heights(ist, d):
    half = ist['kayis']['en_mm'] / 2 + ist['kayis']['kulak_payi_mm']
    middle = fit.outer(d)['uzunluk'] / 2
    return middle - half, middle + half


def _base_centre(d):
    t, w, _ = docked(d)['olcu']
    return t / 2 - 4, w / 2


def reset_distance_mm(ist, d):
    """Yan yüzdeki mıknatıstan, oturan saatin içindeki reed anahtara en kısa yol."""
    k, r = ist['olcu_mm'], docked(d)['reed']
    cx, cy = _base_centre(d)
    m = (cx, cy + k['taban_y'] / 2, k['miknatis_z'])
    return math.dist(m, [min(max(m[0], r['x'][0]), r['x'][1]), min(max(m[1], r['y'][0]), r['y'][1]),
                         min(max(m[2], r['z'][0]), r['z'][1])])


def pin_press_mm(ist):
    return ist['konnektor']['yayli_uc_cikinti_mm'] - ist['olcu_mm']['konnektor_gomme']


def ballast_cm3(ist):
    k, s = ist['olcu_mm'], ist['olcu_mm']['kabuk_et']
    x, y, r = k['taban_x'] - 2 * s, k['taban_y'] - 2 * s, k['kose_r'] - s
    area = x * y - (4 - math.pi) * r * r
    room = (8 + 2 * s) * (20 + 2 * s) * 9 + (k['taban_x'] / 2) * (6 + 2 * s) * 9
    return (area * (k['taban_z'] - s) - room) / 1000


def result():
    return json.loads(RESULT.read_text(encoding='utf-8')) if RESULT.exists() else {}


def print_g():
    return result().get('baski_cm3', 0.0) * PETG_G_CM3


def mass_g(ist):
    return ballast_cm3(ist) * ist['dolgu_g_cm3'] + print_g()


def errors(ist, d):
    out, k, w = [], ist['olcu_mm'], docked(d)
    _, width, _ = w['olcu']
    c = d['parcalar']['sarj']
    if abs(c['kose'][0] + c['boyut'][0] - d['ic_mm'][0]) > 1e-6:
        out.append('sarj: konnektör uç duvara dayanmıyor')
    if abs(d['duvar_mm'] - ist['konnektor']['burun_mm'][1]) > 0.05:
        out.append('sarj: konnektörün burnu duvar kalınlığına uymuyor')
    # Önü açık: iki tırnak kamera çıkıntısına ve tuşlara değmemeli.
    tabs = {'kamera yanı': (-1.0, k['on_tirnak_kamera_yani']), 'konnektör yanı': (width - k['on_tirnak_konnektor_yani'], width + 1.0)}
    fronts = {'kamera': w['cikinti'], **w['tuslar']}
    for part, box in fronts.items():
        for tab, (a, b) in tabs.items():
            gap = max(box['y'][0] - b, a - box['y'][1])
            if gap < 0.8:
                out.append(f'{part}: {tab} tırnağına {gap:.1f} mm; saat takılırken değer')
    low, _ = strap_heights(ist, d)
    if k['ray_yuksekligi'] + 2.0 > low:
        out.append(f"kayış: ray {k['ray_yuksekligi']} mm, kayış {low:.1f} mm'de başlıyor")
    a, b = ist['kayis']['en_kucuk_bilek_elips_mm']
    half = a * math.sqrt(max(0.0, 1 - ((b - k['kilavuz_derinlik'] - k['bosluk']) / b) ** 2))
    if k['kilavuz_eni'] / 2 + SMALL_LOOP > half or k['kilavuz_derinlik'] + SMALL_LOOP > 2 * b:
        out.append(f"kılavuz: en küçük bileğe göre kapalı kayıştan geçmiyor (yarım en {half:.1f} mm)")
    if reset_distance_mm(ist, d) < 30:
        out.append(f'sıfırlama: mıknatıs oturan saate {reset_distance_mm(ist, d):.0f} mm; saati kapalı tutabilir')
    press = pin_press_mm(ist)
    if not 0.3 <= press <= 0.8:
        out.append(f'yaylı uç: {press:.2f} mm eziliyor (0,3–0,8 olmalı)')
    if mass_g(ist) < ist['en_az_kutle_g']:
        out.append(f"istasyon hafif: {mass_g(ist):.0f} g (en az {ist['en_az_kutle_g']})")
    return out


def defines(ist, d):
    k, w = ist['olcu_mm'], docked(d)
    t, width, length = w['olcu']
    b, strap = w['cikinti'], strap_heights(ist, d)
    mid = lambda s: (s[0] + s[1]) / 2  # noqa: E731
    v = {'T': t, 'W': width, 'L': length, 'BUMP': [*b['y'], *b['z'], w['kamera_x']],
         'KEYS': [[mid(s['y']), mid(s['z'])] for s in w['tuslar'].values()],
         'CON': [w['konnektor_yz'][1], w['konnektor_yz'][0]], 'STRAP': list(strap),
         'WRIST': ist['kayis']['en_kucuk_bilek_elips_mm'], 'NOSE': ist['konnektor']['burun_mm'], 'BODY': ist['konnektor']['govde_mm']}
    names = dict(GAP='bosluk', RW='ray_et', RH='ray_yuksekligi', FL='agiz_genisleme', FH='agiz_boyu', TAB_CAM='on_tirnak_kamera_yani',
                 TAB_CON='on_tirnak_konnektor_yani', GW='kilavuz_eni', GH='kilavuz_boyu', GT='kilavuz_et', GD='kilavuz_derinlik',
                 BX='taban_x', BY='taban_y', BZ='taban_z', BR='kose_r', SH='kabuk_et', REC='konnektor_gomme', MZ='miknatis_z', MD='miknatis_cap')
    v.update({a: k[b_] for a, b_ in names.items()})
    return {a: json.loads(json.dumps(x), parse_float=lambda s: round(float(s), 3)) for a, x in v.items()}


def fingerprint(ist, d):
    text = json.dumps(defines(ist, d), sort_keys=True) + SCAD.read_text(encoding='utf-8')
    return hashlib.sha256(text.encode()).hexdigest()


def export(ist, d, part, out):
    tool = os.environ.get('OPENSCAD', 'openscad')
    args = [f'-D{a}={json.dumps(x)}' for a, x in defines(ist, d).items()]
    done = subprocess.run([tool, '-o', str(out), f'-Dpart="{part}"', *args, str(SCAD)], capture_output=True, text=True)
    return done, Path(out)


def bodies(mesh):
    """Ayrı gövde sayısı (ortak köşe üstünden; scipy gerekmez)."""
    root = list(range(len(mesh.vertices)))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    for a, b, c in mesh.faces.tolist():
        root[find(a)] = root[find(b)] = find(c)
    return len({find(i) for i in set(mesh.faces.ravel().tolist())})


def cad(ist, d):
    import trimesh
    out = {}
    (HERE / 'stl').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        jobs = {p: Path(tmp) / f'{p}.stl' for p in ('base', 'nest', 'probe_docked', 'probe_watch', 'probe_path', 'probe_print')}
        with ThreadPoolExecutor(6) as pool:
            done = dict(zip(jobs, pool.map(lambda j: export(ist, d, *j), jobs.items())))
        volume = 0.0
        for p, (run, path) in done.items():
            empty = 'is empty' in run.stderr
            if run.returncode and not empty:
                raise SystemExit(run.stderr)
            if p.startswith('probe'):
                out[p.replace('probe_', 'cakisma_') + '_mm3'] = 0.0 if empty else round(abs(trimesh.load(path).volume), 3)
                continue
            mesh = trimesh.load(path)
            out[p] = {'kapali': bool(mesh.is_watertight), 'tek_govde': bodies(mesh) == 1,
                      'cm3': round(mesh.volume / 1000, 2), 'boyut_mm': [round(float(x), 1) for x in mesh.extents]}
            volume += mesh.volume / 1000
            mesh.export(HERE / 'stl' / f"istasyon-{ {'base': 'taban', 'nest': 'yuva'}[p] }.stl")
    out['baski_cm3'] = round(volume, 2)
    out['girdi_sha256'] = fingerprint(ist, d)
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return out


def cad_errors(ist, d):
    r = result()
    if r.get('girdi_sha256') != fingerprint(ist, d):
        return ['katı model eski: v13_station.py --cad ile yeniden üretin']
    out = [f'{p}: kapalı tek gövde değil' for p in ('base', 'nest') if not (r[p]['kapali'] and r[p]['tek_govde'])]
    return out + [f'{n}: {v} mm³' for n, v in r.items() if n.startswith('cakisma') and v > 0.01]


def report(ist, d):
    k, pull = ist['olcu_mm'], ist['konnektor']['cekim_gf_satici']
    lines = [f'HATA: {e}' for e in errors(ist, d) + cad_errors(ist, d)] + [
        f"İstasyon: {k['taban_x']:.0f} × {k['taban_y']:.0f} mm taban, {k['taban_z'] + k['kilavuz_boyu']:.0f} mm yüksek; "
        f'baskı {print_g():.0f} g, dolgusuyla ≈{mass_g(ist):.0f} g',
        f'Yaylı uçlar {pin_press_mm(ist):.1f} mm eziliyor; sıfırlama mıknatısı oturan saate {reset_distance_mm(ist, d):.0f} mm',
        f'Satıcı mıknatıs çekimine {pull} gf diyor; bu yuvada ölçülmedi. İstasyonun ağırlığını geçerse saatle birlikte kalkar: '
        'saat alınırken öbür elle taban tutulur ya da ağırlık artırılır.']
    return '\n'.join(lines)


def main(argv):
    ist, d = load(), fit.load()
    if '--cad' in argv:
        print(json.dumps(cad(ist, d), ensure_ascii=False))
    print(report(ist, d))
    return 1 if errors(ist, d) + cad_errors(ist, d) else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
