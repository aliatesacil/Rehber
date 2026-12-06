# Sensör ortak kütüphanesi

- `Tmag3001Pair.h`, `SliderCalibration.h`: TMAG3001 manyetik sensör çifti ve slider kalibrasyonu.
- `MemsMicProfile.h`: `v83` çift yüksek-SNR IP67 dijital MEMS mikrofon (`MK1` + `MK2`, 37,3 mm huzmeleme tabanı, 0 ek GPIO) ve tekli/VM3011 profilleri, RAM-only mahremiyet ve kendi-TTS susturma politikası.
- `AudioFrontEnd.h`: 10 ms alt-çerçeveli 16 kHz gerçek zamanlı net ses ön-işleme (4. derece 120 Hz Butterworth HPF, çift mikrofon huzmeleme ve tek-taraflı rüzgâr bastırma, ZCR kapılı hızlı AGC, `<= 30 ms` VAD ve `100 ms` pre-roll).
- `SoundAlertDetector.h`: Cihaz içi 16 kHz Hann pencereli Goertzel çevre sesi tanıma (yangın/duman alarmı, acil araç sireni, korna, kapı zili).
- `ObstacleRanger.h`: Bilekteki ToF sensöründen (VL53L1X sınıfı, ≈4 m) baş/göğüs hizası engel uyarısı, "dokunsal sonar". ST ULD durum kodu eşlemesi, 3'lük ortanca süzgeç, profile göre acil/yakın/uzak bölgeleri ve histerezis, yakınlaştıkça kısalan darbe periyodu, **çarpışmaya kalan süreye (TTC) göre acil uyarı** (kararlı ışın okumalarından kapanma hızı; standart 1,5 sn, çocuk/kıdemli 2,0 sn, uzman 1,2 sn), IMU eğimiyle zemin/tavan ayıklama (zemin 27° koninin alt kenarıyla ve dirsek çevresinde dönen bilek yüksekliğiyle denetlenir) ve baş hizası işareti, yere bakarken ya da 300°/s'den hızlı kol hareketinde susma (yürüyüşteki normal kol sallanmasında artık susmaz), ayakta dururken yalnız acil giriş uyarısı, hız sınırlı `urgentEvent`. Arduino bağımlılığı yok. Test: [obstacle_ranger_test.cpp](../../tests/media/obstacle_ranger_test.cpp), [obstacle_ranger_floor_cone_test.cpp](../../tests/media/obstacle_ranger_floor_cone_test.cpp), [obstacle_ranger_ttc_test.cpp](../../tests/media/obstacle_ranger_ttc_test.cpp). Benzetim ölçümü: aşağıda. Donanım notu: [poc-tof-engel](../../hardware/v10/research/poc-tof-engel/README.md).

## Benzetim ölçümü: `ObstacleRanger.h` (5 Aralık 2026)

Bu bir benzetimdir, saha verisi değildir. Bilekte deneme yapılmadı.

