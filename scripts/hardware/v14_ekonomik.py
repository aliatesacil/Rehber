#!/usr/bin/env python3
"""v14'ün ucuz sürümü: aynı ana kart, konum ve nabız devreleri boş, montajı ekip yapar. Bedel, süre ve üretim dosyaları.

  python scripts/hardware/v14_ekonomik.py            basamakları ve süreyi yazdırır; --record: ekonomik/hesap.json'u yazar
  python scripts/hardware/v14_ekonomik.py --cad      pencersiz arka kapak (OPENSCAD ortam değişkeni; ≈10 sn)
  python scripts/hardware/v14_ekonomik.py --build    ekonomik/uretim/ klasörü (KiCad ortamı); --check: klasör güncel mi (KiCad istemez)
HESAP ve ÇİZİM: hiçbir şey sipariş edilmedi, basılmadı. Bakır çizimi ana kartınkinin aynısıdır; yalnız dizilen parçalar ve arka kapak değişir.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v14_case as case  # noqa: E402
import v14_cost as cost  # noqa: E402
import v14_release as release  # noqa: E402

HOME = cost.BASE / 'ekonomik'
OUT, FOLDER, COVER, STL, SCAD = HOME / 'hesap.json', HOME / 'uretim', HOME / 'kapak.json', HOME / 'arka-kapak.stl', HOME / 'kapak.scad'
TARGET, WATCHES = 10000, 5
PULSE_GROUP = 'Nabız kartının ucu'                      # şemadaki grup; konum_nabiz sayfasının kalanı konum alıcısınındır
# Boş kalan yerlerle kalan devre arasındaki her hat ve parça olmayınca ne olduğu
CHECKED = {
    'GND': 'Toprak; değişmez.',
    '3V3': 'U11 ve C50 yalnız alıcıyı besler; 3,3 V çeviricisinin kondansatörleri (C5, C10, C11) kalır.',
    'VSYS': 'F1 yalnız nabız kartına gider.',
    'RST_N': 'U11 yalnız dinler; hattı R11 yukarı çeker, U3 ve U4 sürer.',
    'BOOT_N': 'D2 yalnız alıcı beslemesizken gerekliydi; R13 hattı yukarıda tutar.',
    'GPS_RX': 'Hat boşta kalmaz: UART açılınca çekirdek bacağın iç direncini yukarı çeker. J7 deneme ucu çalışır.',
    'AMP_SD': "Q3'ün kapıları gider; ses yükselteci R45 ile aynı kalır.",
    'I2C_SDA': 'Nabız kartının teli hatta binmez; 4,7k yeter (75 pF\'a kadar 300 ns).',
    'I2C_SCL': 'Nabız kartının teli hatta binmez; 4,7k yeter (75 pF\'a kadar 300 ns).',
}
JOIN = {'C19702': 'C96446', 'C25879': 'C25900'}         # 10 µF 10 V -> 25 V; 2,2k -> 4,7k (yalnız nabız kartı yokken): iki çeşit eksilir
PACKS = ('3 mm beyaz LED', 'Makaron', 'Bağlantı kablosu', 'Nötr silikon', 'Epoksi', 'Su geçirmez yapışkanlı film', 'Şeffaf pencereler', 'Hava geçiren ses zarları', 'Nabız penceresi', 'Anten yayı')
ANTENNA = 'Anten yayı'
STEPS = [('Bugünkü v14', {}, ''),
         ('Montajı ekip yapar', {'own': True}, 'Ücretli lehim ve montaj yok; işi ve hata riskini ekip üstlenir.'),
         ('Sarf malzemesi beş saate bir paket alınır', {'packs': True}, 'Saatte fark yok. Silikon, epoksi, film, saydam levha, zar, vida ve kablo bir kez alınır.'),
         ('Konum alıcısı çıkar', {'gps': False}, '"Neredeyim?" çalışmaz; acil çağrı konumsuz gider.'),
         ('Nabız ölçer çıkar', {'pulse': False}, '"Nabzımı ölç" çalışmaz; arka kapakta pencere kalmaz.'),
         ('İki parça çeşidi birleştirilir', {'join': True}, 'Kullanıcı için fark yok.')]
# Süreler, gün [en az, en çok]
JOBS = {'kasa, yurt dışı baskı': {'gun': [28, 40], 'dayanak': 'okundu', 'nerede': 'jlc3dp.com E-POST, 20-28 iş günü'},
        'kasa, yerel baskı': {'gun': [3, 7], 'dayanak': 'tahmin', 'nerede': 'teklif alınmadı'},
        'dizili kart': {'gun': [20, 25], 'dayanak': 'okundu', 'nerede': 'Türkiye\'deki satıcı (Elektromall) dizgi süresi'},
        'kamera': {'gun': [21, 28], 'dayanak': 'tahmin', 'nerede': 'uzun kablolu eşinin süresi (Seeed Türkiye, 3-4 hafta); 21 mm\'lik modülünki sorulmalı'},
        'montaj, bugünkü': {'gun': [7, 10], 'dayanak': 'tahmin', 'nerede': 'beş saat, silikon ve epoksinin kuruması dahil'},
        'montaj, ucuz sürüm': {'gun': [4, 7], 'dayanak': 'tahmin', 'nerede': 'alttan lehimlenen alıcı, nabız kartı, dört teli ve penceresi yok'}}
# Kamera Çin'den ayrı kuryeyle gelirse (arastirma/uretim/OZET.md bölüm 4-5)
CAMERA_USD, COURIER_USD, STAMP_TL, TERMINAL_TL, BROKER_TL = 10.0, 22.23, 1605.80, 2800.0, 3984.0


def load():
    return json.loads((cost.BASE / 'bom.json').read_text(encoding='utf-8'))


def left_out(gps, pulse):
    """Ana kartta boş bırakılan yerler."""
    design = json.loads((cost.BASE / 'kicad/design.json').read_text(encoding='utf-8'))
    return {p['ref'] for p in design if p['sheet'] == 'konum_nabiz' and not (pulse if p['grup'] == PULSE_GROUP else gps)}


def card(bom, gps, pulse, join=True):
    """bom.json'daki ana kartın, boş yerler çıkınca kalanı."""
    full, out, rows = bom['kartlar']['ana'], left_out(gps, pulse), {}
    known = {s['lcsc']: s for s in full['satirlar']}
    for s in full['satirlar']:
        refs = [r for r in s['yerler'] if r not in out]
        code = JOIN.get(s['lcsc'], s['lcsc']) if join and not (pulse and s['lcsc'] == 'C25879') else s['lcsc']
        if refs:
            rows.setdefault(code, {**known[code], 'yerler': []})['yerler'] += refs
    return {**full, 'satirlar': list(rows.values()), 'cesit': len(rows), 'xray': [r for r in full['xray'] if r not in out],
            'dizilen_parca': sum(len(s['yerler']) for s in rows.values()), 'parca_bedeli_usd': round(sum(s['usd'] * len(s['yerler']) for s in rows.values()), 3)}


