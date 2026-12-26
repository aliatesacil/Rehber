# Rev A kartı: yerleşim ve iz denemesi

23 Aralık 2026. **Bu bir sığma denemesidir. Üretime gönderilecek kart değildir; kart yapılmadı, hiçbir değer ölçülmedi.**

Soru: 16,6 × 24,4 mm'lik kartta parçaların sığdığı biliniyordu. Aralarındaki izler de sığar mı?

**Cevap: Evet.** Gerçek kılıflar ve şemadaki hatlarla bütün bağlantılar çekildi (364 ped, 78 hat). KiCad denetimi (DRC) saklanan kartta 0 hata, 0 çekilmemiş bağlantı ve 5 uyarı veriyor (4'ü kılıf kitaplığı, 1'i serigrafi). Aynı yerleşim, daha önce hiç kullanılmamış 10 tohumla (136–145) denendi:

- **5'i bütün kuralları birden tutuyor.** Kalan 5'inde: dördünde düşürücünün giriş kondansatörü `C211` 2,5 mm sınırını aşıyor (2,8–5,2), birinde pil sıcaklığı hattı dolaşıyor; bu dördün birinde (144) ayrıca bir bağlantı çekilemedi ve `U2.9` ağır akım kuralına takıldı.
- **9'unda bütün bağlantılar çekildi.** Anten kuralı 10'unun 10'unda tuttu: hat yalnız üst katmanda, geçişsiz, altındaki toprak kesintisiz, boyu 7 mm'nin altında.

"Eksiksiz" sayımı 23 Aralık'ta beş kuralla sıkılaştı: dar bakır köprüsü; şarj yongasının (`C204`, `C207`) ve düşürücünün (`C211`) kondansatör yolları; anten hattının boyu; işlemcinin 46. bacağının kendi geçişi; pil sıcaklığı hatlarının boyu (en çok 5 mm). Son ikisi bağımsız denetimin bulduğu kusurlardan çıktı. Sayılar bu yüzden önceki sürümlerle karşılaştırılamaz.

**Hangi kart saklandı?** Eksiksizler içinde 136. Önce yalnız gerilim düşümüne bakılıyordu ve hassas hatları uzun bir kart seçilmişti. Şimdi bütün kondansatörlerin bakır yolu, `C211`'in toprağı, USB çifti, kamera saati ve pil sıcaklığı hatlarının toplamı en kısa olan alınıyor (99 mm; öbür eksiksizler 99–106).

**Ağır akım kuralı:** seçilmiş 11 pedin (pil, şarj yongası, düşürücü girişi, bobinler, işlemcinin 46. bacağı ve `C100`) her biri istenen sayıda geçişle düzleme iner. Geçiş, pedin her kenarından 1,2 mm büyütülmüş dikdörtgenin içinde olmalıdır.

![Yerleşim ve izler](onizleme.png)

## Sayılar

| Konu | Değer |
|---|---|
| Katman | 6: dördü iz, biri toprak, biri besleme düzlemi (3,2 V, içinde pil hattının iki parçası). Kalınlık 0,8 mm |
| İz ve boşluk | 0,1 mm; güç ve 3,2 V izleri 0,3 mm; anten hattı 0,17 mm; geçiş 0,3 / 0,15 mm; kenara 0,2 mm; iki bakırın birleştiği yer en az 0,1 mm (yuvarlama payıyla 0,095) ([v64 kartındaki JLC sınırları](../../v10/research/v64-esp32-host/README.md)) |
| Geçiş deliği | 268 (29'u `U1`'in toprak pedinde); bir bölümü pedin içinde, bu yüzden **ped içi dolgulu geçiş** gerekir |
| Doluluk | %78 (kılıfta çizilen avluyla). Bütçedeki %82, avluları 0,09 mm büyük alır |
| Gövde kuralları | Yükseklik, nabız adası, kamera esnek devresi, şarj yayları ve kenar payı uygun |

## Şarj yayları gerçek ölçüsüyle girdi

