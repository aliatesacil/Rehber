# Ana şemaya bağlı sağlık alt devresi

[KiCad projesi](rehber-v13-health.kicad_pro) ana devrenin 310 fiziksel referansını korur ve sağlık alt devresinin 31 kısmi fiziksel sembolünü aynı hiyerarşiye ekler: toplam **341 referans / 37 şema belgesi**. MAX86141, MAX32664C, I²C/MFIO çeviricileri, reset tamponu, ayrı 1,8 V LDO ve PRE_3V8 LED anahtarı bu projede birlikte bağlıdır. **Tamamlanmış BOM veya üretime hazır PCB değildir.** Optik LED/fotodiyotlar ve uyumlu IMU bağlantısı hâlâ dış port taslağıdır.

| Sağlık işlevi | MCU GPIO / ball | Bağlantı |
|---|---|---|
| Reset bırakma | PE7 / H8 | U1505 giriş pin2 |
| MFIO | PE8 / J9 | U1504 3,3 V tarafı pin1 |
| Ortak arayüz enable | PE9 / K8 | U1503 ve U1504 pin6 |
| Logic besleme enable | PE10 / J7 | U1506 pin3 |
| LED anahtarı enable | PE3 / C15 | U1507 B2 |

Bu pinler artık **ana şemada atanmıştır**; önceki sürümdeki boş bağlantı işaretleri kaldırıldı. [GPIO kaydı](GPIO-binding.json) gerçek sembol pin koordinatlarını içerir. Firmware BoardPins.h ve PCB pad-net ataması henüz değiştirilmedi. Örneğin GPIO PE7, ball E7 değildir; doğru ball H8'dir.

Ana PWR_SCL/PWR_SDA ağı sağlık I²C çeviricisinin 3,3 V tarafına bağlıdır; 1,8 V hub ağı ayrı kalır. U1506 girişine MCU_3V3, U1507 girişine mevcut U2'nin PRE_3V8 çıkışı, sağlık toprağına ana GND bağlandı. Kaynak ağ adları gerçek besleme kararlılığı veya yeterli akım kanıtı değildir. Mevcut tek I²C sahibi kullanılmalı; paralel ikinci sürücü açılmamalı.

[Native karşılaştırma](native-check.json), eski **1096 pin–ağ çiftinin** tamamını kontrol etti: yalnız seçilen beş eski NC MCU pini değişti, diğer bütün eski pin–ağlar korundu. Sağlık alt devresinin bütün pin–ağları, parça değerleri ve mevcut footprint alanları korundu. 341 referans benzersizdir; eski parçalar düşürülmedi. Birleşik netlistin kendisi KiCad tarafından dışa aktarıldı.

[KiCad ERC](erc-summary.json): **0 hata / 0 uyarı**. İlk incelemedeki 174 grid ve 40 kütüphane uyarısı giderildi: yeni sağlık sembolleri, onlara bağlı teller/etiketlerle birlikte 1,27 mm grid'e taşındı; gömülü sağlık sembolleri proje içi kütüphanelere de kaydedildi. Ana sayfanın blokları okunabilir A2 düzeninde yeniden yerleştirildi. Root ve MCU görünüşleri incelendi. ERC sonucu gerçek ayak izi/pad doğruluğunu, kaynak PDF pin yönünün görsel çapraz kontrolünü, optik/algoritmayı veya fiziksel güvenliği doğrulamaz.

**Bu klasörde PCB dosyası yoktur.** Eski 310 parçalı PCB, yeni beş MCU ağı ve 31 sağlık referansını henüz içermez; eşleşmeyen bir kart bu projeye güncelmiş gibi kopyalanmadı. [Korunan ana PCB aşaması](../../servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pro) ayrı durur. Yeni sağlık ayak izleri, tüm yerleşim/bağlantılar ve DRC tamamlanmalı. Yeni ERC sonucu eski PCB'nin DRC durumunu değiştirmez.

[Ortak PRE güç yazılımı](../../stm32u575-shared-pre/README.md), sağlık kullanım izni varken modem kapanışında kaynağı tutmayı uygular. Gerçek sağlık HAL/GPIO ve sensör protokol sürücüsü henüz bağlanmadığından varsayılan sağlık isteği reddedilir. Şema atamasının yapılması LED'leri etkinleştirmez. Gerçek rail/gürültü/akım/ısınma, açılış transient'i, LTE ile eşzamanlı yük ve LED optik uyumu açık. [LED güç adayının hesabı ve sınırları](../led-power-pin-draft/README.md) korunur.

Servo, hareketli kamera ve batarya tamamen ana gövdede kalır. Kapalı 47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g hedefi değişmedi. 57,4 g mekanik pilot bütçesi sağlık donanımını içermez. Bütün elektroniklerin sığması, gerçek kütle/pil süresi, ergonomi, sıkışma koruması, tutma/aktarma mekanizması ve dayanıklılık tamamlanmadı. Gerçek sağlık ölçümü veya tıbbi doğruluk iddiası yoktur.

Yeniden üretim: çalışma alanında `python3 scripts/hardware/integrate_wrist_vitals_main.py`, `python3 scripts/hardware/check_wrist_vitals_main.py`, `python3 scripts/hardware/audit_wrist_vitals_main_erc.py`. Bu komutlar önceki ana devre/sağlık aşamaları ve yerel KiCad runtime'ını kullanır. ZIP tüm proje içi sembol/footprint kütüphanelerini içerir; yeni sağlık footprint'leri henüz seçilmemiştir.
