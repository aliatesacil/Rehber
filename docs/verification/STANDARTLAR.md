# Standartlar ve mevzuat: masa başı denetim

26 Aralık 2026; aynı gün yapılan düzeltmelerden ve v13 ısı hesabından sonra yenilendi. İki cihaza bakıldı: sunulacak saat [v13](../../hardware/v13-modullu/README.md) ve yarışma prototipi [PoC v82](../../mechanical/v82-poc-dilimlenmis/README.md). v14'ün yalnız farkları yazıldı.

**Bu bir uygunluk belgesi değildir.** Belgeler okundu, çizim ve kod bunlarla karşılaştırıldı. v13 yapılmadı, hiçbir standart deneyi yapılmadı. "IPX7", "IEC uyumlu", "CE'li" denmez. Doğru söz: "IEC 60529 madde 14.2.7'ye göre masa başında denetlendi, deneyi yapılmadı." Hukuk satırları da hukukçu görüşü değildir.

| Sonuç | Anlamı |
|---|---|
| **uyuyor (masa başı)** | Çizim, metin ya da kod isteneni karşılıyor; ölçülmedi |
| **aykırı** | İstenen yok ya da kendi yazılı kuralımıza ters |
| **deney ister** | Kâğıt üstünde karar verilemez; ölçüm ya da satıcı belgesi gerekir |
| **uygulanmaz** | Bugün bizi bağlamıyor; nedeni yazılı |

**Sayım:** tablolardaki 49 satırın **4'ü aykırı**, **15'i deney ister**, **22'si uyuyor (masa başı)**, 8'i uygulanmaz. v14 maddeleri sayılmadı.

## Açık kalanlar

1. **Isınma çözülmedi.** Kapalı kasa hesaplandı; ölçülmedi. Bugünkü yazılımla bilek yüzü 48 °C'nin altında kalıyor, ama 40 °C hedefimizi ard arda okumada birleşimlerin yarısından çoğunda aşıyor ([tablo](#deri-ısı-ve-elektrik)). Yazılım kartta denenmedi. Isınma deneyi geçilmeden kapak kapatılmaz; ilk deneme insanda yapılmaz.
2. **Şarjda pil sıcaklığı hâlâ aykırı.** 40 °C'lik ısı anahtarı seçildi; bu güvenliği artırır. Ama pilin belgesi yok: hangi sıcaklığa kadar şarj edilebileceğini bilmiyoruz, 45 °C yalnız varsayım.
   - **Belgeli pil neyi değiştirir?** Jauch LP503030JU [33] 15–45 °C'de bizim akımımıza izin veriyor. Alınırsa satır "aykırı"dan "deney ister"e iner. 15 °C'nin altında akımımız fazla gelir; bunu yalnız "soğukta şarj etme" kuralı önler.
   - **Bedeli:** en pahalı hesap kargosuz bile 15.138 TL olur, sınır 15.000 TL. Pil yuvası 0,1 mm yükselir. Türkiye'ye gönderilip gönderilmediği doğrulanamadı. Kararı kullanıcı verir.
   - **O zamana kadar:** şarj yalnız gündüz, gözetim altında ve en çok 25 °C odada.
3. **Siber güvenlik eksikleri.** Satış olmadığı için bugün bağlamıyor. Bütün liste [EN303645.md](EN303645.md) içinde.
   - **Ekip kararı:** açık bildirme yolu, cevap ve düzeltme süreleri, destek süresi, açıkları kimin izleyeceği. Öneriler [SECURITY.md](../../SECURITY.md) taslağında; ekip onaylayana kadar "yok" sayılır. Güncelleme anahtarını kimin saklayacağı da yazılmalı.
   - **Kart denemesi:** kablosuz güncelleme (önce imza anahtarı üretilir) ve v13'te Bluetooth'la kurulum. Şifreli bellek ile güvenli açılış geri alınamaz; önce yedek kartta denenir, yarışmadan önce açılmaz. O zamana kadar saati eline geçiren, Wi-Fi parolasını ve belirteci kabloyla okuyabilir.
   - **Bilerek açık:** güncelleme kendiliğinden kurulmaz, çünkü saat yeniden başlarken alarm ve SOS çalışmaz. Sertifikanın tarihine bakılmaz, çünkü süresi dolunca acil çağrı da kesilirdi.
   - **Daha yapılmadı:** rızanın tarihli kaydı ve Bluetooth eşleşmesinde sesle okunan kod.
4. **Okulun yazacağı yerler.** Formlarda veri sorumlusu ve hukuki sebep boş. Bunları okul doldurmadan form kullanılmaz.
5. **Satıcı belgeleri.** Pil hücresi, UN 38.3 özeti, LED, şarj ucunun kaplaması, silikon ve kayış. Reçinenin adayı belli; baskıcının hangi reçineyi kullandığı sorulacak.
6. **Su deneyi yapılmadı.** Sonuncusu tamamlanmış saatle yapılacak; su girerse saat bozulabilir.

## 26 Aralık'ta düzeltilenler