İlk yerleşimde (23 Aralık, sabah) şarj teması 1 mm'lik temsilî bir pedden ibaretti. Seçilen yay (Harwin S7271-45R) oraya sığmıyordu. Üreticinin çizimi (yayın 3) okundu ve yerleşim yeniden yapıldı:

- Yay 3,50 × 1,50 mm'dir. Önceki notta yazan 2,95 × 1,5 mm yalnız lehim pediydi.
- Değme noktası ortada değil, bir ucundan 0,92 mm içeridedir. Yan yayların uzun ucu dışa, ortadakininki sola bakar.
- Tabandaki yan pedler bileğin yayına dik durur; uçları düz kesilince ortaları bedene göre x = ±5,12–5,29 mm'ye düşer (bugün ±5,09–5,19). Yan yaylar ±5,20'ye kondu; eski ±5,00 en küçük bedende 0,29 mm kaçırıyordu.
- **Koşulu var:** gövdedeki üç ped ucu z = 1,05'te düz kesilmeli. Bu, gövde çizimine henüz işlenmedi ([denemesi yapıldı](../../../mechanical/v84-hissedilmez/ped-ucu-denemesi/README.md)). İşlenmeden boşluk 1,85–2,09 mm'dir: serbest boyu 2,00 mm olan yay küçük bedenlerde değmez, büyüklerde yeterli kuvvetle basmaz.

Şarj yongası `U2` bu yüzden kart kenarından içeri alındı ve döndürüldü. Yolda birkaç aday elendi: birinde `C106` ve `C200` bacaklarından uzaklaşmıştı, birinde pil bacağı tek geçişe kalıyordu, birinde kristal hattı bir tohumda 38 mm dolaşıyordu.

## İz direnci: bulundu ve yarıdan aza indirildi

[Güç hesabı](../README.md#pil-ve-güç), en kötü izinli anda işlemciye 3,057 V kaldığını söylüyordu. Sınır 3,0 V, yani pay 57 mV. O hesapta bakırın direnci yoktu.

**İlk deneme** pil akımını 0,3 mm'lik izlerle taşıdı ve payın neredeyse tamamını bitirdi. Sonraki denemeler 3,2 V düzleminden pil hattına iki parça ayırdı ve ağır akım taşıyan pedlerin çoğuna ikişer geçiş koydu (sıkışık olan `L100`'e bir). Bu klasördeki kart sonuncusudur.

| Yol | İlk deneme | Şarj yaysız yerleşim | Bu kart |
|---|---|---|---|
| Pil pedleri → şarj yongası | 14,4 mV | 5,4 mV | 6,0 mV |
| Şarj yongası → düşürücü | 25,8 mV | 6,0 mV | 5,5 mV |
| Aynı yolda hoparlörün akımı | 5,3 mV | 1,2 mV | 1,4 mV |
| Düşürücü → bobin → `L100` | 3,8 mV | 4,8 mV | 5,3 mV |
| `L100` → işlemci bacağı | 4,8 mV | 4,6 mV | 1,6 mV |
| Toprak dönüşü | 1,4 mV | 1,0 mV | 0,6 mV |
| **Toplam** | **55 mV** | **23 mV** | **21 mV** |
| **İşlemciye kalan** | 3,002 V | 3,034 V | **3,037 V** |

Düşüm 10 tohumda 18–21 mV; ayarda kullanılan tohumların birinde 26 mV çıktı. Saklanan kartta 20,5 mV.

### Kesme gerilimi: 3,68 V yetmez, 3,70 V gerekir

Tasarım hedefi 3,05 V. Pilin kesme gerilimi bugün 3,66 V. İki kayıp daha var:

- **Düşürücünün anahtarı.** Hesaptaki 0,60 Ω, girişi 3,6 V iken geçerli. Pil boşalınca giriş ≈3,42 V'a iner, direnç ≈0,62 Ω olur. Veri sayfası 3,6 V'un altını tabloda vermiyor; bu değer tablodaki iki noktadan uzatıldı.
- **Sıcaklık.** Kart 60 °C'de ise bakırın ve bobinlerin direnci ≈%15 artar.