def outside(d, watches, gps, pulse, own, packs):
    """cost.rest gibi: kart dışındakiler, saat başına (beklenen, yüksek), TL. packs: sarf paketleri saat başına değil, bir kez (yüksek hesapta iki kez) alınır."""
    base = cost.rest(d, watches, own)
    out = list(base)
    for r in d['kalemler'] + cost.EK:
        low, high = cost.v13.line(r, vat=cost.KDV), cost.v13.line(r, cost.v13.high_price(r, d['varsayilan_yuksek_carpan']), cost.KDV)
        if r['ad'].startswith(ANTENNA) and not gps:
            out = [out[0] - low, out[1] - high]
        elif packs and r['ad'].startswith(PACKS):
            out = [out[0] - low + min(low, high / watches), out[1] - high + min(high, 2 * high / watches)]
    return out


def price(gps=True, pulse=True, own=False, packs=False, join=False, how=(5, 5)):
    """Saat başına bedel, TL (düşük, beklenen, yüksek)."""
    d, bom, (boards, watches) = cost.v13.load(), load(), how
    if gps and pulse and not join:
        rows = cost.order(bom, boards, watches)
    else:
        rows = cost.estimate({'kartlar': {'ana': card(bom, gps, pulse, join), 'nabiz': bom['kartlar']['nabiz']}}, boards, watches, pulse, gps)
    low, high = outside(d, watches, gps, pulse, own, packs)
    return {k: round((base + c / watches) * (1 + d['beklenmedik_gider'])) for k, base, c in zip(('dusuk', 'beklenen', 'yuksek'), (low, low, high), cost.order_tl(rows))}