- **Gece şarjı:** v13, v14 ve [özellik listesi](../SAAT_OZELLIKLERI.txt) artık "gece ve gözetimsiz şarj yok" diyor.
- **Pil yuvası:** bant hariç 0,5 mm şişme payı verildi.
- **Yazılım koruması:** boşta kamera kapanıyor, canlı bakış işlemci 50 °C'ye gelince duruyor; sıcaklık okunamazsa süreyle çalışıyor. Bilgisayarda denendi, kartta denenmedi.
- **Isı anahtarı:** 40 °C'lik seçildi. Şarj kesilirse saat bunu söylüyor (kartta denenmedi).
- **Reçine:** sertlik ve deri şartı yazıldı.
- **Su hedefi:** "IP67" yerine "IPX7". Toz için sınıf söylenmiyor.
- **Nem kâğıdı:** kobaltsız.
- **Mıknatıs:** kalp pili için 15 cm uyarısı v13 ve v14 belgesinde, formlarda ve risk belgesinde.
- **Sergi etiketi:** metni yazıldı; daha basılmadı.
- **Formlar:** aydınlatma ile açık rıza ayrıldı, kanundaki haklar ve 72 saat kuralı eklendi.
- **Siber güvenlik:** saat "Hangi modelsin?" sorusuna cevap veriyor; sunucu kısa ya da tekdüze belirteçle açılmıyor; v13 ve v14'te Bluetooth'tan şifresiz yazma kapatıldı. Kartta denenmedi.
- **Tıbbi cihaz sözü:** v13, v14, sözleşme ve yarışma belgelerinde "tıbbi cihaz olarak sunulmaz" oldu.
- **Su deneyinin sırası:** v13'ün listesine son adım olarak tamamlanmış saatle aynı deney eklendi.

## Su ve toz

