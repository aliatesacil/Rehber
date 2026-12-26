# Nabız ölçer: yonga ve bilek kartı

25 Aralık 2026. Belge, stok ve kod okumasıdır. **Hiçbir parça alınmadı, bilekte hiçbir şey ölçülmedi.** Kaynak kodları (K1…), bütün aday satırları ve adresler `veriler.json` içinde. "hesap" ve "tahmin" ayrıca yazıldı.

## Karar

1. **Yonga: MAX30101EFD+T** (LCSC C2859066, stok 208, 1 adet 7,99 $) [K2]. Sürücümüz ve testlerimiz bu yonga ailesi için yazılı. MAX30102 hem stoksuz hem daha pahalı.
2. **Yeri:** arka kapağın içinde ≈10,4 × 5,4 mm'lik ayrı bilek kartı, **dört tel. Yeni bacak istemez**; GPIO0 ve GPIO44 GPS'e kalır.
3. **Ana karta şimdi yalnız yer bırakın:** altta 4 tel pedi, üstte hattı ayıran çift transistör ve küçük sigorta. ≈12,6 mm², üst yüzün %2,4'ü (hesap).
4. **Bilek kartını ayrı ve sonra sipariş edin.** Önce 118 TL'lik hazır kartla bilekte sinyal var mı, bakılsın.
5. **Bugünkü nabız yazılımı bu hâliyle kullanılamaz:** nabız olmayan yüzeyde de sayı söylüyor (b bölümü).
6. **Bedava yol önce denensin: parmak ucu kamerada, yanındaki beyaz ışık açık.** Yayında 95 kişide hata %1,6; en koyu ten grubunda %1,8 [K10]. Bilekte bizim yongayla %4,6–9,3 [K4]. Parça ve yer istemez, v13'te de çalışabilir. Bizim kamerada denenmedi; parmak yağı okumayı bozabilir ve öbür el gerekir.

