# Hareketli kapakta kamera yakalama, ana karta seri JPEG aktarımı

**Araştırmaya değer mimari; henüz uygulanmadı.** Kamera bloğunu hareketli kapağa taşımak, hem çok iletkenli dinamik bağlantıyı hem ana kart alanını etkileyebilir. Seri köprü işlemcisi, ek devreleri ve hareketli kartın tam yerleşimi henüz seçilmedi/doğrulanmadı.

## Güncel devreden ölçülen sınır

v25 netlistindeki kamera sayfaları46referans içerir. Bu kümenin sabit ana devreyle **21 ayrı ağı** kesilir. Pasif kabloyla taşınırsa21 ağın tamamı gerekir; dört hatlı bağlantı ancak aktif yakalama/seri köprüyle mümkün olabilir.

Bütün358parçalı devrenin devralınmış alt-kart gerekli alan açığı296,601428mm². Kamera46referansı alt karttan taşımayı varsayan hesapta açık80,789932mm² olur. Önceki100üst direnç ile kamera grubu **18referansta örtüşür**; bunlara çift alan kredisi verilmedi. Yalnız kalan82üst direnç de bedelsiz taşınmış kabul edilirse modelde35,093720mm² iyimser pay oluşur.

82üst direnç kamera seri bağlantısına dahil değildir; ayrı sabit üst banka gidişleri ve bütün bağlantı/geri dönüş maliyetleri çözülmelidir.

Bu bir yerleşim veya üretilebilirlik kanıtı değildir. Yeni köprü/güç/izolasyon/bağlantı/üst kart maliyetleri yok sayıldı; hareketli kartın yeterli alanı ve yükseklikleri çözülmedi. Eski kamera/FPC sabit rezervleri bu hesapta silinmedi. Nabız/SpO₂ ve diğer işlevler kaldırılmadı; hiçbir native parça taşınmadı.

## İşlevsel öneri

```mermaid
flowchart LR
  Main["Sabit STM32: servo güvenliği, GNSS/eSIM, sağlık"]
  Bridge["Hareketli kapak: kamera köprüsü adayı"]
  Cam["OV3660 ve yerel kamera güçleri"]
  Main -. "anahtarlanan güç + GND + UART TX/RX" .-> Bridge
  Bridge --- Cam
```

Köprü adayı **ESP32-S3-PICO-1-N8R2**:8MBflash/2MBPSRAM ve kamera/UART çevrebirimleri bulunan SiP. [Espressif v1.2](https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf). Önceki repo incelemesindeki footprint doğrudan onaylanmış landpattern değildir; bu yeni işlev için kullanılmış sayılmaz. Radyo bu öneri için gerekli değildir; güç/EMC/firmware denetimi yine gerekir.

AnaSTM32'nin PB6/A13 ve PB7/B12 uçları güncel kartta kamera D5/VSYNC taşır. [ST DS13737 Rev10, Tablo27](https://www.st.com/resource/en/datasheet/stm32u575vg.pdf), bunlarda AF7 USART1 TX/RX işlevini doğrular. Bu yalnız pin adayıdır: mevcut DCMI startup'ı aynı uçları kullanır; UART1 yeniden ataması ve sürücüsü uygulanmadı. Servo güvenliği ve modem servisi sabit ana işlemcide kalır.

4işlevsel iletken: anahtarlanan güç, GND, iki UART yönü. Gerçek dönüş/ek toprak/koruma/flow-control gereksinimleri iletken sayısını artırabilir.2Mbaud8N1 ile512KiB verinin **ideal alt aktarım süresi2,62144s**; çerçeve/ACK/gecikme dahil değil, ölçülmüş hız değildir.

`interface-proposal.json` gereken frame-ticket/offset/sequence/CRC/credit/iptal ve güç kapatırken geri beslemeyi önleme koşullarını listeler. Bunlar protokol veya donanım olarak henüz bağlı değildir. Ek işlemcinin enerji, ısı ve kütle bedeli ölçülmedi; pil ömrü iyileştiği iddia edilmez.

Hedef gövde ve kordon koşulları aynıdır. Az iletken, otomatik olarak dayanıklı bir kablo değildir; gerçek kablo/yarıçap/çevrim ve tutucu seçimi yine zorunludur. Gerçek kamera modülü ve PCB/kalibrasyon/kuvvet/60g/tüm sığma açık kalır.

Hesap: `python3 scripts/hardware/screen_camera_serial_architecture.py`; girdiler güncel netlist ve dondurulmuş gerekli-alan modelidir. Tablo bir koordinat araması değildir.
