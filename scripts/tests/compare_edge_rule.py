#!/usr/bin/env python3
"""Gerçek fotoğrafta kenar kuralı (services/ocr/cut_frame.py): aynı kareyi kuralsız ve kurallı okur, farkları yazar.

    .tools/placement-python/bin/python scripts/tests/compare_edge_rule.py release/deney-a-prova/foto/*.jpg

Kural 27 Aralık 2026'da yalnız çizilmiş etiketlerle ölçüldü. Fark çıkan karede kutuya bakın: sayı gerçekten kesik ya da örtülü
müydü? Yalnız Tesseract'ı dener (Gemma ve kart gerekmez), diske yazmaz. Deney A'nın kendi fotoğraflarını okumaz: okuma günü
gelmeden cevaplara bakmak deneyi bozar.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts/hardware'), str(ROOT / 'services/ocr')]
QUESTIONS = ('', 'Son kullanma tarihi ne?', 'Dozu ne?', 'Fiyatı ne kadar?')


def readers():
    """(kuralsız, kurallı): app.Engine; üçüncü okuyucu varsa ikisinde de açık."""
    import rehber_masa as masa      # noqa: PLC0415
    masa.base._need_tesseract()
    masa.third_reader()
    return masa.cut_frame.app.Engine(), masa.cut_frame.install_engine(masa.cut_frame.app.Engine())


def answer(engine, jpeg, question):
    import app      # noqa: PLC0415
    try:
        return engine.ask(jpeg, question=question)['answer']
    except app.NoTextError as e:
        return f'[yazı yok] {e.hint}'


def compare(photos, engines, out=print):
    """Farklı cevap çıkan fotoğraf sayısı."""
    changed = 0
    for path in photos:
        jpeg = Path(path).read_bytes()
        rows = [(q, *(answer(e, jpeg, q) for e in engines)) for q in QUESTIONS]
        rows = [row for row in rows if row[1] != row[2]]
        changed += bool(rows)
        out(f'{path}: {"FARKLI" if rows else "aynı"}')
        for question, before, after in rows:
            out(f'  {question or "(soru yok)"}\n    kuralsız: {before}\n    kurallı : {after}')
    out(f'{len(photos)} fotoğraf, {changed} tanesinde cevap değişti.')
    return changed


def main(argv=None, engines=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('photos', nargs='+', help='JPEG dosyaları (provada çekilenler)')
    photos = ap.parse_args(argv).photos
    if any((ROOT / 'release/deney-a') in Path(p).resolve().parents for p in photos):
        ap.error('bunlar Deney A\'nın fotoğrafları: okuma gününden önce cevaplarına bakılmaz. Prova karelerini verin.')
    missing = [p for p in photos if not Path(p).is_file()]
    if missing:
        ap.error(f'dosya yok: {missing[0]}')
    compare(photos, engines or readers())
    return 0


if __name__ == '__main__':
    sys.exit(main())
