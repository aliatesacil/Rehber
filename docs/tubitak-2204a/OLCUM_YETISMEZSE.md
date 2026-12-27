# Ölçüm yetişmezse raporda ne değişir

**Asıl hedef Deney A'dır.** Bu belgedeki sürüm yedektir: raporu dürüst yapar, elenme riskini **kaldırmaz**. Tamamlanmamış proje elenir ([kontrol listesi](UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md), 1. bölüm). Durum 1'i danışmansız seçmeyin. Burada ölçüm sonucu yok.

**Ne zaman:** 29 Aralık akşamı Karar 2'den sonra; çekim yapıldı ama okuma yetişmediyse en geç 31 Aralık'ta ([YOL_HARITASI.md](YOL_HARITASI.md) 1.2). Hiç fiziksel ölçüm yoksa **Durum 1** (tek komut), Deney A'nın yalnız yazı tanıma yolu (Yol 1) ölçüldüyse **Durum 2** (elle). Deney A 270 yerine 120 ya da 180 fotoğrafla yapılırsa [5. bölüm](#5-deney-a-120-ya-da-180-fotoğrafla-yapılırsa) de uygulanır.

## 1. Durum 1: hiç fiziksel ölçüm yok

```sh
.tools/report-python/bin/python scripts/tubitak/olcumsuz_rapor.py          # prototip durumunu ekibin cevabından alır (27 Aralık: toplandı, ★ satırları atlanır)
.tools/report-python/bin/python scripts/tubitak/olcumsuz_rapor.py --son    # yüklemeden önce: boş yer hatadır
```

Komut aşağıdaki tabloyu okur, [raporu](PROJE_RAPORU.md) **değiştirmeden** uygular, `release/tubitak-2204a/REHBER_rapor_olcumsuz.docx` ve `.pdf` dosyalarını yazar, denetler ve ekipte kalan yerleri listeler. Yüklemeden önce `--son` ile koşulur. Komut şu durumlarda durur ve dosya yazmaz: bir "Bul" metni raporda tam bir kez geçmiyorsa, [veri/](veri/) içinde Deney A, B ya da C ölçümü varsa, [başvuru formundaki](OZET_VE_BASVURU_FORMU.md) ölçümsüz özet farklıysa. Bu durumda klasördeki eski dosyayı yüklemeyin.

**Tablo tek kaynaktır:** cümleyi kendi sözünüzle yazmak için "Yerine" sütununu değiştirip komutu yeniden koşun. "…" aynı paragrafta arada kalan her şeydir, `<br>` aynı satırdaki değişiklikleri ayırır. ★ yalnız 1. prototip toplanmadıysa uygulanır.

