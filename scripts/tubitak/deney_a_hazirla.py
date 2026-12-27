#!/usr/bin/env python3
"""Deney A hazırlığı: altın standart, çekim kurası ve okuma öncesi denetim (DENEY_PROTOKOLLERI.md §A.6).

altin     İki yazarın birbirini görmeden doldurduğu formları karşılaştırır ve kilitli altin.csv üretir.
          1) `altin --bos-form` iki boş form yazar: altin_form_O1.csv, altin_form_O2.csv (ürün listesiyle).
             Değer biçimi: doz `500 mg`, `0.5 mg`; SKT `03/2028` ya da `15.03.2028`; fiyat `45.90`.
             Üründe o değer yoksa hücreye `yok` yazılır. Boş hücre "unutulmuş" sayılır ve kabul edilmez.
          2) `altin` formları karşılaştırır, uyuşma oranını yazar. Uyuşmazlık varsa uyusmazlik.csv üretir; Ö3 ürüne
             bakıp `karar`, `karar_veren`, `neden` sütunlarını doldurur ve aynı komut yeniden çalıştırılır.
          3) Uyuşmazlık kalmayınca altin.csv ve altin_kilit.json (tarih, sha256, uyuşma oranı) yazılır.
             `--izlenen` git'te izlenecek kopyayı da koyar: docs/tubitak-2204a/veri/deney_a_altin.csv (+ _kilit.json).
          Kilitten sonra değişiklik yalnız `--yeniden-kilitle "neden"` ile olur; eski liste saklanır. Okuma başlamışsa
          değişen ürünlerin satırları yedeklenip okuma tablosundan çıkarılır (deney_a_calistir.py onları ham yanıtlardan
          yeniden yazar) ve kör kararlar silinip yeniden verilir.
kura      Işık bloklarının, blok içinde ürünlerin ve her ürünün açılarının sırasını tohumla çeker.
          Yazdıkları: fotolar.csv (F001, F002 … çekim sırasıyla; ışık ölçümü boş), cekim_listesi.html (yazdırılır),
          kura.json. Doldurulmaya başlanmış fotolar.csv'nin üzerine yazmaz.
denetle   Okumadan önce: eksik/bozuk fotoğraf, boyut 1600×1200, birebir aynı dosya, eksik lüks, ±%20 dışı ışık,
          altın değeri olmayan ürün, kilitten sonra değişmiş altin.csv. Sorun varsa çıkış kodu 1.

kor-kopya      Okuma bitince: kor_degerlendirme.csv yazar. Yalnız tür, altın değer ve okunan değer görünür; yol, fotoğraf
          ve model görünmez. Aynı üçlü bir kez sorulur, sıra karışıktır.
kor-birlestir  Doldurulan kararları asıl tablonun `dogru_mu` sütununa işler; önce yedek alır. Eksik/fazla satır, değişmiş
          metin, boş karar ya da sonradan değişmiş asıl tablo varsa hiçbir şey yazmaz.

Bütün dosyalar release/deney-a/ altındadır (git dışı); prova için `--klasor` verin.

Örnek:
  .tools/placement-python/bin/python scripts/tubitak/deney_a_hazirla.py altin --bos-form
  .tools/placement-python/bin/python scripts/tubitak/deney_a_hazirla.py altin --izlenen
  .tools/placement-python/bin/python scripts/tubitak/deney_a_hazirla.py kura --tohum 2027
  .tools/placement-python/bin/python scripts/tubitak/deney_a_hazirla.py denetle
"""
import argparse
import datetime
import html
import random
import re
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deney_a_ortak as o  # noqa: E402

# Protokol A.3: 15 ilaç kutusu (doz + SKT), 10 gıda (SKT, varsa fiyat), 5 raf etiketi ya da fatura (fiyat).
# Formda her ürün için üç tür de sorulur: plan dışı türler ölçülmez, yalnız "üründe var mı" bilgisi kilide yazılır.
URUN_DUZENI = (('ilac', 15, ('doz', 'skt')), ('gida', 10, ('skt', 'fiyat')), ('raf', 5, ('fiyat',)))
OLCULEN = {kategori: turler for kategori, _, turler in URUN_DUZENI}
FORM_SUTUNLARI = ['urun_id', 'kategori', 'deger_turu', 'deger', 'not']
KOR_SUTUNLARI = ['satir_id', 'deger_turu', 'altin_deger', 'okunan_deger', 'dogru_mu']
KARAR_SUTUNLARI = ['urun_id', 'kategori', 'deger_turu', 'deger_1', 'deger_2', 'karar', 'karar_veren', 'neden']
YOK = 'yok'


# ------------------------------------------------------------------ altın standart

