# Yeni tam USB VBUS devre adayı

Hedef **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon ve toka dahil **≤60 g**. Önceki 248 parçanın tamamı korunarak dört zorunlu algılama parçası eklendi. Bu aşama **252 parça / 809 bağlı pin–ağ / 27 şema sayfası / ERC0 / DRC262 / 499 açık bağlantı** verdi. Dört yeni parça kart dışındaki taslak alanda durur; 499 sayısı yerleşmemiş/yönlendirilmemiş yeni devrenin hazır olduğu anlamına gelmez.

[Yeni KiCad projesi](full-candidate/rehber-v11-u575-usb-vbus.kicad_pro), [PCB](full-candidate/rehber-v11-u575-usb-vbus.kicad_pcb), [native graph denetimi](candidate-check.json), [252 parçalı yerleşim modeli](full252-problem.json), [model denetimi](model-check.json), [KiCad'dan yeni devre görünüşü](preview/usb-vbus-native.png).

## Yeni bağlantı sözleşmesi

**J201 pin2 artık `USB_DOCK_VBUS` (USB hostun nominal5V hattı). Önceki sürümde MCU_3V3 idi. Eski 3,3V servis fixture'ı bu sürümle uyumlu değildir.** J201 pin1 GND, pin3 DM, pin4 DP, pin5 BOOT0, pin6 reset olarak korunur. Dock bağlantısı, kontakların doğrultusu ve tüketici kablosu/montajı henüz nitelendirilmedi. USB VBUS pil şarj kontaklarına veya MCU_3V3 ağına bağlanmaz; mevcut MCU_3V3 bakırı bu değişen kontağa değmez, mevcut bölgeler GND'dir. MCU_3V3 artık bu kontaktan ölçülmez/beslenmez.

Q1201 için **Toshiba SSM3K15AMFV** seçildi. R1201=33k VBUS–gate seri, R1202=100k gate–GND, R1203=47k MCU_3V3–drain çekmesi. Source GND, drain `USB_VBUS_N`, STM32 **PA9/E11**'e bağlanır. Yüksek VBUS MOSFET'i iletime geçirerek GPIO'da düşük seviye hedefler. Bu pin normal GPIO girişidir; dahili OTG VBUS algılayıcısı etkinleştirilmemelidir. Host VBUS yokken USB D+ pullup etkinleştirilmemeli; Android CDC sürücüsü henüz eklenmedi.

[ST AN4879](https://www.st.com/content/st_com/en/technical-documents/an4879-introduction-to-usb-hardware-and-pcb-guidelines-using-stm32-mcus-stmicroelectronics_asset/chunk-003-topic-an4879-vbus-sensing-detection.html) piliyle çalışan USB cihazında VBUS algılama ve düşük giriş toleransında MOSFET yaklaşımını açıklar. Bu devre yaklaşımının küçük paketli koşullu uygulamasıdır. İki direnç gate gerilimini düşürür; MCU pini USB5V'yi doğrudan görmez.

[Üretici sayfası](https://toshiba.semicon-storage.com/ap-en/semiconductor/product/mosfets/detail.SSM3K15AMFV.html), [yerel üretici PDF'si](sources/ssm3k15.pdf). PDF'nin ilk sayfası görüntülenerek üstten bacak yönü ve örnek lehim ayak izi kontrol edildi: **1=Gate, 2=Source, 3=Drain**. Örnek padler90 derece döndürülerek custom VESM footprint'e işlendi; gate/source0,4×0,45mm, drain0,5×0,45mm. Gövde yüksekliği **en çok0,55mm** (0,5±0,05); baskı, pasta, üretici süreç toleransı ve fiziksel lehim doğrulaması yok. Nexperia2N7002P ürün sayfasında “Not for Design In” bilgisi görüldüğünden o parça seçilmedi.

**Gate threshold değeri dijital algılama sınırının garantisi değildir.** VBUS rampası, 0,8/3,67V algılama noktaları, besleme kapalı durum, sıcaklık, drain/gate kaçakları, PA9 input eşikleri, reset ve debounce için gerçek transfer ölçümü/simülasyonu gerekir. Datasheet'teki25°C direnç/kaçak sınırlarını tüm sıcaklıklara veya her yük akımına genişletme iddiası yok. İç gate koruması tüketici dock'unda IEC ESD yeterliliği değildir; harici VBUS/USB koruma ve testler açık. Bu nedenle devre üretime hazır değildir.

## Model ve koruma

252 zorunlu parçanın yerleşim modeli **197 girdi + LS401/J2 sabit fiziksel parçaları** içerir. Kamera gövdesi/FPC/kablo yolu, anten/GNSS, pil bağlantısı ve montaj rezervleri önceki modele aynen dahildir. 193 eski girdinin geometrisi, 66 önceki yakınlık çifti, 7 aralık ve 3 sert çakışmazlık kuralı korunur; dört parçanın32 native ön/arka/dönüş seçeneği ve5 yeni USB yakınlık çifti eklenir. Eski CORE_1V1 model etiketleri native MCU_VDD11 adıyla kanonikleştirildi; geometrik kural değiştirilmedi. Bu yakınlıklar proje varsayımıdır, gerçek iz uzunluğu/kaçış/toprak dönüşü kanıtı değildir.

**Yeni252 modeli çözülmedi.** Eski248 parça için16 çakışmalı kayıt bunun için geçerli tam yerleşim değildir; eski dosyalar korunur. Tam yollar, HDI/çipSKU, kamera/kordon/kasa/elektronik sığması, toplam gerçek kütle ve pil ömrü tamamlanmadı.

Önceki STM32 kalıcı rota hedefi ve bütün ESP/Nordic/Android ikilileri korunur. Bu yeni GPIO/USB devresi henüz yeni bir STM32 USB hedefiyle entegre değildir. Kamera/OCR/ses ve tam düşük güç portu; bağımsız GNSS/RF/IMEI/eSIM profili, gerçek fiziksel numune ölçümleri açık. 10,7mm karşılaştırma paketi korunur.

## Tekrar çalıştırma

```
source scripts/env.sh
.tools/placement-python/bin/python scripts/hardware/build_v11_u575_usb_vbus.py
.tools/placement-python/bin/python scripts/hardware/check_v11_u575_usb_vbus.py
.tools/placement-python/bin/python scripts/hardware/build_v11_u575_usb_vbus_model.py
.tools/placement-python/bin/python scripts/hardware/check_v11_u575_usb_vbus_model.py
python3 scripts/hardware/validate_v11_u575_usb_vbus.py
python3 scripts/common/package_v11_u575_usb_vbus.py
python3 scripts/firmware/check_v11_u575_usb_vbus_package.py
```

KiCad CLI, yerel extract edilmiş runtime'ı `bwrap` içinde kullanır; `/usr/share/kicad` ve wx kullanıcı veri yolu yalnız bu süreçte bağlanır, sistem kurulumu/HOME değiştirme yapılmaz. `python3 scripts/common/restore_v11_cad_tools.py` runtime'ı saklanan31 Debian paketiyle geri getirir. Önceki kaynaklar, test raporları ve adaylar yeniden yazılmaz.
