# REHBER — "Kolda hissedilmeyen bileklik" ergonomi araştırması ve eklemeler

4 Aralık 2026 · Soru: Bileklik en ergonomik nasıl yapılır? Kullanıcı bilekliği kolunda hissetmemeli. Deneyimi geliştirmek için ne yapılabilir?

## Kısa cevap

Bir bileklik ağırlığı yüzünden değil, **biçimi yüzünden hissedilir.** v83 zaten hafif (≈20 g). Ama düz 41 mm tabanı yuvarlak bileğe oturmuyor:

- Gövde yalnızca ortadaki şeride ve PPG kubbesine basıyor; çevresel kenarlar (kayış kulakları dahil) ciltten 10–13 mm havada kalıyor.
- Tepe basınç ≈14 kPa. Gün boyu hedef olan kılcal damar kapanma sınırı ≈4,3 kPa'nın 3 katından fazla.
- Kenarların üstü ciltten 14–16 mm yüksekte (gövde 9,85 mm, ama düz taban bilekten kalkıyor); bu kadar yüksek kenar yene takılır.
- Önkol boyu 47 mm; bileklik bilek çizgisini 3,5 mm aşıyor, yani bilek büküldüğünde ele değiyor.

Bunları gideren **v84-hissedilmez** gövdesi eklendi: alt yüzü bilek ekseni etrafında eğik ve 35 mm boyunda. Pil iki ince hücreye bölündü; tuşlar yanlarda, kamera sabit, PPG yaylı bir adada ve kayış standart 22 mm. Alt yüz **beş bedende** (XS–XL) üretiliyor; kullanıcı bedenini görmeden, **beden tarağıyla** seçiyor. Model 45 farklı bilekte (9 çevre × 5 kesit biçimi) her bileği kendi bedeniyle ölçtü: 44'ünde tepe basınç kılcal damar sınırının (≈4,3 kPa) altında, biri sınırda (4,32 kPa). Yazılım tarafında üç modül eklendi: cilt sıcaklığı koruyucu, kişiye göre titreşim gücü ve takılı/oturuş algılayıcı. Android'e sesli takma rehberi eklendi.