def deger_bicimle(tur, metin):
    """Formdaki değeri şablon biçimine getirir ('0,5 MG' -> '0.5 mg'); 'yok' olduğu gibi. Biçimsizse ValueError."""
    m = ' '.join(metin.split())
    if m.casefold() == YOK:
        return YOK
    if tur == 'doz':
        d = m.lower().replace(',', '.')
        parca = r'\d+(?:\.\d+)? ?(?:mg|mcg|g|ml|iu)'
        if not re.fullmatch(rf'{parca}(?: ?[/+] ?{parca})*', d):
            raise ValueError('doz "500 mg" biçiminde olmalı')
        if re.search(r'[1-9]\d*\.\d{3}(?!\d)', d):
            raise ValueError('binlik ayırıcı yazmayın: "1000 mg"')   # 1.000 mg: bin mi, bir mi belli değil
        d = re.sub(r'(\d) ?(mg|mcg|g|ml|iu)', r'\1 \2', d)
        return re.sub(r' ?([/+]) ?', r'\1', d)
    if tur == 'skt':
        a = re.fullmatch(r'(\d{1,2})[./-](\d{4})', m)
        g = re.fullmatch(r'(\d{1,2})[./-](\d{1,2})[./-](\d{4})', m)
        if g and '.' not in m and g[1] != g[2] and max(int(g[1]), int(g[2])) <= 12:
            # Tablo programı 05.03.2028'i ABD düzeninde 03/05/2028 diye kaydedebilir.
            raise ValueError('hangisi gün belli değil; noktayla yazın: "15.03.2028"')
        try:
            if a:
                datetime.date(int(a[2]), int(a[1]), 1)
                return f'{int(a[1]):02d}/{a[2]}'
            if g:
                return f'{datetime.date(int(g[3]), int(g[2]), int(g[1])):%d.%m.%Y}'
        except ValueError:
            pass
        raise ValueError('SKT "03/2028" ya da "15.03.2028" biçiminde olmalı')
    f = re.fullmatch(r'(\d+)(?:[.,](\d{1,2}))?', m)      # 45.9 ve 45: LibreOffice sondaki sıfırı atmıştır
    if not f:
        raise ValueError('fiyat "45.90" biçiminde olmalı (TL ve binlik ayırıcı yazılmaz)')
    return f'{int(f[1])}.{(f[2] or "").ljust(2, "0")}'


def form_oku(yol):
    """{(urun, tur): (kategori, değer)}; hatalar tek seferde listelenir."""
    _, kayitlar = o.csv_satirlari(yol, FORM_SUTUNLARI[:4])
    sonuc, hatalar = {}, []
    for k in kayitlar:
        yer = f'{k["urun_id"]} {k["deger_turu"]}'
        anahtar = (k['urun_id'], k['deger_turu'])
        if not re.fullmatch(r'U\d{2}', k['urun_id']) or k['kategori'] not in o.KATEGORILER or k['deger_turu'] not in o.TURLER:
            hatalar.append(f'{yer}: ürün kodu U01, kategori ilac/gida/raf, tür doz/skt/fiyat olmalı')
        elif anahtar in sonuc:
            hatalar.append(f'{yer}: iki kez yazılmış')
        elif not k['deger']:
            hatalar.append(f'{yer}: boş (üründe bu değer yoksa "yok" yazın)')
        else:
            try:
                sonuc[anahtar] = (k['kategori'], deger_bicimle(k['deger_turu'], k['deger']))
            except ValueError as e:
                hatalar.append(f'{yer}: {k["deger"]!r}: {e}')
    yazilan = {(k['urun_id'], k['deger_turu']) for k in kayitlar}
    hatalar += [f'{u} {t}: satırı yok (üründe bu değer yoksa "yok" yazın)'
                for u in sorted({u for u, _ in yazilan}) for t in o.TURLER if (u, t) not in yazilan]
    if hatalar:
        kalan = f'\n  … ve {len(hatalar) - 15} sorun daha' if len(hatalar) > 15 else ''
        raise o.DeneyHatasi(f'{o.goster(yol)} içinde {len(hatalar)} sorun:\n  - ' + '\n  - '.join(hatalar[:15]) + kalan)
    if not sonuc:
        raise o.DeneyHatasi(f'{o.goster(yol)}: değer satırı yok.')
    return sonuc


def karsilastir(f1, f2):
    """(uyuşan {anahtar: (kategori, değer)}, uyuşmayan [satır], uyuşan sayısı, toplam).

    Toplam: en az bir yazarın değer yazdığı satırlar; ikisinin de "yok" dediği satır oranı şişirmesin diye sayılmaz."""
    ayni, farkli, toplam = {}, [], 0
    for a in sorted(set(f1) | set(f2), key=lambda x: (x[0], o.TURLER.index(x[1]))):
        (k1, d1), (k2, d2) = (f.get(a, (None, YOK)) for f in (f1, f2))
        if d1 == d2 == YOK:
            continue
        toplam += 1
        if k1 and k2 and k1 != k2:
            raise o.DeneyHatasi(f'{a[0]}: iki formda kategori farklı ({k1} / {k2}); ürün listesini düzeltin.')
        if d1 == d2:
            ayni[a] = (k1, d1)
        else:
            farkli.append({'urun_id': a[0], 'kategori': k1 or k2, 'deger_turu': a[1], 'deger_1': d1, 'deger_2': d2})
    return ayni, farkli, len(ayni), toplam


