# Donanım

REHBER'in KiCad projeleri, üretim çıktıları ve donanım araştırmaları bu klasördedir.

## Sürüm haritası

| Klasör | İçerik | Durum |
|---|---|---|
| `v02/` | v0.2 ana kart + GNSS kartı; eski kök tasarım | Tarihsel |
| `v03/` | Kamera, LTE/eSIM ve sesli v0.3 adayı | Tarihsel |
| `v04/` | v0.4 kasa/kordon electronics | Tarihsel |
| `v05/` | v0.5 ve v0.5.1 küçültülmüş elektronik | Tarihsel |
| `v08/` | 41 × 35 × 10,7 mm hedefi | Tarihsel |
| `v09/` | v0.9 yerleşim | Tarihsel |
| `v10/` | v0.10 kontrol/elektrik/güç + 239 araştırma konusu | Araştırma hattı |
| `v11/` | v0.11 fit PCB | Son fit adayı |
| `v12-hissedilmez/` | v84 gövdesi, Rev A (Wi-Fi/BLE): yer ve güç bütçesi, bacak haritası, malzeme listesi, KiCad şeması, izli sığma denemesi | Taslak şema ERC 0 hata; sığma denemesi DRC 0 hata (beş kılıf geçici); üretilecek kart ve ölçüm yok |
| `v13-modullu/` | Hazır modüllü (XIAO ESP32-S3 Sense), **sunulacak**, suya dayanıklı olması hedeflenen saat ve şarj istasyonu: fiyat, yol uyarısı ve menü okuma (`BAKIS.md`), su dayanımı hesabı, parça dizme, kasa ve kamera kapağı çizimi (`kasa/`), istasyon | Hesapta 10.210–14.851 TL; parça alınmadı, basılmadı, su deneyi ve ölçüm yok |
| `v14-anakart/` | Sunulacak saatten sonraki adım: tek kart, köşede eğik kamera, konum alıcısı ve nabız kartı | Kartların ve kasanın çizimi, üretim dosyaları hazır; hiçbiri üretilmedi. Hesapta beşli yapımda saat başına ≈16.000 TL |

`current-requirements.json` canlı gereksinim dosyasıdır; sürüm klasörlerinden bağımsız tutulur.

## Güncel durum

- **PoC hattı:** mekanik v82 (mikrofonlu fark v85), ESP32-CAM, Android 0.4/0.5. Montaj ya da ölçüm kaydı yok.
- **Normal hedef:** mekanik v84-hissedilmez: bileğe oturan eğik gövde, 35 mm önkol boyu, ortada 9,5 mm. Kartı henüz yok. Önceki 47 × 41 × 9,85 mm hedefi (v64/v66) 28 Kasım raporundaki açık hatalarla tarihsel kaldı.
- **Gelişmiş hat:** v0.11 fit PCB ve v0.10 araştırma konuları; tam elektronik sığma, yönlendirme ve fiziksel doğrulama tamamlanmadı.

## Araştırma indeksi

`v10/research/INDEX.md`, 239 konuyu STM32U575, nRF9151, kamera, servo, güç, eSIM, sağlık, ses, yerleşim ve PoC/maliyet başlıklarına ayırır.

## Doğrulama sınırı

ERC/DRC, netlist, yerleşim ve üretim denetimleri yalnızca yazılım/CAD kanıtıdır. Gerçek PCB üretimi, lehimleme, RF/ısıl ölçüm, sızdırmazlık, düşme ve saha testi yapılmadı.
