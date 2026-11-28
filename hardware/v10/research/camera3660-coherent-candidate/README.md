# OV3660 çekirdek beslemesi ve ortak yazılım adayı

**Yeni mekanik bağlantı adayı:** [Hizalı kontrol arayüzü](../aligned-controls/README.md), bu devrede yalnız SW201/SW202 konumlarını değiştirip kılavuz ve alt destek rezervlerini ekler. Bu klasör kaynak devre olarak korunur; yeni adayda tam yerleşim hâlâ yoktur.

**47 × 41 × 9,85 mm, kordon ve toka dahil ≤60 g hedefi sürüyor.** Bu çalışma, önceki yerleşim modelinin OV3660 kamera zarfı ile OV2640 elektrik/yazılım varsayımlarını bir arada taşımasını düzeltir. Kamera modülü ve soketi henüz seçilip doğrulanmadığından üretime hazır bir kamera arayüzü değildir.

[KiCad projesi](rehber-pico1.kicad_pro) · [PCB](rehber-pico1.kicad_pcb) · [Şema](rehber-pico1.kicad_sch) · [BOM](bom.csv) · [Donanım denetimi](reports/candidate-check.json) · [Derleme raporu](firmware/reports/target-build.json)

## Aynı adayda birleştirilenler

U703 artık **TPS7A2015PDQNR**, yani harici kamera çekirdeği 1,5 V'dur. Eski 1,3 V parça değiştirilmiştir. DQN ayak izi, OUT1/GND2/EN3/IN4/EP5 bağlantıları, kondansatörler ve R701 10 kΩ harici deşarj direnci korunur. P varyantı ayrıca aktif çıkış deşarjına sahiptir. [TI parça kaydı](https://www.ti.com/product/TPS7A20/part-details/TPS7A2015PDQNR), [mevcut ayrıntılı çekirdek incelemesi](../ov3660-profile/README.md).

J701'in değeri açıkça **OV3660 interface / F32R UNQUALIFIED** olarak işaretlendi. Eski F32R ayak izi bu adayda yer tutucudur: OV3660 modülünün kontak yüzü, pin 1, kablo kalınlığı, takviyesi, soket eşleşmesi ve dahili çekirdek regülatörü henüz doğrulanmadı. Mantıksal pin işlevlerinin eşleşmesi fiziksel kablo uyumunu kanıtlamaz. Bu arayüz üretime gönderilmemeli.

Devre 241 parçadır. Native PCB, şema XML'i ve envanterde 779 bağlı mantıksal pin-net eşleşir; ERC sıfır ihlal verdi. Kaydedilen tüm fiziksel ayak izi geometrileri önceki anahtar adayına göre aynıdır. Dolayısıyla bu değişiklik ilave alan kazancı sağlamaz ve yerleşim sorununu çözmüş sayılmaz.

## Eşleşen deneysel firmware

[pico1-wlp-ov3660-experimental](../../../../release/firmware/pico1-wlp-ov3660-experimental/) yalnız bu **1,5 V harici DVDD + OV3660 + ESP32-S3-PICO-1-N8R2 + MAX98357A WLP 6 dB** kombinasyonu içindir. Standart 1,3 V OV2640 kartına yüklenmez. Fiziksel modül henüz doğrulanmadığı için deneysel statüdedir.

Birleşik derleme tanımları:

```text
REHBER_PICO1_N8R2=1
REHBER_AUDIO_GAIN_DB=6
REHBER_CAMERA_MODEL=3660
REHBER_CAMERA_CORE_MV=1500
```

Kamera profili SCCB 0x3C / 16 bit kayıt adresi, OV3660 kimlik denetimi ve IO → analog → çekirdek sırasını seçer. Hatalı model/çekirdek eşleştirmeleri derleme sırasında reddedilir. Çalışma zamanında çekirdek gerilimi otomatik değiştirilmez; bu kontrol fiziksel gerilimi ölçmez. 1600 × 1200 JPEG ve 512 KiB kare sınırı korunur; 3 MP veya gerçek OCR kalitesi doğrulanmış değildir.

ESP32 core 3.3.2 ile hedef derleme ve bağlama geçti: **751.875 bayt flash, 43.612 bayt statik RAM**. 8 MB imajın bölümleri, sağlama değerleri, boş üst 4 MB ve on Türkçe READ ses kaydı kontrol edildi. Dört donanım profili ayrı klasörlerde yeniden derlendi; hepsine [USB rota kaydı ve fiziksel başlatma](../android-usb-route/README.md) eklendi. Paket denetimi kamera modelini, 1,5 V ayarını, ses kazancını ve derlemeye bağlı SHA-256 değerlerini kontrol eder.

Birleşik bellek/ses tanımlarıyla host testlerinde OV2640 için 165, OV3660 için 179 senaryo ASan/UBSan altında geçti. Üç yanlış profil derlemesi reddedildi. Başlangıcın her milisaniyesindeki STOP taraması, hata/iptal yolları, SCCB kayıt genişliği ve yanlış sensör kimliği denemeleri dahildir. Bunlar sahte GPIO/I²C/kamera SDK'sıyla yazılım testleridir; gerçek kamera, voltaj rampası veya fotoğraf testi değildir. [Host raporu](reports/host-check.json).

## Yerleşim ve kasa sınırı

Fiziksel geometri değişmediği için önceki arama sonuçları geçerliliğini aynı kısıtlar altında korur. Aktarılan ipucu bağımsız denetlendi: 55 zorunlu grupta beş çakışma, dışarıda 128 gerekli R/C vardır; sekiz işlevsel yakınlık kuralı geçer. Bu ipucu PCB'ye uygulanmadı. Önceki adayda tüm parçaları isteyen arama `UNKNOWN`; 22 grubu serbest bırakan kısıtlı arama da 60 saniyede `UNKNOWN` döndü. İşlemci/kondansatör gruplarını birlikte döndüren yeni yöntem sonucu iyileştirmedi. Sonuçlar imkânsızlık kanıtı değildir; aynı geometriyle yeniden arama yapılmadı.

[Yeni native koordinat kontrolü](../../../../mechanical/v11/button-interface/README.md), mevcut dış düğmelerin anahtarlardan 29,14 / 32,49 mm uzakta olduğunu ve altlarında PCB bulunmadığını gösterir. Düz itici pil alanını, SW202 üstüne taşınan 5 mm düğme ise mevcut pencereyi keser. Mevcut kasa yönlendirilmiş iticileri içermez. Kamera penceresi, iticiler, montaj sırası ve gerçek kablo yolu tamamlanmalı. Pil paketi, antenler, LTE/eSIM operatör uyumu, 60 g ve çalışma süresi de fiziksel olarak doğrulanmadı.

Yeniden üretim: `scripts/hardware/build_v11_camera3660_coherent.py`, KiCad netlist/ERC dışa aktarımı, `scripts/hardware/check_v11_camera3660_coherent.py`; yazılım için `scripts/tests/check_v11_camera3660_profiles.py` ve `scripts/firmware/build_v11_camera3660_firmware.py`. Önce `source scripts/env.sh` kullanılır; hedef derleme Python ortamında Pillow gerektirir.
