# Sola sol, sağa sağ titreşim: ikinci motor

27 Aralık 2026. Kullanıcı isteği: "Sola dönmesi için sola titremeli, sağa dönmesi için sağa." Titreşimlerin anlamı ve ritmi [yol tarifi sözleşmesindedir](../../docs/architecture/YOL_TARIFI.md); burada yalnız donanım var.

**Durum: çizim ve hesap.** Parça alınmadı, kapsül basılmadı, kasaya delik açılmadı, ayırt etme denemesi yapılmadı. Saatin ana çizimi ve bedeli değişmedi: ikinci motor **isteğe bağlı ektir.** [Final ürün kuralı](../../docs/architecture/FINAL_URUN.md) geçerli: 4 Ocak başvurusundan önce ekipten süre ya da para istemez, raporda yapılmış gibi anılamaz.

![Solda saat, kayış ve kapsül; sağda açık kapsül, deri yüzünden](yon-motoru.png)

## Öneri

**Kasadaki motor kalır ve "sol" olur; "sağ" için kayışa küçük, kapalı bir kapsülde ikinci motor takılır.** Kasanın içine ikinci motor sığmıyor; sığsaydı da iki motor aynı sert kutuyu sallardı. Kapsül denemede yetmezse iki kapsüle geçilir.

| Yön | Motor | Yeri | Bacak |
|---|---|---|---|
| **Sol**, aynı zamanda ana motor | kasadaki | Saatin serçe parmak yarısı (sol bilekte) | D8, GPIO7 |
| **Sağ** | kapsüldeki | Kayışta, bileğin başparmak yanı (sol bilekte) | D2, GPIO3 |

Saat sağ bileğe takılırsa kablolar **değişmez.** Kamera ucu yine parmaklara bakar, yani saatin sağ yanı yine sağdadır; yalnız o yanda artık serçe parmak vardır.

## Neden?

### Yayımlanmış kanıt

