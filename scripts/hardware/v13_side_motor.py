#!/usr/bin/env python3
"""v13'ün sağ yan motoru (hardware/v13-modullu/yon-motoru.json): sola sol, sağa sağ titresin diye isteğe bağlı ek.

  python3 scripts/hardware/v13_side_motor.py             denetler ve özetler (OpenSCAD gerekmez)
  .tools/placement-python/bin/python scripts/hardware/v13_side_motor.py --cad    stl/ ile yon-motoru-sonuc.json'u üretir (OPENSCAD)
  python3 scripts/hardware/v13_side_motor.py --sira 7    masa denemesi için karışık sıra (7: denemenin numarası)
Ana diziliş (dizme.json) değişmez; ek parçalar onun bir kopyasına konur ve aynı denetimlerden geçer. Hiçbir şey yapılmadı.
"""
import copy
import hashlib
import json
import math
import random
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v13_module_cost as cost  # noqa: E402
import v13_module_fit as fit  # noqa: E402
import v13_plate as plate  # noqa: E402
import v13_station as station  # noqa: E402
import v13_water as water  # noqa: E402

HERE = Path(__file__).resolve().parents[2] / 'hardware' / 'v13-modullu'
DATA, SCAD, RESULT = HERE / 'yon-motoru.json', HERE / 'yon-motoru.scad', HERE / 'yon-motoru-sonuc.json'
STL = {'body': HERE / 'stl' / 'yon-kapsulu-govde.stl', 'lid': HERE / 'stl' / 'yon-kapsulu-kapak.stl'}
WALL, PLAY = 0.8, 0.2                                   # en ince duvar, takılan parçanın çevresindeki en az boşluk (kasanın sınırları)
OPTION = 'yan_motor'                                    # maliyet.json'daki seçeneğin adı


def load(path=DATA):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def merged(y, dizme=None):
    """dizme.json'un kopyası, yan motorun kartı ve telleriyle."""
    d = copy.deepcopy(dizme or fit.load())
    wires, order = d['kablolar'], d['montaj']['kabuk']
    d['parcalar']['yan_kart'] = copy.deepcopy(y['kart'])
    order.insert(order.index('kamera'), 'yan_kart')
    d['bacaklar']['MOTOR_YAN'] = {'gpio': y['elektrik']['bacak']['gpio']}
    for name, c in y['kablolar'].items():
        wires[name] = copy.deepcopy(c)
        for other in c.get('bulusur', ()):
            wires[other].setdefault('bulusur', []).append(name)
    for name, extra in y['eklenen_teller'].items():
        wires[name]['teller'] += extra
        wires[name]['adet'] += len(extra)
    return d


# ---- kasanın içi
def tight_rooms(y, d, su):
    """[(ne, boşluk, 1 m suda gereken, 30 N parmakla gereken)]: ek kart ve tellerle altındaki parça arası. İşlemci kartı gerçek gövdeleriyle."""
    e, out, card = su['govde']['e_mpa'], [], y['kart']
    rooms = [(f'{n} / {a} / {b}', at, room) for (n, a, b), at, room in water.cable_rooms(d) if n in y['kablolar']]
    for b in fit.bodies(d['parcalar']['xiao']):
        if water._over(card, b):
            area = water._common(card, b)
            rooms.append(('yan_kart / işlemci kartı', [area['kose'][i] + area['boyut'][i] / 2 for i in (0, 1)], card['kose'][2] - b['kose'][2] - b['boyut'][2]))
    worst = {}
    for key, at, room in rooms:
        if key not in worst or room < worst[key][1]:
            worst[key] = (at, room)
    a, b, _ = d['ic_mm']
    back = plate.back(d)
    for key, (at, room) in worst.items():
        press = back.sag(back.press(plate.finger(su, a, b, *at)), *at) / e
        out.append((key, room, water.closing_mm(d, e, at) * water.SAG_MARGIN, press))
    return out


