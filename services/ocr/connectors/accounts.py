"""Hesap kayıtlarını yazan ortak işler (TELEFONSUZ_AJAN.md §4.14, §4.15).

Bilgisayardaki kurulum aracı (`scripts/hardware/connect_accounts.py`) ve telefondan yönetim (`services/ocr/manage.py`)
bir hesabı aynı biçimde kaydeder ve kaldırır: şifre yapılandırma klasöründe 0600 dosyada (`imap_password`,
`caldav_password`), gizli olmayan ayarlar `connectors.json`'da (gizli alan kabul etmez), saat dilimi yoksa
`Europe/Istanbul`. Burada ağa gidilmez (yalnız `revoke('google')` Google'daki belirteci iptal eder); bağlantı denemesi
çağıranın işidir.
"""
from __future__ import annotations

from pathlib import Path

from . import google_oauth
from .base import (
    DEFAULT_TZ,
    ConnectorError,
    check_url,
    load_config,
    remove_private,
    update_config,
    write_private,
)
from .caldav_cal import PASSWORD_FILE as CALDAV_PASSWORD
from .imap_mail import PASSWORD_FILE as IMAP_PASSWORD

WHICH = ('google', 'imap', 'caldav', 'weather')


def ensure_timezone(config_dir):
    """connectors.json'da saat dilimi yoksa Europe/Istanbul yazılır."""
    if 'timezone' not in load_config(config_dir):
        update_config(config_dir, 'timezone', DEFAULT_TZ, merge=False)


def imap_section(host, user, port=993, smtp_host='', smtp_port=None, starttls=False, extra=None):
    """`mail` bölümü (IMAP/SMTP). SMTP kapısı verilmezse STARTTLS'te 587, SSL'de 465."""
    section = {'backend': 'imap', 'host': host, 'port': port, 'user': user,
               'smtp_host': smtp_host or '', 'smtp_port': smtp_port or (587 if starttls else 465),
               'smtp_security': 'starttls' if starttls else 'ssl'}
    for key, value in (extra or {}).items():
        if value is not None:
            section[key] = value
    return section


def save_imap(config_dir, section, password):
    """Şifre `imap_password` (0600), ayar `connectors.json` `mail` bölümü (baştan yazılır)."""
    write_private(Path(config_dir) / IMAP_PASSWORD, password + '\n')
    update_config(config_dir, 'mail', section, merge=False)
    ensure_timezone(config_dir)


def caldav_section(url, user):
    """`calendar` bölümü (CalDAV); adres https olmalı (base.check_url)."""
    check_url(url)
    return {'backend': 'caldav', 'url': url, 'user': user}


def save_caldav(config_dir, section, password):
    """Şifre `caldav_password` (0600), ayar `connectors.json` `calendar` bölümü (baştan yazılır)."""
    write_private(Path(config_dir) / CALDAV_PASSWORD, password + '\n')
    update_config(config_dir, 'calendar', section, merge=False)
    ensure_timezone(config_dir)


def save_weather(config_dir, section):
    """`weather` bölümü: {'place'} ya da {'place', 'lat', 'lon'} (baştan yazılır)."""
    update_config(config_dir, 'weather', section, merge=False)
    ensure_timezone(config_dir)


def apply_google_grant(config_dir, scope, services=None):
    """Google belirtecinin verilen izinlerine (`scope`, boşlukla ayrılmış) göre `mail`/`calendar`/`contacts`
    bölümlerini `{'backend': 'google'}` yapar. Döner: (bağlananlar, izni verilmeyenler), hizmet adlarıyla."""
    granted = set(str(scope or '').split())
    wanted = tuple(s for s in (services or ()) if s in google_oauth.SERVICE_SCOPES) \
        or tuple(google_oauth.SERVICE_SCOPES)
    connected, missing = [], []
    for service in wanted:
        if any(item in granted for item in google_oauth.SERVICE_SCOPES[service]):
            update_config(config_dir, service, {'backend': 'google'}, merge=False)
            connected.append(service)
        else:
            missing.append(service)
    ensure_timezone(config_dir)
    return connected, missing


def drop_sections(config_dir, backend):
    """Bu arka ucu kullanan `mail`/`calendar`/`contacts` bölümlerini siler."""
    config = load_config(config_dir)
    for service in ('mail', 'calendar', 'contacts'):
        section = config.get(service)
        if isinstance(section, dict) and section.get('backend') == backend:
            update_config(config_dir, service, remove=True)


def revoke(config_dir, which, http=None, forget_client=False):
    """Bağlantıyı kaldırır: google (Google'da iptal + yerel belirteç), imap, caldav (şifre dosyası + bölüm),
    weather (bölüm). Döner: google için Google'da iptal edildi mi; ötekilerde True."""
    if which == 'google':
        revoked = google_oauth.revoke(config_dir, http=http)
        drop_sections(config_dir, 'google')
        if forget_client:
            remove_private(Path(config_dir) / google_oauth.CLIENT_FILE)
        return revoked
    if which == 'imap':
        remove_private(Path(config_dir) / IMAP_PASSWORD)
        drop_sections(config_dir, 'imap')
        return True
    if which == 'caldav':
        remove_private(Path(config_dir) / CALDAV_PASSWORD)
        drop_sections(config_dir, 'caldav')
        return True
    if which == 'weather':
        update_config(config_dir, 'weather', remove=True)
        return True
    if which == 'shop':
        remove_private(Path(config_dir) / 'teslimat.json')
        update_config(config_dir, 'shop', remove=True)
        return True
    raise ConnectorError('bad_request', f'unknown connection {which!r}')
