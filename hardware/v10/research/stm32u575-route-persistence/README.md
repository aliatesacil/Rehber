# STM32U575: yeniden başlatmada korunan rota

Gövde hedefi **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon ve toka dahil **≤60 g**. Bu aşama yeni bir harici bellek çipi gerektirmez. Önceki donanım/yazılım aşamaları korunur; tam fiziksel sığma ve ürün tamamlanması kanıtlanmadı.

[Kaynak](../../../../firmware/stm32u575/RehberU575Persistent/main.cpp), [ARM ELF](../../../../release/firmware/stm32u575-route-persistence/rehber-u575-persistent.elf), [native denetim](persistence-native-check.json).

Gerçek Cortex-M33/hardfloat derleme: **78.296 bayt flash, 1.816 bayt başlangıç verisi, 4.848 bayt BSS**, 1.024 bayt sınırlandırılmış heap ve en az 3.072 bayt stack rezervi. ELF/HEX/BIN yüklenen flash verisi eşit; reset, C++ başlangıcı ve foreground servis girişleri denetlendi. Derleyici stack kullanım raporları yalnız yerel fonksiyon çerçevelerini ölçer; bütün çağrı zinciri/IRQ ve gerçek maksimum stack ölçümü açık.

## Davranış

- Modem güç sırası güvenli Off durumuna ulaştığında saklanan rota bir kez okunur. Boş/bozuk/okuma hatalı alan otomatik silinmez. Başlangıçta basılı READ tüketilir; açılışta kendiliğinden yönlendirme başlamaz.
- Yeni `Rehber_SaveRoute(bytes,size)` girişini yalnız foreground sahibi, READ ve STOP bırakılmışken çağırabilir. Modem etkin/pending veya motor hatalıysa yazım reddedilir. USB henüz bu girişe bağlı değildir. Çağıran, kaynak tamponu dönüşe kadar sabit tutmalıdır; ISR/concurrent çağrı yasaktır.
- RBR2 şekil/geometri/CRC doğrulamasından sonra eski geçerli kaydın karşı sayfası silinir. Başlık ve en fazla 912 bayt rota yazılır, karşılaştırılarak okunur. Ayrı 16 bayt commit sözcüğü en son yazılır. Dönüşte kayıt tekrar okunup doğrulanır. Aynı rota yeniden kaydedilirse silme yapılmaz.
- İki sayfa döngüsündeki sıra numarası taşması ele alınır. Aynı veya yarım-aralık farkıyla belirsiz sıra numaraları reddedilir. Yazma HAL/lock hatası bu açılış için başka yazımları kilitler; okunabilir eski rota korunur. Commit sonrasında bir okuma/ack hatası olursa yeniden başlatmada eski veya yeni geçerli rota bulunabilir; gönderici başarısız aktarımı başarı saymamalıdır.
- Kalıcı rota yüklense bile yönlendirme için yeni 3 saniyelik READ hareketi ve taze, hareket/yön nitelikli GNSS gerekir. STOP, varış ve hata davranışı önceki rota/titreşim uygulamasından korunur. Varsayılan örnek rota yüklenmez.

## Flash donanım sözleşmesi

Linker son **16 KiB** alanı uygulamadan çıkarır: `0x081FC000..0x081FFFFF`, fiziksel bank2 sayfa126/127, her sayfa8 KiB. Programlamada U5 HAL'in **128 bit quadword** işlemi kullanılır; aynı ECC sözcüğü yeniden programlanmaz. Bu sürüm yalnız gerçek flash-size alanı **2048 KiB**, **TZEN=0**, bank swap kapalı ve I/D cache kapalıyken destekler. Fabrika alanı 0/FFFF ise varsayılan 2MiB kabul edilmez. 2MiB U575 iki banklıdır; küçük 1MiB/512KiB parçalarda DUALBANK kuralı aynı değildir ve bu sürüm onları reddeder. Option byte'lar kodda okunur, değiştirilmez; gerçek cihazdan hiç okunmadı. Bootloader/flash güncelleme aracı da bu iki sayfayı korumalıdır; tüm flash silme kayıtları yok eder.