| Kesme | Yalnız bakır | + düşük girişli anahtar | + kart 60 °C'de |
|---|---|---|---|
| 3,66 V (bugün) | 3,037 V | 3,025 V | 3,011 V |
| 3,68 V | 3,057 V | 3,046 V | 3,033 V |
| **3,70 V** | 3,077 V | 3,068 V | **3,054 V** |

- 3,0 V sınırı her satırda tutuyor. 3,05 V hedefi bütün sütunlarda yalnız 3,70 V ile tutuyor.
- Hesap güvenli yöndedir: soğuk pilin direnciyle sıcak yonganın direnci birlikte alındı; ikisi aynı anda olmaz.
- 3,70 V **en az** değerdir: saklanan kartta 60 °C'de pay 4 mV'tur, en kötü tohumda (26 mV) ise ≈3,048 V kalır ve hedef 2 mV kaçar. Pil ölçümünün hatası hesapta yok; üretici kaplamayı ince yaparsa düşüm birkaç mV artar.
- **Değişiklik yapılmadı.** Kesme gerilimi gerçek yerleşimden sonra seçilmeli.

Bedeli: 3,2 V düzlemi artık tek parça değil; `U3`'ten işlemciye akım düzlemin çevresinden dolaşıyor.

Bu bir hesaptır: 20 °C bakır, dış katman 35 µm, iç katman 17,5 µm, delik kaplaması 18 µm (varsayım; üretici teklifi yok). Düzlem 0,1 mm aralıklı direnç ağı olarak çözülür. Formülü bilinen levhada yöntem direnci hiç az göstermedi, en çok %35 fazla gösterdi (deliğin ızgaradaki yerine göre; temas başına ≈0,2 mΩ).

**Bağımsız inceleme (23 Aralık, ayrı bir yapay zekâ oturumu; ilk yerleşimlerden birinde):** bu kodu kullanmadan, bakırı 0,025 mm ızgarayla çözdü; ilk kayıttaki 21,5 mV yerine 19,7 mV buldu. Bu sayfanın ilk sürümündeki "3,68 V ile tutar" cümlesinin yanlış olduğunu, hoparlör akımının sayılmadığını ve kayıttaki ölçümlerin yinelenmediğini gösterdi. Üçü de düzeltildi.

## Yerleşimin öğrettikleri

1. **`U1` ve `U2` kart kenarına yapışamaz.** Kenara bakan bacakların çıkması için `U1`'e en az 0,6, `U2`'ye 0,9 mm bırakıldı. `U2`'nin altında artık yay pedi var; geçişler oradan inemez.
2. **`J5` anten konnektörünün altı bütün katmanlarda boş kalmalı.** Eski dizilimde kristal ve bir kondansatör tam oradaydı.
3. **`U6` ses yongasının ortadaki bilyesi** yalnız pedin içindeki geçişle çıkar. Kartın öbür yüzünde o noktaya parça konamaz.
4. Güç izi 0,4 mm yapılırsa bazı yonga bacaklarına girmez; oralarda iz daralmalı.

## Üretici kurallarıyla karşılaştırma

23 Aralık'ta ayrı bir yapay zekâ oturumu kartı şarj yongasının, düşürücünün ve işlemcinin yayımlanmış yerleşim kurallarıyla karşılaştırdı ([BQ25628](https://www.ti.com/lit/ds/symlink/bq25628.pdf), [TPS62840](https://www.ti.com/lit/ds/symlink/tps62840.pdf), [ESP32-S3 kılavuzu](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html)). O güne kadar uzaklıklar pedden pede düz çizgiyle ölçülüyordu; bakırın dolaştığı yol görünmüyordu. Artık kayda bakır boyunca uzunluk da yazılıyor (`bakir_yolu_mm`; geçişin derinliği dahil değil).

**Düzeltilenler**

