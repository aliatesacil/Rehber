# Küçük eSIM için koşullu bağlantı incelemesi

**Bu 8 × 8 mm kart, ST4SIM-300M WLCSP24 pedlerinden bağlantı çıkarmayı inceleyen ayrı bir KiCad çalışmasıdır. Ana bileklik kartına uygulanmadı; üretime hazır değildir.** Hedef gövde 47 × 41 × 9,85 mm, kordon/toka dahil ağırlık en fazla 60 g olarak korunur. Ana kartın 62 yerleşim çakışması ve fiziksel doğrulama eksikleri devam ediyor.

[KiCad projesi](esim-escape-review.kicad_pro) · [Şema](esim-escape-review.kicad_sch) · [PCB](esim-escape-review.kicad_pcb) · [Önizleme](preview/escape.png) · [Bağlantı denetimi](reports/check.json) · [Kaynak ve sınırlar](manifest.json).

Önceki [sayısal alan kutusu](../compact-esim/README.md) çalışmasından farklı olarak burada 24 numaralı eSIM pedi, yedi test çıkışı, 26 bakır yol ve yedi F.Cu–In1.Cu mikrovia bulunur. VCC, GND, ISO veri/saat/reset ve isteğe bağlı iki I²C hattı ayrı çıkışlara bağlanır. Beş kullanılmayan IO pedi bağlantısızdır; bu, nihai parça için onaylanmış elektriksel durum değildir. I²C çıkışlarının bulunması bileklik işlemcisine bağlantı veya profil yükleme işlevi sağlandığı anlamına gelmez.

## Doğrulanan bölüm

KiCad ERC: **0 ihlal**. DRC: **0 ihlal / 0 açık bağlantı**, ihlal istisnası yok. Native PCB ve dışa aktarılan şema netlistindeki 26 bağlı pad-net eşleşmesi aynı. Ayrı yol/uç noktası denetimi, yedi ağın her birindeki bütün gerekli pedlerin birbirine ulaştığını kontrol eder. Bu sonuçlar yalnız çizilen koşullu bağlantı modeline aittir; üretici pin yönünün veya donanım çalışmasının doğrulaması değildir.

Önizleme native PCB koordinatlarından üretilmiştir; şema ve önizleme görsel olarak incelendi. F.Cu üzerindeki GND yolları ile In1.Cu sinyal yolları üst üste gösterilir. [Görsel denetim kaydı](reports/visual-review.json), üreticinin paket çiziminin **görülemediğini** ayrıca kaydeder.

## Açık kalan kararlar

- **A1 yönü doğrulanmadı.** ST DB5207 Rev5 sayfa 17–19 ve 23 metin/tablo verileri okunabildi; PDF indirme ve ekran görüntüsü araçları kullanılabilir paket çizimi sağlamadı. A–F soldan sağa, 1–4 yukarıdan aşağıya varsayımı dosyalarda açıkça işaretlidir. Bu varsayıma göre geçen kontroller, varsayımın doğru olduğunu kanıtlamaz.
- **HDI üretim süreci onaylanmadı.** Bakır ped çapı 0,225 mm; maske açıklığı 0,275 mm; yol 0,080 mm ve açıklık 0,075 mm. Önerilen dolu/kapalı lazer via-in-pad bakırı 0,200 mm, deliği 0,100 mm'dir. Ped ile via bakırının yarıçap farkı yalnız **0,0125 mm**; hizalama toleransı, ilk dielektrik kalınlığı, kapama/dolgu, lehim ve montaj verimi üreticiyle doğrulanmalıdır. Mevcut dört katman tanımı üretim katman dizilimi onayı değildir.
- **Besleme süzmesi kartta yok.** Üreticinin önerdiği 100 nF + 1 µF, bu incelemede harici test düzeneğine bırakılmıştır. Fiziksel test düzeneği yapılmadı. Ana devrenin mevcut 680 nF sapması çözülmüş sayılmaz; kondansatörler ve bağlantıları dahil edilmeden alan kazancı kullanılamaz.
- **Kesin sipariş kodu ve operatör profili yok.** WLCSP sürümü için satın alınabilir SKU, profil/başlangıç bağlantısı, modem uyumu ve kullanılmayan pin durumları açık. Bu kart eSIM'i etkinleştirmez ve Türkiye IMEI uygunluğunu kanıtlamaz.

Ana karttaki ST4SIM-200M/MFF2 korunur. **Ana kart için kazanılmış alan: 0 mm².** İnceleme kartının 8 × 8 mm ölçüsü, nihai eSIM devresinin gereken alanı değildir; test çıkışları da bu ölçüye dahildir. Tam yerleşim, antenler, pil, kalınlık ve ağırlık için uygunluk iddiası yoktur.

## Kaynaklar ve diğer seçenekler

Paket ve pin tablosu: [ST DB5207 Rev5](https://www.st.com/resource/en/data_brief/st4sim-300m.pdf), sayfa 17–19/23; besleme süzmesi sayfa 10. Pad ve maske değerleri üretici önerisidir; via geometrisi ve 0,25 mm montaj avlusu bu çalışmanın doğrulanmamış tasarım seçimidir.

[Quectel EG800Q donanım kılavuzu V1.1](https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf), basılı sayfa 58'deki 3 mm modül–bileşen açıklığı önerisi korunur. [Nordic nRF93M1](https://www.nordicsemi.com/Products/nRF93M1), 15,8 × 17,7 × 2,4 mm gövde ve 3,3–4,5 V besleme aralığıyla ayrıca kaydedildi; belirtilen Wi-Fi/hücre konumlaması bağımsız GNSS ihtiyacını karşılamaz. Pilin alt gerilimi, geçici akım ve yazılım arayüzü çözülmediği için modem değiştirilmedi. [Karar kaydı](architecture-leads.json).

## Yeniden üretim

Depo kökünde, KiCad 9 Python/CLI ortamıyla:

```bash
source scripts/env.sh
python3 scripts/hardware/build_v11_esim_escape.py
study=hardware/v10/research/esim-wlcsp-escape
kicad-cli sch erc --format json -o "$study/reports/erc.json" "$study/esim-escape-review.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o "$study/reports/netlist.xml" "$study/esim-escape-review.kicad_sch"
kicad-cli pcb drc --format json -o "$study/reports/drc.json" "$study/esim-escape-review.kicad_pcb"
python3 scripts/hardware/check_v11_esim_escape.py
kicad-cli sch export svg -o "$study/preview/schematic" "$study/esim-escape-review.kicad_sch"
```

SVG'ler CairoSVG ile PNG'ye çevrildi. Geometri veya şema değişirse görsel inceleme ve `visual-review.json` yeniden yapılmalıdır.
