#!/usr/bin/env python3
"""Jüriye dönük ekran (/sunum): masa köprüsüne (rehber_masa.py) takılır, köprünün kendisini değiştirmez.

Sayfa: sunum.html. Süre, sıra ve arıza çözümleri tek yerden gelir: docs/guides/SERGI_GUNU.md. Belge değişince sayfa da değişir.
Köprünün izin denetimi (Host, Origin, belirteç) bu adreslerde de geçerlidir; sayfa dışarıdan hiçbir şey yüklemez.
"""
import json
import re
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = Path(__file__).resolve().with_name('sunum.html')
GUIDE = ROOT / 'docs/guides/SERGI_GUNU.md'
SPEECH = ROOT / 'docs/tubitak-2204a/POSTER_VE_SUNUM_TASLAGI.md'
# Sonraki tasarımın çizimleri. Sayfa her birinin üstüne "Üretilmedi, ölçülmedi" yazar; başka dosya verilmez.
DRAWINGS = (('istasyon', ROOT / 'hardware/v13-modullu/istasyon.png', 'Saat, şarj istasyonuna kılavuza yaslanarak konur.'),
            ('kasa', ROOT / 'hardware/v13-modullu/kasa/kasa.png', 'Kamera kapağı elle sürülür; açık ve kapalı hali parmakla anlaşılır.'))


def plain(cell):
    """Markdown hücresi -> düz yazı: bağlantının adı kalır, **kalın** ve [denendi] işaretleri gider."""
    text = re.sub(r'\*\*\[denendi\]\*\*|\[denendi\]', '', cell)
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
    return re.sub(r'\s+([.,;:)])(?=\s|$)', r'\1', ' '.join(text.replace('**', '').replace('`', '').split()))


def table(text, heading):
    """Başlığın altındaki ilk tablonun satırları (başlık satırı hariç). Yoksa []."""
    part = re.split(rf'^##+ {re.escape(heading)}.*$', text, maxsplit=1, flags=re.M)
    if len(part) < 2:
        return []
    rows = []
    for line in re.split(r'^##+ ', part[1], maxsplit=1, flags=re.M)[0].splitlines():
        if line.startswith('|'):
            rows.append([plain(c) for c in re.split(r'(?<!\\)\|', line.strip().strip('|'))])
        elif rows:
            break
    return rows[2:]


def seconds(clock):
    minutes, secs = clock.split(':')
    return int(minutes) * 60 + int(secs)


def plan(guide=GUIDE, speech=SPEECH):
    """Sayfanın gösterdiği: adımlar (saniye), arıza satırları, 30 saniyelik konuşma, çizimler."""
    text = Path(guide).read_text(encoding='utf-8')
    steps = []
    for when, what, who in table(text, 'Jüri'):
        start, end = (seconds(t) for t in re.findall(r'\d+:\d\d', when))
        steps.append({'bas': start, 'son': end, 'ne': what, 'kim': who})
    said = ''
    try:
        found = re.search(r'^\*\*30 saniye\*\*[^\n]*\n+((?:>[^\n]*\n)+)', Path(speech).read_text(encoding='utf-8'), re.M)
        said = ' '.join(line.lstrip('> ').strip() for line in found.group(1).splitlines()) if found else ''
    except OSError:
        pass
    # ⟦...⟧ henüz ölçülmemiş bir sonucun yeridir: o cümle söylenmez.
    said = ' '.join(s for s in re.split(r'(?<=[.?!])\s+', said) if '⟦' not in s and '⟧' not in s)
    return {'adimlar': steps, 'konusma': said,
            'ariza': [{'belirti': a, 'cozum': b, 'olmazsa': c} for a, b, c in table(text, 'Bozulursa')],
            'cizimler': [{'ad': name, 'yazi': words} for name, path, words in DRAWINGS if path.is_file()]}


def local(bridge):
    """Okuma, dinleme ve seslendirme bu bilgisayarda mı? Ekran "internet kullanmıyor"u yalnız o zaman yazar."""
    if type(getattr(bridge, 'reader', None)).__name__ == 'ServerReader':
        return False
    urls = [getattr(getattr(bridge, name, None), 'url', None) for name in ('reader', 'stt', 'speech')]
    return all(urllib.parse.urlsplit(u).hostname in ('127.0.0.1', 'localhost', '::1') for u in urls if isinstance(u, str))


def attach(server, bridge):
    """Çalışan köprü sunucusuna /sunum adreslerini ekle."""
    base = server.RequestHandlerClass

    class Show(base):
        def do_GET(self):
            path = urllib.parse.urlparse(self.path).path
            if path != '/sunum' and not path.startswith('/sunum/'):
                return super().do_GET()
            if not self._allowed(need_token=False):
                return None
            if path == '/sunum':
                page = PAGE.read_text(encoding='utf-8').replace('__BRIDGE_TOKEN__', server.token)
                return self._send(200, 'text/html; charset=utf-8', page.encode('utf-8'), {'Cache-Control': 'no-store'})
            if path == '/sunum/plan':
                try:
                    return self._json({**plan(), 'yerel': local(bridge)})
                except (OSError, ValueError) as e:      # belge bozulduysa ekran yine çalışır, yalnız notlar boş kalır
                    return self._json({'adimlar': [], 'ariza': [], 'konusma': '', 'cizimler': [], 'yerel': local(bridge), 'hata': f'{GUIDE.name} okunamadı: {e}'})
            drawing = next((p for name, p, _ in DRAWINGS if path == f'/sunum/cizim/{name}.png' and p.is_file()), None)
            if drawing is None:
                return self.send_error(404)
            return self._send(200, 'image/png', drawing.read_bytes())

    server.RequestHandlerClass = Show
    return server


if __name__ == '__main__':
    print(json.dumps(plan(), ensure_ascii=False, indent=1))