def kararlari_uygula(yol, farkli):
    """uyusmazlik.csv'deki Ö3 kararları: ({anahtar: (kategori, değer)}, karar bekleyen satırlar). Kararlar korunur."""
    onceki = {}
    if yol.exists():
        for k in o.csv_satirlari(yol, KARAR_SUTUNLARI)[1]:
            onceki[(k['urun_id'], k['deger_turu'])] = k
    cozulen, bekleyen, satirlar, hatalar = {}, [], [], []
    for s in farkli:
        a = (s['urun_id'], s['deger_turu'])
        eski = onceki.get(a, {})
        if (eski.get('deger_1'), eski.get('deger_2')) != (s['deger_1'], s['deger_2']):
            eski = {}   # form değişmiş: eski karar bu değerler için verilmemişti
        s = {**s, **{x: eski.get(x, '') for x in ('karar', 'karar_veren', 'neden')}}
        satirlar.append(s)
        if not s['karar']:
            bekleyen.append(s)
        elif not s['karar_veren'] or not s['neden']:
            hatalar.append(f'{a[0]} {a[1]}: karar_veren ve neden de yazılmalı')
        else:
            try:
                cozulen[a] = (s['kategori'], deger_bicimle(a[1], s['karar']))
            except ValueError as e:
                hatalar.append(f'{a[0]} {a[1]}: {s["karar"]!r}: {e}')
    if satirlar:
        o.atomik_yaz(yol, o.csv_metni(KARAR_SUTUNLARI, satirlar))
    if hatalar:
        raise o.DeneyHatasi(f'{o.goster(yol)} içinde sorun:\n  - ' + '\n  - '.join(hatalar))
    return cozulen, bekleyen


def altin_satirlari(degerler):
    satirlar = []
    for (urun, tur), (kategori, deger) in sorted(degerler.items(), key=lambda x: (x[0][0], o.TURLER.index(x[0][1]))):
        if deger == YOK:
            continue
        satirlar.append({'urun_id': urun, 'kategori': kategori, 'deger_id': o.deger_kodu(urun, tur),
                         'deger_turu': tur, 'altin_deger': deger})
    return satirlar


def izlenen_yaz(yollar, metin, kilit):
    if not yollar.asil:
        raise o.DeneyHatasi('--izlenen yalnız asıl klasörle kullanılır; prova değerleri docs/ altına yazılmaz.')
    o.atomik_yaz(o.IZLENEN_ALTIN, metin)
    o.json_yaz(o.IZLENEN_ALTIN.with_name(o.IZLENEN_ALTIN.stem + '_kilit.json'), kilit)
    print(f'İzlenen kopya: {o.goster(o.IZLENEN_ALTIN)} (git\'e ekleyin)')


def tabloyu_yaz(yollar, sutunlar, kayitlar):
    """Okuma tablosunu yedekleyip yeniden yazar (# notları korunur). Yedeğin yolunu döndürür; kilit çağırandadır."""
    ham = yollar.okumalar.read_bytes()
    yedek = yollar.klasor / f'okumalar_yedek_{time.strftime("%Y%m%dT%H%M%S")}_{time.time_ns() // 10**6 % 1000:03d}.csv'
    if yedek.exists():
        raise o.DeneyHatasi(f'{o.goster(yedek)} zaten var; yineleyin.')
    notlar = [s for s in ham.decode('utf-8-sig').splitlines() if s.lstrip().startswith('#')]
    o.atomik_yaz(yedek, ham, 0o444)
    o.atomik_yaz(yollar.okumalar, ''.join(f'{s}\n' for s in notlar) + o.csv_metni(sutunlar, kayitlar))
    return yedek


def bayat_satirlari_cikar(yollar, satirlar, disi, eski_disi):
    """Altın değeri değişen ürünlerin okuma satırlarını tablodan çıkarır; kör kararlar eski değere göreyse onları da siler.

    Kilitten ÖNCE çağrılır: yarıda kalırsa satırlar eski listeyle yeniden yazılır, yanlış değer kalmaz."""
    if not yollar.okumalar.exists():
        return
    altin = {}
    for s in satirlar:
        altin.setdefault(s['urun_id'], []).append(s)
    with o.tablo_kilidi(yollar.okumalar):
        sutunlar, kayitlar = o.csv_satirlari(yollar.okumalar, [*o.ALTIN_SUTUNLARI, 'dogru_mu'])
        urunler = set(o.altin_uyusmazligi(kayitlar, altin, {u: set(t) for u, t in disi.items()}))
        urunler |= {u for u in {*disi, *eski_disi} if disi.get(u) != eski_disi.get(u)}
        sayi = {u: sum(1 for k in kayitlar if k['urun_id'] == u) for u in sorted(urunler)}
        if not any(sayi.values()):
            return
        kalan = [{**k, 'dogru_mu': ''} for k in kayitlar if k['urun_id'] not in urunler]
        yedek = tabloyu_yaz(yollar, sutunlar, kalan)
        kor = [p for p in (yollar.kor, yollar.kor_anahtar) if p.exists()]
        for p in kor:
            p.rename(p.with_name(f'{p.stem}_eski_{yedek.stem.removeprefix("okumalar_yedek_")}{p.suffix}'))
    print('Okuma tablosundan çıkarıldı: ' + ', '.join(f'{u}: {n} satır' for u, n in sayi.items() if n)
          + f'. Yedek: {o.goster(yedek)}\nŞimdi deney_a_calistir.py yeniden çalıştırılır; satırları ham yanıtlardan yazar.')
    if kor or any(k['dogru_mu'] for k in kayitlar):
        print('Kör kararlar eski değerlere göre verilmişti ve tablodan silindi (yedekte duruyor); okumadan sonra kor-kopya '
              'yeniden alınır.')


