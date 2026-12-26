"""Bağlayıcıları yapılandırmadan kurar (`load_connectors`) ve kurulum durumunu anlatır (`status_report`).

Kurulumda ağa gidilmez: yalnız `connectors.json` ve gizli dosyalar okunur. Eksik ya da hatalı yapılandırılmış bağlayıcı
sessizce atlanır (günlüğe yalnız adı ve hata türü yazılır); döndürülen sözlükte yalnız çalışabilecek olanlar bulunur.
"""
from __future__ import annotations

from pathlib import Path

from .base import (
    LOG,
    SERVICES,
    SHOP,
    ConnectorError,
    check_private_dir,
    default_config_dir,
    load_config,
    parse_enabled,
    urllib_http,
    zone,
)
from .caldav_cal import PASSWORD_FILE as CALDAV_PASSWORD
from .caldav_cal import CalDavCalendar
from .gcal import GoogleCalendar
from .gcontacts import GoogleContacts
from .gmail import GmailMail
from .google_oauth import GoogleAuth
from .imap_mail import PASSWORD_FILE as IMAP_PASSWORD
from .imap_mail import ImapMail
from .weather import OpenMeteoWeather

BACKENDS = {
    'mail': ('google', 'imap'),
    'calendar': ('google', 'caldav'),
    'contacts': ('google',),
    'weather': ('open-meteo',),
}


class _Builder:
    def __init__(self, config_dir, config, http, clock):
        self.dir = Path(config_dir)
        self.config = config
        self.http = http
        self.clock = clock
        self.tz = zone(config.get('timezone'))
        self._google = None
        self._google_error = None

    def google(self, service):
        if self._google is None and self._google_error is None:
            try:
                self._google = GoogleAuth(self.dir, http=self.http, clock=self.clock)
            except ConnectorError as error:
                self._google_error = error
        if self._google_error is not None:
            raise self._google_error
        if not self._google.allows(service):
            raise ConnectorError('not_configured', f'Google permission for {service} was not granted')
        return self._google

    def build(self, service):
        section = self.config.get(service)
        if not isinstance(section, dict):
            raise ConnectorError('not_configured', f'{service} not configured')
        backend = str(section.get('backend') or ('open-meteo' if service == 'weather' else '')).lower()
        if backend not in BACKENDS[service]:
            raise ConnectorError('not_configured', f'{service}: unknown backend {backend!r}')
        if service == 'mail':
            if backend == 'google':
                return backend, GmailMail(self.google('mail'), self.tz, self.clock)
            return backend, ImapMail(self.dir, section, self.tz, self.clock)
        if service == 'calendar':
            if backend == 'google':
                return backend, GoogleCalendar(self.google('calendar'), self.tz, self.clock)
            return backend, CalDavCalendar(self.dir, section, self.tz, self.http, self.clock)
        if service == 'contacts':
            return backend, GoogleContacts(self.google('contacts'))
        return backend, OpenMeteoWeather(self.dir, section, self.tz, self.http, self.clock)


def load_connectors(config_dir=None, enabled=SERVICES, http=None, clock=None):
    """Yapılandırılmış ve istenen bağlayıcılar: {'mail': Mail, 'calendar': Calendar, 'contacts': Contacts,
    'weather': Weather} (yalnız kurulabilenler). `enabled` dizi ya da "mail,calendar" gibi metin olabilir;
    `http` testler için sahte HTTP, `clock` Unix saniyesi (ya da saat dilimli datetime) döndüren işlev."""
    wanted = parse_enabled(enabled)
    if not wanted:
        return {}
    config_dir = Path(config_dir) if config_dir else default_config_dir()
    try:
        check_private_dir(config_dir)
    except ConnectorError as error:  # başkasının yazabildiği klasördeki gizli dosyalara güvenilmez
        LOG.warning('bağlayıcılar kapalı: yapılandırma klasörü özel değil (%s)', error.kind)
        return {}
    config = load_config(config_dir)
    if not config:
        return {}
    builder = _Builder(config_dir, config, http or urllib_http, clock)
    out = {}
    for service in SERVICES:
        if service not in wanted or service not in config:
            continue
        try:
            _backend, connector = builder.build(service)
        except ConnectorError as error:
            LOG.info('bağlayıcı kapalı: %s (%s)', service, error.kind)
            continue
        out[service] = connector
    if SHOP in wanted and SHOP in config:
        try:
            out[SHOP] = _shop(config_dir, config[SHOP])
        except ValueError as error:
            LOG.info('bağlayıcı kapalı: shop (%s)', error)
    return out


def _shop(config_dir, section):
    import shop_order  # noqa: PLC0415  (services/ocr; only when a shop is set up)
    return shop_order.load(config_dir, section)


def _no_network(*_args, **_kwargs):
    raise ConnectorError('network', 'status check does not use the network')


def status_report(config_dir=None):
    """Kurulum durumu (gizli bilgi yok): [{'service', 'backend', 'ready', 'detail'}]. Ağa gidilmez."""
    config_dir = Path(config_dir) if config_dir else default_config_dir()
    try:
        check_private_dir(config_dir)
    except ConnectorError as error:
        return [{'service': service, 'backend': '', 'ready': False, 'detail': error.message} for service in SERVICES]
    config = load_config(config_dir)
    builder = _Builder(config_dir, config, _no_network, None)
    out = []
    for service in SERVICES:
        section = config.get(service)
        backend = str(section.get('backend') or ('open-meteo' if service == 'weather' else '')) \
            if isinstance(section, dict) else ''
        try:
            backend, _connector = builder.build(service)
            out.append({'service': service, 'backend': backend, 'ready': True, 'detail': ''})
        except ConnectorError as error:
            out.append({'service': service, 'backend': backend, 'ready': False, 'detail': error.message})
    if SHOP in config:
        try:
            shop = _shop(config_dir, config[SHOP])
            out.append({'service': SHOP, 'backend': ', '.join(s['name'] for s in shop.sites), 'ready': True, 'detail': ''})
        except ValueError as error:
            out.append({'service': SHOP, 'backend': 'firefox', 'ready': False, 'detail': str(error)})
    return out


SECRET_FILES = (IMAP_PASSWORD, CALDAV_PASSWORD)
