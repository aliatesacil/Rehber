# Çalışma düzeni

Yeni dosya ve klasörler aşağıdaki kurallara göre yerleştirilir.

## Genel

- Kök yalnızca giriş dosyaları (`README.md`, `VERSIONS.md`, `CHANGELOG.md`, `.gitignore`, `.gitattributes`) ve üst düzey klasörleri tutar.
- Kod ve klasör adları İngilizce/ASCII; doküman içeriği Türkçe olabilir.
- Üretilmiş çıktı (`release/`, `.tools/`, `**/build/`, `**/.gradle/`, `mechanical/*/checks/`) kaynak ağacına karıştırılmaz.
- Bir klasöre giren kişi için `README.md` veya `INDEX.md` bulunur.

## Doküman

| Tür | Yer | Ad |
|---|---|---|
| Kurulum/derleme | `docs/guides/` | `KONU.md` |
| Mimari/protokol | `docs/architecture/` | `KONU.md` |
| Doğrulama | `docs/verification/` | `KONU.md` |
| Tarihli hata/denetim | `docs/incidents/` | `YYYY-AA-GG-konu.md` |
| Sürüm belgesi | `docs/versions/` | `VXX.md` |
| TÜBİTAK | `docs/tubitak-2204a/` | mevcut adlandırma |
| Kaynak/atıf | `docs/references/` | `KONU.md` |

Yeni bir tarihli rapor eski raporun üzerine yazılmaz; yeni dosya açılır ve eski dosyaya bağlantı verilir.

## Firmware

- Hedef MCU klasörü: `firmware/{esp32,nrf52,nrf91,stm32u575}/`.
- Ortak başlık: konuya göre `firmware/{health,haptics,mechanics,protocol,sensors,system,poc}/`.
- `stm32u575/<hedef>/` derinliği korunur; ortak başlıklar `../../health` gibi göreli include edilir.
- Yeni hedef `firmware/README.md` matrisine eklenir.

## Test

- `tests/stm32u575/`, `tests/nrf/`, `tests/esp32/`, `tests/app/`, `tests/media/`, `tests/integration/`, `tests/poc/`, `tests/service/`, `tests/placement/`.
- Stub'lar `tests/stubs/<hedef>_stubs/`; genel stub'lar `tests/stubs/generic/`.
- Test dosyası `../../firmware/...` biçiminde firmware kaynağına bağlanır.
- Yeni test `tests/README.md` tablosuna eklenir.

## Script

- Kategori: `scripts/{hardware,mechanical,firmware,release,tests,common,android}/`.
- Yeni script adı `scripts/script_paths.py` içindeki `SCRIPT_BUCKETS` sözlüğüne eklenir.
- Script kökü `Path(__file__).resolve().parents[2]` ile bulunur; başka scriptleri `_script_path("ad.py")` ile çözer.
- `scripts/env.sh` ve `scripts/check.sh` kökte kalır.
- Üretilen çıktı `hardware/v10/research/<konu>/`, `mechanical/vXX-.../` veya `release/` altına yazılır.

## Donanım / mekanik sürüm

- Yeni donanım sürümü `hardware/vXX/`; mevcut sürüm klasörü değiştirilmez.
- Yeni mekanik sürüm `mechanical/vXX-konu/`; `mechanical/README.md` indeksine eklenir.
- Sürüm kimliği (`vXX`) başka eksenle karıştırılmaz; yeni adlarda `hw-`, `mech-`, `fw-`, `app-` öneki kullanılır.

## Commit

- Büyük taşıma/refactor ile içerik değişikliği aynı commit'e konmaz.
- Taşımadan sonra `python3 tools/check_links.py`, `python3 -m compileall` ve ilgili testler çalıştırılır.
- `release/` ve `.tools/` commit edilmez.