def komut_altin(a, yollar):
    formlar = [Path(p) if p else yollar.klasor / f'altin_form_O{i}.csv' for i, p in enumerate((a.form1, a.form2), 1)]
    if a.bos_form:
        satirlar, no = [], 0
        for kategori, adet, _ in URUN_DUZENI:
            for _ in range(adet):
                no += 1
                satirlar += [{'urun_id': f'U{no:02d}', 'kategori': kategori, 'deger_turu': t} for t in o.TURLER]
        for f in formlar:
            if f.exists():
                raise o.DeneyHatasi(f'{o.goster(f)} zaten var; üzerine yazılmadı.')
        for f in formlar:
            o.atomik_yaz(f, o.csv_metni(FORM_SUTUNLARI, satirlar))
            print(f'Boş form: {o.goster(f)}')
        print('Ö1 ve Ö2 kendi formunu, ötekini görmeden doldurur. Olmayan değere "yok" yazılır; değer çıkaran ürün '
              'eklemek için satır eklenebilir.')
        return 0
    if formlar[0].resolve() == formlar[1].resolve():
        raise o.DeneyHatasi('İki form aynı dosya.')
    ayni, farkli, uyusan, toplam = karsilastir(*(form_oku(f) for f in formlar))
    if not toplam:
        raise o.DeneyHatasi('İki formda da hiç değer yok.')
    print(f'Bağımsız yazımda uyuşma: {uyusan}/{toplam} (%{100 * uyusan / toplam:.1f})'.replace('.', ','))
    karar_yolu = yollar.klasor / 'uyusmazlik.csv'
    cozulen, bekleyen = kararlari_uygula(karar_yolu, farkli)
    if bekleyen:
        print(f'{len(bekleyen)} uyuşmazlık karar bekliyor:')
        o.sorun_yaz([f'{s["urun_id"]} {s["deger_turu"]}: {s["deger_1"]} / {s["deger_2"]}' for s in bekleyen])
        print(f'Ö3 ürüne bakıp {o.goster(karar_yolu)} içindeki karar, karar_veren ve neden sütunlarını doldursun; '
              'sonra aynı komutu yeniden çalıştırın. altin.csv yazılmadı.')
        return 3
    degerler = {a: d for a, d in {**ayni, **cozulen}.items() if d[1] != YOK}
    satirlar = altin_satirlari({(u, t): d for (u, t), d in degerler.items() if t in OLCULEN[d[0]]})
    kapsam_disi = {}
    for (u, t), (kategori, _) in sorted(degerler.items()):
        if t not in OLCULEN[kategori]:
            kapsam_disi.setdefault(u, []).append(t)
    metin = o.csv_metni(o.ALTIN_SUTUNLARI, satirlar)
    kilit = {'tarih': o.simdi(), 'sha256': o.ozet(metin.encode('utf-8')), 'deger_sayisi': len(satirlar),
             'urun_sayisi': len({s['urun_id'] for s in satirlar}), 'uyusan': uyusan, 'karsilastirilan': toplam,
             'form_sha256': [o.dosya_ozeti(f) for f in formlar],
             'uyusmazlik_sha256': o.dosya_ozeti(karar_yolu) if farkli else None, 'kapsam_disi': kapsam_disi, 'degisiklikler': []}
    if kapsam_disi:
        print('Üründe var ama plana göre ölçülmüyor: ' + ', '.join(f'{u} {t}' for u, ts in kapsam_disi.items() for t in ts))
    eski = o.json_oku(yollar.altin_kilit)
    if eski:
        if (eski['sha256'], eski.get('kapsam_disi') or {}) == (kilit['sha256'], kapsam_disi) and o.kilit_sorunu(yollar) is None:
            print(f'altin.csv zaten kilitli ({eski["tarih"]}) ve içerik aynı.')
            if a.yeniden_kilitle:        # tablo eski listeden kalmış olabilir (ör. yedekten dönülmüş)
                bayat_satirlari_cikar(yollar, satirlar, kapsam_disi, kapsam_disi)
            if a.izlenen:
                izlenen_yaz(yollar, metin, eski)
            return 0
        if not (a.yeniden_kilitle or '').strip():
            raise o.DeneyHatasi(f'altin.csv {eski["tarih"]} tarihinde kilitlenmiş ve yeni içerik farklı. Değişiklik '
                                'gerçekten gerekiyorsa nedenini yazın: --yeniden-kilitle "neden"')
        bayat_satirlari_cikar(yollar, satirlar, kapsam_disi, eski.get('kapsam_disi') or {})
        damga = re.sub(r'[^0-9T]', '', eski['tarih'][:19])
        yollar.altin.replace(yollar.altin.with_name(f'altin_eski_{damga}.csv'))
        kilit['degisiklikler'] = [*eski.get('degisiklikler', []), {
            'tarih': kilit['tarih'], 'neden': a.yeniden_kilitle.strip(), 'eski_sha256': eski['sha256']}]
    elif yollar.altin.exists():
        raise o.DeneyHatasi(f'{o.goster(yollar.altin)} var ama kilidi yok; elle yazılmış olabilir. Dosyayı başka ada '
                            'taşıyıp yeniden çalıştırın.')
    o.atomik_yaz(yollar.altin, metin, 0o444)
    o.json_yaz(yollar.altin_kilit, kilit)
    print(f'Kilitlendi: {o.goster(yollar.altin)} · {kilit["urun_sayisi"]} ürün, {len(satirlar)} değer · '
          f'{kilit["tarih"]}\nsha256 {kilit["sha256"]}')
    if a.izlenen:
        izlenen_yaz(yollar, metin, kilit)
    return 0


