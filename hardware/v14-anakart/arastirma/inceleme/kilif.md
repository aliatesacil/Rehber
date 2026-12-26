# v14 anakart: kılıf incelemesi (ayna ve numara hatası avı)

25 Aralık 2026. Bakılan dosyalar: `hardware/v14-anakart/kicad/design.json` ve `kicad/footprints/` (hepsi 02:37 tarihli), aday kart `rehber-v14-aday.kicad_pcb` (02:43; kopyası üstünde bakıldı). Bu inceleme projede hiçbir dosyayı değiştirmedi. Kart ve parça elde yok: hiçbir şey ölçülmedi, yalnız çizimler karşılaştırıldı.

## Sonuç

- **Ayna ya da numara hatası yok.** 23 kılıfın hepsine bakıldı. Bütün ped numaraları üretici çiziminin üstten bakışıyla aynı köşede ve aynı yönde.
- **Kartı çalışmaz yapan kılıf hatası yok.**
- Üç düzeltme gerekiyor; üçü de kılıf dosyasında birkaç satır:
  1. U7 (ve U3) kılıfında kart üstünde 1. ucu gösteren işaret yok.
  2. U9 (hareket algılayıcısı) kılıfında "altı boş kalsın" bölgesi yok; aday kartta altına geçiş ve iz girmiş.
  3. J4'ün kart üstündeki noktası, konnektörün kendi 1. ucunun ters ucunda.

Koordinatlar: mm, kılıfın kendi ekseni, +x sağa, +y aşağıya, üstten bakış.

**GPS ve nabız ölçer bu listede yok.** İncelenen design.json'da (88 parça) ikisi de yok; kılıfları seçilince ayrıca bakılmalı.

### Düzeltmelerin durumu (25 Aralık, 09:46'daki betik)

`scripts/hardware/v14_schematic.py`'nin 09:46 hâlinde üç düzeltme de yazılmış; projedeki üretilmiş kılıf dosyaları ve aday kart hâlâ eski (02:37, 02:43). Betiğin kılıf bölümü yalnız `kilif2/yeni/` klasörüne üretilip KiCad'le açıldı:

- 23 kılıftan yalnız dördü değişiyor (U3, U7, J4, U9). Dördü de açılıyor, bütün pedler eskisiyle aynı.
- U7 noktası (-1,70; -1,40): ped maskesine 0,25 mm. U3 noktası (-1,30; -1,55): 0,153 mm. J4 noktası (-6,5; -0,1): 0,375 mm. Üçü de 1. ucun yanında; yer uygun.
- U9 yasak bölgesi üst bakırda, x ±0,80; y ±0,55; iz, geçiş ve dökme yasak.
- Eksik kalan: bölge gövdenin köşelerini kapsamıyor. Aday karttaki GND (-1,25; -1,25) ve 3V3 (1,25; 1,25) geçişleri yeniden oluşabilir.

## Karşılaştırma tablosu

"Kenar farkı": ped kenarının üreticinin önerdiği kenardan en büyük sapması. Betik: `kilif_calisma/karsilastir.py`; içindeki üretici değerleri çizimlerden gözle yeniden okundu.

