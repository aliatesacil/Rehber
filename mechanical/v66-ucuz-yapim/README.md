# v66 — Ucuz yapımın mekaniğe etkisi

Tarih: 5 Kasım 2026. Maliyet kaydı: [v66 ucuz yapım](../../hardware/v10/research/v66-ucuz-yapim/README.md). CAD: [cheap66.scad](cheap66.scad); [v64](../v64-esp32-host/README.md) mekaniğini `include` ediyor, ona dokunmuyor.

## Jenerik coin ERM — sığma kontrolü

v62'de prototip için "jenerik 3 V coin ERM" seçildi, ama yalnız devir (≥11.000 devir/dk) ve zaman sabiti (≤50 ms) şartı konmuştu, ölçü şartı konmamıştı. v64 CAD'i hâlâ 307-105'in 7,1 × 9,8 × 2,4 mm zarfını ayırıyor.

ERM yuvası X yönünde iki engel arasında: solda kasa duvarı (X 23,0), sağda nRF9151 (X 30,5). Aralarında **7,5 mm** boşluk var.

| Aday | Ölçü (+0,1 mm yapıştırıcı) | Sorgu | Sonuç |
|---|---|---|---|
| Robotistan 10×3 / Direnc.net FIT0774 10×2,7 | Ø10 × 3,0 | 40 | **Çakışıyor:** kasa duvarına 3,94 mm³, nRF9151'e 7,25 mm³ |
| LCSC KOTL C0827 sınıfı | Ø8 × 2,7 | 41 | **Çakışıyor:** nRF9151'e 1,13 mm³, kasaya 0,01 mm³ |
| **LCSC LEADER LCM0720A3134F (C2895081)** | **Ø7 × 2,0** | 44 | **Boş.** Her iki yanda ≈0,45 mm ve 0,05 mm boşluk |

Üç aday da tambur süpürmesine değmiyor (sorgular 42, 43, 45).

**Sonuç:**
- v65 listesinde önerilen Türkiye'den 10 mm coin motorlar **bu kasaya sığmıyor**.
- Prototip ERM'i **Ø7 mm, ≤2,0 mm kalınlıkta** olmalı.
  - Aday: LCM0720A3134F, LCSC'de ≈0,59 $ (modeldeki 0,60 $ ile aynı).
  - Devir şartı (3 V'ta ≥11.000 devir/dk) veri sayfasından doğrulanmadı.
  - DigiKey'deki JYC0720 10.000 devir/dk; şartı karşılamıyor.
- nRF9151 tarafındaki boşluk 0,05 mm. Yapıştırma toleransı için ERM'i 0,2–0,3 mm sola kaydırmak ya da nRF9151'i taşımak gerekebilir. KiCad'de kontrol edilmeli.

Çalıştırma (bu klasörden):
```
openscad -o checks/p44.stl -D probe=44 cheap66.scad
```
Çıktı boşsa OpenSCAD "Current top level object is empty" yazar.

## Henüz modellenmedi

- **Hazır OV3660 24 pinli kamera modülü:** Doğrulanmış çizimi yok. Ölçüsü (kart, mercek tutucusu, FPC) alınınca tambur içindeki kamera zarfı (`camera61`) buna göre değişecek ve sorgu 3/12 yeniden çalıştırılacak.
- **Jenerik IP67 12 × 8 mm hoparlör:** LS401 ile aynı taban ölçüsü. Kalınlığı ve ses çıkışının konumu veri sayfasıyla kontrol edilecek (`speaker53`, sorgu 9).