# ------------------------------------------------------------------ kura

def kura_cek(urunler, tohum, isiklar=o.ISIKLAR, acilar=o.ACILAR):
    """Çekim sırası: ışık blokları, blokta ürünler, üründe açılar karışık. Aynı tohum aynı sırayı verir."""
    rng = random.Random(tohum)
    isiklar, satirlar = list(isiklar), []
    rng.shuffle(isiklar)
    for blok, isik in enumerate(isiklar, 1):
        sira = sorted(urunler)
        rng.shuffle(sira)
        for urun in sira:
            aci_sirasi = list(acilar)
            rng.shuffle(aci_sirasi)
            for aci in aci_sirasi:
                fid = f'F{len(satirlar) + 1:03d}'
                satirlar.append({'foto_id': fid, 'dosya': f'foto/{fid}.jpg', 'urun_id': urun, 'isik_hedef_lx': isik,
                                 'aci_derece': aci, 'mesafe_cm': o.MESAFE_CM, 'blok': blok})
    return satirlar


def liste_html(satirlar, tohum):
    """Yazdırılabilir çekim listesi; her ışık bloğu yeni sayfadan başlar."""
    parca = ['<!doctype html><html lang="tr"><meta charset="utf-8"><title>Deney A çekim listesi</title><style>'
             'body{font:11pt sans-serif;margin:1cm}table{border-collapse:collapse;width:100%}'
             'td,th{border:1px solid #444;padding:3px 6px;text-align:left}thead{display:table-header-group}'
             'tr{break-inside:avoid}section+section{break-before:page}.k{text-align:center;font-size:14pt}</style>',
             f'<h1>Deney A çekim listesi (kura tohumu {tohum})</h1><p>Sıra değiştirilmez. Uzaklık {o.MESAFE_CM} cm, flaş '
             'kapalı, tek ışık lamba. Lüks her çekimden hemen önce etiket yüzeyinde ölçülür.</p>']
    for blok in sorted({s['blok'] for s in satirlar}):
        b = [s for s in satirlar if s['blok'] == blok]
        h = float(b[0]['isik_hedef_lx'])
        parca.append(f'<section><h2>Blok {blok}: {h:g} lx (kabul {h * (1 - o.ISIK_PAYI):g}–{h * (1 + o.ISIK_PAYI):g})'
                     '</h2><table><thead><tr><th>Foto</th><th>Ürün</th><th>Açı</th><th>Ölçülen lx</th><th>Saat</th>'
                     '<th>Not (parlama, yeniden çekim)</th></tr></thead><tbody>')
        parca += [f'<tr><td>{html.escape(s["foto_id"])}</td><td class="k">{html.escape(s["urun_id"])}</td>'
                  f'<td class="k">{html.escape(s["aci_derece"])}°</td><td></td><td></td><td></td></tr>' for s in b]
        parca.append('</tbody></table></section>')
    return '\n'.join(parca) + '\n</html>\n'