**Dürüst beklenti:** kişi oturup kımıldamadan durursa ≈±5–10 vuru (K4'ten tahmin); bazen hiç sonuç yok. Oksijen sayısı söylenmez.

## (a) Bilek sırtında kırmızı/kızılötesi mi, yeşil mi?

30 sağlıklı kişi, oturarak, **aynı yonga (MAX30101)** [K4]:

| | Kırmızı | Kızılötesi | Yeşil |
|---|---|---|---|
| Nabız dalgası, ışığın yüzdesi | 2,82 | 2,87 | 3,25 |
| Nabız hatası, bilek sırtı | %4,6 ± 9,2 | %8,5 ± 9,3 | %9,3 ± 7,9 |
| Nabız hatası, parmak ucu | %1,1 | %1,3 | %0,9 |

- Dinlenirken yeşilin dalgası yalnız ≈%13–15 büyük (hesap); nabız sayısında üstünlüğü görülmedi. Yeşilin kazancı soğuktadır [K36]. Harekette yayınlar çelişiyor.
- **Koyu ten:** 23 kişide yeşil bütün ten renklerinde en büyük dalgayı verdi, en koyu grupta dalga küçüldü [K9]. 1.142 kişide etki basamak başına 0,5–0,8 dB. Kolu sarkıtmanın kaybı çok daha büyük: yatarken 18,6 dB, ayakta kol aşağıda 9,0 dB [K8].
- **Pencerede hava boşluğundan kaçının:** 4 kişilik denemede hata %62–76 çıktı; yazarlar bunu ≈2 mm boşluğa bağlıyor [K5].
- Koyu tende bilek sırtında yeşil ile kızılötesini yan yana ölçen yayın bulunamadı.

**Sonuç:** otururken, istenince ölçen saat için kırmızı + kızılötesi yeter.

## (b) Yonga ve yazılım

| Aday | Stok, fiyat | Sonuç |
|---|---|---|
| **MAX30101EFD+T** | 208; 7,99 $ (10 adet 6,45 $) | **Seçildi.** 5,6 × 3,3 × 1,55 mm |
| MAX30102EFD+T | 0; 14,75 $ | Aynı yazmaçlar, yeşil yok |
| ZSPD4003LG | 42; 1,61 $ | İkinci seçenek: üç renk, açık belge (Çince). Sürücü ve bağımsız ölçüm yok |
| MAXM86161 | LCSC 0, JLC 1; 18,45 $ | Tek besleme, ama kulak içi için; sürücü yok |
| MAX86150 | 0; 14,55 $ | Üretimi durmuş işaretli; kalp elektriği de ölçer, tıbbi iddia doğurur |
| GH3018 | JLC yurt dışı 4.147; 1,13 $ | Yalnız ölçüm katı; belgesi okunamadı |
| PAH8011, EM7028, BH1792, SFH 7050/7060 | 0 | Stok yok |
| BH1790, HRS3300/3600 | LCSC'de yok | – |

**Yeşil LED pille tam akım verir mi? Hayır.** Belge yeşil için 4,5–5,5 V ister. Grafikten 20 mA için ≈3,4 V, 50 mA için ≈3,6 V gerekir (tipik) [K1 s.2, s.7].

**Hazır olan:** `Max30101.h` (0x57, 100 örnek/s) ve `Max30102Wear.h` ("takılı mı") bu yonga için olduğu gibi kullanılır; gerçek kartta denenmedi.

**Hazır olmayan, denedim** (yalnız yapay sinyal, `kod/deneme/`):

| Durum | `PpgVitals.h` ne diyor |
|---|---|
| Nabız yok, gürültü ışığın %0,02'si | 200 denemenin 200'ünde "geçerli" nabız, ortanca 176 |
| Nabız yok, gürültü %0,01 / %0,005 | 134/200 sahte / 0/200 |
| 15 s 72 vuru, sonra 30 s hiç nabız yok | 50/50 hâlâ "geçerli"; örnekte 88 diyor |
| 70 vuru, dalga ≥%0,2, gürültü %0,05 | 200/200 sayı, en çok 3 vuru hata |

Neden: en küçük sinyal sınırı yalnız oksijende kullanılıyor (satır 90), nabızda değil (satır 92); eski vuruşlar silinmiyor. Yavaş nabız ve zayıf sinyalde de büyük hata çıktı (`yazilim` çalışması).

**Şart olan ekler:** sinyal ve tutarlılık sınırı · 4 s vuruş yoksa sayıyı silme · otomatik ışık ayarı (bugün ≈7 mA'de sabit; bilek için yayında ≈34 mA seçilmiş [K6]) · `VitalReadingGate.h` oksijen yoksa nabzı da reddediyor, ayrılmalı.

## (c) Devre

**Bilek kartı.** Parçalar deriye bakan yüzde (fabrikada), tel pedleri öbür yüzde (elle).

| Yonga | Uç | Nereye |
|---|---|---|
| MAX30101 | 2 SCL, 3 SDA | tel 4, tel 3 |
| | 9, 10 VLED+ | tel 1 (VSYS); 10 µF C19702 + 100 nF C1525 |
| | 11 VDD | 1,8 V; 4,7 µF C23733 + 100 nF C1525 |
| | 4 PGND, 12 GND | tel 2 (GND) |
| | 13 INT | boş, deneme noktası |
| | 1, 5–8, 14 | yalnız pede lehim |
| RT9078-18GJ5 | 1 VIN, 3 EN | tel 1 (VSYS); 1 µF C52923 |
| | 2 GND | tel 2 |
| | 4 NC / 5 VOUT | boş / 1,8 V |

- Regülatör **RT9078-18GJ5** (C250433, stok 60.025, 0,10 $): boşta 2 µA, en çok 4 [K14].
- **Tel sırası: VSYS, GND, SDA, SCL**, ≈50 mm (tahmin; arka kapak açılabilsin). VSYS'in tek komşusu GND olsun; kayarsa işlemci bacağına pil gerilimi gelmez.
- Besleme VSYS'ten. 3V3 hattının en düşüğü 3,15 V, yonganın alt sınırı 3,1 V: pay yalnız 0,05 V.

**Ana kart.**

- **Sigorta 0603L010YR** (C207010, 0,16 $): VSYS → tel 1. 0,1 A taşır, 0,3 A'de atar [K16]. Deriye bakan kartta pil gerilimi var; kısa devre ısıtmasın.
- **Ayırıcı BSS138DW-7-F** (C154900, stok 79.755, 0,11 $): D1 = I2C_SDA, S1 = tel 3, D2 = I2C_SCL, S2 = tel 4, G1 = G2 = **AMP_SD (GPIO42)**. Bu uç açılışta düşüktür; ses kapalıyken bilek kartı hattan ayrı durur. Ölçerken yükselteç beklemede açık tutulur: 0,34 mA [K30].
- **Neden gerekli:** yonga saat hattını tutmaz [K1 s.25], ama pencereden su girerse ≈11–14 kΩ'luk kaçak bile hattı bozar (hesap) ve düşme algısı susar.
- Bilek tarafına çekme direnci konmaz: transistör hattı en az 1,65 V'a çıkarır, yonga en çok 1,29 V ister (hesap). 2N7002DW burada **olmaz**, 1,15 V kalır.
- Ölçerken hat 100 kHz'e insin: sığa 400 kHz'in 75 pF sınırını aşabilir (hesap). Hattın %5,7'sini kullanır. AMP_SD yalnız hat boşken değişsin.
- **Kalan açık:** kart bozulursa saat konuşurken hat yine takılır. Yazılım bunu yakalayıp söylemeli.
- Üstte yer yoksa sigorta ve iki tekli transistör (BSS138-7-F, SOT-23, C40912) alt yüze elle lehimlenir: üstte 0 mm².

**3,24 V çekme güvenli mi? Evet.** SDA/SCL sınırı 6,0 V; yonga beslemesizken de çekilebilir [K1 s.2, s.24]. 0x57, 0x5A ve 0x6A ile çakışmaz.

**Akım (hesap):** 34 mA ışıkta 3,4–3,9 mA; 30 saniyelik ölçüm ≈0,03 mAh. Boşta 2,7 µA, en çok 6,5. "Takılı mı" yalnız ölçümden önce 1–2 s bakılsın.

## (d) Yer, optik, su, güvenlik

- **Kart** x 38,4–48,8, y 13,2–18,6; algılayıcı ortası (41,5;16,6). Çizimde ≈11 × 6 mm ayırın. **Motor (44,7;24,1)'e kaymalı**; tuş direğinin yarıçapı ≤1,9 mm olmalı.
- Motor yerinde kalacaksa: 6,2 × 11,6 mm, x 38,4–44,6, y 5,4–17,0, algılayıcı (40,4;10,7).
- **Yükseklik:** pencere dışı z −2,3, kart üstü 1,2, tellerle 2,0; ana kartın altı 6,2. Regülatör cebinde kapak 0,9 mm kalır.
- **Pencere:** saydam polikarbonat 1,0 mm, 7,0 × 9,2 mm, 0,7 mm dışarı çıkık; çevresinde 1,5 mm yapıştırma payı. Geçirgenlik %89 [K18]. Yonganın camı ile pencere arasında iki delikli siyah bant (0,15 mm): boşluğu küçültür, LED ışığının alıcıya sızmasını azaltır (denenmedi). Deriye toplam 1,15 mm; belge grafiğinde en iyi uzaklık ≈1,5–2 mm.
- **Baskı:** takılıyken ≈2 kPa'yı geçmesin (kılcal damar basıncı 1,6–4,3 kPa [K13]). Ölçerken öbür elle hafifçe tutulur; denenen baskılarda en iyisi 7,2 kPa'ydı [K11]. En iyi baskı kişiden kişiye değişiyor [K7].
- **Su:** yonga suya kapalı değildir; yıkanmaz, kaplanmaz [K1 s.29]. Pencere yeni bir su açıklığıdır; hedef IPX7'dir (su), deneyi yapılmadı, toz deneyi planda yok. Ter ve krem için "camı sil" uyarısı gerekir.
- **Göz ve deri:** kızılötesi 51 mA'de sürekli yansa bile muaf sınırın 1/750'si (hesap) [K19]. Ürünün tamamı denenmedi.

## (e) Aynı panel mi, ayrı sipariş mi?

İki saatlik parça; KDV, gümrük, kargo hariç; 51,51 TL/$ [K21, K22].

| | Aynı panel | Ayrı sipariş |
|---|---|---|
| Sabit bedel | 16,54 (kart) + 25,56 (dizgi) = 42,10 $ | 40,47–57,67 $ |
| Parça, röntgen | 22,71 $ | 28,83 $ |
| **Toplam** | **64,81 $ ≈ 3.340 TL** | **69,30–86,50 $ ≈ 3.570–4.460 TL** |

- İki yolda da ana karttaki ayırıcı ve sigorta 4,38 $ ekler.
- **Kural:** V-kesim, freze ya da delikle ayrılan her parça ayrı tasarım sayılır; aralarında yol olsa bile. Panel ≥70 × 70 mm.
- Ücretsiz yol (tek dış hat, kesimi müşteri yapar) dizilmiş karta uymaz: JLC kesimi dizgiden önce öneriyor.
- **Öneri: ayrı.** Fark 4,5–21,7 $ ve ayrı giderse kargo (ekranda 22,23 $). Karşılığında ana kart bilek denemesini beklemez; deneme kötü çıkarsa ≈65 $ harcanmaz.

## (f) Süre, söz ve sınırlar

- **Süre 30 s;** ilk sayı ≈7–17 s'de (yapay sinyal). 60 s'de olmazsa "Ölçemedim". Oturarak, kol masada, saat susarken. Bilekte olmuyorsa saat çıkarılıp parmak ucu arka pencereye konabilir: aynı yonga parmakta %0,9–1,3 hata verdi [K4].
- **Söz:** "Nabzın yaklaşık 72. Bu tıbbi cihaz değildir." Yalnız sorulunca.
- **Yapılmayacaklar:** oksijen sayısı · ritim bozukluğu, "tehlikeli", "normal" sözü · nabza bağlı alarm ya da SOS · kayda, telefona, sunucuya, hafızaya, Gemma'ya yazma · ekip üyesinin ham kaydını depoya koyma.
- **KVKK:** nabız sağlık verisidir, özel niteliklidir (md. 6). Kişinin kendi cihazında kalan kullanımı kanunun kapsamı dışındadır (md. 28/1-a). Başkasına giderse kanun uygulanır; açık rıza ya da kanundaki öbür hallerden biri gerekir [K23].
- **Tıbbi cihaz:** amacı etiket, kılavuz ve reklam belirler. Yaşamsal işlev izleme iddiası sınıf IIa/IIb'ye sokar (Kural 10) [K24]. "Değildir" yazmak tek başına yetmez; sözlerin tamamı buna uymalı.

## Onay isteyen işler (yapılmadı)

- MAX30102 kartını almak (Direnc.net, 117,99 TL, stok 219 [K27]). Bağlamadan önce I2C dirençlerinin 1,8 V'a gidip gitmediğine bakılmalı.
- 27 kişilik açık bilek verisini indirmek (384 MB, CC BY 4.0) [K7]. Yazılım yeni insan denemesi yapılmadan gerçek bilek sinyaliyle sınanabilir.
- **İnsanda deneme:** projenin etik dosyası yazılı onay ve izin istiyor.
- **Yarışma metniyle çelişki:** jüri cevapları (satır 395, 558) ve poster (40, 497) nabzı "kapsam dışı" sayıyor. v14 yarışmaya gitmiyor: nabız orada anlatılmazsa metin aynı kalabilir.

## Bilinmeyenler

Bilekte gerçek sinyal · yonganın LED–alıcı uzaklığı · tuş direği yarıçapı ve kasa modeli · hazır kartın gerçek boyu (sayfa 12,7 mm, `v13-ek` ≈18 × 14 tahmin ediyor) · ayırıcı bağlanırken hattaki çentik · besleme sırası (belge 1,8 V'un önce gelmesini önerir, bizde biraz sonra gelir) · GPS de ana karta girerse kalan yer · JLC'nin dosyayı görünce isteyeceği ek ücret.
