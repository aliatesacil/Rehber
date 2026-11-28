# OV3660 için açıkça seçilen kamera profili ve 1,5 V çekirdek adayı

Yeni tedarik araştırması: [IADIY DCM3M120M7 / 21 mm FPC](../iadiy-camera/README.md). Sipariş ailesi bulundu; kesin lens ve modül içi besleme bağlantısı doğrulanmadığı için bu profilin onaylı donanımı sayılmaz.

Kasa araştırmasındaki OV3660 adayının yazılım uyumsuzluğu için bir deneysel profil eklendi. **Tam kamera değişimi yapılmadı.** Aktif elektrik kartı ve yayımlanan varsayılan firmware hâlâ OV2640 / 1,3 V kullanır. Kesin modül sipariş kodu, soket/kontak yönü, modülün dahili regülatör bağlantısı ve optik performansı doğrulanmadan OV3660 profili donanıma yüklenmemelidir.

[Ayrı KiCad çekirdek şeması](ov3660-core.kicad_sch) · [Proje](ov3660-core.kicad_pro) · [Pin/net denetimi](reports/core-check.json) · [Yazılım profili](../../../../firmware/esp32/RehberV10/CameraBoardProfile.h).

## Uygulanan yazılım

`REHBER_CAMERA_MODEL=3660` ile birlikte `REHBER_CAMERA_CORE_MV=1500` derleme tanımları gerekir. Tek başına model değiştirmek veya OV2640 ile 1,5 V tanımlamak derlemeyi reddeder. Bu bir kart konfigürasyonu kontrolüdür; fiziksel besleme gerilimini ölçmez ve yanlış yazılım yüklemesini donanım seviyesinde engellemez. Çalışma sırasında otomatik model/gerilim değiştirme yoktur.

| Özellik | Varsayılan OV2640 | Deneysel OV3660, harici DVDD |
|---|---|---|
| Planlanan çekirdek | 1,3 V | 1,5 V |
| SCCB adresi / kayıt genişliği | 0x30 / 8 bit | 0x3C / 16 bit |
| Açılış sırası | IO → çekirdek → analog | IO → analog → çekirdek |
| Normal kapanış | analog → çekirdek → IO | çekirdek → analog → IO |
| Reset bırakıldıktan sonra bekleme | 3 ms | 20 ms |
| Kabul edilen sensör kimliği | 0x26 | 0x3660 |

OV3660 sırası [sensör veri sayfası v1.3, bölüm 2.4.2, şekil 2-6](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/OV3660_datasheet.pdf) üzerinden hazırlandı. PWDN bırakılmasıyla RESET bırakılması arasında en az 1 ms, reset sonrasında SCCB için 20 ms beklenir. IO/analog/çekirdek geçişlerindeki 5 ms yazılım beklemesi, gerilim rampalarının ölçüldüğü anlamına gelmez. Boştayken üç ray kapatılır. Dahili DVDD kullanan bir modül bu profilin kapsamı değildir.

