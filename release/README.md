# Release çıktıları

Bu klasör **üretilmiş** paketleri, derlenmiş firmware/APK dosyalarını ve denetim raporlarını tutar. Kaynak ağacı gibi düzenlenmez; içerik scriptler tarafından yeniden üretilir.

## Bölümler

| Yol | İçerik |
|---|---|
| `v03/` … `v11/` | Sürüm bazlı denetim ve rapor kopyaları |
| `firmware/` | Derlenmiş HEX/ELF/BIN ve Android APK çıktıları |
| `reports/` | Toplu ERC/DRC, derleme, test ve lint raporları |
| `licenses/` | Üçüncü taraf lisans metinleri |
| `rehber-*.zip` | Araştırma/inceleme paketleri |
| `*-denetimi.json`, `*-check.json` | Paket doğrulama kayıtları |
| `rehber-debug.apk` | Geliştirme imzalı Android APK |

## İlkeler

- `release/` git tarafından izlenmez; yalnızca bu README ve `INDEX.md` izlenir.
- Paket adları ve sürüm kimlikleri korunur; yeni çıktı yeni ad alır.
- Eski bir paketi silmeden önce `release/INDEX.md` ve ilgili README'deki bağlantı kontrol edilir.
- Üretim çıktısı ile kaynak karıştırılmaz; kaynak `hardware/`, `mechanical/`, `firmware/`, `apps/` ve `scripts/` altındadır.

## Yeniden üretme

Paketlerin çoğu `scripts/release/` altındaki `package_*.py` scriptleriyle üretilir. Örnek:

```sh
python3 scripts/release/package_release.py
```

Her paketin kendi README'si ve doğrulama JSON'u vardır; komut ve kapsam için onlara bakın.
