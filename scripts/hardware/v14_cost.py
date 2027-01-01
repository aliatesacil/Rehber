#!/usr/bin/env python3
"""v14 kartlı saatin bedeli (hardware/v14-anakart/maliyet.json). HESAP: hiçbir şey sipariş edilmedi.

  python3 scripts/hardware/v14_cost.py [--record]
Yol: Türkiye'deki JLC tabanlı satıcı. En az 5 kart basılır, en az 2'si dizilir. Kart fiyatı okundu. Beş dizili kartın dizgisi JLC'nin
kendi sayfasında okundu (TEKLIF); satıcının buna ekleyeceği pay TAHMİN. İki kart için teklif okunmadı: aynı birim fiyatlarla hesaplanır. Saatin öbür parçaları v13'ün fiyat listesinden gelir (hardware/v13-modullu/maliyet.json).
Siparişin sabit gideri büyük olduğu için saat başına bedel kaç saat yapıldığına bağlıdır: üç durum yazılır.
"""
import json
from pathlib import Path
import sys

import v13_module_cost as v13

BASE = Path(__file__).resolve().parents[2] / 'hardware' / 'v14-anakart'
OUT, LIMIT = BASE / 'maliyet.json', v13.LIMIT
KUR, KDV = 51.51, 0.20                                  # TL/$ (TCMB satış, 24 Aralık 2026)
DURUM = {'tek saat': (2, 1), 'iki saat, saat başına': (2, 2), 'beş saat, saat başına': (5, 5)}    # (dizili kart, yapılan saat)
PAY = (1.0, 1.3, 1.36)                                  # satıcının JLC listesine eklediği: düşük, beklenen, yüksek (kart fiyatından; dizgide doğrulanmadı)
PANEL_TL = (3831.37, 3831.37, 3831.37)                  # 79×70 panel, altın kaplama (0,5 mm aralıklı uçlar için); okundu, KDV ve gümrük dahil
USD = {'kurulum': 25.75, 'sablon': 8.27, 'kalip': 16.54, 'cesit': 1.55, 'paket_onay': 0.50, 'lehim': 0.864, 'ikinci_tasarim': 16.54}    # lehim kart başına, öbürleri sipariş başına
XRAY = ((10, 1.66), (50, 0.83), (200, 0.498))            # röntgen, $/parça: siparişin bütün parçaları sayılır
TEKLIF = {'nerede': 'jlcpcb.com, fiyat sayfası; sipariş verilmedi', 'tarih': '2026-12-25', 'dizili_kart': 5, 'kart_usd': 61.84,     # kargo, gümrük, KDV hariç; kart_usd ikinci tasarımı içerir
          'dizgi_usd': {'kurulum (iki tasarım)': 51.50, 'şablon': 8.27, 'parçalar (47 çeşit)': 119.90, '47 çeşit parçanın yüklenmesi': 72.85,
                        'lehim': 4.32, 'kalıp': 16.54, 'röntgen': 24.90, 'paket': 0.50}}
BASKI = {'nerede': 'jlc3dp.com, fiyat sayfası; sipariş verilmedi', 'tarih': '2026-12-25', 'saat': 5, 'kargo_usd': 19.63, 'kargo': 'E-POST, 20-28 iş günü, 0,48 kg',
         'beyaz_usd': {'üst kabuk × 6': 3.54, 'arka kapak × 6': 1.92, 'kalıp, iki parça': 0.64, 'istasyon tabanı × 5': 5.40, 'istasyon yuvası × 5': 1.65},     # 9600 reçine
         'siyah_kabuk_toplam_usd': 24.01, 'deneme_usd': 2.96, 'deneme_kargo_usd': 12.25,      # JLC Black: üst kabuklar 9,24, kapaklar 7,08; deneme: her parçadan bir, beyaz
         'not': 'Gümrüğü okunmadığı için hesaba katılmadı; hesapta yerel baskı tarifesi durur.'}
