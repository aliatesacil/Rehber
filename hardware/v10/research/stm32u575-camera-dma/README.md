# STM32U575 kamera DMA bileşeni

Güncel gövde hedefi **47 × 41 × 9,85 mm**, tek asimetrik 24 mm kordon ve toka dahil **≤60 g**. Önceki 10,7 mm çalışma korunur. Bu aşama yazılım bileşenidir; tam sığma, ağırlık ve pil ömrü kanıtı değildir.

Yeni [kaynak](../../../../firmware/stm32u575/RehberU575CameraDma/camera_dma_hardware.cpp), STM32U575'in SRAM3 bölgesinde 512 KiB görüntü belleği ve 16 sonlu GPDMA düğümü kullanır. Kamera çerçeve kesmesi aktarım başında açılır; kısa JPEG için bütün belleğin dolması beklenmez. Çerçeve sonunda FIFO boşalması, CAPTURE kapanması ve yazma adresinin kararlılığı denetlenir. DMA durdurma başarısızsa bellek tekrar kullanıma açılmaz. İptal, taşma ve zaman aşımında görüntü yayımlanmaz.

JPEG kontrolü 1600 × 1200, üç bileşenli baseline yapıyı, tabloları ve SOI/EOI sınırlarını denetler. Piksel/entropy çözme, OCR doğruluğu veya gerçek kamera görüntüsü denetimi değildir. 512 KiB'ı dolduran çerçeve taşma olarak reddedilir. Süre sınırları prototip değerleridir: çekim 3 saniye, son aktarım boşaltma 20 ms; sensörle ölçülmedi.

Gerçek ARM hedefi derlendi: **96.836 bayt flash**, SRAM1'de **2.064 bayt `.data` + 8 bayt başlangıç yapıcı tablosu**, **10.024 bayt sıfırlanan BSS**, **576 bayt DMA düğümü**, **4.096 bayt heap/stack rezervi**. SRAM3'teki 524.288 bayt görüntü alanı NOLOAD'dır; her çekim başında temizlenir. ELF/HEX/BIN eşitliği, iki yapıcının main öncesinde çalışması ve kamera/USB kesme vektörleri bağımsız denetlendi.

ASan/UBSan altında **666 JPEG ve aktarım kontrolü**, bunların içinde **12 durum/hata senaryosu** geçti. Donanım etkileri taklit edildi. Gerçek sabitlenmiş ST SDK'sından **19 sabit + 3 ABI alanı**, mevcut KiCad/pin tablosundan **12 kamera bağlantısı** denetlendi. Kaynak ve kanıtların SHA256 değerleri validation.json içinde saklanır.

Uygulama kamera bileşenini başlatır ve poll eder; **çekim isteği vermez**. Çağıran katman önce OV3660 SCCB ayarlarını, beslemeleri, XCLK ve seviye çeviricilerini hazırlamalıdır. Bu işlemler ve READ → kamera → eSIM/OCR → ses bağlantısı bu STM32 hedefinde henüz yapılmadı. TZEN=0 ve veri önbelleği kapalı çalışma sözleşmesi kullanılır; güvenlik seçenekleri burada değiştirilmez. Tam güç/uyku politikası, gerçek sensör/DMA dalga şekli, fiziksel USB/flash/RF/GNSS, ürün USB kimliği ve Türkiye eSIM/IMEI kabulü açık.

PCB bu aşamada değiştirilmedi: **252 parça / ERC 0 / DRC 262 / 499 açık bağlantı**. Son yerleşim araştırması 13 çakışmalıdır ve geçersizdir; KiCad'e uygulanmadı. Üretime hazır kart veya çalışır bütün bileklik iddiası yoktur.

Derleme: `python3 scripts/hardware/build_v11_u575_camera_dma.py`. Çekirdek testi: `.tools/placement-python/bin/python scripts/tests/test_v11_u575_camera_dma.py`. Bağımsız kontroller: `python3 scripts/hardware/check_v11_u575_camera_native.py` ve `python3 scripts/hardware/check_v11_u575_camera_registers.py`.

ST'nin [AN5593 DCMI aktarım açıklaması](https://www.st.com/content/st_com/en/technical-documents/an5593-how-to-use-the-gpdma-for-stm32-mcus-stmicroelectronics_asset/chunk-003-topic-an5593-gpdma-config-analog-periphs.html), DCMI veri yazmacının 32 bit ve burst olmayan aktarımını tanımlar; burada kaynak burst uzunluğu 1 seçildi. [AN5020 mimari açıklaması](https://www.st.com/content/st_com/en/technical-documents/an5020-introduction-to-digital-camera-interface-dcmi-for-stm32-mcus-stmicroelectronics_asset/chunk-002-topic-an5020-dcmi-smart-archi.html) U575/585 için GPDMA1 ile bellek aktarımını gösterir. Bunlar seçilen OV3660 modülünün fiziksel uyumluluk kanıtı değildir.

Sabitlenmiş [ST HAL DCMI kaynağı](https://github.com/STMicroelectronics/stm32u5xx-hal-driver/blob/5d0d8923382e4df0a5b593ecbbc19d2c08b29fb9/Src/stm32u5xx_hal_dcmi.c) büyük tamponda çalışan düğümleri yeniden yazar, FRAME kesmesini kapasite aktarımı sonrasında açar ve stop yolunda DMA abort sonucunu kullanmaz. Bu bileşen sonlu listeyi kendisi yönetir, FRAME'i baştan açar ve abort dönüşünü kontrol eder. ST lisansları önceki kaynak paketinde korunur. MCU WLCSP90 ve kamera/FPC seçimleri koşulludur; satın alınmış parça ve üretici onayı yoktur.