| Kılıf (parça) | Üretici belgesi | Kenar farkı | Numara ve yön |
|---|---|---|---|
| ESP32-S3-WROOM-1 (U1) | Espressif v1.8, Şekil 11-1 s.45, Şekil 3-1 s.10 | 0,00; ısı pedi her yanda +0,10 | doğru, 41 bacak tek tek |
| VQFN-16 (U2 BQ24075) | TI SLUS810N Şekil 7-3 s.8; RGT0016C 4222419/E s.52-54 | dışa +0,175, içe +0,05 | doğru |
| TPS63802_DLA0010A (U3) | TI SLVSEU9D Şekil 7-1 s.4; 4223750/D s.35-37 | 0,00 | doğru |
| Texas_USON-6 (U4 TPS3422) | TI SBVS211B s.3; DRY0006A 4222894/A s.26-28 | 0,00 (maske açıklığı) | doğru |
| aynı, yedek TPS3421 | aynı belge s.3 | aynı kılıf | tek fark 6. uç: TST yerine PB2 |
| SOT-23-5 (U5, U6 ME6211) | MicrOne ME6211 Ver07 s.2, s.9 | üretici ped çizimi vermiyor; bacaklar pedin içinde | doğru |
| aynı, yedek RT9013-28GB / -15GB | TECH PUBLIC RT9013 s.2, s.5 | aynı gövde ailesi (E1 2,65-2,95; L 0,30-0,60) | doğru: 1 VIN, 2 GND, 3 CE, 4 NC, 5 VOUT |
| MAX98357_T1633_4 (U7) | Maxim 90-0031 Rev C; veri sayfası s.15, s.35-37 | 0,00 | doğru |
| VSSOP-10 (U8 DRV2605L) | TI SLOS854D s.5; DGS0010A 4221984/A s.70-71 | 0,00 | doğru |
| LGA-14 (U9 LSM6DS3TR-C) | ST DocID030071 Rev 3 Şekil 1 s.18, Şekil 17 s.111; TN0018 Rev 8 s.12 | +0,075 (gövde pedine göre) | doğru; çizim alttan bakış, çevrilerek bakıldı |
| MSM261DHP006 (MK1, kendi çizimimiz) | MEMSensing DS-042 V1.1 s.9 | 0,00 (gövde pedine göre) | doğru; çizim alttan bakış, çevrilerek bakıldı |
| aynı, yedek MP34DT05-A | ST DS12239 Rev 5, Şekil 1 s.2, Şekil 11-12 s.14-15 (kart pedi, üstten) | 0,05 (sinyal pedinin iç kenarı) | aynı bacak dizilişi; dört GND çubuğu aynı |
| FPC_24_P0.5_H1.0_alt (J4, kendi çizimimiz) | JUSHUO AFC05-S**FIA-00 Rev A; XFCN F0502-B Rev A1 | 0,00 (ikisine de) | doğru; bilerek ters numara, aşağıda |
| TS-1088R (SW1, SW2, kendi çizimimiz) | XUNPU TS-1088R-XXX Rev A | 0,00 | 2 uçlu, yönü yok |
| aynı, yedek SKRKAEE020 | ALPS SKRKAEE020 çizimi, 10.04.2015 | +0,25 (yalnız dışa) | oturur |
| SOT-363 (Q2 CJ3439KDW) | JCET s.1, s.5 | 0,095 | doğru: 1 S N, 2 G N, 3 D P, 4 S P, 5 G P, 6 D N |
| aynı, yedek LBSS8402DW1T1G | LRC Rev.D s.1, s.8 | 0,05 | aynı bacak dizilişi |
| SOT-23 (Q1 AO3401A) | AOS Rev 3.1 s.1; PO-00001 Rev M | ped içe 0,60 uzun, dışa +0,075; en 0,60 (öneri 0,80) | doğru: 1 G, 2 S, 3 D |
| D_SOD-882 (D1 ESD56281N05) | Will r1.3 s.1, s.5 | -0,15 (uçta kısa) | doğru: 1 = katot = +5 V |
| Murata_DFE201612E (L1) | Murata J(E)TE243A-0006D-01 s.1, s.5, s.7 | 0,00 | yönsüz |
| L_0603 (FB1 BLM18PG121SN1D) | Murata JENF243A_0003AN-01 s.10 | +0,225 (yalnız dışa) | yönsüz |
| R_0402 (dirençler, TH1) | Uniroyal V.3 s.5; TH1 için Murata R44E s.13 | +0,08 uçta, +0,07 yanda | yönsüz |
| R_0603 (R16) | Uniroyal V.3 s.5 (kendi satırı 0,1 mm tutarsız) | ≈ +0,15 uçta | yönsüz |
| C_0402, C_0603 | Samsung'un ped önerisi okunamadı; benzer ürün CCTC DRAAW108K s.33 | önerilen en büyük ölçüye göre uçta +0,04 / +0,03, yanda +0,04 / +0,08 | yönsüz |
| Tel_1x2, Tel_1x3, Deneme_1x8 | kendi pedlerimiz, parça yok | - | numaralar şemayla aynı |

