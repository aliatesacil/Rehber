# Risk Değerlendirmesi — Deney, Atölye ve Sergi

Proje halk sağlığı ve güvenliği için risk taşımamalıdır. Risk taşıyan proje her aşamada elenir [R s.60; Ç 4.1.10]. Tehlikeli düzenekler yalnız önlem alınmış ve uzman gözetimindeki ortamda kullanılır [R s.60]. Laboratuvarda çalışanlar güvenlik kurallarını bilmelidir [R s.62]. İnsan deneyleri rahatsız edici ya da zarar verici olmamalıdır [R s.61].

Olasılık ve etki: **D** düşük · **O** orta · **Y** yüksek. Sorumlu sütununa ekip içi rol yazılır, ad yazılmaz.

## 1. Atölye (lehim, 3B yazıcı, maket)

| Risk | O/E | Önlem | Sorumlu |
|---|---|---|---|
| Havya yanığı | O/O | Havya hep standında durur. Kullanılmadığında fişi çekilir. Uzun kollu giysi giyilmez, saç toplanır. Soğuk su ve ilk yardım çantası yakında olur. | ⟦DOLDUR⟧ |
| Lehim dumanı | O/D | Pencere açık ya da duman emici kullanılır. Duman solunmaz. Lehimden sonra eller yıkanır, masada yemek yenmez. | ⟦DOLDUR⟧ |
| Göze sıçrama (lehim, kesilen tel) | D/Y | Koruyucu gözlük takılır. Tel uçları keserken parmakla tutulur, yüz uzak tutulur. | ⟦DOLDUR⟧ |
| 3B yazıcı: sıcak uç ve tabla, uzun baskı | O/O | Baskı sırasında sıcak parçalara dokunulmaz. Uzun baskı (ör. 6 sa 29 dk süren kasa tablası) gözetimsiz bırakılmaz. Okul atölye kuralına göre bir öğretmen haberdar edilir. Yazıcı yanıcı malzemelerden uzak durur. | ⟦DOLDUR⟧ |
| Zımpara tozu ve kesici aletler | O/D | Toz maskesi takılır. Maket bıçağı kendinden uzağa doğru kullanılır, kesme altlığı kullanılır. | ⟦DOLDUR⟧ |
| Kısa devre ve ters kutup | O/O | Pil takılmadan önce kutup ve kısa devre kontrolü multimetreyle yapılır. Önce USB ile, pilsiz denenir. | ⟦DOLDUR⟧ |

Atölye çalışmaları danışman öğretmenin ya da okul atölye sorumlusunun bilgisi ve gözetimi altında yapılır. Okulun kendi atölye güvenlik kuralları önceliklidir.

## 2. Li-Po pil (üretim, test, taşıma)

Prototipte 3,7 V, 400 mAh, tek hücreli bir lityum polimer pil var.

| Risk | O/E | Önlem |
|---|---|---|
| Aşırı akımla şarj, ısınma | O/Y | **Koruma devreli hücre** kullanılır. Şarj modülü fabrikada yaklaşık 1 A'e ayarlı gelir; bu, 400 mAh pil için fazladır. Programlama direnci **ilk pilli testten önce** değiştirilir: varsayılan 10 kΩ (≈ 125 mA). Pilin veri sayfası izin veriyorsa 4,7 kΩ (≈ 250 mA). Şarj akımı ölçülerek doğrulanır. |
| Gözetimsiz şarj | D/Y | Şarj yalnız gözetim altında, yanmaz yüzeyde ve **yanmaz Li-Po torbası** içinde yapılır. Cihaz bilekteyken şarj edilmez. Gece şarj yok. |
| Hasarlı pil | D/Y | Şişmiş, ezilmiş, delinmiş ya da kablosu hasarlı pil kullanılmaz. |
| Taşırken kısa devre | D/O | Pil yanmaz torbada taşınır. Açık uçlar bantla kapatılır. Metal eşyalarla aynı cepte taşınmaz. |

**Pil ısınır, şişer ya da koku yaparsa:** USB'yi çekin. Pile çıplak elle dokunmayın. Mümkünse yanmaz torbaya ya da metal bir kaba koyup yanıcı şeylerden uzaklaştırın. Öğretmene haber verin. Okulun yangın talimatına uyun.

## 3. İnsanlı deneyler (Deney D, Deney E, görüşme)

Bu deneyler yalnız izin belgesi ve imzalı form alındıktan sonra yapılır ([README](README.md)).