def inside_errors(y, d, su):
    out = fit.layout_errors(d) + fit.battery_errors(d) + fit.cable_errors(d) + fit.assembly_errors(d) + fit.pin_errors(d) + fit.dock_errors(d)
    # v13_water işlemci kartını tek kutu sayar; kartın altında gerçekte kamera yuvası var, o çift aşağıda gövdeleriyle denetlenir
    out += [e for e in water.errors(su, d) if not e.startswith('xiao: yan_kart ')]
    return out + [f'{n}: boşluk {room:.2f} mm, gereken {max(wet, press):.2f} mm' for n, room, wet, press in tight_rooms(y, d, su) if room < max(wet, press)]


def hole_errors(y, d, su):
    g, k, out = y['gecis'], d['kasa']['olcu'], []
    r, wall = g['cap'] / 2, d['duvar_mm']
    if min(b - a for a, b in zip(g['x'], g['x'][1:])) - g['cap'] < WALL:
        out.append('iki delik birbirine çok yakın')
    if g['z'] + r > d['ic_mm'][2] - WALL or g['z'] - r < k['mil_z'] + 3.0 + WALL:
        out.append('delik üst kapağa ya da kayışa çok yakın')
    if min(g['x']) - r < k['kulak_x'] - k['kulak_ara'] / 2 or max(g['x']) + r > k['kulak_x'] + k['kulak_ara'] / 2:
        out.append('delik kayış kulağının üstünde')
    if min(wall, g['soyulan_mm'] - g['epoksi_yastigi'][1]) < su['en_az_bant_mm']:
        out.append('telin epoksiyle dolan boyu kısa')
    if g['soyulan_mm'] > wall + g['epoksi_yastigi'][1]:
        out.append('soyulan tel epoksinin dışına taşıyor')
    if g['cap'] < 0.6 + 2 * 0.4:
        out.append('delik dar: telin çevresine epoksi dolmaz')
    end = y['kablolar']['yon_motor']['yol'][-1]
    if end[1] > 2.0 or not min(g['x']) <= end[0] <= max(g['x']) or abs(end[2] - g['z']) > 1.0:
        out.append('yon_motor kablosu deliklerin önünde bitmiyor')
    return out


# ---- kapsül
def pod(y):
    """Kapsülün hesaplanan ölçüleri (mm)."""
    k = y['kapsul']
    (long, wide, lid), r, play = k['kapak'], k['motor_yuvasi'][0] / 2, k['kapak_boslugu']
    x0, x1, half, deep = k['epoksi_odasi']
    left, top = (k['en'] - long) / 2, lid + k['motor_yuvasi'][1] + k['ust_et']
    return {'ust': top, 'kalinlik': top + k['kayis_yuvasi'][1] + k['kopru'][1],
            'bant': min(k['motor_x'] - r - left, wide / 2 - r, left + long - x1, wide / 2 - half),
            'duvarlar': {'kapağın çevresindeki kenar': min(left, (k['boy'] - wide) / 2) - play - k['deri_pahi'], 'motor yuvası ile epoksi odası': x0 - k['motor_x'] - r,
                         'epoksi odasının yanı': min(k['en'] - x1, k['boy'] / 2 - half), 'kayış yuvasının yanı': (k['en'] - k['kayis_yuvasi'][0]) / 2,
                         'üst': k['ust_et'], 'odanın üstü': top - lid - deep, 'köprü': k['kopru'][1], 'kapak': lid},
            'epoksi_cm3': (x1 - x0) * 2 * half * deep / 1000}


def disc(y, radius, thick, mpa, e):
    """Kenarından serbest oturan yuvarlak levha: (çökme mm, gerilme MPa)."""
    v = y['malzeme']['poisson']
    d = e * thick ** 3 / (12 * (1 - v * v))
    return (5 + v) / (1 + v) * mpa * radius ** 4 / (64 * d), 3 * (3 + v) / 8 * mpa * radius ** 2 / thick ** 2


