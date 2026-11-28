# PICO-1-N8R2 firmware adayı

Bu klasörün derlemesi **3 dB TQFN ses devresi** içindir. 6 dB WLP ses adayı için [ayrı donanım/yazılım eşleşmesini](../../audio-wlp-candidate/README.md) kullanın; ilgili binary `release/firmware/pico1-wlp-audio6` klasöründedir.

ESP32-S3-PICO-1-N8R2 için ayrı **8 MB flash / 2 MB Quad PSRAM** derleme profili. GPIO haritası korunur. Kamera, GNSS, rota/titreşim, LTE ve OCR/ses devreye alma kodları aynı kaynaklardan derlenir. Fiziksel karta yüklenmemiştir; tam yardımcı bileklik uygulaması veya çalışan LTE/OCR zinciri kanıtı değildir.

## Açılış düzeltmesi

Önceki açılış kontrolü yalnız 4 MB flash kabul ediyordu; 8 MB adayda çevre birimlerini etkinleştirmezdi. `BoardMemoryProfile.h`, varsayılan profilde 4 MB, `REHBER_PICO1_N8R2=1` profilinde 8 MB bekler. Her ikisi de başarılı PSRAM başlatması ve tam 2 MB PSRAM ister; yanlış boyutlar kabul edilmez. 24 host senaryosu ve üç geçersiz derleme profili reddi [test raporunda](reports/memory-profile-check.json) kayıtlıdır.

PSRAM kapasitesi `esp_psram_get_size()` ile okunur. Arduino 3.3.2'nin `ESP.getPsramSize()` çağrısı heap kapasitesini sorgular; onu nominal çip kapasitesiyle eşit karşılaştırmak uygun değildir. Kaynaklar: [Arduino 3.3.2 uygulaması](https://github.com/espressif/arduino-esp32/blob/3.3.2/cores/esp32/Esp.cpp), [ESP-IDF 5.5 PSRAM uygulaması](https://github.com/espressif/esp-idf/blob/v5.5/components/esp_psram/system_layer/esp_psram.c). Yereldeki derleme SDK'sının başlığı ve gerçek hedef bağlantısı da denetlendi. Bellek kontrolü geçmezse mevcut açılış davranışı gereği çevre birimleri etkinleştirilmez.

## Derleme ve çıktılar

Proje kökünden:

```bash
python3 scripts/firmware/check_v11_memory_profiles.py
bash scripts/hardware/build_v10_firmware.sh
python3 scripts/firmware/build_v11_pico1_firmware.py
```

Arduino CLI ve sabit `esp32:esp32@3.3.2` kurulumu gerekir. `REHBER_ARDUINO_CLI` ve `REHBER_ARDUINO_CONFIG` yerel araç yollarını seçer. Python ortamı mevcut Espressif araç bağımlılıklarını sağlamalıdır. Hiçbir komut cihaza yazma veya şebeke bağlantısı yapmaz.

PICO-1 çıktıları [release/firmware/pico1-n8r2](../../../../../release/firmware/pico1-n8r2) klasöründedir; 4 MB çıktılar ayrı kalır. Ayrı derleme, mevcut 4 MB dağıtım dosyalarını değiştirmediğini SHA256 ile denetler. Derleme özellikleri, linker sembolleri, kaynak/binary SHA256 değerleri ve esptool görüntü doğrulaması [hedef raporunda](reports/target-build.json) yer alır. Genel paketleme ayrıca PICO-1 binary, ELF ve map dosyalarını bu raporun hash değerleriyle eşleştirir.

FQBN: `esp32:esp32:esp32s3:FlashSize=8M,PSRAM=enabled,FlashMode=qio,PartitionScheme=no_fs,USBMode=hwcdc,CDCOnBoot=cdc`. Ek C++ bayrağı: `-DREHBER_PICO1_N8R2=1`. Yalnız flash menüsünü 8 MB yapmak profil seçimi yerine geçmez. `qio_qspi` SDK ve Quad PSRAM ayarları denetlenir. Arduino'nun bu QIO profili boot görüntüsünde DIO başlığı kullanır; rapor bunu ayrı kaydeder.

Mevcut 4 MB bölüm düzeni bilinçli olarak korunur: rota NVS bölümü `0x3E0000`, boyutu `0x10000`; üstteki 4 MB henüz ayrılmamıştır. Birleşik görüntü 8 MB'dır ve kullanılmayan üst alan `0xFF` içerir. Yeni veri depolama veya OTA işlevi eklenmedi. Bölüm tablosunun değişmemesi, birleşik görüntüyle fiziksel yeniden programlamanın veriyi koruyacağını garanti etmez.

Varsayılan kamera profili OV2640 / 1,3 V çekirdek olarak kalır. Kesin kamera modülü, SiP lehim alanı, kart beslemeleri, PSRAM/flash fiziksel çalışması, antenler, eSIM/IMEI, pil ömrü ve sesli Android kurulumu hâlâ doğrulanmalıdır. N8R8 GPIO33–37 ve PSRAM türü nedeniyle bu donanım/firmware için alternatif değildir.
