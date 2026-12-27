"""Servisin giriş noktası: app.create_app(), menü okuma (menu.py), kamera cümlesine ikinci bakış (second_look.py),
kareden taşan sayının susturulması (cut_frame.py),
saatin güncellemesi (firmware_update.py), yürüyüş yolu tarifi (walk_route.py), çağrı numarasının duyurusu
(sos.announce), zayıf belirtecin reddi ve yanlış belirteçlerin yavaşlatılması (token_guard.py).
`gunicorn "service:create_app()"`.

app.py'nin okuma kodu Deney A için tohum 50 ile donduruldu (docs/tubitak-2204a); bunlar bu yüzden dışarıdan takılır."""
import logging
import os
import sys

import app
import asked
import cut_frame
import firmware_update
import menu
import second_look
import sos
import token_guard
import walk_route


def warn_without_sos(service):
    """İmdat çağrısı kimseye ulaşmayacaksa günlüğe yaz; yoksa ilk gerçek çağrıda öğrenilir. run_server.py bunu ekrana kendisi
    yazar (sos_notice, sergi kipinde başka sözle): orada ikinci kez yazılmaz."""
    if service.configured() or hasattr(sys.modules.get('__main__'), 'sos_notice'):
        return
    logging.getLogger('rehber.sos').warning(
        'UYARI: SOS bildirimi kurulu değil: imdat çağrısı kimseye gitmez. REHBER_SOS_NOTIFIERS ve kanalın değerlerini ver '
        '(services/ocr/README.md, "POST /v1/sos"), sunucuyu yeniden aç ve bir deneme çağrısı yap.')


def create_app():
    token_guard.check_token(os.environ.get('REHBER_TOKEN', ''))
    application = app.create_app()
    warn_without_sos(application.sos)
    return token_guard.install(sos.announce(walk_route.install(firmware_update.install(menu.install(asked.install(
        cut_frame.install(second_look.install(application))))))))