| Risk | O/E | Önlem |
|---|---|---|
| Göz bandıyla düşme ya da çarpma | O/O | **Göz bandı yalnız oturarak** takılır. Tekerleksiz, sabit sandalye kullanılır. Ayağa kalkmadan önce bant çıkarılır. Göz bandıyla hiçbir yürüme görevi yoktur. |
| Masada tehlikeli nesne | D/O | Masada kesici, kırılabilir, sıcak ya da sıvı dolu nesne bulunmaz. Yalnız boş kutular, etiketler ve cihaz olur. |
| Göz bandı hijyeni | D/D | Tek kullanımlık bant ya da her katılımcıdan sonra dezenfekte edilen bant kullanılır. Gözünde enfeksiyon ya da rahatsızlık olan katılımcıya bant takılmaz. |
| Cilt teması ve ısı | D/O | Cihaz, **Deney B'de 30 dakikalık çalışmada yüzey sıcaklığı ≤ 40 °C** ölçülmeden kimsenin bileğine takılmaz. Deneme sırasında ekip üyesi yüzeyi ⟦DOLDUR: termometre⟧ ile her 10 dakikada kontrol eder. Katılımcı ısınma söylerse cihaz hemen çıkarılır. |
| Alerji ve tahriş | D/O | Bilinen alerji, açık yara ve bilekte his kaybı önceden sorulur; varsa o katılımcı bilekli bölümlere alınmaz. Gövde yüzeyi zımparalanır, boya ya da kaplama sürülmez. Cilde değen metal parça varsa kapatılır. Cilt takmadan önce ve çıkardıktan sonra kontrol edilir. 10 dakikada geçmeyen kızarıklık olursa katılımcının denemesi durdurulur. |
| Mıknatıs ve kalp pili | D/Y | Hoparlörde mıknatıs var; mıknatıslı şarj ucu ve istasyon kullanılırsa onlarda da. Takmadan önce "Kalp piliniz ya da vücudunuzda başka bir elektronik cihaz var mı?" diye sorulur. Varsa o kişiye cihaz takılmaz, cihaz ve istasyon ondan en az 15 cm uzakta tutulur (FDA önerisi). Cevap yazılmaz. |
| Hijyen (aynı cihazı birçok kişi takar) | O/D | Kayış ve gövde her katılımcıdan sonra alkollü mendille silinir. Kumaş kayış varsa her katılımcıya ayrı kayış ya da temizlenebilir kayış kullanılır. |
| Yorgunluk ve cihaz ağırlığı | O/D | 1. prototip yaklaşık 120 g'dır (tahmin). Koşullar arasında cihaz çıkarılır ve mola verilir. Katılımcı istediği an ara verebilir. |
| Yüksek ses | D/D | Hoparlör ses düzeyi deneme öncesi ayarlanır. Cihaz kulağa yakın tutulmaz. |
| Yürürken düşme (Deney E) | D/O | Yürüme koşulunda **göz bandı yoktur.** Düz, engelsiz, kuru zeminli koridor seçilir. Yanında hep bir ekip üyesi yürür. Görme engelli katılımcılar alıştıkları gibi, kendi bastonlarıyla yürür. |
| Gerçek ilaç ile karışma | D/Y | **İlaç kutuları BOŞTUR.** Deney öncesi bir ekip üyesi her kutuyu açıp boş olduğunu kontrol eder. Kutuların içinde tablet ya da şurup olmaz. Üzerinde kişi adı olan eczane etiketi sökülür. |
| Duygusal rahatsızlık (görüşme) | D/O | Görme kaybıyla ilgili konular hassas olabilir. Katılımcı istemediği soruyu atlar, ara verir ya da görüşmeyi bitirir. Görüşme saygılı dille yürütülür. |
| Başarısızlık baskısı | D/D | "Bu bir sınav değil, biz cihazı deniyoruz" denir. Bireysel sonuçlar kimseyle paylaşılmaz. |
| Ulaşım ve çevre | D/O | Görme engelli katılımcılarla çalışmayı onların kurumunda yaparız. Refakatçi gelebilir. Katılımcıya dokunmadan önce sözle sorarız, yön gösterirken kolumuzu sunarız. |

**Oturumu durdurma kuralları:** Katılımcı istediğinde, ağrı, uyuşma, baş dönmesi ya da ısınma bildirdiğinde, 10 dakikada geçmeyen cilt kızarıklığı olduğunda veya cihazda ısınma, koku ya da duman görüldüğünde oturum hemen durdurulur. Durum katılımcı koduyla deney günlüğüne yazılır ve danışmana bildirilir.

**Acil durum:** İlk yardım bilen kişi ⟦DOLDUR⟧. Okul/kurum acil telefonu ⟦DOLDUR⟧. Gerekirse 112 aranır.

