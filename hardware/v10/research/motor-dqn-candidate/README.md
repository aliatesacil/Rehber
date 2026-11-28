# Küçük motor besleme devresi — inceleme adayı

**Hedef gövde 47 × 41 × 9,85 mm; kordon ve toka dahil ≤60 g. Tam devre yerleşimi, üretim ve fiziksel çalışma henüz doğrulanmadı.** KiCad 9'da `rehber-pico1.kicad_pro` açılır. Yeni motor grubu kart dışında inceleme konumundadır.

Önceki `sccb-yzp-candidate` devresindeki U501, **TPS7A0230PDBVR / SOT-23-5** yerine **TPS7A0230PDQNR / X2SON DQN** oldu. İşlev aynı 3 V / 200 mA motor beslemesidir. SYS girişinden sürekli etkinleştirilir. C501 **2,2 µF / 10 V X5R**, C502 **4,7 µF / 10 V X5R** ve iki 0603 lehim alanı korunur. Diğer **239 parçanın geometrisi ve konumu değişmez**. Firmware pinleri değişmedi; daha küçük paketin daha az güç tükettiği varsayılmadı.

242 parça ve **785 bağlı pin-net**, JSON devre tanımı, KiCad şeması ve PCB arasında eşleşir. Önceki 784 bağlantıya yeni paketin zorunlu termal GND pedi eklenmiştir. Tam şemanın ERC sonucu **0 hata / 0 uyarı**.

## Üretici kaynağı ve bacaklar

