# REHBER v84 — "Hissedilmez" normal bileklik gövdesi

4 Aralık 2026 · Önceki normal hedef: [v83-normal-ergo](../v83-normal-ergo/README.md) (değiştirilmedi). Araştırma ve ölçüm raporu: [2026-12-04 hissedilmeyen bileklik ergonomisi](../../docs/incidents/2026-12-04-hissedilmeyen-bileklik-ergonomisi.md).

Amaç: Kullanıcı bilekliği kolunda hissetmesin. v83 hafifti (≈20 g) ama düz tabanı yuvarlak bileğe oturmuyordu. v84 aynı elektronik işlevleri bileğin biçimine göre yeniden yerleştirir.

![Üstten görünüm](preview/iso.png)
![Bilek üzerinde (154 mm çevre, P50 kadın)](preview/on_wrist.png)
![Uçtan görünüm: alt yüz bileğin eğrisine oturuyor](preview/on_wrist_end.png)

## Sonuç

**Her bilek kendi bedeniyle** (9 çevre × 5 kesit biçimi = 45 bilek, rahat kayış):
- 45 bilekte de tepe basınç 4,3 kPa (kılcal damar kapanma sınırı) altında; en kötü 4,27 kPa (en küçük ve en yuvarlak köşe). Ortalama basınç en fazla 2,97 kPa. (6 Aralık 2026'da model yeniden koşturuldu, `wear-comfort.json` birebir aynı çıktı. Bu bölümün önceki sürümündeki 44/45 ve 4,32 kPa, son XS ayarından önceki ara sonuçtu.)
- Karşılaştırma: aynı 45 bileğe herkese tek beden (M) takılsaydı yalnız 20/45 bilek sınırın altında kalırdı (en kötü 10,2 kPa).
- Yaylı nabız sensörü adası 45 bilekte de cilde değiyor.

Kaynak: [wear-comfort.json](wear-comfort.json) → `size_matched`.

**Çocuk bilekleri** (5 Aralık 2026; 115–140 mm, 6 çevre × 5 kesit biçimi = 30 bilek): yalnız yetişkin bedenleriyle 15 bilekte, iki çocuk bedeni (3XS, XXS) eklenince 26 bilekte tepe basınç sınırın altında. Gövde yetişkin genişliğinde (52 mm) kaldığı için küçük çocukta "hissedilmez" hedefine ulaşılmadı; ayrıntı [Çocuk bedenleri](#çocuk-bedenleri-3xs-xxs) bölümünde.

v83 ile aynı bilek modellerinde, M bedeni (kadın P5 … erkek P95, rahat kayış):

| Ölçü | v83 | v84 M |
|---|---|---|
| Gövde kütlesi (kayış hariç) | 19,9 g | **16,8 g** (beden 16,1–17,3 g) |
| Önkol boyu | 47 mm | **35 mm** |
| Alt yüzün cilde değen oranı | 0,25 | **0,42–0,74** |
| Ortalama / tepe basınç (kPa) | 5,1–6,1 / 13,6–15,0 | **1,8–3,6 / 2,6–5,8** |
| Alt yüz boşluğu P95 | 5,6–7,7 mm | **0,3–2,6 mm** |
| Ciltten en yüksek nokta / kenar (cilde dik) | 13,5–14,3 / 13,0–13,9 mm | **10,4–10,9 / 6,7–8,4 mm** |
| Ağırlık merkezi ciltten | 5,7 mm | **2,4–3,0 mm** |
| Sallanma güvenlik katsayısı | 3,6–4,0 | **19,3–28,6** |
| Motor sesi/titreşimi | Var (step motor) | **Yok** |

Tek beden (M) en ince ve en kalın bileklerde 5,7–5,8 kPa bırakıyor. Bu yüzden alt yüz beş bedende üretiliyor (aşağıda). Ayrıntılar ve varsayımlar: [rapor](../../docs/incidents/2026-12-04-hissedilmeyen-bileklik-ergonomisi.md).

## Tasarım

| Konu | v83 | v84 | Neden |
|---|---|---|---|
| Alt yüz | Düz, ortada 0,6 mm PPG kubbesi | Bilek ekseni etrafında silindir, **5 beden**: XS R 33, S R 38, M R 44, L R 47, XL R 54; uçlarda 0,4 mm karesel kalkış | Tek yarıçap bütün bileklere oturmuyor; beden bilek sırtının eğriliğine göre beden tarağıyla seçilir ([wear-comfort.json](wear-comfort.json) → `size_matched`) |
| Üst yüz | Düz, 9,85 mm (tambur ve kaşla 11,95 mm) | R = 41,5 mm yastık: ortada 9,5 mm, kenarda ≈7,3 mm | Kenar yene takılmaz; yükseklik cilde göre ölçülür |
| Önkol boyu | 47 mm | 35 mm; distal burun 40° eğik | Bilek bükülünce ele değmez |
| Pil | 601827 (6,0 mm, ≈240–250 mAh), ortada | 2 × 451230-sınıfı (4,5 × 12 × 30 mm, ≈2 × 120 mAh), iki yanda, cilde teğet; XL'de 2 × 401230-sınıfı (≈2 × 100 mAh) | Ağırlık merkezi alçak ve ortada; ince orta bölge |
| Kamera | Motorlu tambur (−110°…+45°), eş eksenli step motor | Sabit 6 × 6 × 4,4 mm modül, 40° ileri, ±35° görüş; sürgülü dokunsal mahremiyet kapağı + Hall | Motor sesi/titreşimi yok, gövde çıkıntısı yok, döner conta yok |
| PPG | Sabit kubbe (basınç noktası) | Yaylı ada: 0,7 mm dışarıda, kuvvet yayla sınırlı (hedef ≈0,15 N) | Her bilekte temas; tepe basıncı gövde belirler, sensör değil |
| Tuşlar | Üstte yan yana 12 × 10,2 mm | Pillerin üstünde iki yanda 8,6 × 10 mm; tavanı izleyen kapak + kubbe yığını (pil kesesine basmaz) | Orta bölge ince kalır; iki tuş karıştırılamaz (26 mm ara + ISO 24503 işaretler) |
| Kayış | Kulak, pim ciltten 2,2 mm, gövde 2,4 mm dışarı taşar | Yan yuvada 22 mm standart yaylı pim, ciltten 2,25 mm; kayış teğet çıkar | Kullanıcı esnek cırtlı/örgü kayışı seçebilir |
| Kapanış | 4 × M1.6 vida | PSA conta + kademeli dudak, vidasız | Köşe burçları yok; pil kullanıcıca değişmez |
| Ter | — | Alt yüzde 2 boyuna nefes kanalı (±21°, 1,4 × 0,3 mm) | Ter buharı uçlardan çıkar; 4 kanal temas alanını gereksiz azaltıyordu |
| Şarj | Düz tabanda 3 pin + 2 çelik disk, huni beşik | Eğik alt yüzde aynı simetrik 3 pin (GND/+5V/GND) + alt yüze teğet 2 çelik disk; "bilek kolu" beşiği | Kayış kapalıyken bileğe takar gibi geçirilir; omuz, eğri ve mıknatıslar hizalar |

## Yerleşim

- **Orta bölge (|x| ≤ 8,3 mm):** 16,6 × 24,4 mm, 0,8 mm 6 katlı ana kart.
  - Üst yüz: ESP32-S3, nRF9151 SiP, hoparlör (yukarı ateşli), SiP kalkanına yapışık Z-LRA, MK1/MK2 mikrofon ve kapak mıknatısı için TMAG5273.
  - Alt yüz: eSIM ve 3 pogo yuvası.
  - Altta: yaylı PPG adası (MAX30101). Basılı konumda bile karta 0,25 mm boşluk kalır.
- **Yanlar (φ = ±18,8°):** iki pil hücresi, şişme payıyla 12,4 × 30,4 × 4,95 mm. Üstlerinde tuş kubbeleri ve paslanmaz destek plakası bulunur; plaka pile değmez.
- **Distal burun:** 40° eğik kamera yüzü. İçte 5 × 5 × 0,7 mm optik pencere, dışta 5,4 mm sürgülü kapak. Kapak kapalıyken kabartma çubuğu tam pencerenin üstüne gelir.

## Bedenler ve beden tarağı

Üst kapak, elektronik, tuşlar ve kamera bütün bedenlerde aynıdır; düzen ekseni R 44 mm'dir. Bedene göre değişenler:

- **Taban tepsisinin alt yüz yarıçapı:** XS 33, S 38, M 44, L 47, XL 54 mm.
- **Yan pillerin açısı:** Piller her bedende tabana teğet durur.
- **Ek yeri ve kayış yuvası (L ve XL):** Basık alt yüz yanlarda yükseldiği için ek yeri ve kayış yuvası L'de 0,42 mm, XL'de 1,22 mm yukarıdadır.
- **Pil hücresi (XL):** 4,0 mm'lik 401230 sınıfı; yastık tavana sığması için.

Her bedenin kendi "bilek kolu" beşiği vardır (`dock84.scad`, `-D size="…"`).

| Beden | XS | S | M | L | XL |
|---|---|---|---|---|---|
| Alt yüz yarıçapı | 33 mm | 38 mm | 44 mm | 47 mm | 54 mm |
| Oturduğu bilek sırtı yarıçapı (modelde en iyi) | 32,5–36,4 | 36,5–42,6 | 41,8–47,4 | 48,1–51,6 | 52,6–59,7 mm |
| Gövde kütlesi | 17,3 g | 17,0 g | 16,8 g | 16,7 g | 16,1 g |
| Pil | 2 × 451230 | 2 × 451230 | 2 × 451230 | 2 × 451230 | 2 × 401230 (≈%17 az) |
| Doğrulama | 8/8, 21/21 | 8/8, 21/21 | 8/8, 21/21 | 8/8, 21/21 | 8/8, 21/21 |

45 bilekte seçilen beden ve tepe basınç (kPa; ⚠ = 4,3 üstü):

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

**Beden nasıl seçilir?** Bilek çevresi tek başına yetmez; aynı çevrede basık ve yuvarlak bilekler farklı eğriliktedir. [beden_taragi84.scad](beden_taragi84.scad), her bedenin alt yüz eğrisinde ayrı kavisli plakalardır (5 yetişkin + 2 çocuk). Plakalar dik kanatlarındaki deliklerden bir anahtarlık halkasına takılır. Kullanıcı plakaları sırayla bilek sırtına, kemiğin bir parmak eni yukarısına enine bastırır:

- Plaka ortadan basıp sağa sola sallanıyorsa bir küçük bedene geçer.
- İki kenarı batıp ortası boşta kalıyorsa bir büyük bedene geçer.
- Bütün genişliğiyle oturan plaka bedenidir.

Plakalar kanattaki kabartma nokta sayısıyla tanınır (1 XS … 5 XL). Çocuk plakaları nokta yerine yatay kabartma çizgi taşır (1 çizgi XXS, 2 çizgi 3XS). Görmeden kullanılır ve desteksiz basılır. Aşağıdaki görsel yedi plakayı gösterir.

![Beden tarağı](preview/beden_taragi.png)

### Çocuk bedenleri (3XS, XXS)

5 Aralık 2026'da eklendi. Rapor: [2026-12-05 soru-cevap, bekleme ve günlük yaşam](../../docs/incidents/2026-12-05-soru-cevap-bekleme-ve-gunluk-yasam.md).

| Beden | 3XS | XXS |
|---|---|---|
| Alt yüz yarıçapı | 27 mm | 29,5 mm |
| Oturduğu bilek sırtı yarıçapı (modelde en iyi) | 26,3–29,5 mm | 29,7–33,1 mm |
| Gövde kütlesi | 17,5 g | 17,4 g |
| Alt yüz kirişi | 41,8 mm | 42,7 mm |
| Beden tarağı işareti | 2 çizgi | 1 çizgi |

6–17 yaş Türk çocuklarında ortalama bilek çevresi 12,5–16,8 cm'dir (Öztürk vd. 2017). 115–140 mm arası 30 bilekte, her bilek en iyi oturan bedenle (rahat kayış; hücre "beden, tepe basınç kPa"):

| Bilek çevresi \ derinlik/genişlik | 0,62 | 0,66 | 0,70 | 0,74 | 0,78 |
|---|---|---|---|---|---|
| 115 mm | XS 4,0 | XXS 4,4 ⚠ | XXS 4,1 | 3XS 4,0 | 3XS 5,3 ⚠ |
| 120 mm | XS 4,3 ⚠ | XS 3,9 | XXS 4,0 | 3XS 4,2 | 3XS 4,2 |
| 125 mm | S 3,8 | XS 3,9 | XS 4,3 | XXS 3,9 | 3XS 3,8 |
| 130 mm | S 3,6 | XS 4,4 ⚠ | XS 3,7 | XXS 3,9 | XXS 4,2 |
| 135 mm | S 3,7 | S 3,7 | XS 3,7 | XS 4,0 | XXS 3,6 |
| 140 mm | M 3,6 | S 3,4 | S 4,3 | XS 3,5 | XXS 3,9 |

- 26/30 bilek 4,3 kPa sınırının altında (yalnız yetişkin bedenleriyle 15/30; en kötü tepe 7,62 → 5,35 kPa; 6 Aralık yeniden koşumu). Sınırı aşan dört bilekten üçü 4,35–4,37 kPa; biri 5,27 kPa (115 mm, en yuvarlak kesit).
- Ortalama basınç en fazla 3,64 kPa; yaylı nabız adası 30 bilekte de cilde değiyor.
- Yetişkin 45 bilek sonucu değişmedi: çocuk bedenleri eklenince de 45/45, en kötü 4,27 kPa.
- 3XS'te pil hücre ekseni 13,5 mm'dedir (XS/XXS: 13,9 mm); 13,9'da hücreler yan duvarla 13,4 mm³ çakışıyordu.
- **Sınır:** Çocuk bedenleri yalnız alt yüzün eğriliğini değiştirir. Gövde 52 mm genişliğinde ve 35 mm boyunda kalır; 125 mm çevreli bileğin genişliği ≈45–47 mm'dir. Kenarlar ciltten 7,6–11,2 mm yüksekte kalır (yetişkinde 6,7–8,4 mm). Küçük çocuklar için daha dar bir gövde ya da önkola takma gerekir.

**İnce cilt (ileri yaş) duyarlılığı:** doku yatağı 15 yerine 25 kPa/mm alınırsa rahat kayışta (1,5 N) 37/45 bilek sınırın altında kalır (en kötü 4,95 kPa); kayış bir kademe gevşetilirse (1,0 N) 45/45 (en kötü 3,81 kPa, ortalama hep ≤ 2,7 kPa). Kaynak: `wear-comfort.json` → `fragile_skin`. 25 kPa/mm bir varsayımdır.

## Bilekte doğrulama: konfor maketi

Hedefin asıl kanıtı bilekte ölçümdür. Bunun için her bedenin konfor maketi hazır:

- **Biçim:** Elektroniksiz, gerçek dış biçimde dolu tek parça. Kayış yuvası ve pim delikleri gerçek; tuşlar gövdeye kaynak.
- **Dosyalar:** `stl/<beden>/maket.stl`, M bedeni için `stl/maket.stl`. Proksimal uç tablada, desteksiz basılır.
- **Kütle:** [maket_hissedilmez84.py](../../scripts/mechanical/maket_hissedilmez84.py) PETG doluluğunu PrusaSlicer'da dilimleyerek seçer; dilimleyicinin bildirdiği kütle gerçek bilekliğin kütlesine ±0,2 g eşittir ([maket.json](maket.json)).

Protokol ve geçme ölçütleri: [V84_KONFOR_DENEMESI.md](../../docs/verification/V84_KONFOR_DENEMESI.md).

| Beden | Dosya | Doluluk (PETG, gyroid) | Dilimleyici kütlesi / hedef | Baskı süresi | Ağırlık merkezi ciltten (maket / gerçek) |
|---|---|---|---|---|---|
| 3XS | [stl/3XS/maket.stl](stl/3XS/maket.stl) | %68,1 | 17,59 / 17,51 g | 1 sa 45 dk | 1,56 / 1,59 mm |
| XXS | [stl/XXS/maket.stl](stl/XXS/maket.stl) | %71,2 | 17,56 / 17,42 g | 1 sa 46 dk | 1,76 / 1,71 mm |
| XS | [stl/XS/maket.stl](stl/XS/maket.stl) | %74,2 | 17,36 / 17,27 g | 1 sa 47 dk | 1,99 / 1,94 mm |
| S | [stl/S/maket.stl](stl/S/maket.stl) | %77,3 | 17,02 / 17,00 g | 1 sa 45 dk | 2,25 / 2,21 mm |
| M | [stl/maket.stl](stl/maket.stl) | %80,4 | 16,71 / 16,75 g | 1 sa 44 dk | 2,49 / 2,44 mm |
| L | [stl/L/maket.stl](stl/L/maket.stl) | %83,5 | 16,79 / 16,72 g | 1 sa 46 dk | 2,58 / 2,54 mm |
| XL | [stl/XL/maket.stl](stl/XL/maket.stl) | %80,4 | 15,99 / 16,08 g | 1 sa 40 dk | 2,74 / 2,68 mm |

Maketin kütlesi ve ağırlık merkezi gerçek bileklikle aynı olduğundan, bilekte basınç, sallanma ve farkındalık ölçümleri doğrudan gerçek bilekliği temsil eder. Sıcaklık ve titreşim ise çalışan prototip ister.

## Bilek kolu şarj beşiği ([dock84.scad](dock84.scad))

Görme engelli kullanıcının bilekliği görmeden şarja koyabilmesi için beşik bir "kol" biçimindedir:

1. Bileklik, kayışı **kapalıyken**, bileğe takar gibi kolun ucundan geçirilir; kamera burnu kolun ucuna bakar.
2. Kolun üstü bileklik alt yüzüyle aynı eğridedir (R 43,8 mm). Gövde sağa sola kaymadan kendiliğinden ortalanır.
3. Bileklik, proksimal ucu omuza dayanana kadar itilir (Y hizası, elle hissedilir). İki N52 mıknatıs gövdedeki çelik diskleri çekerek son milimetreyi tamamlar.
4. Simetrik 3 pin (GND/+5V/GND) yuvalara basar. Pin sırası simetrik olduğu için ters takma yoktur. Şarj başlayınca `ChargeFeedback` titreşimle ve sesle onaylar.
5. Kolun üstünde PPG adası için boşluk cebi vardır, ada şarjda ezilmez. Kayış halkası kolun altından serbest geçer; kol kesiti ≈128 mm çevreli olduğundan en küçük bilek halkası da geçer.
6. Tabanda ≈150 g balast boşluğu var; tek elle çıkarırken beşik kaymaz. Pin kabloları kolun içinden omuza, oradan tabandaki USB-C kartına iner. Mıknatıslar baskı duraklatılarak ceplerine konur.

![Beşik](preview/dock.png)
![Bileklik beşikte](preview/dock_seated.png)

![İç yerleşim](preview/cutaway.png)
![Alt yüz: yaylı PPG adası, 3 pin, çelik diskler, nefes kanalları](preview/bottom.png)
![Mahremiyet kapağı kapalı](preview/privacy_closed.png)

## Doğrulama ([check.json](check.json), `check-3XS/XXS/XS/S/L/XL.json`)

`check_hissedilmez84.py`: yedi bedende de **PASS** (beş yetişkin bedeni 4 Aralık'ta, 3XS ve XXS 5 Aralık'ta çalıştırıldı). Her beden için 8/8 parça ve 21/21 prob geçti; M bedeni için 8/8 önizleme üretildi.

- **Parçalar:** `base`, `top`, `window`, `shutter`, `island` tek gövdeli kapalı manifold. `caps` iki ayrı tuştan oluşur. `worn` gövde + ayrık tuşlar/kapak/ada. `dock` içinde iki kapalı mıknatıs cebi var; bunlar baskı duraklatılarak dolduruluyor.
- **Gövde probları (17/17, 0,000 mm³):**
  - Piller (şişme payıyla): kabuk, kart, yongalar, kamera ve tuş yığınıyla çakışmıyor.
  - Kart ile PPG adası: dinlenmede ve tam basılı (0,7 mm) konumda çakışmıyor.
  - Üst/alt yüz yongaları ve mikrofon botları: serbest.
  - Kamera modülü ve iç pencere: serbest. Görüş konisi (±35°) kapak açıkken gövdeye, kapağa ve tuşlara değmiyor. Kapalı kapak açıklığı tamamen örtüyor.
  - Tuş başlıkları gövdeden 0,25 mm boşlukta; kubbe yığını pil kesesine değmiyor.
  - Taban/kapak ek yeri 0,2 mm.
  - 22 mm kayış ucu ve yaylı pim yuvaya sığıyor; yuva iç boşluğu delmiyor.
  - Çelik diskler, mahremiyet kapağı (açık/kapalı): serbest.
- **Beşik probları (4/4):** oturmuş bileklik beşikle çakışmıyor. Sıkışmış pinler yuvalara giriyor, gövdeye değmiyor. Pin delikleri mıknatıs ceplerini kesmiyor. Kayış uçları kolun yanından serbest iniyor.
- **Kütle (kayış hariç):** 3XS 17,51 g, XXS 17,42 g, XS 17,27 g, S 17,00 g, M 16,75 g, L 16,72 g, XL 16,08 g. Ağırlık merkezi ortada, ciltten 1,6–2,7 mm yüksekte.
- L bedeninde bir pilin distal üst köşesi iç duvara 0,0003 mm³ değiyor; eşik 0,001 mm³'ün altında, ama baskıda 0,1 mm pay bırakılması önerilir.
- Beden tarağı ([stl/beden_taragi.stl](stl/beden_taragi.stl)): 7 ayrı kapalı gövde (2 çocuk + 5 yetişkin plakası).


## Dosyalar

- CAD: [hissedilmez84.scad](hissedilmez84.scad)
- Doğrulama: [check_hissedilmez84.py](../../scripts/mechanical/check_hissedilmez84.py) → [check.json](check.json)
- Konfor karşılaştırması: [wear_comfort_check.py](../../scripts/mechanical/wear_comfort_check.py) → [wear-comfort.json](wear-comfort.json), [kesit çizimi](preview/wear_sections.svg)
- Beşik CAD: [dock84.scad](dock84.scad); beden tarağı: [beden_taragi84.scad](beden_taragi84.scad) → [stl/beden_taragi.stl](stl/beden_taragi.stl); önizleme sahnesi: [render84.scad](render84.scad)
- Bedenler: M çıktıları `stl/`, `check.json`; diğerleri `stl/<3XS|XXS|XS|S|L|XL>/`, `check-<beden>.json` (`REHBER_SIZE=3XS … XL`)
- STL: [base](stl/base.stl), [top](stl/top.stl), [caps](stl/caps.stl), [window](stl/window.stl), [shutter](stl/shutter.stl), [island](stl/island.stl), [dock](stl/dock.stl), [worn](stl/worn.stl) (konfor aracı için dış yüz)

```sh
# OpenSCAD ve trimesh ortamı: docs/TOOLS.md ve .tools/cad-debs
for b in 3XS XXS XS S M L XL; do REHBER_SIZE=$b OPENSCAD=<openscad> .tools/placement-python/bin/python scripts/mechanical/check_hissedilmez84.py; done
.tools/placement-python/bin/python scripts/mechanical/wear_comfort_check.py
```

## Sınırlar

- Bütün sonuçlar OpenSCAD + `trimesh` geometri denetimi ve hesap modelidir. Baskı, IP67 daldırma, düşme, bilekte sıcaklık, basınç haritası ve kullanıcılı konfor denemesi yapılmadı.
- Basınç modeli doku sertliği (15 kPa/mm), kayış gerginliği (1,5 / 3 N) ve elips bilek kesiti varsayar; sayılar tasarımları karşılaştırmak içindir.
- Pil hücresi (451230 / XL'de 401230 sınıfı) ve yaylı PPG adasının yayı seçilmedi. Hücre kapasitesi tedarikçiden doğrulanmalı; iki hücre eş olmalı ve tek koruma devresiyle paralel bağlanmalı.
- Beden bantları modelin sırt yarıçapı tahminidir; beden tarağının seçtiği bedenin basınç filmiyle doğrulanması gerekir. Kayış iki kat sıkılırsa (3 N) tepe basınç 7,3 kPa'ya çıkabilir; takma rehberi ve `WearFitMonitor` bunu önlemek için var.
- Kamera sabit: motorlu tambur kendiliğinden yukarı/aşağı tarayabiliyordu; v84'te görüş ±35° ve kullanıcı sesle yönlendirilir. Motorlu tambur v83'te kalıyor.
- Tuş kubbesi yığını ve PSA ek yerinin sızdırmazlığı tasarım hedefidir; kanıtlanmış değildir.
- Bilek kolu beşiğinin mıknatıs çekim kuvveti ve pin temas kuvveti ölçülmedi.
