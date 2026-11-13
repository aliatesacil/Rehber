# Sağlık sensörü kristali — KiCad v24

24 Ekim 2026. [Projeyi](rehber-v24-health-crystal.kicad_pro) KiCad9 ile açın. Y1501'e **NDK NX1610SE, 32,768 kHz, STD-MUD-6** sipariş kimliği ve üreticinin güncel1610 ayak izi eklendi. NDK siparişte model/frekans/şartname numarasını birlikte ister; doğrulanmamış bir birleşik SKU uydurulmadı. `MPN=NX1610SE`, `Manufacturer_Specification=STD-MUD-6`, `Order_Identity` alanları birlikte kullanılır. Devre henüz üretime uygun değildir.

## Seçim ve kaynak ayrımı

[Güncel NDK veri sayfası NDKX01-00011-002](https://www.ndk.com/en/products/upload/lineup/pdf/NDKX01-00011_en.pdf) sayfa2'de STD-MUD-6 için CL6pF ve azami60kΩ ESR verir. Sayfa4'te paket1,6±0,1 ×1,0±0,1 ×0,45±0,05mm; önerilen iki bakır pad0,5×1,0mm, aralarındaki boşluk0,6mm'dir. Pin1 solda, pin2 sağda üst görünüş kullanılır. Maskede25µm genişleme ve1:1 pasta açıklığı **proje seçimidir**, üreticinin doğruladığı stencil süreci değildir.

[NDK'nın2003B kataloğu](https://www.ndk.com/images/products/catalog/c_NX1610SE_e.pdf) C0 için tipik1,55/azami1,85pF verir. **Güncel9 sayfalık belgede C0 satırı yoktur.** Eski katalogdaki2,05×1,20mm çizim güncel1,6×1,0mm çizimle uyuşmaz; ayak izinde eski ölçüler kullanılmadı. Sipariş öncesi teslimat şartnamesinde C0 sınırının geçerliliği ayrıca doğrulanmalıdır. Kaynaklar yerel olarak `sources/` altında, SHA256'lar `source-review.json` içindedir; tam üretici PDF'leri inceleme ZIP'ine eklenmez. Paket çizimi ve eski katalog tablosu render edilerek gözle incelendi.

[MAX32664 veri sayfası](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf) saat koşulları32,768kHz/CL6pF/ESR<90kΩ/C0<2pF'tir. Bu adayın ESR sınırı uyar; C0 uyumu yukarıdaki eski katalog sınırının teslimat şartnamesinde korunmasına bağlıdır. U1502 A2/32KIN ile Y1501 pin1, A1/32KOUT ile pin2 bağlıdır; ilave yük kapasitörü eklenmedi. Gerçek başlangıç, frekans, parazitikler, sürme gücü, sıcaklık ve servo/LTE etkisi ölçülmedi. Çalışan osilatör veya sağlık ölçümü iddiası yoktur.

## Native kontrol

**354 şema elemanı /354 PCB ayak izi**, eksik ayak izi ve şema–PCB parity bulgusu0. Önceki353 ayak izinin tam dosya nesneleri, bütün pin–işlev–ağ eşleşmeleri, net kimlikleri, yollar/vialar/alanlar/kenarlar/kurallar korunur. Y1501'in pad ölçüsü, yönü, ağları ve iki yerel bakır/yol/via kısıt bölgesi native KiCad verisinden kontrol edildi.

**ERC0, DRC315**; kristal yeni DRC bulgusu eklemez. Önceki U1561'in8 açıklık bulgusu dahil315 bulgu çözülmüş değildir. Tam grafikte **917 çekilmemiş bağlantı kenarı** vardır; raporlanan499 bağlantı maddesi tam sayı değildir. `native-check.json`, `erc.json`, `drc.json` kanıtları içerir. Tüm ayak izlerinin bulunması tam BOM uygunluğu veya tamamlanmış yerleşim anlamına gelmez. `bom.csv` tüm354 referansın değer/üretici/parça/şartname/ayak izi alanlarını dışa aktarır; boş satın alma alanları ayrıca tamamlanmalıdır.

Y1501 **x318/y145mm, gövde dışında inceleme konumundadır**. Lehim pedleri arasındaki merkez bölge üst bakırda yol/via/pad/dolguya kapalıdır; tüm azami paket izdüşümü üst bakırda via/dolguya kapalıdır. Dışa kaçış için pad bölgelerinde yol izni vardır. Bu kurallar nihai kısa/temiz yönlendirme, ekranlama veya EMI bağışıklığı kanıtı değildir.

Azami0,50mm paket yüksekliği batarya üstündeki0,49mm tahsisten0,01mm fazladır; lehim/tolerans/montaj payı da eklenmelidir. Kristal o bölüme sığmış sayılmaz. Batarya, servo ve kamera tamamen ana gövdede kalır. Kapalı47×41×9,85mm ve kordon/toka dahil60g hedefleri, tam ağırlık ve ergonomi doğrulanmadı. Firmware bu aşamada değişmedi; mevcut sağlık uygulaması ölçülmüş profil olmadan otomatik başlamaz, LED ve hub başlatma henüz tamamlanmadı.
