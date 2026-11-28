# Release dizini

Son envanter: 28 Kasım 2026.

| Grup | Yaklaşık adet | Not |
|---|---:|---|
| Sürüm klasörleri (`v03`–`v11`) | 9 | Sürüm bazlı rapor ve denetimler |
| `firmware/` | 20+ hedef | Derlenmiş firmware/APK çıktıları |
| `reports/` | 14 dosya | Toplu test/ERC/DRC/lint raporları |
| `licenses/` | — | Üçüncü taraf lisansları |
| `rehber-*.zip` | 120 | Araştırma/inceleme paketleri |
| `rehber-*.json` / `*-denetimi.json` | 61 | Paket doğrulama kayıtları |
| `rehber-debug.apk` | 1 | Geliştirme imzalı APK |

Kesin dosya listesi için:

```sh
find release -maxdepth 1 -type f -printf '%f\n' | sort
find release/firmware -maxdepth 2 -type d | sort
```

Bu dosya elle bakımı yapılan bir özettir; paket üretildikçe güncellenmelidir.
