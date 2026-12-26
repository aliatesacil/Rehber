#!/usr/bin/env python3
"""Mikrofonlu PoC farkı (REHBER_POC_VOICE=1) v82 kasasına sığıyor mu? — kesin, muhafazakâr bir sınama.

Mikrofonlu fark GY-NEO6MV2 GPS modülünü ve 25 x 25 mm anteni söker; yerlerine DRV2605L titreşim sürücüsü
ve PDM MEMS mikrofon kartı gelir. v82'nin OpenSCAD çakışma yoklamaları (mechanical/v82-poc-dilimlenmis/
check.json, probe 1 ve 2) GPS modülü kutusu GPSM ve anten kutusu GPSA ile kasa, raf, güverte, ada desteği ve
iki kapak arasında sıfır kesişim buldu. Bu yüzden bu iki kutunun içinde kalan her kutu da o parçalarla
çakışamaz. Bu betik ölçüleri poc82.scad'den okur, iki yeni kartın zarfını yerleştirir ve:
  1. her zarfın GPSM ya da GPSA kutusunun tamamen içinde kaldığını,
  2. iki zarfın birbirine değmediğini,
  3. mikrofonun üstünden kapağın altına kalan yüksekliği
denetler. Kart zarfları bilerek bilinen kart ölçülerinden büyük tutuldu (lehim, kablo ve tolerans payı);
gerçek kartlar kumpasla ölçülüp buraya yazılmalı. Kablo yolu ve kapaktaki ses deliği bu sınamanın
kapsamında değildir (bkz. hardware/v10/research/poc-ses-ajani/README.md).

    python3 scripts/hardware/check_poc_voice_fit.py   # sonuç: hardware/v10/research/poc-ses-ajani/fit.json
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCAD = ROOT / 'mechanical/v82-poc-dilimlenmis/poc82.scad'
CHECK = ROOT / 'mechanical/v82-poc-dilimlenmis/check.json'
OUT = ROOT / 'hardware/v10/research/poc-ses-ajani/fit.json'

# Published outlines (Adafruit product pages, 7 Dec 2026): DRV2605L #2305 "25.8 x 17.8 x 4.6 mm",
# PDM MEMS mic #3492 "14.0 x 12.8 x 2.8 mm"; plus 0.3 mm per side for wire/solder exits. Placement:
#   - DRV2605L flat on the GPS deck, turned so its 25.8 mm runs along Y, where the GPS module lay. Its top
#     carries the 470 uF boost capacitor (BST_CAP) that rested on the GPS module (Kapton in between).
#   - Mic under the lid, in the cleared volume of the old patch antenna, port up to a lid hole.
MARGIN = 0.3
PARTS = {
    'drv2605l': {'size': [17.8, 25.8, 4.6], 'at': 'deck', 'xy': [8.0, 21.0],
                 'note': 'DRV2605L (Adafruit 2305), 25,8 mm Y yönünde, güvertede'},
    'pdm_mic': {'size': [14.0, 12.8, 2.8], 'at': 'lid', 'xy': [9.0, 38.0],
                'note': 'PDM mikrofon (Adafruit 3492), kapağın altında, ses girişi yukarıda'},
}
LID_GAP = 1.2   # mic top to lid underside: room for a foam gasket ring round the lid hole


def scad_vectors(text):
    """NAME=[a,b,c] and NAME=number assignments, with GD_Z/GD_T style references resolved."""
    nums = {k: float(v) for k, v in re.findall(r'\b([A-Z][A-Z0-9_]*)=(-?\d+(?:\.\d+)?)\s*[;,]', text)}

    def value(expr):
        expr = expr.strip()
        m = re.fullmatch(r'([A-Z][A-Z0-9_]*)\[(\d)\]\s*\+\s*([A-Z][A-Z0-9_]*)\[(\d)\](?:\s*\+\s*(\.?\d+(?:\.\d+)?))?', expr)
        if m:
            return vecs[m.group(1)][int(m.group(2))] + vecs[m.group(3)][int(m.group(4))] + float(m.group(5) or 0)
        m = re.fullmatch(r'([A-Z][A-Z0-9_]*)\s*\+\s*([A-Z][A-Z0-9_]*)', expr)
        if m:
            return nums[m.group(1)] + nums[m.group(2)]
        if re.fullmatch(r'[A-Z][A-Z0-9_]*', expr):
            return nums[expr]
        return float(expr)

    vecs = {}
    for name in ('GPSM_P', 'GPSM_S', 'GPSA_P', 'GPSA_S', 'BST_CAP_P', 'BST_CAP_S'):
        m = re.search(rf'\b{name}=\[(.*?)\];', text)   # elements may index other vectors: GPSM_P[2]+GPSM_S[2]
        vecs[name] = [value(e) for e in m.group(1).split(',')]
    nums['ZTOP'] = nums['H'] - nums['LID']
    return vecs, nums


def box(p, s):
    return [p, [p[i] + s[i] for i in range(3)]]


def inside(inner, outer, eps=1e-9):
    return all(outer[0][i] - eps <= inner[0][i] and inner[1][i] <= outer[1][i] + eps for i in range(3))


def overlap(a, b):
    return all(a[0][i] < b[1][i] and b[0][i] < a[1][i] for i in range(3))


def main():
    text = SCAD.read_text(encoding='utf-8')
    vecs, nums = scad_vectors(text)
    gpsm = box(vecs['GPSM_P'], vecs['GPSM_S'])
    gpsa = box(vecs['GPSA_P'], vecs['GPSA_S'])
    check = json.loads(CHECK.read_text(encoding='utf-8'))
    probes = {p['probe']: p for p in check['probes']}
    base_ok = probes[1]['ok'] and probes[2]['ok'] and probes[1]['volume_mm3'] == 0 and probes[2]['volume_mm3'] == 0
    cap = box(vecs['BST_CAP_P'], vecs['BST_CAP_S'])
    placed = {}
    for name, part in PARTS.items():
        size = [v + 2 * MARGIN for v in part['size'][:2]] + [part['size'][2] + MARGIN]
        z = gpsm[0][2] if part['at'] == 'deck' else nums['ZTOP'] - LID_GAP - size[2]
        placed[name] = box([part['xy'][0], part['xy'][1], z], size)
    results = {
        'source': str(SCAD.relative_to(ROOT)),
        'gps_module_box': gpsm, 'gps_antenna_box': gpsa, 'boost_cap_box': cap,
        'v82_probe1_modules': probes[1]['ok'], 'v82_probe2_case_shelf_deck_lids': probes[2]['ok'],
        'parts': {}, 'mutual_overlap': overlap(placed['drv2605l'], placed['pdm_mic']),
    }
    ok = base_ok and not results['mutual_overlap']
    for name, b in placed.items():
        within = inside(b, gpsm) or inside(b, gpsa)
        hits_cap = overlap(b, cap)
        results['parts'][name] = {'box': [[round(v, 2) for v in c] for c in b], 'inside_gps_volume': within,
                                  'overlaps_boost_cap': hits_cap, 'note': PARTS[name]['note']}
        ok = ok and within and not hits_cap
    # The capacitor lost its rest (the GPS module top): it must now sit on the DRV2605L.
    d = placed['drv2605l']
    support = max(0.0, min(d[1][0], cap[1][0]) - max(d[0][0], cap[0][0])) * max(0.0, min(d[1][1], cap[1][1]) - max(d[0][1], cap[0][1]))
    footprint = (cap[1][0] - cap[0][0]) * (cap[1][1] - cap[0][1])
    results['boost_cap_on_drv_fraction'] = round(support / footprint, 3)
    results['boost_cap_drop_mm'] = round(cap[0][2] - d[1][2], 2)   # spacer needed between DRV top and cap
    ok = ok and results['boost_cap_on_drv_fraction'] >= 0.75 and results['boost_cap_drop_mm'] >= 0
    mic_top = placed['pdm_mic'][1][2]
    results['mic_top_to_lid_mm'] = round(nums['ZTOP'] - mic_top, 2)
    results['all_ok'] = ok
    results['not_checked'] = ['kartlar kumpasla (yayımlanan ölçüler kullanıldı)', 'kablo yolu (GD_SLOT, ERM kabloları güverteye)',
                              'kapakta mikrofon ses deliği, conta ve mikrofon tutucusu (yeni kapak)', 'kütle ve denge',
                              'mikrofonun ses girişinin yönü (yayımlanmamış)']
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for name, r in results['parts'].items():
        print(f"{name}: {'sığıyor' if r['inside_gps_volume'] else 'SIĞMIYOR'} {r['box']}"
              f"{' — KONDANSATÖRLE ÇAKIŞIYOR' if r['overlaps_boost_cap'] else ''}")
    print(f"470 uF kondansatör DRV2605L üstünde: taban %{results['boost_cap_on_drv_fraction'] * 100:.0f}, "
          f"ara takoz {results['boost_cap_drop_mm']} mm")
    print(f"birbirine değme: {'var' if results['mutual_overlap'] else 'yok'}; mikrofon üstü - kapak altı: "
          f"{results['mic_top_to_lid_mm']} mm; v82 yoklama 1/2: {probes[1]['ok']}/{probes[2]['ok']}")
    print('SONUÇ:', 'GEÇTİ' if ok else 'KALDI', '->', OUT.relative_to(ROOT))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
