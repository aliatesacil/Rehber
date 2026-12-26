# REHBER v84 — "Hissedilmez" normal bileklik gövdesi

4 Aralık 2026 · Önceki normal hedef: [v83-normal-ergo](../v83-normal-ergo/README.md) (değiştirilmedi). Araştırma ve ölçüm raporu: [2026-12-04 hissedilmeyen bileklik ergonomisi](../../docs/incidents/2026-12-04-hissedilmeyen-bileklik-ergonomisi.md).

Amaç: Kullanıcı bilekliği kolunda hissetmesin. v83 hafifti (≈20 g) ama düz tabanı yuvarlak bileğe oturmuyordu. v84 aynı elektronik işlevleri bileğin biçimine göre yeniden yerleştirir.

![Üstten görünüm](preview/iso.png)
![Bilek üzerinde (154 mm çevre, P50 kadın)](preview/on_wrist.png)
![Uçtan görünüm: alt yüz bileğin eğrisine oturuyor](preview/on_wrist_end.png)

## Sonuç

**Her bilek kendi bedeniyle** (9 çevre × 5 kesit biçimi = 45 bilek, rahat kayış):
- 45 bilekte de tepe basınç 4,3 kPa (kılcal damar kapanma sınırı) altında; en kötü 4,22 kPa. Ortalama basınç en fazla 2,94 kPa. (15 Aralık 2026'da sızdırmazlık parçaları ve gömülü düz şarj pedleriyle yeniden koşturuldu: pedler eski pin deliklerinin yerinde cilde değiyor ve gövde ≈0,1 g ağırlaştı; en kötü tepe 4,27 → 4,22 kPa. Bu bölümdeki sayılar ve iki tablo `wear-comfort.json`'dan o gün yeniden alındı.)
- Karşılaştırma: aynı 45 bileğe herkese tek beden (M) takılsaydı yalnız 20/45 bilek sınırın altında kalırdı (en kötü 10,2 kPa).
- Yaylı nabız sensörü adası 45 bilekte de cilde değiyor.

Kaynak: [wear-comfort.json](wear-comfort.json) → `size_matched`.

