# REHBER — Jüri Soru-Cevap Hazırlığı

2204-A Lise Öğrencileri Araştırma Projeleri · Teknolojik Tasarım · Bölge ve final aşaması için ekip içi çalışma belgesi
Güncelleme: 27 Aralık 2026. Bu belgedeki sayılar raporla aynı tek sayı kaynağından alınmıştır. Raporda bir sayı değişirse bu belge aynı gün güncellenir.

> Bölge ve finalde puanın 40'ı **Sunum ve Projeye Hakimiyet**. Bu başlıkta jüri şunlara bakar: bilim ve teknoloji bilgisine hakimiyet, akıl yürütme ve neden-sonuç kurma, **projenin öğrencilerce kurgulanma ve gerçekleştirilme düzeyi**, sözlü sunumun, posterin ve prototipin içerikle uyumu. Jüri bunların çoğunu sorularla ölçer. Bu belge o sorulara hazırlanmak içindir.

---

## 1. Nasıl kullanılır

### 1.1 Temel kurallar

1. **Ezberlemeyin.** "Güçlü cevap" bir örnektir, okunacak metin değildir. Her cevaptan üç şey çıkarın: **ana fikir, bir sayı (sınıfıyla), bir sınır.** Sonra kendi cümlenizle söyleyin. Ezber cevap jüriye hemen belli olur ve "neden?" diye gelen ikinci soruda dağılır.
2. **30–60 saniye.** Her soruyu kronometreyle çalışın. 15 saniyenin altı geçiştirme gibi, 90 saniyenin üstü kaçamak gibi görünür.
3. **Soruya yalnız cevap verin, baştan anlatmayın.** 2204-A Rehberi (2027, §3.5): *"Bir soru karşısında tekrar konuyu anlatmayınız, yalnızca size sorulan soruların cevabını veriniz."* İlk cümleniz sorunun cevabı olsun.
4. **Kalıp: Cevap → Kanıt → Sınır → Dur.**
   - Soru: "Pil kaç saat gidiyor?"
   - Kötü: "Önce projemizi anlatayım, biz görme engelli bireyler için… (2 dakika) …pil de herhalde 2–3 saat gider."
   - İyi: "1. prototipte 400 mAh pil var; tam boşaltmada ⟦Deney B sonucu⟧ dayandı. Bunu USB akım ölçerle ölçtük. Giyilebilir gövdenin pil süresi ise şimdilik yalnız hedef, ölçmedik."
5. **"Bilmiyorum, ama şöyle ölçerdik" değerli bir cevaptır.** Jüri akıl yürütmeyi puanlar. Uydurulmuş bir sayı ise veri uydurmadır ve eleme nedenidir. Kalıp: *"Bunu ölçmedik. Ölçmek isteseydik [neyi] [hangi araçla] [kaç kez] ölçer, [neyle] karşılaştırırdık."*
   - Örnek: "Cihaz suya dayanır mı?" → "Ölçmedik ve su geçirmezlik iddiamız yok. Ölçmek isteseydik kasaya standart bir su sıçratma testi uygular, içine nem gösterge kâğıdı koyup kontrol ederdik."