### 0,1 mm'yi aşan farklar neden zararsız

- VQFN-16: pedin iç ucu 1,05, dış ucu 1,875 (TI: 1,10-1,70). Ped içe 0,05, dışa 0,175 uzun; bacağın değdiği yer hep pedin içinde. Isı pedine açıklık 1,05 - 0,84 = 0,21 mm.
- SOT-23: ayağın değdiği yer 0,70-1,50 (AOS E 2,60-3,00, L 0,30-0,60); ped 0,20-1,675, yani ayak hep pedin içinde. En 0,60, bacak en çok 0,50.
- SOD-882: metal uç 0,20-0,475; ped 0,15-0,55. Uç tamamen pedin üstünde.
- L_0603: iç açıklık Murata'yla aynı (0,70 mm); ped yalnız dışa ve yana büyük.
- SKRKAEE020: iç açıklık aynı (3,40 mm); ped dışa 0,25 mm uzun.

## Kendi çizdiklerimiz: gövde ve avlu

| Kılıf | Gövde (bizde / üretici) | Avlu | Sonuç |
|---|---|---|---|
| FPC_24 | 13,77 x 3,35, pedin 0,11 altından başlıyor / aynı (A = 13,77; 3,35; 0,11) | gövdeden 0,265, pedden 0,275 | doğru |
| MSM261DHP006 | 3,00 x 4,00; ses deliği (0; -0,78) / 3,00 x 4,00; delik üst kenardan 1,22 (2,00 - 1,22 = 0,78) | gövdeden 0,25 | doğru; nokta (1,65; 1,95) üreticinin 1. uç köşesinde |
| TS-1088R | 4,15 x 3,25 (en büyük hâl) / 3,90 x 3,00 ±0,25 | pedden 0,25, gövdeden 0,275 | doğru |

## J4'ün yönü (en tehlikeli yer)

1. DCX FD5640 çizimi "TOP VIEW": mercek bakana dönük, baş yukarıda, 1. uç **solda**. Temaslar arka yüzde (24 solda, 1 sağda). OV3660 modülü (s.3), MJY5OAF (s.5) ve OV5640-8225N aynı düzende.
2. Bizim kılıfta kablo ağzı +y'de, yani baş aşağıda. Resim 180° döner: 1. uç **sağa** (+x) gelir. Ped 1 = (+5,75; 0). Tutuyor.
3. İki konnektörün kesitinde temas yayı altta, kapak üstte: alttan temas. Kablonun arka yüzdeki temasları karta bakar. Tutuyor.
4. Konnektör üreticisinin kendi 1. ucu, ağız aşağıdayken **solda** (AFC05 üst görünüşü). Yani ped n = üreticinin 25 - n. ucu. Bu bilerek böyle.
5. Aday kartta J4 45° dönük. Sinyal sırasının ortası (136,75; 121,35), tutucuların ortası (138,74; 123,34): ağız sağ alta, kameranın köşesine (155,4; 140) bakıyor. Tutuyor.
6. Uç adları DCX ve OV3660 çizelgeleriyle 1-22 arası aynı. 23 ve 24 modüle göre değişiyor (DCX: 23 AFVDD, 24 AF-GND; MJY: tersi; OV3660: boş); şema bunu R31-R34'e bırakıyor.

Koşul: mercek karttan uzağa bakmalı ve kablo katlanıp ters çevrilmemeli. Gerçek modülle bakılmadı.

## Bulgular

### K1. U7 ve U3'te 1. uç işareti yok