def pod_errors(y, su):
    k, p, g, out = y['kapsul'], pod(y), su['govde'], []
    out += [f'kapsül, {n}: {t:.2f} mm (en az {WALL})' for n, t in p['duvarlar'].items() if t < WALL - 1e-9]
    if p['bant'] < su['en_az_bant_mm'] - 1e-9:
        out.append(f"kapsül kapağının yapışma bandı {p['bant']:.2f} mm (en az {su['en_az_bant_mm']})")
    if min(k['motor_yuvasi'][i] - k['motor'][i] for i in (0, 1)) < PLAY:
        out.append('motor yuvasına sığmıyor')
    if k['kayis_yuvasi'][0] - k['kayis'][0] < 2 * PLAY or k['kayis_yuvasi'][1] - k['kayis'][1] < PLAY:
        out.append('kayış kapsülden geçmiyor')
    if k['kablo_girisi'][0] < y['dis_kablo']['cap'] + PLAY:
        out.append('kablo kapsülün girişinden geçmiyor')
    if k['epoksi_odasi'][1] - k['epoksi_odasi'][0] < y['gecis']['soyulan_mm'] + 2.0:
        out.append('epoksi odası soyulan tele kısa')
    gap = k['motor_yuvasi'][1] - k['motor'][1]
    for name, thick, load_ in (('kapağı, 1 m su', k['kapak'][2], water.loads()['ice'] / 1000), ('üstü, 1 m su', k['ust_et'], water.loads()['ice'] / 1000),
                               ('kapağı, 30 N parmak', k['kapak'][2], y['malzeme']['basinc_parmak_mpa'])):
        radius = k['motor_yuvasi'][0] / 2
        sag, stress = disc(y, radius, thick, load_, g['e_mpa'])
        if sag * water.SAG_MARGIN > gap:
            out.append(f'kapsül {name}: {sag:.2f} mm çöker, motora {gap:.2f} mm var')
        if stress * 3 > g['egilme_dayanimi_mpa']:
            out.append(f'kapsül {name}: {stress:.0f} MPa (sınır dayanımın üçte biri)')
    return out


# ---- koldaki yeri
def places(y, d):
    """Her bilek çevresi için: kapsülün saatin ortasından ve kayış milinden uzaklığı, iki motorun arası, açıkta kalan kablo (mm, bilek boyunca)."""
    k, wide = d['kasa']['olcu'], d['ic_mm'][1]
    pin = wide / 2 + d['duvar_mm'] + k['mil_disari']
    motor = d['parcalar']['motor']['kose'][1] + d['parcalar']['motor']['boyut'][1] / 2 - wide / 2
    low, high = y['yer']['bilek_cevresi_mm']
    out = {}
    for around in range(low, high + 1, 20):
        at = around / 4                                  # bileğin tam yanı
        near = at - pin - y['kapsul']['boy'] / 2
        out[around] = {'ortadan': at, 'milden': at - pin, 'milden_kenara': near, 'iki_motor_arasi': at + motor, 'kablo': near + y['dis_kablo']['kasa_payi'] + y['dis_kablo']['bolluk']}
    return out


