# Eski donanımdan dersler: yeni anakart için

25 Aralık 2026'nın kaydıdır; v13 26 Aralık'ta değişti (kasası çizildi, 14,1 mm oldu, bedeli yenilendi). Güncel sayılar [v13](../../../v13-modullu/README.md) belgesindedir. Depo yalnız okundu, hiçbir dosyası değişmedi. Yeni kart çizilmedi, hiçbir şey ölçülmedi. "Denendi" yazan yerler bilgisayarda, **yapay** bir kartla sınandı; o kart tasarım değildir.

Yollar `/home/garipadam/Desktop/tübitak/` köküne göredir. Kısaltmalar: **B** `scripts/hardware/v84_rev_a_board.py`, **M** `scripts/hardware/v84_rev_a_measure.py`, **C** `scripts/hardware/v84_rev_a_route.cpp`, **S** `scripts/hardware/v84_rev_a_schematic.py`, **EB** `scripts/hardware/v84_electronics_budget.py`.

## Kısa cevap

1. **105 kurallık denetim listesi hazır:** [denetim-listesi.json](denetim-listesi.json). Her satırda kural, sınır, ölçme yolu, eski hata ve dosya:satır var.
2. **Eski araçlar yeni karta uyuyor.** 45 × 35 mm, 4 katman, tek yüz, 41 yapay parça: 132 bağlantının hepsi çekildi, KiCad 0 hata verdi, çekim ve denetim 14 saniye sürdü. Bunun için iki Python betiğinde 13, yönlendiricide 4 yerde değişiklik, parça adlarına bağlı listelerin yenisi ve küçük bir "bütçe" modülü gerekti; hepsi deneme betiği `uyarlama_denemesi.py` içindeydi. **Betik saklanmadı** (geçici klasördeydi); sonuçlar aşağıda, bugünkü araçlar `scripts/hardware/v14_*.py`'dir.
3. **Bugünkü iç yükseklikte (10,2 mm) kart 0,8 mm olmalı.** Kart pilin üstüne binerse modülün üstünde yalnız 0,03 mm pay kalır; 1,0 mm kart 0,17 mm sığmaz.
4. **Para en büyük tehlike.** 15.000 TL'nin altında kalmak için kart, parçalar, dizgi, kamera, kargo ve vergiye en çok 6.855 TL (her kalem pahalı çıkarsa 3.307 TL) kalıyor. Depodaki eski v64 tahmininde parça bedeli **dışındaki** sipariş giderleri bile 9.501 TL tutuyordu: o yolla sığmaz.

## 1. En pahalıya mal olacak on ders

| Kimlik | Ders | Kaynak |
|---|---|---|
| A1 | Kamera kablosu ters eşlenmişti; modül ters beslenecekti. Satıcı çizimi görülmeden sipariş yok | `hardware/v12-hissedilmez/README.md:234,270` |
| A4 | Gerilim hesabında kart bakırı, bobin direnci ve hoparlör akımı unutulmuştu | aynı dosya `:60`; `hardware/v12-hissedilmez/yerlesim-denemesi/README.md:60-82` |
| B1 | Kondansatör düz çizgide 3,5 mm, bakır boyunca 23 mm uzaktaydı. Hepsi bakır boyunca ölçülür | `hardware/v12-hissedilmez/yerlesim-denemesi/README.md:103-104,119` |
| B2 | Besleme bacağının altında yanlış düzlem parçası vardı | aynı dosya `:119,131` |
| B20 | Aynı hattın delikleri birbirine fazla yakın düşer; KiCad bunu yalnız uyarı sayar | `C:149,170` |
| B26 | "DRC 0 hata" denen kartta 247 bağlantı çizilmemişti | `docs/incidents/2026-11-23-hata-incelemesi.md:42` |
| D1 | Kart kasada hiçbir yere oturmuyordu (temas 0,000 mm³) | `docs/incidents/2026-11-28-normal-kasa-incelemesi.md:41` |
| D17 | Su altında çöken kapak tuşa basardı | `hardware/v13-modullu/README.md:165` |
| D18 | Ölçülü çizimi okunmayan parça yuvarlak ya da iki kat büyük çıktı | `hardware/v13-modullu/maliyet.json:167`; `docs/incidents/2026-11-24-hata-incelemesi.md:12` |
| C5 | Bilerek bozulan yeri bulamayan denetim "geçti" diyordu | `tests/placement/v84_rev_a_body_test.py:209-219` |