**Yöntem.** [obstacle_sim_benchmark.cpp](../../tests/media/obstacle_sim_benchmark.cpp) gerçek `ObstacleRanger`, `TiltFilter` ve `MotionActivity` kodunu PoC hızlarında çalıştırır: ToF 20 Hz (33 ms bütçe, uzun kip), IMU 50 Hz, denetim adımı 5 ms.
- **Sensör modeli:** 27°'lik koni ≈250 ışınla örneklenir. Her ışın en yakın yüzeyden ρ·cos(i)/r² kadar döner. 5 cm'lik histogramda eşiği geçen en yakın tepe raporlanır. Eşik: %88 beyaz, koniyi dolduran hedef karanlıkta 3,6 m'de, güçlü güneşte 0,73 m'de %90 olasılıkla görülür (ST DS12385). Mesafe gürültüsü %1–3. Ayrıca sigma hatası, rastgele geçersiz durum (%0,5–5), kayıp örnek (%0–2), kısa kesintiler ve sahte okumalar var. Cam hiç dönüş vermez.
- **Kullanıcı modeli:** yürüme 0,8–1,4 m/s. Kol öndeyken adımla eşli eğim salınımı ±10–25° (adım harmoniği ve küçük sapma/yuvarlanma dahil). Ara sıra hızlı bilek hareketi; sarkan kol sarkaç gibi sallanır; kol kalkıp iner. İvmeölçer = bilek konumunun ikinci türevi + g; jiroskop = |ω|.
- **Algılama:** her profilde 2500 yaklaşma, kol önde. Engeller: duvar, direk (Ø5–30 cm), açık dolap kapağı (göğüs ve baş hizası), asılı tabela (alt kenar 1,35–1,8 m). Yansıtma 0,06–0,9. **Başarı:** engelden gelen ilk acil uyarı, bilek engele yatayda en az *son sınır* uzaktayken gelir. Son sınır, önceki tasarımın acil eşiği − 0,2 m'de sabittir: 0,60 / 0,80 / 0,80 / 0,40 m (standart / çocuk / yaşlı / uzman). İki tasarım ve tüm çalışma noktaları aynı ölçüte göre puanlanır. Wilson %95 güven aralığı (GA).
- **Tavan:** engel son sınırdan önce en az iki geçerli dönüş verdi mi? İki okumayla doğrulayan hiçbir süzgeç bu oranın üstüne çıkamaz.
- **Yanlış alarm:** her profilde 12 saat (72 × 10 dk) koridor, salon ve dış mekân yürüyüşü. Kol önde ya da sarkık, doğal salınım, zemin/tavan/yan duvar, en az 2,5 m'den geçen insanlar, gürültü. 1 s'den uzun sessizlikten sonra gelen acil uyarı bir alarm sayılır. Tek yanlı Poisson %95 üst sınır.
- **Rahatsızlık:** yoldan 0,30–0,60 m açıktan geçilen sütun (yarıçap 0,10–0,25 m): acil uyarı oranı.
- **Önceki tasarım:** her küme önceki `ObstacleRanger` ile de, aynı denemeler ve oturumlarla koşar. Önceki kod [obstacle_ranger_prev.h](../../tests/media/obstacle_ranger_prev.h) olarak donduruldu (yalnız tanı erişimcileri eklendi). Geliştirme tohumunda eski ikiliyle, eski son tohumda bu README'nin eski tablosuyla birebir aynı sonucu verdi.
- **Tohumlar:** tasarım ve tüm ayarlar yalnız geliştirme tohumunda (20261205) yapıldı. Kod dondurulduktan sonra yeni son tohum (90210417) **bir kez** koşuldu; raporlanan sayılar ondan. Eski son tohum (7340561) daha önce görülmüştü; yalnız karşılaştırma içindir.
- Her uyarının kaynağı (engel, zemin, duvar, insan, sahte) ortanca penceresinin kopyasıyla bulunur. Kopya, ranger'ın bildirdiği örnek akıbeti ve ortanca yuvasıyla tüm koşularda birebir tuttu (0 uyuşmazlık).

