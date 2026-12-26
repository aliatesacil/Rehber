"""Servisin giriş noktası: app.create_app(), menü okuma (menu.py), kamera cümlesine ikinci bakış (second_look.py),
saatin güncellemesi (firmware_update.py), zayıf belirtecin reddi ve yanlış belirteçlerin yavaşlatılması (token_guard.py).
`gunicorn "service:create_app()"`.

app.py'nin okuma kodu Deney A için tohum 50 ile donduruldu (docs/tubitak-2204a); bunlar bu yüzden dışarıdan takılır."""
import os

import app
import firmware_update
import menu
import second_look
import token_guard


def create_app():
    token_guard.check_token(os.environ.get('REHBER_TOKEN', ''))
    return token_guard.install(firmware_update.install(menu.install(second_look.install(app.create_app()))))