ALICI_USD = 9.90                                        # MAX-M10S, elle lehimlenir
KAMERA = {'grup': 'elektronik', 'ad': 'OV5640 AF kamera modülü, 21 mm kablolu (fiyat, Türkiye satışındaki uzun kablolu eşinin: Seeed 114993115. Kısasının ilanı 10 $; kargosu ve gümrüğü okunmadı, aradaki pay onlar içindir)', 'satici': 'seeedstudio.com.tr', 'adet': 1, 'fiyat': 1237.0, 'kdv_dahil': False}
YERINE = ('Seeed XIAO', 'MPU6050', 'PAM8403', 'Delikli pertinaks', 'İnce tel', '14 mm reed', 'BC817-40', '1N4148WS', 'B5819W', 'Direnç', 'Kondansatör',    # kartın üstündekiler: v13 listesinden düşer
          'Isı anahtarı', 'Isı pedi', 'Kamera kapağı')      # v14'te şarjı NTC keser, işlemci kartı ayrı değil, kamera kapağı yok; tuş kalıbı ve sünger EK'tedir
BIR_KEZ = ('Deneme baskısı', 'Lehim teli', 'Lehim pastası', 'Kapton bant', 'Tuş zarının')         # siparişe bir kez alınır (kargolar da); reçine gövdenin biri su deneyi içindir
GOVDE = 'Su geçirmez reçine gövde'
EK = [KAMERA, {'grup': 'su', 'ad': 'Nabız penceresi, siyah bant, sünger, contalar, M1.6 vida ve somunlar', 'satici': 'yerel', 'adet': 1, 'fiyat': 200.0, 'fiyat_yuksek': 400.0, 'kdv_dahil': True},
      {'grup': 'elektronik', 'ad': 'Anten yayı ve bakır şerit', 'satici': 'yerel', 'adet': 1, 'fiyat': 100.0, 'fiyat_yuksek': 250.0, 'kdv_dahil': True},
      {'grup': 'elektronik', 'ad': 'Isı ölçer ERTJ0ER103H, iki ince teli ve kapton bandı, pile yapışır (LCSC C236281, 10 adet 0,58 $; kargo payı tahmin)', 'satici': 'yerel', 'adet': 1, 'fiyat': 60.0, 'fiyat_yuksek': 150.0, 'kdv_dahil': True},
      {'grup': 'su', 'ad': 'Hava geçiren ses zarları (ePTFE; v13 filminin üstüne eklenen fark, tahmin)', 'satici': 'yerel', 'adet': 1, 'fiyat': 300.0, 'fiyat_yuksek': 700.0, 'kdv_dahil': True},
      {'grup': 'govde', 'ad': 'Tuş zarının reçine kalıbı (8 ml, KTÜ tarifesi 43 TL/ml) ve iki bileşenli silikonu (tahmin)', 'satici': 'yerel', 'adet': 1, 'fiyat': 650.0, 'fiyat_yuksek': 950.0, 'kdv_dahil': True}]


def xray(parts):
    """Röntgen bedeli, $; ucuz basamak yalnız o basamaktaki parçalara uygulanır (temkinli okuma)."""
    total, done = 0.0, 0
    for upto, price in XRAY:
        n = max(0, min(parts, upto) - done)
        total, done = total + n * price, done + n
    return total


def order(bom, boards, watches, pulse=True, gps=True):
    """Kart siparişinin satırları, $ (panel fiyatı ayrı)."""
    if pulse and gps and boards == TEKLIF['dizili_kart']:
        return {**TEKLIF['dizgi_usd'], 'ikinci tasarım': USD['ikinci_tasarim'], 'konum alıcısı': ALICI_USD * watches}
    return estimate(bom, boards, watches, pulse, gps)


def estimate(bom, boards, watches, pulse=True, gps=True):
    """order'ın teklif okunmamış hali: birim fiyatlardan."""
    main, wrist = bom['kartlar']['ana'], bom['kartlar']['nabiz']
    plain = xray(len(main['xray']) * boards)
    rows = {'kurulum, şablon, kalıp, paket': USD['kurulum'] + USD['sablon'] + USD['kalip'] + USD['paket_onay'] + USD['lehim'] * boards,
            f"{main['cesit']} çeşit parçanın yüklenmesi": main['cesit'] * USD['cesit'],
            'röntgen': plain, 'ana kartın parçaları': main['parca_bedeli_usd'] * boards}
    if gps:
        rows['konum alıcısı'] = ALICI_USD * watches
    if pulse:
        rows['nabız kartı: ikinci tasarım, kurulum, çeşit'] = USD['ikinci_tasarim'] + USD['kurulum'] + wrist['cesit'] * USD['cesit']
        rows['nabız kartı: parça ve röntgen'] = wrist['parca_bedeli_usd'] * boards + xray((len(main['xray']) + len(wrist['xray'])) * boards) - plain
    return rows


