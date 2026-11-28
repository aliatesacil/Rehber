# v54 — Yükseltilmiş güç kartı (30 parça, bağımsız yerleşim prototipi)

Tarih: 31 Ekim – 1 Kasım 2026

**Durum: yalnız yerleşim prototipi.** Kaynak v53 ana kartı değiştirilmedi; parçalar ana karttan kaldırılmadı, yollar ve gerçek portlar yok. Fiziksel test yapılmadı.

## Ne yapıldı

- [partition-plan.json](partition-plan.json): v53 netlistindeki 284 referans, şarj/dönüştürücü bloğu (30 parça: U1, U2, U501, L1, L2, Q1, 16 kapasitör, 8 direnç) ve ana kart olarak eksiksiz, örtüşmesiz bölündü. Arayüz iki grup: üst mantık/güç (`BB_EN`, `CHARGE_ALLOW`, `CHG_INT`, `CHG_STAT`, `MOTOR_3V0`, `PRE_3V8`, `PWR_SCL/SDA`, `SYS`, `GND`) ve yerel şarj/uyanma (`CHARGE_5V`, `CHG_QON`, `BAT_PACK`, `BAT_NTC`, `GND`). J1/J2/SW1 ve üst yük dekuplajı/pull-up'ları (C15, C16, R8, R9, R13) ana kartta kalır.
- [packing-plan.json](packing-plan.json): [plan betiği](../../../../scripts/hardware/plan_elevated_power_card_v54.py) 0,05 mm ızgarada OPTIMAL çözüm verdi. Kart 20,8 × 8,05 mm (XY 2,0–22,8 / 31,35–39,4), 0,6 mm, 4 katman. Gövde datumunda B/F düzlemi Z 7,05 / 7,65 mm. Hoparlör altındaki 15 B-yüzü parça 0,6 mm, F yüzü 1,2 mm yükseklik sınırında (proje kısıtı, üretici onayı değil).
- [Yapım betiği](../../../../scripts/hardware/build_elevated_power_card_v54.py) → [KiCad projesi](card/rehber-v54-elevated-power.kicad_pro). 30 parçanın alanları, FPID, değerleri ve pad UUID/ağ/şekil sözleşmeleri kaynakla birebir. **Native DRC 0; 107 pad, bakır 0, 67 çizilmemiş bağlantı** ([native-check.json](native-check.json), [native-drc.json](native-drc.json)).
- Çıplak kart malzeme taraması ([bare-check.json](bare-check.json), [SCAD](../../../../mechanical/v50-elevated-power-card/bare_card.scad)): arka kenar Y 39 ve 39,4 mm için kasa, batarya/sağlık/servo, hareketli kart ve eski statik flex sorgularının sekizi de boş. Bu dizgisiz çıplak kart taramasıdır, bileşenli montaj sığması değildir.

![F / B yerleşim](preview/elevated-power-card.png)

Sol: F yüzü, sağ: B yüzü (KiCad native SVG). İnce gri dikdörtgenler gelecekteki port zarflarıdır (Dwgs.User), konnektör pad'i değildir.

## Bileşenli 3B kontrol — 1 Kasım 2026

[Kontrol betiği](../../../../scripts/hardware/check_elevated_power_card_v54.py) → [mechanical-check.json](mechanical-check.json), [SCAD](../../../../mechanical/v50-elevated-power-card/elevated_card54.scad). Her parça için native courtyard XY + 0,05 mm ve azami gövde yüksekliği + 0,05 mm kullanıldı. Kart plan pencerelerinde: B 7,01–7,09, F 7,51–7,79 mm.

- **Beş sabit sorgu boş:** kasa, batarya/tepsi/sağlık/servo, hareketli kart ve kavrama süpürmesi, eski statik flex, LS401 hoparlör (Z ≤ 6,14). Kart üstü Z 9,04 mm.
- **Kamera:** 68 prizma × 0–45° sürekli süpürmede en küçük ayrım 0,35 mm.
- **Kaldı:** Kart, ana karttaki **SW201 (READ)** ve **SW1 (ship/wake)** üstten basmalı düğmelerin basma noktalarını kapatıyor. Bu yerleşim mekanik olarak benimsenemez. Düğme sütunlu yeniden yerleşim denemesi için [v55 taraması](../button-column-power-card/README.md).
- Yükseklikler: XGL3512 1,2 mm (Coilcraft seçim kılavuzu); DFE252012F 1,2 mm; TPS63811 0,625 mm. BQ25628 0,8 mm, TPS7A02 0,4 mm ve 0402/0603 kapasitörler paket sınıfına göre ihtiyatlı alındı; MPN çizimleriyle doğrulanmalı.

## Reddedilen denemeler

[attempts/](attempts/) altında her biri kendi plan betiği ve çıktısıyla saklandı: 31 parçalı omurga (çözümsüz), ön/arka port (çözümsüz), sabit ön sıra (çözümsüz / alan yetersiz), bütün güç anahtarları F yüzünde (çözümsüz), tam hoparlör XY yasağı (çözümsüz), serbest arama ve sağ port (zaman aşımı). Çözümsüz sonuç, bütün bölümlemelerin imkânsız olduğunun kanıtı değildir.

## Düzeltme — 1 Kasım 2026

Yapım betiği `Footprint.Duplicate()` sonrası pad UUID'lerini yeniden üretiyordu ve sözleşme kontrolünde duruyordu; footprint/pad UUID'leri artık kaynaktan geri yazılıyor.

## Açık işler

- Kart arası bağlantının gerçek konnektörü/FPC'si ve pad'leri
- 67 bağlantının yollanması, GND düzlemleri, akım/ısı kontrolü
- Şema, ERC ve ana kartla eşleşme; 30 parçanın v53 ana karttan kaldırılması
- 0,6 mm stack'in üretici uygunluğu
- SW201/SW1 basma sütunları (bkz. v55)
- Eski çıplak kart taraması (Z 6,36–7,14) plan öncesine ait; yerini yukarıdaki bileşenli kontrol aldı
