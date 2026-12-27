#!/usr/bin/env python3
"""Deney B: PoC seri günlüğündeki `ttfa:` ve `pwr:` satırlarını CSV'ye çevirir (REHBER_POC_LOG 1).

`ttfa:` (her okuma bir satır, firmware/esp32/RehberPoc/README.md "Deney B satırı"):
- yalnız gerçek READ basışları (`key=1`), başarılı okumalar (`res=0`) ve `tgt=read` sayılır;
- `ack` → `gecikme_ilk_geri_bildirim` (s), `voice` (cevabın ilk hecesi hoparlörde) → `gecikme_cevap` (s);
- satırlar `veri/deney_b_tezgah.csv` sütunlarındadır, `alet=seri_gunluk_ttfa`. Protokoldeki ölçüm video +
  Audacity'dir (B.4.6); bu satırlar onun yerine geçmez, yanında çapraz denetimdir: ikisi ayrı `alet` ile yazılır.
  `press` tuşun sıçrama önlemesinden sonradır (parmak değdikten ≈20–35 ms geç); not sütununda yazar.

`pwr:` (saniyede bir): `--egri` ile pil/sıcaklık eğrisi CSV'si (saniye, dinlenik mV, yüzde, hayatta kalma,
MAX30102 °C, MPU °C). Cihaz takılı sayılmamışsa (`wear off`) uyarır. Pil süresi bundan otomatik yazılmaz: protokolde bitiş "okuma yapamaz hâle geldiği an"dır,
deneyci karar verir; betik yalnız özetini söyler.

Çıktı varsayılanı `release/deney-b/` (git dışı); deneyci gözden geçirip `veri/deney_b_tezgah.csv`'ye taşır.
Örnek:
  python3 scripts/tubitak/deney_b_gunluk.py seri.log --kosul K1_300lx --kim Ö1 --tarih 2026-12-20
"""
import argparse
import csv
import datetime
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SABLON = ROOT / 'docs/tubitak-2204a/veri/deney_b_tezgah.csv'
TTFA_RE = re.compile(r'ttfa:\s+(.*)$')
# Exactly RehberPoc.ino's printf: "pwr: rest %u mV %d%%%s | cpu %u | wear %s ir %lu | skin %.1f C | imu %.1f C chip %.1f C%s bias ..."
PWR_RE = re.compile(r'pwr:\s+rest\s+(\d+)\s+mV\s+(-?\d+)%( SURVIVAL)?\s*\|.*?\|\s*skin\s+(-?[\d.]+)\s+C(?: HOT)?'
                    r'\s*\|\s*imu\s+(-?[\d.]+)\s+C')
OFF_WRIST_RE = re.compile(r'pwr:.*\|\s*wear\s+off\b')
KOSUL_RE = re.compile(r'^[A-Za-z0-9_.-]{1,32}$')


def parse_ttfa(line):
    """`ttfa:` satırı -> {alan: değer(int|float|str)} ya da None."""
    m = TTFA_RE.search(line)
    if not m:
        return None
    out = {}
    for pair in m.group(1).split():
        key, sep, value = pair.partition('=')
        if not sep:
            continue
        try:
            out[key] = int(value)
        except ValueError:
            try:
                out[key] = float(value)
            except ValueError:
                out[key] = value
    return out


def latency_rows(lines, kosul, tarih, kim, ortam_c=''):
    """(rows, skipped): deney_b_tezgah.csv satırları ve sayılmayan okumaların nedenleri."""
    rows, skipped = [], {}
    tekrar = {'gecikme_ilk_geri_bildirim': 0, 'gecikme_cevap': 0}

    def skip(reason):
        skipped[reason] = skipped.get(reason, 0) + 1

    for line in lines:
        t = parse_ttfa(line)
        if t is None:
            continue
        if t.get('key') != 1:
            skip('tuşla başlamadı')
            continue
        if t.get('res') != 0:
            skip(f'sonuç {t.get("res")}')
            continue
        if t.get('tgt') != 'read':
            skip('okuma değil')
            continue
        note = (f'ttfa n={t.get("n")} press={t.get("press")} dim={t.get("dim")} cpu={t.get("cpu")} mv={t.get("mv")} mv_min={t.get("mv_min")}; '
                f'press sıçrama önlemeden sonra (+20-35 ms)')
        for kind, field in (('gecikme_ilk_geri_bildirim', 'ack'), ('gecikme_cevap', 'voice')):
            value = t.get(field)
            if not isinstance(value, int) or value < 0:
                skip(f'{field} yok')
                continue
            tekrar[kind] += 1
            rows.append({'olcum_turu': kind, 'kosul': kosul, 'tekrar_no': tekrar[kind],
                         'deger': f'{value / 1000:.3f}', 'birim': 's', 'alet': 'seri_gunluk_ttfa',
                         'ortam_C': ortam_c, 'tarih': tarih, 'kim': kim, 'not': note})
    return rows, skipped