def order_tl(rows):
    usd = sum(rows.values())
    return [panel + usd * KUR * share * (1 + KDV) for panel, share in zip(PANEL_TL, PAY)]


def rest(d, watches, own=False):
    """Kart dışında kalan her şey, saat başına (beklenen, yüksek), TL. own: montajı ekip yapar, ücretli işçilik yok."""
    def share(r):
        if r['grup'] == 'kargo' or r['ad'].startswith(BIR_KEZ):
            return 1 / watches
        return (watches + 1) / 2 / watches if r['ad'].startswith(GOVDE) else 1
    rows = [r for r in d['kalemler'] if not r['ad'].startswith(YERINE) and not (own and r['grup'] == 'iscilik')] + EK
    return [sum(share(r) * v13.line(r, price(r), KDV) for r in rows) for price in (lambda r: None, lambda r: v13.high_price(r, d['varsayilan_yuksek_carpan']))]


def result():
    d, bom = v13.load(), json.loads((BASE / 'bom.json').read_text(encoding='utf-8'))
    extra, out = 1 + d['beklenmedik_gider'], {}
    for name, (pulse, gps) in {'konum ve nabız': (True, True), 'yalnız konum': (False, True), 'ikisi de yok': (False, False)}.items():
        out[name] = {'siparis_usd': {}, 'siparis_tl': {}, 'saat_tl': {}}
        for how, (boards, watches) in DURUM.items():
            rows, (low, high) = order(bom, boards, watches, pulse, gps), rest(d, watches)
            cards = order_tl(rows)
            out[name]['siparis_usd'][how] = {k: round(v, 2) for k, v in rows.items()}
            out[name]['siparis_tl'][how] = [round(c) for c in cards]
            out[name]['saat_tl'][how] = {k: round((base + c / watches) * extra) for k, base, c in zip(('dusuk', 'beklenen', 'yuksek'), (low, low, high), cards)}
    both, own = out['konum ve nabız']['siparis_tl'], {}
    for how, (_, watches) in DURUM.items():
        low, high = rest(d, watches, own=True)
        own[how] = {k: round((base + c / watches) * extra) for k, base, c in zip(('dusuk', 'beklenen', 'yuksek'), (low, low, high), both[how])}
    return {'durum': "HESAP. Beş dizili kart için jlcpcb.com 25 Aralık 2026'da 360,62 $ gösterdi (kargo, gümrük ve KDV hariç); buna eklenen satıcı payı tahmindir. Hiçbir şey sipariş edilmedi. KDV, montaj işçiliği, istasyon, kargo ve %20 beklenmedik gider dahil.",
            'teklif': TEKLIF, 'baski_teklifi': BASKI, 'yok_sayilan': ['tek kamera için yurt dışı kargosu ve gümrük, kamera payını aşarsa', 'yanan ya da bozuk çıkan kart', 'ev bilgisayarı, yazılım ve tasarım emeği'],
            'sinir_tl': LIMIT, 'kart_disi_tl': {how: [round(x) for x in rest(d, n)] for how, (_, n) in DURUM.items()}, 'secenekler': out, 'montaji_ekip_yaparsa_saat_tl': own}


def main():
    r = result()
    if '--record' in sys.argv:
        OUT.write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('kart dışı', r['kart_disi_tl'])
    for name, o in r['secenekler'].items():
        print(name)
        for how, t in o['saat_tl'].items():
            print(f"   {how}: {t['dusuk']} / {t['beklenen']} / {t['yuksek']} TL (sipariş {o['siparis_tl'][how]} TL)", 'sınırın altında' if t['yuksek'] < LIMIT else 'SINIRI AŞAR' if t['beklenen'] >= LIMIT else 'sınırı aşabilir')
    print('montajı ekip yaparsa (konum ve nabız)', r['montaji_ekip_yaparsa_saat_tl'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
