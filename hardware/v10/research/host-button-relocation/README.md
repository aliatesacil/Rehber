# v56 — Düğmeleri güç kartının altından taşıma

Tarih: 1 Kasım 2026

**Durum:** READ düğmesi (SW201) için ana kartta tek bir geçerli konum bulundu ve v56 adayına uygulandı. SW1 (ship/wake) için ne ana kartta ne güç kartında mevcut parçaları feda etmeden yer var; karar bekliyor. Kasa iticisi ve açıklığı tasarlanmadı. Fiziksel test yapılmadı.

## Aday tarama

[Tarama betiği](../../../../scripts/hardware/screen_host_button_relocation_v56.py), ana kart F yüzünde 0,25 mm ızgarada her düğme pozunu dener. Bir pozun geçmesi için:

- Native courtyard ana kart kenarının 0,3 mm içinde kalmalı.
- Kalan ana kart parçalarıyla ve footprint yasak bölgeleriyle (kamera levhası, sol üst bölge) çakışmamalı. Güç kartına gidecek 30 parça hesaba katılmaz.
- Güç kartı dış hattına 1,0 mm'den fazla uzak olmalı.
- İtici sütunu (XY ± yarı genişlik, Z 2,6–9,85) batarya/tepsi, sağlık kartı, servo, kavrama süpürmeleri, Hall kartı, dik eSIM, birleşik eSIM/güç kartı, eski flex, v54 güç kartı ve LS401 ile kesişmemeli. Kamera sürekli süpürmesine en az 0,3 mm mesafe olmalı.

| İtici yarı genişliği | SW201 (EVPBB) | SW1 (B3U) | Çıktı |
|---|---|---|---|
| ±1,0 mm | 0 | 0 | [button-screen-1p0.json](button-screen-1p0.json) |
| ±0,6 mm | 2 (28,5 / 19,5 ve 28,5 / 19,25; 90°) | 0 | [button-screen-0p6.json](button-screen-0p6.json) |

Kamera levhası ve sol üst yasak bölge dışında kalan F alanının neredeyse tamamı batarya, servo veya kavrama süpürmesinin altında. Daha önce düğme iticisinin hiçbir yerde doğrulanmadığı da böylece ortaya çıktı ([EVPBB kaydı](../tactile-evpbb-candidate/README.md): "kasa CAD'inde bu itici henüz uygulanmadı").

## SW201 → (28,5 / 19,5): v56 ana kart adayı

[Yerleşim betiği](../../../../scripts/hardware/place_host_button_v56.py) → [KiCad projesi](host/rehber-v56-read-button.kicad_pro), [host-check.json](host-check.json).

- Yalnız SW201 taşındı (20,0 / 36,25 → 28,5 / 19,5, aynı 90° yön). Pad UUID'leri ve ağları değişmedi; GND dolguları yenilendi.
- READ ve STOP (SW202, 25,2 / 19,0) artık yan yana, merkezleri 3,3 mm aralıklı. ±0,6 mm itici kamera süpürmesine en az 1,78 mm uzakta.
- Aynı kicad-cli ile karşılaştırma: DRC 334 → 344, bağlantısız 499 → 499, şema eşleşmesi 0 → 0.
- **Yeni 10 ihlalin hepsi R6 ile.** R6 (100 Ω, CHARGE_ALLOW → CHG_GATE) güç kartına taşınacak 30 parçadan biri ve v56 ana kartta hâlâ yerinde. 30 parça ana karttan kaldırılana kadar bu konum temiz değildir.

## SW1 güç kartında mı?

[Planlayıcı](../../../../scripts/hardware/plan_elevated_power_card_v56.py): SW1 F yüzünde zorunlu, diğer parçalar isteğe bağlı. CHG_QON yalnız SW1–U1 arasında olduğundan kart içinde kalır; kartlar arası hat 14 → 13 olur. Kart üstündeki kasa tavanı Z 9,25 mm.

| Senaryo | Yerleşen | Dışarıda | Çıktı |
|---|---|---|---|
| B3U-1000P (gövde 1,2 + uç 0,4 mm) | 28 / 31 | 3 kapasitör | [card-SW1-b3u.json](card-SW1-b3u.json) |
| EVPBB boyutunda rezerv | 30 / 31 | 1 kapasitör | [card-SW1-evpbb.json](card-SW1-evpbb.json) |

Hangi kapasitörlerin dışarıda kaldığı eşdeğer çözümler arasında değişir; sayılar değişmez.

## SW1 gerçekten gerekli mi?

BQ25628 datasheet'i (TI SLUSEG4C, §8.3.9.2) sevkiyat modundan iki çıkış yolu verir: QON'un tSM_EXIT kadar düşük çekilmesi **veya adaptör takılması (VBUS > VVBUS_UVLOZ)**. Yani cihaz şarja takılınca uyanır. QON'un tek ek işlevi, 9–14,5 s basılı tutularak tam güç sıfırlaması yapmaktır. Bu işlev bir servis pedi veya gömük bir delikle de sağlanabilir.

Seçenekler:

1. **SW1'i kullanıcı düğmesi olmaktan çıkarmak:** QON servis pedi / gömük sıfırlama. Uyanma şarjla olur. Kullanıcının sevkiyat modundan çıkmak için şarja takması gerekir.
2. **SW1'i EVPBB boyutunda güç kartına almak:** Bir kapasitörün daha küçük pakete inmesi gerekir. EVPBB'nin 10 µA en az yükü ile QON iç çekmesinin (250 kΩ / 5 V ≈ 20 µA) uyumu doğrulanmalı.
3. **B3U'yu güç kartına almak:** Üç kapasitörün daraltılması gerekir.