| Standart | Ne ister | Bizde ne var | Sonuç | Eksikse |
|---|---|---|---|---|
| IEC 60529 m. 14.2.7 (IPX7) [1] | Alçak cihazın en alt noktası 1 m derinde, 30 dakika; suyla fark en çok 5 °C | v13 "Deney sırası" 1. adım aynısını yazıyor | **uyuyor (masa başı)**, su deneyi yapılmadı | Ekip: boş gövdeyle deney |
| IEC 60529 m. 11.2 ve 11.5 [1] | Deney, bütün parçaları takılı temiz ve yeni örnekle yapılır; boş kutu denenirse son ürünün de aynı korumayı verdiği ayrıca sağlanır | İlk üç deney boş gövdeyle, **ön denemedir**; son adım tamamlanmış saatle aynı deney (26 Aralık'ta eklendi) | **deney ister** | Ekip: son adım. "IPX7" ancak ondan sonra söylenir |
| IEC 60529 m. 13.4 ve 13.6 (toz) [1] | İlk hane 6 için toz kabini | Hedeften çıktı (26 Aralık'ta düzeltildi) | **uygulanmaz**: toz iddiası yok | "IP67" denmez |
| IEC 60529, ikinci hane [1] | 7 ve 8, hortum jetini (5 ve 6) kapsamaz | v13 duşu ve jeti hedef dışı sayıyor; [IP hesabı](../mechanical/IP_HESABI.md) da öyle | **uyuyor (masa başı)** | — |
| Aynısı, PoC | — | Gövde açık; hesapta IP20, IPX0 | **uygulanmaz**: su iddiası yok | PoC ıslatılmaz |

2. ve 3. adımlar (sıcak gövde, su altında tuşa basma) standartta yok; bizim eklediğimiz, daha zor denemelerdir.

## Pil ve şarj

Pil değişti: PX503030 tükendi, yeni aday Sertec 503030 (30 × 30 × 5 mm, 450 mAh, korumalı).

| Standart | Ne ister | Bizde ne var | Sonuç | Eksikse |
|---|---|---|---|---|
| IEC 62133-2 m. 5.4 ve 5.6.1 [2] | Pil; akım, gerilim ve sıcaklık sınırları içinde şarj edilsin, sınırları hücre üreticisi versin | Akım ≈110 mA, 4,2 V. Şarj yongasında pil sıcaklığı girişi yok [3]. Pile yapışık 40 °C'lik ısı anahtarı seçildi; payı bilinmiyor, 35–45 °C arasında açabilir [32]. Hesapta pil 25 °C odada 29–33, 35 °C odada 39–43 °C. USB-C'den şarj anahtarı atlar; kapak kapanınca o uca ulaşılamaz | **aykırı**: hücrenin sınırı bilinmiyor | Belgeli hücre ("Açık kalanlar" 2). Gelen anahtarın açma sıcaklığı ölçülür; 37–43 °C dışında açan kullanılmaz |
| Hücrenin kendi belgesi | En yüksek şarj akımı ve sıcaklığı | Sertec'in veri sayfası **bulunamadı**; satıcı sayfası akım ve sıcaklık sınırı yazmıyor [4] | **deney ister** (belge) | Ekip satıcıdan ister ya da belgeli hücre seçer |
| Kendi kuralımız: gözetimli şarj | Gece ve başında kimse yokken şarj yok ([risk belgesi](../tubitak-2204a/etik/RISK_DEGERLENDIRMESI.md), 2. bölüm) | v13, v14 ve özellik listesi aynı şeyi söylüyor. Bir şarj ≈20 saat gidiyor (hesap; kötü durumda 4,9) | **uyuyor (masa başı)**; 26 Aralık'ta düzeltildi | Risk belgesinin "yanmaz yüzey" şartı v13'ün istasyonu için de yazılmalı |
| Ters bağlama | Standart maddesi **bulunamadı**; modül belgesi korumasının olmadığını yazıyor [5] | Pil soketi sığmadı, pil lehimleniyor | **deney ister** | Lehimden **önce** kutuplar ölçülür, teller tek tek soyulur |
| Şişme payı | Sınır değer **bulunamadı**; kendi payımız kalınlığın %10'u | 5 mm pile bant hariç 0,5 mm | **uyuyor (masa başı)**; 26 Aralık'ta düzeltildi | Gelen pil kumpasla ölçülür |
| UN 38.3 [6] | Pil taşınmadan önce deneylerden geçer; deney özeti istenince verilir | Özet elimizde yok | **deney ister** (belge) | Satıcıdan istenir. Deneyi biz yapmayız |
| TÜBİTAK sergi kuralı: 2026 final açıklaması, m. 20 ([F26](../tubitak-2204a/UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md)) | Yanıcı ve patlayıcı madde getirilmez | Pil için yazılı soru hazır; sergide şarj yok | **uyuyor (masa başı)**, cevap bekleniyor | Danışman soruyu gönderir. 2027 açıklaması çıkınca yeniden bakılır |
| AB Pil Tüzüğü 2023/1542 m. 11 [31] | 18 Şubat 2027'den sonra satılan üründe pili kullanıcı çıkarabilsin. Sızdırmaz giyilebilir cihazda, güvenlik gerektiriyorsa, bağımsız bir usta çıkarabilsin yeter | Kapak yapışık, pil lehimli; değişim için silikon kesilip yeniden yapılıyor | **uygulanmaz**: Türkiye'de geçerli değil, satış yok | Ürünleşirse: ustanın kasayı bozmadan pili değiştirebildiği gösterilir |

**≈20 saatlik pil bu kuralla bağdaşır mı?** Beklenen kullanımda evet: her gün, yanında biri varken ≈4 saat gündüz şarjı yeter; kötü durumda hayır, gündüz şarjı yetişmez.

**İstasyonda** saat 30 saniye sonra uyur. Anahtar şarjı keserse pil 4,0 V'un altındayken en geç ≈65 dakikada "Saat şarj olmuyor" der ([ChargeWatch.h](../../firmware/poc/ChargeWatch.h)); gece ve sessiz kipte bunu istasyondan alınınca söyler. Benzetimle denendi, kartta denenmedi.

PoC'de de pil sıcaklığı ölçülmüyor. Onu gözetimli şarj ve ≈125 mA'e düşürülen akım koruyor; direnç ilk pilli denemeden önce değiştirilmeli.

## Deri, ısı ve elektrik

| Standart | Ne ister | Bizde ne var | Sonuç | Eksikse |
|---|---|---|---|---|
| IEC 62368-1, dokunma sıcaklığı [7] | 8 saatten uzun takılan yüzey 43–48 °C'yi, 1 dakika ile 8 saat arası değen yüzey 48 °C'yi aşmasın | v13'te kartın en sıcak yüzü bileğe bakıyor; açık havada 77,9 °C ölçülmüş [5]. Kapalı kasa **hesabında** bugünkü yazılım 48 °C'yi hiçbir kipte aşmıyor; 43 °C'yi ard arda okurken ve hep ses dinlerken, en çok 35 °C odada, aşabiliyor (aşağıdaki tablo) | **deney ister** | Kapak yapışmadan önce ısınma deneyi ([v13, "Isı"](../../hardware/v13-modullu/README.md#isı)) |
| Kendi hedefimiz: bilek yüzü en çok 40 °C | Sürekli takılan saat rahatsız etmesin, sınıra pay kalsın | Yazılım koruması yazıldı ([PocRuntime.h](../../firmware/poc/PocRuntime.h), `closedCase`). Hesapta uyku ve tek okuma tutuyor; ard arda okuma, ses dinleme ve canlı bakış aşabiliyor | **aykırı** (hesapla) | Ölçüm karar verir. Tutmazsa bu işlevler kısalır ya da akım düşürülür |
| IEC 63203-406-1 [34] | Bileğe takılan cihazın deriye değen yüzünün sıcaklığı, deriyi taklit eden bir düzenekle ölçülsün | Kendi deneyimiz yazıldı; ilk deneme insanda değil. Standardın yalnız kapsamı ve içindekiler sayfası okundu | **deney ister** | Isınma deneyinde saatin altına deri yerine geçen bir parça konur |
| ISO 10993-5 ve -10 [8] | Deriye değen malzeme hücreye zarar vermesin, tahriş ve alerji yapmasın | Önerilen reçine Formlabs BioMed Clear, bu deneyleri geçmiş. Geçen, üreticinin **numunesidir**; bizim saatimiz değil. Silikon ve kayış seçilmedi | **deney ister** (belge) | Baskıcıya reçinenin tam adı sorulur. Yıkama ve kürleme (60 °C, 60 dakika) aynen uygulanır |
| Kendi şartımız: reçinenin sertliği | Eğilme modülü en az 2,0 GPa, dayanımı en az 74 MPa; kapak 1 m suda ve 30 N parmakta kablo ezmesin | BioMed Clear 2,3 GPa ve 84 MPa [8]. Hesapta en az şartla parmak 23,9 MPa (sınır 24,7) zorluyor, kabloya 0,03 mm kalıyor; su ve parmak birlikte olunca kablo eziliyor ([levha.json](../../hardware/v13-modullu/levha.json), [v13_plate.py](../../scripts/hardware/v13_plate.py)) | **deney ister** | Deneme gövdesinin arkasına bastırılıp bakılır. Saat sudayken arkasına bastırılmaz |
| Nikel: REACH Ek 17, giriş 27 [9] | Deriye uzun süre değen metal haftada en çok 0,5 µg/cm² nikel bıraksın | Şarj uçları uç duvarda 0,4 mm gömülü, kaplaması bilinmiyor | **deney ister** (belge) | Kaplama satıcıya sorulur; uçların deriye değmediğine bakılır |
| Açık uçlar ve ter | Standart maddesi **bulunamadı** | İçte seri diyot var: pildeyken uçlarda gerilim olmaması gerekir. Islakken istasyona konmuyor | **uyuyor (masa başı)** | Ekip: uçlardaki gerilimi ölçer |
| Mıknatıs ve kalp pili [10] | FDA: mıknatıslı saat ve telefon, vücuttaki cihazdan en az 15 cm uzakta | Uyarı v13 ve v14 belgesinde, iki formda ve risk belgesinde | **uyuyor (masa başı)**; 26 Aralık'ta düzeltildi | Bizim mıknatısların alanı ölçülmedi |
| Kobalt klorür (nem kâğıdı) [11] | ABD Ulusal Toksikoloji Programı, çözünen kobalt bileşiklerini insanda kanser yapması beklenenler arasında sayıyor | v13 "kobaltsız nem kâğıdı" diyor | **uyuyor (masa başı)**; 26 Aralık'ta düzeltildi | Alırken etikette "kobaltsız" yazısına bakılır |

**Bilek yüzü kaç derece olur?** Bugünkü yazılım, saat kolda. **Hesaptır, ölçüm değildir**; ayrı yazılmış ikinci bir hesap kesintisiz canlı bakışta yakın sonuç verdi ([isi-sonuc.json](../../hardware/v13-modullu/isi-sonuc.json), [v13_heat.py](../../scripts/hardware/v13_heat.py)). Belirsiz girdilerle 1000 birleşim denendi. Son üç sütun, sınırı aşan birleşimlerin payıdır; ilk sayı 25, ikincisi 35 °C oda içindir.

| Kip | 25 °C oda | 35 °C oda | 40 °C'yi aşan, % | 43 °C'yi aşan, % | 48 °C'yi aşan, % |
|---|---|---|---|---|---|
| Uyku, kamera kapalı | 31–36 °C | 33–37 °C | 0 / 0 | 0 / 0 | 0 / 0 |
| Bilek kıpırdıyor, iş yok | 34–40 °C | 35–41 °C | 2 / 11 | 0 / 1 | 0 / 0 |
| Tek okuma | 34–39 °C | 35–40 °C | 0 / 4 | 0 / 0 | 0 / 0 |
| Ses dinleme hep açık | 35–42 °C | 37–44 °C | 14 / 41 | <1 / 5 | 0 / 0 |
| Yarım saat ard arda okuma | 38–43 °C | 38–44 °C | 54 / 75 | 2 / 11 | 0 / 0 |
| Canlı bakış, yol uyarısı | 37–41 °C | 37–41 °C | 13 / 22 | 0 / 0 | 0 / 0 |

- **Bu sayılar neye bağlı?** İşlemcinin sıcaklık algılayıcısı 5 °C düşük okursa canlı bakış 43–44, ard arda okuma 44–45 °C'ye çıkar. Güneş hesapta yok.
- **Eski yazılım:** canlı bakış 40–50 °C'ydi (25 °C oda); yeni yazılım yüklenmeden saat takılmaz.
- **Şarjdan çıkan saat:** 25 °C odada arkası 36–43 °C; soğumadan takılmaz.
- **Sınırların kaynağı:** 48 °C'yi iki ikinci el kaynak yazıyor. 43–48 °C aralığını yalnız biri yazıyor ve neye göre değiştiğini söylemiyor; biz alt ucu aldık. Standardın kendi tablosu açık önizlemede yok (2018 baskısında Tablo 38, sonrakinde Tablo 37).

## Radyo ve siber güvenlik

| Standart | Ne ister | Bizde ne var | Sonuç | Eksikse |
|---|---|---|---|---|
| Telsiz Ekipmanları Yönetmeliği (2014/53/AB) m. 11(2) [12] | Belgesiz cihaz, satılmayacağını yazan görünür bir işaretle ve parazite karşı önlemle sergilenir | Etiket metni ve telsiz önlemi [sergi listesinde](../tubitak-2204a/POSTER_VE_SUNUM_TASLAGI.md) (5.1) ve risk belgesinde | **uyuyor (masa başı)**; 26 Aralık'ta düzeltildi | Etiket basılıp cihaza takılır, aynısı kart olarak yanına konur |
| Aynı yönetmelik m. 5 [12] | Satılan cihaz güvenli olsun, parazit yapmasın, uygunluk belgesi olsun | Satış yok. Modülün belgesi yalnız Seeed'in sattığı hâli kapsar; kutu, anten ve besleme değişince sorumluluk bizde [5] | **uygulanmaz** (bugün) | Ürünleşirse laboratuvar. "Modül CE'li, saat de CE'li" denmez |
| EN 300 328 m. 4.3.2.2.3 [13] | 2,4 GHz çıkışı anten kazancıyla en çok 20 dBm | Wi-Fi yazılımda 13 dBm; anten kazancı **bulunamadı** | **deney ister** | Ürünleşirse laboratuvar |
| EN 301 489-1 ve -17 [14] | Cihaz parazit yaymasın, parazitten bozulmasın | Ölçüm yok | **deney ister** | Aynı |
| IEC 62479 / EN 50663 [15] | Gücü 20 mW'ı geçmeyen vericide ayrı ışınım ölçümü gerekmez | 13 dBm ≈ 20 mW ve sürekli yayın yok. Bluetooth gücü kodda ayarlanmıyor | **uyuyor (masa başı)**, sınıra yakın | — |
| EN 18031 ve BTK taslak tebliği [16] | İnternete bağlanan ve kola takılan telsizde ağ ve kişisel veri koruması | Okuduğumuz tebliğ taslaktı; standart metni ücretli, okunmadı. Alttaki EN 303 645 listesi bunun yerine geçmez | **uygulanmaz** (bugün) | Ürünleşirse metin alınır, madde madde bakılır |
| EN 303 645 V3.1.3 [17] | Ortak parola olmasın; açık bildirme yolu, destek süresi ve model adı belli olsun; güncelleme, bağlantı ve saklanan gizli bilgi korunsun; veri silinebilsin | **Var:** ortak parola yok (5.1-1), saat modelini söylüyor (5.3-16), algılayıcılar yazılı (5.8-3), silme yolu kılavuzda (5.11-3). **Yarım:** imzalı güncelleme yazıldı, ama anahtarı üretilmedi ve kartta denenmedi (5.3-2, 5.3-10); bağlantı şifreli, ama sertifikanın tarihine bakılmıyor (5.5-1); Bluetooth eşleşmesi kimlik sormuyor (5.5-5, 5.5-6); fabrika ayarı telefon istiyor (5.11-1). **Yok:** bildirme yolu ve süreler (5.2-1), destek süresi (5.3-13), şifreli bellek (5.4-1), kapalı hata ayıklama ucu (5.6-4A), rızanın tarihli kaydı (6-3B) | **aykırı**, bir bölümü; satış olmadığı için bugün bağlamıyor | Bütün maddeler: [EN303645.md](EN303645.md). Kim neyi kapatır: [açık kalanlar, 3. madde](#açık-kalanlar) |

## Işık

| Standart | Ne ister | Bizde ne var | Sonuç | Eksikse |
|---|---|---|---|---|
| IEC 62471 [18] | Lamba göz tehlikesine göre sınıflanır. En güvenli sınıfta mavi ışık sınırı 100 W/(m²·sr) | v13'te "3 mm beyaz LED"; modeli ve belgesi yok | **deney ister** (belge) | Risk sınıfı yazan LED alınır. Işık göze tutulmaz |

## Tıbbi cihaz sınırı

| Kural | Ne ister | Bizde ne var | Sonuç | Eksikse |
|---|---|---|---|---|
| Tıbbi Cihaz Yönetmeliği m. 3 [19] | "Sakatlığın kompanse edilmesi" için yapılan alet de tıbbi cihaz sayılabilir. Karar; etikete, kılavuza ve tanıtım sözüne bakılarak verilir | v13 ve yarışma belgeleri "tıbbi cihaz olarak sunulmaz" diyor (26 Aralık'ta düzeltildi). Benzer ürün OrCam Read, kılavuzunda sınıf 1 tıbbi cihaz kurallarını karşıladığını yazıyor [20]. AB kılavuzu ise sesli trafik ışığı, özel musluk gibi yardımcıları tıbbi cihaz saymıyor [21] | **uygulanmaz** (satış yok) | Ürünleşirse sınıfı TİTCK'ya sorulur |
| Aynı yönetmelik m. 21(3) [19] | Belgesiz tıbbi cihaz da sergide görünür işaretle gösterilir | Sergi etiketi bunu da karşılıyor | **uyuyor (masa başı)**; 26 Aralık'ta düzeltildi | Etiket basılır |
| İlaç etiketi okuma | Madde **bulunamadı**. OrCam, kullanıcısına ilaç etiketi okutmamasını söylüyor [20] | İki okuyucu denetimi ve "eczacıya sorun" uyarısı var | **uyuyor (masa başı)** | Jüri sorarsa: "Bu yüzden tek okuyucuya güvenmiyoruz ve eczacıya yönlendiriyoruz." |

## Kişisel veri ve yapay zekâ

| Kural | Ne ister | Bizde ne var | Sonuç | Eksikse |
|---|---|---|---|---|
| KVKK İlke Kararı 2026/347 [22] | Aydınlatma ve açık rıza ayrı metin, ayrı beyan olsun | [Gönüllü](../tubitak-2204a/etik/GONULLU_KATILIM_FORMU.md) ve [veli](../tubitak-2204a/etik/VELI_ONAM_FORMU.md) formunda ayrı bölüm, ayrı imza | **uyuyor (masa başı)**; 26 Aralık'ta düzeltildi | Okul onaylar |
| KVKK m. 10 ve 11 [23] | Veri sorumlusu, amaç, aktarım, hukuki sebep ve kişinin hakları yazsın | Amaç, aktarım ve dokuz hak yazıldı. Veri sorumlusu ve hukuki sebep yeri boş | **aykırı**, okul doldurana kadar | Okul idaresi doldurur; form o zamana kadar kullanılmaz |
| KVKK m. 6 [23] | Sağlık verisi özel korunur | Görme durumu için ayrı izin kutuları var | **uyuyor (masa başı)** | Okul onaylar |
| KVKK m. 12(5), Kurul kararı 2019/10 [24] | Veri sızarsa Kurula en geç 72 saatte, kişiye en kısa sürede haber | [Veri planı](../tubitak-2204a/etik/VERI_YONETIMI_VE_KVKK.md) 7. bölümde yazıyor | **uyuyor (masa başı)**; 26 Aralık'ta düzeltildi | — |
| AB Yapay Zekâ Yasası m. 50 [25] | Kişi yapay zekâyla konuştuğunu bilsin | Yasa Türkiye'de geçerli değil, AB'de satış yok | **uygulanmaz** | Yine de ilk kurulumda söylenmesi iyi olur |

Araştırma için KVKK m. 28'de istisna olabilir. Buna ekip değil, okul ya da hukukçu karar verir.

## Tuş, titreşim ve ses

**EN 301 549 bizi bağlamıyor, iyi örnek olarak kullandık.** Eski sürüm (V3.2.1) kamu alımları için yazılmıştı. Yeni sürüm (V4.1.1, Eylül 2026) iki AB yasasını destekliyor: kamu siteleri yönergesi (2016/2102) ve Avrupa Erişilebilirlik Yasası (2019/882) [26]. Aynı sürüm, yalnız engelliler için yapılan yardımcı cihazları kapsam dışında bırakıyor; saatimiz böyle bir cihaz. Aşağıdaki numaralar V4.1.1'dendir, ayraç içindekiler V3.2.1'den.

| Standart | Ne ister | Bizde ne var | Sonuç | Eksikse |
|---|---|---|---|---|
| EN 301 549 m. 5.5 (5.5.2) | Tuş, görmeden ve basmadan elle bulunsun | OKU yuvarlak ve çukur, DUR çubuk ve kabarık; ortaları arası 10,7 mm | **uyuyor (masa başı)** | Görmeyen kullanıcıyla deneme (izinli) |
| m. 8.4.2.1 (5.5.1) | Kavramak, sıkmak ya da bilek çevirmek zorunlu olmasın | Tuşlar tek parmakla; bilek hareketi yalnız seçenek. Kamera kapağı tek parmakla itiliyor | **uyuyor (masa başı)** | Basılan parçada denenir |
| m. 8.4.2.2 | Kuvvet en çok 22,2 N | Tuş 1,57 N, silikon zarın payı hariç; kamera kapağı ≈2,8 N (hesap; 0,8–4,7) | **uyuyor (masa başı)** | Basılan kasada ölçülür |
| m. 5.6.1 | İki durumlu parçanın durumu dokunarak ya da sesle anlaşılsın | Kamera kapağı kapanınca arkasındaki çizgiler ele geliyor; yazılım kapağın durumunu bilmiyor | **uyuyor (masa başı)** | Kullanıcıyla: açık mı, kapalı mı anlaşılıyor mu? |
| m. 5.9 | İki tuşa birlikte basmanın başka yolu olsun | Acil çağrı iki tuşla ya da "imdat" sözüyle | **uyuyor (masa başı)** | — |
| m. 5.1.3.4 | Konuşma kesilebilsin ve yinelenebilsin | DUR keser, OKU'ya iki basış yineler | **uyuyor (masa başı)** | — |
| m. 5.1.3.12 | Ses en az 65 dBA'ya çıkabilsin | 3 düzey var; ses filmi arkasında ölçülmedi | **deney ister** | Ses ölçerle; ölçüm uzaklığı maddede yazmıyor |
| ISO 24503 m. 3.2.1, Tablo 1 ve 2 [27] | Başlatan tuşta nokta (çap 0,8–2,0, yükseklik 0,4–0,8 mm); durduran tuşta çubuk (en 0,8–2,0, boy enin 5–10 katı, yükseklik 0,4–0,8 mm) | OKU'da nokta 1,5 × 0,6; DUR'da çubuk 0,9 × 5,0 × 0,6 mm | **uyuyor (masa başı)**; standardın tamamı okunmadı | Baskı payı ölçülür. "ISO 24503'e uygun" denmez |
| ISO 9241-920 [28] | Titreşimle bilgi verirken izlenecek yol | Ücretli, yalnız kapsamı okundu | **deney ister** | Titreşimler kullanıcıyla ayırt ettirilir |
| ISO 24501 [28] | Aletlerin bip sesi, gürültüde de duyulacak yükseklikte olsun | Alarm sesimiz var; yöntem bölümü okunmadı | **deney ister** | Farklı yaşta kişilerle duyulma denemesi |
| ISO 7731 [29] | İş yerlerindeki tehlike sesi | Saat tehlike alarmı değil, "acil durum cihazı değildir" yazıyor | **uygulanmaz** | — |

## v14'te farklı olan

- **Kart çizimi:** [STANDART_DENETIMI.md](../../hardware/v14-anakart/STANDART_DENETIMI.md). Üreticinin zorunlu sınırları tutuyor. Beş nokta önerinin ya da ikinci el kuralın altında: geçiş halkası, delik bakırı, sık dizilen parçalar, ped içindeki geçişler, macun kalıbı. Kısa özeti [v14 belgesinin](../../hardware/v14-anakart/README.md) "Bilinen eksikler" bölümünde.
- **Pil sıcaklığı:** 26 Aralık'ta düzeltildi. Pile yapışık ısı ölçer artık şart. Şarj ≈45 °C'de ve ≈5 °C'de duruyor (hesap; payı ± birkaç derece). v13'ten iyi, ama hücre belgesi yine yok: **deney ister**.
- **Soğukta şarj:** 5–15 °C arasında akım düşmüyor, yazılımı yazılmadı. Saat 15 °C'nin altında şarj edilmez.
- **Isı koruması:** bu kartın hareket sensörünün sıcaklığı kullanılmıyor; işlemci sınırı ve süre çalışıyor.
- **Nabız:** yalnız istenince ölçer; yorumlamaz, kaydetmez. "Normal", "tehlikeli" denirse tıbbi cihaz sayılma olasılığı artar (bizim yorumumuz). Belgede "tıbbi cihaz olarak sunulmaz" yazıyor (26 Aralık'ta düzeltildi). Sensör penceresi deriye değer: malzeme satırı burada da geçerli.
- **Konum:** alıcı için EN 303 413 [30] eklenir. **Uygulanmaz** (satış yok).
- **Radyo:** kart bizim olduğu için v13'ten daha çok ölçüm ister. Wi-Fi modülünün belgesi saati kapsamaz.

Telefon uygulamasının denetimi: [ERISILEBILIRLIK_DENETIMI.md](../../apps/android/ERISILEBILIRLIK_DENETIMI.md) (EN 301 549 V4.1.1, m. 11).

## Okuyamadıklarımız

- **IEC 62368-1'in sınır tablosu** önizlemelerde yok, yalnız adı var. Dokunma sıcaklığı sınırları ikinci el kaldı.
- **Tam metni ücretli:** IEC 62368-1, IEC 62471, ISO 10993, EN 18031, EN 50663. Bunlarda ikinci el kaynak ya da özet kullanıldı.
- **Yalnız açık önizlemesi okundu:** IEC 62133-2, IEC 62479, IEC 63203-406-1, ISO 24503, ISO 9241-920, ISO 24501. Şarj sıcaklığı değerleri önizlemede yok; bu yüzden sayı yazmadık.
- **IEC 60529**, Hindistan'ın birebir kabulünden (IS/IEC 60529:2001) okundu; sonraki değişiklikler görülmedi.
- **AB Pil Tüzüğü'nün ana metni** açılamadı (AB sitesi cevap vermedi). İstisna maddesi, değişikliği yapan Komisyon metninden okundu.
- **Bulunamadı:** pil hücresinin veri sayfası, LED'in belgesi, antenin kazancı, şarj konnektörünün kaplaması.

## Kaynaklar

1. [IS/IEC 60529:2001](https://law.resource.org/pub/in/bis/S05/is.iec.60529.2001.pdf)
2. [IEC 62133-2:2017, önizleme](https://cdn.standards.iteh.ai/samples/21479/64165776fdae47ef8668043df988b073/IEC-62133-2-2017.pdf)
3. [SGM40567 şarj yongası](https://www.sg-micro.com/rect/assets/e95e555a-a8a2-4761-b86a-6554dff2d8ed/SGM40567.pdf)
4. [Sertec 503030, satıcı sayfası](https://www.pilpaketi.com/sertec-503030)
5. [XIAO ESP32-S3 belgesi 26.11.3](https://files.seeedstudio.com/wiki/XIAO/Seeed_Studio_XIAO_ESP32-S3_Series_Datasheet-26.11.3.pdf): pil bağlantısı, Tablo 6-10 (sıcaklık), s. 96–98 (belgeler)
6. [Siemens Energy, UN 38.3 deney özeti](https://assets.siemens-energy.com/dam/fe31204d-7397-4b6d-a0b2-b050014e4473/se-legal-requirements-test-summaries-according-38-3-un-manual-te-pdf_Original%20file.pdf); [Intertek, UN 38.3](https://intertek.com/batteries/un-38-3-testing) (ikinci el)
7. [Electronics Cooling, giyilebilir cihazlarda sıcaklık](https://www.electronics-cooling.com/2025/07/thermal-design-for-externally-worn-wearable-electronics/), Tablo 2; [UL notu, dokunma sıcaklığı](https://japan.ul.com/wp-content/uploads/sites/27/2014/06/1_techbrief_touchtemp.pdf) (2010, ilk baskı; yalnız 48 °C). İkisi de ikinci el; [standardın önizlemesi](https://www.vde-verlag.de/iec-normen/preview-pdf/info_iec62368-1%7Bed4.0.RLV%7Den.pdf)
8. [Formlabs BioMed Clear belgesi](https://cdn.shopify.com/s/files/1/2104/4351/files/2001432-TDS-ENUS-0.pdf) (2020)
9. [REACH Ek 17, giriş 27](https://webgate.ec.europa.eu/reqs2/public/v2/requirement/auxi/eu/32006R1907_cherest_annex_17_nickel_27.pdf)
10. [FDA, mıknatıslar ve kalp pili](https://www.fda.gov/radiation-emitting-products/cell-phones/magnets-cell-phones-and-smart-watches-may-affect-pacemakers-and-other-implanted-medical-devices)
11. [NTP, kobalt](https://ntp.niehs.nih.gov/sites/default/files/ntp/roc/content/profiles/cobalt.pdf)
12. [Telsiz Ekipmanları Yönetmeliği, RG 31295](https://www.resmigazete.gov.tr/eskiler/2020/11/20201105-6.htm)
13. [EN 300 328 V2.2.2](https://www.etsi.org/deliver/etsi_en/300300_300399/300328/02.02.02_60/en_300328v020202p.pdf)
14. [EN 301 489-17 V3.2.4](https://www.etsi.org/deliver/etsi_en/301400_301499/30148917/03.02.04_60/en_30148917v030204p.pdf) (yalnız kapsamı)
15. [IEC 62479, önizleme](https://cdn.standards.iteh.ai/samples/15198/dc6692ba4f514bd1875b78839d172e96/IEC-62479-2010.pdf); 20 mW değeri: [prEN 50663 tanıtımı](https://standards.iteh.ai/catalog/standards/clc/13584ac1-cf9d-43a9-b39f-1912ee4dc2cf/pren-50663-2025) (arama özetinden)
16. [BTK tebliğ taslağı (2022/30/AB)](https://btk.gov.tr/s3/web-btk-site/7708c26c-5161-4919-8b3d-daa31d4ac8fb/2026/05/e31d616b-a700-4f06-8c09-3c9be054fb51.pdf)
17. [EN 303 645 V3.1.3](https://www.etsi.org/deliver/etsi_en/303600_303699/303645/03.01.03_60/en_303645v030103p.pdf)
18. [ams OSRAM, LED'lerde göz güvenliği](https://look.ams-osram.com/m/1d720a7b18ab3fce/original/Details-on-photobiological-safety-of-LED-light-sources.pdf) (ikinci el)
19. [Tıbbi Cihaz Yönetmeliği](https://www.mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.38657.htm)
20. [OrCam Read kılavuzu](https://www.rehabmart.com/pdfs/read_new_web_%285%29_%281%29.pdf)
21. [MEDDEV 2.1/1](https://ec.europa.eu/docsroom/documents/10278/attachments/1/translations/en/renditions/pdf) (eski yönerge için yazıldı)
22. [KVKK İlke Kararı 2026/347, haber](https://www.alomaliye.com/2026/03/24/kvkkdan-yeni-ilke-karari-acik-riza-metni-ile-aydinlatma-metni-artik-ayri-duzenlenmeli/); [Aydınlatma Tebliği](https://resmigazete.gov.tr/eskiler/2018/03/20180310-5.htm)
23. [6698 sayılı Kanun](https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6698.pdf)
24. [Kurul kararı 2019/10](https://www.alomaliye.com/2019/01/24/kvkk-karari-2019-10-kisisel-veri-ihlali-bildirim-usul-ve-esaslari/)
25. [AB Yapay Zekâ Yasası m. 50, açıklama](https://artificialintelligenceact.eu/transparency-rules-article-50/) (ikinci el)
26. EN 301 549: [V4.1.1](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf) (kapsamı m. 1), [V3.2.1](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/03.02.01_60/en_301549v030201p.pdf)
27. [ISO 24503:2011, önizleme](https://cdn.standards.iteh.ai/samples/46173/79fe107037fa428497748337079bcf59/ISO-24503-2011.pdf)
28. [ISO 9241-920:2024, önizleme](https://cdn.standards.iteh.ai/samples/80751/dfcfd042288647e9bdcf511fcbc28074/ISO-9241-920-2024.pdf); [ISO 24501:2010, önizleme](https://cdn.standards.iteh.ai/samples/46171/22faffb40afd4f44b4654dbe5e53bd12/ISO-24501-2010.pdf)
29. [ISO 7731 tanıtımı](https://standards.iteh.ai/catalog/standards/cen/59e3b6c6-4dae-4764-8cbe-78940040f331/en-iso-7731-2005) (arama özetinden)
30. [EN 303 413 V1.2.1](https://www.etsi.org/deliver/etsi_en/303400_303499/303413/01.02.01_60/en_303413v010201p.pdf)
31. [Komisyon metni C(2026) 5031, 14 Temmuz 2026](https://data.consilium.europa.eu/doc/document/ST-12056-2026-INIT/en/pdf) (yayımlanan hâli 2026/1770: [Komisyon sayfası](https://environment.ec.europa.eu/topics/waste-and-recycling/batteries_en)); 18 Şubat 2027 tarihi: [Cooley](https://products.cooley.com/2025/02/13/european-commission-publishes-guidance-on-eu-batteries-regulation-removability-requirements/) (ikinci el)
32. [KSD9700 40 °C, satıcı sayfası](https://www.motorobit.com/ksd9700-250v-5a-nc-40-c-metal-thermostat) (payı yazmıyor); [Rui Chi KSD9700 belgesi](https://static.chipdip.ru/lib/634/DOC009634768.pdf) (±3 ya da ±5 °C)
33. [Jauch LP503030JU belgesi](https://jauch.com/downloadfile/6656dfa0259dd598ff0561692b13c1f98/lp503030ju.pdf)
34. [IEC 63203-406-1:2021, önizleme](https://normy.normoff.gov.sk/norma/134637/nahlad)