| Ne | Önce | Şimdi |
|---|---|---|
| **Anten hattı** `U1` → uyum devresi → `J5` | 10 mm, üç katman, 3 geçiş, altının %20'si topraksız | **6,4 mm, yalnız üst katman, geçişsiz, altı tümüyle toprak** |
| Kristalden işlemciye (`Y1` → `U1`) | 3,4 mm | 0,5 mm |
| Kristalin kondansatörleri `C109` ve `C108` | 3,6 ve 2,6 mm | 1,2 ve 1,2 mm |
| Şarj yongasının küçük kondansatörü `C207`, toprak yolu | 5,4 mm | 0,9 mm |
| Şarj girişinin kondansatörü `C204`, besleme yolu | 11,6 mm (düz çizgi 1,2 mm) | 0,9 mm |
| İşlemcinin 46. bacağı → 10 µF kondansatörü `C100` | 23 mm (altı `VSYS` düzlemiydi) | 3,6 mm |
| İşlemcinin toprak pedindeki geçiş (kural: en az 9) | 5 | 29 |

**Anten hattı nasıl düzeldi?** `J5` konnektörü dirsek ucundan kamera tarafına, `U1`'in anten bacağının hemen yanına taşındı. `U1` 0,8 mm sağa kaydı, uyum devresi (`L101`, `C110`, `C111`) üst yüzde ikisinin arasına girdi. 112 parçanın 80'i oynadı. Yerleşimi ayrı bir yapay zekâ oturumu buldu; sayıları burada yeniden ölçüldü.

**Anten kablosunun önü nasıl açıldı?** İki adımda:

| Yerleşim | Kablo → `U1` | Kablo → bobin | Anten hattı |
|---|---|---|---|
| İlk hâli | 0,08 mm içine giriyor | 0,09 mm | 4,0 mm |
| Ara adım (`U1` 0,2 mm sağa) | 0,12 mm | 0,09 mm | 4,6 mm |
| **Bugünkü** (`J5` 0,2 mm sola; `C111`, `L101`, `C110` kablonun solunda tek sıra) | **0,32 mm** | **0,39 mm** | **6,4 mm** |

Bedeli anten hattının uzamasıdır; en çok `U1` ile bobin arası uzadı (0,7 → ≈2 mm, bağımsız denetim). `J5` ile motor payının 0,15 mm'lik kesişimi ise ortadan kalktı. `J5`'in en yakın pedi kart kenarından 0,225 mm içeride (kural 0,2).

**46. bacak nasıl gözden kaçtı?** Denetim yalnız adı yazılı birkaç kondansatörü bakır boyunca ölçüyordu; `C100` düz çizgide 3,5 mm, bakırda 23 mm idi. Kusuru bağımsız denetim buldu. Nedeni besleme düzleminin çizimiydi: `VSYS` parçası bacağın altından geçiyordu. Sınırı 1,4 mm sağa çekildi. Artık 35 kondansatörün hepsi bakır boyunca ölçülüp kayda yazılıyor (`kondansator_bakir_yolu_mm`), geçişin çevresinde kalan 0,07 mm²'lik bakır halkası da düzlem sayılmıyor.

**50 Ω henüz kesin değil.** İz 0,17 mm. Üst katmanla toprak arası 0,099 mm ve εr 4,1 **varsayılırsa** ≈51 Ω eder. Üreticinin katman dizilimi alınınca genişlik yeniden hesaplanmalı; ara 0,07 mm çıkarsa iz ≈0,12 mm olur.

**Gerçek kartta düzeltilmesi gerekenler** (bu denemede duruyor)

