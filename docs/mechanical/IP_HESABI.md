# Saatin IP dayanıklılığı hesabı (IEC 60529)

15 Aralık 2026. Kullanıcı: "IP dayanıklılığını hesapla." Aynı gün ikinci geçiş: aşağıdaki [düzeltmeler](#düzeltmeler) v84 CAD'ine uygulandı ve hesap yeniden koşturuldu. İlk çizimin sonucu (IP40) [eski çizim](#eski-çizim-ip40) bölümünde duruyor.

Betik: [ip_estimate.py](../../scripts/mechanical/ip_estimate.py) → [v84 ip-estimate.json](../../mechanical/v84-hissedilmez/ip-estimate.json), [v85 ip-estimate.json](../../mechanical/v85-poc-ses/ip-estimate.json). Test: [ip_estimate_test.py](../../tests/placement/ip_estimate_test.py). `scripts/check.sh`, kayıtlı sonucu ölçülerden yeniden hesaplar (`--check`).

> **Bir IP sınıfı yalnız deneyle kazanılır.** Bu belge deneyden önce yapılabilecek hesabı verir. Hiçbir numune suya ya da toz odasına girmedi. "IP67'dir" demek için hâlâ son montaj üzerinde IEC 60529 deney raporu gerekir.

## Sonuç

| Kasa | Birinci hane (katı cisim) | İkinci hane (su) | Kod |
|---|---|---|---|
| **v84 bileklik, çizildiği hâliyle** (contalar çizildikten sonra) | 6: çizimde açık yol yok (toz deneyi gerekir) | 7: her yol çizili kapatıcısıyla kapalı; belgeli parçaların üst sınırı 1 m, 30 dk | **IP67** (üst sınır; bir bant kural dışı) |
| v84 ilk çizim (15 Aralık sabahı) | 4: 1,0 mm tel hiçbir yoldan içeri girmiyor | 0: altı yolda kapatıcı ya çizilmemiş ya da yerine oturmuyordu | IP40 |
| v84, gerekli contalarla (belgeli parçaların üst sınırı) | 6 (toz deneyi gerekir) | 7: 1 m, 30 dk | IP67 (üst sınır) |
| v85 PoC, kapalı kapak | 2: USB deliği 7,6 mm | 0 | IP20 |
| v85 PoC, geliştirme kapağı | 1: kapak penceresi 12,5 mm küreyi geçirir | 0 | IP10 |

- **Jet ve derin su belgesiz.** Gerekli contalar eklense bile IPX5/IPX6 (jet) ve 2 m IPX8, kullanılacak parçaların hiçbirinin belgesinde yok. İçten takılan Gore VE8 basınç zarı yalnız IP64 ve IP67 için işaretli. IEC 60529'a göre 7 ve 8, 5 ve 6'yı kapsamaz.
- **Çizimde açık su yolu kalmadı.** Dokuz açıklığın her biri, öteki açıklıklar tıkalıyken yalnız kendi çizili kapatıcısıyla iç boşluğu kapatıyor; bütün kapatıcılar birlikte iç boşluğu 10.064 mm³'lük kapalı bir hacim yapıyor. Hiçbir numune suya ya da toz odasına girmedi: IP67 hâlâ **tasarım hedefi ve hesap üst sınırıdır**, deney sonucu değildir.
- **Kural dışı tek bant:** LED difüzörünün üst bandı 0,6 mm (kural ≥ 0,8 mm). Dış köşede tavanın iç eğrisine çarpıyor; daha geniş bant tavanı 0,74 mm'nin altına inceltir. Yol kapalı ve durgun suda pay geniş (1 m'de 11,7), ama kural karşılanmadan IP67 deneyine girilmemeli. Çözüm yolları [düzeltmeler](#düzeltmeler) 5. maddede.
- Mekanik belgelerde ([KASA_KORDON.md](KASA_KORDON.md), v83/v84 README) IP67 "tasarım hedefi" diye geçiyor. TÜBİTAK belgelerinde IP iddiası yok.

## Yöntem

1. **Açıklık envanteri ve kapalılık sınaması.** `base_part` ve `top_part`'tan çıkarılan her şekil listelendi: hoparlör yarıkları, mikrofon portları, basınç deliği, kamera ve LED açıklıkları, tuş boşlukları, PPG adası, şarj pedleri ve ek yeri. Bu dokuz açıklık iç boşluğun dışında kalan kısımlarından tıkanınca iç boşluk **10.444 mm³'lük kapalı bir hacim** oluyor (ilk çizimde 10.523; fark tavan altındaki yataklar). Yani listede olmayan bir su yolu yok. Sonra her açıklık tek tek açık bırakıldı; dokuzu da iç boşluğu dışarıya bağlıyor.
2. **Çizimdeki kapatıcılarla kapalılık.** Her açıklık için: öteki sekizi tıkalıyken tıkaç yerine çizimdeki kapatıcısı konur (conta, zar, bant, pencere, körük, gömülü ped, PSA) ve iç boşluğun kapalı kalıp kalmadığına bakılır. Sonra tıkaçlar hiç kullanılmadan bütün kapatıcılar birlikte konur. Kapatıcılar takılı (sıkışmış) hâlleriyle çizilidir ve komşularına değer. Değme yüzleri tam üst üste gelmezse ağ birleşiminde ince bir yarık kalır ve sınama "açık" der; yani sınama gevşek değil, katıdır. Tek istisna: pencere ve difüzörün yapışma yüzü 40° eğik kamera çerçevesinde olduğu için burun iç düzlemiyle bit düzeyinde eş düzlemli değil; sınamada bu ikisi optik eksen boyunca 1 µm dışa kaydırılır. Temasın gerçekten sıfır olduğunu 3. adımdaki ışın ölçümü gösterir.
3. **Ölçüm.** Conta yüzeylerinin gerçekten değip değmediği OpenSCAD'in ürettiği taban ve kapak ağlarında ışın izlemeyle ölçüldü: hoparlör bandı ile oturma çerçevesi (592 nokta), akustik zar ile yatak, Gore zarı ile yatak (düzlük), pencere ve difüzörün yapışma bandı ile burun iç düzlemi (152 ve 197 nokta). Hepsinde boşluk 0,000 mm. Basınç deliğinin kesitine dışarıdan 450 ışın atıldı; hepsi yatağın altına, iç boşluğa iniyor. Pencere ve difüzör cepleri için tavanda kalan PC, cep kenarından dış yüze düşey ölçüldü.
4. **Birinci hane.** IEC 60529 sondaları kullanıldı: 50 mm küre (1), 12,5 mm küre (2), 2,5 mm çubuk (3), 1,0 mm tel (4). Bir açıklık sondayı geçirir, eğer iç teğet çapı sondadan büyükse ve iç boşluğa açıksa. 5 ve 6 toz odası ister; hesapla verilmez.
5. **İkinci hane.** Her kapatıcı parçanın belgeli dayanımı (deneme koşulu, patlama değeri değil), aşağıdaki su yükleriyle karşılaştırıldı. Pay 1'in altındaysa bu "kesin sızar" demek değildir; "o yük için belge yok" demektir.

## Su yükleri

| Yük | İçe basınç | Eşdeğer derinlik | Not |
|---|---|---|---|
| IPX7 deneyi: en alt nokta 1 m, 30 dk | 9,79 kPa | 1,00 m | Deneyde su cihazla aynı sıcaklıkta (±5 K) |
| Bilekten (33 °C) 15 °C suya, 1 m | 15,75 kPa | 1,61 m | İçteki hava soğur: +5,96 kPa vakum. Su altında zar hava geçirmez, basınç dengelenmez. |
| Havuzda yüzme: 0,5 m + kol 2,5 m/s + 33→26 °C | 10,33 kPa | 1,06 m | Kol hızı ve sıcaklık varsayım; yük her kulaçta tekrar eder |
| 2 m, 1 sa (Gore'un IP68 koşulu) | 19,58 kPa | 2,00 m | |
| IPX5 lüle çıkışı (12,5 L/dk, Ø6,3 mm) | 22,3 kPa | 2,28 m | Kısa ve yerel; denemede lüle 2,5–3 m uzakta |
| IPX6 lüle çıkışı (100 L/dk, Ø12,5 mm) | 92,1 kPa | 9,40 m | Aynı uyarı |
| Uçak kabini 2438 m, basınç deliği çalışmıyorsa | 26,06 kPa **dışa** | | Deniz seviyesinde kapanmış hava |
| Sıcak duş 20 → 40 °C, delik çalışmıyorsa | 6,91 kPa **dışa** | | |

## v84 açıklıkları ve bulgular

Contalar çizildikten sonraki durum (15 Aralık 2026, ikinci geçiş). Her satırdaki kapatıcı CAD'de çizili; "kapanıyor" sütunu, öteki açıklıklar tıkalıyken yalnız o kapatıcıyla iç boşluğun kapalı kaldığını söyler.

| Açıklık | Ölçü | Çizimdeki kapatıcı | Kapanıyor | Ölçüm ve not |
|---|---|---|---|---|
| Hoparlör ızgarası (üst) | 6 × 3,44 × 0,75 mm (eski 3,9) | PUI AS01208MS-SC12-WP-R ön yüzü, 0,15 mm çift taraflı bantla tavanın altındaki düz oturma çerçevesine | evet | Bant ile çerçeve arası 0,000 mm (592 nokta); eski boşluk 0,75–2,01 mm. Bant her kenarda ≥ 0,80 mm (eski 0,60). Çerçeve READ tuşunun eteğinden uzak durmak için 7,64 mm'de biter; ön yüzün dış 0,46 mm'si bantsız. |
| Mikrofon portları (üst) | 2 × Ø0,9 mm | ePTFE akustik zar (Ø2,5 × 0,12 mm) tavanın altındaki düz yatakta; silikon bot zara değer | evet | Zar ile yatak arası 0,000 mm, bant 0,80 mm. Bot takılı hâliyle çizildi, serbest boyu 0,3 mm uzun. Eskiden bot tavana 0,11–0,51 mm kısaydı ve zar yoktu. MK2'nin tavan portu READ tuşunun eteğine yer bırakmak için 0,775 mm içeride; bottaki eğik kanal iki portu birleştirir. |
| Basınç deliği (üst) | Ø1,2 mm, U1'in üstünde (x −4,25, y 5,6) | GORE VE80205 (Ø5,0, 0,31 mm, içten) tavanın altındaki Ø6,5 mm düz yatakta | evet | Kesitin %100'ü iç boşluğa açık (450 ışın); yatak düzlüğü 0,000 mm. Eskiden delik proksimal duvarda ek yerinin üstündeydi ve taban dudağı kesitin %99,7'sini kapatıyordu; duvarlarda Ø5 düz yer olmadığı için tavana taşındı (v57'de de ventler tavanın iç yüzündeydi). |
| Kamera penceresi (burun) | 4 × 4 mm; pencere 5,6 × 5,6 mm, R0,8 (eski 5 × 4,6) | İçten PSA ile PC pencere | evet | Bant her kenarda 0,80 mm (eski 0,30); burun iç düzlemine temas 0,000 mm (152 nokta). Üst kenar için tavanda cep açıldı; cebin üstünde en az 0,74 mm PC kalıyor (düşey; kapak oluğunun altındaki burun duvarı 0,8 mm). |
| LED difüzörü (burun) | 2,6 × 2,8 mm; difüzör 4,2 × 4,2 mm, R0,8 (eski 3,1 × 3,2) | İçten PSA | evet | Bant yanlarda ve altta 0,80, **üstte 0,60 mm (kural dışı; eski 0,20)**. Üst kenar dış köşede tavanın iç eğrisine çarpıyor; cebin üstünde 0,78 mm PC kalıyor, daha geniş bant tavanı pencereninkinden çok inceltir. Temas 0,000 mm (197 nokta). |
| Tuşlar (üst) | Başlık çevresinde 0,25 mm (açıklık 90,4 mm²) | LSR (30A) etek, 0,3 mm: başlığa kalıplı, tavanın iç yüzüne 0,8 mm bantla yapışık | evet | Eski PC tutma flanşının yerine başlığı da tutar. Su basıncı başlığa biner (aşağıdaki tablo). |
| PPG adası (alt) | Ø11,2 mm'de Ø10 yüzer ada (0,6 mm halka) | LSR (30A) dönel körük, 0,2 mm: PC diske 0,9 mm, tabana 0,8 mm bantla yapışık; yay biçimli kıvrım | evet | Dinlenme hâlinde çizildi. Su altında ada 16 cm derinlikte yayı (0,15 N) yener ve tam içeri basılır; tam basılıyken karta 0,25 mm kalır. |
| Şarj pedleri (alt) | 3 × Ø2,4 mm ped + Ø1,2 mm gövde | Tabana gömülü kalıplanmış altın kaplı ek parça (v57: deliksiz düz ped) | evet | Tabanda açık delik yok; karttaki Ø1,0 yay temas pedin iç ucuna basar. Eski Ø2,2 delikte Ø2,1 yuva vardı (0,05 mm halka, dolgu yok). |
| Ek yeri | 0,2 mm | PSA conta (duvar halkası, dudak oluğu dışında) | evet | Bant en dar yerde 0,99 mm. Dıştan su basıncı kapağı tabana bastırır (iyi yön). Basınç deliği artık çalıştığı için uçakta ve sıcak duşta içteki hava kapağı itmez. Delik tıkanırsa: uçak kabininde (2438 m) 46 N çekme, 167 mm'lik duvar halkasında 280 kPa, pay 0,30 (takviyeler de yapıştırılırsa 0,59); sıcak duşta 12 N, pay 1,15. |

### Eski çizim (IP40)

15 Aralık sabahı ölçülen ilk v84 çiziminde altı yol açıktı: hoparlör ön yüzü tavana 0,75–2,01 mm uzaktı, mikrofon botu tavana 0,11–0,51 mm kısaydı ve akustik zar çizilmemişti, basınç deliği fiilen kördü (kesitin %99,7'si taban dudağı ve delinmemiş taban arkasında, zar yatağında 0,50 mm basamak), tuş zarı, PPG körüğü ve pin dolgusu çizilmemişti, ek yeri PSA'sı çizimde yoktu. Pencere ve difüzör bantları 0,30 ve 0,20 mm idi. Hiçbir IEC sondası içeri girmediği için birinci hane 4, ikinci hane 0: IP40.

### Tuşlar su altında kendiliğinden basılır

LSR etek yarığı kapattığı için su basıncı tuşun bütün açıklığına biner: 90,4 mm² × basınç.

| Kubbe kuvveti | Kendiliğinden basıldığı derinlik | 1 m deneyi | Bilekten soğuk suya, 1 m | 2 m |
|---|---|---|---|---|
| 1,0 N (EVPBB1AAE000 adayı) | 1,13 m | basılmaz | **basılır** | **basılır** |
| 1,6 N | 1,81 m | basılmaz | basılmaz | **basılır** |
| 2,5 N (v53) | 2,83 m | basılmaz | basılmaz | basılmaz |

Yazılım tarafında bu, su altında READ ya da STOP'un kendiliğinden tetiklenmesi demektir. Bu yüzden kubbe en az 2,5 N seçilmeli ya da su altındayken tuş olayları yok sayılmalı.

### Basınç payları

Pay, belgeli dayanımın ya da tasarım geriliminin yüke oranıdır. Yapıştırmalarda tasarım gerilimi olarak 85 kPa varsayıldı (doğrulanmadı; aşağıya bakın).

| Parça (belge) | IPX7, 1 m | Bilekten soğuk suya, 1 m | Yüzme (60 dk) | 2 m | IPX5 jet | IPX6 jet |
|---|---|---|---|---|---|---|
| Hoparlör (IPX8: "1 m'den derin, 30 dk") | 1,00 | **0,62** | 0,95, süre belgesiz | 0,50 | belgesiz | belgesiz |
| Mikrofon zarı (IP67 sınıfı, varsayım) | 1,00 | **0,62** | 0,95, süre belgesiz | 0,50 | belgesiz | belgesiz |
| Basınç zarı Gore VE8 içten (IP64, IP67) | 1,00 | **0,62** | 0,95, süre belgesiz | 0,50 | belgesiz | belgesiz |
| Kamera penceresi bandı (85 kPa varsayımı; 5,6 × 5,6 R0,8) | 8,04 | 5,00 | 7,62 | 4,02 | 3,53 | **0,85** |
| LED difüzörü bandı (85 kPa varsayımı; 4,2 × 4,2 R0,8) | 11,70 | 7,27 | 11,09 | 5,85 | 5,14 | 1,24 |

İlk çizimde bant payları pencerede 3,80 / IPX6 0,40, difüzörde 3,15 / IPX6 0,33 idi: bantlar genişleyince açıklık/bant alanı oranı 2,29'dan 1,08'e ve 2,76'dan 0,74'e indi.

- **IPX7 sınırda karşılanıyor.** Üç zarlı parça IPX7'yi tam belge sınırında karşılıyor (pay 1,00); daha yüksek bir belge yok.
- **Soğuk su belge sınırını aşıyor.** Bilekten soğuk suya girişte içteki havanın soğuması yükü %61 artırır (1,61 m eşdeğeri); bu yük her zarlı parçanın belgesinin dışında. IEC deneyi su ile cihazı aynı sıcaklıkta tuttuğu için bu yükü sınamaz.
- **Bantlar durgun suda güçlü.** Geniş bantlarla durgun suda pay 4–12. IPX6 lüle çıkışında pencere bandının payı hâlâ 0,85 (difüzör 1,24); jet belgesiz olduğu için bu sonucu değiştirmez.

## Düzeltmeler

Öncelik sırasıyla. İlk altısı 15 Aralık 2026'da [hissedilmez84.scad](../../mechanical/v84-hissedilmez/hissedilmez84.scad)'a uygulandı (ayrıntı: [v84 README](../../mechanical/v84-hissedilmez/README.md#sızdırmazlık-ip67-tasarım-hedefi)); ek yeri PSA'sı da çizildi. Yedi bedenin hepsinde parça ve çakışma denetimi geçiyor.

1. **Basınç deliğini taşı. Yapıldı.** Delik U1'in üstünde tavandan iniyor, kesitin tamamı iç boşluğa açık. GORE VE80205 tavanın altındaki Ø6,5 mm düz yatağa yapışıyor. Proksimal duvarda, ek yerinin altındaki tabanda ve yan duvarlarda Ø5 mm düz yer yok (taban tepsisinin iç yüksekliği ≈3,5 mm, kapağınki dudaktan sonra ≈3,1 mm); cilde bakan taban da deliği tıkardı.
2. **Hoparlörü oturt. Yapıldı.** Tavanın altında düz oturma çerçevesi + 0,15 mm ön yüz bandı. Izgara 3,9'dan 3,44 mm'ye daraldı, bant her kenarda ≥ 0,8 mm. Çerçeve READ tuşunun eteğiyle çakışmasın diye ön yüzün dış 0,46 mm'si bantsız kalıyor.
3. **Mikrofon botunu tavana bastır. Yapıldı.** Botu uzatmak yerine tavana düz yatak açıldı (bot 10° eğik tavana düz oturamazdı); ePTFE zar yatağa yapışık, bot takılı hâliyle zara değiyor, serbest boyu 0,3 mm uzun. MK2'nin tavan portu 0,775 mm içeri alındı.
4. **Tuşlara ve PPG adasına esnek bariyer. Yapıldı.** Tuşlarda LSR etek (başlığı da tutar), PPG adasında LSR dönel körük. **Açık:** kubbe kuvveti. 1 N kubbe bilekten soğuk suya girişte kendiliğinden basılır; ≥ 2,5 N seçilmeli ya da su altındayken tuş olayları yok sayılmalı.
5. **Pencere ve difüzör bandı. Pencere yapıldı, difüzör sığmadı.** Pencere 5,6 × 5,6 mm (R0,8), bant her kenarda 0,8 mm; üst kenar için tavanda cep açıldı, cebin üstünde 0,74 mm PC kalıyor. Difüzör 4,2 × 4,2 mm: yanlarda ve altta 0,8 mm, **üstte 0,6 mm**. Dış köşede tavan daha alçak; 0,8 mm üst bant tavanı ≈0,6 mm'ye inceltirdi. Seçenekler: (a) LED'i merkeze doğru kaydırmak; parlama önleyici geometri ve `wear_comfort_check.py`'deki optik model değişir, pencereyle arada ≥ 0,2 mm kalmalı; (b) difüzörü gövdeyle 2K kalıplamak (bant gerekmez); (c) difüzörü dıştan, basınçla oturan yöne almak (yuva derinliği ve parlama açısı değişir).
6. **Şarj pinleri. Yapıldı.** v57 kararındaki gibi deliksiz düz ped: 3 altın kaplı ek parça tabana gömülü kalıplanıyor, karttaki yay temas pedin iç ucuna basıyor. Beşiğin pinlerinin sıkışık çıkıntısı 0,15'ten 0,2 mm'ye çıktı, uçları pede değiyor.
7. **Jet ve duş.** IPX5/IPX6 isteniyorsa basınç zarı dıştan takılan VE7/VE9'a ya da labirent kapaklı bir yuvaya geçmeli. Aksi hâlde kullanım kılavuzu "duşta ve musluk altında takmayın" demeli. Delik artık üst yüzde olduğu için duş suyu doğrudan zara gelir.
8. **Deney sırası.** v57 planındaki gibi: önce boş gövdede 30 kPa basınç düşüşü sızıntı testi (basınç deliği kapatılarak), sonra IPX7, sonra IP6X. Düşme ve terli kullanım sonrasında tekrarlanmalı.

## PoC (v85)

PoC masa ve gösteri prototipidir; suya, yağmura ve tere karşı korunmaz. FDM PETG baskı tek başına su geçirmez sayılmaz.

| Açıklık | Yüz | Ölçü | İç teğet |
|---|---|---|---|
| USB | arka | 13,8 × 7,6 mm | 7,6 mm |
| Güç anahtarı yarığı | sağ | 3,2 × 6,5 mm | 3,2 mm |
| PPG penceresi | alt | 8 × 7,2 mm | 7,2 mm |
| Tambur yuvası | üst | tamburun arkasında 3,0 mm şerit | 3,0 mm |
| Mikrofon deliği | üst | Ø1,5 mm | 1,5 mm |
| Hoparlör delikleri | arka | 15 × Ø1,4 mm | 1,4 mm |
| Tuş boşlukları | üst | Ø7,2 başlık çevresinde 0,4 mm | 0,4 mm |
| Geliştirme kapağı penceresi | üst | 57,5 × 37,2 mm (alan 1743 mm²; iç teğet 37,2 mm) | |

- **Birinci hane:** 2,5 mm çubuk USB'den, anahtar yarığından, PPG penceresinden ve tambur şeridinden girer; 12,5 mm küre kapalı kapakta hiçbir yerden girmez. Sonuç IP2X. Geliştirme kapağının penceresi 12,5 mm küreyi geçirir ama 50 mm'yi geçirmez; sonuç IP1X.
- **İkinci hane:** Üstte tambur yuvası, tuş boşlukları ve mikrofon deliği açık. Dikey damla içeri girer; sonuç IPX0.

## Varsayımlar ve sınırlar

- **Parça dayanımları:**
  - Gore VE8: depodaki veri sayfası s. 2. İçten montajda IP64 ve IP67 işaretli; IP65, IP66 ve IP68 işaretsiz.
  - PUI AS01208MS-SC12-WP-R: üretici veri sayfası (15 Aralık 2026'da okundu).
  - Mikrofon akustik zarı: IP67 sınıfı varsayıldı; parça seçilmedi (çizimde Ø2,5 × 0,12 mm).
- **PSA tasarım gerilimi 85 kPa (12 psi):** 3M VHB tasarım kılavuzlarında geçen kısa süreli yük değeri. 15 Aralık'ta 3m.com 403 verdi; **değer doğrulanmadı.** Bant genişliği kuralı (≥ 0,8 mm) projenin [2026-11-28 incelemesinden](../incidents/2026-11-28-normal-kasa-incelemesi.md) alındı.
- **Temas açıları (varsayım):** PC için 82°, su itici kaplama için 150°.
- **Kapsam dışı:** Geometri M bedenidir. L ve XL'de ek yeri 0,42/1,22 mm yukarı kayar; bu bedenlerin IP hesabı ayrıca koşturulmadı (çakışma denetimi yedi bedende geçiyor). XL'de ek yeri burun iç düzlemini pencere yüksekliğinde kesiyor: pencerenin alt bandı taban ile kapak arasındaki ek yerinin üstüne biniyor (bu ilk çizimde de böyleydi).
- **Kapatıcılar takılı hâlleriyle çizildi:** bant, zar, etek, körük ve PSA kalınlıkları sıkışmış değerlerdir (hoparlör bandı 0,15, akustik zar 0,12, Gore 0,31, etek 0,3, körük 0,2, PSA 0,2 mm). Sıkıştırma payları, kalıp toleransları ve körüğün basılı hâli çizilmedi.
- **Pencere ve difüzör:** kapalılık sınamasında 1 µm kaydırılarak eğik çerçevedeki yuvarlama farkı kapatıldı; temasın sıfır olduğu ayrıca ışınla ölçüldü. Yorulma (yüzmede her kulaç), PSA yaşlanması, ter ve sabun, düşme sonrası sızdırmazlık hesapta yok.
- **Hesap neyi gösterir:** Hesap, bir parçanın belgesinin o yükü kapsayıp kapsamadığını gösterir. Belgesiz bir yükte parçanın sızacağını göstermez.

## Yeniden koşturma

```sh
# OpenSCAD: .tools/cad-debs/openscad_2021.01-8_amd64.deb ve kütüphaneleri (libspnav0, lib3mf1t64, libopencsg1,
# libqscintilla2-qt5-15, libqt5gamepad5, libqt5multimedia5) aynı klasöre dpkg-deb -x ile açılır
OPENSCAD=<klasör>/usr/bin/openscad .tools/placement-python/bin/python scripts/mechanical/ip_estimate.py --jobs 8   # ≈20 dk, 23 çizim
#   --work <klasör> ara STL'leri saklar; --reuse yalnız eksik olanları çizer (SCAD değişmediyse)
.tools/placement-python/bin/python scripts/mechanical/ip_estimate.py --check                                   # OpenSCAD'siz
.tools/placement-python/bin/python -W error -m unittest tests/placement/ip_estimate_test.py
```