| Kaynak | Ne denendi | Bize söylediği |
|---|---|---|
| [Matscheko 2010](https://doi.org/10.1109/ISWC.2010.5665867) (özeti okundu) | 4 motor saatin altında ya da kayışta, 1.823 deneme | Kayıştaki dizilim %41,6 daha çok bilgi aktardı |
| [Chen 2008](https://doi.org/10.1007/978-3-540-69057-3_25) (alıntılardan) | 25 mm aralıklı 3 × 3 motor, 3 kişi | Bileğin bir yüzünde güvenle ayrılan yer ≈2 |
| [Dobbelstein 2016](https://www.uni-ulm.de/fileadmin/website_uni_ulm/iui.inst.100/institut/Papers/Prof_Rukzio/2016/UnconstrainedDobbelstein.pdf) | Esnek kayışta 4 motor, 16 kişi | Sol ve sağ kolay, üst ve alt zor ayrıldı. Aralık en az 38 mm alındı; sert bilezik bütünüyle sallandığı için esnek kumaş seçildi |
| [Hong 2017](https://makeabilitylab.cs.washington.edu/media/publications/Hong_EvaluatingWristBasedHapticFeedbackForNonVisualTargetFindingAndPathTracingOnA2DSurface_ASSETS2017.pdf) | Görme engelli kişiler, kayışta ayrı ayrı Ø10 mm motorlar | Motorlar ayrı küçük kutulardaydı, aralarında yalnız ince lastik vardı: titreşim geçmesin diye |
| [OmniVib 2015](https://hpi.de/oldsite/fileadmin/user_upload/fachgebiete/baudisch/publications/2015_CHI_OmniVib.pdf) | Telefon boyu cihazda 3 × 3 motor | Tek titreşimin yeri avuç dışında güvenle bulunamadı |

Hiçbiri bizim dizilimimizi (bir motor kasada, bir motor kayışta) denemedi. Bu yüzden karar [masa denemesine](#masa-denemesi) bağlıdır.

### Üç seçenek

| | (a) İkisi de kasada | (b) İki kapsül | **(c) Kasa + bir kapsül** |
|---|---|---|---|
| Solu sağdan ayırma | Zayıf | En iyi beklenen | Orta–iyi beklenen: biri "saat", öbürü "bileğin yanı" |
| İki motorun arası | en çok 26 mm, aynı sert kutuda | 70–100 mm | 45–60 mm, ayrı gövdelerde |
| Yer | **Yok:** ikinci Ø10 × 3 mm motor hiçbir yere girmiyor | Var | Var |
| Kasada yeni su yolu | 0 | 2 | 1 |
| Kapsül kablosu koparsa | — | O yanın titreşimi susar | Sağ susar, ana motor ve ritim kalır |
| Engeli | Yer | Serçe parmak duvarında Wi-Fi anteni var, kablo oradan çıkamaz. Boş bacak bir tane: ya ana motor kayışa taşınır ya da araya seçici çip girer | Sol, saatin sol kenarı değil **bütünü** olarak hissedilir |

**Sert kasa hesabı:** bugünkü motor ortadan 9,7 mm kaçık. Kasa serbest sayılırsa bir yöndeki itişte yakın kenar 1,45, uzak kenar 0,55 birim sallanır; öbür yönde iki kenar eşittir. Yani iki kenar da titrer. Bilek ve kayış hesapta yok.

**Yer tek başına bırakılmaz:** ritim de farklıdır (sol `. .`, sağ `. —`).

## Kapsül

Kayıt: [yon-motoru.json](yon-motoru.json). Çizim: [yon-motoru.scad](yon-motoru.scad), [gövde](stl/yon-kapsulu-govde.stl), [kapak](stl/yon-kapsulu-kapak.stl). Denetim:

```
.tools/placement-python/bin/python scripts/hardware/v13_side_motor.py
```

| Ne | Ölçü |
|---|---|
| Dış ölçü | 26 × 15 × 9,0 mm; deri ile kayış arasında 5,4 mm |
| İçinde | Ø10 × 3 mm motor (kuru oda) ve epoksiyle dolan tel odası |
| Kayış | Üstteki köprünün altından geçer: 22 mm, tek kat, en çok 2,0 mm |
| Malzeme | Saatin [reçinesiyle](README.md#hangi-reçine) aynı, 1,8 ml; masa denemesi için PETG, ≈2 g |

| Bilek çevresi | Kapsülün ortası, saatin ortasından | Kayış milinden | İki motorun arası | Açıkta kablo |
|---|---:|---:|---:|---:|
| 140 mm | 35 mm | 12 mm | 45 mm | 27 mm |
| 160 mm | 40 mm | 17 mm | 50 mm | 32 mm |
| 180 mm | 45 mm | 22 mm | 55 mm | 37 mm |
| 200 mm | 50 mm | 27 mm | 60 mm | 42 mm |

- **Yeri:** çevrenin dörtte biri, yani bileğin tam yanı. Kapsül kayışta kayar; kişiye göre bir kez ayarlanır ve işaretlenir.
- **Şarj istasyonu:** kapsül raydan 2,7 mm yukarıda kalıyor; istasyon değişmez.
- **Rahatlık bilinmiyor:** kayışın altında 5,4 mm'lik bir çıkıntıdır. Masa denemesinde ayrıca sorulur.

## Kasada ne değişir?

Ek yapılacaksa kasa **basılmadan önce** karar verilir; iki deliği olan kabuk şöyle çıkar (OpenSCAD ister):

```
openscad -o ust-kabuk-delikli.stl -D 'yon="shell"' hardware/v13-modullu/yon-motoru.scad
```

| Ne | Yer (iç eksen, mm) | En dar pay |
|---|---|---|
| İki tel deliği, Ø1,5 | Başparmak duvarı, x 27,0 ve 30,0, z 9,2 | Kayış miline, kulağa ve parçalara değmiyor |
| Küçük kart (transistör, diyot, iki direnç) | Üst kapağa yapışık, x 33,0–38,0, y 12,9–17,3 | Kamera yuvasına 0,97 mm; suda 0,77 gerekir |
| Kapsülün iki teli | Isı anahtarının üstünden, yan yana | 0,95 mm; suda 0,80 gerekir |
| D2 teli | Delikten köşeye, duvar tellerine katılır, tuş tellerinin üstünden karta | Karta 0,05 mm |

Ek parçalar ana dizmenin bir kopyasına kondu ve saatin yer, tel, bacak, montaj ve su denetimlerinden geçti. **Bir istisna var:** su hesabı işlemci kartını tek kutu sayar ve küçük karta 0,10 mm bırakır (0,84 gerekir). Orada kartın değil, kamera yuvasının gerçek yüksekliği (üreticinin 3B dosyası) sayıldı. O yükseklik gelen kartta ölçülür; tutmazsa küçük kart oraya konmaz.

**Sıra:** kapsülün kablosu kabuk boşken deliklerden geçer ve epoksilenir. Küçük kart, kamera ile işlemci kartından hemen önce yapıştırılır.

### Su yolu

Hedef yine **IPX7**'dir ve deneyi yapılmadı. Kapsül su alırsa suyun kablonun içinden saate yürümemesi gerekir:

1. Her tel duvardaki **kendi deliğinden** geçer. Kılıfı 3 mm soyulur, çıplak yer lehimlenir ve delikte epoksiyle dolar. Epoksi silikon kılıfa yapışmaz; suyu çıplak telin çevresi keser.
2. Kapsülün tel odasında aynısı yapılır.
3. Dışarıda deliğin üstüne esnek nötr silikon sürülür: kablo orada bükülüp kopmasın.
4. Motorun odası kuru kalır; motor epoksiye gömülmez, yoksa dönmez. Motor tellerinin geçtiği delik önce silikonla tıkanır.
5. Saat kapanmadan önce kapsül tek başına 1 m suda 30 dakika denenir.

## Devre

| Parça | Değer | Bağlantı |
|---|---|---|
| Bacak | D2 = **GPIO3**, etkin **yüksek**, PWM | 1 kΩ üzerinden transistörün bazına |
| Kapalı tutan direnç | **10 kΩ** | Baz ile eksi arası |
| Transistör | BC817-40 (SOT-23) | Emiter eksiye, kolektör motorun eksisine |
| Diyot | 1N4148WS | Motorun uçlarına; çizgili ucu artıya |
| Motorun artısı | Birinci motorla aynı besleme | Yazılımdaki 3 V sınırı aynen geçerli |

**GPIO3 uygun mu?** Evet, bir ölçümle.

- [ESP32-S3 belgesi](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf) (v2.2): bacak açılışta boştadır, içeride direnç bağlı değildir. JTAG kaynağını ancak `STRAP_JTAG_SEL` sigortası yakılmışsa seçer; fabrikada yakılmamıştır. Önyüklemeyi GPIO0 ve GPIO46 belirler.
- Açılışta baz 0,5 mV'ta kalır (hesap): motor kendiliğinden dönmez.
- **Lehimden önce ölçün:** D2, kartın SD yuvasına R11 üzerinden gidebilir. [Üreticinin v1.2 şemasında](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/XIAO_ESP32S3_Exp_Board_v1.2_SCH_PDF_260810.pdf) R11 takılı değildir, ama aynı üreticinin bazı sayfalarında SD seçme bacağı GPIO3 yazıyor. Takılıysa baz 2,1 V olur ve **motor her açılışta döner.** Kart kapalıyken D2 ile 3V3 arası 5 kΩ'a yakın çıkarsa R11 sökülür.

**Akım:** iki motor hiçbir zaman birlikte dönmez; en büyük motor akımı 120 mA'de kalır. Günde 40 dönüş ≈2,7 mAh, pilin %0,6'sıdır (hesap).

### Yazılımda

- İkinci motor ayarı (`REHBER_POC_TWO_MOTORS`) varsayılan olarak **kapalıdır**; kapsülsüz saatte "sağ" yalnız ritimle gelir.
- Kapsülün kablosu koparsa saat bunu anlayamaz. Bu yüzden yol başlarken iki yan sırayla bir kez titrer: önce sol, sonra sağ. Sağı duymayan kişi arızayı böyle öğrenir.
- "Sola hazırlan" ile "konum zayıf" aynı motordan, aynı ritimle (yumuşak `— —`) gelir. Konum zayıfken saat ardından "Konumunu bulamadım." der; sessiz kipte ikisi ayrılmaz.

## Bedel

Fiyatlar 27 Aralık'ta ürün sayfalarından okundu, parçalar stoktaydı: motor 30,77 TL, transistör 1,88 TL (Robotistan, KDV dahil); diyot 1,05 TL, makaron 5,25 TL (Motorobit, KDV hariç). Kablo, dirençler, baskı ve işçilik **tahmindir.** İki mağazanın kargosu zaten listede.

| Yol (%20 beklenmedik gider dahil) | Ek | Saatle birlikte | 15.000 TL sınırı |
|---|---|---|---|
| **Ekip yapar, prototipin aletleriyle** | 400 TL, en çok 599 TL | 8.051 TL, en çok **11.368 TL** | Altında |
| Ekip yapar, bütün aletler yeni | 400 TL, en çok 599 TL | 11.411 TL, en çok 15.568 TL | **En pahalı hesapta aşar** |
| Montaj yaptırılır | 760 TL, en çok 1.319 TL | 10.811 TL, en çok 16.288 TL | **En pahalı hesapta aşar** |
| Hem alet hem ücretli montaj | 760 TL, en çok 1.319 TL | 14.171 TL, en çok 20.488 TL | Eksiz de aşıyordu |

Bu yüzden ek, saatin bedeline **katılmadı**; [maliyet.json](maliyet.json)'da ayrı seçenektir. Yalnız montajı ekip prototipin aletleriyle yaparsa sınırın altında kalır.

Ekibe öneri (hesaba girmedi; en pahalı hesaptaki kazanç):

| Öneri | Kazanç |
|---|---:|
| İşlemci kartı Seeed'den okunan fiyata alınır, Motorobit yedeği düşer | 289 TL |
| PAM8403 şimdi, stoktayken alınır, MAX98357 yedeği düşer | 186 TL |
| Masa için kablo yeniden alınmaz, prototipinki kullanılır | 76 TL |

Üçü birden 551 TL'dir ve en pahalı iki yolu yine kurtarmaz: aletler yeni alınırsa toplam 15.016 TL olur.

## Masa denemesi

Soru: takan kişi solu sağdan **görmeden ve duymadan** ayırıyor mu? Kart ve yazılım gerekmez.

**Gerekenler:** iki motor, iki düğme, 3 V pil kutusu (iki AA), kasanın PETG deneme baskısı (motor kapağın içine yapışık, toplam ≈50 g'a doldurulmuş), kapsül baskısı, kayış, göz bandı, gürültü çalan kulaklık. Motorun sesi yeri ele verir; kulaklık şarttır.

**Kişiler:** 5 kişi. Önce ekip. Ekip dışından biri ancak [izin ve onam](../../docs/tubitak-2204a/etik/) tamamlanınca katılır.

1. Saati sol bileğe takın, kapsülü bileğin yanına kaydırın. Bilek çevresini yazın.
2. Kişiye iki yanı üçer kez gösterin: "Bu sol, bu sağ."
3. Üç turu yapın, her tur 40 titreşim. Aralarında 2 dakika dinlenin. Turların sırası kişiden kişiye değişsin.
4. Sırayı `python3 scripts/hardware/v13_side_motor.py --sira 1` verir (her tur için başka numara). 20 sol, 20 sağ vardır; kişiye söylenmez.
5. Kişi her seferinde "sol" ya da "sağ" der; bilmiyorsa da tahmin eder. Doğru mu, yanlış mı **söylemeyin.** Hepsini yazın.
6. Son turu düz bir koridorda, yanında biriyle, yürürken yineleyin. Sokakta yapmayın.
7. Sorun: rahatsız etti mi, hangi yan zayıftı?

| Tur | Ne titrer | Geçme sınırı, her kişi için |
|---|---|---|
| Yalnız yer | İki yanda da aynı tek vuruş (≈0,3 s) | 40'ta en az **36** |
| Yalnız ritim | Hep kasadaki motor, `. .` ya da `. —` | Sınır yok; karşılaştırma içindir |
| İkisi birden | Doğru yan ve doğru ritim | Otururken ve yürürken 40'ta en az **38** |

**Neden 36?** Rastgele söyleyen biri bunu on milyonda bir kadar tutturur. 36 yapan kişinin gerçek doğru payı %95 güvenle en az %79'dur; 38 yapanınki en az %85.

**Karar:**

- Beş kişi de iki sınırı geçerse kapsül takılır.
- Biri bile geçemezse kapsülün yeri ya da motorun sıkılığı değiştirilir, deneme baştan yapılır. Yine olmazsa (b)'ye, iki kapsüle geçilir.
- "İkisi birden" turunda, "yalnız ritim" turundan az yanlış çıkmazsa ikinci motorun faydası yoktur: **takılmaz.**

Sonuçlar iyi de olsa kötü de olsa yazılır. Bu deneme yolda güvenli olduğunu göstermez; yalnız iki yanın ayrıldığını gösterir.

## v14 için öneri

KiCad dosyalarına dokunulmadı. v14'te tek motor var: J6, DRV2605L (0x5A). Motorun ortası (44,8; 30,8), yani o da serçe parmak yarısında; sağ için kapsül yine karşı yana gelir.

| Yol | Olur mu? |
|---|---|
| Boş bacaktan sürmek | Hayır: modülün bütün bacakları dolu ([pinmap.json](../v14-anakart/pinmap.json)) |
| İkinci DRV2605L | Doğrudan olmaz: adresi 0x5A'da sabit |
| Nabız konnektörüne (J9) DA7280 | Hayır: J9'un hattı yalnız yükselteç açıkken bağlıdır (Q3). Beslemesi 0,1 A'lik sigortadan (F1) gelir; motor kalkarken 120 mA çeker |
| **Ana karta DA7280, anahtarsız I2C hattına** | **Önerilen.** Adresi 0x4A; 0x5A, 0x6A ve 0x57 ile çakışmaz. Hem ERM hem LRA sürer, 2,8–5,5 V ister ([belge](https://cdn.sparkfun.com/assets/a/e/d/1/9/da7280_datasheet_3v0.pdf)) |

**Yeniden çizilecekler:** şema (çip, besleme kondansatörleri, iki motor ucu), yerleşim ve yollar, parça listesi, panel ve [üretim paketi](../v14-anakart/uretim/SIPARIS.md), kasada tel deliği. Başparmak kenarında mikrofon ve kamera var: deliğin yeri aranmadı. Yazılıma yeni sürücü gerekir. DA7280'in fiyatı ve stoğu okunmadı.

## Varsayımlar ve ölçülecekler

| Ne | Şimdi | Nasıl kesinleşir? |
|---|---|---|
| Sol ve sağın ayırt edilmesi | Bilinmiyor | Masa denemesi |
| Kayış 22 mm, tek kat 2,0 mm | Varsayım; kayış seçilmedi | Kayış gelince ölçülür |
| Dış kablo Ø1,8 mm, çok telli | Varsayım | Kablo gelince ölçülür; bükülme denenir |
| Kamera yuvasının yüksekliği | Üreticinin 3B dosyası | Gelen kartta kumpas |
| R11 takılı değil | v1.2 şeması | D2–3V3 direnç ölçümü |
| Motorun akımı (60, kalkışta 120 mA) | Satıcı sayfası | Gelen motorda ölçülür |
| Birinci motorun besleme ucu | Çizimde yalnız "besleme" yazıyor | Lehimden önce ekip kesinleştirir; ikisi aynı uca bağlanır |
| Kapsül motorunun mıknatısı sıfırlama anahtarını çekmez | Varsayım: kolda uzaktadır | Saat çıkarılıp kayış arkaya katlanınca denenir |
| Kapsülün suya dayanması | Hesap ve çizim | 1 m, 30 dakika deneyi |
| Baskı, kablo, işçilik fiyatı | Tahmin | Teklif alınır |