def place_errors(y, d, ist):
    out, k, p = [], d['kasa']['olcu'], places(y, d)
    if d['parcalar']['motor']['kose'][1] + d['parcalar']['motor']['boyut'][1] / 2 <= d['ic_mm'][1] / 2:
        out.append('kasadaki motor serçe parmak yarısında değil: sol ile sağ aynı yanda')
    for around, v in p.items():
        if v['iki_motor_arasi'] < y['yer']['en_az_ara_mm']:
            out.append(f"{around} mm bilekte iki motorun arası {v['iki_motor_arasi']:.0f} mm (en az {y['yer']['en_az_ara_mm']:.0f})")
        if v['milden_kenara'] < k['kulak_r'] + 2.0:
            out.append(f"{around} mm bilekte kapsül kayış kulağına {v['milden_kenara'] - k['kulak_r']:.1f} mm")
    s, end = ist['olcu_mm'], d['ic_mm'][0] + d['duvar_mm']
    lowest = {'kapsül': end - k['kulak_x'] - y['kapsul']['en'] / 2, 'kablo çıkışı': end - sum(y['gecis']['x']) / 2 - y['gecis']['dis_silikon'][0] / 2}
    out += [f'istasyon: {n} {z:.1f} mm yüksekte, ray {s["ray_yuksekligi"]:.0f} mm' for n, z in lowest.items() if z < s['ray_yuksekligi'] + 2.0]
    a, b = ist['kayis']['en_kucuk_bilek_elips_mm']
    half = a * math.sqrt(max(0.0, 1 - ((b - s['kilavuz_derinlik'] - s['bosluk']) / b) ** 2)) - pod(y)['ust']
    if half < s['kilavuz_eni'] / 2 + station.SMALL_LOOP:
        out.append(f'istasyon: kapsül ilmeğin içine sarkarsa kılavuza değer (yarım en {half:.1f} mm)')
    return out


def shake(d, at=None):
    """Serbest, sert kasa hesabı: motorun boyuna ittiği anda iki uzun kenarın salınımı, ortanınkine göre (yakın kenar, uzak kenar)."""
    o, m = fit.outer(d), d['parcalar']['motor']
    off = (m['kose'][1] + m['boyut'][1] / 2 - d['ic_mm'][1] / 2) if at is None else at
    k2 = (o['uzunluk'] ** 2 + o['genislik'] ** 2) / 12
    return tuple(1 + s * abs(off) * o['genislik'] / 2 / k2 for s in (1, -1))


def spare_place(d, size):
    """Bu boyda bir kutu kasanın içinde, parçalara DEĞEREK de olsa bir yere girer mi? Yeri ya da None. Teller sayılmaz.
    Sığan her kutu köşeye doğru itilince bir yüze dayanır: bakılacak yerler yalnız parçaların bitiş yüzleridir."""
    boxes = [b for bs in fit.solids(d).values() for b in bs]

    def ends(i, near):
        return sorted({0.0} | {b['kose'][i] + b['boyut'][i] for b in near})
    for z in ends(2, boxes):
        level = [b for b in boxes if b['kose'][2] < z + size[2] - 1e-9 and z < b['kose'][2] + b['boyut'][2] - 1e-9]
        for x, yy in ((x, yy) for x in ends(0, level) for yy in ends(1, level)):
            at = (x, yy, z)
            if all(at[i] + size[i] <= d['ic_mm'][i] + 1e-9 for i in range(3)) and all(max(fit._gaps({'kose': at, 'boyut': size}, b)) >= -1e-9 for b in level):
                return at
    return None


# ---- elektrik
def electric(y):
    e = y['elektrik']
    base, down, tr = e['r_baz_ohm'], e['r_toprak_ohm'], e['transistor']
    high = e['vdd_v'] * e['voh_en_az_pay']
    drive = (high - tr['vbe_en_cok_v']) / base - tr['vbe_en_cok_v'] / down
    return {'acilis_v': e['bacak_kacagi_ua'] * 1e-6 * down, 'baz_ma': 1000 * drive, 'zorlanan_kazanc': e['motor']['kalkis_en_cok_ma'] / (1000 * drive),
            'sd_direnci_takiliysa_v': e['vdd_v'] * down / (e['sd_cekme_ohm'] + base + down),
            'tepe_ma': e['motor']['kalkis_en_cok_ma'] * (2 if e['ikisi_birden'] else 1),
            'gunluk_mah': e['gunluk_donus'] * e['donus_basina_s'] * e['motor']['kalkis_en_cok_ma'] / 3600}


