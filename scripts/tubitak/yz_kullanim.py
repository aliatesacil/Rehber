#!/usr/bin/env python3
"""Hangi yapay zekâ modeli bu projede hangi günlerde çalıştı: rapordaki "Yapay Zekâ Kullanım Beyanı" için.

Claude Code'un bu bilgisayardaki oturum kayıtlarını okur. Yalnız model adını, günü ve kaç dosya yazdığını gösterir;
konuşma metnini ve dosya adlarını göstermez. Hiçbir yere bir şey göndermez.

  python3 scripts/tubitak/yz_kullanim.py            özet ve beyanla karşılaştırma (eksik varsa çıkış 1)

Kayıt yalnız bu bilgisayarı ve bu klasörde açılmış oturumları kapsar; başka araç ya da başka bilgisayar görünmez.
Eski oturum kayıtları silinmiş olabilir: ilk gün "en geç bu gün başladı" demektir.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
RAPOR = ROOT / 'docs' / 'tubitak-2204a' / 'PROJE_RAPORU.md'
KAYIT = Path.home() / '.claude' / 'projects' / re.sub(r'[^A-Za-z0-9]', '-', str(ROOT))
TURKIYE = timezone(timedelta(hours=3))
AYLAR = 'Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split()


def kullanim(klasor):
    """{model: {'gunler': [yyyy-aa-gg], 'yazdigi_dosya': n}}; günler Türkiye saatiyle."""
    gun, dosya = {}, {}
    for yol in sorted(Path(klasor).rglob('*.jsonl')):
        with yol.open(encoding='utf-8', errors='ignore') as satirlar:
            for s in satirlar:
                if '"model"' not in s:
                    continue
                try:
                    kayit = json.loads(s)
                    mesaj = kayit['message']
                    model, zaman = mesaj['model'], datetime.fromisoformat(kayit['timestamp'].replace('Z', '+00:00'))
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
                if not model or model.startswith('<'):
                    continue
                gun.setdefault(model, set()).add(zaman.astimezone(TURKIYE).date().isoformat())
                for c in mesaj.get('content') or []:
                    if isinstance(c, dict) and c.get('type') == 'tool_use' and c.get('name') in ('Edit', 'Write'):
                        dosya.setdefault(model, set()).add((c.get('input') or {}).get('file_path'))
    return {m: {'gunler': sorted(g), 'yazdigi_dosya': len(dosya.get(m, ()))} for m, g in sorted(gun.items(), key=lambda kv: min(kv[1]))}


def ad(model):
    """claude-opus-5-6 -> Claude Opus 5.6"""
    m = re.match(r'claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?!\d)', model)
    return f"Claude {m[1].capitalize()} {m[2]}{'.' + m[3] if m[3] else ''}" if m else model


def tarih(gun):
    _, ay, g = gun.split('-')
    return f'{int(g)} {AYLAR[int(ay) - 1]}'


def eksikler(kayit, metin):
    """Beyanda adı geçmeyen modeller ve beyandaki ayraçta son günü yazmayanlar."""
    out = []
    for model, k in kayit.items():
        yer = re.search(re.escape(ad(model)) + r'\s*\(([^)]*)\)', metin)
        son = tarih(k['gunler'][-1])
        if not yer:
            out.append(f'{ad(model)}: beyanda yok')
        elif not re.search(rf'(?<!\d){re.escape(son)}', yer[1]):
            out.append(f'{ad(model)}: son kullanım {son}, beyanda "{yer[1]}"')
    return out


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--kayit', type=Path, default=KAYIT)
    a.add_argument('--rapor', type=Path, default=RAPOR)
    args = a.parse_args(argv)
    kayit = kullanim(args.kayit) if args.kayit.is_dir() else {}
    if not kayit:
        print(f'Oturum için kayıt bulunamadı: {args.kayit}')
        return 2
    for model, k in kayit.items():
        g = k['gunler']
        print(f"{ad(model):18} {tarih(g[0])} – {tarih(g[-1])}   {len(g)} gün, düzenleme araçlarıyla yazdığı dosya {k['yazdigi_dosya']}")
    fark = eksikler(kayit, args.rapor.read_text(encoding='utf-8'))
    print('\n'.join('EKSİK  ' + f for f in fark) if fark else 'Beyan kayıtlarla uyuşuyor.')
    return int(bool(fark))


if __name__ == '__main__':
    sys.exit(main())
