# İnce gövde için J1 şarj teması

Hedef gövde **47 × 41 × 9,85 mm**, kordon dahil sınır **60 g**. Bileklikte iki düz PCB teması, dışarıdaki deney düzeneğinde iki yaylı prob önerilir. Bu çalışmada gerçek pad/net içeren J1 oluşturuldu; aktif şema/PCB ve kasa değiştirilmedi. **Üretilecek son şarj yuvası veya sızdırmaz bağlantı değildir.**

- [J1 eklenmiş elektrik inceleme PCB’si](electrical-with-J1-review.kicad_pcb): mevcut 252 footprint korunur; J1 kart dışında (315, 200) mm'de bekler. J202 hâlâ eksiktir. Önceki eksik bağlantılar ve DRC durumu çözülmüş sayılmaz.
- [Yalnız temasları gösteren KiCad kuponu](contact-coupon.kicad_pcb): 8 × 6 × 0,6 mm; bileklik kartı değildir, şarj devresi içermez.
- [Ölçülü görünüş ve kesit](section.svg), [kaynak/varsayım kaydı](manifest.json), [bağımsız kontrol](check.json).

## Pad ve dış prob

Özel J1 ayak izinde iki Ø2,2 mm bakır/maske açıklığı 3,2 mm aralıkla bulunur. Lehim pastası yoktur. Pin1 CHARGE_5V, pin2 GND; ayak izi alt yüze çevrilir. Bu numaralar projeye aittir. 7 × 4 mm montaj kutusu bizim tahsisimizdir; Harwin'in önerdiği PCB ayak izi değildir. Kaynak çizimlerden **P19-2221** ve **S19-501** dış deney düzeneği adayları seçildi; satın alma veya son ürün onayı yoktur.

[Prob çizimi P19-XX21 issue6](https://content.harwin.com/asset/943a31c2-15c0-4a3e-9c71-08412a4560fb/DRG-01938-Technical-Drawing-Datasheet-P19-XX21-pdf.pdf) ve [kovan çizimi S19-501 issue5](https://content.harwin.com/asset/d6edcbce-8b1e-4756-a304-1826bf0b228a/DRG-02209-Technical-Drawing-Datasheet-S19-501-pdf.pdf) PDF olarak indirilip görsel incelendi; hash'leri manifestte tutulur. Kopyaları dağıtılmaz. P19 kaynağı tek PDF sayfasında çizimin 2/2 sayfasını içerir. İki ondalıklı genel ±0,10 mm tolerans, Ø1,50 başa ve 1,50 + 2,54 mm serbest uzamaya uygulandı. [IS-41](https://content.harwin.com/m/2f741dfef029b620/original/IS-41-IS-41-ATE-Spring-Probes-Instruction-Sheet.pdf) prob gövdesinin kovan ağzıyla aynı hizada oturtulmasını tarif eder.

## Erişim ve kuvvet

PCB alt yüzü kasa dış tabanından 2,6 mm yukarıdadır. Nominal 2/3 strokta probun serbest 4,04 mm çıkıntısı 2,347 mm'ye iner. Bu nedenle kovan ağzı dış tabandan **0,253 mm içeri girmelidir**; dış tabana sıfır koymak hedef sıkışmayı sağlamaz. Ø2,4 mm kasa delikleri yalnız öneridir, mevcut kasa STL'sinde açılmamıştır. Kovanın 17,4 mm gövdesi harici yuvada kalır; bilekliğe eklenmez.

±0,10 mm PCB yüksekliği, ±0,10 mm durdurucu ve ±0,20 mm uzama varsayımlarıyla sıkışma **1,293–2,093 mm** olur. En kısa 2,44 mm strokta 0,347 mm pay kalır. Tasarımın radyal hizalama bütçesi 0,20 mm, pad/delik yarıçap kaybı 0,05 mm'dir. En büyük Ø1,60 mm prob başıyla pad kenarında 0,05 mm, delikte 0,15 mm pay kalır. Bunlar üretici montaj toleransı garantisi değildir.

İki prob nominal olarak **1,76 N yukarı kuvvet** uygular. Katalog çalışma noktasındaki toplam üst kuvvet 2,12 N'dur; diğer sıkışmalara genellenemez. PCB'nin üstünden kuvvet alan bir tutucu ve kasaya yük yolu gerekir. Altta bir destek koymak yukarı itilmeyi tek başına durdurmaz. Üst tutucu bu taslakta tasarlanmadı ve karşı yüzdeki parça alanı hesabına dahil edilmedi.

## Güç ve yerleşim etkisi

Probun 3 A anma değeri, şarj girişinin hesaplanan 0,923 A üst sınırından büyüktür. Bununla birlikte her temasta 100 mΩ katalog sınırı, çiftte yaklaşık **0,185 V düşüm ve 0,170 W ısı** demektir. Bu sınır 2/3 strokta verilir; tüm tolerans aralığında doğrulanmış değildir. Kablo/koruma düşümleri, adaptör toleransı, BQ25628 giriş gerilim eşiği ve sıcaklık birlikte kontrol edilmeden tam şarj akımı garanti edilmez.

J1'in önceki 6 × 4 mm yer tutucusu 24 mm² idi; yeni 7 × 4 mm kutu 28 mm² ister. **4 mm² daha fazla alan** gerekir; alan kazancı iddiası yoktur. Küçük eSIM birlikte yerleşim sonucu bu yeni arayüzle yeniden hesaplanmadı; o kartta hâlâ eski yer tutucu bulunur. Üst tutucu, mühürleme, ters takmayı engelleyen mekanik anahtar, giriş ESD/ters polarite koruması, temas kaplaması ve aşınma testleri ayrıca gerekir. 7 × 4 mm tüm bağlantının nihai alanı değildir.

Selektif sert altın kaplama ve temizlenebilir temas yüzeyi değerlendirilmelidir; standart PCB kaplamasının kullanım ömrü varsayılmadı. Bu kuponda via veya lehim temas yüzeyine taşınmaz. Kasa altındaki açıklıklar su/ter bariyerini keser: kapalı son ürün için mühürlü geçiş veya ayrı temas taşıyıcısı gerekecektir. Şarj ARM direnci R5'in DNP durumu korunur; doğrulanmış pil/NTC/şarj profili olmadan şarj etkinleştirilmez. J201 USB servis padleri bu bağlantının yerine kullanılamaz.

## Yeniden üretme

```bash
source scripts/env.sh
python3 scripts/hardware/build_v11_charge_contacts.py
python3 scripts/hardware/check_v11_charge_contacts.py
python3 scripts/hardware/preview_v11_charge_contacts.py
```

Kontrol: 252 mevcut footprint'in konum/yön/net eşleşmesi, yeni iki padin boyutu/aralığı/katmanı, pasta yokluğu, temas erişimi ve tolerans hesabı. Fiziksel şarj, DRC kapanışı, tam gövde sığması veya ölçülmüş ağırlık sonucu değildir.
