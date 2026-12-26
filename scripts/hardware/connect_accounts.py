#!/usr/bin/env python3
"""Bileklik asistanının hesaplarını bağlar: Google (Gmail, Takvim, Kişiler), IMAP/SMTP, CalDAV ve hava durumu.

Kullanıcı kendisi, kendi bilgisayarında çalıştırır (TELEFONSUZ_AJAN.md §4.14). Parola ve belirteç ekrana yazılmaz;
yapılandırma klasörüne (varsayılan ~/.local/share/rehber-baglanti ya da $REHBER_CONNECTOR_DIR, 0700) 0600 dosya olarak
konur. `connectors.json` yalnız gizli olmayan ayarları tutar.

    connect_accounts.py google --client-secret ~/İndirilenler/client_secret_XXXX.json
    connect_accounts.py imap --host imap.yandex.com --user ben@yandex.com --password-file ~/uygulama-sifresi.txt
    connect_accounts.py caldav --url https://bulut.ornek.org/remote.php/dav/calendars/ben/personal/ --user ben \\
        --password-file ~/caldav-sifresi.txt
    connect_accounts.py weather --place Ankara
    connect_accounts.py status
    connect_accounts.py revoke google

Google için: Google Cloud'da kendi projende Gmail API, Google Calendar API ve People API'yi aç, "OAuth izin ekranı"nda
kendini test kullanıcısı yap, "Masaüstü uygulaması" türünde OAuth istemcisi oluşturup JSON dosyasını indir.
"""
from __future__ import annotations

import argparse
import datetime
import getpass
import os
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_SERVICES_OCR = str(ROOT / 'services/ocr')
if _SERVICES_OCR not in sys.path:
    sys.path.insert(0, _SERVICES_OCR)

import connectors  # noqa: E402
import shop_order  # noqa: E402
from connectors import accounts, base, google_oauth  # noqa: E402
from connectors.caldav_cal import PASSWORD_FILE as CALDAV_PASSWORD  # noqa: E402
from connectors.caldav_cal import CalDavCalendar  # noqa: E402
from connectors.imap_mail import PASSWORD_FILE as IMAP_PASSWORD  # noqa: E402
from connectors.imap_mail import ImapMail  # noqa: E402
from connectors.loader import status_report  # noqa: E402
from connectors.weather import OpenMeteoWeather  # noqa: E402

NAMES_TR = {'mail': 'e-posta', 'calendar': 'takvim', 'contacts': 'kişiler', 'weather': 'hava durumu', 'shop': 'sipariş'}
KIND_TR = {
    'not_configured': 'ayar eksik', 'auth': 'giriş reddedildi', 'network': 'sunucuya ulaşılamadı',
    'not_found': 'bulunamadı', 'rate_limited': 'sunucu şu an çok yoğun', 'bad_request': 'istek reddedildi',
}


class _Context:
    def __init__(self, args, out, http, open_browser, ask_secret):
        self.dir = Path(os.path.expanduser(args.dir)) if args.dir else base.default_config_dir()
        self.out = out
        self.http = http
        self.open_browser = open_browser
        self.ask_secret = ask_secret

    def say(self, text=''):
        self.out.write(text + '\n')

    def tz(self):
        return base.zone(base.load_config(self.dir).get('timezone'))


def _fail(ctx, error):
    ctx.say(f'Olmadı: {KIND_TR.get(error.kind, error.kind)} ({error.message or error.kind}).')
    return 1


def _password(ctx, path, label):
    """Şifre dosyadan (ilk satır) ya da yazdırmadan sorularak alınır; ekrana hiç yazılmaz."""
    if path and path != '-':
        source = Path(os.path.expanduser(path))
        try:
            info = source.stat()
            text = source.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            raise base.ConnectorError('not_configured', f'cannot read {source.name}') from None
        if stat.S_IMODE(info.st_mode) & 0o077:
            ctx.say(f'Uyarı: {source} başkalarınca okunabilir. Şifre kopyalandı; o dosyayı silmen iyi olur.')
        lines = text.splitlines()
        value = lines[0].strip() if lines else ''
    else:
        value = ctx.ask_secret(f'{label} (ekranda görünmez): ').strip()
    if not value:
        raise base.ConnectorError('not_configured', 'empty password')
    return value


