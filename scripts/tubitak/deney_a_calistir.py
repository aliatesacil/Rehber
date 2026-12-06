#!/usr/bin/env python3
"""Deney A: fotoğraf klasörünü okuma sunucusunun üç yolundan geçirip CSV satırlarını yazar.

Elle yapıldığında ≈1.890 satırlık JSON → CSV aktarımı 6–8 saat sürer. Bu betik bunu otomatik yapar.
Protokol: docs/tubitak-2204a/DENEY_PROTOKOLLERI.md (A.6.3–A.6.4). CSV sütunları:
docs/tubitak-2204a/veri/README.md.

Girdi dosyaları (ekip doldurur, okumadan ÖNCE kilitlenir):
  fotolar.csv  foto_id,dosya,urun_id,isik_hedef_lx,isik_lx,aci_derece,mesafe_cm
  altin.csv    urun_id,kategori,deger_id,deger_turu,altin_deger     (deger_turu: doz | skt | fiyat)

Her fotoğraf için:
  Yol 1 (yalnız OCR):  /v1/ask, bulut izni yok, değer türü başına bir soru.
                        okunan_deger = highlights[tür]; seslendirildi_mi = değer `answer` metninde geçiyor mu.
  Yol 2 ve 3:          tek /v1/describe, bulut izni var (aynı model yanıtı).
                        Yol 2: okunan_deger = critical_values[tür].value; değer varsa seslendirildi_mi = 1.
                        Yol 3: aynı değer; seslendirildi_mi = değer `speech` metninde geçiyor mu.
`source` = 'ocr-fallback' gelirse istek bir kez yinelenir; yine gelirse sunucu_durumu'na yazılır.

"Söylendi" kararı hesaplamalı deneyle aynı kodla verilir (services/ocr/scene.py `_mentioned` + rakam dizisi).
`dogru_mu` BOŞ bırakılır: protokole göre bu kararı yol sütunu gizlenmiş kopyada başka bir ekip üyesi verir.
Ham JSON ve başlıklar release/deney-a/yanitlar/ altına yazılır (git dışı; yedekleyin).

Kullanım:
  export REHBER_TOKEN=…           # sunucu belirteci; dosyaya yazmayın
  .tools/placement-python/bin/python scripts/tubitak/deney_a_calistir.py \\
      --fotolar release/deney-a/fotolar.csv --altin release/deney-a/altin.csv \\
      --sunucu https://192.168.1.20 --kim Ö1 [--ca yerel-ca.crt] [--kuru]
`--kuru`: istek göndermeden dosyaları ve eşleşmeleri denetler, plan yazdırır.
"""
import argparse
import csv
import datetime
import json
import os
import random
import re
import secrets
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV_OUT = ROOT / 'docs/tubitak-2204a/veri/deney_a_okumalar.csv'
RAW_DIR = ROOT / 'release/deney-a/yanitlar'  # --yanitlar ile değiştirilebilir
KIND = {'doz': 'dosage', 'skt': 'expiry', 'fiyat': 'price'}
QUESTION = {'doz': 'Doz ne?', 'skt': 'Son kullanma tarihi ne?', 'fiyat': 'Fiyatı ne?'}
DESCRIBE_Q = 'Bu ürünün dozu, son kullanma tarihi ve fiyatı ne?'
HEDGES = ('doğrulayamadım', 'emin değilim', 'farklı çıktı', 'gibi görünüyor', 'olabilir')

try:  # hesaplamalı deneyle aynı "söylendi" kuralı
    sys.path.insert(0, str(ROOT / 'services/ocr'))
    import scene  # noqa: E402
    from app import parse_expiry_date  # noqa: E402
except Exception:  # Pillow yoksa yalnız rakam dizisi kuralı
    scene = None
    parse_expiry_date = None


def spoken(kind, value, text):
    if not value or not text:
        return False
    if scene is not None:
        try:
            if scene._mentioned(kind, value, text, parse_expiry_date):
                return True
        except Exception:
            pass
    # Yedek kural (Pillow yoksa): değerin rakam grupları konuşmada aynı sırayla, art arda geçiyor mu?
    want = re.findall(r'\d+', value)
    have = re.findall(r'\d+', text)
    if not want or sum(len(w) for w in want) < 2:
        return False
    return any(have[i:i + len(want)] == want for i in range(len(have) - len(want) + 1))


def hedged(text):
    t = (text or '').lower()
    return any(h in t for h in HEDGES)


def read_csv(path, required):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        sample = fh.read(2048)
        fh.seek(0)
        delim = ';' if sample.count(';') > sample.count(',') else ','
        rows = [r for r in csv.DictReader(fh, delimiter=delim) if r and not (r.get(required[0]) or '').startswith('#')]
    missing = [c for c in required if rows and c not in rows[0]]
    if missing:
        sys.exit(f'{path}: eksik sütun(lar): {", ".join(missing)}')
    return rows