1. **`J5`'e uyan antenlerin hiçbiri** 3 mm'lik metalsiz bölge ölçütünü tutmuyor ([ölçüm ve seçenekler](../../../mechanical/v84-hissedilmez/anten-yeri-denemesi/README.md)).
2. **Düşürücünün giriş kondansatörü.** `C211`'in toprak ucu `U3`'e 1,9 mm. Üretici bunu en önemli yol sayar, bacağın dibinde olmalı.
3. **Şarj yongasının büyük kondansatörü.** `C200` 3,3 mm, toprağı 5,8 mm uzakta (önceki yerleşimde 5,0). İncelemede yaklaştırılması denendi; dört tohumun dördünde üç bağlantı çekilemedi.
4. **Kristalin öbür hattı** (`Y1` → `R109`) 3,3 mm ve kristal alt yüzde olduğu için geçişli. Kural geçiş istemez. Üst yüzde yer görülmedi.
5. **Uzaklaşan kondansatörler:** kameranın `C406`'sı 1,3 → 3,5 mm, hoparlör sürücüsünün `C600`'ü 1,4 → 2,4 mm, işlemcinin `C103`'ü 0,2 → 1,4 mm. Anten hattının bedelidir.
6. **Şarj yongasının bobin hattı** 7,0 mm ve toprak bacağı tek geçişli. Kural geniş iz ve çok geçiş ister. Kamera saati hattı da 5,0 → 6,6 mm uzadı.
7. **Düzleme uzak besleme bacağı:** işlemcinin 20. bacağı da `VSYS` parçasının üstünde; kendi kondansatörü `C104` 0,8 mm'de, 3,2 V düzlemi 4 mm uzakta. 46. bacak aynı kusurdan düzeltildi. Açılış hattının `C103`'ü bakır boyunca 12 mm uzakta (düz çizgide 1,4): 10 ms'lik gecikmeyi değiştirmez, kısa sıçramaları süzmesi zayıflar.
8. **Gürültüye yakın yerler** (bağımsız denetim; yalnız geometri, benzetim yapılmadı): `LED_PWM`'in bir geçişi anten hattına 0,23 mm; `TS_BIAS` şarj bobininin hattının yanında 0,57 mm gidiyor (0,12 mm arayla); şarj bobininin bir geçişi `C201`'in altında. `BAT_NTC`, pil gerilimi ve kristal hatlarının yanında gürültülü hat yok.
9. Dış katmanlarda toprak dolgusu yok.

## Kart gövdeye giriyor mu?

**Ölçülen 26 gövde parçasının hiçbiriyle çakışmıyor.** 112 parça, üç şarj yayı, titreşim motoru ve kart, v84 gövdesinin 26 parçasıyla (kabuk, piller, kamera, tuşlar, contalar…) 7 bedende üç boyutlu karşılaştırıldı: hepsinde 0,000 mm³. Hoparlör, mikrofonlar ve kart dışında her parça gövdeden en az 0,2 mm uzakta. Bilerek bozulan 8 yerin 8'ini denetim yakaladı; biri bile bulunmazsa betik sonucu geçersiz sayar. Kayıt: [govde-carpisma.json](govde-carpisma.json); parçalar kutu olarak alındı, yükseklikler bütçeden.

İki açık bulgu:

- **Şarj pedlerinin uçları gövdede hâlâ eğri.** Kartta yayların yeri açıldı; gövde çizimindeki yaylar ise 1 mm çaplı temsilî silindirdir. Ped uçları z = 1,05'te düz kesilmeden yan yaylar yeterli kuvvetle basmaz. Bu kesim ölçümde yoktur.
- **`U9`'un yüksekliği** bütçede 1,10 mm. Aynı kılıf ailesinin en çok değeri 1,45 mm; denetim 1,45 ile yapıldı ve yine sığdı. Parçanın kendi çizimi teyit edilmedi.

Bakılmayanlar:

- **Çizimde olmayanlar:** tuş ve LED esnek devresi, anten ve kablosu, teller, pil koruma devresi, kapak mıknatısı, lehim ve dizgi sapması.
- **Kartı yerinde tutan parçalar:** ana gövde çiziminde yok. [Ayrı denemede](../../../mechanical/v84-hissedilmez/kart-tutucu-denemesi/README.md) çizildi ve bu kartla yedi bedende ölçüldü; değdikleri yerlerde kartta parça yok.
- **Rev B parçaları:** gövde çiziminde nRF9151 ve eSIM de duruyor. Rev A'da takılmazlar, bu yüzden ölçülmediler; Rev A'nın parçaları onların yerini kullanır.
- **Ara konumlar:** basılı tuş ve yarı açık mahremiyet kapağı. Parçalar anma ölçüsüyle alındı, üretim payı yok.