def electric_errors(y, d):
    e, v, out = y['elektrik'], electric(y), []
    if fit.PADS.get(e['bacak']['gpio']) != e['bacak']['ped'] or e['bacak']['etkin'] != 'yuksek':
        out.append('bacak ile kart deliği uyuşmuyor')
    if v['acilis_v'] > e['vbe_acma_v'] / 5:
        out.append(f"açılışta baz {v['acilis_v']:.2f} V: motor kendiliğinden dönebilir")
    if e['sd_cekme_takili'] and v['sd_direnci_takiliysa_v'] > e['vbe_acma_v']:
        out.append(f"D2 karttan 3,3 V'a çekili: açılışta baz {v['sd_direnci_takiliysa_v']:.1f} V'a çıkar, motor döner")
    if v['zorlanan_kazanc'] * 2 > e['transistor']['hfe_en_az']:
        out.append(f"transistör tam açılmıyor: kazanç {v['zorlanan_kazanc']:.0f} isteniyor")
    if e['motor']['kalkis_en_cok_ma'] > min(e['transistor']['ic_en_cok_ma'] / 2, e['diyot']['if_ma']):
        out.append('motor akımı transistörü ya da diyodu aşıyor')
    if e['ikisi_birden']:
        out.append('iki motor birden dönmemeli')
    return out


# ---- bedel
def parts_tl(y):
    """Ek parçalar, KDV dahil, beklenmedik gider hariç: (beklenen, yüksek)."""
    d = cost.load()
    return (sum(cost.line(r, vat=d['kdv']) for r in y['kalemler']),
            sum(cost.line(r, cost.high_price(r, d['varsayilan_yuksek_carpan']), d['kdv']) for r in y['kalemler']))


def extra_tl(y, way='ucretli'):
    """Ekin bedeli, beklenmedik gider dahil; ücretli montajda ek işçilikle."""
    extra, work = 1 + cost.load()['beklenmedik_gider'], y['iscilik'] if way in ('ucretli', 'ikisi') else {'fiyat': 0, 'fiyat_yuksek': 0}
    low, high = parts_tl(y)
    return {'beklenen': (low + work['fiyat']) * extra, 'yuksek': (high + work['fiyat_yuksek']) * extra}


def money(y, way='ucretli'):
    base, extra = cost.total(cost.load(), way), extra_tl(y, way)
    return {k: base[k] + extra[k] for k in base}


def savings(d):
    """Eke yer açabilecek kalemler: (öneri, en pahalı hesapta kazanç, TL, beklenmedik gider dahil). Karar ekibindir, hesaba girmedi."""
    def row(text):
        return next(r for r in d['kalemler'] if text in r['ad'])
    factor, extra, vat = d['varsayilan_yuksek_carpan'], 1 + d['beklenmedik_gider'], d['kdv']

    def high(r, price=None):
        return cost.line(r, cost.high_price(r, factor) if price is None else price, vat) * extra
    amp, wire, chip = row('PAM8403'), row('Bağlantı kablosu'), row('XIAO')
    return [('PAM8403 şimdi, stoktayken alınır; MAX98357 yedeği düşer', high(amp) - high(amp, amp['fiyat'] * factor)),
            ('Masa için kablo yeniden alınmaz, prototipinki kullanılır', high(wire)),
            ("İşlemci kartı Seeed'den okunan fiyata alınır; Motorobit yedeği düşer", high(chip) - high(chip, chip['fiyat']))]


def money_errors(y):
    d = cost.load()
    out = cost.problems({'kalemler': [{**r, 'grup': 'ek'} for r in y['kalemler']] + [r for r in d['kalemler'] if r['grup'] == 'kargo']})
    o, (low, high) = d['secenekler'].get(OPTION), parts_tl(y)
    want = low + y['iscilik']['fiyat'], high + y['iscilik']['fiyat_yuksek']
    if not o or abs(o['fiyat'] - want[0]) > 0.01 or abs(o['fiyat_yuksek'] - want[1]) > 0.01:
        out.append(f'maliyet.json: "{OPTION}" seçeneği {want[0]:.2f} / {want[1]:.2f} TL olmalı')
    if RESULT.exists():
        cm3 = result()['parcalar']
        need = sum(p['hacim_cm3'] for p in cm3.values()) * (1 + d['recine_destek_payi']) * d['recine_tl_ml']
        row = next(r for r in y['kalemler'] if 'baskı' in r['ad'])
        if row['fiyat'] < need:
            out.append(f"kapsül baskısı {row['fiyat']:.0f} TL yazılı, çizimin hacmiyle {need:.0f} TL")
    return out