def git_version():
    try:
        rev = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--short', 'HEAD'], capture_output=True,
                             text=True, check=True).stdout.strip()
        dirty = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', '--', 'services/ocr'],
                               capture_output=True, text=True).stdout.strip()
        return rev + ('+değişik' if dirty else '')
    except Exception:
        return ''


def post(url, jpeg, token, headers, ctx, timeout=90):
    req = urllib.request.Request(url, data=jpeg, method='POST')
    req.add_header('Content-Type', 'image/jpeg')
    req.add_header('Authorization', f'Bearer {token}')
    req.add_header('X-Request-Id', secrets.token_hex(16))
    for k, v in headers.items():
        req.add_header(k, v)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            body = resp.read()
            code, hdrs = resp.status, dict(resp.headers)
    except urllib.error.HTTPError as e:
        body, code, hdrs = e.read(), e.code, dict(e.headers or {})
    except urllib.error.URLError as e:
        return None, f'ağ hatası: {e.reason}', {}, time.perf_counter() - t0
    secs = time.perf_counter() - t0
    try:
        data = json.loads(body.decode('utf-8'))
    except Exception:
        data = None
    return data, code, hdrs, secs


def save_raw(name, data, code, hdrs, raw_dir=None):
    raw_dir = Path(raw_dir or RAW_DIR)
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / f'{name}.json').write_text(json.dumps({'http': code, 'headers': hdrs, 'body': data},
                                                     ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split('\n', 1)[1])
    ap.add_argument('--fotolar', required=True)
    ap.add_argument('--altin', required=True)
    ap.add_argument('--sunucu', default='https://127.0.0.1')
    ap.add_argument('--cikti', default=str(CSV_OUT))
    ap.add_argument('--yanitlar', default=str(RAW_DIR), help='ham JSON yanıtlarının klasörü (git dışı)')
    ap.add_argument('--yollar', default='1,2,3')
    ap.add_argument('--tohum', type=int, default=2027, help='gönderim sırasını karıştırma tohumu')
    ap.add_argument('--kim', default='')
    ap.add_argument('--ca', help='yerel sunucunun CA sertifikası (ör. Caddy iç CA kökü); TLS doğrulaması kapatılmaz')
    ap.add_argument('--kuru', action='store_true', help='istek göndermeden denetle ve planı yazdır')
    args = ap.parse_args()

    fotolar = read_csv(args.fotolar, ['foto_id', 'dosya', 'urun_id', 'isik_hedef_lx', 'isik_lx', 'aci_derece', 'mesafe_cm'])
    altin = read_csv(args.altin, ['urun_id', 'kategori', 'deger_id', 'deger_turu', 'altin_deger'])
    by_product = {}
    for a in altin:
        if a['deger_turu'] not in KIND:
            sys.exit(f'altin.csv: bilinmeyen deger_turu "{a["deger_turu"]}" (doz | skt | fiyat)')
        by_product.setdefault(a['urun_id'], []).append(a)
    base = Path(args.fotolar).resolve().parent
    problems = []
    for f in fotolar:
        p = (base / f['dosya']) if not Path(f['dosya']).is_absolute() else Path(f['dosya'])
        f['_path'] = p
        if not p.exists():
            problems.append(f'dosya yok: {p}')
        if f['urun_id'] not in by_product:
            problems.append(f'{f["foto_id"]}: ürünün altın değeri yok ({f["urun_id"]})')
    yollar = {int(y) for y in args.yollar.split(',') if y.strip()}
    n_vals = sum(len(by_product.get(f['urun_id'], [])) for f in fotolar)
    n_req = sum(len(by_product.get(f['urun_id'], [])) for f in fotolar) * (1 in yollar) + len(fotolar) * bool(yollar & {2, 3})
    print(f'{len(fotolar)} fotoğraf, {len(by_product)} ürün, {n_vals} değer-fotoğraf gözlemi, '
          f'{n_vals * len(yollar)} CSV satırı, {n_req} istek planlandı.')
    if problems:
        print('SORUNLAR:\n  ' + '\n  '.join(problems[:30]))
        return 1
    if args.kuru:
        print('Kuru çalıştırma: dosyalar ve eşleşmeler tamam; istek gönderilmedi.')
        return 0
    token = os.environ.get('REHBER_TOKEN', '')
    if len(token) < 32:
        sys.exit('REHBER_TOKEN ortam değişkeni ayarlı değil (en az 32 karakter).')
    ctx = ssl.create_default_context(cafile=args.ca) if args.ca else ssl.create_default_context()
    version = git_version()
    today = datetime.date.today().isoformat()
    out = Path(args.cikti)
    header = out.read_text(encoding='utf-8').splitlines()[0].split(',') if out.exists() else None
    if not header:
        sys.exit(f'{out}: başlık satırı bulunamadı (şablonu kullanın).')

    order = list(fotolar)
    random.Random(args.tohum).shuffle(order)
    rows = []
    srv = args.sunucu.rstrip('/')
    for i, f in enumerate(order, 1):
        jpeg = f['_path'].read_bytes()
        common = {k: f[k] for k in ('foto_id', 'urun_id', 'isik_hedef_lx', 'isik_lx', 'aci_derece', 'mesafe_cm')}
        vals = by_product[f['urun_id']]
        if 1 in yollar:
            for v in vals:
                q = urllib.parse.quote(QUESTION[v['deger_turu']])
                data, code, hdrs, secs = post(f'{srv}/v1/ask?question={q}', jpeg, token, {}, ctx)
                save_raw(f'{f["foto_id"]}_y1_{v["deger_turu"]}', data, code, hdrs, args.yanitlar)
                data = data or {}
                hi = data.get('highlights') or {}
                value = hi.get(KIND[v['deger_turu']]) or ''
                answer = data.get('answer') or ''
                intent = hdrs.get('X-Detected-Intent', '')
                note = '' if not intent or intent == KIND[v['deger_turu']] else f'niyet={intent}'
                rows.append({**common, 'kategori': v['kategori'], 'deger_id': v['deger_id'], 'deger_turu': v['deger_turu'],
                             'altin_deger': v['altin_deger'], 'yol': '1', 'okunan_deger': value,
                             'seslendirildi_mi': int(spoken(KIND[v['deger_turu']], value, answer)),
                             'cekinceli': int(bool(value) and spoken(KIND[v['deger_turu']], value, answer) and hedged(answer)),
                             'dogru_mu': '', 'dogrulama_durumu': '',
                             'tekrar_cek': int(data.get('ok') is False or 'tekrar' in answer.lower()),
                             'kadraj_ipucu': hdrs.get('X-Aim') or data.get('aim') or '', 'sure_s': f'{secs:.2f}',
                             'sunucu_durumu': '' if code == 200 else str(code), 'model_kimligi': '',
                             'yazilim_surumu': version, 'tarih': today, 'kim': args.kim, 'not': note})
        if yollar & {2, 3}:
            q = urllib.parse.quote(DESCRIBE_Q)
            for attempt in (1, 2):
                data, code, hdrs, secs = post(f'{srv}/v1/describe?question={q}&cloud=1', jpeg, token,
                                              {'X-Cloud-Consent': '1'}, ctx)
                save_raw(f'{f["foto_id"]}_y23' + ('' if attempt == 1 else '_tekrar'), data, code, hdrs, args.yanitlar)
                if not data or data.get('source') != 'ocr-fallback':
                    break
            data = data or {}
            fallback = data.get('source') == 'ocr-fallback'
            speech = data.get('speech') or ''
            retake = (data.get('retake_advice') or 'none') != 'none'
            cv = {}
            for c in data.get('critical_values') or []:
                cv.setdefault(c.get('kind'), c)
            for v in vals:
                c = cv.get(KIND[v['deger_turu']]) or {}
                value = '' if fallback else (c.get('value') or '')
                status = (c.get('status') or 'yok') if not fallback else ''
                base_row = {**common, 'kategori': v['kategori'], 'deger_id': v['deger_id'],
                            'deger_turu': v['deger_turu'], 'altin_deger': v['altin_deger'], 'okunan_deger': value,
                            'dogru_mu': '', 'tekrar_cek': int(retake), 'kadraj_ipucu': '', 'sure_s': f'{secs:.2f}',
                            'sunucu_durumu': (data.get('vlm_status') or '') if code == 200 else str(code),
                            'model_kimligi': data.get('vlm_model') or '', 'yazilim_surumu': version, 'tarih': today,
                            'kim': args.kim, 'not': 'bulut çağrılamadı (ocr-fallback)' if fallback else ''}
                if 2 in yollar:
                    rows.append({**base_row, 'yol': '2', 'seslendirildi_mi': int(bool(value)), 'cekinceli': 0,
                                 'dogrulama_durumu': ''})
                if 3 in yollar:
                    said = spoken(KIND[v['deger_turu']], value, speech)
                    rows.append({**base_row, 'yol': '3', 'seslendirildi_mi': int(said),
                                 'cekinceli': int(said and hedged(speech)), 'dogrulama_durumu': status})
        print(f'[{i}/{len(order)}] {f["foto_id"]} tamam')
    with out.open('a', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction='ignore')
        for r in rows:
            w.writerow({k: r.get(k, '') for k in header})
    print(f'{len(rows)} satır eklendi: {out}\nHam yanıtlar: {args.yanitlar}\n'
          'Sonraki adım: dogru_mu sütununu, yol sütunu gizlenmiş bir kopyada başka bir ekip üyesi doldursun; '
          'ardından: python3 scripts/tubitak/deney_analiz.py a')
    return 0


if __name__ == '__main__':
    sys.exit(main())