## Bu deneme neyi göstermez

- **Dört parçanın pedleri geçicidir:** tuş/LED esnek devresi (`J6`), hoparlör (`LS1`) ve iki mikrofon (`MK1`, `MK2`). Parça ya da kılıf seçilince yer ve iz değişir.
- Anten hattının 50 Ω olduğu yalnız varsayılan katman dizilimiyle hesaplandı; antenin verimi hesaplanmadı. Yeri ve kablosunun yolu [ayrı ölçüldü](../../../mechanical/v84-hissedilmez/anten-yeri-denemesi/README.md).
- Altı kondansatör bacağından 2,6–3,7 mm uzakta (ped ortaları arası düz çizgi; `C200`, `C201`, `C100` ve `C210` yongalarının öbür yüzünde, akım geçişten de geçer): `C201` 3,7, `C406` 3,5, `C100` 3,5, `C200` 3,2, `C801` 3,1, `C210` 2,6. `C200` ve `C201` şarj yongasının büyük kondansatörleridir; şarj yongasının dört yanı dolu olduğu için yaklaştırılamadı (önceki yerleşimde 1,3 ve 2,3 mm). Küçük `C207` ikisinin arasında, bacakların dibindedir.
- Isı, gürültü, kamera hattının zamanlaması ve dizgi sırası düşünülmedi.
- Dar bakır köprüsü önceki kartta 15 yerdeydi (en darı 0,01 mm), bu kartta yok. İz artık pede köşeden değil, ucu bütünüyle içeride bitiyor; geçiş kendi pedine kenarından teğet değemiyor. Geliştirmedeki 20 tohumun 2'sinde yine çıktı.
- İnsan incelemesi yok.

Bu yüzden G2 kapısı **geçilmedi**; yalnız en büyük sorusu ("iz sığmazsa gövde büyür mü?") olumlu cevaplandı. Pay azdır: dört geçici parçadan biri büyürse deneme yinelenmeli.

## Dosyalar

| Dosya | İçerik |
|---|---|
| [yerlesim.json](yerlesim.json) | 112 parçanın yeri, yüzü, dönüşü |
| [rev-a-deneme.kicad_pcb](rev-a-deneme.kicad_pcb) | İzleriyle kart (KiCad 9) |
| [sonuc.json](sonuc.json) | 10 tohumun sonucu ve saklanan kartın ölçüleri |
| [govde-carpisma.json](govde-carpisma.json) | Gövdeyle üç boyutlu çakışma ölçümü |

Üretici: [v84_rev_a_board.py](../../../scripts/hardware/v84_rev_a_board.py) (yerleşim), [v84_rev_a_route.cpp](../../../scripts/hardware/v84_rev_a_route.cpp) (iz), [v84_rev_a_measure.py](../../../scripts/hardware/v84_rev_a_measure.py) (KiCad'siz ikinci okuma), [v84_rev_a_body.py](../../../scripts/hardware/v84_rev_a_body.py) (gövdeyle çakışma). İkinci okuma KiCad'den katıdır: 90 deneme kartında aynı sayıyı buldu, elle bozulan 200 kartta ise kopuk bir hattı hiç bağlı saymadı ama çoğunda KiCad'den fazla eksik saydı.

```sh
P=.tools/placement-python/bin/python
$P scripts/hardware/v84_rev_a_board.py --record                 # KiCad 9 ister (pcbnew PYTHONPATH'te, kicad-cli PATH'te); ≈2 dakika
$P -W error -m unittest tests/placement/v84_rev_a_board_test.py # KiCad istemez
$P scripts/hardware/v84_rev_a_body.py                           # gövdeyle çakışma; openscad PATH'te, 11–17 dakika
$P scripts/hardware/v84_rev_a_body.py --check                   # kayıt güncel mi (OpenSCAD istemez)
```
