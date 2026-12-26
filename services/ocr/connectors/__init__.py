"""Hesap bağlayıcıları: e-posta, takvim, kişiler, hava durumu (TELEFONSUZ_AJAN.md §4.14).

Model yine yerel Gemma'dır; burada yalnız kullanıcının kendi hizmetinden (Google ya da IMAP/SMTP, CalDAV,
Open-Meteo) istenen veri çekilir ve istenen değişiklik yapılır. Yalnız standart kütüphane.

    from connectors import load_connectors, MailQuery
    found = load_connectors(enabled=('mail', 'weather'))   # yalnız yapılandırılmış olanlar
    found['mail'].list(MailQuery(unread_only=True, limit=3))

Bağlantıyı kullanıcı kurar: `scripts/hardware/connect_accounts.py` (google / imap / caldav / weather / status / revoke).
Yapılandırma klasörü `REHBER_CONNECTOR_DIR` (varsayılan `~/.local/share/rehber-baglanti`, 0700); açılacaklar
`REHBER_CONNECTORS` (`enabled_from_env`). Hatalar `ConnectorError` (`kind`, `speech`).
"""
from .base import (
    KINDS,
    SERVICES,
    Calendar,
    ConnectorError,
    Contact,
    Contacts,
    Event,
    Mail,
    MailMessage,
    MailQuery,
    Weather,
    default_config_dir,
    enabled_from_env,
)
from .loader import load_connectors, status_report

__all__ = [
    'KINDS', 'SERVICES', 'Calendar', 'ConnectorError', 'Contact', 'Contacts', 'Event', 'Mail', 'MailMessage',
    'MailQuery', 'Weather', 'default_config_dir', 'enabled_from_env', 'load_connectors', 'status_report',
]
