# İnce WSON reset gözetim entegresi — tam devre adayı

U202, TPS3808G33DBVR yerine **TPS3808G33DRVR** kullanacak biçimde yeniden çizildi. Önceki turda saptanan pil esnek devresi çakışmasını çözmek için, entegre ve C210 besleme kondansatörü alt yüzle sınırlandırılan bir grup haline getirildi. **Bütün kartın yerleşimi ve pil yolunun tamamı henüz doğrulanmadı.**

[KiCad proje](rehber-pico1.kicad_pro), [tam şema](rehber-pico1.kicad_sch), [242 parçalı PCB adayı](rehber-pico1.kicad_pcb), [iki parçalık alt yüz inceleme kartı](supervisor-bypass-cell.kicad_pcb).

Tam devre PCB'sinde U202 dışarıda inceleme konumunda durur. İki parçalık kart yalnız U202/C210 grubunu gösterir; ikisi de üretim kartı değildir. Yerel kütüphanelerin bulunabilmesi için arşivdeki klasör yapısını koruyun.

![Native KiCad grubundan çizim](preview/supervisor-cell.png)

## Elektrik değişikliği

[TI TPS3808 veri sayfasının](https://www.ti.com/lit/ds/symlink/tps3808.pdf) pin tablosu, DRV lehim alanı ve pasta açıklıkları PDF'den görsel olarak incelendi. Aynı G33 eşiği ve açık CT seçimi korunur. DBV ile DRV pinleri farklıdır:

| İşlev | Eski DBV pini | Yeni DRV pini | Net |
|---|---:|---:|---|
| RESET | 1 | 6 | MCU_EN |
| GND | 2 | 5 | GND |
| MR | 3 | 4 | MCU_MR_N |
| CT | 4 | 3 | Bağlanmıyor |
| SENSE | 5 | 2 | MCU_3V3 |
| VDD | 6 | 1 | MCU_3V3 |
| Termal pad | — | 7 | GND |

Şemaya görünür termal pad ve açık GND bağlantısı eklendi. 241 diğer parçanın geometrisi, konumu ve netleri değişmedi; servis teması iyileştirmesi de korunur. Firmware GPIO veya yazılım değişmedi.

## Geometri ve yerleşim sınırları

Üretici örneğinden hazırlanan yerel footprint altı adet 0,45 × 0,30 mm pad, 1 × 1,6 mm termal pad ve iki ayrı 1 × 0,7 mm pasta açıklığı kullanır. Pad merkezleri arasındaki yatay mesafe 1,95 mm; düşey aralık 0,65 mm'dir. Termal via eklenmedi; gerçek toprak yolları ve montaj süreci henüz tasarlanmadı.

Azami paket yüksekliği 0,8 mm'dir. Projenin 0,15 mm lehim varsayımıyla toplam 0,95 mm olur; mevcut 1,4 mm alt yüz rezervinde koşullu 0,45 mm pay bırakır. Bu ölçüm veya tolerans yığını doğrulaması değildir. Aynı parçayı ön yüzde eski pil yolunun altında bırakmak yeterli olmaz; yolun düz bölümü taşıyıcı payıyla yalnız 0,45 mm yükseklik sağlıyordu.

U202/C210 grubu **4,919 × 2,604 mm** rezerv kullanır. Dört alt yüz dönüşü native geometriden üretildi. C210 artık bu grupta zorunludur; VDD padine L1 mesafesi 1,075 mm, proje sınırı 1,2 mm'dir. Bu pad yakınlığı gerçek bakır yol uzunluğu veya elektriksel performans kanıtı değildir.

## Kontroller

- [Tam devre denetimi](reports/candidate-check.json): 242 parça, **784 bağlı pin-net**, 241 değişmeyen footprint ve doğru DRV pin eşlemesi. Termal pad GND, CT açık. KiCad ERC **0 hata / 0 uyarı**.
- [Yerleşim modeli denetimi](whole-board-cp/model-check.json): 188 giriş / 55 zorunlu giriş. Diğer 187 giriş, gerçek MFF2 grubu, servis arka desteği ve önceki yedi yakınlık kuralı korunur; yeni bypass kuralı eklenir.
- [Beş hata denemesi](reports/negative-check.json): yanlış RESET neti, eksik termal pad, bağlı CT, ön yüz seçeneği ve kaldırılmış bypass reddedildi.
- [İki parçalık kartın tekrar okunması](reports/cell-check.json): alt yüz, pin-netler ve 1,075 mm mesafe doğrulandı.
- Şema servis/reset sayfası ve native grup görseli incelendi. Fiziksel lehimleme, reset süresi, pil esnek devresi veya montaj testi yapılmadı.

120 saniyelik serbest bütün kart araması `UNKNOWN` ile bitti; uygulanabilir yerleşim bulunamadı, imkânsızlık kanıtlanmadı. İlk denemenin dosya adı hatası giderilerek arama tekrarlandı. Arama kaydı [search-history.json](whole-board-cp/search-history.json) dosyasındadır. Sonuç bulunması dahi J2/J701 gerçek bağlantılarının, tüm pil yolunun, tüm yüksekliklerin veya bakır yolların çözüldüğü anlamına gelmez. Önceki 210 içeride / 32 dışarıda PICO-1 inceleme kartı değiştirilmedi.

## Yeniden üretim ve kontrol

```sh
source scripts/env.sh
python3 scripts/hardware/build_v11_supervisor_candidate.py
kicad-cli sch export netlist --format kicadxml -o hardware/v10/research/supervisor-drv-candidate/candidate.net.xml hardware/v10/research/supervisor-drv-candidate/rehber-pico1.kicad_sch
kicad-cli sch erc --format json -o hardware/v10/research/supervisor-drv-candidate/reports/erc.json hardware/v10/research/supervisor-drv-candidate/rehber-pico1.kicad_sch
python3 scripts/hardware/check_v11_supervisor_candidate.py
python3 scripts/hardware/prepare_v11_supervisor_placement.py
python3 scripts/hardware/check_v11_supervisor_model.py
python3 scripts/tests/test_v11_supervisor_candidate.py
python3 scripts/hardware/preview_v11_supervisor_candidate.py
```

Yeniden üretim, sonraki arama kayıtlarının hashlerini değiştirebilir. Tam uyum ve ≤60 g hedefi açık kalır.

## Bölgesel onarım araması — 4 Ekim 2026

Zorunlu 55 giriş için 50 µm ızgaralı 120 saniyelik arama `UNKNOWN` verdi. Ardından üç değişen grup (U604, J201, U202/C210) birlikte yerleştirilip çevrelerindeki eski parçalar serbest bırakıldı. 63 kısmi adayın 33'ü, çıkarılan tek parçalı bileşenlere kendi izinli bölgelerinde yer kalmadığı için elendi. Bu eleme yalnız ilgili sabit adayları kapsar.

Kalanlardan dört aday 30 saniyelik sınırlı çözümde `INFEASIBLE` oldu. İki adayda serbest bırakılan grup sayısı 12 ve 18'e çıkarıldı; 45'er saniyelik aramalar `UNKNOWN` ile bitti. **Tam yerleşmiş yeni PCB üretilmedi.** Kısmi adayların kutuları, karşı yüz gölgeleri, bölgeleri ve model hashleri bağımsız betikle denetlendi; bu kontrol eksik grupların sığdığını göstermez.

Alan alt sınırı: ön yüzde 229,616 mm², arka yüzde 922,301 mm² kullanılabilir. Zorunlu grupların asgari toplamı 854,694 mm², kalan gerekli pasiflerin toplamı 219,836 mm². Toplam 77,386 mm² fark bulunması şekillerin, yakınlıkların ve yolların birlikte sığacağı anlamına gelmez. Modelde isteğe bağlı sayılan pasifler, devreden çıkarılabilir parçalar değildir.

[Arama kayıtları](whole-board-cp/search-history.json) · [Aday/alan denetimi](whole-board-cp/repair-seed-check.json) · [63 adayın eleme gerekçeleri](whole-board-cp/repair-seeds.json).

Uygulama ve native tekrar okuma araçları WSON varyantına uyarlandı. Eski 210/32 kartında regresyon kontrolü geçti; yeni WSON bütün kart dalı uygulanabilir sonuç olmadığı için henüz çalıştırılamadı. Sonraki çalışma aynı aramaları tekrarlamak yerine gerçek pil/kamera bağlantı geometrilerini ve pil esnek devresi güzergâhını çözmelidir.