def komut_kura(a, yollar):
    if a.urunler:
        urunler, kaynak = [u.strip() for u in a.urunler.split(',') if u.strip()], 'komut satırı'
    elif yollar.altin.exists():
        urunler, kaynak = sorted(o.altin_oku(yollar.altin)), o.goster(yollar.altin)
    else:
        raise o.DeneyHatasi('Önce ürün listesi kilitlenmeli: deney_a_hazirla.py altin (ya da --urunler U01,U02 …)')
    isiklar, acilar = ([x.strip() for x in m.split(',') if x.strip()] for m in (a.isik, a.aci))
    if (any(not re.fullmatch(r'U\d{2}', u) for u in urunler) or not set(isiklar) <= set(o.ISIKLAR)
            or not set(acilar) <= set(o.ACILAR)
            or any(not x or len(set(x)) != len(x) for x in (urunler, isiklar, acilar))):
        raise o.DeneyHatasi(f'Ürün kodları U01 biçiminde ve tek; ışık {", ".join(o.ISIKLAR)}; açı {", ".join(o.ACILAR)} '
                            'içinden, yinelenmeden seçilir.')
    if yollar.fotolar.exists():
        _, var = o.csv_satirlari(yollar.fotolar, o.FOTO_SUTUNLARI)
        if any(f['isik_lx'] for f in var) or (yollar.foto.is_dir() and any(yollar.foto.glob('F*.jpg'))):
            raise o.DeneyHatasi(f'Çekim başlamış ({o.goster(yollar.fotolar)} dolu); kura yeniden çekilmez.')
        if not a.yeniden:
            raise o.DeneyHatasi(f'{o.goster(yollar.fotolar)} zaten var (henüz boş). Kurayı bilerek yenilemek için '
                                '--yeniden ekleyin ve nedenini günlüğe yazın.')
    satirlar = kura_cek(urunler, a.tohum, isiklar, acilar)
    if len(satirlar) > 999:
        raise o.DeneyHatasi('999 fotoğraftan fazlası desteklenmez.')
    o.json_yaz(yollar.kura, {'tarih': o.simdi(), 'tohum': a.tohum, 'urunler': sorted(urunler), 'isiklar': isiklar,
                             'acilar': acilar, 'blok_sirasi': list(dict.fromkeys(s['isik_hedef_lx'] for s in satirlar)),
                             'foto_idler': [s['foto_id'] for s in satirlar]})
    o.atomik_yaz(yollar.fotolar, o.csv_metni(o.FOTO_SUTUNLARI + o.FOTO_EK_SUTUNLARI, satirlar))
    liste = yollar.klasor / 'cekim_listesi.html'
    o.atomik_yaz(liste, liste_html(satirlar, a.tohum))
    print(f'{len(urunler)} ürün ({kaynak}) × {len(isiklar)} ışık × {len(acilar)} açı = {len(satirlar)} fotoğraf · '
          f'tohum {a.tohum}\nBlok sırası: {" → ".join(dict.fromkeys(s["isik_hedef_lx"] for s in satirlar))} lx\n'
          f'Çekim listesi (tarayıcıda açıp yazdırın): {o.goster(liste)}\nDoldurulacak tablo: {o.goster(yollar.fotolar)}')
    if len(satirlar) != 270:
        print('Not: protokolün tam düzeni 270 fotoğraftır (30 ürün × 3 ışık × 3 açı).')
    return 0


# ------------------------------------------------------------------ denetim

def komut_denetle(_a, yollar):
    _, fotolar = o.csv_satirlari(yollar.fotolar, o.FOTO_SUTUNLARI)
    altin = o.altin_oku(yollar.altin) if yollar.altin.exists() else None
    sorunlar, ozetler = o.foto_denetle(yollar, fotolar, altin)
    if altin is None:
        sorunlar.append(f'{o.goster(yollar.altin)} yok')
    else:
        kilit = o.kilit_sorunu(yollar)
        if kilit:
            sorunlar.append('altin.csv kilitli değil' if kilit == 'kilit yok' else kilit)
    print(f'{len(fotolar)} satır, {len(ozetler)} fotoğraf bulundu.')
    if sorunlar:
        print(f'{len(sorunlar)} SORUN:')
        o.sorun_yaz(sorunlar, 40)
        return 1
    print('Denetim temiz: okuma başlayabilir.')
    return 0


# ------------------------------------------------------------------ kör değerlendirme

def _sorusu(k):
    return k['deger_turu'], k['altin_deger'], k['okunan_deger']


def okuma_tablosu(yollar, istenen='1,2,3'):
    """(sütunlar, satırlar); okuma bitmemişse ya da karar verilmişse DeneyHatasi."""
    sutunlar, kayitlar = o.csv_satirlari(yollar.okumalar, ['foto_id', *o.ALTIN_SUTUNLARI, 'yol', 'okunan_deger', 'dogru_mu', 'kim'])
    altin = o.altin_oku(yollar.altin)
    fotolar = o.csv_satirlari(yollar.fotolar, o.FOTO_SUTUNLARI)[1]
    sorunlar = o.tablo_sorunlari(kayitlar, fotolar, altin, o.kapsam_disi(yollar))
    if sorunlar:
        raise o.DeneyHatasi(f'{o.goster(yollar.okumalar)} eski kalmış:\n  - ' + '\n  - '.join(sorunlar))
    fazla = {k['yol'] for k in kayitlar} - set(istenen.split(','))
    if fazla:
        raise o.DeneyHatasi('Tabloda Yol 2–3 satırları da var; komutu --yollar olmadan yineleyin.')
    cekilmemis = o.cekilmemis(yollar, fotolar)
    if cekilmemis:
        print(f'{len(cekilmemis)} fotoğraf çekilmemiş; değerlendirmeye girmiyor. Bu sayı rapora yazılır.')
    beklenen = {(f['foto_id'], v['deger_id'], y) for f in fotolar if f['foto_id'] not in cekilmemis
                for v in altin.get(f['urun_id'], []) for y in istenen.split(',')}
    eksik = beklenen - {(k['foto_id'], k['deger_id'], k['yol']) for k in kayitlar}
    if eksik:
        raise o.DeneyHatasi(f'Okuma bitmemiş: {len(eksik)} satır eksik ({", ".join(" ".join(a) for a in sorted(eksik)[:3])} …). '
                            'Önce deney_a_calistir.py bitmeli.'
                            + (' Model hiç çalışmadıysa ve yalnız Yol 1 değerlendirilecekse bu komuta da --yollar 1 ekleyin.'
                               if {y for _, _, y in eksik} == {'2', '3'} else ''))
    dolu = sum(1 for k in kayitlar if k['dogru_mu'])
    if dolu:
        raise o.DeneyHatasi(f'{o.goster(yollar.okumalar)}: dogru_mu {dolu} satırda zaten dolu; üzerine yazılmadı. Kararlar '
                            'baştan verilecekse (ör. model sonradan çalıştı): tablonun kopyasını alın, başlık dışındaki '
                            'satırları silin, deney_a_calistir.py ile yeniden yazdırın.')
    return sutunlar, kayitlar


