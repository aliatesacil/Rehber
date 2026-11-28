# Daha küçük kamera ayar hattı çeviricisi

47 × 41 × 9,85 mm gövde ve kordon dahil ≤60 g hedefi için yeni tam devre adayıdır. **Tam yerleşim, üretim ve fiziksel çalışma doğrulanmadı.**

KiCad 9 ile `rehber-pico1.kicad_pro` açılır. Önceki `flex-lap-candidate` devresindeki U708, aynı TCA9406 işlevinin **TCA9406YZPR / DSBGA** paketine çevrildi. Bacak numaraları değişti; kamera/işlemci sinyalleri değişmedi. C718 ve C719 iki 100 nF besleme kondansatörü olarak korundu ve yeni paketin yanına alındı. Diğer **239 footprint'in geometrisi ve konumu**, toplam **242 parça / 784 bağlı pin-net** korunur. Şema ERC **0 hata / 0 uyarı**. Yeni grup kartın dışında inceleme konumundadır; bütün devrenin yerleştirildiği anlamına gelmez.

## Kaynak ve bağlantılar

[TI TCA9406 veri sayfası](https://www.ti.com/lit/ds/symlink/tca9406.pdf), SCPS221G, Kasım 2018; ek paket çizimi YZP0008, 4223082/A, Temmuz 2016. Yerel PDF'nin 5, 35, 36, 37. sayfaları görsel incelendi. [TI ürün sayfası](https://www.ti.com/product/TCA9406) ve YZPR sipariş ailesi ayrıca kontrol edildi. Kaynak PDF ve SHA256 `sources/` ve `manifest.json` içindedir. Paket ailesinin genel web alanı yerine, bu parçanın PDF'deki ölçülü çizimi kullanıldı.

| Eski DCU pini | Yeni YZP topu | İşlev / net |
|---|---|---|
| 1 | A1 | SDA_B / PWR_SDA |
| 2 | B1 | GND |
| 3 | C1 | VCCA / CAM_DOVDD |
| 4 | D1 | SDA_A / CAM_SDA_1V8 |
| 5 | D2 | SCL_A / CAM_SCL_1V8 |
| 6 | C2 | OE / CAM_RESET_N_CMD |
| 7 | B2 | VCCB / MCU_3V3 |
| 8 | A2 | SCL_B / PWR_SCL |

Üstten görünümde A1 sol üsttedir; 4 sıra × 2 sütun, adım 0,5 mm. Azami gövde **0,918 × 1,918 × 0,5 mm**. Kamera 1,8 V A alanı, işlemci 3,3 V B alanı, OE ve kapalı beslemede ayırma işlevi korunur. Firmware pinleri değişmedi. Daha küçük paketin daha az güç tükettiği varsayılmadı.

Üretici örneği: 0,23 mm yuvarlak bakır; ayrı 0,25 × 0,25 mm, R0,05 pasta açıklığı; 0,10 mm stencil. NSMD maskenin radyal 0,04 mm açılması proje seçimidir (örnekte en fazla 0,05 mm). Bakır aralığı 0,27 mm, maske aralığı 0,19 mm. Montajcı onayı, lehim profili ve fiziksel üretim henüz yoktur.

## Yakın besleme yolları ve alan

`sccb-bypass-coupon.kicad_pcb`, yalnız üç parçanın **beş bakır yolu, üç 0,4/0,2 mm through-via ve alt yüz GND düzlemi** olan ayrı yerel incelemesidir. 0,20 mm net açıklığıyla DRC **0 ihlal / 0 açık bağlantı** verdi; DRC istisnası yoktur. Dar alandaki kondansatör baskıları bu yerel dosyada kaldırılmıştır; bakır/pasta/maske geometrileri değişmez.

**Beş dış sinyal pini bu kuponda tek uçtur ve bağlanmamıştır.** Bu nedenle DRC'nin 0 açık bağlantı sonucu bütün SCCB, kontrol veya kamera devresinin çizildiğini göstermez. Kupon GND düzleminin gerçek ana kart düzlemine katılması, sinyal yolları ve dönüş akımları hâlâ yapılmalıdır. Yeni native tam devreye kupon yolları uygulanmadı.

![KiCad geometrisinden çizilen yerel inceleme](preview/sccb-native.png)

| Alan hesabı | Sonuç |
|---|---:|
| Eski üç parçalı grubun kutusu | 21,514896 mm² |
| Yeni grup kutusu, 3,574 × 2,874 mm | 10,271676 mm² |
| Yalnız footprint montaj alanı kazancı | 7,815240 mm² |
| Yeni yollar ve karşı yüz via rezervleri dahil net kazanç | **3,223784 mm²** |
| Önceki bütün kartın yalnız alan hesabındaki payı | 8,866306 mm² |
| Yeni yalnız alan hesabındaki pay | **12,090090 mm²** |

Yeni kutunun içindeki boşluklar da besleme yolları için ayrılır. Her via karşı yüzünde 0,4 mm bakır + her yanda 0,2 mm açıklık + 2 µm sayısal payla **0,804 mm kare** rezerve edilir. Her iki yüz ve dört dönüş için sekiz seçenek gerçek KiCad dönüşümleriyle kontrol edilir. Besleme pedi–kondansatör pedi Manhattan uzaklığı en fazla 1,28 mm; bu sınır gerçek yüksek frekans empedans ölçümü değildir.

188 giriş / 55 zorunlu grup, mevcut sekiz işlevsel yakınlık kuralı ve bütün sabit kamera/pil/kordon/servis alanları korunur. Yazılımın optional dediği 133 bağımsız R/C de gerçek devrede gereklidir. Alan toplamı fiziksel yerleşebilirlik veya yollar için yeterli boşluk ispatı değildir.

## Yerleşim araması ve sınırlar

`whole-board-cp/` içinde arama kayıtları vardır. `*-before-route-reserves.json` kayıtları yalnız parça alanlarına dayanır ve via rezervleri eklendikten sonra **eski model** sayılır; iki 60 saniyelik denemede geçerli sonuç bulunmadı. Güncel `search-all-required-1um.json`, 133 bağımsız R/C'nin de bulunmasını şart koşarak tüm parçalar için arar. Güncel 60 saniyelik arama da **UNKNOWN** döndü; geçerli sonuç yok ve native karta konum uygulanmadı. Süre dolması olanaksızlık kanıtı değildir.

Kamera soketi/kablosu, tam devre yerleşimi, bütün Z toleransları, antenler, korumalı pil paketi, ısı, çalışma süresi ve gerçek ağırlık açık kalır. Bu paket değişikliği bunları çözmüş sayılmaz. Aktif/orijinal PCB ve önceki PICO 210 içeride/32 dışarıda incelemesi değiştirilmedi.

## Yeniden üretim

Proje kökünde `source scripts/env.sh` ardından:

```sh
python3 scripts/hardware/build_v11_sccb_yzp_candidate.py
kicad-cli sch export netlist --format kicadxml -o hardware/v10/research/sccb-yzp-candidate/candidate.net.xml hardware/v10/research/sccb-yzp-candidate/rehber-pico1.kicad_sch
kicad-cli sch erc --format json -o hardware/v10/research/sccb-yzp-candidate/reports/erc.json hardware/v10/research/sccb-yzp-candidate/rehber-pico1.kicad_sch
python3 scripts/hardware/check_v11_sccb_yzp_candidate.py
python3 scripts/hardware/build_v11_sccb_coupon.py
kicad-cli pcb drc --format json -o hardware/v10/research/sccb-yzp-candidate/reports/coupon-drc.json hardware/v10/research/sccb-yzp-candidate/sccb-bypass-coupon.kicad_pcb
python3 scripts/hardware/check_v11_sccb_coupon.py
```

Kaynak PDF zaten `sources/tca9406.pdf` içinde bulunmalıdır. Kontrol betikleri native PCB/şema/JSON net eşleşmelerini, diğer parçaların korunmasını ve yerel yol kapsamını ayrı denetler. Farklı bir üretici çizimi veya PCB değişikliği önce kanıtları yenilemeyi gerektirir.