def courier_camera():
    """Kameralar ayrı kuryeyle gelirse saat başına eklenen, TL. Hesaptaki 1.484 TL'nin üstüne çıkan kısım, beklenmedik giderle."""
    own = (WATCHES * CAMERA_USD + COURIER_USD) * cost.KUR * (1 + cost.KDV) + STAMP_TL + TERMINAL_TL
    have = cost.v13.line(cost.KAMERA, vat=cost.KDV)
    return {k: round((v / WATCHES - have) * (1 + cost.v13.load()['beklenmedik_gider'])) for k, v in (('musavirsiz', own), ('musavirli', own + BROKER_TL))}


def schedule():
    """Bugünkü sıra: önce kasa denenir, sonra kart ve kamera. Hızlı sıra: kasa yerelde basılıp denenir; kart ve kamera aynı gün istenir."""
    day = {k: v['gun'] for k, v in JOBS.items()}
    chain = lambda case_, end: [day[case_][i] + max(day['dizili kart'][i], day['kamera'][i]) + day[end][i] for i in (0, 1)]
    return {'isler': JOBS, 'bugunku_sira_gun': chain('kasa, yurt dışı baskı', 'montaj, bugünkü'), 'hizli_sira_gun': chain('kasa, yerel baskı', 'montaj, ucuz sürüm')}


def result():
    chosen, steps = {}, []
    for name, change, note in STEPS:
        chosen |= change
        steps.append({'ad': name, 'fark': note, 'saat_tl': price(**chosen)})
    last = steps[-1]['saat_tl']['beklenen']
    bom = load()
    small = card(bom, False, False)
    return {'durum': 'HESAP. Birim fiyatlar okundu; satıcı payı, sarf malzemesi ve yerel baskı tahmindir. Bu sürüm için teklif alınmadı, hiçbir şey sipariş edilmedi. KDV, istasyon, kargo ve %20 beklenmedik gider dahil; ücretli montaj yok.',
            'kosul': f'{WATCHES} saat birlikte yapılır, montajı ekip yapar.', 'hedef_tl': TARGET, 'basamaklar': steps, 'bes_saatin_toplami_tl': WATCHES * last,
            'az_yapilirsa_saat_tl': {'iki saat': price(**chosen, how=(2, 2)), 'tek saat': price(**chosen, how=(2, 1))},
            'geri_eklenirse_tl': {'konum': price(**{**chosen, 'gps': True})['beklenen'] - last, 'nabız': price(**{**chosen, 'pulse': True})['beklenen'] - last},
            'kamera_kuryeyle_gelirse_tl': courier_camera(),
            'kart': {'dizilen_parca': small['dizilen_parca'], 'cesit': small['cesit'], 'rontgenli': len(small['xray']), 'parca_bedeli_usd': small['parca_bedeli_usd'],
                     'siparis_usd': round(sum(cost.estimate({'kartlar': {'ana': small, 'nabiz': bom['kartlar']['nabiz']}}, WATCHES, WATCHES, False, False).values()), 2)},
            'sure': schedule()}


# ---- arka kapak
def cover_sign():
    return hashlib.sha256((case.fingerprint() + SCAD.read_text(encoding='utf-8')).encode()).hexdigest()


def cover():
    return json.loads(COVER.read_text(encoding='utf-8')) if COVER.exists() else {}


def cover_errors(r):
    out = [] if r.get('imza') == cover_sign() else ['arka kapak eski: v14_ekonomik.py --cad']
    if not r.get('kapali_ag') or r.get('govde_sayisi') != 1:
        out.append('arka kapak: kapalı tek gövde değil')
    out += [f'arka kapak: {t} mm duvar, yer {at}' for t, at in r.get('en_ince_mm', []) if t < case.LIMITS['duvar_mm'] - 0.005]
    return out + [f'{n}: {v} mm³ iç içe' for n, v in r.get('cakisma_mm3', {}).items() if v > 0.001]