Okumalar volatile word erişimiyle yapılır. Saklama alanına ait ECC hatası kayıt bozulması olarak döner; diğer ECC/NMI hataları sessizce yutulmaz. Guard'lı okuma sırasında saklama alanının ECCD NMI'si bayrak temizleyip hatalı okumayı reddeder; beklenmedik NMI reset ister. Cache açılırsa bu adaptör çalışmayı reddeder. Bu davranışın gerçek silicon/ECC adresi, kesintili güç, cache, BOR ve reset üzerindeki etkisi **fiziksel olarak doğrulanmadı**. Güç kesilmesi modeli flash hücresi fiziği/retention/endurance kanıtı değildir.

Üretici temelleri: [ST STM32U575OIY6Q](https://estore.st.com/en/stm32u575oiy6qtr-cpn.html), [ST AN5766 bank/sayfa tablosu](https://www.st.com.cn/resource/en/application_note/an5766-migrating-within-stm32u5-series-microcontrollers-stmicroelectronics.pdf) ve yerelde sabitlenmiş ST CMSIS/HAL kaynakları. RM0456 PDF web aracı için çok büyük; resmi ST Çin alan adı curl denemesi 40 saniyede 0 baytla timeout verdi. Tam kılavuz indirildi/okundu iddiası yok.

## Doğrulama sınırı

ASan/UBSan altında **8.672 journal senaryosu** (her erase/program noktasında 17 kesinti sınırı, commit kaydının her bitini bozma, ECC bozulması, sıra taşması ve I/O hatası), **36 gerçek flash adaptörü senaryosu**, **25 uygulama entegrasyonu**, **35 motor**, **56 transport**, **38 heap** kontrolü geçti. Flash, HAL, register, GPIO/motor ve GNSS etkileri taklit edildi; cihaz yüklenmedi. 13 flash register sabiti gerçek sabitlenmiş SDK ile ARM nesnesinden karşılaştırıldı; önceki 23 timer sabiti korunur. Test fixture host heap kullanır; MCU stack/heap çalışma kanıtı değildir.

## USB ve ürünün açık işleri

[Native netlist USB incelemesi](usb-service-contract.json): J201 pin2 **MCU_3V3**; burada USB VBUS yok. PA9/E11 NC. **J201 pin2'ye USB 5V bağlanmamalıdır.** Kendi piliyle çalışan cihazın USB host bağlantısı algılanmalıdır; [ST AN4879](https://www.st.com/content/st_com/en/technical-documents/an4879-introduction-to-usb-hardware-and-pcb-guidelines-using-stm32-mcus-stmicroelectronics_asset/chunk-003-topic-an4879-vbus-sensing-detection.html). Yeni donanım sürümü dock VBUS teması, korumalı algılayıcı, ESD ve gerçek bağlantı/montaj alanını tam modele eklemeli. Android USB CDC aktarımı, USB VID/PID ve dock henüz uygulanmadı.

Tam 248 parçalı KiCad donanımı bu aşamada değişmedi: ERC0 / DRC262 / 499 açık bağlantı. Kamera/DCMI/JPEG, eSIM TLS/OCR/ses ve STM32 tam düşük güç portu; anten/GNSS/IMEI/eSIM profili; tam yerleşim/yollar/HDI/montaj; gerçek toplam kütle ve pil ömrü açık. 10,7 mm karşılaştırma sürümü korunur.

## Tekrar çalıştırma

```
python3 scripts/firmware/build_v11_u575_persistence.py
python3 scripts/hardware/check_v11_u575_flash_registers.py
python3 scripts/tests/check_v11_u575_persistence.py
python3 scripts/hardware/validate_v11_u575_persistence.py
python3 scripts/common/package_v11_u575_persistence.py
python3 scripts/firmware/check_v11_u575_persistence_package.py
```

ARM derleyici `/tmp/rehber-stm32-arm/bin`; sabitlenmiş araç arşivi ve ST kaynakları önceki baseline aşamasından kullanılır. Denetim derlemesi kullanıcının kartını flash etmez.