[TI TPS7A02 veri sayfası](https://www.ti.com/lit/ds/symlink/tps7a02.pdf): SBVS277C, Eylül 2022; DQN0004A çizimi 4215302/E, Aralık 2016. Yerel kopyanın 3, 5, 39, 40, 41. sayfaları görsel incelendi. [Kesin sipariş parçası](https://www.ti.com/product/TPS7A02/part-details/TPS7A0230PDQNR) Active olarak listelendi; 4 Ekim 2026 gözleminde TI doğrudan stoğu yoktu. Tedarik garantisi değildir.

| Eski DBV | Yeni DQN | İşlev / net |
|---|---|---|
| 1 | 4 | IN / SYS |
| 2 | 2 | GND |
| 3 | 3 | EN / SYS |
| 5 | 1 | OUT / MOTOR_3V0 |
| 4 / NC kaldırıldı | 5 / yeni termal ped | GND |

Paketin azami gövdesi **1,05 × 1,05 × 0,40 mm**. Projedeki muhafazakâr 0,15 mm lehim payıyla 0,55 mm kabul edilir; bu değer 1,4 mm alt yüz parça rezervinin içindedir. Gerçek montaj yüksekliği ve tüm kasa katmanları doğrulanmadı. Model artık iki yüz ve dört dönüşü değerlendirebilir.

Maskeyle tanımlanan çevre pedlerinde bakır, maske altında en az 0,05 mm genişler. Merkez ped için 45° döndürülmüş ayrı kareler kullanılır: bakır **0,58 mm**, maske **0,48 mm**, pasta **0,45 mm**. Pasta alanı maske açıklığının yaklaşık %87,9'udur. TI stencil örneği 0,075–0,10 mm. Bu adayın termal pedi keskin köşelidir; önceki kamera regülatörünün footprint'i değiştirilmedi. Üretici önerisindeki küçük bakır aralıkları için **yalnız U501 yerel açıklığı 0,10 mm**; varsayılan net açıklığı 0,20 mm kalır. Montajcı süreç onayı gerekir.

## Yerel yollar ve alan hesabı

`motor-bypass-coupon.kicad_pcb` ayrı üç parçalı incelemedir: **9 yol, 3 adet 0,4/0,2 mm through-via, alt yüz GND düzlemi**. EN–IN ve termal ped–GND bağlantıları çizilmiştir; via-in-pad kullanılmaz. Bakır yollar 0,15 / 0,20 mm. DRC **0 ihlal / 0 açık**, istisna yoktur. Kondansatör etiket baskıları bu dar yerel dosyada kaldırılır; elektriksel ped geometrileri korunur.

![KiCad yerel bakır ve montaj alanları](preview/motor-native.png)

**SYS girişinin ana karta, MOTOR_3V0'ın motorlara ve GND düzleminin ana kart düzlemine bağlanması bu yerel dosyanın dışındadır.** Yerel DRC sonucu tüm motor devresinin veya tüm bilekliğin çizildiğini göstermez. Tam devre adayına bu yollar uygulanmadı.

| Alan | mm² |
|---|---:|
| Eski U501 ve iki ayrı kondansatör rezervi | 23,474308 |
| Yeni üç parça + ön yüz yol kutusu (5,014 × 3,014 mm) | 15,112196 |
| Karşı yüz üç via rezervi | 1,939248 |
| Yeni toplam rezerv | 17,051444 |
| **Net alan kazancı** | **6,422864** |
| Tüm kart için yalnız alan toplamındaki kalan pay | 18,512954 |

Grup kutusunun tamamı yerel yollar için ayrılır; karşı yüzde her via 0,804 mm kareyle korunur. Sekiz yönün tamamı gerçek KiCad dönüşümleriyle denetlenir. Eski U501 tek başına 14,347916 mm² idi; bunu yeni üç parçalı kutuyla kıyaslamak yanıltıcıdır. Her iki kondansatör artık U501 ile **zorunlu grup** olarak yerleşir.

## Sığma araması ve açık işler

Model 186 giriş / 55 zorunlu grup içerir. Kalan 131 bağımsız R/C de fiziksel devre için gereklidir. Tümü zorunlu tutularak, sekiz işlevsel yakınlık kuralı ve mevcut kamera/pil/servis/kordon alanları korunarak yapılan yeni 60 saniyelik arama **UNKNOWN** döndü. Geçerli tam yerleşim bulunmadı; karta çözüm uygulanmadı. Bu sonuç olanaksızlık kanıtı değildir. Salt alan toplamındaki pozitif pay da sığma kanıtı değildir.

Çıkışın etkin kapasitesi veri sayfasına göre en az 0,5 µF, en çok 22 µF olmalıdır; nominal 4,7 µF seçiminin gerilim/sıcaklık toleranslı kesin parçası doğrulanmalıdır. DQN için 179,1 °C/W katalog θJA değeri JEDEC test kartına aittir, bu küçük cihazın sıcaklığını kanıtlamaz. Tek motor çalıştırma kuralı korunur; başlama/stall akımı, yük geçişleri, gerçek bakır sıcaklığı ve bilekte algılama ölçülmedi.

Kamera/soket/kablo eşleşmesi, korumalı pil paketi, antenler, tam yerleşim ve tüm yollar, kasa toleransları, gerçek ağırlık, çalışma süresi ve Türkiye eSIM/IMEI/operatör kabulü açıktır. Üretim dosyası olarak kullanılmamalıdır.

## Yeniden üretim

Proje kökünde `source scripts/env.sh` ardından:

```sh
python3 scripts/hardware/build_v11_motor_dqn_candidate.py
kicad-cli sch export netlist --format kicadxml -o hardware/v10/research/motor-dqn-candidate/candidate.net.xml hardware/v10/research/motor-dqn-candidate/rehber-pico1.kicad_sch
kicad-cli sch erc --format json -o hardware/v10/research/motor-dqn-candidate/reports/erc.json hardware/v10/research/motor-dqn-candidate/rehber-pico1.kicad_sch
python3 scripts/hardware/check_v11_motor_dqn_candidate.py
python3 scripts/hardware/build_v11_motor_coupon.py
kicad-cli pcb drc --format json -o hardware/v10/research/motor-dqn-candidate/reports/coupon-drc.json hardware/v10/research/motor-dqn-candidate/motor-bypass-coupon.kicad_pcb
python3 scripts/hardware/check_v11_motor_coupon.py
```

Kaynak PDF `sources/tps7a02.pdf` içinde bulunmalıdır. Native dosyalar yeniden üretildiğinde UUID ve hash değişebilir; eski arama kaydı yeni dosyaya kanıt sayılmaz. Tüm kart araması `scripts/common/solve_v11_power_groups.py` ile `--seconds 60 --min-passives 131 --grid-um 1` parametreleriyle çalıştırıldı; problem ve ipucu hash'leri sonuç dosyasında kayıtlıdır.