# --- Alt komutlar ------------------------------------------------------------------------------------
def cmd_google(args, ctx):
    client = ctx.dir / google_oauth.CLIENT_FILE
    if args.client_secret:
        google_oauth.install_client_file(args.client_secret, ctx.dir)
        ctx.say(f'Google istemci dosyası kopyalandı: {client} (0600).')
    elif not client.exists():
        raise base.ConnectorError('not_configured', 'give --client-secret PATH (Desktop app OAuth client JSON)')
    services = base.parse_enabled(args.services)
    services = tuple(s for s in services if s in google_oauth.SERVICE_SCOPES) or tuple(google_oauth.SERVICE_SCOPES)
    opener = (lambda url: None) if args.no_browser else ctx.open_browser
    record = google_oauth.run_consent_flow(ctx.dir, http=ctx.http, open_browser=opener, timeout=args.timeout,
                                           out=ctx.out)
    granted = set(str(record.get('scope', '')).split())
    connected, missing = accounts.apply_google_grant(ctx.dir, record.get('scope', ''), services)
    connected, missing = [NAMES_TR[s] for s in connected], [NAMES_TR[s] for s in missing]
    ctx.say(f'Google bağlandı: {", ".join(connected) or "hiçbiri"}.')
    ctx.say(f'Belirteç: {ctx.dir / google_oauth.TOKEN_FILE} (0600).')
    if missing:
        ctx.say(f'İzin verilmediği için bağlanmadı: {", ".join(missing)}. İstersen komutu yeniden çalıştır.')
    if google_oauth.GMAIL_SEND not in granted and 'e-posta' in connected:
        ctx.say('Not: mail gönderme izni verilmedi; asistan mail okuyabilir ama gönderemez.')
    return 0


def cmd_imap(args, ctx):
    password = _password(ctx, args.password_file, 'E-posta uygulama şifresi')
    extra = {key: getattr(args, key) for key in ('archive_folder', 'trash_folder', 'sent_folder', 'from_addr',
                                                 'smtp_user')}
    section = accounts.imap_section(args.host, args.user, args.port, args.smtp_host, args.smtp_port,
                                    args.smtp_starttls, extra)
    accounts.save_imap(ctx.dir, section, password)
    ctx.say(f'E-posta ayarı kaydedildi ({args.host}); şifre {ctx.dir / IMAP_PASSWORD} dosyasında (0600).')
    if args.no_check:
        return 0
    try:
        count = ImapMail(ctx.dir, section, ctx.tz()).unread_count()
    except base.ConnectorError as error:
        ctx.say('Bağlantı denemesi başarısız; ayar yine de kaydedildi.')
        return _fail(ctx, error)
    ctx.say(f'Bağlantı denendi: gelen kutusunda {count} okunmamış ileti var.')
    return 0


def cmd_caldav(args, ctx):
    section = accounts.caldav_section(args.url, args.user)
    password = _password(ctx, args.password_file, 'Takvim uygulama şifresi')
    accounts.save_caldav(ctx.dir, section, password)
    ctx.say(f'Takvim ayarı kaydedildi; şifre {ctx.dir / CALDAV_PASSWORD} dosyasında (0600).')
    if args.no_check:
        return 0
    tz = ctx.tz()
    start = datetime.datetime.now(tz)
    try:
        found = CalDavCalendar(ctx.dir, section, tz, http=ctx.http).events(start, start + datetime.timedelta(days=1))
    except base.ConnectorError as error:
        ctx.say('Bağlantı denemesi başarısız; ayar yine de kaydedildi.')
        return _fail(ctx, error)
    ctx.say(f'Bağlantı denendi: önümüzdeki 24 saatte {len(found)} etkinlik var.')
    return 0


def cmd_weather(args, ctx):
    if (args.lat is None) != (args.lon is None):
        raise base.ConnectorError('bad_request', 'give both --lat and --lon, or neither')
    section = {'place': args.place}
    if args.lat is not None:
        if not (-90 <= args.lat <= 90 and -180 <= args.lon <= 180):
            raise base.ConnectorError('bad_request', 'coordinates out of range')
        section.update(lat=args.lat, lon=args.lon)
    elif not args.no_geocode:
        try:
            lat, lon = OpenMeteoWeather(None, {'place': args.place}, ctx.tz(), http=ctx.http).geocode()
            section.update(lat=lat, lon=lon)
        except base.ConnectorError as error:
            ctx.say(f'Koordinat bulunamadı ({KIND_TR.get(error.kind, error.kind)}); sunucu ilk istekte yeniden arar.')
    accounts.save_weather(ctx.dir, section)
    where = f' ({section["lat"]}, {section["lon"]})' if 'lat' in section else ''
    ctx.say(f'Hava durumu yeri kaydedildi: {args.place}{where}. Open-Meteo\'ya yalnız bu yerin koordinatı gider.')
    return 0