Bu rapordaki karşılaştırmalar CAD ve hesap modelidir. Basınç haritası, bilekte sıcaklık ölçümü ve kullanıcılı konfor denemesi henüz yapılmadı (bkz. [Doğrulanmayanlar](#doğrulanmayanlar-ve-sonraki-adımlar)).

## 1. Hissedilmezliği belirleyen etkenler

Giyilebilir ürün literatüründe konfor birkaç bileşene ayrılır: bağlantı/oturuş, basınç ve zarar hissi, hareket kısıtı, sıcaklık/ter ve kaygı ([Gemperle vd. 1998](#kaynaklar); [Knight & Baber 2005](#kaynaklar), Konfor Değerlendirme Ölçeği). Aşağıdaki tablo bunları ölçülebilir tasarım hedeflerine çevirir. Sıra, etkinin büyüklüğüne göredir.

| # | Etken | Neden hissedilir | Tasarım hedefi (v84) | Dayanak |
|---|---|---|---|---|
| 1 | Bileğe oturma ve basınç dağılımı | Düz taban eğri bilekte çizgi/nokta temas yapar; tepe basınç dokuda iz ve uyuşma bırakır | Alt yüz bilek eğrisinde; tepe basınç ≤ ~4,3 kPa, ortalama ≤ ~2,7 kPa (rahat kayış gerginliğinde) | Landis 1930: kılcal kapanma ≈32 mmHg (4,3 kPa); 20 mmHg (2,7 kPa) gün boyu hedef |
| 2 | Sallanma, kayma | Ağır ve yüksek ağırlık merkezi kolun her salınımında gövdeyi devirir; kullanıcı sürekli hareket hisseder | Ağırlık merkezi ciltten ≤ 4 mm; temas yaması geniş; sallanma güvenlik katsayısı ≥ 5 | Yürüyüşte bilek ≈1,5 g yanal ivme (varsayım) |
| 3 | Yükseklik, kenar | Yüksek kenar yene/kazağa takılır, masaya çarpar | Ciltten en yüksek nokta ≤ 11 mm, kenar ≤ 8 mm, yuvarlatılmış | — |
| 4 | Bilek bükümü | Uzun gövde bilek çizgisini geçerse ekstansiyonda ele batar (baston tutma, sandalyeden kalkma) | Önkol boyu ≤ 35 mm; distal kenar bilek kemiğinin bir parmak eni (≈15 mm) üstünde kalabilmeli; distal burun eğik | Üreticilerin "bilek kemiğinin bir parmak eni üstü" takma önerisi |
| 5 | Kütle | Kütle tek başına zayıf bir etken; asıl etkisi sallanma ve basınç üzerinden | Gövde ≤ 18 g (kayış hariç) | Fitness bantları 20–30 g kayışlı |
| 6 | Sıcaklık | Cilt teması 40 °C üstünde fark edilir; uzun temasta düşük ısı yanığı riski | Cilt tarafı ≤ 40 °C hedef; 43 °C'nin (IEC 62368-1, > 8 sa temas alt sınırı) altında kesin sınır | IEC 62368-1; giyilebilirde konfor sınırı ≈40 °C |
| 7 | Ter ve nem (mikroiklim) | Kapalı alt yüzde ter birikir, kaşıntı ve tahriş yapar | Alt yüzde boyuna nefes kanalları; nefes alan kayış; sökülebilir/yıkanabilir kayış | — |
| 8 | Gereksiz uyaran | Hiç hissedilmemesi gereken anda gelen titreşim, motor sesi, ısınma | Motor yok; titreşim kişiye göre ayarlı; takılı değilken ve sessiz saatte susar; güvenlik uyarıları hep güçlü | Levitt 1971; Karuei vd. 2011 (yürürken titreşim daha zor fark edilir) |
| 9 | Takıp çıkarma | Görme engelli kullanıcı yönü ve sıkılığı göremez | Tek elle, ters takılamaz; doğru yer ve sıkılık dokunarak ve sesle doğrulanır | — |
| 10 | Malzeme | Sert kenar, nikel, boya cilt tahrişi yapar | Cilde değen yüzey PC + LSR; metal kayış tokası tercih edilmez | [KASA_KORDON.md](../mechanical/KASA_KORDON.md) |

## 2. Ölçüm yöntemi

[`scripts/mechanical/wear_comfort_check.py`](../../scripts/mechanical/wear_comfort_check.py) üç gövdeyi aynı bilek modelleri üzerinde karşılaştırır:

- **Bilek kesiti:** ANSUR II bilek çevresi: kadın P5 142 mm, kadın P50 154 mm, erkek P50 176 mm, erkek P95 191 mm. Bu değerler kamu veri tabanından derlenen ikincil bir tablodan alındı; birincil tabloyla doğrulanmalı. Kesit bir elips; derinlik/genişlik oranı 0,70 alınıyor. Beden değerlendirmesinde 0,62–0,78 arası beş biçim × dokuz çevre = 45 bilek kullanıldı.
- **Oturma:** Gövde STL'si 0,25 mm'lik ızgarada alt/üst yükseklik haritasına çevrilir ve bileğin üstüne indirilir. Yükseklikler cilde dik ölçülür; düşey ölçüm bileğin yanlarında yanıltır. Alt yüz boşluğu, kayış kulağı/yuvası hariç cilde bakan yüzde ölçülür.
- **Basınç:** Kayış gerginliği T (rahat 1,5 N, sıkı 3 N) pimlerden bileğe teğet çeker. Bu çekişin düşey bileşeni gövdeyi bastırır. Doku 15 kPa/mm Winkler yatağı olarak modellendi. Yaylı PPG adası yay kuvvetiyle sınırlı kabul edildi.
- **Sallanma:** Yürüyüşte 15 m/s² yanal ivme ağırlık merkezinde devirme momenti üretir. Bu moment, temas yamasının bir kenarı kalkmadan taşıyabileceği momentle (F·c/3) karşılaştırılır.
- **Bilek bükümü:** Kayış ekseni bilek çizgisinin 20 mm gerisindeyken distal kenarın çizgiye uzaklığı ölçülür. Ayrıca "bir parmak eni" kuralına uymak için proksimal kenarın önkolda nereye çıktığı hesaplanır.

Doku sertliği, kayış gerginliği ve bilek kesiti varsayımdır; sayılar tasarımları **karşılaştırmak** içindir.

## 3. Sonuçlar

Kaynak: [wear-comfort.json](../../mechanical/v84-hissedilmez/wear-comfort.json), kesit çizimi: [wear_sections.svg](../../mechanical/v84-hissedilmez/preview/wear_sections.svg). Kayış gerginliği aksi yazmıyorsa rahattır (1,5 N).

### 3.1 v83 ile karşılaştırma (aynı gövde, M bedeni)

> **Düzeltme (22 Aralık 2026):** Model, v83'ün nabız penceresini boş delik sayıyordu. Pencere yerine konunca v83'ün ortalama basıncı 5,3–6,0, tepe basıncı 13,1–14,3 (sıkı kayışta 17,5–19,5) kPa, alt yüz boşluğu 5,3–7,3 mm oldu. v84'ün sayıları ve sonuç değişmedi. Aşağıdaki tablo 4 Aralık'taki hâlidir.

Aralıklar dört bilek bedeni içindir (kadın P5 … erkek P95, derinlik/genişlik 0,70).

| Ölçü | PoC v82 | v83 | v84 M |
|---|---|---|---|
| Gövde kütlesi (kayış hariç) | 120,0 g (tahmin) | 19,9 g | 16,8 g |
| Çevresel genişlik × önkol boyu | 81,5 × 63,0 mm | 46,5 × 47,0 mm | 52,0 × 35,0 mm |
| Temas oranı (alt yüzün cilde değen kısmı) | 0,17–0,20 | 0,25 | 0,42–0,74 |
| Ortalama basınç, rahat kayış (kPa) | 3,9–4,0 | 5,1–6,1 | 1,8–3,6 |
| Tepe basınç, rahat kayış (kPa) | 5,7–5,9 | 13,6–15,0 | 2,6–5,8 |
| Tepe basınç, sıkı kayış (kPa) | 9,1–9,4 | 18,0–20,1 | 4,4–9,3 |
| Alt yüz boşluğu, P95 (mm; kayış kulağı hariç) | 12,6–16,1 | 5,6–7,7 | 0,3–2,6 |
| Ciltten en yüksek nokta, cilde dik (mm) | 40,2–41,4 | 13,5–14,3 | 10,4–10,9 |
| Çevresel kenar yüksekliği, cilde dik (mm) | 40,2–41,4 | 13,0–13,9 | 6,7–8,4 |
| Ağırlık merkezi ciltten (mm) | 14,0 | 5,7 | 2,4–3,0 |
| Sallanma güvenlik katsayısı (≥ 5 iyi) | 0,2 | 3,6–4,0 | 19,3–28,6 |
| Distal kenar – bilek çizgisi (mm, kayış 20 mm geride) | -11,5 | -3,5 | 2,5 |
| "Bir parmak" kuralıyla proksimal kenar (mm) | 78,0 | 62,0 | 50,0 |

Bilek bedenine göre tepe / ortalama basınç (kPa):

| Bilek | PoC v82 tepe / ort. | v83 tepe / ort. | v84 M tepe / ort. |
|---|---|---|---|
| K P5 (142) | 5,9 / 4,0 | 15,0 / 6,1 | 5,8 / 3,6 |
| K P50 (154) | 5,9 / 4,0 | 14,6 / 5,7 | 4,5 / 3,0 |
| E P50 (176) | 5,8 / 3,9 | 14,0 / 5,4 | 2,6 / 1,8 |
| E P95 (191) | 5,7 / 3,9 | 13,6 / 5,1 | 5,7 / 3,0 |

- **Basınç ve oturma:** Tek beden (M) bile tepe basıncı v83'e göre 2,4–5,4 kat düşürüyor. Temas alanı 1,7–3 kat büyüyor, alt yüz boşluğu 6–8 mm'den 0,3–2,6 mm'ye iniyor.
- **Sallanma:** Ağırlık merkezi ciltten 2,4–3 mm yüksekte (v83: 5,7 mm). Sallanma güvenlik katsayısı ≈19–29 (v83: ≈4, PoC: 0,2).
- **Yükseklik:** Cilde dik en yüksek nokta ≈10,5 mm (tuş işaretleri dahil), kenar 6,7–8,4 mm. v83'te bunlar 13,5–14,3 ve 13–13,9 mm.
- **Bilek bükümü:** Kayış bilek çizgisinin 20 mm gerisindeyken distal kenar çizgiden 2,5 mm geride. "Bir parmak eni" kuralıyla takıldığında proksimal kenar 50 mm'de kalıyor (v83: 62 mm).
- **Ama tek beden yetmiyor:** M bedeni en ince (K P5) ve en kalın (E P95) bileklerde 5,7–5,8 kPa bırakıyor. Bu, 4,3 kPa sınırının üstünde.

### 3.2 Beş beden: her bilek kendi bedeniyle

Bilek kesiti çevreyle birlikte biçime de bağlıdır. Aynı çevrede basık (derinlik/genişlik 0,62) ve yuvarlak (0,78) bileklerin sırt eğriliği çok farklıdır. Bu yüzden değerlendirme 9 çevre × 5 biçim = **45 bilekte** yapıldı. Her bilek, beden tarağının seçtireceği beden olan en iyi oturan bedenle ölçüldü. Ölçümler gerçek STL'lerden; tablodaki her hücre "beden, tepe basınç (kPa)":

| Bilek çevresi \ derinlik/genişlik | 0,62 | 0,66 | 0,70 | 0,74 | 0,78 |
|---|---|---|---|---|---|
| 142 mm | M 3,4 | S 3,3 | S 4,0 | XS 3,4 | XS 4,3 ⚠ |
| 148 mm | M 2,9 | S 3,9 | S 3,2 | XS 4,0 | XS 3,4 |
| 154 mm | L 2,9 | M 3,2 | S 3,2 | S 3,7 | XS 3,3 |
| 160 mm | L 2,7 | M 2,7 | M 3,8 | S 3,0 | S 4,3 |
| 165 mm | L 2,9 | M 2,8 | M 3,2 | S 3,0 | S 3,6 |
| 170 mm | XL 3,0 | L 2,5 | M 2,7 | S 3,8 | S 2,9 |
| 176 mm | XL 2,4 | L 2,6 | M 2,6 | M 3,3 | S 2,9 |
| 183 mm | XL 2,3 | XL 3,1 | L 2,4 | M 2,5 | M 3,8 |
| 191 mm | XL 3,0 | XL 2,2 | L 2,7 | M 2,6 | M 2,9 |

- **Sonuç:** 45 bilekten 44'ünde tepe basınç 4,3 kPa (32 mmHg, kılcal kapanma) sınırının altında. En kötü tepe **4,32 kPa**; bu, en küçük ve en yuvarlak köşedeki tek bilek (142 mm, 0,78) ve model belirsizliği (≈±0,2 kPa) içinde sınırda. XS yarıçapını küçültmek bu köşeyi düzeltiyor ama 148 mm / 0,74 bileğini 4,8 kPa'ya çıkarıyor; R 33 en iyi uzlaşma.
- **Ortalama basınç:** En fazla 3,11 kPa. 45 bilekten 5'inde 20 mmHg (2,7 kPa) hedefinin biraz üstünde, hepsi 23 mmHg'nin altında.
- **Nabız sensörü:** Yaylı PPG adası 45 bilekte de cilde değiyor.
- **Sırt yarıçapı bantları:** XS 32,5–36,4 mm, S 36,5–42,6 mm, M 41,8–47,4 mm, L 48,1–51,6 mm, XL 52,6–59,7 mm. Bedenler bilek çevresine değil bu eğriliğe göre seçilir.
- **Sıkı kayış:** Kayış iki kat sıkılırsa (3 N) tepe basınç 7,3 kPa'ya kadar çıkabilir. `WearFitMonitor` bunu "sıkı" diye algılayıp sesle gevşetmeyi söyler; Android takma rehberi "altından bir parmak geçmeli" kontrolünü öğretir.
- **Sentetik tarama:** [wear-comfort.json](../../mechanical/v84-hissedilmez/wear-comfort.json) → `underside_radius_sweep`. Tek yarıçapla en iyi sonuç R 44 mm'de bile 5,7 kPa; tek beden hiçbir yarıçapta herkese oturmuyor.

## 4. Bulunan hatalar

1. **v83 step motoru üst kabuğu deliyor.** `stepper_drive()` Z 4,3–10,3 mm aralığında. Üst kabuğun dış yüzü ise 9,85 mm'de. OpenSCAD kesişimine göre motor üst kabukla **33,8 mm³** çakışıyor ve **6,8 mm³ hacimle 0,45 mm** dışarı taşıyor. v83'ün 3. probu motoru yalnız yongalara karşı denetliyordu, kabuğa karşı değil; hata bu yüzden kaçtı. v84'te motor yok. v83'ün CAD'i değiştirilmedi; v83 README'sine bu hatayı gösteren bir not eklendi.
2. **v83'ün "9,85 mm" kalınlığı hissedilen yüksekliği anlatmıyor.** Tambur Z 11,6 mm'ye, koruyucu kaş 11,95 mm'ye çıkıyor. Bilekte ise düz taban kenarlarda havada kaldığından kenarların ciltten yüksekliği 14–16 mm oluyor. v84'te yükseklik cilde göre ölçülüyor ve rapora öyle yazılıyor.

## 5. Eklenenler

### 5.1 Mekanik: [v84-hissedilmez](../../mechanical/v84-hissedilmez/README.md)

- **Alt yüz bileğe oturur, beş bedende:** Alt yüz bilek ekseni etrafında silindir: XS R 33, S R 38, M R 44, L R 47, XL R 54. Uçlarda 0,4 mm karesel kalkış var. Gövde ortada 9,5 mm, kenarda ≈7 mm (yastık profili). Üst kapak, elektronik ve tuşlar bütün bedenlerde aynı (düzen ekseni R 44); bedene göre yalnız taban tepsisi, pillerin açısı ve L/XL'de kayış yuvasının yüksekliği değişir.
- **Beden tarağı** ([beden_taragi84.scad](../../mechanical/v84-hissedilmez/beden_taragi84.scad)): Her bedenin alt yüz eğrisinde beş kavisli plaka. Kullanıcı plakaları sırayla bilek sırtına bastırır; ortadan basıp sallanan plaka için bir küçük, kenarları batan plaka için bir büyük bedene geçer, tam oturan plaka bedenidir. Plakalar kanatlarındaki kabartma nokta sayısıyla (1–5) tanınır; görmeden beden seçilir.
- **Önkol boyu 35 mm:** Distal burun 40° eğik kamera yüzüdür; eğik burun bilek bükümünde ele değmeyi de geciktirir.
- **Pil ikiye bölündü:** İki ince hücre yanlarda, cilde teğet duruyor. Orta bölge ince kalıyor, ağırlık merkezi alçak ve ortada.
- **Kamera sabit:** 40° ileri bakar; mahremiyet sürgülü bir kapakla sağlanır. Kapak kapalıyken kabartma çubuğu pencerenin tam üstüne gelir, kullanıcı parmağıyla doğrular. Kapaktaki mıknatıs Hall sensörüyle durumu yazılıma bildirir.
- **Yaylı PPG adası:** Sensör küçük bir ada üstünde 0,7 mm dışarıda durur, yay kuvveti sınırlıdır. Her bilekte cilde değer ama basınç noktası oluşturmaz.
- **Tuşlar iki yanda, pillerin üstünde:** Kapak ve kubbe yığını tavanın eğrisini izler. Paslanmaz destek plakası pil kesesine basmaz.
- **Kayış:** 22 mm standart yaylı pim yan yuvalarda, ciltten 2,25 mm yüksekte. Kayış gövdeden teğet çıkar.
- **Ter:** Alt yüzde iki boyuna nefes kanalı var (±21°). İlk çizimdeki dört kanal ve 0,9 mm uç kalkışı temas alanını gereksiz azaltıp tepe basıncı ≈1,5 kPa artırıyordu; ikisi de küçültüldü.
- **Kapanış:** Vidasız; PSA conta ve kademeli dudakla kapanır.
- **"Bilek kolu" şarj beşiği** ([dock84.scad](../../mechanical/v84-hissedilmez/dock84.scad)): Bileklik kayışı kapalıyken bileğe takar gibi kola geçirilir. Kolun eğrisi gövdeyi ortalar, omuz boyunu hizalar, mıknatıslar oturtur. Simetrik 3 pin olduğu için ters takma yoktur ve görmeden şarj edilir. v83'ün huni beşiği eğik alt yüze uymadığı için yeniden tasarlandı.

### 5.2 Firmware

| Modül | Ne yapar | Hissedilmezliğe katkısı |
|---|---|---|
| [ComfortGuard.h](../../firmware/system/ComfortGuard.h) | Cilt tarafı sıcaklığına göre 4 seviyeli yük bütçesi: 40 / 41 / 42 °C eşikler, 0,6 °C histerezis. Sensör arızasında güvenli taraf; bilekte şarj yok. | Bileklik asla "sıcak nokta" olmaz. Kullanıcı her değişiklikte tek sesli bildirim alır. |
| [AdaptiveHaptics.h](../../firmware/haptics/AdaptiveHaptics.h) | 1 yukarı / 2 aşağı merdivenle kişisel algı eşiği; yazılı takton şiddetlerini kişiye göre ölçekler; yürürken güçlendirir, sessiz saatte ve takılı değilken susturur; güvenlik taktonları ≥ 900. | Titreşim ne gereksiz güçlü (irkiltici) ne zayıf (kaçırılan). Masadayken titremez. |
| [WearFitMonitor.h](../../firmware/health/WearFitMonitor.h) | PPG ve ivmeden bilekte/masada durumu ve kayış oturuşu (gevşek / iyi / sıkı). 10 dakikada en fazla bir sesli ipucu. | Kullanıcı kayışı görmeden doğru sıkılığa getirir. Fazla sıkı kayış gün boyu hissedilir, gevşek kayış sallanır. |

Testler: [comfort_stack_test.cpp](../../tests/media/comfort_stack_test.cpp) (ASan/UBSan). Sıcaklık seviyeleri, histerezis, aksaklık ve bayat ölçüm, bilekte şarj kuralı, 3 farklı eşikli benzetilmiş kullanıcıda merdivenin yakınsaması, hissetmeyen kullanıcı, yürüyüş güçlendirmesi, sessiz saat, takılı değilken susma, takton önceliği, takma/çıkarma gecikmesi, gevşek/sıkı/iyi kararları, ipucu sıklık sınırı ve uçtan uca birleşik akış sınanıyor.

### 5.3 Android

[WearGuide.java](../../apps/android/app/src/main/java/org/rehber/bileklik/WearGuide.java): Bileklik sekmesine "Takma ve konfor" kartı eklendi. Kart 9 adımlık sesli rehberi okur ("Sonraki adım", "Tekrarla"). Her adım tek cümledir ve diğer elle yapılan bir dokunma kontrolü içerir: yer (bilek kemiğinin bir parmak eni üstü), sıkılık (altından bir parmak geçmeli), kayma kontrolü, sensör teması, tuşları tanıma, mahremiyet kapağı, ısınma ve cilt bakımı. Rehber sürümden bağımsızdır; PoC denemelerinde de kullanılabilir. Test: [WearGuideTest.java](../../apps/android/app/src/test/java/org/rehber/bileklik/WearGuideTest.java).

## 6. Seçimler ve bedelleri

- **Motorlu tambur yerine sabit kamera.** Motorlu tambur 25,6 mm uzunluğunda düz bir mil ve motor gerektiriyor; bu eğik ince gövdeye sığmıyor. Sığdırmak için orta kalınlığın ≈12,5 mm'ye çıkması gerekirdi. Sabit kamerayla kaybedilen, kameranın kendiliğinden yukarı/aşağı taranmasıdır. Telafiler: ±35° görüş açısı ve OCR servisindeki otomatik yön düzeltme. Ayrıca sesli kadraj yönlendirmesi var (`X-Guidance-Audio`): kullanıcı kamerayı eliyle, sesle yönlendirilerek hedefe tutar. Kazanılanlar: motor sesi ve titreşimi yok, ≈1,5–2 g daha hafif, tambur çıkıntısı yok, döner conta yok (IP67 daha kolay). Mahremiyet de görme engelli kullanıcı için daha güvenilir hâle geliyor: motor durumunu göremeyen kullanıcı, kapağın kapalı olduğunu parmağıyla hissediyor. Motorlu tambur v83'te ve `DrumMotion.h`'de korunuyor.
- **Tek pil yerine iki ince hücre.** Toplam kapasite benzer (≈240 mAh), fakat hücreler 451230 sınıfı; tedarikçi kapasitesi, koruma devresi ve paralel bağlantı (eş hücre, ortak PCM) doğrulanmalı.
- **Vidasız kapalı gövde.** Ağırlık ve köşe burçları kalkıyor; karşılığında pil kullanıcı tarafından değiştirilemiyor (giyilebilirlerde yaygın).
- **Standart 22 mm kayış.** Önerilen kayış esnek, örgü cırtlı ("sport loop") tiptir: tek elle takılır, kademesiz ayarlanır, gün içinde bilek şişip inse de gerginliği sabit kalır, nefes alır. Metal toka ve nikel içeren parça önerilmez.
- **Beden sayısı.** Tek bir alt yüz eğriliği bütün bileklere oturmuyor: düz yüz kavisli bilekte ortadan, kavisli yüz basık bilekte kenarlardan basar. Bedeni bilek çevresine göre seçmek de yetmiyor; aynı çevrede basık ve yuvarlak bilekler farklı eğriliktedir. Beş beden ve beden tarağı bunun karşılığıdır. Bedeli beş ayrı taban kalıbı ve XL'de ≈%17 daha az pil kapasitesidir (basık tabanda yanlar yükseldiği için 4,0 mm hücre).

## 7. PoC (v82) denemeleri için öneriler

PoC (v82) yaklaşık 70 × 63 × 33 mm ve ≈120 g (tahmin) bir deneme düzeneğidir; hissedilmez olması beklenmez. Model, bilekte sallanma güvenlik katsayısını ≈0,2 buluyor (gövde her kol salınımında devrilmeye çalışır). Kenarlar ciltten 17–24 mm havada kalıyor. Kullanıcılı denemelerde rahatsızlığı azaltmak için:

1. **Önkola takın, bileğe değil.** Bileklik bilek çizgisinin ≈5–8 cm yukarısında, önkolun geniş ve düz bölgesinde dursun. Bilek bükülünce ele değmez, kenarlar daha az havada kalır.
2. **Altına 5–6 mm yumuşak köpük (EVA/neopren) ped koyun.** Ped tabanla aynı boyda (70 × 63 mm) olsun. Ped, kenarlardaki boşluğu doldurup temas alanını büyütür.
3. **Esnek cırtlı kayış kullanın** (22 mm yuvadan geçen). Gerginlik sabit kalır; tek elle takılır.
4. **Oturumları 20–30 dakikayla sınırlayın**, sonra cildi kontrol edin: kızarıklık ve iz 10 dakikada geçmeli. Bilekte şarj etmeyin.
5. Konforu sözlü olarak sorun (aşağıdaki CRS soruları).

## Doğrulanmayanlar ve sonraki adımlar

Bu çalışmada fiziksel ölçüm yapılmadı. **"Kullanıcı hissetmiyor" hedefi ancak bilekte, insanlarla ölçülerek gösterilebilir.** Bunun için hazır olanlar:

- [V84_KONFOR_DENEMESI.md](../verification/V84_KONFOR_DENEMESI.md): adım adım protokol ve geçme ölçütleri (basınç ≤ 4,3 kPa, CRS ortanca ≤ 2, ≥ %80 farkında olmama, cilt ≤ 40 °C, …).
- [Konfor maketi](../../mechanical/v84-hissedilmez/maket.json): beş bedende, gerçek dış biçimde, PETG doluluğu dilimleyicide gerçek bileklik kütlesine eşitlenmiş baskı dosyaları. Elektronik gelmeden bilekte denenebilir.

Sırayla yapılması önerilen işler:

1. **Baskı ve oturuş:** v84 gövdesini SLA/MJF (PA12 ya da PC benzeri reçine) basın. Yaylı PPG adasının yayını tasarlayın (hedef ≈0,15 N, 0,7 mm strok).
2. **Basınç haritası:** İnce FSR/basınç filmiyle kadın P5–erkek P95 aralığından en az 4 bilekte rahat ve sıkı kayışla ölçüm yapın. Ölçümler modelin tepe ve ortalama basınçlarıyla karşılaştırılmalı.
3. **Sıcaklık:** Bilekte, kapalı gövdede kamera, LTE ve okuma senaryolarında cilt tarafı sıcaklığını ölçün. `ComfortGuard` eşikleri buna göre ayarlanmalı.
4. **Kullanıcılı konfor denemesi:** Görme engelli gönüllülerle Konfor Değerlendirme Ölçeği (CRS: duygu, bağlanma, zarar, algılanan değişim, hareket, kaygı; her biri 0–20) sesli uygulanmalı. Bileklik 1 saat ve 1 gün takılır, v83 maketiyle karşılaştırılır. Etik onay ve veli izni gerekir.
5. **Titreşim kalibrasyonu:** `PerceptionStaircase`'in uygulama içi akışı ve BLE komutu tasarlanmalı. Bugünkü nRF52 protokolü titreşim şiddeti taşımıyor.
6. **Beşik:** "Bilek kolu" beşiğini basın. Mıknatıs çekimini ve pin temas kuvvetini ölçün; kapalı kayışla tek elle takıp çıkarmayı görme engelli kullanıcıyla deneyin.
7. **Pil:** 451230 sınıfı hücrenin tedarikçisi, kapasitesi ve koruma devresi bulunmalı.
8. **Beden seçimi:** Beden tarağını görme engelli gönüllülerle deneyin. Tarağın seçtiği beden ile basınç filmiyle en düşük tepe basıncı veren beden aynı mı, karşılaştırın.

## Kaynaklar

- Gordon CC vd. (2014). *2012 Anthropometric Survey of U.S. Army Personnel (ANSUR II)*. [DTIC](https://apps.dtic.mil/sti/pdfs/ADA611869.pdf); bilek çevresi yüzdelikleri için ikincil tablo: [madegooddesigns.com](https://madegooddesigns.com/tools/hand-size-chart/).
- IEC 62368-1 dokunma sıcaklığı sınırları (ikincil özet): [Electronics Cooling](https://www.electronics-cooling.com/2025/07/thermal-design-for-externally-worn-wearable-electronics/); giyilebilirde ≈40 °C konfor sınırı önerisi: [arXiv 2512.16045](https://arxiv.org/pdf/2512.16045).
- Landis EM (1930). Micro-injection studies of capillary blood pressure in human skin. *Heart* 15:209–228 (kılcal basınç ≈32 mmHg).
- Levitt H (1971). Transformed up-down methods in psychoacoustics. *J. Acoust. Soc. Am.* 49:467–477.
- Karuei I vd. (2011). Detecting vibrations across the body in mobile contexts. *CHI 2011*. [PDF](https://www.cs.ubc.ca/labs/spin/sites/default/files/local_pdfs/2011_DetectingVibrationsAcrosstheBody.pdf).
- Gemperle F vd. (1998). Design for wearability. *ISWC 1998*.
- Knight JF, Baber C (2005). A tool to assess the comfort of wearable computers. *Human Factors* 47(1):77–91.
- Jones LA, Sarter NB (2008). Tactile displays: guidance for their design and application. *Human Factors* 50(1):90–111.