**Yeniden tasarım.** Eski tasarım acili mesafeyle veriyordu (standart 0,8 m) ve kolu 150°/s üstünde susturuyordu. Ölçüm üç sorun gösterdi: 0,8 → 0,6 m arası yürüyüşte yalnız 140–250 ms sürer; ±20–25°'lik adım salınımı 150°/s'yi aşar ve her aşım 250 ms susma demektir; kusursuz sensörle bile duvarların yalnız %83'ü zamanında uyarılır.
- **Acil = çarpmaya kalan süre (TTC).** Yaklaşma hızı, son 1,6 s'nin *sabit huzmeli* okumalarına uydurulan sağlam bir doğrudan gelir. En çok okumayı gürültü bandında (50 mm + %5) tutan doğru seçilir, sonra bu okumalarla en küçük kareler yapılır. Doğru yalnız şu koşullarda kullanılır: en az 5 okuma ve 0,4 s yayılım; huzmenin ortalama yönü (1 s'lik eğim ortalaması, adım salınımı burada söner) 10°'den az değişmiş; hız ≤ 3 m/s.
- **Acil olur:** ortanca okuma bu doğruyla uyuşur ve TTC ufuktan kısadır (standart 1,5 s; çocuk ve yaşlı 2,0 s; uzman 1,2 s; uzak bölge içinde). Ya da ortanca okuma sert sınırın altındadır (önceki acil eşik: 0,8 / 1,0 / 1,0 / 0,6 m). Ufuk "uyarıyı hisset, karar ver, bir adımda dur" süresidir; benzetime göre ayarlanmadı. Çıkış 1,3 × ufukta (histerezis); `urgentEvent` hız sınırı aynı.
- **Duran kullanıcı:** doğru "yaklaşmıyor" derse (|v| < 0,15 m/s, ≥ 1 s, okumaların %80'i doğru üstünde) sert sınır bölgesi Yakın'a iner. Duvar önünde duran kullanıcı acil darbe yağmuru değil, en hızlı yakınlık ritmini alır (160 ms, %70). Kol tamamen dururken eskisi gibi yalnız acil giriş olayı gelir.
- **Salınım susturmuyor.** Her okuma jiroskopla işaretlenir. Önceki okumadan beri ≤ 150°/s ise (33 ms'de huzme < 5° döner, koninin beşte biri) okuma doğruya girebilir. Daha hızlı okumalar yalnız ortanca ve bölgelere girer. Yalnız 300°/s üstü (adım salınımı değil: bilek hareketi, kol kaldırma/indirme) ve yere bakma süzgeci boşaltır ve susturur.
- **Eğim gecikmesi sınırı.** 250 ms'lik eğim süzgeci dönen kolun gerisinde kalır. Hatası e, de/dt = dθ/dt − e/τ'ya uyar; bu yüzden dL/dt = |ω| − L/τ ile hesaplanan L, |e|'nin üst sınırıdır (|ω| sapma ve yuvarlanmayı da içerdiği için temkinli). Sert sınırın altındaki okuma ancak huzme θ − L kadar aşağı baksa bile en alt ışını zeminin üstünde kalıyorsa acildir. Değilse en fazla Yakın'dır; zemin olabilecek Yakın okuma da Uzak'a iner. Salınım kapısı kalkınca hızlı aşağı bilek hareketlerinde zemin acil sayılıyordu (geliştirme tohumu, çocuk: 2,67 alarm / 10 dk); bu kural onu 0'a indirdi.
- Korunanlar: koninin en alt ışınıyla zemin denetimi, dirsekte dönen bilek yüksekliği, tavan sınırı, 3'lük ortanca, bölge histerezisi.
- API: `ObstacleConfig` alanları `swingDps` → `fastDps`, yeni `ttcHorizonMs` (0: yalnız mesafe) ve `stableDps`. `ObstacleCue`'ya `urgentByTtc`, `closingMmPerS`, `ttcMs` eklendi. Tanı için `lastSampleFate()`, `windowCount()`, `filteredSlot()` var. `PocRuntime.h` değişmedi.

**Sonuç (yeni son tohum 90210417, tek koşu).** Algılama hedefi (≥%95) hiçbir profilde **karşılanmadı**. Yanlış alarm hedefi (≤1 / 10 dk) dört profilde de **karşılandı**.

| Profil | Ufuk / sert sınır / son sınır | Algılama, yeni [%95 GA] | Algılama, önceki [%95 GA] | Tavan (≥2 dönüş) | Yanlış alarm / 10 dk, yeni (üst sınır) | Önceki (üst sınır) |
|---|---|---|---|---|---|---|
| standart | 1,5 s / 0,80 / 0,60 m | %48,9 [47,0–50,9] | %28,2 [26,4–30,0] | %64,4 | 0 (0,042) | 0 (0,042) |
| çocuk | 2,0 s / 1,00 / 0,80 m | %39,8 [37,9–41,7] | %23,9 [22,2–25,6] | %61,0 | 0,014 (0,066) | 0,208 (0,321) |
| yaşlı | 2,0 s / 1,00 / 0,80 m | %41,4 [39,5–43,4] | %22,3 [20,7–23,9] | %57,4 | 0 (0,042) | 0,111 (0,201) |
| uzman | 1,2 s / 0,60 / 0,40 m | %54,0 [52,0–56,0] | %36,0 [34,1–37,9] | %68,9 | 0 (0,042) | 0 (0,042) |

- Engelin son sınırdan önce en az iki kez göründüğü denemelerde algılama: %75,9 / %65,1 / %72,1 / %78,4 (önceki %43,7 / %39,1 / %38,8 / %52,2).
- Tanı, kusursuz sensör ve ±10° salınımla duvar: %100 / %99,8 / %100 / %100 (eski tasarım, eski son tohumda standart: %83,5).
- Çocuktaki tek alarm TTC'den, kaynak zemin.
- İlk acil uyarı, standart: çarpmaya medyan 0,87 s (p5 0,30 s, p95 1,50 s), bilek engelden medyan 0,92 m. Başarıların 997/1223'ü TTC'den geldi.
- Yakın bölge girişleri / 10 dk: 0,19 / 0,01 / 0,10 / 0,01 (önceki 0,33 / 0,46 / 0,18 / 0,49).

Engel türüne göre zamanında acil uyarı, yeni (önceki). Standart için %95 GA. Son sütun standart tavanı.

| Engel | Standart [%95 GA] | Çocuk | Yaşlı | Uzman | Tavan, standart |
|---|---|---|---|---|---|
| Duvar | %96,0 [94,2–97,3] (%54,1) | %91,8 (%50,5) | %93,8 (%46,5) | %97,4 (%63,1) | %100 |
| Direk | %42,6 [38,8–46,6] (%35,1) | %18,5 (%21,9) | %23,5 (%20,0) | %62,0 (%53,0) | %57,0 |
| Kapak, göğüs hizası | %88,5 [84,4–91,5] (%43,9) | %72,4 (%40,1) | %78,5 (%42,3) | %91,3 (%53,8) | %98,1 |
| Kapak, baş hizası | %11,5 [8,5–15,6] (%0,6) | %13,5 (%1,9) | %11,2 (%1,9) | %14,7 (%0,6) | %48,1 |
| Tabela | %6,9 [5,2–9,2] (%1,0) | %5,6 (%2,1) | %3,5 (%0,5) | %3,4 (%0,3) | %27,6 |

**Ayrı ölçülenler** (yeni / önceki; sıra standart, çocuk, yaşlı, uzman):
- Güçlü güneş (bilinen kayıp): %3,7 / %3,6; %0,1 / %0,3; %0,4 / %0,4; %17,6 / %16,2.
- Çerçevesiz cam (bilinen kayıp): dört profilde ikisinde de %0 (üst sınır %0,8).
- Bulutlu dış mekân: %26,6 / %19,9; %9,8 / %11,2; %15,1 / %11,9; %37,5 / %29,0.
- Gövdenin yolunda olup kolun bakmadığı direk: %28,3 / %21,0; %9,9 / %10,8; %14,6 / %14,0; %35,9 / %29,8.
- Yoldan 0,30–0,60 m açıktan geçilen sütun: acil uyarı %0–0,1 (önceki %0). Sensör sütunu geçişlerin ancak %1–2'sinde gördü. Bu yüzden erken uyarının rahatsızlığı hakkında bir şey kanıtlamaz.

**Eski son tohum (7340561, görülmüş; yalnız karşılaştırma).** Algılama, yeni: %47,0 / %39,5 / %40,9 / %53,0. Önceki: %27,4 / %22,6 / %23,6 / %36,2 (eski tabloyla birebir). Yanlış alarm / 10 dk, yeni: dört profilde 0 (üst sınır 0,042). Önceki: 0,028 / 0,25 / 0,17 / 0.

**Çalışma noktaları** (standart, son tohum, aynı denemeler; gönderilen ufuk 1,5 s ve `stableDps` 150; uygulanmadı):

| Ayar | Algılama [%95 GA] | Duvar | İlk uyarı, çarpmaya medyan | Yanlış alarm / 10 dk (üst sınır) |
|---|---|---|---|---|
| Ufuk 1,0 s | %46,4 [44,5–48,4] | %92,7 | 0,73 s | 0 (0,042) |
| **Ufuk 1,5 s (gönderilen)** | %48,9 [47,0–50,9] | %96,0 | 0,87 s | 0 (0,042) |
| Ufuk 2,0 s | %49,6 [47,6–51,6] | %96,5 | 0,92 s | 0 (0,042) |
| `stableDps` 100 | %46,0 [44,1–48,0] | %94,6 | 0,77 s | 0,014 (0,066) |
| `stableDps` 250 | %49,8 [47,8–51,7] | %96,3 | 0,91 s | 0,014 (0,066) |

Algılamayı sınırlayan yanlış alarm değil, engelin görülüp görülmediğidir. Hiçbir ayar %95'e yaklaşmaz: tavan standartta %64,4.

**Neden hâlâ kaçırıyor** (son tohum, standart, 1277 kayıp):
- **Görülmüyor (889):** engel son sınırdan önce iki geçerli dönüş vermedi. İnce ve koyu direkler (269), baş hizası kapak (162), tabela (452). Yansıtması 0,15'in altındaki engellerde başarı %7,4.
- **Baş hizası:** kol önde ≈1 m'deyken koni yakında 1,35 m'nin üstünü görmez. TTC 1,5–2 m'de uyarabildiği için bir kısmı artık yakalanıyor (%8,4; önceki %0,9). Ama tabelaların %72'si son sınırdan önce iki geçerli dönüş bile vermiyor; üstteki engel yaklaştıkça koniden çıkar. Bu kayıp olarak raporlanır. "Yukarı bak" tarama kipi eklenmedi.
- **Doğru oluşmadı, sert sınır da geç (292):** geç görünen koyu engeller, engelin önünde hızlı bilek hareketi, salınımın yalnız tepesinde görünen baş hizası engelleri (doğruya yetecek sabit okuma yok).
- **Çocuk:** bilek 0,75 m'de; 1,0 m'lik sert sınır zeminle karışır, eğim gecikmesi kuralı onu çoğu zaman Yakın'a indirir. Direk %18,5 (önceki %21,9) ve bulutlu dış mekân %9,8 (önceki %11,2) bu güvenlik kuralının bedelidir; GA'lar örtüşüyor. Kol düzken 2,1 m'den ötesi zemin sayıldığı için doğru da geç başlar.

**Sınırlar:**
- Sonuçlar benzetimin varsayımlarına bağlıdır: sensör modeli (koni, histogram, eşik), kol hareketi aralıkları, engel karışımı ve başarı tanımı. Ayarlar (`stableDps` 150, 10°/1 s yön kayması, 50 mm + %5 bant) geliştirme tohumunda seçildi.
- IMU yalnız eğim ve |ω| veriyor, işaretli hız yok. Yön kayması kuralı (1 s ortalama) ancak ≈1 s ve daha uzun dönüşleri yakalar; daha hızlılarını `stableDps` ve yere bakma kapısı tutar. Geliştirme tohumunda bu kural kapatılınca yanlış alarm değişmedi (0). Benzetimde olmayan yavaş kol indirmeye karşı bir önlemdir, ölçülmüş bir kazanç değildir.
- TTC düz ve sabit hızlı yaklaşım varsayar. Engele doğru dönme ve eğri yol modellenmedi.
- Acil uyarılar çarpmadan 1,5–2,0 s önce gelebilir. Kalabalık ve dar yerlerde erken uyarının rahatsızlığı bilekte ölçülmeli.
- `ObstacleRanger::kTiltTauMs` (250 ms), çağıranın `TiltFilter`'ıyla aynı olmalı (PoC'de öyle).
- Dirsekte dönme varsayımı hem benzetimde hem kodda var; benzetim bunu bağımsız doğrulayamaz.
- Modellenmeyenler: çok hedefli VL53L1X davranışı, parlak/aynasal yüzeyler, kapak camı çapraz konuşması, bacak ve kol gibi ince hareketli hedefler, gövdenin kendisi.
- Bilekte doğrulanması gerekenler: gerçek kol salınımı ve |ω| (150°/s sabit huzme varsayımı), eğim süzgecinin gecikmesi, zemin alarmları, TTC'nin yürüme hızındaki doğruluğu.

**Testler.** [obstacle_ranger_ttc_test.cpp](../../tests/media/obstacle_ranger_ttc_test.cpp) (yeni, 13 senaryo):
- uyarı mesafesi hızla büyür; yavaşta sert sınır devreye girer; profil ufukları;
- duran kullanıcı Yakın ritmi alır; sabit mesafe ve uzaklaşan hedef acil olmaz;
- duran kullanıcıya yaklaşan için tek olay; gürültüde titreme yok;
- 5 m/s'lik akla yatmaz hız; adım salınımı susturmaz; sabit okuma yoksa doğru yok;
- yavaş kol indirme; eğim gecikmesi; saat taşması; yalnız mesafe kipi.

[obstacle_ranger_test.cpp](../../tests/media/obstacle_ranger_test.cpp) ve [obstacle_ranger_floor_cone_test.cpp](../../tests/media/obstacle_ranger_floor_cone_test.cpp) beklentileri bilerek değişti:
- 1,2 m/s'lik yaklaşma acile 0,8 m'de değil 1,8 m'de (TTC 1,5 s) geçer ve Yakın'ı atlar.
- Profil karşılaştırması kol 10° yukarıdayken yapılır.
- 260°/s artık adım salınımı sayılır; hızlı hareket testi 350°/s kullanır.
- 0,82 m / −30° okuma, jiroskop 20°/s iken Uzak'tır (zemin olabilir), sabit huzmede Yakın.

[poc_runtime_test.cpp](../../tests/poc/poc_runtime_test.cpp) değişmeden geçer.

```
for t in tests/media/obstacle_ranger_test.cpp tests/media/obstacle_ranger_floor_cone_test.cpp tests/media/obstacle_ranger_ttc_test.cpp tests/poc/poc_runtime_test.cpp; do
  g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. "$t" -o /tmp/t && /tmp/t; done
```

**Önceki düzeltme (zemin ayıklama, korunuyor).** Zemin, koninin en alt ışınıyla (eksen − 13,5°) ve dirsek çevresinde dönen bilek yüksekliğiyle denetlenir. Eskiden yalnız eksene bakılıyordu ve yavaş indirilen kolda zemin acil sayılıyordu. Testi: [obstacle_ranger_floor_cone_test.cpp](../../tests/media/obstacle_ranger_floor_cone_test.cpp).

**Çalıştırma:** `scripts/tests/benchmark_obstacle_sim.sh` (≈2 dk, 16 iş parçacığı). Son tohumu çalıştırır ve raporu `release/reports/obstacle-sim-benchmark.json` dosyasına yazar. `--dev` geliştirme tohumunu, `--seed 7340561 --json <yol>` eski son tohumu, `--asan` ASan/UBSan ile kısa denemeyi çalıştırır.