## 4. Sergi

| Risk | Önlem |
|---|---|
| Li-Po pil ve sergi kuralı | 2026 final sergisinde "yanıcı ve patlayıcı" malzemeler, projeyle ilgili olsa bile sergi alanına getirilemiyordu [F26 md.20]. Lityum pil adıyla anılmıyor ama bu kapsama girebilir. **Bölge Koordinatörlüğüne önceden yazılı soruyoruz** (5. bölüm). Yanıt gelene kadar varsayımımız: pil sergiye yalnız izin verilirse ve yanmaz torbada gelir; **sergide şarj yapılmaz.** |
| Belgesiz cihazın sergilenmesi | Cihaza etiket iliştirilir, yanına aynı metinle büyük puntolu kart konur: **"Deneme prototipidir; yalnız sunum, tanıtım ve uygulamalı anlatım içindir. İlgili yönetmeliklere uygun hâle getirilinceye kadar piyasaya arz edilmeyecek, piyasada bulundurulmayacak, hizmete sunulmayacaktır."** Etiket cihaza sığmazsa kayışa bağlanır ve cihazdan ayrılmaz. (Telsiz Ekipmanları Yönetmeliği m. 11/2; Tıbbi Cihaz Yönetmeliği m. 21/3.) |
| Telsizin başka cihazları etkilemesi | Telsiz yalnız gösterim sırasında açılır. Modülün anteni ve gücü değiştirilmez. Yakındaki bir cihazda (ör. işitme cihazı, ses düzeni) parazit görülürse hemen kapatılır; kablolu yedek demo kullanılır. (Aynı yönetmelik m. 11/2 bu önlemi ister.) |
| Mıknatıs ve kalp pili (ziyaretçi) | Cihazı takmak isteyene önce sorulur; kalp pili olan ziyaretçiye takılmaz, 15 cm uzakta tutulur. |
| Pilsiz yedek demo | Cihaz pilsiz, USB kablosuyla beslenecek şekilde hazırlanır. Prizden beslemek için USB adaptör ve uzatma kablosu getirilir. Standa priz olup olmadığı belgelerde yazmıyor; soruda bunu da soruyoruz. Güç bankası da lityum hücre içerir; ancak izin verilirse kullanılır. |
| Kabloya takılma | Kablolar masa altından geçirilir ve bantlanır. Yürüme yoluna kablo uzanmaz. |
| Ziyaretçinin cihazı takması | Cihaz her denemeden sonra alkollü mendille silinir. Ziyaretçiye göz bandı takılmaz, ziyaretçi yürütülmez. Yüzey sıcaklığı gün içinde kontrol edilir. |
| Kamera ve gizlilik | Demo sırasında cihaz yalnız masadaki ürünlere tutulur, ziyaretçilerin yüzüne doğrultulmaz. Görüntü saklanmaz ve ekibin bilgisayarından dışarı çıkmaz. |
| İlaç kutuları | Yalnız boş kutular sergilenir. |
| Sıcak aletler | Havya, 3B yazıcı ve şarj cihazı sergiye getirilmez. |

## 5. Bölge Koordinatörlüğüne soru şablonu (Li-Po)

Etik kurul sorusuyla ([README](README.md), 2. bölüm) tek yazıda birleştirilebilir. Yanıt saklanır.

> **Konu:** 2204-A 2027 — prototipteki küçük lityum polimer pil ve sergi kuralı
>
> Sayın Bölge Koordinatörlüğü,
>
> Teknolojik Tasarım alanında giyilebilir bir prototip geliştiren bir lise ekibiyiz. Prototipimizde 3,7 V, 400 mAh, koruma devreli tek hücreli bir lityum polimer pil bulunuyor. 2026 final sergisi açıklamalarında "yanıcı ve patlayıcı" malzemelerin sergi alanına getirilmeyeceği yazıyordu. Şunları sormak istiyoruz:
>
> 1. Prototipin içindeki bu küçük pil sergi alanına getirilebilir mi?
> 2. Getirilemezse cihazı pilsiz, USB kablosu ve priz adaptörüyle beslememiz uygun mudur? Standlarda elektrik prizi bulunacak mı?
> 3. Lityum hücre içeren bir güç bankası kabul edilir mi?
>
> Sergide şarj yapmayacağız. Pil yanmaz bir torbada taşınacak.
>
> Saygılarımızla,
> ⟦DOLDUR: danışman öğretmenin adı, okul, iletişim⟧ — ⟦DOLDUR: tarih⟧

Gönderim tarihi: ⟦DOLDUR⟧ · Yanıt tarihi ve özeti: ⟦DOLDUR⟧