OV3660 kayıt adresleri üst bayt önce gönderilir. 16 bit okumada birleşik write/read işlemi, 5 ms I²C zaman aşımı, iptal ve hata kilidi kullanılır; [Espressif SCCB sürücüsü](https://github.com/espressif/esp32-camera/blob/master/driver/sccb-ng.c) ile adres biçimi karşılaştırıldı. Yalnız seçilen kamera adresi yoklanır; ortak şarj/expander hattı taranmaz. Yanlış adres/kayıt genişliği ve beklenmeyen sensör PID'siyle görüntü kabul edilmez. Servis kimlik okuması 0x300A/0x300B'yi destekler; eksik okumada kısmi kimlik yayımlanmaz.

Yakalama **1600 × 1200 JPEG**, tek PSRAM kare tamponu ve 512 KiB üst sınırıyla kalır. OV3660'ın tam 3 MP modu veya fiziksel OCR kalitesi bu değişiklikle doğrulanmış değildir. İlk üç kare politikası gerçek pozlama yerleşmesi garantisi değildir.

## Beş parçalı besleme şeması

U703 adayı [TPS7A2015PDQNR](https://www.ti.com/product/TPS7A20/part-details/TPS7A2015PDQNR) oldu. Mevcut DQN pin işlevleri OUT1/GND2/EN3/IN4/EP5 ile aynıdır; P sürümü aktif çıkış deşarjı içerir. R701 10 kΩ harici deşarj direnci korundu. [TPS7A20 Rev. H, sayfa 4–5](https://www.ti.com/lit/gpn/TPS7A20), nominal 1 µF ile etkin en az 0,47 µF koşullarını ayırır; etkin kapasite/ESR, akım, ısı, geçici yük ve rampalar bu çalışmada onaylanmadı.

Şema yalnız U703/C707/C708/C709/R701 alt devresidir; giriş ve çıkış kapasitörleri aktif devredeki 0603 adaylardır. Son 210/44 araştırmasındaki koşullu 0402 C708 ikamesi bu şemaya otomatik alınmadı. Yerleşim, yönlendirme, FFC, kamera modülü ve üretim PCB'si değildir. KiCad netlist dışa aktarımı beş parçanın 13 pinini kontrol eder; bütün cihaz için ERC/DRC geçtiği iddia edilmez. Kaynak aktif şema ve PCB değişmedi.

## Kontrol sonuçları

[Host raporu](reports/host-check.json): OV2640 için 165, OV3660 için 179 senaryo ASan/UBSan ile geçti. Başlatmanın her milisaniyesinde STOP taraması (534 ve 552 an), bütün kontrol/clock/audit hata noktaları, zaman sayacı taşması, geciken komutlar, iptal, yanlış PID, SCCB bayt sırası ve iletişim hataları dahildir. Üç yanlış/uyumsuz derleme ayarı ayrıca reddedildi. Bunlar sahte GPIO/I²C/kamera SDK'sıyla host testleridir.

ESP32 core 3.3.2 ile [varsayılan hedef](../../electrical/reports/target-build.json) ve [deneysel hedef](reports/target-build.json) derlendi/bağlandı. Varsayılan 531095 bayt flash / 43260 bayt statik RAM; deneysel 531035 / 43260 bayt. OV3660 SDK sürücüsü ve uygulamanın SCCB uygulaması link haritasında görüldü. SDK SCCB nesnesi dışlandı. Deneysel ikili dosya genel firmware paketinin yerine konmadı; yalnız kaynak/derleme raporu teslim edilir. Gerçek sensör, görüntü, LTE/OCR veya fiziksel güç testi yoktur.

İlk genel derleme sistem Python'unda Pillow eksik olduğundan durdu; kurulu çalışma ortamı PATH'e alınarak genel derleme tamamlandı. Kaynak dosyalarının son hâli raporlardaki SHA-256 değerleriyle bağlıdır.

## Yeniden üretme

```sh
python3 scripts/tests/check_v11_camera_profiles.py
python3 scripts/hardware/build_v11_camera_core.py
source scripts/env.sh
kicad-cli sch export netlist --format kicadxml -o hardware/v10/research/ov3660-profile/core.net.xml hardware/v10/research/ov3660-profile/ov3660-core.kicad_sch
python3 scripts/hardware/check_v11_camera_core.py
```

Deneysel hedef derlemesinde Arduino CLI'ye `--build-property compiler.cpp.extra_flags='-DREHBER_CAMERA_MODEL=3660 -DREHBER_CAMERA_CORE_MV=1500'` verilir; ayrı build/output klasörü kullanılmalıdır. Genel firmware'in donanım varsayımlarını sessizce değiştirmeyin.

Sonraki gerekli iş, kesin OV3660 modülünü ve harici DVDD modunu, FPC/kontak/soket yönünü, lens/okuma mesafesini ve pencereyi doğrulamaktır. M5Stack A182'nin farklı bağlantı ve besleme arayüzü bu üç raylı sensör profiliyle eşdeğer kabul edilmez. Son tam parça incelemesi hâlâ **210 içeride / 44 dışarıda**; 47 × 41 × 9,85 mm, 60 g ve pil ömrü tamamlanmış değildir.