def cmd_shop(args, ctx):
    """Sesle siparişin mağazası ve teslimat adresi (§4.18). Kart ve parola sorulmaz, saklanmaz."""
    base.ensure_private_dir(ctx.dir)
    path = ctx.dir / shop_order.ADDRESS_FILE
    old = base.load_config(ctx.dir).get('shop') or {}
    new = {'name': args.name, 'url': args.url, **({'search': args.search} if args.search else {})}
    section = {'sites': [new, *(s for s in old.get('sites', ()) if s.get('name') != args.name)],
               'max_total': args.max_total or old.get('max_total', shop_order.MAX_TOTAL)}
    shop_order.read_config(section)
    if not (args.keep_address and path.exists()):
        ctx.say('Teslimat adresi (yalnız bu bilgisayarda, 0600 dosyada durur). Kart numarası, parola ve T.C. kimlik numarası sorulmaz.')
        address = {key: input(f'{label}: ').strip() for key, label in shop_order.ADDRESS_KEYS.items()}
        bad = shop_order.check_address(address)
        if bad:
            ctx.say('Kaydedilmedi. Eksik ya da yanlış: ' + ', '.join(shop_order.ADDRESS_KEYS[k] for k in bad))
            return 2
        shop_order.write_private(path, address)
    base.update_config(ctx.dir, 'shop', section, merge=False)
    ctx.say(f'Mağaza kaydedildi: {args.name}. Bir siparişin üst sınırı {section["max_total"]:g} lira. '
            'Üyelik gerekiyorsa mağazaya bir kez sen gir: connect_accounts.py shop-login --name "' + args.name + '"')
    return 0


def cmd_shop_login(args, ctx):
    """REHBER'in ayrı Firefox'unu mağazada açar; girişi kullanıcı yapar, parola REHBER'e verilmez."""
    tool = connectors.load_connectors(ctx.dir, 'shop').get('shop')
    site = next((s for s in tool.sites if s['name'] == args.name or not args.name), None) if tool else None
    if site is None:
        ctx.say('Bu adla kurulu bir mağaza yok (connect_accounts.py status).')
        return 2
    tool.browser.headless = False
    tool.browser.start().goto(site['url'])
    input('Açılan pencerede mağazaya gir (parolanı yalnız mağazanın sayfasına yaz), bitince burada Enter\'a bas. ')
    tool.close()
    return 0


def cmd_status(_args, ctx):
    mode = ''
    try:
        mode = f' (izin {stat.S_IMODE(ctx.dir.stat().st_mode):o})'
    except OSError:
        mode = ' (henüz yok)'
    ctx.say(f'Yapılandırma klasörü: {ctx.dir}{mode}')
    try:
        base.check_private_dir(ctx.dir)
    except base.ConnectorError:
        ctx.say('Uyarı: bu klasör başkalarına açık; bağlayıcılar kapalı kalır. Yalnız sana ait yeni bir klasör seç '
                '(--dir ya da REHBER_CONNECTOR_DIR) ya da kendi klasörünse: chmod 700.')
    ready = []
    for row in status_report(ctx.dir):
        name = NAMES_TR[row['service']]
        if row['ready']:
            ready.append(row['service'])
            ctx.say(f'- {name}: hazır ({row["backend"]})')
        else:
            detail = f' ({row["detail"]})' if row['detail'] and row['backend'] else ''
            ctx.say(f'- {name}: bağlı değil{detail}')
    if ready:
        ctx.say(f'Sunucuda açmak için: REHBER_CONNECTORS={",".join(ready)} REHBER_CONNECTOR_DIR={ctx.dir}')
    return 0