- `MAX98357_T1633_4.kicad_mod`: ipek baskıda (F.SilkS) çizim yok; nokta yalnız F.Fab'da, o katman karta basılmaz. `TPS63802_DLA0010A.kicad_mod`: hiçbir katmanda işaret yok. Aday kartta da ikisinin ipek baskı çizimi 0, kart düzeyinde eklenmiş yazı da yok.
- Öbür yönlü parçalarda işaret var: U1, U2, U4, U5, U6, U8, U9, Q1, Q2 üçgen; D1 çubuk; MK1, J4 nokta.
- JLCPCB "PCB Assembly FAQ (Part 2)", madde 2 ve 10 (9 Eylül 2026): parçanın yönünü ipek baskıya göre düzeltiyor; işaret yoksa yönü bilemiyor, e-postayla soruyor ve üretim bekliyor.
- MAX98357'nin pedleri 90° dönünce kendisiyle aynı: ped biçiminden yön anlaşılmaz. Yanlış yönlerin üçünde de 7. pede (VSYS) yonganın bir GND ucu gelir (90°: 3, 180°: 15, 270°: 11), öbür GND uçlarından biri de toprak pedine oturur: **pil hattı toprağa kısa devre olur.** (Veri sayfası s.15: 3, 11, 15 = GND, 7 ve 8 = VDD. Üçünün içeride bağlı olduğu, öbür kılıfta tek GND topu olmasından çıkarıldı.)
- TPS63802'nin sağ pedleri uzun (0,9 ve 1,3), sol pedleri kısa (0,6); yön dikkatli bakınca anlaşılır, tehlike daha az. Ters takılırsa 3,3 V gelmez.
- Öneri: iki kılıfa ipek baskı noktası. Örnek yer: U7 (-1,70; -1,40), U3 (-1,25; -1,50); yarıçap 0,10, çizgi 0,15 (dış çap 0,35). Hesap: ikisi de gövdenin dışında, avlunun içinde, maske açıklığından ≥0,15 mm uzakta.

### K2. U9'un altı boş bırakılmamış

