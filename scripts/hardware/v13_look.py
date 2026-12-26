#!/usr/bin/env python3
"""Dönen bakış (hardware/v13-modullu/bakis.json): içerideki küçük ayna kameranın yönünü çıkıntısız değiştirir.

Ayna kapağın altında yatarken kamera yan pencereden öne (yola) bakar; 45 derece inince üst pencereden yukarı (elin
sırtındaki menüye) bakar. Denetlenenler: ışığın yolu, aynanın dönüş payı, pencerelerin yapışma yeri, parça kutuları, bobinin
gücü, pil, su yolu ve bedel. Hesaptır; ayna ve bobin yapılmadı. 23 Aralık 2026: tasarım bırakıldı, hesap kayıttır.
"""
import copy
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v13_module_cost as cost  # noqa: E402
import v13_module_fit as fit  # noqa: E402
import v13_water as water  # noqa: E402

DATA = Path(__file__).resolve().parents[2] / 'hardware' / 'v13-modullu' / 'bakis.json'
BASE = DATA.with_name('bakis-dizme.json')      # denemenin dayandığı 23 Aralık dizilişi; ana diziliş 26 Aralık'ta kasayla değişti
MU0 = 4e-7 * math.pi


def load(path=DATA):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def lens(b):
    m = b['mercek']
    half = math.tan(math.radians(m['kosegen_derece'] / 2))
    return m['odak_mm'] / m['f_sayisi'] / 2, 0.6 * half, 0.8 * half       # pupil radius, tan of half the short/long side