def cmd_revoke(args, ctx):
    revoked = accounts.revoke(ctx.dir, args.which, http=ctx.http, forget_client=args.forget_client)
    if args.which == 'google':
        ctx.say('Google izni iptal edildi ve belirteç silindi.' if revoked else
                'Yerel belirteç silindi; Google\'a ulaşılamadı. '
                'İzni myaccount.google.com/permissions adresinden kaldır.')
        return 0
    if args.which == 'imap':
        ctx.say('E-posta şifresi ve ayarı silindi. Uygulama şifresini e-posta sağlayıcında da iptal et.')
        return 0
    if args.which == 'caldav':
        ctx.say('Takvim şifresi ve ayarı silindi. Uygulama şifresini takvim sağlayıcında da iptal et.')
        return 0
    if args.which == 'shop':
        ctx.say('Mağaza ayarı ve teslimat adresi silindi. Tarayıcı profili ve sipariş listesi duruyor: ' + str(ctx.dir / 'alisveris'))
        return 0
    ctx.say('Hava durumu yeri silindi.')
    return 0


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--dir', help='yapılandırma klasörü (varsayılan $REHBER_CONNECTOR_DIR ya da '
                                  '~/.local/share/rehber-baglanti)')
    sub = ap.add_subparsers(dest='command', required=True)

    google = sub.add_parser('google', help='Gmail + Takvim + Kişiler (tarayıcıda Google onayı)')
    google.add_argument('--client-secret', help='Google Cloud\'dan indirilen client_secret*.json (Masaüstü uygulaması)')
    google.add_argument('--services', default='mail,calendar,contacts', help='Google\'a bağlanacaklar')
    google.add_argument('--no-browser', action='store_true', help='tarayıcıyı açma, adresi yalnız yazdır')
    google.add_argument('--timeout', type=int, default=google_oauth.CONSENT_TIMEOUT_S, help='onay için saniye')
    google.set_defaults(func=cmd_google)

    imap = sub.add_parser('imap', help='IMAP/SMTP e-posta (uygulama şifresiyle)')
    imap.add_argument('--host', required=True)
    imap.add_argument('--user', required=True)
    imap.add_argument('--password-file', help='şifrenin ilk satırda olduğu dosya; verilmezse sorulur')
    imap.add_argument('--port', type=int, default=993)
    imap.add_argument('--smtp-host', help='varsayılan: imap.X → smtp.X')
    imap.add_argument('--smtp-port', type=int, help='varsayılan 465 (SSL) ya da --smtp-starttls ile 587')
    imap.add_argument('--smtp-starttls', action='store_true')
    imap.add_argument('--smtp-user', help='SMTP kullanıcı adı IMAP\'tekinden farklıysa')
    imap.add_argument('--from-addr', help='gönderen adresi (varsayılan kullanıcı adı)')
    imap.add_argument('--archive-folder', help='arşiv klasörü; "" = taşıma, bayrak koy (varsayılan: sunucunun '
                                               'arşiv klasörü ya da Archive)')
    imap.add_argument('--trash-folder', help='çöp klasörü (varsayılan: sunucunun çöp klasörü ya da Trash)')
    imap.add_argument('--sent-folder', help='gönderilen iletinin kopyası buraya eklenir (varsayılan: eklenmez)')
    imap.add_argument('--no-check', action='store_true', help='bağlantıyı deneme')
    imap.set_defaults(func=cmd_imap)

    caldav = sub.add_parser('caldav', help='CalDAV takvim (Nextcloud, Radicale, Fastmail, iCloud …)')
    caldav.add_argument('--url', required=True, help='takvim koleksiyonunun adresi (https)')
    caldav.add_argument('--user', required=True)
    caldav.add_argument('--password-file', help='şifrenin ilk satırda olduğu dosya; verilmezse sorulur')
    caldav.add_argument('--no-check', action='store_true', help='bağlantıyı deneme')
    caldav.set_defaults(func=cmd_caldav)

    weather = sub.add_parser('weather', help='hava durumu yeri (Open-Meteo, anahtarsız)')
    weather.add_argument('--place', required=True)
    weather.add_argument('--lat', type=float)
    weather.add_argument('--lon', type=float)
    weather.add_argument('--no-geocode', action='store_true', help='koordinatı şimdi arama')
    weather.set_defaults(func=cmd_weather)

    shop = sub.add_parser('shop', help='sesle sipariş: mağaza ve teslimat adresi (kart ve parola sorulmaz)')
    shop.add_argument('--name', required=True, help='mağazanın söylenen adı')
    shop.add_argument('--url', required=True, help='mağazanın https adresi')
    shop.add_argument('--search', help='arama adresi, ör. https://.../ara?q={q} (verilmezse arama kutusunu kendi bulur)')
    shop.add_argument('--max-total', type=float, help=f'bir siparişin üst sınırı, lira (varsayılan {shop_order.MAX_TOTAL:g})')
    shop.add_argument('--keep-address', action='store_true', help='kayıtlı teslimat adresini yeniden sorma')
    shop.set_defaults(func=cmd_shop)

    login = sub.add_parser('shop-login', help='REHBER\'in ayrı Firefox\'unu aç; mağazaya kullanıcı kendisi girer')
    login.add_argument('--name', default='')
    login.set_defaults(func=cmd_shop_login)

    status = sub.add_parser('status', help='hangi bağlantılar hazır (gizli bilgi gösterilmez)')
    status.set_defaults(func=cmd_status)

    revoke = sub.add_parser('revoke', help='bağlantıyı kaldır')
    revoke.add_argument('which', choices=('google', 'imap', 'caldav', 'weather', 'shop'))
    revoke.add_argument('--forget-client', action='store_true', help='Google istemci dosyasını da sil')
    revoke.set_defaults(func=cmd_revoke)
    return ap


def main(argv=None, out=None, http=None, open_browser=None, ask_secret=getpass.getpass):
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    ctx = _Context(args, out, http, open_browser, ask_secret)
    try:
        return args.func(args, ctx)
    except base.ConnectorError as error:
        return _fail(ctx, error)
    except ValueError as error:  # connectors.json'a gizli alan yazma girişimi vb.
        ctx.say(f'Olmadı: {error}')
        return 2


if __name__ == '__main__':
    sys.exit(main())
