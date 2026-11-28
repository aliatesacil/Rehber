# Klasör taşıma haritası

Bu klasör, 28 Kasım 2026 düzenlemesinde klasörlerin ve dosya gruplarının nereden nereye gittiğini gösterir.

- **Taşıma öncesi:** commit `f4eee26` / etiket `pre-reorg-2026-11-28`
- **Taşıma sonrası:** commit `8ff240c` / etiket `post-reorg-2026-11-28`
- **Makine-okunur liste:** [klasor-tasima-haritasi.csv](klasor-tasima-haritasi.csv)

## Özet

| Eski | Yeni | İşlem |
|---|---|---|
| `android/` | `archive/android-esp32-0.4/` | Arşiv |
| `android prototip/` | `apps/android/` | Taşındı |
| `android-u575-private/` | `apps/android-u575-private-delivery/` | Taşındı |
| `service/` | `services/ocr/` | Taşındı |
| `firmware/RehberV10` | `firmware/esp32/RehberV10` | Taşındı |
| `firmware/RehberV11*` | `firmware/esp32/RehberV11*` | Taşındı |
| `firmware/RehberKamera` | `firmware/esp32/RehberKamera` | Taşındı |
| `firmware/RehberBileklik*` | `firmware/nrf52/RehberBileklik*` | Taşındı |
| `firmware/nordic/` | `firmware/nrf91/` | Taşındı |
| `firmware/stm32/` | `firmware/stm32u575/` | Taşındı |
| `firmware/build/` | `artifacts/legacy/firmware-build/` | Git dışına alındı |
| `tests/<hedef>_*` | `tests/{stm32u575,nrf,esp32,app,media,integration,poc}/` | Gruplandı |
| `tests/*_stubs/` | `tests/stubs/<ad>/` | Gruplandı |
| `scripts/*` | `scripts/{hardware,mechanical,firmware,release,tests,common,android}/` | Gruplandı |
| `hardware/*.kicad_*`, `hardware/gnss/` | `hardware/v02/` | Taşındı |
| `docs/V03–V11.md` | `docs/versions/` | Taşındı |
| `docs/HATA_*`, `docs/NORMAL_*` | `docs/incidents/` | Taşındı |
| `docs/KURULUM.md` | `docs/guides/` | Taşındı |
| `docs/PROTOKOL/ESIM/GPS` | `docs/architecture/` | Taşındı |
| `docs/DOGRULAMA.md` | `docs/verification/` | Taşındı |
| `docs/KAYNAKLAR.md` | `docs/references/` | Taşındı |
| `docs/KASA_*` | `docs/mechanical/` | Taşındı |
| `docs/routes/` | `docs/examples/routes/` | Taşındı |
| `kicad/9.0/` | — | Silindi (yerel config) |

## Yerinde kalanlar

Bilinçli olarak taşınmadı:

- `hardware/v03/` … `hardware/v11/` — sürüm kimlikleri.
- `hardware/v10/research/` — 239 konu; 1.800'den fazla script referansı.
- `mechanical/v04/` … `v82/` — 71 sürüm klasörü.
- `release/` — üretilmiş çıktı; yalnızca README/INDEX eklendi.
- `.tools/` — git dışı yerel araç zinciri.

Bu klasörlerin üzerine `README.md`/`INDEX.md` ve durum bilgisi eklendi.

## Scriptlerde tam eşleme

1.381 scriptin dosya bazlı tam eşlemesi:

- `scripts/script_paths.py` — `SCRIPT_BUCKETS` sözlüğü
- `scripts/INDEX.md` — okunabilir liste

Script çağrıları `_script_path("ad.py")` ile çözülür; eski düz yollar artık kullanılmaz.

## Testlerde tam eşleme

Test dosyaları hedefe göre gruplandı. Ortak stub'lar `tests/stubs/` altına, genel stub'lar `tests/stubs/generic/` altına alındı. Test include'ları `../../firmware/...` biçimine güncellendi.

## Klasör amaçları

Her ana klasörde o klasörün ne için kullanıldığını anlatan bir `README.md` vardır. `stl/`, `preview/`, `checks/`, `build/` gibi üretilmiş alt klasörler ayrı README taşımaz; amaçları bağlı oldukları üst klasörün README dosyasında açıklanır.