- ST TN0018 Rev 8, §3.2 (s.9): algılayıcının altında üst bakırda hiçbir şey olmamalı ve bu, yasak bölge olarak tanımlanmalı. §3.9 (s.14): altında üst yüzde iz ve geçiş yasak. s.15: bir müşteride bu yüzden sıfır noktası kaymış ("küçük kayma").
- Resmî KiCad kılıfında bu bölge yok; bizde de eklenmemiş.
- Aday kartta U9'un ped halkasının içinde 3 geçiş var: 3V3 (-0,55; 0,30), I2C_SDA (-0,45; -0,30), I2C_SCL (0,15; -0,30). Üst yüzde 3V3, SDA ve SCL izleri (toplam ≈1,4 mm). İki geçiş de gövdenin köşesinde: GND (-1,25; -1,25), 3V3 (1,25; 1,25).
- Etkisi: ivme ve dönüş ölçümünün sıfırı kayabilir. Yonga çalışır.
- Öneri: LGA-14 kopyasına üst bakırda yasak bölge: x ±0,80; y ±0,55; iz, geçiş, dökme yok. `v14_board.py` satır 482 kılıfların yasak bölgelerini zaten okuyor (bobinde böyle çalışıyor: L1'in altında 0 iz, 0 geçiş). İzler pedlerin dış ucundan çıkar.
- Köşedeki iki geçiş için dikkat: o satır bölgenin türüne bakmıyor, her bölgeyi iz için de kapatıyor. Gövdenin tamamına "yalnız geçiş yasak" bölgesi konursa pedlerden iz çıkamaz; önce kod bölgenin türüne bakmalı.

### K3. J4'ün noktası konnektörün ters ucunda

- Kılıfta nokta (6,5; -0,1), yani kameranın 1. ucunun yanında. AFC05 çiziminde, ağız aşağıdayken konnektörün "Pin 1"i solda, (-5,75; 0) tarafında.
- JLCPCB aynı sayfada (madde 10): ipek baskı ile yerleşim dosyası çelişirse ipek baskıya uyuyor. Noktayı konnektörün 1. ucu sanıp parçayı 180° çevirebilir ya da sorar. Pedler buna uymaz (24 bacak pedsiz tarafa gelir), o yüzden fark edilir; sonuç büyük olasılıkla gecikme.
- Öneri: noktayı (-6,5; -0,1)'e al. Kameranın 1. ucu için ayrı bir kart yazısı yeter. Ped numaraları **değişmesin**. JLCPCB'nin yerleşim önizlemesinde ağzın kamera köşesine baktığı gözle görülmeli.

## Bakıldı, bulgu sayılmadı

- **Isı pedindeki geçişler.** Aday kartta U1'de 9, U2'de 4, U7'de 3 geçiş, 0,30 mm delik. TI (RGT0016C, not 5) macunun altındaki geçişlerin doldurulmasını, tıkanmasını ya da örtülmesini öneriyor. Kendi hesabım, U2: 4 delik x π x 0,15² x 0,8 = 0,23 mm³; macundan kalan lehim 1,75 mm² x 0,12 x %50 = 0,11 mm³. Delikler alttan maskeyle örtülmezse lehimi çekebilir. Aday kartta örtme açık ("tenting front back"); üretim dosyasında böyle kalmalı. U2'nin toprağı 8. uçtan da geçiyor, U7'nin ısı pedi içeride bağlı değil (veri sayfası s.15), bu yüzden kart çalışmaz hâle gelmez.
- **Tel pedlerinde + ve - yazısı yok** (J2, J5). README "kart yazıları"nı zaten kalan iş sayıyor. J1 iki yönde de aynı (GND, +5 V, GND). J2 ters lehimlenirse Q1 pili ayırır. J5 ters takılırsa yalnız ışık yanmaz.
- **MJY kamerasının temas boyu 2,5 mm**, konnektör ≥3,0 mm istiyor. Kamera notlarında var. Temas noktası kablo ucundan 1,24-1,30 mm içeride (AFC05, F0502 kesitleri), yani 2,5 mm'lik temasın üstünde kalıyor.
- **Mikrofonun toprak pedi halka değil, dört çubuk.** `bom/entegre.json` yedek için "halka çizilmeli" diyor; gerekmiyor. ST kendi önerisinde (DS12239 s.15) aynı dört çubuğu çiziyor.
- **LGA-14'te ped arası 0,15 mm**: ST'nin kendi kuralının (gövde pedi + 0,1) verdiği değer.

## Kopya denetimi

- Resmî KiCad 9 kitaplığından alınan 13 kılıf bayt bayt aynı. TPS63802 ve MAX98357 depodaki kaynaklarından yalnız adıyla farklı. Murata aynı.
- ESP32 kılıfında resmî dosyadan tek fark, bilerek çıkarılan 12 ısı deliği. Anten yasak bölgesi, 9 macun penceresi ve ısı pedi duruyor.
- Aday karttaki 82 üst yüz parçasının pedleri kitaplıkla aynı. 6 alt yüz parçası KiCad'in kendi çevirmesiyle çevrilmiş (J1, J2, J5, J6, J7, C13).
- Parça numarasının boy kodu kılıfla aynı: CL05, NCU15, 0402WGF = 0402; CL10, BLM18, 0603WAF = 0603.
- BMI270 iddiası doğru: BST-BMI270-DS000-05 s.144 ve s.157, aynı ped yeri ve numara.

## Okunamayanlar

- BQ24074'ün (yedek) RGT0016B ölçülü çizimi: veri sayfasında (s.6-7) adı geçiyor, çizimi yok; diskteki `rgt0016b.pdf` ölçüsüz genel görünüş. Bacak dizilişi aynı (Şekil 7-2, s.7).
- JLCPCB/EasyEDA kitaplığındaki C561390 kılıfı: site otomatik okumayı 403 ile reddetti, zorlanmadı. K3'teki "1. uç" bilgisi üretici çiziminden.
- MEMSensing ve MicrOne kart üstü ped önerisi yayımlamıyor. Mikrofon için aynı ölçülerdeki ST MP34DT05-A'nın önerisine bakıldı (tutuyor); ME6211 bacak ölçüsüyle karşılaştırıldı.
- Samsung kondansatörlerinin kendi ped önerisi.
- Gerçek kamera modülü ve kablosu.