**İnsan incelemesi hiçbir eski kartta yapılmadı** (`hardware/v12-hissedilmez/yerlesim-denemesi/README.md:158`). Bu listeyi geçmek onun yerine geçmez.

## 2. Araçlar

### Ortam

```sh
. /tmp/claude-1000/s/308307728502/scratchpad/v14/kicad-env.sh     # kicad-cli, pcbnew, ortools ($PY), resmî kılıflar ($KFP)
export PYTHONDONTWRITEBYTECODE=1
```

- KiCad 9.0.2, ortools 9.14, numpy çalışıyor. OpenSCAD ve PrusaSlicer bu ortamda yok.
- Açılmış KiCad `/tmp`'dedir, **yeniden başlatınca silinir**. Kaynağı `.tools/cad-debs/kicad_9.0.2+dfsg-1_amd64.deb` ve `.tools/kicad-footprints_9.0.2-1_all.deb`.
- Resmî **sembol** kütüphanesi yok; `KICAD9_SYMBOL_DIR` verilmezse `scripts/common/kicad_sexpr.py:8` durur (S:33 kendisi koyar).
- "schema file api.v1.schema.json not found" iletisi zararsız.
- **Depoya yazan komutlar, yeni kart için koşmayın:** `v84_rev_a_schematic.py` (`--check` dışında, `--erc` dahil), `v84_rev_a_board.py --record`, `v84_electronics_budget.py` (`--check` dışında, `--place` dahil), `v13_station.py --cad`.

### Yönlendirici (C)

`v84_rev_a_route <girdi.bin> <cikti.txt> <en çok tur> <tohum>`; derleme `g++ -O3 -march=native` (B:741-744).

**Girdi**, küçük-endian ikili, sırayla (C:183-199; yazan taraf B:722-738):

| Alan | Tür | Anlamı |
|---|---|---|
| W, H, L, N, C | 5 × int32 | ızgara eni ve boyu (nokta), iz katmanı, hat, iz sınıfı sayısı |
| VIA_COST | float32 | geçişin bedeli (10) |
| reach | (C+1)² × float32 | a sınıfının b sınıfına bıraktığı merkez uzaklığı, **ızgara adımı** cinsinden: (yarım en a + yarım en b + boşluk + pay) / 0,05. Son sınıf geçiştir |
| haritalar | (C·L+1) × W·H × int16 | sıra: sınıf·L + katman, en sonda geçiş haritası. 0 boş, n yalnız n. hat girer, −1 kapalı. Hücre no = j·W + i, j = 0 kartın alt kenarı |
| owner | W·H × int16 | bölünmüş düzlemde o hücre hangi hattın; 0 hiçbirinin |
| her hat | 4 × int32 | sınıf; düzlem (0 yok, 1 bütün düzlem, 2 bölünmüş düzlem); öncelikli mi; ped sayısı |
| her ped | int32 … | katman; doğrudan (1: kendi geçişiyle insin); hücre sayısı; hücreler |

**Çıktı**, metin (C:236-242): `hat no çekilemeyen`, `yol k,x,y …`, `gecis x,y`, `kapali no sayı`, `toplam bağlantı çekilemeyen`. **Çekilemeyen olsa da 0 ile çıkar**; sonuç `toplam` satırından okunur.

**Sınırları:**