| No ve yer | Bul | Yerine |
|---|---|---|
| 1. Özet | ⟦DOLDUR: Deney A'nın tek cümlelik sonucu.⟧ | *(sil)* |
| 2. Şekil 3 | ⟦DOLDUR: Basılan ve monte edilen 1. prototipin fotoğrafını bu şeklin yanına ya da yerine ekleyin.⟧ | *(sil)* |
| 3. Yöntem 6 | Kullanılan ölçüm aletleri: ⟦DOLDUR: Deney A–C'de kullandığınız terazi, akım ölçer, termometre, ışık ölçer ve ses ölçerin model adlarını, ölçüm aralıklarını ve duyarlılıklarını yazın. Ardından deneylerin nerede, hangi günlerde ve kaç ekip üyesiyle yapıldığını ekleyin (ad yazmadan).⟧ | *(sil)* |
| 4. Bulgular 5 | Gerçek fotoğraflarla yapılan … *(bölüm sonuna kadar)* | Deney A başvuru tarihine kadar yapılamadı. Protokolü ve geçme ölçütleri hazırdır. Bu nedenle H1 yalnız sentetik görüntülerle sınanmıştır. 1. prototipin tezgâh ölçümleri (Deney B) ve fiziksel basınç ölçümü (Deney C) de yapılmadı. |
| 5. Sınırlılıklar (iv) | pil ömrü hedefi ölçülmemiştir. | pil ömrü hedefi ölçülmemiştir. Deney A, B ve C yapılmamıştır. |
| 6. Yöntem 5, giriş | Ham sonuçlar Ek 3 (hesaplamalı) ve Ek 4'te (fiziksel) verilmiştir. | Ham sonuçlar Ek 3'te verilmiştir; Ek 4'te fiziksel ölçüm yapılmadığı yazılıdır. |
| 7. Beyan, kapsam | kamera konumu), prototip üretimi ve fiziksel ölçümler ekibimize aittir. | kamera konumu) ekibimize aittir. |
| 8. Özet, son cümle | kritik bilgiyi telefonsuz ve doğrulayarak okuyan … göstermektedir. | kritik sayıyı iki okumayla doğrulayan bir bilekliğin uygulanabilir olduğuna işaret etmektedir; gerçek fotoğrafla ve toplanmış cihazla henüz ölçüm yapılmamıştır. |
| 9. Yöntem 1 | Hipotezler deneysel ve hesaplamalı yöntemle sınanmıştır. | Hipotezler hesaplamalı deneylerle ve bir modelle sınanmıştır. |
| 10. Tablo 1 | H1 hesaplamalı deney, Deney A<br>ilk sese kadar geçen süre ölçülür<br>H3 modeli, Deney C | H1 hesaplamalı deney, Deney A (yapılmadı)<br>ilk sese kadar geçen süre ölçülür (henüz ölçülmedi)<br>H3 modeli, Deney C (yapılmadı) |
| 11. Yöntem 5, giriş | Hipotezleri iki tür deneyle sınadık: … gerçek ürünlerle). | Hipotezleri hesaplamalı deneylerle (gerçek yazılım ve gerçek OCR motoru, sentetik görüntüler) ve bir konfor modeliyle sınadık. Fiziksel deneyler (Deney A, B ve C) başvuru tarihine kadar yapılamamıştır; aşağıda plan olarak anlatılmıştır. |
| 12. Deney A, B, C başlıkları | Deney A (fiziksel,<br>Deney B (fiziksel,<br>Deney C (fiziksel, | Deney A (planlandı, yapılmadı;<br>Deney B (planlandı, yapılmadı;<br>Deney C (planlandı, yapılmadı; |
| 13. Tablo 4, 8. iş | Ölçüm tabloları ve şekiller | Ölçüm tabloları ve şekiller (yapılmadı) |
| 14. Bulgular 5 başlığı | Prototip Üretimi ve Fiziksel Ölçümler (Deney A, B, C) | Prototip Maliyeti ve Fiziksel Ölçümlerin Durumu |
| 15. Yöntem 4, konfor maketi | ağırlık merkezine sahip bir … basılır. | ağırlık merkezine sahip bir konfor maketi tasarlanmıştır. |
| 16. Tartışma, H3 | Deney C bilek fantomuyla bu karşılaştırmayı fiziksel olarak sınar. | Bu karşılaştırmayı bilek fantomuyla sınayacak Deney C henüz yapılmamıştır. |
| 17. Öneriler 3 | Daha büyük ve çeşitli bir gerçek ürün setiyle ölçüm yapılmalıdır. | Önce Deney A yapılmalı, sonra ölçüm daha büyük ve çeşitli bir ürün setiyle yinelenmelidir. |
| 18. Ekler, Ek 4 | Deney A, B ve C ham veri tabloları. | Deney A, B ve C ham veri tabloları (ölçüm yapılmadı). |
| 19 ★. Yöntem 1, Yöntem 4, Deney A, Tablo 4, Bulgular 5, Rakipler, Sınırlılıklar (iv) | test ve yeniden tasarım) izlenmiştir.<br>Prototipte tek bir titreşim motoru vardır.<br>Çalışan 1. prototip<br>Birinci prototip toplanmıştır: kasası basılmıştır ve kamera kartı kasanın içinde okuma yapmaktadır. Parça maliyeti<br>Prototipimizin parça maliyeti<br>Deney A, B ve C yapılmamıştır.<br>1. prototipte kullanılan kartla aynı model | test ve yeniden tasarım) izlenmiş, fiziksel prototip adımı tasarım düzeyinde kalmıştır.<br>1. prototip tasarımında tek bir titreşim motoru vardır.<br>Çalışan 1. prototip (henüz toplanmadı)<br>Birinci prototip tasarımının parça maliyeti<br>1. prototip tasarımımızın parça maliyeti<br>1. prototip henüz toplanmamıştır; Deney A, B ve C yapılmamıştır. Bu yüzden dördüncü hedefimiz (bütün bunları bir prototipte gerçekleştirmek) tasarım ve maliyet hesabı düzeyinde kalmıştır.<br>1. prototip için seçilen kartla aynı model |
| 20 ★. Öneriler 4 | 2. kuşak gövde elektronikle üretilmeli; | Önce 1. prototip toplanıp Deney B ve C yapılmalı, sonra 2. kuşak gövde elektronikle üretilmeli; |

- **Tablo 8 ve 9 silinir**; son tablolar oldukları için başka numara kaymaz. Deney B'nin bir satırı bile ölçüldüyse komut durur: Tablo 9 kalır (ölçülmeyen satıra "yapılmadı"), adı Tablo 8 olur ve değişiklikler elle yapılır.
- **Ekibin cevaplamadığı beyan yerleri bu sürümde de sarı kalır** ([3. bölüm](#3-yalnız-ekibin-kapatabileceği-12-yer)). "1. prototip henüz toplanmamıştır" cümlesinin yanındaki sarı yer de bunlardandır: ekip doğrulayınca kapanır.
- Amaç, hipotezler ve H1 paragrafı değişmez. [İngilizce özette](ENGLISH_SUMMARY.md) (final için) yer tutuculu cümlelerin yerine "Experiment A has not been carried out yet." yazılır, canlı okuma gösterisi çıkar.

## 2. Durum 2: yalnız Deney A'nın yazı tanıma yolu ölçüldü

Komut bunu yapmaz (ölçüm varken durur); değişiklikler raporda elle yapılır. Durum 1'in tablosu uygulanır; aynı numaralı satırın yerine aşağıdaki gelir, "+" eklenir. "Kalıp" [DENEY_A_SONUC_SABLONLARI.md](DENEY_A_SONUC_SABLONLARI.md) içindedir. ⟦…⟧ yerleri ölçümden dolar; yapılmayan adımın cümlesi silinir.

| No | Yer ya da "Bul" | Yerine |
|:-:|---|---|
| 1 | Özet yer tutucusu | Kalıp §2, E |
| 2 | Şekil 3 yer tutucusu | (e) Deney A'nın masa düzeneği. *(fotoğraf satırı: kalıp §5)* |
| 3 | Yöntem 6 yer tutucusu | ⟦ışık ölçer ve cetvel: ad, aralık, duyarlılık⟧. |
| 4 | Bulgular 5: "Gerçek fotoğraflarla …" cümlesi | Kalıp §3'ün ilk paragrafı ve E; ardından: 1. prototipin tezgâh ölçümleri (Deney B) ve fiziksel basınç ölçümü (Deney C) yapılmadı. |
| 5 | Sınırlılıklar (iv): 1. durumdaki "Deney A, B ve C yapılmamıştır." | Deney A aynı model kamera kartıyla masa düzeneğinde yapılmış, Deney B ve C yapılmamıştır. |
| 6 | *(uygulanmaz)* | Ek 4'te Deney A tablosu vardır, cümle kalır. |
| 7 | kamera konumu), prototip üretimi ve fiziksel ölçümler ekibimize aittir. | kamera konumu) ile Deney A'nın çekimi ve ölçümü ekibimize aittir. |
| 8 | hesaplamalı ölçümler, kritik bilgiyi telefonsuz ve doğrulayarak okuyan … göstermektedir. | ölçümler, kritik sayıyı iki okumayla doğrulayan bir bilekliğin uygulanabilir olduğuna işaret etmektedir; çift okuyucu gerçek fotoğrafla, bileklik toplanmış cihazla henüz sınanmamıştır. |
| 10, 13 | H1 hesaplamalı deney, Deney A<br>Ölçüm tabloları ve şekiller | H1 hesaplamalı deney, Deney A (yalnız yazı tanıma)<br>Ölçüm tabloları ve şekiller (yalnız Deney A, yazı tanıma) |
| 11 | 1. durumdaki "Fiziksel deneyler … anlatılmıştır." | Fiziksel deneylerden yalnız Deney A'nın yazı tanıma yolu, gerçek ürünlerle ve masa düzeneğinde yapılabilmiştir. |
| 12 | gerçek fotoğrafla çift okuyucu).<br>30 gerçek ürün kullanılır: … hipotez eşikleri değişmedi. | gerçek fotoğrafla yazı tanıma).<br>⟦sayı⟧ gerçek ürün (⟦sayı⟧ boş ilaç kutusu, ⟦sayı⟧ gıda etiketi, ⟦sayı⟧ raf etiketi veya fiş), 1. prototip için seçilenle aynı model kamera kartıyla, kasasız masa düzeneğinde, ⟦ışık⟧ lüks ışıkta ve ⟦açılar⟧ açıda flaşsız çekildi. Doğru değerleri iki ekip üyesi birbirinden bağımsız yazdı; uyuşmazlıkta üçüncü üye baktı. Protokoldeki üç yoldan yalnız birincisi (tek OCR okuması) ölçülebildi. Bu yüzden McNemar testi yapılmadı; duyarlılık analizinin yalnız bir girdisi, OCR'ın hata oranı (o), gerçek fotoğraflarda ölçüldü. |
| 17, 18 | Daha büyük ve çeşitli bir gerçek ürün setiyle ölçüm yapılmalıdır.<br>Deney A, B ve C ham veri tabloları. | Önce Deney A'nın model ve çift okuyucu yolları tamamlanmalı, sonra ölçüm daha büyük ve çeşitli bir ürün setiyle yinelenmelidir.<br>Deney A ham veri tablosu (Deney B ve C yapılmadı). |
| + | kendi hata oranıyla (%0,24–1,07) sınırlı<br>0,2–1,1 yanlış beklenir. | kendi hata oranıyla (sentetik görüntülerde %0,24–1,07) sınırlı<br>0,2–1,1 yanlış beklenir (sentetik görüntülerdeki OCR hata oranıyla). |
| + | Deney A, modelin ve OCR'ın gerçek … için tasarlanmıştır. | Deney A bunu yalnız OCR için azaltmıştır. *(ardından kalıp §4: E ve "her durumda ekleyin")* |
| + | H3 modelle sınanmıştır.<br>bu durum Deney A'da gerçek ürünlerle sınanmalıdır. | H3 modelle sınanmıştır; gerçek fotoğraflarda yalnız OCR'ın hata oranı ölçülmüştür.<br>Deney A'da böyle ⟦sayı⟧ ürün vardı. |

- **Tablo 8 kalır**; "Yalnız model" ve "Çift okuyucu" hücrelerine "yapılmadı" yazılır, altındaki yer tutucu silinir. McNemar p değeri yazılmaz, tek yolla karşılaştırma olmaz. **Tablo 9** ve Deney C yer tutucusu silinir.
- **Kalıp E'deki o** = yanlış / çıkarılan. Analiz çıktısı bunu ve %95 üst sınırını "1. yolda okuyucu …" satırında yazar.
- **Komut:** okuma sunucusu ve okuma betiği `--yollar 1` ile çalıştırılır ([4. adım](DENEY_A_HIZLI_BASLANGIC.md#4-okuma)); kör değerlendirmenin iki komutuna da (`kor-kopya`, `kor-birlestir`) `--yollar 1` eklenir. Ollama kapalıyken iki sentetik kareyle denendi (23 Aralık).

## 3. Yalnız ekibin kapatabileceği 12 yer

Beyanda 10, Tablo 4'ün altında 1 (aylar), Sınırlılıklar'da 1 (prototip). Cevaplar tek dosyaya yazılır: [veri/ekip_beyani.csv](veri/ekip_beyani.csv). **Hem asıl rapor hem ölçümsüz sürüm cevapları buradan alır**; raporu elle değiştirmek gerekmez. 27 Aralık'ta üç cevap yazılı (testler, kaynaklar, prototip), dokuzu bekliyor.

1. Yalnız `cevap` sütunu doldurulur: `evet`, `hayır` ya da noktayla biten tam bir cümle. Boş cevapta yer tutucu sarı kalır.
2. `evet_olursa` ve `hayir_olursa` sütunları ne yapılacağını gösterir. "(olmaz: …)" yazıyorsa o cevap tek başına yetmez, doğru cümleyi siz yazarsınız.
3. Cümle hiçbirine uymuyorsa doğrusunu kendiniz yazın; `kapsam` sütunu "cümle" ise rapordaki cümlenin tamamı değişir. İsim yazılmaz.
4. `python3 scripts/tubitak/ekip_beyani.py` hangi cevapların beklediğini yazar. Sonra rapor yeniden üretilir ve okunur.

"evet" bir beyandır: işi gerçekten yaptıysanız yazın ([nasıl doğrulanır](KALAN_ISLER.md#2-rapor-ekibin-onaylayacağı-cümleler)).

## 4. Provanın sonucu (27 Aralık 2026'da yeniden koşuldu)

Durum 1 komutla, Durum 2 raporun geçici kopyasında denendi. Denetim: `rapor_denetle.py --son --pdf`.

| Durum | Sayfa (≤ 20) | Özet (≤ 250) | Hata | Nedeni |
|---|:-:|:-:|:-:|---|
| Bugünkü rapor | 19 | 205 | 2 | 29 yer tutucu; PDF'te de duruyorlar |
| Durum 1 | 19 | 213 | 2 | Ekibin cevaplamadığı 9 yer (3. bölüm) |
| Durum 2, temsilî fotoğrafla | 19 | 236 | 2 | Ekibin 9, ölçümün 31 yer tutucusu |

Yer tutucular deneme için doldurulunca iki durum da **0 hata** verdi. Bütün ölçümlerin yetiştiği durum da uydurma değerlerle denendi: 20 sayfa, 0 hata. Uydurma değerli dosyalar silindi. Bu yetmez:
- Denetim betiği cümlenin doğru olup olmadığını bilemez. PDF'i **Ö3** baştan sona okur, **D** ikinci göz olur.
- Silinmiş tabloya atfı ve "Kullanılan ölçüm aletleri:" gibi yarım kalan cümleyi betik artık hata sayar.
- Günlüğün tarihi doldurulmamış son iki satırı Ek 7'ye alınmaz ve betik uyarır; iş yapıldıysa tarihi yazılıp ekler yeniden üretilmeli (**Ö3**). Ölçüm yoksa Ek 4'e "ölçüm yapılmadı" cümlesi kendiliğinden yazılır.

## 5. Deney A 120 ya da 180 fotoğrafla yapılırsa

Rapor ve öteki belgeler bugün **270 fotoğrafı** (3 ışık × 3 açı × 30 ürün) anlatıyor. Sayıyı ekip 27 Aralık'ta, kuradan önce seçer ([YOL_HARITASI.md](YOL_HARITASI.md) 1.2). Seçim 270 ise bu bölüm atlanır. "Bul" metinleri 27 Aralık'ta her belgede tam bir kez geçiyordu.

**120 fotoğraf** (2 ışık × 2 açı × 30 ürün; en çok 55 × 4 = 220 değer okuması):

| Belge ve yer | Bul | Yerine |
|---|---|---|
| [Rapor](PROJE_RAPORU.md), Yöntem 5, Deney A | üç ışık düzeyinde (yaklaşık 50, 300 ve 1000 lüks; | iki ışık düzeyinde (yaklaşık 50 ve 300 lüks; |
| aynı paragraf | ve üç açıda (0°, 20°, 40°), | ve iki açıda (0° ve 40°), |
| aynı paragraf | Böylece 270 fotoğraf elde edilir. | Böylece 120 fotoğraf elde edilir. Protokolde 270 fotoğraf (üç ışık, üç açı) planlanmıştı; süre yetmediği için koşul sayısı çekimden önce azaltıldı, ürün sayısı değişmedi. |
| aynı paragraf | yaklaşık 500 kritik değer okumasıyla | en çok 220 kritik değer okumasıyla |
| aynı paragraf | yaklaşık %2'nin altındaysa | yaklaşık %4'ün altındaysa |
| aynı paragraf | yalnız yaklaşık %0,6'lık bir üst sınır | yalnız yaklaşık %1,4'lük bir üst sınır |
| [Jüri](JURI_SORU_CEVAP.md), C4 | 3 ışık ve 3 açıda çekilmiş 270 fotoğrafında | 2 ışık ve 2 açıda çekilmiş 120 fotoğrafında |
| Jüri, C8, soru | 270 fotoğraf az değil mi? | 120 fotoğraf az değil mi? |
| Jüri, C8, cevap | 270 fotoğrafta en çok 495 kritik değer okuması var | 120 fotoğrafta en çok 220 kritik değer okuması var |
| Jüri, C8, cevap | yaklaşık 3/495, yani %0,6 civarında kalır | yaklaşık 3/220, yani %1,4 civarında kalır |
| Jüri, C8, asla söyleme | 270 fotoğraf yeterli, cihaz güvenli. | 120 fotoğraf yeterli, cihaz güvenli. |
| Jüri, C9, cevap | ışık (yaklaşık 50, 300 ve 1000 lüks) ve açı (0°, 20°, 40°) | ışık (yaklaşık 50 ve 300 lüks) ve açı (0° ve 40°) |
| Jüri, kâğıda çizme çalışması, Ö3 | 30 ürün × 3 ışık × 3 açı, eşleştirilmiş | 30 ürün × 2 ışık × 2 açı, eşleştirilmiş |
| [Poster](POSTER_VE_SUNUM_TASLAGI.md), yöntem tablosu | 30 ürün × 3 ışık × 3 açı = 270 fotoğraf | 30 ürün × 2 ışık × 2 açı = 120 fotoğraf |
| Poster, B1 şekli | 3 ışık (~50 / ~300 / ~1000 lx) × 3 açı (0° / 20° / 40°). | 2 ışık (~50 / ~300 lx) × 2 açı (0° / 40°). |
| Poster, B1 metni | Gerçek 30 ürün, 270 fotoğraf, ⟦Deney A sonucu: gözlem sayısı, en çok 495⟧ | Gerçek 30 ürün, 120 fotoğraf, ⟦Deney A sonucu: gözlem sayısı, en çok 220⟧ |
| Sunum, bulgular slaytı | Gerçek fotoğraf, 270 fotoğraf (Deney A) | Gerçek fotoğraf, 120 fotoğraf (Deney A) |
| Video, 6. sahne | Gerçek 270 fotoğrafta sonuç | Gerçek 120 fotoğrafta sonuç |
| [İngilizce özet](ENGLISH_SUMMARY.md) | on 270 real photos | on 120 real photos |
| [Hızlı başlangıç](DENEY_A_HIZLI_BASLANGIC.md), ilk satır | 30 ürün, 270 fotoğraf, | 30 ürün, 120 fotoğraf, |
| [Protokol](DENEY_PROTOKOLLERI.md), "Ölçüm öncesi değişiklikler" | *(son satırdan sonra)* | ⟦tarih⟧: 1000 lüks ve 20° koşulları çıkarıldı; 120 fotoğraf, en çok 220 gözlem. Neden: süre. Hiç hata görülmezse 3/n üst sınırı %0,61 değil %1,36 olur. Geçme ölçütleri aynı. |

"Çekimden önce azaltıldı" cümlesi yalnız karar gerçekten kuradan önce günlüğe yazıldıysa kalır. Protokolün A.3 bölümü ilk plan olarak durur, değiştirilmez.

**180 fotoğraf** (2 ışık × 3 açı): aynı yerler değişir, açı metinleri (0°, 20°, 40°) kalır. 120 yerine 180, 220 yerine 330, %1,4 yerine %0,9 yazılır; raporda güç sınırı "yaklaşık %3'ün altındaysa", üst sınır "yaklaşık %0,9'luk" olur; protokol satırında 20° çıkarılmaz ve sınır %0,91 olur.