def cad():
    import trimesh
    m = trimesh.load(case.render('back', STL, SCAD, 'part_e'))
    r = {'durum': 'ÇİZİM. Basılmadı.', 'imza': cover_sign(), 'kapali_ag': bool(m.is_watertight and m.is_winding_consistent), 'govde_sayisi': case.bodies(m), 'hacim_cm3': round(float(m.volume) / 1000, 3),
         'boy_mm': [round(float(v), 2) for v in m.extents], 'en_ince_mm': [[round(t, 2), at] for t, at in case.spread(case.thickness(m))], 'cakisma_mm3': {}}
    with tempfile.TemporaryDirectory() as tmp:
        for p in ('probe_shell', 'probe_parts'):
            f = case.render(p, Path(tmp) / f'{p}.stl', SCAD, 'part_e')
            both = trimesh.load(f) if f else None
            r['cakisma_mm3'][p] = round(abs(float(both.volume)), 3) if both is not None and len(both.faces) else 0.0
    COVER.write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return r


# ---- üretim klasörü
def rows():
    return [(s['mpn'], s['yerler'], s['kilif'], s['lcsc']) for s in card(load(), False, False)['satirlar']]


def stls():
    return {**release.prints(), 'arka-kapak': STL}


def audit(folder=FOLDER):
    return release.audit(folder, ('ana',), rows(), stls())


def one_panel(tmp):
    import pcbnew
    path = tmp / 'panel.kicad_pcb'
    release.panel.assemble(pcbnew, {'ana': release.BOARDS['ana']}, path)
    release.panel.files(path, tmp)


def sources():
    return {str(p.relative_to(release.ROOT)): release.sha(p) for p in (release.BOARDS['ana'], cost.BASE / 'bom.json', Path(__file__).with_name('v14_panel.py'), STL)}


def build():
    release.produce(FOLDER, one_panel, ('ana',), rows(), stls())
    bad, summary = audit()
    if bad:
        raise SystemExit('\n'.join(bad))
    (FOLDER / 'icindekiler.json').write_text(json.dumps({
        'durum': 'Dosyalar üretildi ve bilgisayarda denetlendi. Hiçbir yere yüklenmedi, hiçbir şey sipariş edilmedi.', 'ozet': summary, 'kaynak_sha256': sources(),
        'dosya_sha256': {n: release.sha(FOLDER / n) for n in release.NAMES}}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def check():
    note = json.loads((FOLDER / 'icindekiler.json').read_text(encoding='utf-8'))
    bad, summary = audit()
    bad += [f'{n} değişmiş' for n, h in note['dosya_sha256'].items() if release.sha(FOLDER / n) != h]
    bad += [f'{n} yenilendi; klasör eski' for n, h in sources().items() if note['kaynak_sha256'].get(n) != h] + cover_errors(cover())
    if note['ozet'] != json.loads(json.dumps(summary)):
        bad.append('özet eski')
    return bad, summary


def main():
    if '--cad' in sys.argv:
        cad()
    if '--build' in sys.argv:
        build()
    r = result()
    if '--record' in sys.argv:
        OUT.write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    if {'--check', '--build', '--cad'} & set(sys.argv):
        bad, summary = check() if FOLDER.exists() else (cover_errors(cover()), {})
        print('\n'.join('HATA: ' + b for b in bad) or f'Klasör güncel: {json.dumps(summary, ensure_ascii=False)}')
        return int(bool(bad))
    for s in r['basamaklar']:
        print(f"{s['saat_tl']['beklenen']:>6} TL ({s['saat_tl']['dusuk']}-{s['saat_tl']['yuksek']})  {s['ad']}")
    print({k: v for k, v in r.items() if k not in ('basamaklar', 'durum', 'sure')})
    print('süre, gün: bugünkü sıra', r['sure']['bugunku_sira_gun'], '| hızlı sıra', r['sure']['hizli_sira_gun'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