def _turn(p, pivot, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    x, z = p[0] - pivot[0], p[1] - pivot[1]
    return pivot[0] + c * x - s * z, pivot[1] + s * x + c * z


def mirror(b, dizme):
    """The section through the lens axis: s runs from the lens to the front wall, z up to the lid (inner floor = 0)."""
    a, (r, tv, th) = b['ayna'], lens(b)
    cz, c, k, q = a['eksen_z_mm'], a['merkez_uzakligi_mm'], a['pay_mm'] / math.sqrt(2), math.sqrt(0.5)
    low, high = (c - r) / (1 + tv), (c + r) / (1 - tv)
    down = (low - k, cz - r - tv * low - k), (high + k, cz + r + tv * high + k)
    length = math.dist(*down)
    flat = (a['yatik_baslangic_mm'], a['yatik_z_mm']), (a['yatik_baslangic_mm'] + length, a['yatik_z_mm'])
    # the one point about which a 45 degree turn takes the mirror from reading to lying flat
    x, z = _turn(down[0], (0, 0), -45)
    dx, dz = flat[0][0] - x, flat[0][1] - z
    pivot = (dx / 2 + dz * q / (2 - 2 * q), dz / 2 - dx * q / (2 - 2 * q))
    back = [(p[0] + a['kalinlik_mm'] * q, p[1] - a['kalinlik_mm'] * q) for p in down]
    swept = [_turn(p, pivot, -deg) for deg in range(46) for p in (*down, *back)]
    lid = dizme['ic_mm'][2] + dizme['kapak_mm']
    top = (low - tv * (lid - (cz - r - tv * low)), high + tv * (lid - (cz + r + tv * high)))
    wall_in = max(max(p[0] for p in swept) + 0.4, pivot[0] + a['pim_yaricap_mm'] + 0.2,
                  top[1] + a['pay_mm'] + b['pencere']['bant_mm'] + b['pencere']['kenar_mm'] - dizme['duvar_mm'])
    wall_out = wall_in + dizme['duvar_mm']
    up, p = r + tv * wall_out, a['pay_mm']
    return {'asagi': down, 'yatik': flat, 'pim': pivot, 'supurme': swept, 'duvar_ic': wall_in, 'duvar_dis': wall_out,
            'ayna_mm': (length, 2 * (r + high * th) + 2 * p),
            'ust': (top[0] - p, top[1] + p), 'ust_eni': 2 * (r + th * (high + lid - cz - r - tv * high)) + 2 * p,
            'on': (cz - up - p, cz + up + p), 'on_eni': 2 * (r + th * wall_out) + 2 * p,
            'on_isin_ustu': cz + r + tv * flat[1][0]}


def layout(b, base=None):
    """The layout of 23 December (bakis-dizme.json) with the changes of this trial, the lying camera and the space the mirror needs."""
    d, change = copy.deepcopy(base or fit.load(BASE)), b['dizme_degisikligi']
    d['ic_mm'][0] = change['ic_x_mm']
    for name, new in change['parcalar'].items():
        if new is None:
            del d['parcalar'][name]
        else:
            d['parcalar'].setdefault(name, {}).update(copy.deepcopy(new))
    m, o, a = b['mercek'], mirror(b, d), b['ayna']
    mouth = d['ic_mm'][1] - o['duvar_ic']
    r, _, th = lens(b)
    # the arms go beside the picture, not into its upper corners
    half, plate = m['bas_mm'] / 2, max(o['ayna_mm'][1] / 2, r + th * o['pim'][0] + 0.1) + a['kol_mm']
    d['parcalar']['kamera_yatik'] = {
        'ad': 'Kamera başı, yatık', 'kose': [a['merkez_x_mm'] - half, mouth - m['bas_boyu_mm'], a['eksen_z_mm'] - half],
        'boyut': [m['bas_mm'], m['bas_boyu_mm'], m['bas_mm']], 'metal': True}
    d['parcalar']['ayna'] = {
        'ad': 'Aynanın dönüş yeri', 'kose': [a['merkez_x_mm'] - plate, mouth + d['en_az_aralik_mm'], 0.0],
        'boyut': [2 * plate, o['duvar_ic'] - d['en_az_aralik_mm'], max(p[1] for p in o['supurme'])]}
    d['bacaklar']['AYNA'] = {'gpio': b['surucu']['gpio']}
    d['guc']['okuma_ma_s'] = {k: v + [[1000 * coil(b, d)['akim_a'], b['surucu']['tutma_s']]]
                              for k, v in d['guc']['okuma_ma_s'].items()}
    return d


def coil(b, d):
    """A hand-wound flat coil under a magnet on the mirror's arm: on-axis field of a rectangular loop, dipole torque."""
    s, box = b['surucu'], d['parcalar']['bobin']
    w, (x, y, h) = s['sarim_eni_mm'], box['boyut']
    turns = int(w * h * s['doluluk'] / (math.pi / 4 * s['tel_vernikli_mm'] ** 2))
    wire_m = turns * 2 * (x + y - 2 * w) / 1000
    area = math.pi / 4 * (s['tel_mm'] / 1000) ** 2
    ohm = 1.72e-8 * wire_m / area
    amp = s['gerilim_v'] / ohm
    p, q = (x - w) / 2000, (y - w) / 2000
    dist = (s['miknatis_merkezi_mm'][2] - box['kose'][2] - h / 2) / 1000
    field = MU0 / math.pi * turns * amp * p * q / math.sqrt(p * p + q * q + dist * dist) \
        * (1 / (p * p + dist * dist) + 1 / (q * q + dist * dist))
    moment = s['miknatis_t'] * math.prod(s['miknatis_mm']) * 1e-9 / MU0
    torque = moment * field * math.cos(math.radians(22.5)) * 1e6
    need = s['agirlik_moment_g_mm'] * 9.81 * (s['tutma_g'] + s['okuma_g'])
    heat = s['gerilim_v'] * amp * s['tutma_s'] / (wire_m * area * 8960 * 385)
    return {'sarim': turns, 'ohm': ohm, 'akim_a': amp, 'tork_unm': torque, 'gereken_unm': need, 'pay': torque / need,
            'isinma_c': heat, 'moment': moment}


def focus(b):
    """Sharp range in mm: (straight ahead, through the close-up lens). Hyperfocal distance for a two-pixel blur."""
    m = b['mercek']
    h = m['odak_mm'] ** 2 / (m['f_sayisi'] * 2 * m['piksel_um'] / 1000) + m['odak_mm']
    d = b['yakin_cami_diyoptri'] / 1000
    return (h / 2, math.inf), (1 / (d + 2 / h), 1 / d)


def page(b, distance_mm, letter_mm=2.5):
    """What the camera sees of a page: width and height in mm, and pixels in a letter."""
    _, tv, th = lens(b)
    wide = 2 * distance_mm * th
    return wide, 2 * distance_mm * tv, letter_mm * b['mercek']['piksel'][0] / wide


def outer(d):
    w = d['duvar_mm']
    return d['ic_mm'][0] + 2 * w, d['ic_mm'][1] + 2 * w, d['ic_mm'][2] + d['taban_mm'] + d['kapak_mm']


def walk_hours(b, d):
    g = d['guc']
    return {k: g['pil_mah'] * g['kullanilir_pay'][k] / ma for k, ma in b['yuruyus']['akim_ma'].items()}


def money(b):
    base, extra = cost.total(cost.load()), 1 + cost.load()['beklenmedik_gider']
    return {k: base[k] + extra * sum(r[col] for r in b['ek_kalemler'])
            for k, col in (('beklenen', 'fiyat'), ('yuksek', 'fiyat_yuksek'))}


def errors(b, base=None):
    d = layout(b, base)
    o, a, room = mirror(b, d), b['ayna'], d['ic_mm']
    band, edge = b['pencere']['bant_mm'], b['pencere']['kenar_mm']
    low, high = -d['taban_mm'], room[2] + d['kapak_mm']
    out = fit.layout_errors(d) + fit.pin_errors(d)
    if o['on_isin_ustu'] > a['yatik_z_mm'] - a['kalinlik_mm']:
        out.append('yatık ayna öne bakışın üstünü kapatıyor')
    if min(p[0] for p in o['supurme']) < 0.15:
        out.append('ayna dönerken kameraya çarpıyor')
    if max(p[1] for p in o['supurme']) > room[2] - 0.2 or min(p[1] for p in o['supurme']) < 0.2:
        out.append('ayna dönerken kapağa ya da tabana çarpıyor')
    if o['on'][0] - band - edge < low or o['on'][1] + band + edge > high:
        out.append('ön pencere duvara sığmıyor')
    left, right = (a['merkez_x_mm'] + s * (max(o['ust_eni'], o['on_eni']) / 2 + band) for s in (-1, 1))
    if left < b['kapak_eki_x_mm'][1] or right + edge > room[0] + d['duvar_mm']:
        out.append('pencerelerin yapışma bandı kapak ekine ya da uca taşıyor')
    seam = b['kapak_eki_x_mm'][0]
    for name in ('tus_oku', 'tus_dur'):
        key = d['parcalar'][name]
        if key['kose'][0] + key['boyut'][0] / 2 + 5.5 > seam:
            out.append(f'{name}: silikon zar kapağın ekine taşıyor')
    c = coil(b, d)
    if c['pay'] < b['surucu']['en_az_pay']:
        out.append(f"bobin zayıf: gerekenin {c['pay']:.2f} katı")
    if c['isinma_c'] > 25:
        out.append(f"bobin {c['isinma_c']:.0f} derece ısınır")
    reed = d['parcalar']['sifirlama']
    gap = math.dist(b['surucu']['miknatis_merkezi_mm'][:2], [reed['kose'][0] + reed['boyut'][0], reed['kose'][1]])
    if gap < 15:
        out.append('ayna mıknatısı sıfırlama anahtarına yakın')
    su = water.load()
    del su['acikliklar']['kamera']
    for name in ('ust_pencere', 'on_pencere'):
        su['acikliklar'][name] = {'kapatici': '1 mm şeffaf pencere, dıştan yuvaya silikonla', 'bant_mm': band}
    return out + water.errors(su, d, back_sag=False)


def report(b):
    d, tl = layout(b), cost.tl
    o, c, (far, near), h, w, m = mirror(b, d), coil(b, d), focus(b), fit.battery_hours(d), walk_hours(b, d), money(b)
    wide, tall, px = page(b, 325)
    return '\n'.join([f'HATA: {e}' for e in errors(b)] + [
        'Dış ölçü: {:.1f} × {:.1f} × {:.1f} mm; çıkıntı yok'.format(*outer(d)),
        f"Ayna {o['ayna_mm'][0]:.1f} × {o['ayna_mm'][1]:.1f} mm; üst pencere {o['ust'][1] - o['ust'][0]:.1f} × {o['ust_eni']:.1f}, "
        f"ön pencere {o['on'][1] - o['on'][0]:.1f} × {o['on_eni']:.1f} mm",
        f'Net aralık: öne {far[0] / 1000:.1f} m ve ötesi; yukarı {near[0] / 10:.0f}–{near[1] / 10:.0f} cm',
        f'32,5 cm\'de {wide / 10:.1f} × {tall / 10:.1f} cm görünür; 2,5 mm harf {px:.0f} piksel',
        f"Bobin: {c['sarim']} sarım, {c['ohm']:.0f} Ω, {1000 * c['akim_a']:.0f} mA; tork {c['tork_unm']:.0f} µN·m, gerekenin "
        f"{c['pay']:.1f} katı; bir okumada {c['isinma_c']:.0f} °C ısınır",
        f"Pil, günde 30 okuma: {h['beklenen']:.0f} saat (kötü {h['kotu']:.0f}); sürekli yol uyarısında {w['beklenen']:.1f} saat "
        f"(kötü {w['kotu']:.1f})",
        f"Bedel: beklenen {tl(m['beklenen'])}, yüksek {tl(m['yuksek'])} (sınır {tl(cost.LIMIT)})"])


def main():
    b = load()
    print(report(b))
    return 1 if errors(b) else 0


if __name__ == '__main__':
    raise SystemExit(main())
