# Teknik kaynaklar ve sürüm kayıtları

1 Ekim 2026 tarihinde kullanılan resmi kaynaklar. Tasarım seçimleri bu kaynaklardan çıkarılan mühendislik kararlarıdır; kaynakların kendisi bu bilekliği doğrulamaz.

- [Seeed XIAO nRF52840 rehberi](https://wiki.seeedstudio.com/XIAO_BLE/): modül, non-mbed Arduino çekirdeği, batarya pedleri ve yaklaşık 50/100 mA şarj seçimi. Kaynak örneklerinde farklılık bulunduğundan 50 mA için P0.13 yüksek empedans girişi seçildi; kullanılan 1.1.13 çekirdeğinin `PIN_CHARGING_CURRENT` tanımı izlenir.
- [Seeed resmi şeması](https://files.seeedstudio.com/wiki/XIAO-BLE/Seeed_Studio_XIAO_nRF52840_PDF.pdf): header pinleri ve 1 MΩ / 510 kΩ pil ölçüm bölücüsü.
- [Seeed SOM veri sayfası](https://files.seeedstudio.com/wiki/XIAO/Seeed-Studio-XIAO-Series-SOM-Datasheet.pdf): boyut/pinout bilgileri ve modülün uyku ile normal tüketiminin farklılığı. Buradaki uyku akımı uygulamanın pil ömrü diye kullanılmadı.
- [Seeed non-mbed kart tanımı](https://github.com/Seeed-Studio/Adafruit_nRF52_Arduino/tree/master/variants/Seeed_XIAO_nRF52840): Arduino D0/D1/D2/D3/D6, VBAT_ENABLE ve PIN_VBAT eşlemesi. Teslimatta derlenen paket sabit 1.1.13'tür; master bağlantısı zamanla değişebilir.
- [AO3400A üretici sayfası](https://www.aosmd.com/products/mosfets/low-voltage-mosfets-12v-30v/ao3400a): 2,5 V gate sürüşünde düşük iletim direnci ve SOT-23 paketi.
- [MCP1700 üretici sayfası](https://www.microchip.com/en-us/product/MCP1700): düşük bekleme akımlı LDO ailesi. Parça seçimi MCP1700T-3002E/TT, 3,0 V SOT-23.
- [Pololu 1637 motor özellikleri](https://www.pololu.com/product/1637/specs): 8 mm çap, 3,4 mm kalınlık, 3 V'ta tipik 60 mA / maksimum 80 mA yüksüz akım; önerilen gerilim 2,5–3,5 V. Başlangıç/stall akımı verilen yüksüz değerle eşit varsayılmadı; kabul testinde ölçülecek.
- [Google ML Kit Android Text Recognition](https://developers.google.com/ml-kit/vision/text-recognition/v2/android): modele uygulama içinde yer verme ve cihaz üzerinde OCR. Sabit bağımlılık `com.google.mlkit:text-recognition:16.0.1`.
- [Android Bluetooth izinleri](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions): Android 12+ SCAN/CONNECT izinleri ve eski sürüm davranışı.
- [AGP 8.7 uyumluluk tablosu](https://developer.android.com/build/releases/agp-8-7-0-release-notes): Gradle 8.9, JDK 17 ve SDK35 desteği. Derleme ortamında JDK21 kullanıldı.
- [KiCad kaynak ve kütüphaneleri](https://www.kicad.org/libraries/): yerel sembol/ayak izi alt kümeleri KiCad 9.0.2 Debian paketlerinden alındı. KiCad kütüphanelerinin kendi lisansları geçerlidir; bu devre belgelerine dahil edilmeleri özgün kütüphane telifini kaldırmaz.

Çalışma sırasında indirilen geliştirme araçları `.tools/` altında, bazı büyük paketler `/tmp/rehber-build-tools/` altında bulunur. Bunlar dağıtım arşivine eklenmez ve makinenin geçici alanı temizlenince kaybolabilir. Kaynak proje sistemde kurulu KiCad 9, Arduino araçları ve Android Studio ile yeniden derlenebilir; hazır KiCad dosyaları araç indirme scriptlerine bağımlı değildir.

GPS v0.2 ek kaynakları:

- [u-blox SAM-M10Q veri sayfası, R05](https://content.u-blox.com/sites/default/files/documents/SAM-M10Q_DataSheet_UBX-22013293.pdf): pinler, besleme ve 9600 baud varsayılanı.
- [u-blox SAM-M10Q entegrasyon kılavuzu, R02](https://content.u-blox.com/sites/default/files/documents/SAM-M10Q_IntegrationManual_UBX-22020019.pdf): anten/toprak düzlemi, kasa aralığı, isteğe bağlı V_BCKP ve M8Q pin/ayak izi uyumluluğu.
- [u-blox M10 SPG 5.10 arayüzü, R03](https://content.u-blox.com/sites/default/files/u-blox-M10-SPG-5.10_InterfaceDescription_UBX-21035062.pdf): NAV-PVT alanları, CFG-VALSET ve UART mesaj yapılandırması.
- [Diodes AP2112 veri sayfası](https://www.diodes.com/assets/Datasheets/AP2112.pdf): SOT25 pinleri, EN ve giriş/çıkış kapasiteleri.

GPS kartındaki RF_GPS:SAM-M10Q sembolü, KiCad SAM-M8Q sembolünden pin uyumluluğuna dayanarak ad/değer/veri sayfası düzeltilerek türetildi. Ayak izi adı `ublox_SAM-M8Q` olarak korunur; takılacak gerçek parça BOM’da SAM-M10Q-00B’dir.