6. **Sayıyı sınıfıyla söyleyin** (1.2'deki tablo). "Ölçtük" kelimesi yalnız fiziksel ölçüm içindir.
7. **Soru kime sorulduysa o başlar.** Arkadaşınız en fazla tek cümleyle tamamlar: "Bir ekleme yapabilir miyim?" Danışman öğretmen sunuma ve sorulara karışamaz (Rehber 2027, bölge ve final aşaması). Tüm ekip üyeleri sunumda ve sergide bulunmak zorunda.
8. **İtiraz gelirse tartışmayın.** "Haklısınız, bu bir sınır. Bu yüzden …" diye kabul edip bağlamı verin.
9. **Gösterin.** Mümkünse her cevapta bir nesneye, tabloya ya da şekle dokunun (1.5'teki kanıt kodları).

### 1.2 Sayıyı nasıl söylerim?

| Sınıf | Ne demek | Sesli söyleyiş | Örnek |
|---|---|---|---|
| **Hesaplamalı deney** | Gerçek yazılım ve gerçek OCR motoru, ama bilgisayarda üretilmiş (sentetik) görüntüler | "Bilgisayarda, gerçek OCR motoruyla, ürettiğimiz etiket görüntülerinde…" | Kadraj koçu %96,2 |
| **Model** | Benzetim ya da hesap modeli; varsayımlara dayanır | "Modelimize göre…, bunu Deney C'de ölçtük / ölçüyoruz" | Tepe basınç 2,6–5,8 kPa |
| **Plan** | Henüz yapılmadı | "Planımız…, henüz sonucumuz yok" | Deney E |
| **Fiziksel ölçüm** | Gerçek cihaz, gerçek nesne, gerçek ölçüm aleti | "Ölçtük" — **yalnız burada** | ⟦Deney A/B/C sonucu⟧ |

Çift okuyucu sonucu **hesaplamalı deney + model** sınıfındadır: OCR motoru gerçek, görüntüler sentetik, görsel dil modelinin hataları **benzetildi**. Hesaplamalı deneyde gerçek model hiç çağrılmadı. Üründeki gerçek model, kendi bilgisayarımızda çalışan Gemma 4 E4B'dir; gerçek fotoğraftaki hatası Deney A'da ölçülür.

### 1.3 Yer tutucular

- `⟦Deney A sonucu⟧`, `⟦Deney B sonucu⟧`, `⟦Deney C sonucu⟧`: başvuru öncesi yapılan fiziksel deneylerin sonuçları. `⟦Deney D sonucu⟧`, `⟦Deney E sonucu⟧`, `⟦Görüşme bulgusu⟧`: izin geldikten sonra yapılacak insanlı çalışmalar.
- **Provadan önce** her yer tutucuyu gerçek sonuçla doldurun. Deney yapılmadıysa cümleyi "Henüz yapmadık, çünkü …; şu tarihte yapıyoruz" diye değiştirin. **Asla tahmin yazmayın.**
- **Bugünkü durum (27 Aralık):** 1. prototip toplandı ve kart kasanın içinde okuyor (ekip beyanı). Fotoğrafı ve ölçümü yok. Deney A–E'nin sonucu, görüşme ve izin belgesi de yok. Bunlar gelene kadar "ölçtük", "yaptık", "aldık" diyen cevaplar şöyle söylenir:

  | Sorular | Bugün doğru olan cevap |
  |---|---|
  | C1, C3, C4, C7, C8, C14, D13, E1, G1, G7, I1, I2, I7 | "Gerçek fotoğraf deneyini henüz yapmadık. Planı ve geçme ölçütleri yazılı: gerçek ürünler, üç ışık, üç açı. Bugünkü sayılarımız bilgisayarda üretilmiş görüntülerden." |
  | D8, D10, D11, D12, D16, G6 | "Bunu ölçmedik. Akım ölçer, terazi ve termometreyle, süreyi 20 tekrarla ölçeceğiz. Yaklaşık 120 g tasarım tahmini." |
  | C13, G6 | "Basınç değerlerimiz model. Bilek fantomunda ölçmedik." |
  | B4, C10–C12, D6, G5, I4, I13 | "İnsanlarla deney yapmadık; izin gelmeden yapmayacağız." |
  | B3, E5, I5 | "İzin başvurusunu [yaptık, sonucunu bekliyoruz / henüz yapmadık]. İnsanlardan hiçbir veri toplamadık. İhtiyacı literatürden aldık; bu, projemizin eksiği." |
  | F1 | "Bu, mağaza fiyatlarından çıkan liste toplamı. Fatura toplamını daha çıkarmadık." |
- `[köşeli parantez]` = kişisel bilgi (kim ne yaptı, ekibin kararı). Yalnız doğru olanı yazın.

### 1.4 Hiçbir soruda söylenmeyecekler

- "%100 doğru", "hiç hata yapmaz", "tamamen güvenli".
- "Tıbbi cihaz", "sağlık ölçüyor", "doz öneriyor".
- "3.671 kat daha güvenli" — **bağlamsız asla**. Her zaman "model yanlış okuduğunda, bağımsızlık varsayımıyla; en kötü durumda (literatürdeki %22,2 hata oranında) en az 12 kat, nokta tahminiyle 21–91 kat" ile birlikte. "Rakiplerden … kat" hiçbir zaman.
- Model ya da hesaplamalı sonuç için "ölçtük". Yerine "hesapladık", "bilgisayarda denedik", "modele göre".
- "Gerçek yapay zekâ modeliyle ölçtük" (hesaplamalı deney için yanlış).
- "Kullanıcılar çok beğendi" — SUS veriniz yoksa.
- "Baston yerine geçer", "engelleri algılar".
- "X kat daha ucuz", parça maliyetini satış fiyatıyla karşılaştırmak.
- Ölçmediğiniz pil süresi, ağırlık ya da sıcaklık.
- "Dünyada ilk", "hiç benzeri yok".
- "Hiç yapay zekâ kullanmadık" ya da "hepsini yapay zekâ yaptı".
- Kurtarıcı ya da acındırıcı dil: "zavallı", "muhtaç", "görme engellileri kurtarmak", "normal insanlar" (yerine "gören bireyler").
- Marka övgüsü. Parça ya da rakip adı yalnız teknik soruya cevap olarak, nötr biçimde geçer.
- Katılımcıların adı, okulu ya da kişisel bilgisi.

### 1.5 Kanıt kodları

**Rapordan** (bölüm adları rapordaki gibi; tablo numaraları son hâlde kontrol edilir):

| Kod | Nerede |
|---|---|
| R-ÖZET | Hipotez–sonuç özet tablosu |
| R-H1 | Bulgular › çift okuyucu tablosu ve duyarlılık analizi grafiği |
| R-H2 | Bulgular › kadraj koçu tablosu |
| R-H3 | Bulgular › konfor/basınç tablosu ve şekli |
| R-A / R-B / R-C | Deney A tablosu, ısı haritası ve punto tablosu / Deney B tezgâh ölçüm tablosu / Deney C model–ölçüm grafiği |
| R-D | Deney D ve E grafikleri (izin sonrası) |
| R-YÖN | Yöntem › değişkenler, analiz ve karar matrisi |
| R-LİT | Giriş › literatür ve rakip tablosu |
| R-SIN | Sonuç ve Tartışma › sınırlılıklar |
| R-MAL | Maliyet tablosu (parça, kargo, alet-sarf ayrı) |
| R-YG | Yazılım güvencesi tablosu (tek satır) |
| R-ÜYZ | Yapay Zeka Araçları Kullanım Beyanı |
| R-ETİK | Etik bölümü ve EK BELGELER'deki izin belgeleri |

**Standdan:**

| Kod | Nesne |
|---|---|
| S-PoC | Çalışan 1. prototip |
| S-SEPET | Boş ilaç kutusu ve etiket sepeti (bir Braille'li kutu, bir parlak ya da buruşuk "zor" kutu dahil; gerçek ilaç yok) |
| S-EKRAN | Dizüstü ya da tablet: canlı karar günlüğü (model okuması, OCR okuması, karar) ve kelime kutularının görüntüsü |
| S-YİNELEME | Yineleme duvarı: tamburlu 1. prototip kasası, çakışma kesit görüntüsü, düz tabanlı ara gövde, 2. kuşak gövde maketi. Her birinde "ne öğrendik" etiketi |
| S-TARAK | 7 plakalı beden tarağı |
| S-MAKET | Konfor maketleri, bilek fantomu ve FSR düzeneği |
| S-RİTİM | Kabartmalı ritim kartı (her taktonun kısa/uzun düzeni) ve cihazda canlı titreşim |
| S-PUNTO | Punto test kartı (6–16 pt) |
| S-ŞEMA | Öğrencilerin elle çizdiği blok şema, güç yolu ve tuş şeması |
| S-GÜNLÜK | Tarihli proje günlüğü ve karar defteri |
| S-VİDEO | Yedek demo videosu |

---

## 2. Sorular ve cevaplar

★ = en sık sorulması beklenen sorular; ilk hafta bunlarla başlayın. "Sahip" = birincil cevaplayan (bkz. 4.1). Jüri soruyu kime sorarsa o başlar; ★ soruları herkes bilmeli.

### A) Sahiplik ve emek

#### A1 · Sen ne yaptın? ★ · Sahip: Herkes (her öğrenci kendi cevabını yazar)
- **Soru:** "Bu projede tam olarak sen ne yaptın?"
- **Güçlü cevap:** "Ben [alt sistem]den sorumluyum. Örneğin [somut bir iş: 'Deney A'nın fotoğraflarını çektim ve ısı haritasını çıkardım' ya da 'kasayı bastım, montajı yaptım ve akımı ölçtüm']. Bu sırada [karşılaştığınız gerçek bir sorun] çıktı; [nasıl çözdüğünüz]. İsterseniz şimdi [nesne ya da şema] üzerinde göstereyim."
- **Gösterilecek kanıt:** Kendi alt sisteminizin nesnesi (S-PoC, S-TARAK, S-EKRAN…); S-GÜNLÜK'te sizin yaptığınız işlerin kayıtları.
- **Asla söyleme:** "Her şeyi ben yaptım." / "Hepimiz her şeyi birlikte yaptık." (Jüri kimin neyi bildiğini anlamak ister.) / Yapmadığınız bir işi üstlenmek.

#### A2 · Yapay zekâ ile kod ★ · Sahip: Herkes
- **Soru:** "Kodu yapay zekâ mı yazdı? Hangi kısmı sizin?"
- **Güçlü cevap:** "Kodun önemli bir bölümünün ilk taslağını yapay zekâ kodlama asistanı yazdı; bunu raporun başındaki beyanda açıkça yazdık. Yalnız kod da değil: ölçüm betikleri, deney protokolünün ve raporun taslağı, 3B çizimler, konfor modeli, poster ve soru hazırlığımız da onunla yazıldı. 21–22 Aralık'taki ek ölçümleri ve sonrasındaki bir kod değişikliği kararını da yapay zekâ oturumları yürüttü. Bizim yaptığımız: [yalnız ekip beyanında "evet" dediğiniz işler; örneğin prototipi toplamak, testleri çalıştırmak, kaynakları okumak]. TÜBİTAK'ın üretken yapay zekâ rehberi kodlama yardımını, doğruluğu kontrol edilmek şartıyla kabul ediyor. Örneğin çift okuyucunun ilk ölçümünde 900 denemede 54 yanlış (%6) geçti; beş kural düzeltildi ve 9.000 denemede 3'e indi. Ürünün içinde de hazır modeller var: Gemma, Whisper, Piper ve Tesseract; hepsi kendi bilgisayarımızda çalışıyor, onları biz eğitmedik." [Bu cevap rapordaki beyanla aynı olmalı. Beyan değişirse bunu da değiştirin.]
- **Gösterilecek kanıt:** R-ÜYZ; S-GÜNLÜK'te düzeltilen beş hatanın kaydı; istenirse A5'teki gibi canlı anlatım.
- **Asla söyleme:** "Hiç yapay zekâ kullanmadık." / "Yalnız yazım düzeltmede kullandık." (Beyanla çelişir.) / "Herkes kullanıyor, sorun değil."

#### A3 · Bu ölçek nasıl mümkün? · Sahip: Herkes
- **Soru:** "Depoda yüzlerce betik ve onlarca tasarım sürümü var. Lise öğrencileri bunu nasıl yaptı?"
- **Güçlü cevap:** "Sayılar büyük görünüyor, çünkü hiçbir denemeyi silmedik; başarısız tasarımlar da ayrı klasörlerde duruyor. Betiklerin çoğu küçük, tekrar eden otomatik kontroller; örneğin bir kasa parçasının kapalı ve basılabilir olduğunu denetleyen betikler. Asıl emek dosya sayısı değil, kararlar ve ölçümler: tamburdan vazgeçmek, dozu asla tahmin etmemek, olumsuz sonucu raporlamak. Bu yüzden size depo büyüklüğünü değil, çalışan üç özelliği ve ölçüm sonuçlarını gösteriyoruz."
- **Gösterilecek kanıt:** S-YİNELEME; S-GÜNLÜK'teki karar sayfası.
- **Asla söyleme:** Dosya sayısıyla övünmek. / "Gece gündüz çalıştık" (tek gerekçe olarak). / "Hepsini elle yazdık" (doğru değilse).

#### A4 · Hangi kararları siz verdiniz? ★ · Sahip: Herkes
- **Soru:** "Bu projede hangi kararları siz verdiniz? Birini gerekçesiyle anlatın."
- **Güçlü cevap:** "Üç tanesini söyleyeyim. Birincisi, kritik sayı iki okuyucu aynı değeri okumadıkça söylenmeyecek; dozda 'emin değilim' diye söylemek bile yok. İkincisi, giyilebilir gövdede dönen kamera tamburunu bıraktık; kendi çakışma testimizde motor kabukla 33,8 mm³ çakıştı ve 0,45 mm dışarı taştı. Üçüncüsü, engel uyarısı benzetimde zamanında uyarıyı ancak %48,9 oranında verdi; bunu görünce 'engel algılar' iddiasını bıraktık. Gerekçeleri tarihleriyle proje günlüğümüzde." [Yalnız gerçekten sizin verdiğiniz kararları söyleyin; ekip beyanındaki "kararlar" sorusuna verdiğiniz cevapla aynı olsun.]
- **Gösterilecek kanıt:** S-GÜNLÜK; S-YİNELEME; R-SIN.
- **Asla söyleme:** "Danışmanımız öyle dedi." / "Yapay zekâ öyle önerdi." / "Kendiliğinden öyle oldu."

#### A5 · "Bunu şimdi bana anlat" · Sahip: Ö1
- **Soru:** "İki tuş var diyorsunuz. Devreye nasıl bağlılar, yazılım hangisine basıldığını nasıl anlıyor? Kâğıda çizin."
- **Güçlü cevap:** "İki tuş tek bir analog girişe dirençlerle bağlı; buna direnç merdiveni diyoruz. Hiçbir tuşa basılmadığında bir gerilim, READ'e basınca başka, STOP'a basınca başka bir gerilim oluşuyor. Analog-dijital dönüştürücü bu gerilimi sayıya çeviriyor; yazılım sayının hangi aralıkta olduğuna bakıp tuşu buluyor ve temas sıçramasını süzmek için değerin kısa bir süre sabit kalmasını bekliyor. Kameralı kartta boş pin kalmadığı için bu yolu seçtik."
- **Gösterilecek kanıt:** S-ŞEMA (elle çizilmiş tuş şeması); S-PoC üzerindeki tuşlar.
- **Asla söyleme:** "Onu kütüphane hallediyor." / "Kodda öyle yazıyor." / Bilmediğiniz ayrıntıyı uydurmak (bilmiyorsanız 1.1'deki 5. madde).
- **Not:** Her öğrenci kendi alanından üç "beyaz tahta" açıklaması hazırlar (bkz. 4.5). Jüri en çok bu tür sorularla sahipliği sınar.

#### A6 · Kimden destek aldınız? · Sahip: Ö3
- **Soru:** "Danışmanınız ya da bir uzman ne kadar yardım etti?"
- **Güçlü cevap:** "Danışman öğretmenimiz [hangi konuda: planlama, izin süreçleri, güvenlik] destek oldu. [Varsa: hangi uzman ya da kurum, hangi konuda.] [Görüşme yapılmadıysa, bugünkü durum: "Görme engelli bireylerle görüşmeyi izin alındıktan sonra yapacağız." Yapılırsa: "Görme engelli bireylerin görüşlerini izinli görüşmelerden aldık."] Destek aldığımız herkes raporda yazılı, yapay zekâ kullanımı da beyanda."
- **Gösterilecek kanıt:** Rapordaki destek alınan kişi ve kurumlar; R-ÜYZ; R-ETİK.
- **Asla söyleme:** "Kimseden yardım almadık" (doğru değilse). / Raporda adı geçmeyen bir destekten söz etmek.

#### A7 · En büyük hatanız ne oldu? · Sahip: Herkes
- **Soru:** "Projede yaptığınız en büyük hata neydi?"
- **Güçlü cevap:** "Başta 'testler geçti'yi sonuç sandık; testler kodun çalıştığını gösteriyor, kullanıcı için neyin değiştiğini değil. Bunu görünce hipotezlerimizi ölçülebilir hâle getirdik. Teknik bir örnek: ilk çift okuyucu, kutudaki üretim tarihini son kullanma tarihini doğrulamak için kullanabiliyordu; artık yalnız 'SKT' ya da 'TETT' yazısının yanındaki tarih doğrulayabiliyor. Bir diğeri, düz tabanlı ara gövdenin modelde 13,1–14,3 kPa tepe basınç vermesiydi; bilek eğriliğine göre bedenlere bu yüzden geçtik."
- **Gösterilecek kanıt:** S-GÜNLÜK; R-H3 (ara sürüm satırı); S-YİNELEME.
- **Asla söyleme:** "Hiç hata yapmadık." / Hatayı başkasına yüklemek.

#### A8 · Hipotezler neden değişti? · Sahip: Ö3
- **Soru:** "İlk hipotezleriniz farklıymış. Neden değiştirdiniz? Eşikleri sonuca göre mi koydunuz?"
- **Güçlü cevap:** "İlk hipotezlerimiz aslında tasarım hedefiydi ve yanlışlanamıyordu; 'şu maliyetin altında tasarlanabilir' gibi. Şimdi her hipotezin bir eşiği, bir ölçüm yöntemi ve tutmazsa ne olacağı var: H1'de en az 100 kat azalma ve doğru değerlerin en az %90'ının söylenmesi, H2'de kesik kadrajda en az %95 doğru yön ve tam kadrajda %5'in altında gereksiz ipucu, H3'te 4,3 kPa sınırı. H2'nin iki hedefi ölçümden önce yazılmıştı. H1'in 100 kat ve H3'ün %95 hedefini ise ilk hesaplamalı sonuçları gördükten sonra yazdık; bunu raporda da söylüyoruz (Sınırlılıklar, viii). Bu yüzden 'kanıt' değil 'destek' diyoruz. Fiziksel Deney A'nın ölçütlerini ise deneyden önce protokole yazdık. [Son cümleyi yalnız gerçekten öyleyse söyleyin; protokolün tarihini bilin.]"
- **Gösterilecek kanıt:** Rapordaki hipotezler; tarihli deney protokolü.
- **Asla söyleme:** "Eşikleri ölçümden önce koyduk." (Yalnız H2 ve Deney A için doğru.) / "Hipotezlerimiz başından beri böyleydi" (değilse). / "Bütün hipotezler doğrulandı."

#### A9 · Fikir nereden çıktı? ★ · Sahip: Herkes
- **Soru:** "Bu fikir nereden çıktı?"
- **Güçlü cevap:** "[Gerçek başlangıç: bir gözlem, haber, ders ya da tanıdık; yalnız gerçek olanı söyleyin.] Araştırınca Türkiye'de ilaç kutusunda Braille ile yazılması zorunlu olanın yalnız ürün adı ve yitilik olduğunu, son kullanma tarihinin zorunlu olmadığını öğrendik (TİTCK kılavuzu). Türkiye'de görme engelli bireylerle yapılan nitel bir çalışmada en sık iki sorundan biri de SKT'nin yardımsız takip edilememesiydi (Doğan & Durmaz, 2024). Problemi böyle daralttık: her yazıyı okumak değil, yanlış duyulunca zarar veren sayıları güvenle okumak."
- **Gösterilecek kanıt:** S-SEPET'teki Braille'li kutu (jüri parmağıyla yalnız adın yazdığını hissetsin); R-LİT.
- **Asla söyleme:** Uydurma duygusal hikâye. / "Görme engellileri kurtarmak istedik", "onlara acıdık".

### B) Problem ve ihtiyaç

#### B1 · Bu sorun kaç kişiyi ilgilendiriyor? · Sahip: Ö3
- **Soru:** "Türkiye'de kaç görme engelli birey var? Sorun gerçekten büyük mü?"
- **Güçlü cevap:** "Türkiye için üç kaynak var ve tanımları farklı, bu yüzden toplamıyoruz. 2011 Nüfus ve Konut Araştırması'na göre görmede zorluk yaşayan yaklaşık 1.039.000 kişi var (%1,4); 2019 Türkiye Sağlık Araştırması'nda 15 yaş üstünde görme sorunu bildirenler %5,8; sağlık kurulu raporuyla kayıtlı görme engelli sayısı 209.180 (Ocak 2026). Dünyada 2020 için 43,3 milyon kör ve 295 milyon orta-ağır görme bozukluğu olan kişi tahmin ediliyor. Bu kişilerin hepsi etiket okuyamıyor değil; hedefimiz basılı yazıyı okuyamayan grup."
- **Gösterilecek kanıt:** R-LİT (kaynaklar: TÜİK 2011 ve ASHB bülteni 2023; ASHB, 12 Ocak 2026; GBD 2019 Blindness and Vision Impairment Collaborators, 2021).
- **Asla söyleme:** "Türkiye'de 1 milyon kör var." / Üç sayıyı toplamak. / Kaynaksız oranlar.

#### B2 · Neden doz, SKT ve fiyat? · Sahip: Ö3
- **Soru:** "Neden her yazıyı değil de yalnız bu üç bilgiyi öne çıkarıyorsunuz?"
- **Güçlü cevap:** "Çünkü bunlar yanlış duyulduğunda zarar veren sayılar: yanlış doz sağlığı, yanlış SKT bozulmuş ilacı, yanlış fiyat parayı etkiler. İlaç kutusunda Braille ile zorunlu yazılan yalnız ad ve yitilik; SKT için yalnız öneri var. Bir çalışmada görme engelli yaşlıların optik yardımcıyla bile ilaç bilgisini net okuyabilenleri %3'tü (McCann vd., 2012). Ticari bir okuma cihazıyla yapılan çalışmada da cihazsız ilaç şişesi görevini 25 kişiden yalnız 4'ü başarabildi (Seiple vd., 2025)."
- **Gösterilecek kanıt:** S-SEPET; R-LİT.
- **Asla söyleme:** "Görme engelliler ilaçlarını hep yanlış kullanıyor."

#### B3 · Bir görme engelli bireyle konuştunuz mu? ★ · Sahip: Ö3
- **Soru:** "İhtiyacı kimden öğrendiniz? Hiç görme engelli bir bireyle konuştunuz mu?"
- **Güçlü cevap (izin geldiyse):** "Evet. İzin aldıktan sonra [n] görme engelli birey ve [n] uzmanla yarı yapılandırılmış görüşme yaptık. ⟦Görüşme bulgusu: en sık söylenen iki ihtiyaç ve birer kısa alıntı⟧. Bunun üzerine [tasarım değişikliği] yaptık. İzlenebilirlik tablomuzda her ihtiyacın hangi gereksinime, hangi tasarım kararına ve hangi deneye bağlandığı görülüyor."
- **Güçlü cevap (izin gelmediyse):** "Başvuru raporundaki deneylerde insan katılımcı yok, çünkü izinsiz veri toplamak hem etik değil hem kurala aykırı. [Başvurduysanız: "İzin başvurusunu [tarih] yaptık, sonucunu bekliyoruz." Başvurmadıysanız: "İzin başvurusunu henüz yapmadık."] İhtiyacı şimdilik literatürden aldık: Türkiye'deki ilaç çalışması ve ilaç ambalajı kılavuzu. Bu, projemizin bilinen bir eksiği."
- **Gösterilecek kanıt:** İzlenebilirlik tablosu; izin belgesi; görüşme protokolü.
- **Asla söyleme:** İzinsiz yapılmış bir sohbeti araştırma verisi gibi sunmak. / "Konuşmaya gerek yoktu, literatür yeterli."

#### B4 · Telefon yetmez mi, neden bileklik? ★ · Sahip: Ö3 (demoyu Ö1 yapar)
- **Soru:** "Telefonda ücretsiz, Türkçe okuma uygulamaları var. Neden bileklik?"
- **Güçlü cevap:** "Telefonla okumak için bir elde telefon, diğer elde nesne gerekiyor; bastonu ya da poşeti olan biri için iki el yetmiyor. Bileklikte kamera nesneyi tutan elin yanında, tek tuşla okunuyor, telefon cepte kalıyor. İkinci farkımız kritik sayı güvenliği: doz, SKT ve fiyatı iki okuyucu uyuşmadan söylemiyoruz. Bu farkın kullanıcıya etkisini Deney D'de, bir el bastondayken telefon, koçsuz bileklik ve koçlu bileklik olarak karşılaştırdık: ⟦Deney D sonucu⟧."
- **Gösterilecek kanıt:** S-PoC ile tek el + baston demosu; R-D.
- **Asla söyleme:** "Telefon uygulamaları yanlış okuyor." (Onları biz ölçmedik.) / "Telefona gerek kalmıyor."

#### B5 · Braille ya da eczacı yetmez mi? · Sahip: Ö3
- **Soru:** "Görme engelli bireyler Braille okuyabiliyor ya da eczacıya sorabiliyor. Cihaza neden gerek var?"
- **Güçlü cevap:** "Braille çok değerli, ama ilaç kutusunda yalnız ad ve yitilik Braille ile zorunlu; SKT ve fiyat yok. Braille kullanımı da herkeste aynı değil: yetişkin görme engelli bireylerle yapılan bir ankette Braille bilinse de kullanım alanının sınırlı ve sıklığının düşük olduğu bulunmuş (Aslan vd., 2022). Eczacıya ya da bir yakına sormak elbette mümkün; biz kişinin istediği an, kimseye sormadan kontrol edebilmesini hedefliyoruz."
- **Gösterilecek kanıt:** S-SEPET'teki Braille'li kutu; R-LİT.
- **Asla söyleme:** "Braille artık gereksiz." / "Kimseye muhtaç olmasınlar."

#### B6 · Kim kullanır, kim kullanamaz? · Sahip: Ö3
- **Soru:** "Hedef kullanıcınız tam olarak kim? Kim bu cihazı kullanamaz?"
- **Güçlü cevap:** "Hedefimiz basılı yazıyı okuyamayan yetişkin görme engelli bireyler; okumada zorlanan yaşlılar da kullanabilir. Çocuk, yetişkin, yaşlı ve deneyimli kullanıcı için konuşma biçimi farklı; örneğin çocuk profilinde doz söylenince 'Bir büyüğüne de sor' ekleniyor. Zorlanacak kullanıcılar da var: okunan yazıyı yalnız sesle veriyoruz, yani işitmesi de çok az olan biri sonucu alamıyor. 1. prototipin flaşı olmadığı için çok karanlıkta da okuyamıyor."
- **Gösterilecek kanıt:** S-EKRAN'da profil farkı; R-SIN.
- **Asla söyleme:** "Herkes kullanabilir." / "Bütün görme engelliler bunu ister."

### C) Yöntem ve istatistik

#### C1 · Araştırma sorusu ve hipotezlerin durumu ★ · Sahip: Ö3
- **Soru:** "Araştırma sorunuz ne? Hangi hipotez doğrulandı?"
- **Güçlü cevap:** "Sorumuz: bileğe takılan düşük maliyetli bir kamera, kadraj yönlendirmesi ve iki ayrı okuyucunun karşılaştırılmasıyla, görme engelli bir kullanıcının etiketteki doz, son kullanma tarihi ve fiyatı elleri serbestken ve yanlış bilgi duymadan okumasını sağlayabilir mi? H1 (çift okuyucu) ve H2 (kadraj koçu) bilgisayardaki hesaplamalı deneylerde desteklendi; H3 (konfor) şimdilik modelde destekleniyor. Fiziksel doğrulamada Deney A'da ⟦Deney A sonucu⟧, Deney C'de ⟦Deney C sonucu⟧ bulduk. 'Kanıtlandı' demiyoruz; her sonucu hangi tür deneyden geldiğiyle söylüyoruz."
- **Gösterilecek kanıt:** R-ÖZET.
- **Asla söyleme:** "Üç hipotezimiz de kanıtlandı."

#### C2 · "En az 3.671 kat" nereden çıktı? ★ · Sahip: Ö2
- **Soru:** "3.671 kat rakamını nasıl hesapladınız? Tam olarak neyi ölçüyor?"
- **Güçlü cevap:** "Bu sayı şunu ölçüyor: model bir kritik değeri **yanlış okuduğunda**, bu yanlışın kullanıcının kulağına ulaşma oranı. Tek okuyuculu sistemde model yanlış okursa yanlış her zaman söylenir; bizde hesaplamalı deneydeki 67.500 benzetilmiş yanlış okumanın 10'u geçti (%0,015). Bu oranın %95 Clopper-Pearson üst sınırı yaklaşık %0,027; %100'ü bu üst sınırın yuvarlanmamış değerine bölünce 'en az 3.671 kat' çıkıyor. Ama aynı etikete yapılan 10 deneme aynı OCR okumasını paylaşıyor, yani bağımsız değil; bunu hesaba katınca en az 1.650 kat kalıyor. Bu iki sayı da model hatalarının OCR hatalarından bağımsız olduğu varsayımıyla; hatalar tamamen bağımlı olsa bile, literatürdeki %22,2'lik model hata oranında azalma en az 12 kat, nokta tahminiyle 21–91 kat. Bu yüzden 3.671'i hiçbir zaman tek başına söylemiyoruz."
- **Gösterilecek kanıt:** R-H1 tablosu ve duyarlılık analizi grafiği (hesaplamalı deney + model).
- **Asla söyleme:** "Rakiplerden 3.671 kat daha güvenliyiz." / "Hata olasılığı 3.671'de bir." / Sayıyı en kötü durum aralığı olmadan söylemek.
- **Tuzak:** Jüri hesap makinesiyle 100 ÷ 0,027 yaparsa yaklaşık 3.700 bulur. Cevap: "Fark yuvarlamadan; üst sınırın yuvarlanmamış değeriyle 3.671 çıkıyor, biz küçük olanı, yani temkinli olanı söylüyoruz."

#### C3 · Bağımsızlık varsayımı gerçekçi mi? ★ · Sahip: Ö2
- **Soru:** "İki okuyucunun hatalarının bağımsız olduğunu varsaymışsınız. İkisi aynı bulanık rakama bakıyor; aynı hatayı yapmazlar mı?"
- **Güçlü cevap:** "Haklısınız, tam bağımsız değiller; bu yüzden o sayıyı tek başına kullanmıyoruz. Nitekim 10 hatanın tamamı ortak hata ve yalnız 4 etiket alanından geldi: üç etikette iki okuyucu aynı rakamı aynı biçimde karıştırdı (6 sızma), bir etikette ikisi de birim fiyatı fiyat sandı (4 sızma). En kötü durumda bile risk OCR'nin kendi hata oranını aşamaz, çünkü yanlış bir sayının söylenmesi için OCR'nin de aynı yanlışı okuması gerekir; bu oran hesaplamalı deneyde %0,24–1,07. Literatürdeki %22,2'lik model hatasıyla karşılaştırınca bu, nokta tahminiyle 21–91 kat, OCR hata oranının %95 üst sınırıyla en az 12 kat azalma demek. Gerçek ortak hata oranını Deney A'da gerçek model ve gerçek fotoğraflarla ölçtük: ⟦Deney A sonucu⟧."
- **Gösterilecek kanıt:** R-H1 duyarlılık analizi grafiği (Rapor Şekil 5: x ekseni modelin hata oranı; tek okuyucu, bağımsız ve en kötü durum çizgileri); S-EKRAN'da bir ortak hata örneği.
- **Asla söyleme:** "Bağımsızlık varsayımı zaten doğru." / "Ortak hata olmaz."

#### C4 · Sentetik veri gerçeği temsil eder mi? ★ · Sahip: Ö2
- **Soru:** "Görüntüleri bilgisayarda üretmişsiniz. Gerçek bir ilaç kutusunda da böyle mi çalışır?"
- **Güçlü cevap:** "Tam temsil etmez. Sentetik görüntüyü kuralları geliştirmek ve binlerce durumu tekrar edilebilir biçimde denemek için kullandık: OCR motoru gerçek, ama görüntüler bilgisayarda üretildi ve görsel dil modelinin hataları benzetildi. Gerçek ışık, kavisli şişe, parlak ambalaj ve el titremesi sentetik veride tam yok. Bu yüzden Deney A'da 30 gerçek ürünün 3 ışık ve 3 açıda çekilmiş 270 fotoğrafında aynı ölçümü yaptık: ⟦Deney A sonucu⟧; iki sonuç arasındaki farkı raporda tartışıyoruz."
- **Gösterilecek kanıt:** R-H1'in yanında R-A; S-SEPET'ten Deney A'da kullanılan bir kutu.
- **Asla söyleme:** "Sentetik veri gerçekle aynı." / "Gerçek yapay zekâ modeliyle ölçtük" (hesaplamalı deney için).

#### C5 · Tohum ve görülmemiş veri · Sahip: Ö2
- **Soru:** "'Görülmemiş tohum' ne demek? Kuralları test verisine göre ayarlamadığınızı nereden bilelim?"
- **Güçlü cevap:** "Tohum, rastgele görüntü üreticisinin başlangıç sayısı; aynı tohum aynı görüntüleri üretir, böylece deney tekrarlanabilir. Kuralları yalnız geliştirme tohumlarında (1–5) düzelttik; sonucu, kurallar kesinleştikten sonra o ana kadar bakmadığımız tohumlarda ölçtük: çift okuyucuda 6–8, kadraj koçunda 12–13. Sınav sorularını önceden görmeden sınava girmek gibi. Kadraj koçunda iki tohumun sonucu birbirine yakın: %95,7 ve %96,7. Bağımsız yeniden üretim için hiç kullanılmamış tohum 21 ve 22 ile de koşturduk: çift okuyucuda 22.500 yanlış okumanın hiçbiri sese ulaşmadı ve doğruların %98,9'u söylendi. Kod 5 Aralık'tan sonra gelişti; altı yeni tohumda (43, 45, 47–50) çift okuyucuda 216.000 yanlışın 5'i geçti. Ayrıca kadraj koçunda doğru yön %96,7, tam kadrajda gereksiz ipucu 0/300 oldu."
- **Gösterilecek kanıt:** R-H1 ve R-H2 (tohum sütunu).
- **Asla söyleme:** "Bütün tohumlarda denedik, en iyisini raporladık."

#### C6 · Clopper-Pearson mı, Wilson mı? · Sahip: Ö3 (yedek Ö2)
- **Soru:** "Neden iki farklı güven aralığı kullandınız? Farkları ne?"
- **Güçlü cevap:** "İkisi de bir oranın güven aralığını veriyor. Clopper-Pearson binom dağılımından kesin hesaplanıyor ve temkinli, yani aralığı biraz geniş tutuyor; güvenlik iddiası olan H1'de bu yüzden onu kullandık. Wilson aralığı az örnekte ve sıfır gözlemde de doğru davranıyor; H2'deki 0/600 için Wilson %95 üst sınırı %0,64. Okulda öğrendiğimiz basit 'oran ± 1,96 × standart hata' yöntemi 0 hatada sıfır genişlikte aralık verir, yani '0 hata, kesinlikle güvenli' gibi yanlış bir sonuç çıkarır; onu bu yüzden kullanmadık."
- **Gösterilecek kanıt:** R-H1 ve R-H2'de her oranın yanındaki aralık ve yöntemi.
- **Asla söyleme:** "Programdan çıktı, nedenini bilmiyoruz." / "0/600 demek hata oranı sıfır demek."

#### C7 · Neden McNemar? · Sahip: Ö3
- **Soru:** "Deney A'da neden McNemar testi? Neden ki-kare değil?"
- **Güçlü cevap:** "Çünkü aynı fotoğrafı üç yolla okutuyoruz: yalnız OCR, yalnız model, çift okuyucu. Sonuçlar eşleştirilmiş; bağımsız gruplar gibi ki-kare yapmak yanlış olurdu. McNemar yalnız iki yolun farklı sonuç verdiği fotoğraflara bakar: örneğin modelin yanlış söyleyip çift okuyucunun sustuğu kaç tane, tersi kaç tane. Uyuşmayan çift sayısı az olacağı için kesin, yani binom tabanlı McNemar kullandık: ⟦Deney A sonucu: uyuşmayan çiftler ve p değeri⟧."
- **Gösterilecek kanıt:** R-A'daki 2×2 tablolar; S-ŞEMA'da elle çizilmiş 2×2 tablo.
- **Asla söyleme:** "p küçük çıktı, demek ki %100 kanıtlandı."

#### C8 · Örneklem yeterli mi? · Sahip: Ö3
- **Soru:** "270 fotoğraf az değil mi? Bu kadar veriyle güvenlik iddia edebilir misiniz?"
- **Güçlü cevap:** "270 fotoğrafta en çok 495 kritik değer okuması var ve bu, çok küçük hata oranlarını göstermeye yetmez. 3/n kuralına göre hiç hata görmesek bile %95 üst sınır yaklaşık 3/495, yani %0,6 civarında kalır; 'binde birden az hata' diyemeyiz. Bu yüzden güvenlik etkisinin büyüklüğünü hesaplamalı deneyden, gerçek dünyada büyük bir sürpriz olup olmadığını ve hangi ışık ya da açıda zorlandığımızı Deney A'dan söylüyoruz. Daha küçük oranları göstermek için binlerce gerçek fotoğraf gerekir; bunu gelecek çalışmaya yazdık."
- **120 fotoğraf çekildiyse:** "120 fotoğrafta en çok 220 değer okuması var. Tek modelin yanlışı yaklaşık %4'ün altındaysa bu kadar veriyle farkı gösteremeyebiliriz. O zaman 'çift okuyucu işe yaramıyor' değil, 'fark gösterilemedi' deriz. Hiç yanlış görmesek bile üst sınır yaklaşık %1,4 olur."
- **Gösterilecek kanıt:** R-A (sonuç ve güven aralığı); R-SIN.
- **Asla söyleme:** "270 fotoğraf yeterli, cihaz güvenli."

#### C9 · Değişkenleriniz ne? Kontrol değişkeni nedir? · Sahip: Ö3
- **Soru:** "Deney A'nın bağımsız, bağımlı ve kontrol değişkenlerini söyleyin."
- **Güçlü cevap:** "Bağımsız değişken okuma yolu: yalnız OCR, yalnız model, çift okuyucu; ek faktörler ışık (yaklaşık 50, 300 ve 1000 lüks) ve açı (0°, 20°, 40°). Ana bağımlı değişkenler yanlış kritik değerin seslendirilme oranı ve doğru değerin söylenme oranı. Sabit tuttuklarımız: aynı kamera ve çözünürlük, aynı görüntü sıkıştırma ayarı, sabit mesafe, aynı sunucu, aynı model sürümü ve tarih, aynı ürün seti. Kontrol değişkeni, sonucu etkileyebileceği için sabit tuttuğumuz şeydir; yazılımın derleme ayarı gibi sonucu etkilemeyen şeyler kontrol değişkeni değildir."
- **Gösterilecek kanıt:** R-YÖN değişken tablosu. (Provadan önce bu listeyi deney protokolündeki listeyle karşılaştırın; ikisi aynı olmalı.)
- **Asla söyleme:** Derleyici ya da yazılım ayarlarını kontrol değişkeni diye saymak.

#### C10 · Gözü bağlı gören katılımcı görme engelliyi temsil eder mi? · Sahip: Ö3
- **Soru:** "Gözü bağlı lise öğrencileri, doğuştan görme engelli bir kullanıcıyı temsil eder mi?"
- **Güçlü cevap:** "Etmez; raporda sınırlılık olarak yazdık. Gözü bağlı gören biri nesne tutmayı görerek öğrenmiş; görme engelli bireyin dokunma ve yön bulma deneyimi farklı. Bu yüzden Deney D'ye 'pilot' diyoruz: 12–16 gözü bağlı gönüllünün yanında kurum izniyle 3–5 görme engelli yetişkin de katıldı ve onların sonuçlarını ayrı gösteriyoruz: ⟦Deney D sonucu⟧. Bu kadar küçük örneklemle genelleme yapmıyoruz."
- **Gösterilecek kanıt:** R-D (iki grup ayrı); R-SIN.
- **Asla söyleme:** "Gözü bağlamak görme engelli olmakla aynı şey."

#### C11 · Latin kare ve analiz · Sahip: Ö3
- **Soru:** "Latin kare neden gerekli? Sonuçları hangi testle karşılaştırdınız?"
- **Güçlü cevap:** "Her katılımcı üç koşulu da deniyor: telefon, koçsuz bileklik, koçlu bileklik. Hep aynı sırayla deneseydik üçüncü koşul öğrenme sayesinde daha iyi çıkardı. Latin karede sıralar öyle dağıtılıyor ki her koşul her sırada eşit sayıda yer alıyor; öğrenme ve yorgunluk etkisi dengeleniyor. Aynı kişiler tekrar ölçüldüğü ve veriler normal dağılmayabileceği için süreleri Friedman testiyle, ikili farkları Bonferroni düzeltmeli Wilcoxon ile, ilk denemede başarıyı Cochran Q ile karşılaştırıyoruz."
- **Gösterilecek kanıt:** S-ŞEMA'da Latin kare tablosu; R-YÖN; R-D.
- **Asla söyleme:** "Sıra önemli değil." / "Ortalamaları karşılaştırdık, test gerekmedi."

#### C12 · SUS ve NASA-TLX nedir? · Sahip: Ö3
- **Soru:** "Kullanılabilirliği nasıl ölçtünüz? SUS ve NASA-TLX ne?"
- **Güçlü cevap:** "SUS, 10 sorulu bir kullanılabilirlik anketi ve 0–100 arası bir puan veriyor. NASA-TLX iş yükünü ölçüyor: zihinsel, fiziksel, zaman baskısı, performans, çaba ve hayal kırıklığı; alt ölçekleri ağırlıklandırmadan ortalamasını aldığımız için 'ham' NASA-TLX diyoruz. Görme engelli katılımcılara anketi sesli okuyup cevabı onlar söylerken biz işaretliyoruz. Sonuç: ⟦Deney D sonucu: SUS ve ham NASA-TLX medyanları⟧."
- **Gösterilecek kanıt:** R-D; anket formlarının boş örneği.
- **Asla söyleme:** SUS puanını yüzde gibi okumak ("SUS puanımız şu, yani kullanıcıların yüzde şu kadarı memnun"). SUS bir puandır, memnun kişi oranı değildir.

#### C13 · Konfor modelinize neden güvenelim? · Sahip: Ö1
- **Soru:** "Winkler modeli kaba bir varsayım. Basınç sonuçlarınıza neden güvenelim?"
- **Güçlü cevap:** "Tam güvenmemelisiniz, bu bir model. Gerçek kasa dosyalarını 0,25 mm ızgarada elips biçimli bir bileğe oturtup dokuyu Winkler modeliyle, yani yan yana bağımsız küçük yaylar gibi hesaplıyoruz; doku sertliği (15 kPa/mm) ve kayış gerginliği varsayım. Modele göre 4 referans bilekte 2. kuşak gövde (M beden) rahat kayışta 2,6–5,8 kPa, düz tabanlı ara sürüm 13,1–14,3 kPa veriyor. Herkes kendi bedenini seçince 45 yetişkin bilek biçiminin 45'inde de tepe basınç 4,3 kPa'nın altında kalıyor, ama en kötüsü 4,22 kPa ile sınırda; herkese tek beden verilseydi yalnız 20'sinde. Sonuç varsayıma duyarlı: doku daha sertse (25 kPa/mm) 37'si, kayış sıkılırsa (3 N) yalnız 3'ü sınırın altında kalıyor. Yani 45'te 45, yalnız rahat takılan kayış için geçerli. Modeli bir kez daha koşturup aynı sonucu aldık. Modeli sınamak için Deney C'de bilek fantomu ve 3 FSR ile maketleri ölçtük: ⟦Deney C sonucu⟧; model ile ölçüm farklıysa bunu da bulgu olarak yazıyoruz."
- **Gösterilecek kanıt:** R-H3; R-C; S-MAKET.
- **Asla söyleme:** "Bileklik hiç hissedilmiyor." / Model için "basıncı ölçtük".

#### C14 · Doğru cevabı nereden biliyorsunuz? Tekrarlanabilir mi? · Sahip: Ö2
- **Soru:** "Deney A'da 'yanlış okuma' dediğiniz şeyi neye göre belirlediniz? Başka biri deneyi tekrarlasa aynı sonucu bulur mu?"
- **Güçlü cevap:** "Her üründeki kritik değerin doğrusunu [iki ekip üyesi birbirinden bağımsız yazdı, uyuşmayan yerde üçüncü kişi baktı — protokolünüz böyleyse]. Fotoğraflar, doğru değer listesi ve okuma sonuçları saklı; aynı fotoğraflar aynı yazılımla yeniden okutulabilir. Hesaplamalı deneylerde ise tohumlar sabit olduğu için herkes aynı görüntüleri yeniden üretebilir. Modelin dosyası kendi bilgisayarımızda durduğu için deney boyunca değişmedi; yine de model kimliğini, yazılım sürümünü ve tarihi her satıra kaydettik." [Deney A yapıldıysa.]
- **Gösterilecek kanıt:** R-YÖN; Deney A veri tablosu (EK BELGELER).
- **Asla söyleme:** "Doğrusunu biz biliyorduk, kontrol gerekmedi."

### D) Teknik

#### D1 · OCR nasıl çalışır? · Sahip: Ö2
- **Soru:** "OCR nedir, sizin sisteminizde nasıl çalışıyor?"
- **Güçlü cevap:** "OCR, görüntüdeki basılı yazıyı metne çeviren yazılım. Açık kaynak bir OCR motorunu Türkçe ve İngilizce dil verisiyle kullanıyoruz. Önce görüntüyü griye çevirip küçültüyor, karanlık ya da parlak bölgeleri dengeliyoruz; motor satırları ve kelimeleri bulup her kelime için bir kutu, okunan metin ve güven puanı veriyor. Ön işlemeyi hızlandırarak 7,7 megapiksellik görüntüde 142,13 ms'den 21,95 ms'ye indirdik (bilgisayarda, hesaplamalı). Kelime kutuları kadraj koçunun da girdisi."
- **Gösterilecek kanıt:** S-EKRAN'da kelime kutularıyla işaretlenmiş bir fotoğraf.
- **Asla söyleme:** "OCR her yazıyı okur." / "%99 doğru okur."

#### D2 · Çift okuyucu nasıl karar veriyor? ★ · Sahip: Ö2
- **Soru:** "Çift okuyucu tam olarak nasıl çalışıyor? Bir örnekle anlatın."
- **Güçlü cevap:** "Aynı fotoğrafı iki farklı okuyucu okuyor: bir görsel dil modeli ve klasik bir OCR. İkisi de kendi bilgisayarımızda çalışıyor. Model 'Doz 500 mg' dediyse OCR metninde de '500 mg' sayı-birim çifti olmalı; yoksa söylemiyoruz. SKT'de yalnız 'SKT' ya da 'TETT' yazısının yanındaki tarih doğrulayabiliyor, kutudaki üretim tarihi doğrulayamıyor. Fiyatta 'FİYAT' etiketli tutar varsa yalnız o sayılıyor, kilogram fiyatı gibi birim fiyatlar sayılmıyor. Uyuşmazlıkta cihaz 'Doz bilgisi iki okumada farklı çıktı, bu yüzden söylemiyorum' diyor ve yeniden çekim için ipucu veriyor."
- **Gösterilecek kanıt:** S-EKRAN canlı karar günlüğü; S-SEPET'teki zor kutuyla demo.
- **"Neden bu model, daha iyisi yok muydu?" denirse:** "Şartımız, modelin kendi bilgisayarımızda çalışması ve 8 GB'lık ekran kartına sığmasıydı. Bilgisayardaki dört açık model aynı çizilmiş fotoğraflarla ve aynı sorularla karşılaştırıldı; ölçümü yapay zekâ asistanımız koştu. En iyisi bugün kullandığımız Gemma 4 E4B çıktı. Dört modelin hiçbirinde cihaz yanlış sayı söylemedi, çünkü sayıya model tek başına karar vermiyor. Dünyadaki bütün modelleri denemedik; gerçek fotoğraftaki sonucu Deney A gösterecek." (Tablo: [KARAR_DENETIMI.md, 10. bölüm](../verification/KARAR_DENETIMI.md). Raporda yok; sorulmadan açmayın.)
- **Asla söyleme:** "İki yapay zekâ oylama yapıyor." / "Model OCR'yi düzeltiyor."

#### D3 · Neden "emin değilim" deyip söylemiyorsunuz? · Sahip: Ö2
- **Soru:** "Değer doğrulanmazsa 'emin değilim ama şöyle görünüyor' deseniz kullanıcı kendi karar verse?"
- **Güçlü cevap:** "Hesaplamalı deneyde bunu gördük: 'gibi görünüyor ama doğrulayamadım' dediğimizde yanlış SKT yine kullanıcının kulağına ulaştı; insan duyduğu sayıyı aklında tutuyor. Bu yüzden doz, SKT, fiyat ve banknot değeri doğrulanmazsa hiçbir biçimde söylenmiyor; dozda bu kural en katı hâliyle uygulanıyor. Tek istisna otobüs hat numarası: 'gibi görünüyor ama doğrulayamadım, şoföre de sor' diyoruz, çünkü kişi şoföre sorarak hemen kontrol edebiliyor."
- **Gösterilecek kanıt:** S-EKRAN'da doğrulanmamış bir değerin konuşma çıktısı.
- **Asla söyleme:** "Kullanıcı yetişkin, kararı o verir" (kritik sayılar için).

#### D4 · Sistem nasıl çalışıyor, internet yoksa ne oluyor? · Sahip: Ö2
- **Soru:** "Cihaz, sunucu ve telefon arasında kim ne yapıyor? İnternet yoksa?"
- **Güçlü cevap:** "Cihaz fotoğrafı çekiyor, kendi bilgisayarımız okuyup Türkçe sesi hazırlıyor. İki okuyucu da o bilgisayarda; okumak için internet gerekmiyor. Burada, standda kart bilgisayara USB kablosuyla bağlı; bu yüzden ses bilgisayardan geliyor. Telefonsuz günlük kullanımda aynı fotoğraf Wi-Fi'dan şifreli gidiyor. O yol bugün sunucunun internette bir adresi olmasını istiyor; internetsiz ev ağı için ayrı kurulum yapmadık. Sunucu yoksa kullanıcı eşlikçi uygulamayı açıp telefonun kendi kamerası ve içindeki OCR ile okuyabiliyor; bileklik günlük kipte okumayı telefona kendiliğinden devretmiyor. Bu okuma internete hiç çıkmıyor (uygulama yalnız kendi sunucumuza, HTTPS ile bağlanıyor: hesap ve hafıza ayarları, 'Asistana sor'). Dürüst sınırlar: telefonla okumada ikinci okuyucu yok. Model kullanılmayan yolda sunucu kareyi iki ayrı OCR ayarıyla okuyor; sayılar uyuşmazsa söylemiyor. Ama ikisi aynı motor, aynı hatayı yapabiliyor: altı hesaplamalı ölçümde 48 yanlış cevabın 11'i bu denetimden geçti; 5'inde sayı yanlıştı, 6'sında gücün okunamadığı söylenmemişti."
- **Gösterilecek kanıt:** S-ŞEMA blok şeması; standda dizüstünün Wi-Fi'ını kapatıp USB kablosuyla okuyun; sonra telefon uygulamasını açıp aynı kutuyu sunucusuz okuyun. (Bilekliğin tuşu sunucu kapanınca telefona geçmez, okuma başarısız olur; bunu demo olarak denemeyin.)
- **Asla söyleme:** "Telefon tek başına da aynı güvenlikte okuyor." / "Her cihazda çalışır." (Görsel dil modeli ekran kartlı bilgisayar istiyor.)

#### D5 · Kadraj koçu nasıl çalışıyor? ★ · Sahip: Ö2
- **Soru:** "Görmeyen biri kutuyu bilekteki kameraya nasıl hedefleyecek? Kadraj koçunun algoritmasını anlatın."
- **Güçlü cevap:** "Görme engelli kullanıcıların çektiği fotoğraflarda en sık kusur uygunsuz kadraj (%55,6; Chiu vd., 2020); sesli kadraj yardımının fotoğrafı iyileştirdiği de gösterilmiş (Jayant vd., 2011). Koçumuz OCR'nin kelime kutularına bakıyor: güveni düşük ya da tek harfli kutuları atıyor, sonra görüntünün kenarına değen kutuları sayıyor; kenar şeridinde yarım kalmış harf izi de 'kesik' sayılıyor. İki karşı kenar kesikse 'uzaklaştır', tek kenar kesikse 'o yöne çevir', hiç kesik yoksa ve yazı görüntüye göre çok küçükse 'yaklaştır' diyor, yoksa susuyor. Hesaplamalı deneyde kesik yazıda doğru yön 2.885/3.000 (%96,2), tam kadrajda gereksiz ipucu 0/600. Kalan 115'in 64'ünde koç sustu. 51'inde yanlış yön söyledi; hepsi yazının iki yandan kesik olduğu karelerdi, 'uzaklaş' yerine tek yön dedi. Tek kenardan kesik yazıda yanlış yön hiç çıkmadı."
- **Gösterilecek kanıt:** R-H2; S-EKRAN'da kesik bir fotoğraf ve kutuları; S-PoC ile canlı "biraz sola çevir" demosu (USB'li düzenekte yalnız `rehber_masa.py` ile açılınca söyler).
- **Asla söyleme:** "Kamera nesneyi tanıyıp takip ediyor." / "Yapay zekâ kadrajı ayarlıyor."

#### D6 · Tek motorla sağı solu nasıl ayırt ediyorsunuz? ★ · Sahip: Ö1
- **Soru:** "Titreşim sözlüğünüz nasıl çalışıyor? Tek motorla 'sağ' ve 'sol' nasıl anlaşılır? Kaç kişi doğru anladı?"
- **Güçlü cevap:** "Şiddete değil ritme güveniyoruz; bilekte en iyi ayırt edilen parametre zamansal desen, en zoru şiddet (Lee & Starner, 2010). Kısa vuruş 70 ms, uzun 260 ms; ikisinin arasındaki belirsiz süreleri hiç kullanmıyoruz. Örneğin 'sol' iki hızlı kısa vuruş, 'sağ' kısa-ara-uzun; 'sağ' asla uzunla başlamıyor, çünkü 'dur' tek uzun vuruş ve karışırdı. Her desen çiftinin ne kadar ayırt edilebilir olduğunu vuruş sayısı ve kısa/uzun farkından hesaplayan bir model yazdık: eski sözlükte bu modele göre 55 çift karışıyordu, yenisinde 0, ve yeni bir desen eskisine karışırsa otomatik test kırılıyor. Gerçek insanlarda tanıma oranı: ⟦Deney E sonucu⟧."
- **Gösterilecek kanıt:** S-RİTİM ve canlı titreşim (jüri bileğine taksın); R-D (Deney E karışıklık matrisi).
- **Asla söyleme:** "Herkes ilk seferde anlıyor." / Model sonucunu (55 → 0) insan deneyi gibi sunmak.

#### D7 · ERM mi, LRA mı? · Sahip: Ö1
- **Soru:** "Titreşim için ERM mi, LRA mı kullandınız? Farkı ne?"
- **Güçlü cevap:** "ERM, mili üzerinde dengesiz bir ağırlık döndüren küçük bir motor; ucuz ve sürmesi kolay, ama yavaş başlayıp duruyor ve şiddetiyle frekansı birlikte değişiyor. LRA bir yay üzerindeki kütleyi kendi rezonans frekansında titreştiriyor; daha hızlı başlayıp duruyor, daha net vuruş veriyor ama özel sürücü istiyor. 1. prototipte ERM kullandık; sözlüğü şiddete değil ritme dayandırmamızın bir nedeni de ERM'de şiddetin güvenilir olmaması. Giyilebilir gövde için LRA planlıyoruz. Literatür de bilekte daha çok motorun her zaman daha iyi olmadığını gösteriyor (Hong vd., 2017)."
- **Gösterilecek kanıt:** S-PoC'deki motor; S-ŞEMA.
- **Asla söyleme:** "LRA her zaman daha iyi."

#### D8 · Tamburdan neden sabit kameraya geçtiniz? ★ · Sahip: Ö1
- **Soru:** "Dönen kamera tamburu özgün fikrinizdi. Yeni gövdede neden sabit kameraya döndünüz?"
- **Güçlü cevap:** "1. prototipte kamera mikro servoyla ±45° dönen bir tamburun içinde; yerdeki cam parçalarını ararken farklı açılardan bakıyor, düz okumada yerinde duruyor. Ara gövdede aynı tamburu, kullanılmayan kamerayı içeri çevirsin diye de tasarladık. Gövdeyi inceltince kendi çakışma testimiz, tamburu döndüren step motorun kabukla 33,8 mm³ çakıştığını ve 0,45 mm dışarı taştığını gösterdi. Hareketli parça arıza riski, ses ve kalınlık da getiriyordu; tamburun 45° dönme süresi ve sesi: ⟦Deney B sonucu⟧. Bu yüzden 2. kuşakta sabit kamera, parmakla hissedilen sürgülü mahremiyet kapağı ve kapağın kapalı olduğunu algılayan Hall algılayıcı kullandık."
- **Gösterilecek kanıt:** S-YİNELEME (tamburlu kasa, çakışma kesiti, 2. kuşak maketi).
- **Asla söyleme:** "Tambur başarısız oldu." (Bu bilinçli bir yinelemedir.) / "Tambur dünyada ilk."

#### D9 · Kör kullanıcı kameranın kapalı olduğunu nereden bilir? · Sahip: Ö1
- **Soru:** "Mahremiyet kapağı nasıl çalışıyor? Görmeyen biri kameranın kapalı olduğunu nasıl anlar?"
- **Güçlü cevap:** "Kapak kapalıyken kabartmalı bir çubuk tam kamera penceresinin üstüne geliyor; kullanıcı parmağıyla dokunup kameranın kapalı olduğunu kimseye sormadan anlıyor. Kapakta küçük bir mıknatıs var; Hall algılayıcı manyetik alanı algılıyor, böylece yazılım da kapağın durumunu biliyor. Giyilebilir gövde şimdilik CAD ve maket aşamasında, yani kapak kapalıyken okuma istenirse uyarı vermesi bir tasarım hedefi. 1. prototipte böyle bir kapak yok; orada kamera kapaktan dışarı bakıyor, fotoğraf yalnız kullanıcı istediğinde gönderiliyor."
- **Gösterilecek kanıt:** S-YİNELEME'deki 2. kuşak maketi (jüri kapağı kendi kaydırsın). 1. prototipte kameranın kapandığını söylemeyin: kapanmaz.
- **Asla söyleme:** "Kamera hiçbir zaman açılmaz." / Maket aşamasındaki özelliği çalışıyor gibi anlatmak.

#### D10 · Pil kaç saat gidiyor? · Sahip: Ö1
- **Soru:** "Pil ömrü ne kadar? Nasıl ölçtünüz?"
- **Güçlü cevap:** "1. prototipte 400 mAh Li-Po var. Pil süresini hesapla tahmin etmek yerine ölçtük: USB akım ölçerle tipik kullanım döngüsünün akım profilini kaydettik ve pili tam boşalttık: ⟦Deney B sonucu: pil süresi⟧. En çok akımı ⟦Deney B sonucu: en çok akım çeken aşama⟧ çekti. Giyilebilir gövdenin pil süresi ise yalnız hedef, ölçmedik."
- **Gösterilecek kanıt:** R-B (akım profili grafiği); S-PoC.
- **Asla söyleme:** Ölçmediğiniz bir süre, özellikle giyilebilir gövde için "72 saat gidiyor".

#### D11 · Li-Po bilekte ısınırsa? · Sahip: Ö1
- **Soru:** "Bilekte lityum pil var. Isınırsa, şişerse ne olacak? Standa nasıl getirdiniz?"
- **Güçlü cevap:** "Li-Po hafif ve ince ama delinir ya da yanlış şarj edilirse ısınabilir. Bu yüzden şarj akımını düşük ayarlı başlatıyoruz ve ilk şarjda akımı ölçerek doğruluyoruz; şarj sırasında pil anahtarı kapalı ve cihaz bilekte takılı değil. 30 dakikalık çalışmada kasa yüzey sıcaklığını ölçtük: ⟦Deney B sonucu: sıcaklık⟧. Sergide yanıcı malzeme kuralı nedeniyle Bölge Koordinatörlüğüne yazılı sorduk: ⟦Bölge Koordinatörlüğünün cevabı⟧; izin yoksa pil standa hiç gelmiyor, cihaz dizüstünden USB kablosuyla besleniyor. İzin olsa da standda şarj yok." [Cevap gelmediyse: "Yazılı izin almadık, bu yüzden pil getirmedik."]
- **Gösterilecek kanıt:** R-B; standdaki kablolu besleme ve koordinatörlüğün yazılı cevabı.
- **Asla söyleme:** "Li-Po'da risk yok." / Ölçmediğiniz bir sıcaklık.

#### D12 · Tuşa bastıktan sonra ne kadar sürede konuşuyor? · Sahip: Ö1 (yedek Ö2)
- **Soru:** "Okuma ne kadar sürüyor? Kullanıcı beklerken ne oluyor?"
- **Güçlü cevap:** "Tuşa basıştan ilk sese kadar geçen süreyi her koşulda 20 kez ölçtük: ⟦Deney B sonucu: gecikme medyanı ve aralığı⟧. Sürenin büyük kısmı fotoğrafın gönderilmesi ve okunması. Beklerken kullanıcı sessizlikte kalmasın diye hafif bir 'çalışıyorum' titreşimi ve ara ipuçları veriyoruz. Bilgisayardaki ön işlemeyi 142,13 ms'den 21,95 ms'ye indirmiştik, ama uçtan uca süreyi ancak gerçek cihazda söyleyebiliriz."
- **Gösterilecek kanıt:** R-B; S-PoC ile canlı okuma (jüri kronometre tutabilir).
- **Asla söyleme:** "Anında okuyor."

#### D13 · Karanlıkta, parlak ambalajda ne oluyor? · Sahip: Ö2
- **Soru:** "Kötü bir fotoğraf çekilirse (karanlık, parlama, bulanık) ne oluyor?"
- **Güçlü cevap:** "Fotoğraf OCR'ye gitmeden önce hızlı bir ön kontrolden geçiyor: çok karanlık mı, lens kapalı mı, bulanık mı, parlama var mı. Sorun varsa OCR'yi boşuna çalıştırmadan Türkçe öneri veriyor; örneğin 'Parlamayı azaltmak için bileğini hafif eğip tekrar dene' ya da 'Bileğini bir saniye sabit tutup tekrar dene'. Dürüst sınır: 1. prototipin flaşı yok, çok karanlıkta okuyamıyor. Bu yüzden Deney A'da yaklaşık 50 lükslük loş koşulu ayrıca ölçtük: ⟦Deney A sonucu: loş koşul⟧."
- **Gösterilecek kanıt:** R-A ısı haritası (ışık × açı); S-SEPET'teki parlak kutu.
- **Asla söyleme:** "Her ışıkta okuyor."

#### D14 · Beden tarağı nasıl çalışıyor? · Sahip: Ö1
- **Soru:** "Neden 7 beden? Görmeyen biri bedenini nasıl seçecek?"
- **Güçlü cevap:** "Bilekliğin alt yüzü bilek sırtının kavisine uymazsa basınç bir çizgide toplanıyor. Aynı çevredeki iki bileğin biri yuvarlak, biri basık olabiliyor; bu yüzden bedeni çevreye değil sırt eğriliğine göre seçiyoruz: 2 çocuk ve 5 yetişkin, toplam 7 beden. Beden tarağı 7 kavisli plaka: plakayı bilek sırtına enine bastırıyorsunuz; ortadan basıp sallanıyorsa bir küçük, kenarları batıp ortası boşta kalıyorsa bir büyük beden, tam oturuyorsa beden o. Plakalar kabartma nokta sayısıyla, çocuk bedenleri kabartma çizgiyle tanınıyor. Modelde çocuk bileklerinde yalnız yetişkin bedenlerle 30 bileğin 16'sı eşiğin altındaydı; iki çocuk bedeni eklenince 27'si."
- **Gösterilecek kanıt:** S-TARAK (jüri kendi bileğinde denesin); R-H3.
- **Asla söyleme:** "Herkese mükemmel oturur." / Model sonucunu ölçüm gibi sunmak.

#### D15 · Testleriniz kullanıcı için ne değiştirdi? · Sahip: Ö2
- **Soru:** "Yüzlerce testiniz geçmiş. Bu, kullanıcı için ne anlama geliyor?"
- **Güçlü cevap:** "Testler kanıt değil, araç; ama kullanıcıyı koruyan hataları yakaladılar. Örneğin modelin kilogram fiyatını ürünün fiyatı sanması ölçümde yakalandı; düzeltilmeseydi kullanıcı yanlış fiyat duyacaktı. Titreşim sözlüğüne eklenen yeni bir desen eskisine karışırsa test kırılıyor. Son tam kontrolde bütün otomatik testler geçti [sayıyı provadan önce kendi çalıştırdığınız kontrolün çıktısından yazın]; ama bu 'kod beklenen girdide çalışıyor' demek, 'kullanıcı başarılı' demek değil."
- **Gösterilecek kanıt:** R-YG.
- **Asla söyleme:** "Testler geçti, demek ki cihaz çalışıyor."

#### D16 · Kasayı nasıl ürettiniz? Neden PETG? · Sahip: Ö1
- **Soru:** "Kasayı kim tasarladı, nasıl basıldı? Neden bu malzeme?"
- **Güçlü cevap:** "Kasayı [kim] CAD'de tasarladı; 12 parçanın hepsi kapalı STL olarak dışa aktarıldı ve dilimleyiciden geçirildi. Dilimleyicinin tahmini tek tabla için 52,55 g PETG ve 6 sa 29 dk; gerçek baskıda ⟦Deney B sonucu: gerçek baskı süresi ve kütle⟧ oldu. PETG'yi PLA'ya göre daha dayanıklı olduğu ve bilekte ya da güneşte ısınınca daha geç yumuşadığı için seçtik. Toleransları önce küçük bir deneme tablasında denedik (dilimleyiciye göre 4,1 g, 37 dk) [denediyseniz]."
- **Gösterilecek kanıt:** S-PoC kasası; S-YİNELEME; dilimleyici ekran görüntüsü.
- **Asla söyleme:** Dilimleyici tahminini gerçek baskı ölçümü gibi söylemek.

#### D17 · Sayının bir kısmı fotoğrafın dışında kalırsa? ★ · Sahip: Ö2
- **Soru:** "İki okuyucu aynı fotoğrafa bakıyor. Fiyatın ilk rakamı karenin dışında kalırsa ikisi de aynı yanlışı okumaz mı?"
- **Güçlü cevap:** "Evet, okur; bu, çift okuyucunun kör noktasıydı. Yarışmadan önceki denetimde bulundu: yapay kesik karelerde '48,75' yerine '8,75' söyleniyordu. Şimdi karenin kenarına değen sayı onaylanmamış sayılıyor; cihaz onu söylemek yerine bileği ne yana çevireceğinizi söylüyor. Sonradan çizilen 167 kesik karede yanlış söylenen kare 81'den 3'e indi; kalan üçü fiyat, tarih ya da doz değildi. Bu karelerin bir bölümü kuralı düzeltmek için de kullanıldı. İkinci okuyucunun hiç göremediği sayıyı kural da yakalayamaz. Gerçek fotoğrafla henüz ölçmedik; Deney A'daki kodda bu kural yok."
- **Gösterilecek kanıt:** Stantta kutuyu yana kaydırıp fiyatın yarısını kareden çıkarın; "bileğini biraz sola çevir" duyulur. Kod: `services/ocr/cut_frame.py`.
- **Asla söyleme:** "Artık hiç yanlış sayı söylemez." / "Bunu gerçek fotoğraflarda denedik."

### E) Güvenlik, etik, KVKK ve tıbbi sorumluluk

#### E1 · Cihaz yanlış doz söylerse sorumluluk kimde? ★ · Sahip: Ö3 (yedek Ö2)
- **Soru:** "Cihaz yanlış bir doz söylerse ve kullanıcı zarar görürse sorumluluk kimde?"
- **Güçlü cevap:** "REHBER ilaç kararı vermiyor; yalnız kutudaki yazıyı okuyor. Tıbbi cihaz olarak da sunmuyoruz. Yanlışın önüne geçmek için dozu asla tahmin etmiyoruz: iki okuyucu aynı değeri okumazsa cihaz susuyor. Ama riski sıfır diye değil, ölçülü sunuyoruz: hesaplamalı deneyde 67.500 yanlış model okumasından 10'u geçti; gerçek fotoğraflarda ⟦Deney A sonucu⟧. Kullanım kılavuzunda ilaç kararından önce eczacıya ya da prospektüse danışılması gerektiğini yazıyoruz; çocuk profilinde doz söylendikten sonra cihaz 'Bir büyüğüne de sor' diyor. Ürünleşirse hukuki sorumluluğun ayrıca uzmanla değerlendirilmesi gerekir."
- **Gösterilecek kanıt:** R-H1; R-A; R-SIN.
- **Asla söyleme:** "Sorumluluk kullanıcıda." / "Cihaz hiç yanlış söylemez."

#### E2 · Bu bir tıbbi cihaz mı? · Sahip: Ö3
- **Soru:** "İlaç bilgisi okuyorsunuz. Bu bir tıbbi cihaz değil mi? Ruhsat gerekmez mi?"
- **Güçlü cevap:** "Tıbbi cihaz olarak sunmuyoruz: teşhis, tedavi ya da doz önerisi yapmıyor; basılı yazıyı okuyan bir erişilebilirlik aracı. Ama 'kesinlikle değildir' de demiyoruz. Tıbbi Cihaz Yönetmeliği'nin tanımında 'sakatlığın kompanse edilmesi' de var; sınıfı üreticinin yazdığı kullanım amacına bağlı. Ürünleşirse sınıfını TİTCK'ya sorarız. Bugün elimizdeki, satılmayan bir deneme prototipi. Eski taslaklarda nabız ve oksijen ölçümü de vardı; tıbbi iddia gibi algılanmasın ve ölçemediğimiz bir şeyi iddia etmeyelim diye kapsamdan çıkardık."
- **Gösterilecek kanıt:** Rapordaki Etik bölümü; cihazdaki "Deneme prototipidir" etiketi ve yanındaki kart. Dayanak: [Tıbbi Cihaz Yönetmeliği](https://www.mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.38657.htm), m. 3 (26 Aralık'ta okundu).
- **Asla söyleme:** "Tıbbi cihazdır." / "Tıbbi cihaz değildir, bizi bağlamaz." / "Sağlığınızı izliyor."

#### E3 · Görüntüler nereye gidiyor? KVKK? ★ · Sahip: Ö2
- **Soru:** "Kullanıcının evindeki, ilaç kutusundaki görüntüler nereye gidiyor? Yurt dışındaki bir sunucuya mı?"
- **Güçlü cevap:** "Hayır. Görüntü bileklikten şifreli bağlantıyla kendi okuma sunucumuza gidiyor ve orada kalıyor; OCR da görsel dil modeli de o bilgisayarda çalışıyor. Hiçbir bulut modeline fotoğraf göndermiyoruz. Modele vermeden önce görüntüyü küçültüp piksellerden yeniden kodluyoruz; böylece EXIF içindeki konum, tarih ve cihaz bilgisi siliniyor. Görüntüleri saklamıyoruz. Yüz tanıma varsayılan kapalı; açıldığında yalnız açık rızasıyla kaydedilmiş kişileri tanıyor. Yüz tanıma bileklikte yok, yalnız masa düzeneğinde; yüz şablonu o dizüstünde kalıyor, fotoğraf tutulmuyor, kayıt tek tuşla siliniyor; insanlı deneylerde hiç açılmıyor. İnternete çıkabilen parçalar var: hava durumu, e-posta, takvim, kişiler, ansiklopedi araması, acil durum bildirimi ve konumdan adres bulma. Bunlar varsayılan kapalı ve fotoğraf göndermiyor. Sunucuyu bir kurum işletirse KVKK'ya uygun aydınlatma metni ve açık rıza akışı gerekir."
- **Gösterilecek kanıt:** S-EKRAN'da internet kapalıyken yapılan okuma ve EXIF'i silinmiş görüntünün bilgileri; S-ŞEMA veri akışı.
- **Asla söyleme:** "Hiç veri işlemiyoruz." / "KVKK bizi ilgilendirmez." / "Yüz tanıma yapmıyoruz." (Masa prototipinde isteğe bağlı olarak var.)

#### E4 · Kadraja başkaları girerse? · Sahip: Ö2
- **Soru:** "Bilekteki kamera etraftaki insanları da çekmez mi?"
- **Güçlü cevap:** "Okuma, tuşa basınca tek kareyle yapılıyor; sürekli video kaydı yok. Kullanıcı tuş menüsünden 'canlı bakış'ı açarsa yaklaşık saniyede bir kare gidiyor, en çok 10 dakika sürüyor ve hiçbir kare saklanmıyor. Elde tutulan nesneye yakın mesafeden bakıyor ve görüntüleri saklamıyoruz. Yüz tanıma varsayılan kapalı; açık olsa bile kadraja giren, kayıtlı olmayan birine ad koymuyor, yalnız 'tanımadığım biri' diyor ve onun yüzünden hiçbir şey kaydetmiyor. 1. prototipte kamerayı örten bir parça yok; bu eksiği gördük ve giyilebilir gövdenin tasarımına elle hissedilen sürgülü bir kapak koyduk. Kapak, çevredekilerin 'beni mi çekiyor?' kaygısına da görünür bir cevap."
- **Gösterilecek kanıt:** S-YİNELEME'deki kapaklı maket.
- **Asla söyleme:** "Kimseyi çekmez." (Kadraja biri girebilir; önemli olan saklanmaması ve sürekli kayıt olmaması.)

#### E5 · Etik izinleriniz nerede? · Sahip: Ö3
- **Soru:** "İnsanlarla çalıştınız mı? İzinleriniz nerede? 18 yaş altı katılımcı var mı?"
- **Güçlü cevap:** "Raporun dayandığı deneylerde insan katılımcı yok; hesaplamalı deneyler ve Deney A, B, C nesnelerle yapıldı. İnsanlı çalışmalar, yani görüşmeler ve Deney D ile E için [MEB Araştırma Uygulama İzni ve/veya kurum izni] aldık: ⟦izin belgesinin tarihi ve sayısı⟧. Her katılımcıdan imzalı gönüllü katılım formu, 18 yaş altındakilerden veli onamı aldık; görme engelli katılımcılara formu sesli okuyup erişilebilir biçimde verdik. İzin gelmeden tek bir veri toplamadık."
- **Gösterilecek kanıt:** R-ETİK; izin belgesi; boş onam formu örneği.
- **Asla söyleme:** "Arkadaşlarımızla denedik, izin gerekmiyordu." / İzin gelmeden yapılan bir denemeyi saklamak ya da sunmak.

#### E6 · Katılımcılara karşı etik davrandınız mı? · Sahip: Ö3
- **Soru:** "Görme engelli bireyleri deneye katmak etik mi? Onlar için ne yaptınız?"
- **Güçlü cevap:** "Katılım tamamen gönüllü; kişi istediği an, nedenini söylemeden çıkabiliyor. Ad yerine kod kullanıyoruz; ses kaydı yalnız ayrı izinle alınıyor, video çekmiyoruz. Katılımcı verisini hiçbir yapay zekâ aracına girmiyoruz. Çalışmayı güvenli, engelsiz bir odada yapıyoruz ve sonuçları katılımcılara erişilebilir bir sesli özetle paylaşmayı planlıyoruz."
- **Gösterilecek kanıt:** R-ETİK; onam formu.
- **Asla söyleme:** "Onlara yardım ettik." / Katılımcıları "denek" diye anmak.

#### E7 · Cihaz "karşıya geçebilirsin" der mi? · Sahip: Ö2
- **Soru:** "Yapay zekâ modeli 'yol boş, geçebilirsin' derse ne olur?"
- **Güçlü cevap:** "Cihaz bunu söylemez. Sunucuda kurallı (deterministik) bir güvenlik süzgeci, 'geçebilirsin', 'yol boş', 'engel yok' gibi izin veren ya da yokluk bildiren cümleleri siliyor. Yerine 'Kamerada araç seçemedim ama kamera her yönü göremez' ve 'Geçmeden önce trafiği kulağınla da kontrol et' gibi cümleler koyuyor. REHBER baston ya da rehber köpeğin yerine geçmez; engel uyarısı benzetimimiz de bunu gösterdi. Yolda açılan kamera kırmızı ışığı görürse söylüyor; yeşili hiç söylemiyor, çünkü yanlış bir 'yeşil' insanı yola çıkarır."
- **Gösterilecek kanıt:** S-EKRAN'da süzgeçten önceki ve sonraki cümle örneği.
- **Asla söyleme:** "Model güvenli, böyle bir şey demez."

#### E8 · Standartlara uygun mu? CE ya da IP belgesi var mı? · Sahip: Ö1 (yedek Ö3)
- **Soru:** "Bu cihaz ilgili standartlara uygun mu? Suya dayanıklı mı, CE'si var mı?"
- **Güçlü cevap:** "Belgesi yok ve uygun olduğunu iddia etmiyoruz. Masa başında bir denetim yaptık: çizimi ve yazılımı su, pil, dokunma sıcaklığı, telsiz ve kişisel veri kurallarıyla tek tek karşılaştırdık, uymayan yerleri de yazdık. Ama hiçbir standart deneyi yapılmadı. Bu yüzden 'IP67' ya da 'CE'li' demiyoruz. Cihaz satılmayan bir deneme prototipi; üstündeki etiket ve yanındaki kart da bunu söylüyor. Ürüne dönüşürse deneyleri yetkili bir laboratuvarda yaptırmak gerekir."
- **Gösterilecek kanıt:** [Masa başı denetim tablosu](../verification/STANDARTLAR.md) (26 Aralık; yapay zekâ oturumu hazırladı, anlatacak öğrenci önce okumalı); cihazdaki "Deneme prototipidir" etiketi ve yanındaki kart.
- **Asla söyleme:** "Standartlara uygun." / "IP67." / "Sertifikalı parça kullandık, cihaz da sertifikalı sayılır."

### F) Maliyet, pazar ve rakipler

#### F1 · Cihaz kaça mal oluyor? ★ · Sahip: Ö3
- **Soru:** "Bu cihazın maliyeti ne?"
- **Güçlü cevap:** "1. prototipin cihaz maliyeti 3.737,93 TL: 3.287,93 TL parça ve 450 TL kargo. Lehim, alet ve sarf malzemeyle birlikte 7.201,41 TL. Fiyatlar 23–26 Kasım 2026'da mağazalardan canlı alındı ve 23 Kasım'da 59 kalemin 59'u stoktaydı. Gerçek sipariş toplamımız ⟦gerçek fatura toplamı⟧. Bu parça maliyeti; satış fiyatı değil."
- **Gösterilecek kanıt:** R-MAL; EK BELGELER'deki tam malzeme listesi ve faturalar.
- **Asla söyleme:** "Cihazın fiyatı 3.737,93 TL." / "Bu fiyata satılabilir."

#### F2 · Ticari cihazla karşılaştırmak adil mi? ★ · Sahip: Ö3
- **Soru:** "Kendi parça maliyetinizi 4.250 dolarlık ticari cihazla karşılaştırmak adil mi?"
- **Güçlü cevap:** "Adil olmaz ve biz öyle karşılaştırmıyoruz. 4.250 $, ticari bir giyilebilir okuyucunun Temmuz 2024 satış fiyatı (Seiple vd., 2025); içinde araştırma-geliştirme, belgelendirme, garanti, destek, dağıtım, vergi ve kâr var. Bizim sayımız yalnız bir prototipin parça maliyeti. Doğru karşılaştırma için 100 adetlik üretimde birim maliyeti ayrı hesaplıyoruz ve yetenekleri de yan yana koyuyoruz; o cihaz bizim giyilebilir cihazda henüz yapmadığımız işleri de yapıyor; örneğin yüz tanıma bizde yalnız masa prototipinde ve isteğe bağlı."
- **Gösterilecek kanıt:** R-MAL ("parça maliyeti" ve "satış fiyatı" ayrı etiketli); R-LİT rakip tablosu.
- **Asla söyleme:** "X kat daha ucuzuz."

#### F3 · 100 adet üretimde birim maliyet nasıl hesaplanır? · Sahip: Ö3
- **Soru:** "100 adet üretseniz bir cihaz kaça mal olur? Nasıl hesaplarsınız?"
- **Güçlü cevap:** "Birim maliyet, 100 adetlik parça alımının 100'e bölümüne kasa üretimi, montaj işçiliği, test ve kalite kontrol, ambalaj ve kılavuz, fire payı ve sabit giderlerin 100'e bölünmüş payı eklenerek bulunur. Sabit giderler test düzeneği, aletler, uygunluk testleri ve belgelendirme gibi kalemler. Toplu alımda bazı parçalar ucuzlar, ama prototipte hiç olmayan işçilik ve uygunluk testi eklenir; bu yüzden birim maliyet parça maliyetinden düşük çıkacak diye varsayamayız. Satış fiyatı ise bunun da üstüne garanti ve servis, dağıtım, KDV ve sürdürülebilirlik payı eklenerek bulunur. 100 adet için teklif almadık, bu yüzden sayı vermiyoruz. Sabit giderin etkisini kendi hesabımızda görüyoruz: tek kartlı saat tasarımımızın tek adedi yaklaşık 39.000 TL, beşi birlikte yapılırsa saat başına yaklaşık 16.100 TL çıkıyor. İkisi de hesap; saat yapılmadı."
- **Gösterilecek kanıt:** R-MAL; tek ve beş adet hesabı ([dayanak](../../hardware/v14-anakart/README.md#bedel): kart ve dizgi fiyatı siteden okundu, satıcı payı tahmin). 100 adetlik tablo yapılırsa o da gösterilir (iskelet aşağıda).
- **Asla söyleme:** "100 adette maliyet yarıya iner" (hesaplamadan). / Birim maliyeti satış fiyatı gibi söylemek.

  Hesap iskeleti (tabloyu bu kalemlerle hazırlayın):

  | Kalem | Nasıl bulunur |
  |---|---|
  | Parça (birim) | 100 adetlik teklif ya da toplu fiyat ÷ 100 |
  | Kasa | Baskı süresi × makine saat maliyeti + malzeme (ya da kalıplama teklifi) |
  | Montaj | Ölçülen montaj süresi (dk) × saat ücreti ÷ 60 |
  | Test ve kalite kontrol | Cihaz başına test süresi × saat ücreti |
  | Ambalaj, erişilebilir kılavuz | Teklif |
  | Fire | (Parça + kasa) × fire oranı |
  | Sabit giderler | (Test düzeneği + aletler + uygunluk testleri ve belgelendirme) ÷ 100 |
  | **Birim maliyet** | Toplam |
  | Satış fiyatına geçiş | + garanti/servis + dağıtım + KDV + sürdürülebilirlik payı |

#### F4 · Pazarınız kim? Ücretsiz uygulamalar varken neden alınsın? · Sahip: Ö3
- **Soru:** "Ücretsiz telefon uygulamaları varken bu cihazı kim alır?"
- **Güçlü cevap:** "Ücretsiz uygulamalar telefonu rahat kullanan biri için gerçekten iyi; onların yerini almak istemiyoruz. Bizim kullanıcımız elleri doluyken okumak isteyen ve kritik sayıda yanlış duymak istemeyen kişi. Cihaz telefonu tamamlıyor: telefon cepte kalıyor; sunucu yokken uygulaması açılıp yedek okuyucu olarak kullanılabiliyor. Dağıtımı tek tek satış yerine dernekler ve belediyelerin engelli birimleri üzerinden düşünüyoruz."
- **Gösterilecek kanıt:** R-LİT rakip tablosu.
- **Asla söyleme:** "Rakiplerin hepsi kötü." / Ölçmediğimiz rakipler hakkında doğruluk iddiası.

#### F5 · Bu özgün mü? Benzeri var mı? · Sahip: Ö3
- **Soru:** "Benzer cihazlar, patentler, önceki TÜBİTAK projeleri var. Sizin özgünlüğünüz ne?"
- **Güçlü cevap:** "Bilekte titreşimle yön veren bir ABD patenti var (US 12,203,770 B1, yönelime göre titreşim deseni); onu atıf olarak gösteriyoruz. Farkımız Türkçe OCR, kritik sayıda çift okuyucu, kelime kutularından kadraj koçu, mahremiyet kapağı ve iki tuşlu arayüzün birlikte olması. Önceki 2204 projelerinde akıllı gözlük (OCR yok), dokunsal harita, Braille forma etiketi ve yön tarifi uygulaması gördük; hiçbiri bilekte OCR ve kritik sayı doğrulaması yapmıyor. Google Patents'te bir ön tarama yaptık: görme engelliler için bileklik, giyilebilir okuyucu ve birden çok yazı tanıma motorunu karşılaştıran belgeler var. Resmî bir tarama yapmadık; bu yüzden 'ilk' demiyoruz."
- **Gösterilecek kanıt:** R-LİT (patent ve önceki projeler).
- **Asla söyleme:** "Dünyada ilk." / "Hiç benzeri yok."
- **Ön tarama kaydı (26 Aralık 2026, yapay zekâ oturumu).** Google Patents'te yalnız **başlıklar** okundu; site kısa sürede kapandığı için özet ve istemler okunamadı. TÜRKPATENT ve Espacenet'e bakılmadı. Bu cevabı vermeden önce Ö3 "önce okunacak" belgeleri açıp okur.

  | Sorgu | Sonuç sayısı |
  |---|:-:|
  | `(wrist OR wristband) camera (OCR OR "text recognition") (blind OR "visually impaired") (speech OR audio)` | 314 |
  | `"visually impaired" (watch OR wrist) camera OCR "text to speech"` | 105 |
  | `"visually impaired" (expiration date) OCR smartphone audio medicine package` | 83 |
  | `"plurality of OCR engines" (confidence OR voting) mismatch` | 167 |
  | `"visually impaired" OCR (text OR document) "partially" "edge of the image" (instruct OR prompt) move camera` | 54 |
  | `görme engelli bileklik kamera` | 6 |
  | `görme engelli okuma cihazı kamera ses` | 11 |

  **Önce okunacak:** KR20260056631A (görme engelliler için bileklik; başlığı bize en yakın olan) · US9095423B2 (gözlük kamerasında başarısız deneme bildirimi; kadraj koçuna yakın olabilir) · WO2021116760A1 (giyilebilir, seçerek yazı okuma) · US10176392B2 ve US5889897A (yazı tanıma ve hata denetimi) · TR2021019942A2 (giyilebilir görüntü algılama) · TR202101347A1 (sesli okuma cihazı) · TR2024003728A2 (akıllı gözlük).

#### F6 · Bu cihaz da terk edilmez mi? · Sahip: Ö3
- **Soru:** "Görme engelliler için yapılan birçok ürün piyasadan kalktı ya da çekmecede kaldı. Sizinki neden farklı olsun?"
- **Güçlü cevap:** "Yardımcı cihazların %29,3'ü tamamen terk ediliyor ve bununla ilişkili etkenlerden biri kullanıcı görüşünün seçimde dikkate alınmaması (Phillips & Zhao, 1993). Bu yüzden ihtiyaç görüşmeleri ve pilotla ilerliyoruz. Ürün piyasadan kalksa bile kullanıcı cihazını kaybetmesin diye Türkiye'de stokta bulunan hazır modüller, açık tasarım, yerel çalışan açık modeller ve aboneliksiz bir düzen seçtik; bozulursa yerelde onarılabilir. Garanti veremeyiz, ama terk nedenlerini bilerek tasarlıyoruz."
- **Gösterilecek kanıt:** R-LİT; EK BELGELER'deki malzeme listesi (stok durumu).
- **Asla söyleme:** "Bizimki asla terk edilmez."

#### F7 · Sunucunun maliyeti ne, kim çalıştıracak? · Sahip: Ö2
- **Soru:** "'Abonelik yok' diyorsunuz ama yapay zekâ modeli pahalı bir bilgisayar istiyor. Onu kim alacak, kim çalıştıracak?"
- **Güçlü cevap:** "İstek başına ücret yok, çünkü model kendi bilgisayarımızda çalışıyor. Ama bedelsiz değil: model yaklaşık 6,6 GB yer tutuyor ve kullanılabilir hız için 8 GB bellekli bir ekran kartı istiyor. Bu bilgisayar 3.737,93 TL'lik cihaz maliyetine dahil değil ve bunu raporda yazdık. Ekran kartı olmadan da OCR yolu çalışıyor; o zaman kritik sayıları iki OCR okumasının uyuşması denetliyor. Bir bilgisayarı kaç kişinin paylaşabileceğini ölçmedik. Bir dernek ya da belediyenin ortak sunucu işletmesi bir seçenek; bu, yaygınlaştırmanın açık sorunu."
- **Gösterilecek kanıt:** R-SIN (vii. madde); standda dizüstünün kendisi.
- **Asla söyleme:** "Hiç maliyeti yok." / "Her bilgisayarda çalışır." / Ölçmediğiniz elektrik ya da kullanıcı sayısı.

#### F8 · Bu cihaz saat boyutunda yapılabilir mi, kaça mal olur? · Sahip: Ö3 (yedek Ö1)
- **Soru:** "Gösterdiğiniz prototip kalın. Günlük takılabilecek bir saat yapsanız kaça çıkar?"
- **Güçlü cevap:** "Hazır modüllerle bir saat tasarladık; henüz yapmadık. Yaklaşık 59 × 40 mm, 14 mm kalınlıkta (kamerada 20 mm) ve suya dayanıklı olacak biçimde. Tek adet için hesabımız 10.051 TL; bütün kalemler en pahalı çıkarsa 14.968 TL. KDV, kargo, ücretli montaj, şarj istasyonu ve yüzde yirmi beklenmedik gider bunun içinde. İşçilik ve baskı için teklif almadık, onlar tahmin. Okumayı yapan bilgisayar bu tutarda yok; işlemci kartını satan mağaza da en az 100 dolarlık sepet istiyor. Su dayanımı da bir hedef, deneyini yapmadık."
- **Gösterilecek kanıt:** EK BELGELER'deki parça ve fiyat listesi; "sonraki tasarım: üretilmedi, ölçülmedi" etiketiyle çizim.
- **"Yanınızdaki çizim ne? Neden onu getirmediniz?" denirse:** "Çalışan cihazımız bu: 1. prototip. Çizimdeki, hazır modüllerle kuracağımız sonraki tasarım. Üretmedik, ölçmedik; raporda da öyle yazıyor (Öneriler, 4). Rapordaki bulguların hiçbiri ona ait değil. İşlemci kartının teslimi 3–4 hafta sürüyor; önce elimizdeki prototipi ölçmeyi seçtik." [Son cümleyi yalnız gerçekten öyleyse söyleyin.]
- **Asla söyleme:** "15.000 TL'ye satarız." / "Saatimiz su geçirmez." / Yapılmış gibi anlatmak. / Çizimi çalışan cihazdan önce göstermek.

### G) Sınırlılıklar ve olumsuz sonuçlar

#### G1 · "Yaklaş" ipucu neden %13,8? ★ · Sahip: Ö2
- **Soru:** "Kadraj koçu çok küçük yazıda yalnız %13,8 doğru. Bu başarısızlık değil mi?"
- **Güçlü cevap:** "Evet, bu en zayıf sonucumuz ve saklamadık: çok küçük yazıda doğru 'yaklaş' ipucu 600'de 83, yani %13,8 (hesaplamalı deney). Nedeni algoritmanın kendisi: koç OCR'nin bulduğu kelime kutularına bakıyor; yazı çok küçükse OCR hiç kelime bulamıyor ve koçun bakacağı kutu kalmıyor. Bu ölçümden sonra, kelime bulunmasa da yazı satırı izini görüntüde arayan bir kural ekledik: ayrı bir görülmemiş tohumda aynı karelerde 'yaklaş' %11,7'den %85,3'e çıktı (35/300 → 256/300), ama yazısız karede yanlış 'yaklaş' da 1/300'den 7/300'e yükseldi. Kural sonradan eklendiği için ana sonucu değiştirmedik, ikisini ayrı yazdık. Gerçek sınırı Deney A'daki punto kartıyla ölçtük: ⟦Deney A sonucu: 10, 15 ve 20 cm'de okunan en küçük punto⟧."
- **Gösterilecek kanıt:** R-H2 ("yaklaş" satırı); S-PUNTO; R-A punto tablosu.
- **Asla söyleme:** "Yaklaş ipucu gerçek kamerada da çalışıyor." (Ölçülmedi.) / "Önemli değil."

#### G2 · Engel uyarısı neden %48,9? ★ · Sahip: Ö1
- **Soru:** "Engel uyarınız hedefin çok altında. Neden projeden çıkarmadınız, neden anlatıyorsunuz?"
- **Güçlü cevap:** "Benzetimde tek bölgeli mesafe algılayıcıyla zamanında uyarı oranı %48,9 çıktı; hedefimiz %95'ti, karşılanmadı. Duvarda %96, göğüs hizasında %88,5 iyiydi; ama baş hizasındaki engelde %11,5, camda %0. Yanlış alarm hiç yoktu. Bu sonuçla 'engel algılar' iddiasını bıraktık: REHBER baston yerine geçmez, bu özellik kapsam dışı ya da en fazla destekleyici. Olumsuz sonucu raporlamak, hangi iddiayı yapmamamız gerektiğini gösterdi."
- **Gösterilecek kanıt:** R-SIN (engel uyarısı tablosu, model).
- **Asla söyleme:** "Engelleri algılıyor." / "Bastona gerek kalmaz."

#### G3 · Her şey simülasyon mu? ★ · Sahip: Ö3 (herkes bilmeli)
- **Soru:** "Sonuçlarınızın çoğu bilgisayarda. Gerçekte ölçtüğünüz bir şey var mı?"
- **Güçlü cevap:** "Başvurudan önceki en güçlü sonuçlarımız hesaplamalıydı: gerçek OCR motoru, ama bilgisayarda üretilmiş görüntüler. Bunu bildiğimiz için fiziksel deneyler planladık. [Yalnız yaptıklarınızı söyleyin:] Deney A gerçek fotoğraflarla çift okuyucu ⟦Deney A sonucu⟧, Deney B tezgâh ölçümleri ⟦Deney B sonucu⟧, Deney C konfor maketi ⟦Deney C sonucu⟧. [Hiçbiri yapılmadıysa: "Hayır. Çalışan bir prototipimiz var, onu size gösterebiliriz; ama ölçülmüş bir fiziksel sonucumuz yok."] Her sayının yanında hesaplamalı, model, plan ya da fiziksel ölçüm olduğunu yazıyoruz."
- **Gösterilecek kanıt:** R-ÖZET (sınıf sütunu); R-A, R-B, R-C.
- **Asla söyleme:** "Hepsini ölçtük."

#### G4 · Geçen 10 hata neydi? · Sahip: Ö2
- **Soru:** "Çift okuyucudan yine de 10 yanlış geçmiş. Bunlar neydi?"
- **Güçlü cevap:** "Hepsi zor görüntülerdeydi; temiz ve orta görüntülerde 45.000'de 0. Türlere göre doz 5/22.500, SKT 1/33.750, fiyat 4/11.250. 10 hatanın tamamı ortak hata ve yalnız 4 etiket alanından geldi: üç etikette iki okuyucu aynı rakamı aynı biçimde karıştırdı (6 sızma), bir etikette ikisi de birim fiyatı fiyat sandı (4 sızma). Ortak hatayı azaltmak için kurallar ekledik, örneğin virgülü kaybolmuş fiyatta iki okuyucunun uyuşmasını yeterli saymıyoruz; ama sıfırlayamayız, bu yüzden sınırlılık olarak yazdık."
- **Gösterilecek kanıt:** R-H1 (zorluk ve tür kırılımı); S-EKRAN'da bir ortak hata örneği.
- **Asla söyleme:** "O hatalar önemsiz."

#### G5 · Güvenliğin bedeli ne? · Sahip: Ö2
- **Soru:** "Doğru değerlerin bir kısmını da söylemiyorsunuz. Bu kullanıcıyı yormaz mı?"
- **Güçlü cevap:** "Evet, güvenliğin bir bedeli var: hesaplamalı deneyde doğru değerlerin %98,4'ü söyleniyor (19.935/20.250), zor görüntüde %97,0. Yani bazen doğru bir değeri de 'doğrulayamadım' diye söylemiyoruz ve kullanıcı yeniden çekmek zorunda kalıyor. Bu bilinçli bir tercih: ilaçta yanlış duymak, bir kez daha çekmekten daha tehlikeli. Kullanıcıyı ne kadar yorduğunu Deney D'deki deneme sayısıyla görüyoruz: ⟦Deney D sonucu⟧."
- **Gösterilecek kanıt:** R-H1 (doğru değer satırı); R-D.
- **Asla söyleme:** "Hiçbir bedeli yok."

#### G6 · 1. prototip büyük ve ağır değil mi? · Sahip: Ö1
- **Soru:** "Bu cihaz bileğe göre çok büyük. Bunu kim takar?"
- **Güçlü cevap:** "Haklısınız, 1. prototip hazır modüllerle yapılmış bir kanıt cihazı; ağırlığını tasarımda yaklaşık 120 g tahmin etmiştik, tartınca ⟦Deney B sonucu: kütle⟧ çıktı ve önkol boyunca 63 mm yer kaplıyor. Amacı fikrin çalıştığını göstermek, her gün takılmak değil. Giyilebilir gövdeyi ayrıca tasarladık: CAD'de 16,9 g (çocuk bedenleri dahil yedi bedende 16,2–17,2 g) ve önkol boyu 35 mm; konfor maketini basıp fantomda ölçtük: ⟦Deney C sonucu⟧."
- **Gösterilecek kanıt:** S-PoC ve S-YİNELEME'deki 2. kuşak maketi yan yana; R-B; R-H3.
- **Asla söyleme:** "Bu son ürün." / 2. kuşak gövdeyi üretilmiş ve takılmış gibi anlatmak.

#### G7 · Gerçek fotoğraf sonucu kötü çıktıysa? · Sahip: Ö3
- **Soru:** "Deney A'nın sonucu hesaplamalı deneyden kötü çıkarsa (ya da çıktıysa) ne yaptınız?"
- **Güçlü cevap:** "Öyle raporlarız; bilimde olumsuz sonuç da sonuçtur. Isı haritasında hangi ışık ve açıda bozulduğuna bakıyoruz: ⟦Deney A sonucu: en zayıf koşul⟧. Bunun tasarıma etkisi açık: o koşul için kadraj ya da ışık uyarısını güçlendirmek. Hesaplamalı ve gerçek sonuç arasındaki fark, sentetik veriyi neden tek başına kullanmamamız gerektiğinin de kanıtı."
- **Gösterilecek kanıt:** R-A ısı haritası; R-SIN.
- **Asla söyleme:** "Deneyi tekrarladık, iyi çıkanı aldık." (Kötü sonucu silmek veri çarpıtmadır.)

### H) Gelecek ve yaygınlaştırma

#### H1 · Bir yıl daha olsa ne yaparsınız? · Sahip: Herkes
- **Soru:** "Projeye bir yıl daha devam etseniz ne yaparsınız?"
- **Güçlü cevap:** "Önce gerçek görme engelli kullanıcılarla evde, birkaç hafta süren bir kullanım çalışması; gerçek hayatta ne kadar ve nasıl kullanıldığını görmek. Teknik olarak üç iş: modelsiz yola, aynı hataları yapmayan farklı bir ikinci okuyucu eklemek, görsel dil modelini ekran kartı istemeyecek kadar küçültmek ve giyilebilir gövdeyi gerçekten üretip bilekte ölçmek."
- **Gösterilecek kanıt:** Rapordaki Öneriler bölümü.
- **Asla söyleme:** "Seri üretime geçeriz." (Planı olmayan büyük vaatler.)

#### H2 · Nasıl yaygınlaştırırsınız? · Sahip: Ö3
- **Soru:** "Bu cihaz ihtiyacı olan kişilere nasıl ulaşır?"
- **Güçlü cevap:** "Açık tasarımla: kasa dosyaları, malzeme listesi ve montaj rehberi paylaşılabilir; parçalar Türkiye'de stokta. Dağıtım ve eğitim için dernekler ve belediyelerin engelli birimleriyle çalışmayı düşünüyoruz. Okulların teknoloji atölyeleri yerel üretim ve onarım yapabilir; böylece bir parça bozulunca cihaz çöpe gitmez."
- **Gösterilecek kanıt:** Montaj rehberi; EK BELGELER'deki malzeme listesi.
- **Asla söyleme:** "Devlet dağıtsın." (Gerekçesiz.) / Henüz görüşmediğiniz bir kurumla anlaşma varmış gibi konuşmak.

#### H3 · Başka nerede kullanılır? · Sahip: Ö2
- **Soru:** "Bu fikir başka hangi alanlara uyarlanabilir?"
- **Güçlü cevap:** "Çift okuyucu fikri yanlış duyulunca zarar veren her sayıya uyar: otobüs hat numarası, kapı numarası, banknot değeri, fatura tutarı. Sistemimiz bunların bir kısmını zaten tanıyor; otobüs hattı doğrulanamazsa 'şoföre de sor' diyor. Okumada zorlanan yaşlılar ve az gören bireyler de aynı cihazı kullanabilir."
- **Gösterilecek kanıt:** S-EKRAN'da banknot ya da hat numarası örneği.
- **Asla söyleme:** "Her şeyi okur."

#### H4 · Neleri kapsam dışı bıraktınız? · Sahip: Ö1
- **Soru:** "Depoda hücresel bağlantı, nabız ölçümü, navigasyon da var. Neden raporda yok?"
- **Güçlü cevap:** "Bu fikirler üzerinde çalıştık ama ölçemediğimiz bir şeyi iddia etmemek için rapordan çıkardık. Bir şeyi ölçülmüş biçimde iyi yapmayı, on şeyi yarım yapmaya tercih ettik."
- **Gösterilecek kanıt:** Proje günlüğü.
- **Asla söyleme:** "Onlar da çalışıyor." (Ölçülmedi.)

#### H5 · Patent ya da ticarileşme düşünüyor musunuz? · Sahip: Ö3
- **Soru:** "Patent başvurusu yapacak mısınız? Ticarileştirmeyi düşünüyor musunuz?"
- **Güçlü cevap:** "Henüz başvuru yapmadık; yalnız bir ön tarama yaptık (F5). Önce Türkiye ve Avrupa patent veritabanlarında resmî tarama gerekiyor. Açık tasarımla yaygınlaştırmak ile patentle korumak arasında bir seçim var; [ekibin kararı ve gerekçesi]."
- **Gösterilecek kanıt:** R-LİT patent tablosu.
- **Asla söyleme:** "Patentimiz var." / "Patent aldık sayılır."

### I) Zor ve tuzak sorular

#### I1 · "Yani cihazınız %100 güvenli mi?" ★ · Sahip: Ö2
- **Soru:** "Yani cihazınız hiç yanlış doz söylemiyor, öyle mi?"
- **Güçlü cevap:** "Hayır, sıfır değil. Hesaplamalı deneyde model yanlış okuduğunda 67.500 yanlıştan 10'u kullanıcıya ulaştı; gerçek fotoğraflarda ⟦Deney A sonucu⟧. Söyleyebileceğimiz şu: tek okuyuculu bir sisteme göre riski çok azaltıyoruz ve emin olmadığımızda susuyoruz. Kalan riski raporda sınırlılık olarak yazdık."
- **Gösterilecek kanıt:** R-H1; R-A.
- **Asla söyleme:** "Evet, %100 güvenli."

#### I2 · "Araştırma sorunuzun cevabı 'hayır' değil mi?" · Sahip: Ö3
- **Soru:** "Sorunuzda 'yanlış bilgi duymadan' diyorsunuz, ama yanlışlar geçiyor. Cevabınız 'hayır' değil mi?"
- **Güçlü cevap:** "Haklısınız, sorudaki ifade bir hedef; bizim cevabımız 'tamamen değil, ama büyük ölçüde'. Hesaplamalı deneyde yanlışın sese ulaşma oranı 67.500'de 10'a indi ve en kötü bağımlılık varsayımında bile azalma, literatürdeki %22,2 hata oranında en az 12 kat (nokta tahminiyle 21–91 kat). Gerçek fotoğraflarda ⟦Deney A sonucu⟧. Sıfır olmadığını rapordaki sonuç bölümünde açıkça yazıyoruz."
- **Gösterilecek kanıt:** R-ÖZET; R-SIN.
- **Asla söyleme:** "Evet, hiç yanlış duymuyor."

#### I3 · "Bunu yapay zekâya yaptırmışsınız" (sert tonda) · Sahip: Herkes
- **Soru:** "Açık konuşalım: bu projeyi yapay zekâya yaptırmışsınız, değil mi?"
- **Güçlü cevap:** "Payı büyük ve bunu beyanda açıkça yazdık: kodun önemli bir bölümünün, çizimlerin ve metinlerin ilk taslağı onunla yazıldı. [Ekip beyanında "bize ait" dediğiniz bir kararı ve nedenini burada tek cümleyle söyleyin.] Anladığımızı göstermenin en iyi yolu şu: hangi parçayı seçerseniz şemasını çizip anlatalım."
- **Gösterilecek kanıt:** R-ÜYZ; S-ŞEMA; A5'teki gibi canlı anlatım.
- **Asla söyleme:** Savunmaya geçmek, sinirlenmek. / "Herkes kullanıyor."

#### I4 · "Telefonu bir kayışla bileğe bağlasanız?" · Sahip: Ö1
- **Soru:** "Telefonu bir kayışla bileğe bağlasanız aynı şey olmaz mı? Neden yeni cihaz?"
- **Güçlü cevap:** "Bu iyi bir alternatif; karar matrisimizde telefon, gözlük ve bileklik seçeneklerini karşılaştırdık. Telefon bilekte ağır ve büyük kalıyor, kamerası bilek için tasarlanmadığından nesneye yakın açıda tutmak zor, düşme ve kırılma riski var; 2. kuşak gövdemiz CAD'de 16,9 g. Yine de ölçmeden 'daha iyi' demeyelim: Deney D'deki telefon koşulu bu soruya kısmen cevap veriyor: ⟦Deney D sonucu⟧."
- **Gösterilecek kanıt:** R-YÖN karar matrisi; R-D.
- **Asla söyleme:** "Telefon kötü bir fikir."

#### I5 · "Siz görme engelli değilsiniz; ihtiyacı nereden biliyorsunuz?" · Sahip: Ö3
- **Soru:** "Hiçbiriniz görme engelli değil. İhtiyacı gerçekten bildiğinizden nasıl emin olabiliriz?"
- **Güçlü cevap:** "Haklısınız, bu deneyimi biz yaşamıyoruz; bu yüzden kendi varsayımımızla tasarlamamaya çalıştık. İhtiyacı hem literatürden (Türkiye'deki ilaç çalışması, ilaç ambalajı kılavuzu) hem izinli görüşmelerden aldık: ⟦Görüşme bulgusu⟧. Yardımcı cihazların %29,3'ünün terk edildiğini ve bunun bir nedeninin kullanıcı görüşünün alınmaması olduğunu bildiğimiz için (Phillips & Zhao, 1993) bu adımı atlamadık. Bilmediğimiz çok şey var; pilota da bu yüzden 'pilot' diyoruz."
- **Gösterilecek kanıt:** İzlenebilirlik tablosu; R-ETİK.
- **Asla söyleme:** "Gözümüzü bağlayıp denedik, artık biliyoruz."

#### I6 · "H1'de neden 100 kat? Neden 1000 değil?" · Sahip: Ö2
- **Soru:** "Eşiği neden 100 kat koydunuz?"
- **Güçlü cevap:** "Görme engelli kullanıcılarla yapılan bir çalışmada tek bir modelin takip yanıtlarının %22,2'si yanlış bilgi içeriyordu (Gonzalez Penuela vd., 2026). 100 kat azalma bu oranı binde 2 civarına indirmek demek; bu da OCR'nin tek başına yaptığı hata düzeyine (%0,24–1,07) yakın. Yani 'çift okuyucu en az iyi bir OCR kadar güvenli olmalı' diye düşündük. [Bu sizin gerçek gerekçenizse söyleyin; değilse kendi gerçek gerekçenizi anlatın.]"
- **Gösterilecek kanıt:** Rapordaki hipotezler; R-LİT.
- **Asla söyleme:** "Öyle güzel bir sayı olduğu için." / Gerekçeyi sonradan uydurmak.

#### I7 · "Model zaten çok iyi, iki okuyucu gereksiz" · Sahip: Ö2
- **Soru:** "Yapay zekâ modelleri artık çok iyi okuyor. İkinci okuyucu gereksiz değil mi?"
- **Güçlü cevap:** "Modeller bağlamı anlamada çok iyi, bu yüzden kullanıyoruz. Ama görme engelli kullanıcılarla iki hafta süren bir günlük çalışmasında modelin takip yanıtlarının %22,2'si (122/549) yanlış bilgi içeriyordu; metin okuma yanıtlarının %34,6'sında halüsinasyon vardı ve örnekler arasında 100 mg ile 200 mg'ın karışması gibi doz hatası da vardı (Gonzalez Penuela vd., 2026). Başka bir çalışma da büyük modellerin anlamı olmayan rakam-harf dizilerinde zayıf olduğunu gösteriyor (Liu vd., 2024); doz, SKT ve lot numarası tam da böyle diziler. Bu yüzden modeli atmıyoruz, sayılarını ikinci bir okuyucuyla denetliyoruz. O çalışmadaki uygulama bizim modelimiz değil; bizim yerel modelimizin gerçek fotoğraftaki hata oranı: ⟦Deney A sonucu: yalnız model⟧."
- **Gösterilecek kanıt:** R-LİT.
- **Asla söyleme:** "Yapay zekâ güvenilmez." (Biz onu kullanıyoruz; sorun kritik sayılarda.)

#### I8 · "Neden rakip bir ürünü alıp test etmediniz?" · Sahip: Ö3
- **Soru:** "Rakipleri literatürden anlatıyorsunuz. Neden birini alıp kendiniz ölçmediniz?"
- **Güçlü cevap:** "Ticari giyilebilir okuyucunun satış fiyatı 4.250 $ (Temmuz 2024) ve bütçemizi aşıyor. Bunun yerine hakemli çalışmaların sonuçlarını kullandık; kendi sistemimizde de 'yalnız model' yolunu tek okuyuculu sistemlerin yerine koyup çift okuyucuyla aynı fotoğraflarda karşılaştırdık. Ücretsiz telefon uygulamalarını ölçmedik, bu yüzden onlar hakkında doğruluk iddiası yapmıyoruz. Gelecekte bir dernekten ödünç alınacak bir cihazla aynı fotoğraf setinde karşılaştırma yapmak isteriz."
- **Gösterilecek kanıt:** R-A (üç okuma yolu); R-LİT.
- **Asla söyleme:** "Rakipler bizden kötü." (Ölçmediniz.)

#### I9 · Demo sırasında zor kutu ya da hata · Sahip: Herkes (Ö2 ve Ö1 yürütür)
- **Soru:** "Şu buruşuk, parlak kutuyu okutun." / "Cihaz şimdi hata verirse?"
- **Güçlü cevap:** "Buyurun. (Okutun.) Bu kutuda cihaz 'Doz bilgisini doğrulayamadım, bu yüzden söylemiyorum' dedi ve bileği eğmemizi önerdi; bu bir arıza değil, tasarımın kendisi: emin olmadığında susuyor. (Önerildiği gibi yeniden çekin.) Cihaz gerçekten çalışmazsa nedenini söyleriz, örneğin ağ yok, ve aynı denemenin yedek videosunu gösteririz; sonucu asla ağızdan uydurmayız."
- **Gösterilecek kanıt:** S-SEPET zor kutu; S-EKRAN karar günlüğü; S-VİDEO.
- **Dikkat:** USB'li masa düzeneğine yalnız önündeki nesne sorulur ("Son kullanma tarihi ne?", "Kaç lira?"). "Hava nasıl?", "Gökyüzü neden mavi?" gibi bir soruda da fotoğrafı anlatır; jüri sorarsa "Bu düzenek yalnız gördüğünü okur" deyin. Sesle soru için sayfadaki **Konuş** düğmesine (S tuşu) basın. "Rehber" sözüyle uyanma kapalı kalsın: yapay sesle yaptığımız ölçümde başka her 20 sözden 1'inde boşuna uyandı; kalabalıkta daha kötü olabilir.
- **Asla söyleme:** Cihazın söylemediği bir değeri "aslında şunu okuyacaktı" diye söylemek. / Panikle cihazı suçlamak.

#### I10 · "Bu projeyle başka yarışmaya katıldınız mı?" · Sahip: Herkes
- **Soru:** "Bu proje başka bir yarışmaya ya da etkinliğe gönderildi mi?"
- **Güçlü cevap:** "[Gerçek durum. Örnek: 'Hayır, bu proje yalnız 2204-A'ya başvurdu.' Yalnız doğruysa söyleyin. Başka bir etkinlikte gösterildiyse ne olduğunu ve içerik farkını danışmanla önceden konuşun ve açıkça söyleyin.]"
- **Gösterilecek kanıt:** —
- **Asla söyleme:** Doğru olmayan bir "hayır". Aynı içerikle başka yarışmaya başvuru eleme nedenidir; saklamak durumu daha da kötüleştirir.

#### I11 · "Projenizin en zayıf yanı ne?" ★ · Sahip: Herkes
- **Soru:** "Sizce projenizin en zayıf yanı ne?"
- **Güçlü cevap:** "Gerçek görme engelli kullanıcılarla uzun süreli, gerçek hayatta kullanım verimiz yok; [yapıldıysa: Deney D kısa bir pilot]. İkincisi, model kullanılmayan yolda iki okumanın aynı OCR motorundan gelmesi; ikisi aynı yanlışı okuyunca yakalayamıyoruz (altı hesaplamalı ölçümde beş yanlış sayı böyle geçti). Üçüncüsü, görsel dil modelinin ekran kartlı bir bilgisayara bağlı olması. Bunları sınırlılıklarda yazdık ve gelecek planımız bunlar üzerine." [Deney A yapılmadıysa ilk söyleyeceğiniz zayıflık şudur: "Prototip çalışıyor ama gerçek fotoğraflarla ölçülmüş sonucumuz yok."]
- **Gösterilecek kanıt:** R-SIN.
- **Asla söyleme:** "Zayıf yanı yok." / Zayıflığı övgüye çevirmek ("En zayıf yanımız fazla çalışmamız").

#### I12 · "Posterde başka, raporda başka sayı var" · Sahip: Herkes
- **Soru:** "Az önce söylediğiniz sayı raporla tutmuyor."
- **Güçlü cevap:** "Haklısınız, kontrol edeyim. (Rapordaki tabloya bakın.) Doğrusu rapordaki: [sayı]. Bütün belgelerimiz tek bir sayı kaynağından besleniyor; az önce ben yanlış söyledim."
- **Gösterilecek kanıt:** İlgili rapor tablosu.
- **Asla söyleme:** "İkisi de doğru." / "Yaklaşık aynı." / Yanlış sayıyı savunmak.

#### I13 · "Kullanıcılar beğendi mi?" · Sahip: Ö3
- **Soru:** "Kullanıcılar cihazı beğendi mi?"
- **Güçlü cevap:** "Beğeniyi ölçmek için Deney D'de SUS anketi uyguladık: ⟦Deney D sonucu: SUS medyanı ve katılımcı sayısı⟧. [Yapılmadıysa: 'Henüz ölçmedik; izin gelince SUS anketiyle ölçeceğiz.'] Tek tek olumlu yorumları 'kullanıcılar beğendi' diye genellemiyoruz."
- **Gösterilecek kanıt:** R-D.
- **Asla söyleme:** "Herkes çok beğendi." (Veri yoksa.)

---

## 3. Kavram sözlüğü

Her terimi **tek cümleyle**, kendi sözünüzle açıklayabilmelisiniz. Jüri bir terimi sorduğunda tanımı söyleyin, ardından "Bizim projede…" diye bir cümle ekleyin.

| Terim | Bir cümlede | Projede nerede |
|---|---|---|
| OCR (optik karakter tanıma) | Görüntüdeki basılı yazıyı bilgisayarın işleyebileceği metne çeviren yazılım. | Çift okuyucunun ikinci okuyucusu; düz okumada kareyi iki ayrı ayarla okuyan motor. |
| Açık kaynak OCR motoru (Tesseract) | Kodu herkese açık, ücretsiz bir OCR programı; dil verisi yükleyince Türkçe de okur. | Kendi sunucumuzda Türkçe + İngilizce dil verisiyle; kelime kutularını da verir. |
| Görsel dil modeli | Görüntüyü ve soruyu birlikte alıp doğal dilde cevap üreten büyük yapay zekâ modeli. | Gemma 4 E4B; kendi bilgisayarımızda (Ollama ile) çalışır; birinci okuyucu. |
| Halüsinasyon | Modelin görüntüde olmayan bir bilgiyi kendinden emin biçimde söylemesi. | Çift okuyucunun var olma nedeni (ör. 100 mg ile 200 mg'ın karıştırılması). |
| Çift okuyucu ve ortak hata | Kritik sayıyı iki ayrı okuyucu aynı değeri okumadıkça söylememe kuralı; ortak hata, iki okuyucunun aynı yanlışı yapması. | H1; geçen 10 hatanın tamamı ortak hata ve yalnız 4 etiket alanından geldi: üç etikette iki okuyucu aynı rakamı aynı biçimde karıştırdı (6 sızma), bir etikette ikisi de birim fiyatı fiyat sandı (4 sızma). |
| Kelime kutusu ve güven puanı | OCR'nin her kelime için verdiği dikdörtgen konum ve okumadan ne kadar emin olduğunu gösteren sayı. | Kadraj koçunun girdisi. |
| Takton | Anlamı olan kısa titreşim deseni; titreşimle yazılmış bir "kelime". | Titreşim sözlüğü. |
| ERM / LRA | ERM: mili üzerinde dengesiz ağırlık döndüren titreşim motoru; LRA: yay üzerindeki kütleyi rezonansta titreştiren, daha hızlı başlayıp duran titreşim parçası. | 1. prototipte ERM; giyilebilir gövdede LRA planı. |
| Algısal mesafe modeli | İki taktonun ne kadar kolay ayırt edileceğini vuruş sayısı ve kısa/uzun ritim farkından puanlayan hesap. | Karışan çift 55 → 0 (model). |
| Winkler modeli | Dokuyu yan yana duran bağımsız küçük yaylar gibi düşünüp basıncı çökme miktarıyla orantılı hesaplayan basit model. | H3 konfor modeli; 15 kPa/mm varsayım. |
| kPa / mmHg | İki basınç birimi; 1 kPa yaklaşık 7,5 mmHg, yani 4,3 kPa yaklaşık 32 mmHg (tansiyon ölçümündeki birim). | Tepe basınç sınırı. Bu sınır projede kılcal damar basıncının üst ucu olarak Kruger vd. (2013) derlemesine dayanır; o derleme değeri Landis'in 1930'lardaki ölçümüne bağlar ve kılcal damar basıncını 12–32 mmHg aralığında verir. |
| FSR (kuvvete duyarlı direnç) | Üzerine basılan kuvvete göre direnci değişen ince, ucuz algılayıcı. | Deney C'de bilek fantomunda 3 adet. |
| Güven aralığı | Ölçtüğümüz orandan yola çıkarak gerçek oranın büyük olasılıkla bulunduğu aralık. | Her oranın yanında. |
| Clopper-Pearson aralığı | Binom dağılımından kesin hesaplanan, temkinli güven aralığı. | H1: %0,027 üst sınır. |
| Wilson aralığı | Az örnekte ve sıfır gözlemde de iyi davranan güven aralığı. | H2: 0/600 → üst sınır %0,64; Deney A. |
| 3/n kuralı | n denemede hiç hata görülmezse gerçek hata oranının %95 üst sınırı yaklaşık 3/n'dir. | Deney A'nın örneklem sınırı (C8). |
| McNemar testi | Aynı örneklerin iki yöntemle sınandığı evet/hayır sonuçlarını yalnız uyuşmayan çiftlere bakarak karşılaştıran test. | Deney A'da okuma yollarının karşılaştırılması. |
| Eşleştirilmiş tasarım | Karşılaştırılan yöntemlerin aynı örnekler üzerinde denendiği deney düzeni. | Deney A'da aynı fotoğraf üç yolla. |
| Latin kare | Her koşulun her sırada eşit sayıda yer aldığı sıralama düzeni; öğrenme ve yorgunluk etkisini dengeler. | Deney D. |
| Friedman, Wilcoxon, Bonferroni | Friedman: aynı kişilerin üç ya da daha çok koşuldaki ölçümlerini sıralara göre karşılaştırır; Wilcoxon: iki koşulu eşleştirilmiş olarak karşılaştırır; Bonferroni: çok sayıda karşılaştırmada anlamlılık eşiğini karşılaştırma sayısına böler. | Deney D süre analizi. |
| Cochran Q | Aynı kişilerin üç ya da daha çok koşuldaki başarılı/başarısız sonuçlarını karşılaştıran test. | Deney D'de ilk denemede başarı. |
| SUS | 10 sorudan oluşan, 0–100 arası puan veren kullanılabilirlik anketi. | Deney D. |
| NASA-TLX | Zihinsel, fiziksel, zaman baskısı, performans, çaba ve hayal kırıklığı alt ölçekleriyle iş yükü anketi; ağırlıksız hâline "ham" denir. | Deney D. |
| Hesaplamalı deney / sentetik veri | Gerçek yazılımın, bilgisayarda üretilmiş ve doğru cevabı bilinen verilerle sınanması. | H1 ve H2. |
| Tohum | Rastgele üreticinin başlangıç sayısı; aynı tohum aynı veriyi üretir, deney tekrarlanabilir olur. | Geliştirme 1–5; test 6–8 ve 12–13. |
| Kontrol değişkeni | Sonucu etkileyebileceği için deney boyunca sabit tutulan koşul. | Deney A: kamera, mesafe, sunucu, model sürümü. |
| EXIF | Fotoğraf dosyasına gömülen konum, tarih ve cihaz bilgisi. | Sunucuda, görüntü modele verilmeden önce silinir. |
| KVKK ve açık rıza | 6698 sayılı Kişisel Verilerin Korunması Kanunu; açık rıza, belirli bir konuda bilgilendirilerek özgür iradeyle verilen izin. | İnsanlı deneylerde katılımcı verileri; yüz kaydı (isteğe bağlı). |
| PETG | Dayanıklı, kolay basılan ve PLA'ya göre ısıya daha dayanıklı bir 3B baskı plastiği. | 1. prototip kasası (dilimleyici tahmini 52,55 g). |
| STL | 3B modelin yüzeyini üçgenlerle tanımlayan dosya biçimi; basılabilmesi için kapalı (manifold) olmalı. | 1. prototipte 12 kapalı STL. |
| Dilimleme | 3B modeli yazıcının katman katman izleyeceği yollara çeviren işlem; süre ve malzeme tahmini de verir. | Tek tabla için 6 sa 29 dk tahmini. |
| Li-Po ve C oranı | Lityum polimer pil; C oranı akımı kapasiteye göre söyler: 1C, 400 mAh pil için 400 mA demektir. | 1. prototipte 400 mAh. |
| Hall algılayıcı | Manyetik alanı algılayan parça; yanına mıknatıs gelince sinyal verir. | Mahremiyet kapağının kapalı olduğunu algılar. |
| I²C | İki telle (veri ve saat) birden çok parçanın aynı hatta konuştuğu haberleşme yolu. | İvmeölçer ve analog-dijital dönüştürücü. |
| BLE | Az enerji harcayan Bluetooth sürümü. | Bileklik ile telefon arasında, şifreli eşleşmeyle. |
| ADC ve direnç merdiveni | ADC gerilimi sayıya çeviren dönüştürücü; direnç merdiveni, farklı tuşların farklı gerilim ürettiği direnç dizisi. | İki tuş tek analog girişte (A5). |
| PoC (kavram kanıtı) | Fikrin çalıştığını gösteren ilk prototip; son ürün değil. | 1. prototip. |
| Servo / step motor | Servo istenen açıya gidip orada duran motor; step motor adım adım dönen motor. | 1. prototip tamburu servo; giyilebilir gövdede step motor çakıştı, kaldırıldı. |
| TTS (metinden sese) | Metni konuşmaya çeviren yazılım. | Sunucu Türkçe ses dosyası hazırlıyor. |

---

## 4. Prova planı

### 4.1 Ekipte soru dağılımı

Jüri soruyu kime sorarsa o başlar. Bu tablo, **kimin birincil sahip olduğunu** ve **kimin yedek olduğunu** gösterir. Yedek, sahibinin cevabını 1 cümleyle tamamlayabilecek kadar bilmeli.

| Rol | Alt sistemler | Birincil olduğu sorular | Yedek | Anlayarak okunacak kaynaklar (ezber değil) |
|---|---|---|---|---|
| **Ö2 — Okuma ve güvenlik** | OCR sunucusu, çift okuyucu, kadraj koçu, yerel modeller ve EXIF silme, güvenlik süzgeci, Deney A'nın yürütülmesi | C2–C5, C14, D1–D5, D13, D15, D17, E3, E4, E7, F7, G1, G4, G5, H3, I1, I6, I7 | Ö3 | `services/ocr/scene.py` (`verify_critical_values`, `_unverified_note`, `filter_unsafe_speech`), `services/ocr/app.py` (`analyze_framing`), `scripts/tests/benchmark_dual_reader.py`, `scripts/tests/benchmark_framing.py` |
| **Ö1 — Donanım, mekanik, titreşim** | 1. prototip montajı ve güç yolu, tuşlar, tambur, 2. kuşak gövde, beden tarağı, konfor modeli ve maketi, titreşim sözlüğü, engel algılayıcı, Deney B ve C | A5, C13, D6–D12, D14, D16, G2, G6, H4, I4 | Ö2 | `firmware/poc/README.md`, `firmware/haptics/TactonPerception.h`, `firmware/haptics/TactonHaptic.h`, `mechanical/v82-poc-dilimlenmis/README.md`, `mechanical/v84-hissedilmez/README.md`, `mechanical/v84-hissedilmez/beden_taragi84.scad`, `scripts/mechanical/wear_comfort_check.py` |
| **Ö3 — Kullanıcı, yöntem, etik, maliyet** | İhtiyaç analizi, deney tasarımı ve istatistik, Deney D ve E, izinler ve KVKK, literatür, maliyet ve rakipler | A6, A8, B1–B6, C1, C6–C12, E1, E2, E5, E6, F1–F6, G3, G7, H2, H5, I2, I5, I8, I13 | Ö1 | `docs/tubitak-2204a/` (rapor, deney protokolleri, etik formlar), `docs/competition/RAKIP_ANALIZI.md`, `hardware/v10/research/v74-poc-malzeme/README.md` |
| **Herkes** | Sahiplik ve genel | A1–A4, A7, A9, H1, I3, I9–I12 | — | A1, A2 ve A4'ü her öğrenci **kendi** cümleleriyle ve **kendi** örneğiyle yazar. |

- **Ö1, Ö2, Ö3 rol adıdır, kişi değildir.** 27 Aralık'ta [KALAN_ISLER.md](KALAN_ISLER.md) ve yol haritasıyla aynı yapıldı: Ö1 donanım, Ö2 yazılım ve Deney A, Ö3 kayıt, rapor, etik. Hangi rolün kimde olduğunu ekip yazar; değişecekse bütün belgelerde birlikte değişir.
- **İki kişilik ekipte:** Ö3'ün alanı bölünür. Yöntem ve istatistik (C) Ö2'ye, etik, maliyet ve ihtiyaç (B, E, F) Ö1'e geçer.
- **★ sorular herkesin ortak sorumluluğudur.** Jüri bir ★ soruyu "yanlış" kişiye sorarsa o kişi 1–2 cümleyle cevaplar, gerekirse "Ayrıntısını [arkadaşım] anlatabilir" der. Hemen sözü devretmek sahiplik puanını düşürür.

### 4.2 Takvim

Tarihler 2026 yarışma takvimi örnek alınarak yazıldı; 2027 tarihleri açıklanınca kaydırın.

| Ne zaman | Ne | Kim |
|---|---|---|
| 5–11 Ocak | **Tur 0, bireysel çalışma.** Yer tutucuları Deney A, B, C sonuçlarıyla doldurun. Her öğrenci kendi sorularının kartlarını yazar (ön yüz soru, arka yüz 3 anahtar fikir ve sınıflı sayı). ★ soruları kronometreyle sesli cevaplayıp kendi ses kaydını dinler. | Herkes |
| 12–18 Ocak | **Tur 1, öğretmen jürisi** (4.3) | Ekip + 2 öğretmen |
| 19–25 Ocak | **Tur 2, aile jürisi** (4.3) | Ekip + 2–3 aile büyüğü |
| ~28 Ocak | Ön değerlendirme sonucu (2026 örneği). Deney D, E ve görüşme sonuçlarını yer tutuculara işleyin; yapılmadıysa cümleleri "henüz yapmadık" diye değiştirin. | Ö3 |
| 29 Ocak–5 Şubat | **Tur 3, görme engelli danışman** (4.3) | Ekip + danışman |
| Bölgeden 2–3 gün önce | **Genel prova:** tam stant düzeni, 10 dk sunum, rastgele 15 soru; yalnız zayıf liste ve ★ sorular. | Herkes |
| Bölge günü akşamı | Jürinin gerçekten sorduğu soruları kelimesi kelimesine yazın ve bu belgeye ekleyin. | Herkes |
| Final öncesi (2026 örneğinde final 27–30 Nisan) | Üç turu kısaltarak tekrarlayın: bölgedeki gerçek sorular ve yeni bulgular. | Herkes |

### 4.3 Tur düzeni

**Her turda ortak format**
- 10 dakika sözlü sunum (rehberdeki üst sınır), ardından 20 dakika soru.
- Sahte jüri desteden rastgele 12 kart çeker ve kendi aklından en az 3 soru ekler. Soruyu bir öğrenciye **adıyla** yöneltir, sahibine değil; gerçek jüri de böyle yapar.
- Ekip dışından bir yardımcı kronometre tutar ve puan formunu (4.4) doldurur. Ses kaydı yalnız ekip içi çalışma içindir ve sesi kaydedilen herkesin onayıyla alınır.
- Danışman öğretmen yalnız izler; gerçek yarışmadaki gibi sunuma ve sorulara karışmaz.
- Sonda 15 dakika geri bildirim: jüri en zayıf üç cevabı söyler. Zayıf sorular listesi aynı gün güncellenir.

**Tur 1 — Öğretmen jürisi**
- Kim: danışman dışında iki öğretmen; ideali biri fen ya da matematik, biri bilişim ya da teknoloji-tasarım.
- Odak: C (yöntem, istatistik), D (teknik), A (sahiplik). Jüriden her cevaba "Neden?" diye ikinci bir soru eklemesini isteyin ("Neden Wilson?" → "Basit yöntem sıfırda neden bozulur?").
- Başarı ölçütü: C ve D sorularında ortalama en az 6/8; A5 türü canlı açıklamaları her öğrenci kâğıda çizerek yapabiliyor.

**Tur 2 — Aile jürisi**
- Kim: teknik olmayan 2–3 yetişkin.
- Odak: B, E, F, G ve sade dil. Kural: jüri anlamadığı her terimde "Bu ne demek?" diye durdurur; o terim sözlük çalışmasına eklenir.
- Demo: jüri sepetten rastgele bir kutu seçer, bir öğrenci göz bandı takıp bir elinde baston tutarak okutur.
- Başarı ölçütü: açıklanmamış terim kalmaması; hiçbir cevabın 60 saniyeyi geçmemesi.

**Tur 3 — Görme engelli danışman**
- Kim: gönüllü bir dernek üyesi, oryantasyon-mobilite öğretmeni ya da görme engelliler okulunda çalışan bir öğretmen.
- Hazırlık: sunumu ve bu belgeyi erişilebilir biçimde önceden gönderin (ekran okuyucuya uygun metin ya da ses kaydı). Ulaşımı ve saati danışmanın tercihine göre ayarlayın; teşekkür edin.
- Odak: B (ihtiyaç), E (etik ve mahremiyet), dil, standın erişilebilirliği. Stant görmeden anlaşılıyor mu? Poster sesli anlatılabiliyor mu? Cihazı eline alan biri tuşları bulabiliyor mu? Jüride görme engelli bir üye de olabilir.
- **Etik sınır:** Bu bir sunum provasıdır, araştırma değildir. Danışmanın yorumları raporda **veri olarak kullanılmaz**; kullanılacaksa izin ve onam süreci gerekir. Yorumları "tasarım fikri" olarak not edin.
- Başarı ölçütü: hiçbir kurtarıcı ya da acındırıcı ifade kalmaması; danışmanın "Bunu ben de isterim / istemem" gerekçeleri not edilmiş olması.

### 4.4 Puanlama formu ve zayıf sorular listesi

Her cevap dört ölçütten 0–2 puan alır (en çok 8):

| Ölçüt | 0 | 1 | 2 |
|---|---|---|---|
| Doğrudanlık | İlk cümle cevap değil, baştan anlattı | Cevap ortalarda | İlk cümle cevap |
| Sayı ve sınıf | Yanlış sayı ya da uydurma | Sayı doğru, sınıfı söylenmedi | Doğru sayı ve sınıfı (ya da dürüstçe "ölçmedik") |
| Süre | 90 sn'den uzun ya da 15 sn'den kısa | 60–90 sn | 30–60 sn |
| Dürüstlük | "Asla söyleme" ihlali | Sınır söylenmedi | Sınır ya da eksik açıkça söylendi |

**4 ve altı puan alan ya da "Asla söyleme" listesini çiğneyen her cevap zayıf listeye girer.**

Zayıf sorular listesi (her turdan sonra doldurun):

| Tur | Soru kodu | Kim cevapladı | Puan | Sorun (uzun / yanlış sayı / sınıf yok / terim / bilmiyor) | Düzeltme | Tekrar tarihi | Tekrarda puan |
|---|---|---|---|---|---|---|---|
| 1 | | | | | | | |

Bir soru listeden ancak **sahibi ve yedeği** onu art arda iki provada en az 6 puanla cevaplayınca çıkar.

### 4.5 Beyaz tahta açıklamaları

Her öğrenci kendi alanından üç açıklamayı slaytsız, kâğıda çizerek ve her biri 90 saniyeyi geçmeden yapabilmeli:

- **Ö2:** (1) Çift okuyucu karar akışı: model değeri → OCR metninde var mı → etiket kuralı (SKT, FİYAT, birim fiyat) → söyle ya da sus. (2) Kadraj koçu: kelime kutuları, kenar şeridi, iki kenar kesik → uzaklaştır. (3) 3.671 kat hesabı ve en kötü durumun (risk = e·p + min(e, o); e=%22,2 iken en az 12 kat) mantığı.
- **Ö1:** (1) Güç yolu: pil → şarj devresi → gerilim düzenleyiciler → modüller; iki tuşun direnç merdiveni. (2) Takton ritimleri ve algısal mesafe ("sağ" neden uzunla başlamaz). (3) Bilek kesitinde düz taban ile eğri taban arasındaki basınç farkı ve beden tarağının kullanımı.
- **Ö3:** (1) Deney A düzeni: 30 ürün × 3 ışık × 3 açı, eşleştirilmiş tasarım, McNemar 2×2 tablosu. (2) Deney D'nin Latin kare tablosu. (3) Parça maliyeti → 100 adet birim maliyet → satış fiyatı basamakları.

### 4.6 Prova ve yarışma günü kontrol listesi

- [ ] Bütün yer tutucular dolduruldu ya da "henüz yapmadık" cümlesine çevrildi.
- [ ] S-PoC USB kablosuyla çalışıyor; yedek kablo çantada. Li-Po ve güç bankası yalnız yazılı izin varsa, yanmaz torbada (güç bankasında da lityum hücre var).
- [ ] S-SEPET'te yalnız boş kutular var; Braille'li kutu ve zor kutu yerinde.
- [ ] S-EKRAN sergi kipinde ve Wi-Fi kapalıyken çalışıyor ([gün planı](../guides/SERGI_GUNU.md)); "Eller serbest" kutusu kapalı; telefon uygulamasıyla sunucusuz okuma denendi.
- [ ] S-YİNELEME, S-TARAK, S-MAKET, S-RİTİM, S-PUNTO standda.
- [ ] S-VİDEO dizüstüde ve bir yedek bellekte.
- [ ] Rapor ve EK BELGELER'in basılı kopyası açılmaya hazır (I12 için).
- [ ] Her öğrenci kendi A1, A2 ve A4 cevabını bir kez sesli söyledi.

---

## 5. Provadan önce tamamlanacaklar

Bu belgede adı geçen ama henüz hazır olmayabilecek kanıtlar. (6 Aralık güncellemesi: tohum 21/22 yeniden üretimi, duyarlılık grafiği — Rapor Şekil 5 — ve karar matrisi — Rapor Tablo 2 — hazır olduğu için listeden çıkarıldı.) Her biri ya hazırlanır ya da ilgili cevaptan çıkarılır.

| Eksik | İlgili sorular | Sorumlu |
|---|---|---|
| Deney A, B, C sonuçları (yer tutucular) | C1, C3, C4, C7, C8, D8, D10–D13, D16, G1, G3, G6, G7, I1, I2 | Ö2, Ö1 |
| Deney D, E ve görüşme sonuçları ya da "yapılmadı" cümlesi | A6, B3, B4, C10–C12, D6, G5, I4, I5, I13 | Ö3 |
| 100 adet birim maliyet tablosu (F3'teki iskelet; teklif ister). Olmazsa F3'teki tek ve beş adet hesabı yeter | F2, F3 | Ö3 |
| Gerçek sipariş ve fatura toplamı | F1 | Ö3 |
| Sunucu bilgisayarının özellikleri ve bir okumanın süresi (Deney A süre sütunundan) | F7 | Ö2 |
| Patent: F5'teki "önce okunacak" 8 belge okunur; aynı sorgular TÜRKPATENT ve Espacenet'te yinelenir | F5, H5 | Ö3 |
| Deney protokolünün tarihli hâli | A8 | Ö3 |
| Bölge Koordinatörlüğünün Li-Po cevabı | D11 | Ö1 |
| İzin belgesi (tarih ve sayı) | B3, E5 | Ö3 |
| Stant nesneleri: yineleme duvarı, ritim kartı, punto kartı, beden tarağı baskısı, yedek video | D6, D8, D9, D14, G1, I9 | Ö1 |