**Çocuk bilekleri** (5 Aralık 2026; 115–140 mm, 6 çevre × 5 kesit biçimi = 30 bilek): yalnız yetişkin bedenleriyle 16 bilekte, iki çocuk bedeni (3XS, XXS) eklenince 27 bilekte tepe basınç sınırın altında. Gövdenin cilde değen alt yüz kirişi çocuk bedenlerinde de ≈42 mm (3XS 41,8, XXS 42,7 mm; 52,1 mm dış zarf genişliğidir, taşma hesabına kiriş girer) ve boyu 35 mm kaldığı için küçük çocukta "hissedilmez" hedefine ulaşılmadı; ayrıntı [Çocuk bedenleri](#çocuk-bedenleri-3xs-xxs) bölümünde.

v83 ile aynı bilek modellerinde, M bedeni (kadın P5 … erkek P95, rahat kayış):

| Ölçü | v83 | v84 M |
|---|---|---|
| Gövde kütlesi (kayış hariç) | 19,9 g | **16,9 g** (beden 16,2–17,2 g) |
| Önkol boyu | 47 mm | **35 mm** |
| Alt yüzün cilde değen oranı | 0,25 | **0,42–0,75** |
| Ortalama / tepe basınç (kPa) | 5,3–6,0 / 13,1–14,3 | **1,8–3,5 / 2,6–5,8** |
| Alt yüz boşluğu P95 | 5,3–7,3 mm | **0,4–2,5 mm** |
| Ciltten en yüksek nokta / kenar (cilde dik) | 13,5–14,3 / 13,0–13,9 mm | **10,4–10,9 / 6,7–8,4 mm** |
| Ağırlık merkezi ciltten | 5,7 mm | **2,5–3,0 mm** |
| Sallanma güvenlik katsayısı | 3,6–4,0 | **18,8–27,9** |
| Motor sesi/titreşimi | Var (step motor) | **Yok** |

Tek beden (M) en ince ve en kalın bileklerde 5,7–5,8 kPa bırakıyor. Bu yüzden alt yüz beş bedende üretiliyor (aşağıda). Ayrıntılar ve varsayımlar: [rapor](../../docs/incidents/2026-12-04-hissedilmeyen-bileklik-ergonomisi.md).

## Tasarım

| Konu | v83 | v84 | Neden |
|---|---|---|---|
| Alt yüz | Düz, ortada 0,6 mm PPG kubbesi | Bilek ekseni etrafında silindir, **5 beden**: XS R 33, S R 38, M R 44, L R 47, XL R 54; uçlarda 0,4 mm karesel kalkış | Tek yarıçap bütün bileklere oturmuyor; beden bilek sırtının eğriliğine göre beden tarağıyla seçilir ([wear-comfort.json](wear-comfort.json) → `size_matched`) |
| Üst yüz | Düz, 9,85 mm (tambur ve kaşla 11,95 mm) | R = 41,5 mm yastık: ortada 9,5 mm, kenarda ≈7,3 mm | Kenar yene takılmaz; yükseklik cilde göre ölçülür |
| Önkol boyu | 47 mm | 35 mm; distal burun 40° eğik | Bilek bükülünce ele değmez |
| Pil | 601827 (6,0 mm, ≈240–250 mAh), ortada | 2 × 451230-sınıfı (4,5 × 12 × 30 mm, ≈2 × 120 mAh), iki yanda, cilde teğet; XL'de 2 × 401230-sınıfı (≈2 × 100 mAh) | Ağırlık merkezi alçak ve ortada; ince orta bölge |
| Kamera | Motorlu tambur (−110°…+45°), eş eksenli step motor | Sabit 6 × 6 × 4,4 mm modül, 40° ileri, ±35° görüş; eğimli yen-dostu dokunsal mahremiyet kapağı + Hall | Motor sesi/titreşimi yok, gövde çıkıntısı yok, döner conta yok |
| Az ışık LED | — | 40° burun solunda (−5,2 mm) 1,6 mm gömülü parlama-önleyici yuva + buzlu PC difüzör + ≥1,05 mm opak kamera perdesi | Parlak yüzey parlamasını azaltır; okuma ışığı + yürüyüş görünürlük ışığı (`VisibilityBeacon`) |
| Dokunsal yön | — | Distal 40° burun + proksimal 0,55 mm yuvarlatılmış yön işareti + sol STOP çubuk / sağ READ nokta | Karanlıkta veya görmeden tek elle ters takmayı önler |
| PPG | Sabit kubbe (basınç noktası) | Yaylı ada: 0,7 mm dışarıda, kuvvet yayla sınırlı (hedef ≈0,15 N) | Her bilekte temas; tepe basıncı gövde belirler, sensör değil |
| Tuşlar | Üstte yan yana 12 × 10,2 mm | Pillerin üstünde iki yanda 8,6 × 10 mm; tavanı izleyen kapak + kubbe yığını (pil kesesine basmaz) | Orta bölge ince kalır; iki tuş karıştırılamaz (26 mm ara + dokunsal işaretler; ISO 24503'ün ölçüleri okunmadı, uygunluk iddiası yok) |
| Kayış | Kulak, pim ciltten 2,2 mm, gövde 2,4 mm dışarı taşar | Yan yuvada 22 mm standart yaylı pim, tüm bedenlerde ciltten 2,25 mm; kayış teğet çıkar | Kullanıcı esnek örgü cırtlı (sport loop) kayışı seçebilir |
| Kapanış | 4 × M1.6 vida | PSA conta + kademeli dudak, vidasız | Köşe burçları yok; pil kullanıcıca değişmez |
| Sızdırmazlık | — | Bütün su yollarının kapatıcısı çizili (15 Aralık 2026; [aşağıda](#sızdırmazlık-ip67-tasarım-hedefi)) | Hesapta çizildiği hâliyle IP67 üst sınırı; deney yok |
| Ter | — | Alt yüzde 2 yarı-eliptik nefes kanalı (±21°, 1,52 × 0,35 mm, yumuşak cilt kenarı) | Ter buharı uçlardan çıkar; 4 kanal temas alanını gereksiz azaltıyordu |
| Şarj | Düz tabanda 3 pin + 2 çelik disk, huni beşik | Eğik alt yüzde simetrik 3 gömülü düz ped (GND/+5V/GND; v57 kararı, delik yok) + alt yüze teğet 2 çelik disk; "bilek kolu" beşiği | Kayış kapalıyken bileğe takar gibi geçirilir; omuz, eğri ve mıknatıslar hizalar |

## Yerleşim

- **Orta bölge (|x| ≤ 8,3 mm):** 16,6 × 24,4 mm, 0,8 mm 6 katlı ana kart.
  - Üst yüz: ESP32-S3, nRF9151 SiP, hoparlör (yukarı ateşli), SiP kalkanına yapışık Z-LRA, MK1/MK2 mikrofon ve kapak mıknatısı için TMAG5273.
  - Alt yüz: eSIM ve 3 yay temas (tabana gömülü düz şarj pedlerinin iç ucuna basar).
  - Altta: yaylı PPG adası (MAX30101). Basılı konumda bile karta 0,25 mm boşluk kalır.
- **Yanlar (φ = ±18,8°):** iki pil hücresi, şişme payıyla 12,4 × 30,4 × 4,95 mm. Üstlerinde tuş kubbeleri ve paslanmaz destek plakası bulunur; plaka pile değmez.
- **Distal burun:** 40° eğik kamera yüzü. İçte 5,6 × 5,6 × 0,7 mm optik pencere, dışta 5,4 mm sürgülü kapak. Kapak kapalıyken kabartma çubuğu tam pencerenin üstüne gelir.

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
| Gövde kütlesi | 17,1 g | 17,0 g | 16,9 g | 16,9 g | 16,2 g |
| Pil | 2 × 451230 | 2 × 451230 | 2 × 451230 | 2 × 451230 | 2 × 401230 (≈%17 az) |
| Doğrulama | 11/11, 24/24 | 11/11, 24/24 | 11/11, 24/24 | 11/11, 24/24 | 11/11, 24/24 |

45 bilekte seçilen beden ve tepe basınç (kPa; ⚠ = 4,3 üstü):

| Bilek çevresi \ derinlik/genişlik | 0,62 | 0,66 | 0,70 | 0,74 | 0,78 |
|---|---|---|---|---|---|
| 142 mm | M 3,4 | S 3,2 | S 3,9 | XS 3,3 | XS 4,2 |
| 148 mm | M 2,9 | S 3,8 | S 3,2 | XS 3,9 | XS 3,3 |
| 154 mm | L 2,9 | M 3,2 | S 3,1 | S 3,6 | XS 3,2 |
| 160 mm | L 2,7 | M 2,8 | M 3,8 | S 2,9 | S 4,2 |
| 165 mm | L 2,9 | M 2,8 | M 3,2 | S 3,0 | S 3,5 |
| 170 mm | XL 3,0 | L 2,6 | M 2,7 | S 3,8 | S 2,8 |
| 176 mm | XL 2,4 | L 2,6 | M 2,6 | M 3,3 | S 2,8 |
| 183 mm | XL 2,3 | XL 3,1 | L 2,4 | M 2,5 | M 3,8 |
| 191 mm | XL 3,0 | XL 2,3 | L 2,8 | M 2,7 | M 2,9 |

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
| Gövde kütlesi | 17,2 g | 17,2 g |
| Alt yüz kirişi | 41,8 mm | 42,7 mm |
| Beden tarağı işareti | 2 çizgi | 1 çizgi |

6–17 yaş Türk çocuklarında ortalama bilek çevresi 12,5–16,8 cm'dir (Öztürk vd. 2017). 115–140 mm arası 30 bilekte, her bilek en iyi oturan bedenle (rahat kayış; hücre "beden, tepe basınç kPa"):

| Bilek çevresi \ derinlik/genişlik | 0,62 | 0,66 | 0,70 | 0,74 | 0,78 |
|---|---|---|---|---|---|
| 115 mm | XS 4,0 | XXS 4,4 ⚠ | XXS 4,1 | 3XS 4,1 | 3XS 5,3 ⚠ |
| 120 mm | XS 4,3 ⚠ | XS 3,9 | XXS 4,0 | 3XS 4,2 | 3XS 4,2 |
| 125 mm | S 3,8 | XS 3,8 | XS 4,2 | XXS 3,8 | 3XS 3,8 |
| 130 mm | S 3,5 | XS 4,3 | XS 3,6 | XXS 3,8 | XXS 4,1 |
| 135 mm | S 3,6 | S 3,6 | XS 3,6 | XS 3,9 | XXS 3,5 |
| 140 mm | M 3,6 | S 3,3 | S 4,2 | XS 3,4 | XXS 3,9 |

- 27/30 bilek 4,3 kPa sınırının altında (yalnız yetişkin bedenleriyle 16/30; en kötü tepe 7,50 → 5,27 kPa; 15 Aralık yeniden koşumu). Sınırı aşan üç bilekten ikisi 4,32–4,38 kPa; biri 5,27 kPa (115 mm, en yuvarlak kesit).
- Ortalama basınç en fazla 3,64 kPa; yaylı nabız adası 30 bilekte de cilde değiyor.
- Yetişkin 45 bilek sonucu değişmedi: çocuk bedenleri eklenince de 45/45, en kötü 4,22 kPa.
- 3XS'te pil hücre ekseni 13,5 mm'dedir (XS/XXS: 13,9 mm); 13,9'da hücreler yan duvarla 13,4 mm³ çakışıyordu.
- **Sınır ve iki çözüm yolu:** Çocuk bedenleri yalnız alt yüzün eğriliğini değiştirir. Cilde değen alt yüz kirişi 3XS'te 41,8, XXS'te 42,7 mm kalır (`check-3XS.json` / `check-XXS.json` → `chord_at_skin`; 52,1 mm dış zarf genişliğidir), boy 35 mm. 115 mm çevreli bileğin genişliği kesit biçimine göre 41,0–44,6 mm, 125 mm'ninki 44,5–48,5 mm'dir; en yuvarlak 115 mm bilekte 3XS kirişi yanlardan 0,4 mm taşar. Dar çocuk gövdesi kavramının kirişi 36 mm'dir. Kenarlar ciltten 7,6–11,2 mm yüksekte kalır (yetişkinde 6,7–8,4 mm).
  1. **Mevcut v84 ile önkol +25 mm takma** (`wear-comfort.json` → `child_wrists.forearm_shift_25mm`, +%12 çevre varsayımı): 30/30 bilek sınır içinde ve taşmasız (en kötü 4,21 kPa, maks taşma −2,0 mm); 15–25 N hızlı ayrılan (breakaway) çocuk kayışıyla önerilir.
  2. **Ayrı dar çocuk gövdesi kavramı** (10 Aralık 2026; `wear-comfort.json` → `narrow_child_chassis`, sentetik 36 × 31 mm, 13,5 g, 18 mm kayış, 4 eğrilik R 26/30/35/42 mm): 115–140 mm bilekte sıfır taşma (−2,5 mm), çocuk kayış gerginliğinde (1,0 N) **30/30 sınır içinde ve taşmasız** (en kötü 3,73 kPa, en kötü ortalama 2,68 kPa, min sallanma SF 13,3). Henüz CAD/PCB yerleşimi çizilmemiştir.

**İnce cilt (ileri yaş) ve yumuşak LSR cilt arayüzü:** doku yatağı 15 yerine 25 kPa/mm alınırsa sert tabanla rahat kayışta (1,5 N) 37/45 bilek sınırın altında kalır (en kötü 4,95 kPa); kayış bir kademe gevşetilirse (1,0 N) 45/45 (en kötü 3,78 kPa, ortalama hep ≤ 2,6 kPa). Alt yüze ince mikro-kaburgalı yumuşak LSR cilt arayüz pedi eklendiğinde (10 Aralık 2026; `wear-comfort.json` → `lsr_skin_interface`, seri yay `k_pad = 30 kPa/mm` varsayımı) **1,5 N normal kayışta bile ince cilt 37/45 → 45/45** (en kötü 4,11 kPa), yetişkin en kötü tepe 4,22 → 3,78 kPa (en kötü ortalama 2,66 kPa), çocuk bilekleri 27/30 → 29/30 düzeyine iyileşir. 25 kPa/mm ve 30 kPa/mm değerleri analitik varsayımdır. İlk takıştaki soğukluk açısından ped PC'den farklı değildir: yeni 25–30 Shore A ped için ısıl malzeme sabiti girilmedi, 40 Shore A LSR zar kaydı (513,8 W·s^0.5/(m²·K)) vekil alındı. Mat PC'ye (536,7) göre ilk temas sıcaklığı yalnız 0,12 °C yüksek; algılanamayacak kadar küçük bir fark (`lsr_skin_interface.thermal_first_contact`).

## Bilekte doğrulama: konfor maketi

Hedefin asıl kanıtı bilekte ölçümdür. Bunun için her bedenin konfor maketi hazır:

- **Biçim:** Elektroniksiz, gerçek dış biçimde dolu tek parça. Kayış yuvası ve pim delikleri gerçek; tuşlar gövdeye kaynak.
- **Dosyalar:** `stl/<beden>/maket.stl`, M bedeni için `stl/maket.stl`. Proksimal uç tablada, desteksiz basılır.
- **Kütle:** [maket_hissedilmez84.py](../../scripts/mechanical/maket_hissedilmez84.py) PETG doluluğunu PrusaSlicer'da dilimleyerek seçer; dilimleyicinin bildirdiği kütle gerçek bilekliğin kütlesine ±0,2 g eşittir ([maket.json](maket.json)).

Protokol ve geçme ölçütleri: [V84_KONFOR_DENEMESI.md](../../docs/verification/V84_KONFOR_DENEMESI.md).

| Beden | Dosya | Doluluk (PETG, gyroid) | Dilimleyici kütlesi / hedef | Baskı süresi | Ağırlık merkezi ciltten (maket / gerçek) |
|---|---|---|---|---|---|
| 3XS | [stl/3XS/maket.stl](stl/3XS/maket.stl) | %68,0 | 17,32 / 17,23 g | 1 sa 44 dk | 1,65 / 1,81 mm |
| XXS | [stl/XXS/maket.stl](stl/XXS/maket.stl) | %71,1 | 17,30 / 17,16 g | 1 sa 46 dk | 1,83 / 1,92 mm |
| XS | [stl/XS/maket.stl](stl/XS/maket.stl) | %74,2 | 17,19 / 17,09 g | 1 sa 46 dk | 2,05 / 2,12 mm |
| S | [stl/S/maket.stl](stl/S/maket.stl) | %77,3 | 16,95 / 17,02 g | 1 sa 45 dk | 2,28 / 2,31 mm |
| M | [stl/maket.stl](stl/maket.stl) | %80,4 | 16,71 / 16,91 g | 1 sa 43 dk | 2,49 / 2,48 mm |
| L | [stl/L/maket.stl](stl/L/maket.stl) | %83,5 | 16,79 / 16,88 g | 1 sa 45 dk | 2,57 / 2,56 mm |
| XL | [stl/XL/maket.stl](stl/XL/maket.stl) | %83,5 | 16,31 / 16,24 g | 1 sa 42 dk | 2,74 / 2,71 mm |

22 Aralık 2026'da bugünkü gövde kütlesine göre yeniden dilimlendi: maketlerin biçimi değişmedi, dolulukları değişti; dilimleyici yedisinde de uyarı vermedi. Maketin kütlesi gerçek bileklikle ±0,2 g, ağırlık merkezi ±0,2 mm eşit olduğundan, bilekte basınç, sallanma ve farkındalık ölçümleri doğrudan gerçek bilekliği temsil eder. Sıcaklık ve titreşim ise çalışan prototip ister.

## Bilek kolu şarj beşiği ([dock84.scad](dock84.scad))

Görme engelli kullanıcının bilekliği görmeden şarja koyabilmesi için beşik bir "kol" biçimindedir:

1. Bileklik, kayışı **kapalıyken**, bileğe takar gibi kolun ucundan geçirilir; kamera burnu kolun ucuna bakar.
2. Kolun üstü bileklik alt yüzüyle aynı eğridedir (R 43,8 mm). Gövde sağa sola kaymadan kendiliğinden ortalanır.
3. Bileklik, proksimal ucu omuza dayanana kadar itilir (Y hizası, elle hissedilir). İki N52 mıknatıs gövdedeki çelik diskleri çekerek son milimetreyi tamamlar.
4. Simetrik 3 pin (GND/+5V/GND) gömülü düz pedlere basar (sıkışık çıkıntı 0,2 mm, dinlenmede 0,6 mm). Pin sırası simetrik olduğu için ters takma yoktur. Şarj başlayınca `ChargeFeedback` titreşimle ve sesle onaylar.
5. Kolun üstünde PPG adası için boşluk cebi vardır, ada şarjda ezilmez. Kayış halkası kolun altından serbest geçer; kol kesiti ≈128 mm çevreli olduğundan en küçük bilek halkası da geçer.
6. Tabanda ≈150 g balast boşluğu var; tek elle çıkarırken beşik kaymaz. Pin kabloları kolun içinden omuza, oradan tabandaki USB-C kartına iner. Mıknatıslar baskı duraklatılarak ceplerine konur.

![Beşik](preview/dock.png)
![Bileklik beşikte](preview/dock_seated.png)

![İç yerleşim](preview/cutaway.png)
![Alt yüz: yaylı PPG adası, 3 gömülü düz şarj pedi, çelik diskler, nefes kanalları](preview/bottom.png)
![Mahremiyet kapağı kapalı](preview/privacy_closed.png)

## Sızdırmazlık (IP67 tasarım hedefi)

15 Aralık 2026. [IP hesabının](../../docs/mechanical/IP_HESABI.md) "Düzeltmeler" listesi CAD'e uygulandı: her su yolunun kapatıcısı artık çizili ve komşusuna değiyor. Elastomer, yapışkan ve zar parçaları takılı (sıkışmış) hâlleriyle çizilir ve `stl/seals.stl`'de toplanır; gömülü şarj pedleri `stl/pads.stl`'dedir. Proje kuralı: her yapıştırma ve conta bandı kesintisiz ≥ 0,8 mm (`SEAL_LAND`).

| Yol | Çizimdeki kapatıcı | Ölçü |
|---|---|---|
| Basınç dengeleme | GORE VE80205 (Ø5,0, 0,31 mm, yalnız içten) tavanın altındaki Ø6,5 mm düz yatakta | Ø1,2 delik artık U1'in üstünde tavandan iniyor (x −4,25, y 5,6). Eski yeri proksimal duvarda ek yerinin üstündeydi; taban dudağı kesitin %99,7'sini kapatıyordu ve duvarlarda Ø5 düz yer yok. Yatak Gore'un hedef alanı kadar (dış çap + 1,5 mm). |
| Hoparlör LS1 | Ön yüz 0,15 mm çift taraflı bantla tavanın altındaki düz oturma çerçevesine yapışık | Eski boşluk 0,75–2,01 mm. Izgara 6 × 3,44 × 0,75 mm'ye daraldı (eski 3,9 mm); bant her kenarda ≥ 0,8 mm. Çerçeve READ tuşunun eteğinden uzak durmak için 7,64 mm'de biter, ön yüzün dış 0,46 mm'si bantsız. |
| Mikrofonlar | ePTFE akustik zar (Ø2,5 × 0,12 mm, IP67 sınıfı varsayım) tavanın altındaki düz yatakta; silikon bot zara değer | Bot takılı hâliyle çizildi, serbest boyu 0,3 mm uzun (sıkıştırma payı). MK2'nin tavan portu, READ tuşunun eteğine yer bırakmak için 0,775 mm içeride; bottaki eğik kanal iki portu birleştirir. |
| Tuşlar | LSR (30A) etek, 0,3 mm: başlığa iki bileşenli kalıplı, açıklık çevresinde tavanın iç yüzüne 0,8 mm bantla yapışık | Eski PC tutma flanşı kalktı, başlığı etek tutar. Kubbe basınca 0,25 mm'lik yarığın altındaki etek esner. |
| PPG adası | LSR (30A) dönel körük, 0,2 mm: PC diske 0,9 mm, tabana 0,8 mm bantla yapışık; yay biçimli kıvrım adanın 0,7 mm yolunu yuvarlanarak alır | Dinlenme hâlinde çizildi. Tabandaki bant şarj yay temasına 0,1 mm kalır. |
| Kamera penceresi | 5,6 × 5,6 × 0,7 mm PC pencere, R0,8 köşe, içten PSA | Bant her kenarda 0,8 mm (eski 0,30). Üst kenar tavanın iç eğrisine girdiği için tavanda pencere kadar sığ bir cep açıldı; cebin üstünde en az 0,74 mm PC kalıyor (düşey). |
| LED difüzörü | 4,2 × 4,2 × 0,7 mm buzlu PC, R0,8 köşe, içten PSA | Bant yanlarda ve altta 0,8 mm, **üstte 0,6 mm (sığmadı)**: dış köşede tavan daha da alçalıyor; pencereyle aynı 0,74 mm tavan sınırında üst bant ancak 0,6 mm olur (eski 0,20). |
| Şarj | 3 gömülü düz ped (Ø2,4 × 0,35 mm ped + Ø1,2 gövde, altın kaplı) | Tabanda açık delik yok; karttaki Ø1,0 yay temas pedin iç ucuna basar. Beşiğin pinleri sıkışınca pede değer (çıkıntı 0,2 mm). |
| Ek yeri | 0,2 mm PSA conta, duvar halkası boyunca | Bant 0,99 mm; dudak oluğu dışarıda. |

- **Hesap:** çizildiği hâliyle **IP67 üst sınırı** (önce IP40). Her açıklık, öteki açıklıklar tıkalıyken yalnız kendi çizili kapatıcısıyla iç boşluğu kapatıyor; bütün kapatıcılar birlikte iç boşluğu kapalı bir hacim yapıyor ([ip-estimate.json](ip-estimate.json)). Jet (IPX5/6) ve 2 m IPX8 parça belgelerinde yok. Hiçbir numune suya girmedi.
- **Kural dışı:** LED difüzörünün üst bandı 0,6 mm. 0,8 mm için LED merkeze kaymalı (parlama geometrisi değişir) ya da difüzör gövdeyle 2K kalıplanmalı.
- **Açık kalan tasarım kararları:** kubbe kuvveti (1 N kubbe bilekten soğuk suya girişte kendiliğinden basılır; ≥ 2,5 N ya da su altında tuş olayları yok sayılmalı), akustik zarın parça seçimi, körük ve etek için LSR kalıp tasarımı, PSA ve bant tedarikçisi.
- Yeni prob 20: bütün contalar, zarlar, bant, PSA ve gömülü pedler komşularına değer ama girmez (`0,000 mm³`). Prob 15'e tuş eteği ve zarlar eklendi.

## Doğrulama ([check.json](check.json), `check-3XS/XXS/XS/S/L/XL.json`)

`check_hissedilmez84.py`: yedi bedende de **PASS** (15 Aralık 2026, sızdırmazlık parçalarıyla: her beden için **11/11 parça** [`seals`, `pads` dahil] ve **24/24 prob** `0,000 mm³` çakışmayla geçer; en büyük prob hacmi 0,00022 mm³, değen yüzlerin yuvarlama artığı; M bedeni için önizlemeler üretildi).

- **Parçalar (11/11):** `base`, `top`, `window`, `diffuser`, `shutter`, `island` tek gövdeli kapalı manifold. `caps` iki ayrı tuştan oluşur. `seals` bütün elastomer, yapışkan ve zar parçaları (tuş etekleri, PPG körüğü, Gore ve ePTFE zarlar, mikrofon botları, hoparlör bandı, ek yeri PSA'sı); `pads` 3 gömülü şarj pedi. `worn` gövde + ayrık tuşlar/kapak/ada/pedler. `dock` içinde iki kapalı mıknatıs cebi var; bunlar baskı duraklatılarak dolduruluyor.
- **Gövde, optik ve sızdırmazlık probları (20/20, 0,000 mm³):**
  - Piller (şişme payıyla): kabuk, kart, yongalar, kamera ve tuş yığınıyla çakışmıyor.
  - Kart ile PPG adası: dinlenmede ve tam basılı (0,7 mm) konumda çakışmıyor.
  - Üst/alt yüz yongaları ve mikrofon botları: serbest.
  - Kamera modülü, iç pencere ve az ışık LED difüzörü/perdesi: serbest. Görüş konisi (±35°) kapak açıkken gövdeye, kapağa ve tuşlara değmiyor. Kapalı kapak açıklığı tamamen örtüyor.
  - Tuş başlıkları gövdeden 0,25 mm boşlukta; kubbe yığını pil kesesine değmiyor.
  - Taban/kapak ek yeri 0,2 mm.
  - 22 mm kayış ucu ve yaylı pim yuvaya sığıyor; yuva iç boşluğu delmiyor.
  - Çelik diskler, mahremiyet kapağı (açık/kapalı): serbest.
  - Contalar, zarlar, bant, PSA ve gömülü pedler komşularına değiyor ama girmiyor (prob 20); şarj yay temasları pedlere değiyor, PPG körüğüne 0,1 mm kalıyor.
- **Beşik probları (4/4):** oturmuş bileklik beşikle çakışmıyor. Sıkışmış pinler gömülü düz pedlere değiyor, gövdeye girmiyor. Pin delikleri mıknatıs ceplerini kesmiyor. Kayış uçları kolun yanından serbest iniyor. Tüm 7 bedende beşik kol çevresi kapalı kayış halkasından küçüktür (`dock_loop_ok: true`, 3XS 104,8 mm < 115 mm).
- **Kütle (kayış hariç):** 3XS 17,23 g, XXS 17,16 g, XS 17,09 g, S 17,02 g, M 16,91 g, L 16,88 g, XL 16,24 g (sızdırmazlık yatakları ve dolu ped yuvalarıyla her bedende +0,10–0,11 g). Ağırlık merkezi ortada, ciltten 1,8–2,7 mm yüksekte.
- Beden tarağı ([stl/beden_taragi.stl](stl/beden_taragi.stl)): 7 ayrı kapalı gövde (2 çocuk + 5 yetişkin plakası).


## Dosyalar

- CAD: [hissedilmez84.scad](hissedilmez84.scad)
- Bekleyen gövde düzeltmesinin denemesi: [ped-ucu-denemesi](ped-ucu-denemesi/README.md) (şarj pedi uçları z = 1,05'te düz; yedi bedende ölçüldü, bu çizime işlenmedi) ve [kart-tutucu-denemesi](kart-tutucu-denemesi/README.md) (kartı tutan kanca, dayanak ve baskılar; yedi bedende ölçüldü, bu çizime işlenmedi)
- Anten yeri ölçümü: [anten-yeri-denemesi](anten-yeri-denemesi/README.md) (deneme kartında kablo yedi bedenin hepsinde yalnız en küçük antene ulaşıyor; metale en çok 2,3–3,2 mm; üç seçenek).
- Doğrulama: [check_hissedilmez84.py](../../scripts/mechanical/check_hissedilmez84.py) → [check.json](check.json)
- Konfor karşılaştırması: [wear_comfort_check.py](../../scripts/mechanical/wear_comfort_check.py) → [wear-comfort.json](wear-comfort.json), [kesit çizimi](preview/wear_sections.svg). Sayıların hesapla birebir aynı olduğunu `--check` denetler (`scripts/check.sh`'te, ≈45 sn); sıralama ve SCAD tutarlılığını [wear_comfort_oracle.py](../../tests/placement/wear_comfort_oracle.py). Aynı dosyada PoC önkol beşiği karşılaştırması da var (`poc_ergo_cradle`; sallanma güvenlik katsayısı beşikle de < 1, 0,33–0,35): ayrıntı [v85 README](../v85-poc-ses/README.md#ergonomik-kavisli-önkol-beşiği).
- Beşik CAD: [dock84.scad](dock84.scad); beden tarağı: [beden_taragi84.scad](beden_taragi84.scad) → [stl/beden_taragi.stl](stl/beden_taragi.stl); önizleme sahnesi: [render84.scad](render84.scad)
- Bedenler: M çıktıları `stl/`, `check.json`; diğerleri `stl/<3XS|XXS|XS|S|L|XL>/`, `check-<beden>.json` (`REHBER_SIZE=3XS … XL`)
- STL: [base](stl/base.stl), [top](stl/top.stl), [caps](stl/caps.stl), [window](stl/window.stl), [diffuser](stl/diffuser.stl), [shutter](stl/shutter.stl), [island](stl/island.stl), [seals](stl/seals.stl), [pads](stl/pads.stl), [dock](stl/dock.stl), [worn](stl/worn.stl) (konfor aracı için dış yüz)
- IP hesabı: [ip_estimate.py](../../scripts/mechanical/ip_estimate.py) → [ip-estimate.json](ip-estimate.json); açıklama [IP_HESABI.md](../../docs/mechanical/IP_HESABI.md)

```sh
# OpenSCAD ve trimesh ortamı: docs/TOOLS.md ve .tools/cad-debs
for b in 3XS XXS XS S M L XL; do REHBER_SIZE=$b OPENSCAD=<openscad> .tools/placement-python/bin/python scripts/mechanical/check_hissedilmez84.py; done
.tools/placement-python/bin/python scripts/mechanical/wear_comfort_check.py           # wear-comfort.json + SVG yeniden yazılır
.tools/placement-python/bin/python scripts/mechanical/wear_comfort_check.py --check   # yazmaz; kayıtlı JSON hesapla aynı mı
.tools/placement-python/bin/python -W error tests/placement/wear_comfort_oracle.py
```

## Sınırlar

- Bütün sonuçlar OpenSCAD + `trimesh` geometri denetimi ve hesap modelidir. Baskı, IP67 daldırma, düşme, bilekte sıcaklık, basınç haritası ve kullanıcılı konfor denemesi yapılmadı.
- Basınç modeli doku sertliği (15 kPa/mm), kayış gerginliği (1,5 / 3 N) ve elips bilek kesiti varsayar; sayılar tasarımları karşılaştırmak içindir.
- Pil hücresi (451230 / XL'de 401230 sınıfı) ve yaylı PPG adasının yayı seçilmedi. Hücre kapasitesi tedarikçiden doğrulanmalı; iki hücre eş olmalı ve tek koruma devresiyle paralel bağlanmalı.
- Beden bantları modelin sırt yarıçapı tahminidir; beden tarağının seçtiği bedenin basınç filmiyle doğrulanması gerekir. Kayış iki kat sıkılırsa (3 N) tepe basınç 7,3 kPa'ya çıkabilir; takma rehberi ve `WearFitMonitor` bunu önlemek için var.
- Kamera sabit: motorlu tambur kendiliğinden yukarı/aşağı tarayabiliyordu; v84'te görüş ±35° ve kullanıcı sesle yönlendirilir. Motorlu tambur v83'te kalıyor.
- Tuş kubbesi yığını ve PSA ek yerinin sızdırmazlığı tasarım hedefidir; kanıtlanmış değildir.
- **IP hesabı (15 Aralık 2026, [IP_HESABI.md](../../docs/mechanical/IP_HESABI.md), [ip-estimate.json](ip-estimate.json)):** ilk çizim IP40 idi (altı yolun kapatıcısı yoktu ya da yerine oturmuyordu, basınç deliği kördü). Contalar çizildikten sonra çizildiği hâliyle **IP67 üst sınırı**; LED difüzörünün üst bandı 0,6 mm ile kural dışı. Jet (IPX5/6) ve 2 m IPX8 belgesiz. Bu bir hesaptır, IP67 deneyi yapılmadı.
- Bilek kolu beşiğinin mıknatıs çekim kuvveti ve pin temas kuvveti ölçülmedi.