# ---- masa denemesi
def tail(n, k, p):
    """n denemede en az k doğru çıkma olasılığı."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def lower_bound(n, k, trust=0.95):
    """k/n doğru gören kişinin gerçek doğru payı, tek yanlı güvenle en az kaç? (Clopper-Pearson)"""
    low, high = 0.0, k / n
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if tail(n, k, mid) < 1 - trust else (low, mid)
    return low


def order(seed, n):
    """Yarısı sol, yarısı sağ; aynı yan en çok üç kez üst üste."""
    r, out = random.Random(seed), ['sol', 'sağ'] * (n // 2)
    while True:
        r.shuffle(out)
        if all(len(set(out[i:i + 4])) > 1 for i in range(n - 3)):
            return out


# ---- katı model
def defines(y):
    k, g = y['kapsul'], y['gecis']
    return {'Y_EN': k['en'], 'Y_BOY': k['boy'], 'Y_TAVAN': k['ust_et'], 'Y_R': k['kose_r'], 'Y_PAH': k['deri_pahi'], 'Y_MX': k['motor_x'], 'Y_YUVA': k['motor_yuvasi'],
            'Y_MOTOR': k['motor'], 'Y_KAPAK': k['kapak'], 'Y_KAPAK_R': k['kapak_kose_r'], 'Y_BOSLUK': k['kapak_boslugu'], 'Y_GECIS': k['tel_gecisi'], 'Y_ODA': k['epoksi_odasi'], 'Y_KABLO': k['kablo_girisi'],
            'Y_KAYIS_YUVASI': k['kayis_yuvasi'], 'Y_KOPRU': k['kopru'], 'Y_KAYIS': k['kayis'], 'Y_DELIK_X': g['x'], 'Y_DELIK_Z': g['z'], 'Y_DELIK': g['cap'],
            'Y_YASTIK': g['epoksi_yastigi'], 'Y_DIS': g['dis_silikon'], 'Y_KART': [y['kart']['kose'], y['kart']['boyut']]}


PROBES = ('kapsul', 'kapak', 'delik_kulak', 'delik_ic', 'dis', 'kart')
# Bilinçli bozmalar: katı model denetimi gerçekten hata veriyor mu?
BREAKS = {
    'delik kayış milinin hizasında': ({'Y_DELIK_Z': 4.0}, 'delik_kulak'),
    'delik hoparlörün önünde, epoksisi ona değer': ({'Y_DELIK_X': [20.0, 23.0]}, 'delik_ic'),
    'motor yuvası 9,8 mm: motor girmez': ({'Y_YUVA': [9.8, 3.4]}, 'kapsul'),
    'kayış iki kat, 4 mm: köprünün altından geçmez': ({'Y_KAYIS': [22, 4.0]}, 'kapsul'),
    'küçük kart kamera yuvasının üstüne iniyor': ({'Y_KART': [[33, 12.9, 7.5], [5, 4.4, 1.9]]}, 'kart'),
}


def fingerprint(y):
    text = json.dumps(defines(y), sort_keys=True) + ''.join(p.read_text(encoding='utf-8') for p in (SCAD, HERE / 'kasa' / 'kasa.scad', HERE / 'kasa' / 'olcu.scad'))
    return hashlib.sha256(text.encode()).hexdigest()


def result():
    return json.loads(RESULT.read_text(encoding='utf-8')) if RESULT.exists() else {}


def cad(y):
    import trimesh
    import v13_case as case
    from v14_case import spread, thickness

    def volume(path):
        m = trimesh.load(path) if path else None
        return abs(float(m.volume)) if m is not None and len(m.faces) else 0.0
    out = {'durum': 'ÇİZİM ve hesap. Kapsül basılmadı, delik açılmadı.', 'imza': fingerprint(y), 'parcalar': {}, 'cakisma_mm3': {}, 'bilincli_bozma': {}}
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=8) as pool:
        def draw(part, name, change=None):
            return pool.submit(case.render, part, Path(tmp) / f'{name}.stl', SCAD, 'yon', {**defines(y), **(change or {})})
        made = {p: pool.submit(case.render, p, path, SCAD, 'yon', defines(y)) for p, path in STL.items()}
        probes = {p: draw(f'probe_{p}', p) for p in PROBES}
        broken = {n: draw(f'probe_{p}', f'b{i}', change) for i, (n, (change, p)) in enumerate(BREAKS.items())}
        wall, water_, open_ = draw('probe_delik_duvar', 'duvar'), draw('probe_su', 'su'), draw('probe_su_acik', 'acik')
        out['cakisma_mm3'] = {p: round(volume(j.result()), 3) for p, j in probes.items()}
        out['bilincli_bozma'] = {n: round(volume(j.result()), 3) for n, j in broken.items()}
        out['delinen_duvar_mm3'] = round(volume(wall.result()), 2)
        inside = {n: [round(-v, 1) for v in case.surfaces(trimesh.load(j.result())) if v < 0] for n, j in (('kapali', water_), ('epoksisiz', open_))}
        out['motor_boslugu_mm3'] = inside
        for p, j in made.items():
            m = trimesh.load(j.result())
            thin = spread(thickness(m))
            out['parcalar'][p] = {'kapali_ag': bool(m.is_watertight and m.is_winding_consistent), 'govde_sayisi': len(case.surfaces(m)), 'hacim_cm3': round(float(m.volume) / 1000, 3),
                                  'boy_mm': [round(float(v), 2) for v in m.extents], 'en_ince_mm': [[round(t, 2), at] for t, at in thin]}
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return out


def cad_errors(y, r=None):
    r, k = result() if r is None else r, y['kapsul']
    if r.get('imza') != fingerprint(y):
        return ['katı model eski: v13_side_motor.py --cad ile yeniden üretin']
    out = [f'{n}: kapalı tek gövde değil' for n, p in r['parcalar'].items() if not p['kapali_ag'] or p['govde_sayisi'] != 1]
    out += [f"{n}: en ince yer {p['en_ince_mm'][0][0]} mm" for n, p in r['parcalar'].items() if p['en_ince_mm'][0][0] < WALL - 0.02]
    out += [f'çakışma, {n}: {v} mm³' for n, v in r['cakisma_mm3'].items() if v > 0.001]
    out += [f'bilinçli bozma yakalanmadı: {n}' for n, v in r['bilincli_bozma'].items() if v <= 0.001]
    if set(r['bilincli_bozma']) != set(BREAKS) or set(r['cakisma_mm3']) != set(PROBES):
        out.append('kayıtta eksik denetim var')
    hole = len(y['gecis']['x']) * math.pi * y['gecis']['cap'] ** 2 / 4 * fit.load()['duvar_mm']
    if abs(r['delinen_duvar_mm3'] / hole - 1) > 0.03:
        out.append(f"delikler düz duvardan başka bir şeyi kesiyor: {r['delinen_duvar_mm3']} mm³, beklenen {hole:.2f}")
    room = math.pi * k['motor_yuvasi'][0] ** 2 / 4 * k['motor_yuvasi'][1]
    shut, bare = r['motor_boslugu_mm3']['kapali'], r['motor_boslugu_mm3']['epoksisiz']
    if len(shut) != 1 or abs(shut[0] / room - 1) > 0.05:
        out.append('motorun boşluğu dışarıya açık')
    if bare:
        out.append('su denetimi çalışmıyor: epoksisiz kapsül kapalı görünüyor')
    return out


def errors(y, dizme=None, with_cad=True):
    d, su, ist = merged(y, dizme), water.load(), station.load()
    return (inside_errors(y, d, su) + hole_errors(y, d, su) + pod_errors(y, su) + place_errors(y, d, ist) + electric_errors(y, d) + money_errors(y)
            + (cad_errors(y) if with_cad else []))


def report(y):
    d, su, p, v, t, tl = merged(y), water.load(), pod(y), electric(y), y['deney'], cost.tl
    r, (near, far), base = result().get('parcalar', {}), shake(d), cost.load()
    lines = [f'HATA: {e}' for e in errors(y)]
    lines += [f"Kapsül {y['kapsul']['en']:.0f} × {y['kapsul']['boy']:.0f} × {p['kalinlik']:.1f} mm; deri ile kayış arasında {p['ust']:.1f} mm; reçine {sum(x['hacim_cm3'] for x in r.values()):.2f} ml, epoksi {p['epoksi_cm3']:.2f} ml"]
    lines += [f"Bilek {a} mm: kapsül saatin ortasından {q['ortadan']:.0f}, kayış milinden {q['milden']:.0f} mm; iki motorun arası {q['iki_motor_arasi']:.0f} mm; açıkta kablo {q['kablo']:.0f} mm" for a, q in places(y, d).items()]
    lines += [f'{n}: boşluk {room:.2f} mm (suda {wet:.2f}, parmakla {press:.2f} gerekir)' for n, room, wet, press in tight_rooms(y, d, su)]
    lines += ['Kasada ikinci bir Ø10 × 3 mm motora yer ' + ('YOK (parçalara değerek bile)' if not spare_place(fit.load(), (10.0, 10.0, 3.0)) else 'var')]
    lines += [f'Tek motorlu sert kasa: titreşim yakın kenarda {near:.2f}, uzak kenarda {far:.2f} (serbest kasa hesabı)',
              f"Açılışta baz {1000 * v['acilis_v']:.1f} mV; açıkken baz akımı en az {v['baz_ma']:.1f} mA, istenen kazanç {v['zorlanan_kazanc']:.0f}; motorların en büyük akımı {v['tepe_ma']} mA; günde {v['gunluk_mah']:.1f} mAh",
              f"D2'de kartın SD direnci (R11) takılı olsaydı açılışta baz {v['sd_direnci_takiliysa_v']:.1f} V: motor dönerdi. Lehimden önce ölçülür"]
    for way in ('ucretli', 'aletler_var', 'kendimiz', 'ikisi'):
        x, m = extra_tl(y, way), money(y, way)
        lines.append(f"Bedel, {way}: ek {tl(x['beklenen'])} … {tl(x['yuksek'])}; saatle {tl(m['beklenen'])} … {tl(m['yuksek'])}" + ('  (sınırı aşar)' if m['yuksek'] >= cost.LIMIT else ''))
    lines += [f'Öneri, en pahalı hesapta {tl(x)} azaltır: {n}' for n, x in savings(base)]
    lines += [f"Masa denemesi: {t['deneme']} denemede en az {t['en_az_dogru']} doğru. Rastgele tutturma olasılığı {tail(t['deneme'], t['en_az_dogru'], 0.5):.0e}; geçen kişinin gerçek payı %95 güvenle en az %{100 * lower_bound(t['deneme'], t['en_az_dogru'], t['guven']):.0f}"]
    return '\n'.join(lines)


def main(argv):
    y = load()
    if '--sira' in argv:
        print(' '.join(f'{i + 1}:{s}' for i, s in enumerate(order(int(argv[argv.index('--sira') + 1]), y['deney']['deneme']))))
        return 0
    if '--cad' in argv:
        cad(y)
    print(report(y))
    return 1 if errors(y) else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