- Izgara 0,05 mm (B:78). 45 × 36 mm = 901 × 721 nokta; yapay 151 hat, 410 ped 26 s, 64 MB.
- Tek tip geçiş, baştan sona. Kör ya da gömülü geçiş yok.
- Bir bütün düzlem + bir bölünmüş düzlem. 4 katman için uygun düzen: üst ve alt iz, In1 toprak, In2 3V3 ve ondan ayrılan VSYS/VBAT parçaları.
- Hat başına tek iz eni; bacağa girerken daralmaz (0,3 mm geçti, 0,4 mm Rev A'da geçmedi).
- USB çifti, boy eşitleme, empedans yok. USB hatları elle kısa ve yan yana denetlenir.
- Kart dikdörtgendir (B:602, B:713-718). Çentik, delik ve yuvarlak köşe haritada elle −1 yapılır.
- Dış katmana toprak dolgusu yapmaz (B:811-830 yalnız In1 ve besleme düzlemi).

### board.py ve measure.py: ne alınır

| İş | İşlev | Yeni kartta |
|---|---|---|
| Kılıf, ped, avlu okuma | B `Library` 105-169 | modülün avlusu elle (aşağıda) |
| Yerleşim çözme ve iyileştirme | B `solve` 360-493, `improve` 543-581 | `span` düzeltilince çalıştı |
| Kart dosyası kurma | B `make_board` 585-644 | 4 katman, tek yüz: çalıştı |
| Engel haritası, iz çekme | B `raster` 656-738, `route` 747-792 | kılıfın yasak bölgesini kendi okur (B:705-712) |
| Düzlem doldurma, DRC | B `planes` 811-830, `drc` 833-842 | In4 yerine In2: çalıştı |
| KiCad'siz ikinci okuma, resim | M `read`, `unconnected`, `closest`, `weak`, `near`, `copper_path`, `length`, `resistance`, `picture` | çalıştı |
| Tohum tarama, kayıt | B `record` 860-901, `errors` 853-857 | sabit yollar ve adlar değişmeli |
| Sabit adlı ölçümler | M `supply`, `sensitive`, `long_loops`, `paths`, `measure`; boş hat kümesiyle `antenna` | **çöktü**; ad listeleri yeni karta göre yazılır (M:378-394, 480-481, 537-551, 574-580) |

### Uyarlama denemesi

Bu komut 25 Aralık'ta çalıştırıldı; betik saklanmadığı için yinelenemez.

```sh
D=/tmp/claude-1000/s/308307728502/scratchpad/v14/dersler
$PY $D/uyarlama_denemesi.py $D/gecici/uyar yerlesim 7    # ≈1 dakika; sonra: span | iz | gecis | agir | olc | resim
```

| Deneme | Sonuç |
|---|---|
| Yerleşim, 45 mm kart, eski 27 mm sınırı | çözücü "INFEASIBLE"; `improve()` bunu söylemeden geçiyor |
| Aynısı, sınır kart ölçüsünden | "OPTIMAL" |
| Çekim, eski geçiş arası (7 hücre), 0,2 mm delik | delik arası 0,150 mm, KiCad 2 uyarı |
| Çekim, 8 hücre | delik arası 0,200 mm, uyarı yok |
| Düzlemi olmayan hat "ağır ped" listesindeyken | kart eksiksiz ama "çekilemeyen 1" |
| Listeden çıkarılıp VSYS sınırı yerleşime göre çizilince | **132 bağlantı, çekilemeyen 0, zayıf ped 0, DRC 0 hata** (2 serigrafi uyarısı) |

Dikkat edilecek yerler (listede E1–E16):

- **Modülün avlusu T biçimli.** KiCad'in kutusu 48 × 41,2 mm okunur. Kart üstünde kalan yer **19,5 × 20,2 mm**; pedler gövdeden (18 mm) taşar, 19,0 mm'dir. Gövdeden pay verince bu denemede 5 kısa devre çıktı.
- Aynı yapay listenin avlu toplamı 695 mm² (modül 394, kamera konnektörü 128). 45 × 35 karta doluluk %44. Pilin **yanına** sığan 23,7 × 35,4 karta %83: gerçek parça sayısı daha çok olacağı için tek yüzde oraya sığması beklenmez, kart pilin üstüne biner.
- `HEAVY`, `SPLIT`, `NEAR`, `PULLS`, `INSETS` yerleşime ve parça adlarına bağlıdır; sıfırdan yazılır.
- Tohum: Rev A 1–145 harcandı. Yeni kartta ayar tohumlarıyla son deneme tohumları ayrılır.

### Şema üreticisi (S)

- Devre `circuit()` içinde Python ile yazılır (141-282): `add(sayfa, ad, değer, sembol, kılıf, {bacak: hat})`. `None` bilerek boş bacaktır.
- `sketch(ad, bacaklar)` (97-112) kutu sembol çizer. Bacağa numara verilmezse taslaktır, karta geçemez.
- `build()` (347-384) dosyaları metin olarak üretir ve sembol bacakları = tasarım bacakları diye durur.
- `run_erc()` (395-421) ERC'yi ve bağlantı listesini bacak bacak karşılaştırır. Kopyada denendi: 0 ihlal, 5 sayfa, 113 parça, 1,6 s.
- Yeni kart için değişecek: `BASE`, `OUT`, `PROJECT`, `uid` ad alanı, `SHEETS`, `circuit`, `FLAGS`.
- **Hazır semboller:** BQ25628, BQ24074, MAX98357A (TQFN ve WLP), DRV2605L, LIS2DW12, TPS3808G01 (DRV), TPS63802, TPS7A02/7A20, AP2112K, kamera 24 uç. **Yok:** ESP32-S3-WROOM-1, PDM mikrofon, 6 eksenli algılayıcı; numaralı `sketch()` ile çizilir.
- **Hazır kılıflar ($KFP):** ESP32-S3-WROOM-1, 24 uçlu 0,5 mm FPC (Hirose FH12, Molex 502244, Jushuo AFC07, TE, Amphenol), PDM/I2S mikrofonlar, LGA-14 3 × 2,5 mm.

## 3. Gövde şartları (bugünkü v13)

Bu bölümde yalnız adı yazılan dosyalar: `.json` olanlar `hardware/v13-modullu/`, `v13_*.py` `scripts/hardware/`, `v13_*_test.py` `tests/placement/` altındadır.

| Konu | Değer | Kaynak |
|---|---|---|
| İç ölçü; dış ölçü | 55,4 × 36,0 × 10,2; 59,4 × 40,0 × 13,4 mm (kamerada 18,1) | `hardware/v13-modullu/dizme.json:3-11`; `hardware/v13-modullu/README.md:189` |
| Duvar, taban, kapak | 2,0; 1,6; 1,6 mm | `dizme.json:8-10` |
| Parçalar arası | ≥0,3 mm. **Kart eni en çok 35,4 mm**; 36 mm'lik kart sığmaz | `dizme.json:11`; hesap |
| Kapak çökmesi (1 m soğuk su, 15,75 kPa) | ortada 0,28 mm; altında **≥0,42 mm** boşluk. OKU üstünde 0,33, DUR üstünde 0,20 mm | `scripts/hardware/v13_water.py:32-40,90-98` |
| Kapak kalınlığı değişirse, ortada çökme | 1,2 → 0,66; 2,0 → 0,14; 2,4 → 0,08 mm | aynı hesap |
| Tuş kuvveti | Ø8 delikte su 0,79 N iter; tuş **≥1,18 N** (seçilen 1,57 N) | `v13_water.py:61-62,79-80`; `su.json:33-44` |
| En büyük tuş deliği | 1,0 N → Ø7,3; 1,57 → 9,2; 2,0 → 10,4; 2,5 → 11,6 mm | aynı hesap |
| Tuş arası | merkezden merkeze 10,4 mm; Ø8 başlıklar arasında yalnız 2,4 mm. Araya 0,6 mm yüksek bir sırt önerildi (denenmedi) | `hardware/v13-modullu/README.md:50`; `docs/incidents/2026-11-28-normal-kasa-incelemesi.md:117` |
| Tuş zarı | 1,0 mm silikon | `su.json:64` |
| Şarj konnektörü | LK-3PIN-1700404: 17 × 4 × 4 mm, 15 × 2 burun duvarın içinde, içeride 3,5 mm. Uç duvara dayanır; orta +5 V, yanlar eksi. **Kart, konnektörün hizasında uzunlamasına 51,6 mm'de bitmeli** | `dizme.json:169-184`; `scripts/hardware/v13_station.py:101-104` |
| Yaylı uç ezilmesi | 0,6 mm (izin 0,3–0,8) | `v13_station.py:122-124` |
| Kamera çıkıntısı | pencere ve payı 1,2 mm; istasyonun tırnaklarına ≥0,8 mm | `dizme.json:357`; `v13_station.py:105-112` |
| İstasyona oturma | kamera çıkıntısı aşağıda ve öne bakar; konnektör kamerayla aynı uçta; önü açık | `istasyon.json:3`; `hardware/v13-modullu/README.md:134-138` |
| Kayış | 22 mm; rayla çakışmaması için gövde boyu ≥58,0 mm; mıknatıslı kayış olmaz | `v13_station.py:113-115`; `hardware/v13-modullu/README.md:52` |
| Sıfırlama | içte reed anahtar; mıknatıs oturan saate ≥30 mm (bugün 59) | `v13_station.py:120-121` |
| USB | içeride, dış delik yok. İlk yazılım imzalı ve USB ile, kapak kapanmadan; sonrası kablosuz. **WROOM-1 kartında bunun için test ucu gerekir** (USB = GPIO19/20) | `hardware/v13-modullu/README.md:155,181,224`; `firmware/poc/XiaoS3Board.h:26` |
| Kapak | yapışık; pil değişimi kapağı kesmek demek | `hardware/v13-modullu/README.md:180` |
| Yapışma bandı | ≥0,8 mm | `su.json:17` |
| Kamera kapağı, kayış kulağı | hâlâ çizilmedi | `hardware/v13-modullu/README.md:189,225` |

### Kart pilin üstündeyken yükseklik (iç 10,2 mm)

Pil 5,4 + ara 0,3 + kart + parça + çökme payı 0,42 mm (ortada; kenara gidince azalır).

| | Kart 0,8 mm | Kart 1,0 mm |
|---|---|---|
| Modül, en çok 3,25 mm | 10,17: **0,03 mm pay** | 10,37: **0,17 mm sığmaz** |
| 2,0 mm'lik parça | 8,92 | 9,12 |
| Karttaki en yüksek parça | 3,28 mm | 3,08 mm |
| Karta lehimli tuşun boyu | 2,3 mm | 2,1 mm |
| Kapağa yapışık 4 mm hoparlör kartın üstünde | 0,60 mm sığmaz | 0,80 mm sığmaz |

- v13'teki yerler aynı kalırsa kart; kamera, ışık, iki tuş ve hoparlörle çakışır. Dizme baştan yapılır.
- **Anten.** Üretici, antenin kart dışına taşmasını ve kutuda her yönde ≥15 mm boşluk ister. Bu gövdede hiçbir yönde sağlanamaz. Anten yana bakarsa kart en çok ≈29,4 mm derin olur; uca bakarsa 45 + 6 = 51 mm tutar ve şarj konnektörüne ≈0,9 mm kalır. Menzil denenmeden söylenmez.
- Ana oturum kamerayı eğmeyi hesaplıyor (`hardware/v14-anakart/durus.json`). Kamera artık dik yukarı bakmazsa istasyonun yuvası, ön tırnakları ve oturma yönü baştan çizilir.

### Ne değişirse ne yeniden gerekir

| Değişen | Veri | Betik ve test |
|---|---|---|
| İç ölçü, duvar, kapak | `dizme.json`, `su.json` | `v13_module_fit.py`, `v13_water.py`, `v13_station.py --cad` (OpenSCAD ister) ve testleri; istasyon baskı gramı → maliyet testi; README ve BAKIS sayıları |
| Tuş yeri, çapı, kuvveti | `dizme.json:91-120`, `su.json:33-44` | su, istasyon |
| Kamera yeri, eğimi | `dizme.json:43-59,243-256,357` | sığma (`v13_module_fit.py:36-41,82-90`), su, istasyon |
| Şarj konnektörü | `dizme.json:169-184`, `istasyon.json:25-38` | istasyon, `v13_module_fit_test.py:58-62` |
| Reed, kayış | `dizme.json:185-198`, `istasyon.json:39-46` | istasyon |
| Pil, uyku akımı | `dizme.json:306-356` | sığma. Bugünkü 2,28 mA XIAO'nundur; anakart hedefi ≤0,1 mA |
| Bacaklar | `dizme.json:257-305` | `v13_module_fit_test.py:47-53` bunları `firmware/poc/XiaoS3Board.h` ile eşitler; yeni kart başlığı ve `scripts/firmware/build_poc.sh:38-48` içinde yeni hedef gerekir |

**v13'ün üstüne yazmayın.** `tests/placement/v13_look_test.py:36-38` iç boyu 55,4 bekler. Dosyaları yeni klasöre kopyalayın; `v13_station.py:18-22` klasörü sabit yazar, `v13_water.py:17` "mikrofon" ve "ek_yeri"ni hep ister, `v13_module_fit.py:71-90` anten, kablo ve çıkıntı ölçüleri XIAO'ya özeldir. Yeni testler `scripts/check.sh`'e eklenir.

## 4. 15.000 TL hesabı

25 Aralık'ta 10.012 TL (en çok 14.942 TL). Tutarlar KDV dahil, %20 beklenmedik gider **eklenmeden**; beklenen / yüksek, TL. Kaynak `hardware/v13-modullu/maliyet.json`.

**Çıkacak: 2.699 / 3.258**

| Satır | Tutar | Dosya satırı |
|---|---|---|
| XIAO ESP32-S3 Sense | 2.338 / 2.583 | 9-21 |
| MPU6050 kartı | 212 / 265 | 35-46 |
| PAM8403 yükselteç | 29 / 185 | 47-60 |
| Delikli pertinaks | 20 / 25 | 85-96 |
| Seeed kargosu | 100 / 200 | 284-293 |

**Kısmen çıkacak: 100 / 250.** "Tuş, LED, transistör…" satırı (121-130); makaron ve küçük mıknatıs kalır.

**Kalacak: 5.545 / 8.943**

| Satırlar | Tutar |
|---|---|
| İşçilik (lehim, montaj, sızdırmazlık) | 2.000 / 3.500 |
| Reçine gövde 1.300 / 1.700; deneme baskısı 200 / 300; kayış 150 / 300 | 1.650 / 2.300 |
| Silikon 200 / 350; epoksi 150 / 300; film 60 / 150; pencereler 50 / 150 | 460 / 950 |
| Pil 241 / 302; hoparlör 85 / 106; motor 31 / 38 | 357 / 446 |
| Şarj konnektörü 221 / 276; reed 19 / 24; istasyon kablosu 80 / 150 | 319 / 449 |
| İstasyon baskısı 150 / 250; ağırlık 70 / 150 | 220 / 400 |
| Kablo 51 / 63; pil konnektörü 24 / 31; lehim malzemesi 163 / 204 | 238 / 298 |
| Kargo: Robolink, Robotistan, Motorobit | 300 / 600 |

**Eklenecek** (güncel tutarları bu haritada yok; üretim ve parça araştırmasından gelecek): kart üretimi (en az 5 adet), şablon ve kurulum, tek yüz dizgi, parçalar, ayrı kamera modülü, yurt dışı kargo, gümrük ve KDV, programlama ucu.

### Ne kadar yer var

| | Beklenen | Her kalem pahalı |
|---|---|---|
| Eklenecek her şeye kalan (KDV dahil) | **6.855 TL** | **3.307 TL** |
| Aynısı, KDV hariç, 1 $ = 51,5 TL | ≈111 $ | ≈53 $ |
| Biz lehimlersek, alet alınmazsa | 8.855 TL | 6.807 TL |

**Uyarı.** Depodaki tek dizgi tahmini v64'ündür (`hardware/v10/research/v64-esp32-host/fab-readiness.md:28-36`, 6 Kasım 2026, 6 katman, 2 dizili kart). Parça bedeli dışındaki giderleri: üretim ve şablon 37 $, dizgi 74,74 $, kargo 25 $, gümrük 17 $ = 153,74 $, KDV'yle ≈9.501 TL. Bu tutarla toplam, parça ve kamera **hariç** 18.175 TL olur; işçilik sıfırlansa bile 15.775 TL. Sığması için 4 katman, az çeşit parça ve daha ucuz dizgi sınıfıyla yeniden fiyat gerekir. En az sipariş adedinin tamamı tek saate yazılmalıdır.

Dosyayı uyarlarken:

- `v13_module_cost.py:56` yazdığı grupları sabit sayar: yeni "anakart" grubu toplama girer ama dökümde görünmez. `v13_module_cost_test.py:70-73` grup kümesini sabit bekler.
- "magaza" satırı adres, okunma tarihi ve stok=var ister; "tahmin" satırında yüksek fiyat ≥1,3 kat olmalı; yerel olmayan her satıcıya kargo satırı gerekir.
- 30 avroluk muafiyet 6 Şubat 2026'da kalktı; öğrenciler için dar bir istisna var (`hardware/v12-hissedilmez/SIPARIS_LISTESI.md:51-53`).

## 5. Bu haritanın sınırları

- Denenen kart yapaydır: parça listesi, hatlar ve yerler benim uydurduğum örnektir. Süre ve doluluk gerçek kartta değişir.
- Denenmeyenler: `--record`, `v13_station.py --cad`, Rev A'nın kart ve gövde testleri. v13'ün beş test dosyası (55 test) geçti.
- Kapağın sertliği (2.000 MPa), silikon ve film dayanımı varsayımdır (`su.json:5-16`).
- Hücrenin soğuktaki direnci ve izinli darbe akımı bilinmiyor.
- Kamera modülünün satıcı çizimi bu haritada okunmadı.
