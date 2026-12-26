#!/usr/bin/env python3
"""Deney D sunucusu: run_server.py'nin aynısı, tek fark kadraj koçunun açık (B1) ya da kapalı (B0) olması.

Koç, kullanıcıya kolunu ya da kâğıdı nereye götüreceğini söyleyen cümledir: "bileğini biraz sağa çevir", "kâğıdı biraz
yaklaştır". `--koc kapali` yalnız bu cümleleri susturur:
  - okunan metnin sonuna eklenen kadraj önerisi (app.analyze_framing_hint),
  - yazı bulunamayınca genel ipucunun yerine geçen "yaklaştır" (app.no_text_hint); yerine genel ipucu söylenir,
  - modelin yön ve uzaklık önerisi: yaklaştır, uzaklaştır, ortala (scene.retake_hint).
"Çok karanlık", "bulanık", "parlama var", "yazı görünmedi", "sabit tut" iki koşulda da aynıdır. Kalan her şey (okunan
metin, denetim, ses, X-Aim başlığı) bayt bayt aynı kalır: tests/tubitak/test_deney_d_sunucu.py.
Bilinen sınır: yön ve uzaklık şu cümlelerin içinde iki koşulda da kalır:
  - "bulanık" ve "yazı görünmedi" genel cümleleri ("biraz daha uzaklaştırıp"),
  - karekod bulunamayınca: "kameranın ortasına getirip biraz uzaklaştır" (qr.NOT_FOUND),
  - barkodun numarası tutmayınca: "biraz uzaklaştırıp tekrar dene" (gs1.describe).

services/ocr/app.py ve scene.py Deney A için donuktur; onlara dokunulmaz, işlevler çalışırken değiştirilir.

Koşul açılışta yazılır ve release/deney-d/sunucu.jsonl dosyasına (git dışı) bir açılış ve bir kapanış satırı olarak
eklenir. Okunan metin, soru, görüntü ve katılımcı bilgisi yazılmaz.

  .tools/agent-e2e/bin/python scripts/tubitak/deney_d_sunucu.py --koc kapali     (B0)
  .tools/agent-e2e/bin/python scripts/tubitak/deney_d_sunucu.py --koc acik       (B1)

Koşul değişince sunucu Ctrl+C ile kapatılıp öbür ayarla yeniden açılır. Deney, izin ve onam olmadan başlamaz
(docs/tubitak-2204a/DENEY_PROTOKOLLERI.md, D).
"""
import argparse
import datetime
import json
import signal
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / 'hardware')]
import deney_a_ortak as o  # noqa: E402
import run_server  # noqa: E402

KOSUL = {'acik': 'B1', 'kapali': 'B0'}
YON_ONERILERI = ('closer', 'farther', 'center_object')     # scene.RETAKE_HINTS; kalanı ışık, sabit tutma, parlama
KAYIT = o.ROOT / 'release/deney-d/sunucu.jsonl'


class Koc:
    """Koçun durumu; `kapat()` cümleleri susturur, `ac()` özgün işlevleri geri koyar."""

    def __init__(self, app, scene):
        self.app, self.scene, self.susan = app, scene, 0
        self.asil = (app.analyze_framing_hint, app.no_text_hint, scene.retake_hint)

    def kapat(self):
        kadraj, _, tekrar = self.asil

        def analyze_framing_hint(framing, profile='yetiskin'):
            self.susan += bool(kadraj(framing, profile))
            return ''

        def no_text_hint(reason, profile='yetiskin', framing=None):
            genel = self.app.guidance_hint(reason, profile)
            self.susan += self.asil[1](reason, profile, framing) != genel
            return genel

        def retake_hint(advice, profile='yetiskin'):
            if advice not in YON_ONERILERI:
                return tekrar(advice, profile)
            self.susan += 1
            return None
        self.app.analyze_framing_hint, self.app.no_text_hint = analyze_framing_hint, no_text_hint
        self.scene.retake_hint = retake_hint

    def ac(self):
        self.app.analyze_framing_hint, self.app.no_text_hint, self.scene.retake_hint = self.asil


def yaz(kayit, satir):
    kayit.parent.mkdir(parents=True, exist_ok=True)
    with open(kayit, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'zaman': datetime.datetime.now().astimezone().isoformat(timespec='seconds'), **satir},
                           ensure_ascii=False) + '\n')


def main(argv=None, kayit=KAYIT):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], epilog=__doc__.split('\n', 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--koc', choices=list(KOSUL), required=True, help='kadraj koçu: acik (B1) ya da kapali (B0)')
    ap.add_argument('--port', type=int, default=run_server.PORT)
    a = ap.parse_args(argv)
    kosul, durum = KOSUL[a.koc], 'AÇIK' if a.koc == 'acik' else 'KAPALI'
    asil_make, acilan = run_server.make, {}

    def make(uygulama, port=run_server.PORT):
        """run_server.main'in son adımı: uygulama kuruldu, istek gelmeden koşul uygulanır ve kaydedilir."""
        import app      # noqa: PLC0415 - run_server ortamı ve yolu kurduktan sonra
        import scene    # noqa: PLC0415
        koc = acilan['koc'] = Koc(app, scene)
        if a.koc == 'kapali':
            koc.kapat()
        srv = asil_make(uygulama, port)
        kod = o.kod_ozeti()[0]
        yaz(kayit, {'olay': 'acildi', 'kosul': kosul, 'koc': a.koc, 'port': srv.server_address[1],
                    'surum': o.surum_metni(o.git_surumu(), kod), 'kod_ozeti': kod})
        print(f'DENEY D · KOŞUL {kosul} · KADRAJ KOÇU {durum}. Kayıt: {o.goster(kayit)}', flush=True)
        return srv

    def dur(*_):
        raise KeyboardInterrupt      # terminal kapanırsa da kapanış satırı yazılsın
    eski = {s: signal.signal(s, dur) for s in (signal.SIGTERM, signal.SIGHUP)}
    run_server.make = make
    try:
        return run_server.main(['--port', str(a.port)])
    finally:
        for s, once in eski.items():
            signal.signal(s, once)
        run_server.make = asil_make
        if 'koc' in acilan:
            koc = acilan['koc']
            koc.ac()
            yaz(kayit, {'olay': 'kapandi', 'kosul': kosul, 'koc': a.koc, 'susan_koc_cumlesi': koc.susan})
            print(f'DENEY D · KOŞUL {kosul} kapandı.', flush=True)


if __name__ == '__main__':
    raise SystemExit(main())