def komut_kor_kopya(a, yollar):
    for p in (yollar.kor, yollar.kor_anahtar):
        if p.exists():
            raise o.DeneyHatasi(f'{o.goster(p)} zaten var; üzerine yazılmadı. Baştan başlanacaksa dosyayı başka ada taşıyın.')
    _, kayitlar = okuma_tablosu(yollar, a.yollar)
    # Aynı (tür, altın, okunan) üçlüsü bir kez sorulur: karar yalnız bunlara bağlıdır ve Yol 2–3'ün eş satırları görünmez.
    sorular = sorted({_sorusu(k) for k in kayitlar if k['okunan_deger']})
    if not sorular:
        raise o.DeneyHatasi('Okunan değer yok; değerlendirilecek satır çıkmadı.')
    random.Random(a.tohum).shuffle(sorular)
    # Köşeli ayraç, tablo programının 03/2028'i tarihe, 45.90'ı 45.9'a çevirmesini önler.
    satirlar = [{'satir_id': f'K{i:03d}', 'deger_turu': t, 'altin_deger': f'[{b}]', 'okunan_deger': f'[{c}]'}
                for i, (t, b, c) in enumerate(sorular, 1)]
    o.json_yaz(yollar.kor_anahtar, {'tarih': o.simdi(), 'tohum': a.tohum,
                                    'satirlar': {s['satir_id']: list(q) for s, q in zip(satirlar, sorular)}})
    o.atomik_yaz(yollar.kor, o.csv_metni(KOR_SUTUNLARI, satirlar))
    n = sum(1 for k in kayitlar if k['okunan_deger'])
    print(f'Kör kopya: {o.goster(yollar.kor)} · {len(satirlar)} soru ({n} dolu satır; aynı değerler bir kez sorulur, '
          f'{len(kayitlar) - n} okunmayan satır sorulmaz)\nDeğerlendirici yalnız bu dosyayı açar ve dogru_mu sütununa 1 (aynı '
          'değer) ya da 0 yazar. Köşeli ayraçlara dokunulmaz.')
    return 0


def kor_oku(yollar):
    """{(tür, altın, okunan): '0'|'1'}; kopya anahtarla birebir uymuyorsa sorunların hepsini söyleyen DeneyHatasi."""
    anahtar = o.json_oku(yollar.kor_anahtar)
    if not anahtar:
        raise o.DeneyHatasi(f'{o.goster(yollar.kor_anahtar)} yok; önce kor-kopya çalıştırılır.')
    sorular, kararlar, sorunlar = {k: tuple(v) for k, v in anahtar['satirlar'].items()}, {}, []
    for k in o.csv_satirlari(yollar.kor, KOR_SUTUNLARI)[1]:
        sid = k['satir_id']
        k = {**k, **{s: k[s][1:-1] for s in ('altin_deger', 'okunan_deger') if k[s][:1] == '[' and k[s][-1:] == ']'}}
        if sid not in sorular:
            sorunlar.append(f'{sid or "?"}: fazla satır')
        elif sorular[sid] in kararlar:
            sorunlar.append(f'{sid}: iki kez var')
        elif _sorusu(k) != sorular[sid]:
            sorunlar.append(f'{sid}: metni değişmiş ({" / ".join(sorular[sid])} idi, {" / ".join(_sorusu(k))} olmuş)')
        elif k['dogru_mu'] not in ('0', '1'):
            sorunlar.append(f'{sid}: ' + (f'dogru_mu {k["dogru_mu"]!r}; 0 ya da 1 olmalı' if k['dogru_mu'] else 'karar boş'))
        kararlar.setdefault(sorular.get(sid), k['dogru_mu'])
    sorunlar += [f'{sid}: eksik satır' for sid, s in sorular.items() if s not in kararlar]
    if sorunlar:
        print(f'{o.goster(yollar.kor)}: {len(sorunlar)} sorun')
        o.sorun_yaz(sorunlar)
        raise o.DeneyHatasi('Kör kopya bu hâliyle birleştirilmez; asıl tabloya dokunulmadı.')
    return kararlar