def eklenecek(rows, var):
    """(yeni satırlar, zaten yazılmış olan sayısı): aynı günlük ikinci kez verilirse tekrarlar çoğalmaz, numara sürer."""
    kimlik = ('olcum_turu', 'kosul', 'deger', 'not')
    yazili = {tuple(r[k] for k in kimlik) for r in var}
    yeni = [r for r in rows if tuple(r[k] for k in kimlik) not in yazili]
    son = {}
    for r in var:
        k = (r['olcum_turu'], r['kosul'])
        son[k] = max(son.get(k, 0), int(r['tekrar_no'] or 0))
    for r in yeni:
        k = (r['olcum_turu'], r['kosul'])
        son[k] = son.get(k, 0) + 1
        r['tekrar_no'] = son[k]
    return yeni, len(rows) - len(yeni)


def power_curve(lines):
    """[(saniye, rest_mV, yüzde, survival, skin_C, imu_C)]: her `pwr:` satırı bir saniye."""
    out = []
    for line in lines:
        m = PWR_RE.search(line)
        if m:
            out.append((len(out), int(m.group(1)), int(m.group(2)), int(bool(m.group(3))),
                        float(m.group(4)), float(m.group(5))))
    return out


def off_wrist_seconds(lines):
    """Yazılımın cihazı takılı saymadığı saniyeler (`wear off`)."""
    return sum(bool(OFF_WRIST_RE.search(line)) for line in lines)


def curve_summary(curve):
    if not curve:
        return 'pwr: satırı yok'
    survival = next((c[0] for c in curve if c[3]), None)
    skins = [c[4] for c in curve if c[4] > -1]
    text = f'{len(curve)} s pil kaydı, dinlenik {curve[0][1]} → {curve[-1][1]} mV'
    if survival is not None:
        text += f'; hayatta kalma kipi {survival / 60:.1f}. dakikada'
    if skins:
        text += f'; MAX30102 en yüksek {max(skins):.1f} °C'
    return text


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('gunluk', nargs='+', help='seri günlük dosyaları (- = stdin)')
    p.add_argument('--kosul', required=True, help='ör. K1_300lx, K2_50lx (veri/README.md)')
    p.add_argument('--kim', required=True, help='rol kodu (Ö1, Ö2, Ö3, D); isim yazılmaz')
    p.add_argument('--tarih', default=datetime.date.today().isoformat())
    p.add_argument('--ortam-c', default='')
    p.add_argument('--out', default=str(ROOT / 'release/deney-b/gunluk_gecikme.csv'))
    p.add_argument('--egri', help='pil/sıcaklık eğrisi CSV yolu (pwr: satırları)')
    a = p.parse_args(argv)
    if not KOSUL_RE.match(a.kosul):
        p.error('koşul yalnız harf, rakam, _ . - (en çok 32)')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', a.tarih):
        p.error('tarih YYYY-AA-GG')
    out = Path(a.out)
    if out.resolve() == SABLON.resolve():
        p.error('veri/deney_b_tezgah.csv elle doldurulur; çıktı release/deney-b/ altına')
    lines = []
    for name in a.gunluk:
        text = sys.stdin.read() if name == '-' else Path(name).read_text(encoding='utf-8', errors='replace')
        lines += text.splitlines()
    rows, skipped = latency_rows(lines, a.kosul, a.tarih, a.kim, a.ortam_c)
    with SABLON.open(encoding='utf-8') as f:
        columns = next(csv.reader(f))
    out.parent.mkdir(parents=True, exist_ok=True)
    new = not out.exists()
    var = []
    if not new:
        with out.open(encoding='utf-8', newline='') as f:
            var = list(csv.DictReader(f))
        if var and not set(columns) <= set(var[0]):
            p.error(f'{out} sütunları beklenen gibi değil (tabloda kaydedilmiş olabilir); başka bir --out verin')
    rows, eski = eklenecek(rows, var)
    with out.open('a', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=columns)
        if new:
            w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, '') for k in columns})
    print(f'{len(rows)} satır -> {out}; sayılmayan: {skipped or "yok"}'
          + (f'; {eski} satır zaten vardı, yeniden yazılmadı' if eski else ''))
    off = off_wrist_seconds(lines)
    if off:
        print(f'UYARI: {off} s boyunca cihaz takılı sayılmamış. O sırada işlemci boşta 80 MHz\'e iner ve acil olmayan titreşim '
              'çalmaz; pil süresi olduğundan uzun, akım düşük çıkar. Tezgâh ölçümü için REHBER_POC_WEAR_GATE 0 ile derleyin '
              '(protokol B.4).')
    if a.egri:
        curve = power_curve(lines)
        egri = Path(a.egri)
        egri.parent.mkdir(parents=True, exist_ok=True)
        with egri.open('w', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            w.writerow(['saniye', 'dinlenik_mV', 'yuzde', 'hayatta_kalma', 'max30102_C', 'mpu_C'])
            w.writerows(curve)
        print(curve_summary(curve))
    return 0


if __name__ == '__main__':
    sys.exit(main())
