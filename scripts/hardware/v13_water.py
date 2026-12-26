#!/usr/bin/env python3
"""Modüllü saatin su dayanımı hesabı: her açıklığın kapatıcısı var mı, 1 m su kapağı, tuşu ya da filmi zorluyor mu?

Yükler v84'ün IP hesabından alınır (scripts/mechanical/ip_estimate.py). Hesap deneyin yerine geçmez.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts' / 'mechanical'), str(ROOT / 'scripts' / 'hardware')]
import ip_estimate  # noqa: E402
import v13_module_fit as fit  # noqa: E402

DATA = ROOT / 'hardware' / 'v13-modullu' / 'su.json'
ALWAYS = ('ek_yeri', 'mikrofon')          # parça kutusu olmayan ama dışarı açılan yollar
KEY_MARGIN, SEAM_MARGIN, FILM_MARGIN, SAG_MARGIN = 1.5, 3.0, 2.0, 1.5


def load(path=DATA):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def loads():
    """kPa. ice: bilekten (33 °C) 15 °C suya, 1 m. disa: hava deliği olmadığından uçak kabini."""
    cases = {c['id']: c for c in ip_estimate.load_cases()}
    return {'ice': cases['ipx7_soguk']['inward_kpa'],
            'disa': max(cases['ucak']['outward_kpa'], cases['sicak_dus']['outward_kpa'])}


def lid_sag_mm(dizme, e_mpa, x=None, y=None, plate='kapak_mm'):
    """Kenarlarından serbest oturan düz kapağın çökmesi (ankastre kapaktan fazla: güvenli taraf). plate: 'taban_mm' arka kapak içindir."""
    a, b = max(dizme['ic_mm'][:2]), min(dizme['ic_mm'][:2])
    d = e_mpa * dizme[plate] ** 3 / (12 * (1 - 0.35 ** 2))
    q = loads()['ice'] / 1000
    centre = 16 * q / (math.pi ** 6 * d) / (1 / a ** 2 + 1 / b ** 2) ** 2
    if x is None:
        return centre
    return centre * math.sin(math.pi * x / dizme['ic_mm'][0]) * math.sin(math.pi * y / dizme['ic_mm'][1])


def _nearest_to_centre(part, room):
    return [min(max(room[i] / 2, part['kose'][i]), part['kose'][i] + part['boyut'][i]) for i in (0, 1)]


def _over(a, b):
    return all(a['kose'][i] < b['kose'][i] + b['boyut'][i] and b['kose'][i] < a['kose'][i] + a['boyut'][i] for i in (0, 1))


def _common(a, b):
    low = [max(a['kose'][i], b['kose'][i]) for i in (0, 1)]
    return {'kose': low, 'boyut': [min(a['kose'][i] + a['boyut'][i], b['kose'][i] + b['boyut'][i]) - low[i] for i in (0, 1)]}


def closing_mm(dizme, e_mpa, at, back=True):
    """İki kapağın verilen yerde birbirine yaklaşması. Arka kapaktaki tel kanalı onu en çok %8 yumuşatır (değişken kalınlıklı levha hesabı, 0,4 mm derinlik); %10 sayılır."""
    weak = 1.1 if dizme.get('kasa', {}).get('olcu', {}).get('kablo_kanali') else 1.0
    return lid_sag_mm(dizme, e_mpa, *at) + back * weak * lid_sag_mm(dizme, e_mpa, *at, plate='taban_mm')


def cable_rooms(dizme):
    """[((kablo, üstündeki, altındaki), (x, y), mm)]: kapağa asılı bir parça ile arka kapaktaki bir parçanın arasından geçen kablonun payı."""
    out, parts = [], dizme['parcalar']
    top = {n for n, p in parts.items() if p.get('kapaga_yapisik') or p.get('kapaktan_cikar')}
    hung = [(n, b) for n in top for b in fit.bodies(parts[n])]
    hung += [(f'tuş duvarı {i + 1}', {'kose': [w[0], w[1], parts['tus_oku']['kose'][2]], 'boyut': [w[2] - w[0], w[3] - w[1], 9.0]})
             for i, w in enumerate(dizme.get('kasa', {}).get('olcu', {}).get('tus_duvarlari', []))]
    fixed = [(n, b) for n, p in parts.items() if n not in top for b in fit.bodies(p)]
    for name, c in dizme.get('kablolar', {}).items():
        if name == 'aciklama':
            continue
        wx, wy, h = fit.section(c)
        for x, y, z in fit.route(c['yol'], c.get('en_az_yaricap_mm', 0.0))[0]:
            box = {'kose': [x - wx / 2, y - wy / 2], 'boyut': [wx, wy]}
            above = [(q['kose'][2], m) for m, q in hung if _over(box, q) and q['kose'][2] > z]
            below = [(q['kose'][2] + q['boyut'][2], m) for m, q in fixed if _over(box, q) and q['kose'][2] < z and m not in c.get('icinden', ())]
            low, over = min(above, default=(dizme['ic_mm'][2], 'üst kapak'))
            high, under = max(below, default=(0.0, 'arka kapak'))
            out.append(((name, over, under), (min(max(x, 0), dizme['ic_mm'][0]), min(max(y, 0), dizme['ic_mm'][1])), low - high - h))
    return out


def cable_errors(dizme, e_mpa):
    """Kapaklar çökünce kabloya kalan en dar yer (mm); eksi: ezilir."""
    out = {}
    for key, at, room in cable_rooms(dizme):
        out[key] = min(out.get(key, 9.0), room - closing_mm(dizme, e_mpa, at) * SAG_MARGIN)
    return out


def part_rooms(dizme):
    """[((parça, üstündeki), (x, y), mm)]: arka kapaktaki her parça ile üstündeki parça ya da kapak arasındaki boşluk, ortaya en yakın yerde."""
    out, parts, room = [], dizme['parcalar'], dizme['ic_mm']
    hung = {n: p for n, p in parts.items() if p.get('kapaga_yapisik')}
    fixed = {n: p for n, p in parts.items() if not (p.get('kapaktan_cikar') or p.get('kapaga_yapisik'))}
    for n, p in fixed.items():
        above = [(room[2], p, 'kapağa')] + [(q['kose'][2], _common(p, q), m) for m, q in hung.items() if _over(p, q)]
        out += [((n, name), _nearest_to_centre(area, room), low - p['kose'][2] - p['boyut'][2]) for low, area, name in above]
        for m, q in parts.items():                        # kapağın deliğinden çıkan parçanın (kamera, LED) içeride kalan ucu
            out += [((n, m), _nearest_to_centre(_common(b, q), room), q['kose'][2] - b['kose'][2] - b['boyut'][2])
                    for b in (fit.bodies(p) if q.get('kapaktan_cikar') else ()) if _over(b, q)]
    return out


def film_bulge_mm(su, hole_mm):
    m, r = su['malzeme'], hole_mm / 2
    return (3 * (1 - 0.45) * loads()['ice'] / 1000 * r ** 4 / (8 * m['film_e_mpa'] * m['film_kalinlik_mm'])) ** (1 / 3)


def film_stress_mpa(su, hole_mm):
    h, r = film_bulge_mm(su, hole_mm), hole_mm / 2
    return loads()['ice'] / 1000 * (r * r + h * h) / (2 * h) / (2 * su['malzeme']['film_kalinlik_mm'])


def key_force_n(hole_mm):
    return loads()['ice'] / 1000 * math.pi * hole_mm ** 2 / 4


def seam_stress_mpa(su, dizme):
    x, y = dizme['ic_mm'][:2]
    band, wall = su['acikliklar']['ek_yeri']['bant_mm'], dizme['duvar_mm']
    return loads()['disa'] / 1000 * x * y / (2 * (x + y + 2 * wall) * band)


def errors(su, dizme, back_sag=True):
    """back_sag=False yalnız bırakılan ayna denemesi (v13_look.py) içindir: 23 Aralık'ta arka kapağın çökmesi sayılmıyordu."""
    out, open_ways = [], su['acikliklar']
    m = su['malzeme']
    needed = [n for n, p in dizme['parcalar'].items() if p.get('disariya')] + list(ALWAYS)
    out += [f'{n}: dışarı açılıyor, kapatıcısı yok' for n in needed if n not in open_ways]
    for n, o in open_ways.items():
        if o['bant_mm'] < su['en_az_bant_mm']:
            out.append(f"{n}: bant {o['bant_mm']} mm (en az {su['en_az_bant_mm']})")
        if 'basma_kuvveti_n' in o and key_force_n(o['delik_capi_mm']) * KEY_MARGIN > o['basma_kuvveti_n']:
            out.append(f"{n}: su {key_force_n(o['delik_capi_mm']):.2f} N ile basabilir")
        if o.get('film'):
            hole, r = o['delik_capi_mm'], o['delik_capi_mm'] / 2
            if film_bulge_mm(su, hole) > o['arka_bosluk_mm']:
                out.append(f'{n}: film {film_bulge_mm(su, hole):.2f} mm şişer, arkasında {o["arka_bosluk_mm"]} mm var')
            if film_stress_mpa(su, hole) * SEAM_MARGIN > m['film_dayanim_mpa']:
                out.append(f'{n}: film yırtılabilir')
            pull = loads()['ice'] * r * r / ((r + o['bant_mm']) ** 2 - r * r)
            if pull * FILM_MARGIN > m['film_yapiskan_kpa']:
                out.append(f'{n}: film yapışkanı {pull:.1f} kPa ile sökülebilir')
    e_mpa = su['govde']['e_mpa']
    # Üst kapak içe, parçaların yattığı arka kapak da içe çöker: ikisi yaklaşır (26 Aralık'a kadar yalnız üst kapak sayılıyordu).
    for (n, name), at, gap in part_rooms(dizme):
        sag = closing_mm(dizme, e_mpa, at, back_sag) * SAG_MARGIN
        if gap < sag:
            out.append(f'{n}: {name} payla {sag:.2f} mm yaklaşıyor (kapak çökmesi), boşluk {gap:.2f} mm')
    out += [f'{n} kablosu: {a} ile {b} arasında ezilir, kapaklar çökünce {-v:.2f} mm yer eksik' for (n, a, b), v in cable_errors(dizme, e_mpa).items() if v < 0]
    if 'ek_yeri' in open_ways and seam_stress_mpa(su, dizme) * SEAM_MARGIN > m['rtv_dayanim_mpa']:
        out.append('ek_yeri: uçakta açılabilir')
    return out