def komut_kor_birlestir(a, yollar):
    kim = unicodedata.normalize('NFC', a.kim.strip())
    if not o.KIM_RE.fullmatch(kim):
        raise o.DeneyHatasi('--kim rol kodu olmalı: Ö1, Ö2, Ö3 ya da D (isim yazılmaz)')
    with o.tablo_kilidi(yollar.okumalar):
        sutunlar, kayitlar = okuma_tablosu(yollar, a.yollar)
        if kim in {k['kim'] for k in kayitlar}:
            raise o.DeneyHatasi(f'{kim} okumayı çalıştıran kişi; kararı başka bir ekip üyesi vermeli.')
        kararlar = kor_oku(yollar)
        sorular = {_sorusu(k) for k in kayitlar if k['okunan_deger']}
        if sorular != set(kararlar):
            raise o.DeneyHatasi(f'{o.goster(yollar.okumalar)} kör kopya alındıktan sonra değişmiş '
                                f'({len(sorular ^ set(kararlar))} değer farklı). Asıl tabloya dokunulmadı.')
        yeni = [{**k, 'dogru_mu': kararlar.get(_sorusu(k), '')} for k in kayitlar]
        yedek = tabloyu_yaz(yollar, sutunlar, yeni)
        anahtar = o.json_oku(yollar.kor_anahtar)
        o.json_yaz(yollar.kor_anahtar, {**anahtar, 'birlestirme': {
            'tarih': o.simdi(), 'kim': kim, 'kopya_sha256': o.dosya_ozeti(yollar.kor), 'yedek': yedek.name}})
    n = sum(1 for k in yeni if k['dogru_mu'])
    print(f'{len(kararlar)} karar {n} satıra yazıldı ({kim}). Okunmayan {len(yeni) - n} satır boş kalır; söylenmemiş sayılır.\n'
          f'Yedek: {o.goster(yedek)}')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], epilog=__doc__.split('\n', 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(dest='komut', required=True)
    p = alt.add_parser('altin', help='iki formu karşılaştır, altin.csv üret ve kilitle')
    p.add_argument('--bos-form', action='store_true', help='iki boş form yaz')
    p.add_argument('--form1', help='varsayılan <klasör>/altin_form_O1.csv')
    p.add_argument('--form2', help='varsayılan <klasör>/altin_form_O2.csv')
    p.add_argument('--izlenen', action='store_true', help='docs/tubitak-2204a/veri/ altına git kopyası da koy')
    p.add_argument('--yeniden-kilitle', metavar='NEDEN', help='kilitli listeyi nedenini yazarak değiştir')
    p.set_defaults(is_=komut_altin)
    p = alt.add_parser('kura', help='çekim sırasını çek')
    p.add_argument('--tohum', type=int, required=True, help='kura tohumu (rapora yazılır)')
    p.add_argument('--urunler', help='virgüllü ürün kodları (varsayılan: altin.csv içindekiler)')
    p.add_argument('--isik', default=','.join(o.ISIKLAR), help='ışık düzeyleri (lx); kısaltılmış düzen için azaltın')
    p.add_argument('--aci', default=','.join(o.ACILAR), help='açılar (derece); kısaltılmış düzen için azaltın')
    p.add_argument('--yeniden', action='store_true', help='henüz doldurulmamış kurayı yenile')
    p.set_defaults(is_=komut_kura)
    p = alt.add_parser('denetle', help='okumadan önce fotoğrafları ve tabloyu denetle')
    p.set_defaults(is_=komut_denetle)
    p = alt.add_parser('kor-kopya', help='yolu gizlenmiş, karıştırılmış değerlendirme dosyası yaz')
    p.add_argument('--tohum', type=int, default=2027, help='karıştırma tohumu')
    p.set_defaults(is_=komut_kor_kopya)
    p = alt.add_parser('kor-birlestir', help='doldurulmuş kör kopyanın kararlarını asıl tabloya işle')
    p.add_argument('--kim', required=True, help='kararı veren kişinin rol kodu (okumayı çalıştıran olamaz)')
    p.set_defaults(is_=komut_kor_birlestir)
    for adi in ('kor-kopya', 'kor-birlestir'):
        alt.choices[adi].add_argument('--yollar', default='1,2,3', choices=['1', '1,2,3'],
                                      help='1: model çalışmadı, yalnız Yol 1 değerlendirilecek')
    for p in alt.choices.values():
        p.add_argument('--klasor', help='çalışma klasörü (varsayılan release/deney-a)')
    a = ap.parse_args(argv)
    try:
        return a.is_(a, o.Yollar(a.klasor))
    except o.DeneyHatasi as e:
        print(f'HATA: {e}')
        return 1
    except OSError as e:
        print(o.disk_hatasi(e))
        return 1


if __name__ == '__main__':
    sys.exit(main())