def report(su, dizme):
    load_, keys = loads(), su['acikliklar']['tus_oku']
    hole = su['acikliklar']['hoparlor']['delik_capi_mm']
    lines = [f'HATA: {e}' for e in errors(su, dizme)] + [
        f"Yük: 1 m soğuk suda içe {load_['ice']:.1f} kPa, uçakta dışa {load_['disa']:.1f} kPa",
        f"Kapak ortada {lid_sag_mm(dizme, su['govde']['e_mpa']):.2f}, arka kapak {lid_sag_mm(dizme, su['govde']['e_mpa'], plate='taban_mm'):.2f} mm içe çöker",
        f"Su tuşu {key_force_n(keys['delik_capi_mm']):.2f} N ile iter; tuş {keys['basma_kuvveti_n']} N'da basılır",
        f"Ses filmi {film_bulge_mm(su, hole):.2f} mm şişer, gerilme {film_stress_mpa(su, hole):.1f} MPa "
        f"(dayanım {su['malzeme']['film_dayanim_mpa']} MPa, varsayım)",
        f"Ek yeri uçakta {seam_stress_mpa(su, dizme):.2f} MPa çekilir (silikon {su['malzeme']['rtv_dayanim_mpa']} MPa, varsayım)",
        f"{len(su['acikliklar'])} açıklığın hepsinin kapatıcısı tanımlı. Bu bir hesaptır; hedef IPX7, o da ancak deney geçince söylenir. Toz için deney planı yok."]
    return '\n'.join(lines)


def main():
    su, dizme = load(), fit.load()
    print(report(su, dizme))
    return 1 if errors(su, dizme) else 0


if __name__ == '__main__':
    raise SystemExit(main())
