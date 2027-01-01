# v13: hazır modüllü, suya dayanıklı olması hedeflenen saat ve şarj istasyonu

1 Ocak 2027. **Çizim ve hesaptır; saat yok.** Modüller alıma hazır, saat değil: [alım listesi](SIPARIS.md), [küçük devre](DEVRE.md). Sunulacak saat budur (kullanıcı kararı, 23 Aralık). Üç şartı var: görme engelli kullanıcıya göre düşünülmüş, istasyonuyla birlikte tek adedi 15.000 TL'nin altında, suya dayanıklı. Yazılım 24 Aralık'ta bu karta uyarlandı ve derleniyor. [Kasa ve kamera kapağı](#kasa-ve-kamera-kapağı) 26 Aralık'ta çizildi. Parça alınmadı, hiçbir şey basılmadı, kartta denenmedi, ölçülmedi. Bedel hesapta sınırın altında: 10.210 TL, her kalem birden en pahalı çıkarsa 14.851 TL. **Bir şart var:** işlemci kartını satan mağaza en az 100 $'lık sepet istiyor; sepetin kalanı bu bedelde değildir ([bedel](#tek-saatin-bedeli)). [Final ürün kuralı](../../docs/architecture/FINAL_URUN.md) burada da geçerli: 4 Ocak başvurusundan önce ekipten süre ya da para istemez, raporda yapılmış gibi anılamaz.

## Neden

Rev A kartı tek adet yaptırılınca pahalıdır: kurulum, şablon ve 5 kartlık en az sipariş tek saate biner. Aynı işi gören hazır modülle bu giderler ortadan kalkar.

| Yol | Tek saat | Aynı siparişte 2 saat, saat başı | 5 saat, saat başı |
|---|---:|---:|---:|
| Rev A + v84, JLCPCB | ≈26.000 TL | ≈15.500–18.000 TL | ≈10.700–16.100 TL |
| Rev A + v84, PCBWay öğrenci indirimi onaylanırsa | ≈19.000 TL | ≈12.000–14.000 TL | hesaplanmadı |
| **Hazır modüllü saat (bu klasör)** | **10.210 TL (en çok 14.851 TL)** | daha az | daha az |

Rev A satırları kaba tahmindir (hesaplayıcı fiyatı, %25–35 vergi varsayımı, 1 $ ≈ 51,5 TL). PCBWay satırı ayrıca kartın daha kaba deliklerle yeniden çizilmesini ister.

## Tek saatin bedeli

Kalem kalem kayıt: [maliyet.json](maliyet.json). Hesap: `python3 scripts/hardware/v13_module_cost.py`.

| Grup | Beklenen | Yüksek |
|---|---:|---:|
| Elektronik modüller ve ısı anahtarı (KDV dahil) | 2.937 TL | 3.319 TL |
| Küçük parça, kablo, lehim, ısı pedi | 433 TL | 604 TL |
| Su geçirmezlik ve şarj konnektörü | 798 TL | 1.423 TL |
| Gövde: 2 deneme, 2 reçine baskı, kamera kapağı, tuş kalıbı, kayış | 1.700 TL | 2.380 TL |
| Şarj istasyonu: baskı, ağırlık, kaymaz taban | 220 TL | 400 TL |
| Ücretli lehim, montaj ve sızdırmazlık | 2.000 TL | 3.500 TL |
| Kargo (4 mağaza) | 420 TL | 750 TL |
| **Toplam, %20 beklenmedik giderle** | **10.210 TL** | **14.851 TL** |

- **En pahalı hesapta sınıra 149 TL kalıyor.** Bu değer, bütün kalemler birden en pahalı çıkarsa geçerlidir; beklenen bedel sınırın 4.790 TL altındadır.
- **1 Ocak'ta ne değişti?** Küçük parçalar tek tahmin satırından çıkarılıp devreye göre tek tek yazıldı ve fiyatları okundu. Yedek parçalar eklendi (üç ısı anahtarı, ikinci yükselteç, ikinci reed anahtar). MAX98357 yedeği en pahalı hesaptan çıktı: üç bacak ister, bu saatte boşta tek bacak var.
- **26 Aralık'ta ne değişti?** Isı anahtarı, ısı pedi, kamera kapağı ve tuş kalıbı en pahalı hesaba 258 TL ekledi ve onu 15.200 TL'ye çıkardı. Önceki pil (Power-Xtra PX503030) dört mağazada tükenmişti. Aynı ölçüde, stokta olan bir pil bulundu (Sertec 503030); hem kendisi hem kargosu daha ucuz. Yükselteç de zaten kullanılan mağazadan alınıyor.
- **Önerilen yol: montajı kendimiz, prototipin aletleriyle yaparız:** 7.810–10.651 TL. İşçilik ve yeni alet ödenmez, sınıra en az 4.349 TL pay kalır. Bedeli: sızdırmazlık da bizim işimiz olur; su deneyi geçmeden saat suya sokulmaz. Karar ekibin.
- **Ücretli montajın payı ince:** bütün fiyatlar %5 artarsa en pahalı hesap 15.000 TL'yi aşar ([karar denetimi](../../docs/verification/KARAR_DENETIMI.md), 3a). Yazılı teklif almadan bu yol seçilmez.
- **Teslim süresi:** Seeed Türkiye kart için 3–4 hafta yazıyor (1 Ocak'ta okundu). Saat bölge sergisine yetişecekse kart ocağın ilk günlerinde sipariş edilmeli.
- **Kendimiz yaparsak ama bütün aletler yeni alınırsa:** 11.170–14.851 TL.
- **Hem ücretli montaj hem bütün aletler:** 13.570–19.051 TL. İkisi birden gerekmez; saklamamak için yazıldı.
- **Seeed Türkiye'nin en az sepeti:** mağaza 100 $ + KDV'nin (≈6.212 TL) altında sipariş almıyor, kart 2.348 TL. Kalan ≈3.864 TL ile başka ürün alınması gerekir. Bu para da sayılırsa toplam 14.847–20.233 TL olur ve **üst değer sınırı aşar**. İki saat yapılırsa ya da yedek kart alınırsa sepet kendiliğinden dolar.
- **Belgeli ses zarı da alınırsa** (aşağıda): 12.370–18.811 TL.
- **Sokakta telefonsuz internet için cep modemi de alınırsa** ([aşağıda](#telefonsuz-internetten)): 14.530–20.371 TL, aylık hat ücreti ayrı. Üst değer sınırı aşar.
- **Sağ yan motoru da takılırsa** ([sola sol, sağa sağ titreşim](YON_TITRESIMI.md)): 10.970–16.170 TL. Üst değer sınırı aşar; montajı ekip prototipin aletleriyle yaparsa 8.210–11.250 TL.
- **İstasyona yer nasıl açıldı:** 100 gramlık lehim makarası ve büyük pasta yerine küçük tüp ve küçük pasta (≈315 TL az).
- **Okunan fiyat:** modüller, şarj konnektörü ve küçük parçalar. Hepsinin fiyatı ve stoğu 1 Ocak'ta ürün sayfalarından yeniden okundu; hepsi stoktaydı ([alım listesi](SIPARIS.md)). Pil mağazasının kargo ücreti de sayfada yazıyor.
- **Tahmin:** işçilik, baskı, kayış, öbür üç mağazanın kargosu, silikon, film, pencere, epoksi, ısı pedi, istasyonun dolgusu ve USB kablosu. Teklif alınmadı.
- **Dahil değil:** okumayı yapan ev bilgisayarı, yazılım emeği, USB şarj adaptörü, su ve ısı deneylerinin malzemesi.

En pahalı parça işlemci ve kamera kartıdır (Seeed XIAO ESP32-S3 Sense, 1.957 TL + KDV). Baktığımız Türkiye mağazaları içinde yalnız Seeed'in Türkiye mağazasında stokta görünüyordu; Robotistan, Motorobit, SAMM ve e-komponent'te tükenmişti. 1 Ocak'ta Robotistan ve Motorobit'te yine yoktu. 25 Aralık'ta üreticinin üç deposunda da tükenmiş görünüyordu.

## Görmeden kullanım

| İş | Tasarımdaki çözüm | Durum |
|---|---|---|
| Şarja koymak | [Şarj istasyonu](#şarj-istasyonu): kılavuza yaslayıp bırakmak yeter | Çizildi, denenmedi |
| Şarj olduğunu bilmek | Titreşim ve "Şarj başladı"; kötü oturursa "Şarj teması zayıf" | Yazılım bu karta uyarlandı; kartta denenmedi |
| Yol tarifinde solu sağdan ayırmak | Bugün yalnız ritim: sol `. .`, sağ `. —`. İsteğe bağlı ek: [kayışta sağ yan motoru](YON_TITRESIMI.md) | Çizildi, yapılmadı, denenmedi |
| Tuşları ayırmak | OKU yuvarlak ve çukur, DUR çubuk biçiminde ve kabarık; üstlerinde nokta ve çubuk işareti; ortaları arası 10,7 mm | [Çizildi](#tuşlar), basılmadı, denenmedi |
| Öbür elde baston varken kullanmak | Saatin takılı olduğu kol yeter: [bileği iki kez çevirmek](#tek-kolla-kullanım) dinletir, okutur, susturur | Yazılımı prototipte var, kapalı duruyor; yalnız benzetimle ölçüldü |
| Takmak | 22 mm esnek, cırtlı kayış; tek elle. Mıknatıslı kayış olmaz, içerideki sıfırlama anahtarını tetikler | Kayış seçilmedi |
| Yönünü bilmek | Kamera çıkıntısı ve tuşlar aynı uçta, elle bulunur | Dizilişte var |
| Ne olduğunu bilmek | "Pil az", "Bağlantı yok", "Okunamadı, tekrar dene" gibi sesler | Yazılım bu karta uyarlandı; kartta denenmedi |
| Yazıyı kadraja almak | Kadraj yönlendirmesi sesle söylenir; elin sırtı yazıya çevrilir | Sunucuda var; bu kameranın açısıyla denenmedi |
| Menüden seçmek | "Menüyü oku": bölümler sayılır, istenen bölüm ya da fiyat okunur; emin olunmayan fiyat söylenmez | Sunucuda var; [çizilmiş menülerle ölçüldü](BAKIS.md#menü-okuma) |
| Kırmızı ışığı öğrenmek | "Yola çıkıyorum" denir, kaldırımda durulup elin sırtı karşıya çevrilir: kırmızı ışık söylenir. Yeşil sorulmadan söylenmez, bastonun yerine geçmez | Sunucuda var; [çizilmiş karelerle ölçüldü](BAKIS.md#yol-uyarısı) |
| Yanlış doz ya da tarih duymamak | Emin olunmayan değer söylenmez | Sunucuda var |
| Kilitlenince açmak | Saatin köşesi istasyonun yan yüzündeki yuvarlak çukura değdirilir | Çizildi, denenmedi |
| Kameranın kapalı olduğundan emin olmak | Elle sürülen kapak. **Kapalıyken** arkasında tırtıklı sırt açılır; açıkken tırtık kapağın altında kalır | [Çizildi](#kamera-kapağı), basılmadı, denenmedi |
| İlk kurulum | Karekodla, telefondan bir kez | Yazılım prototipte var |
| Telefonu evde bırakmak | Saat bilinen Wi-Fi'ye ya da cep modemine kendisi bağlanır, sunucuya internetten ulaşır: [telefonsuz, internetten](#telefonsuz-internetten) | Yazılımı hazır; sunucuya internetten ulaşıldı, saatle denenmedi |

Bunların hiçbiri görme engelli bir kullanıcıyla denenmedi. İstasyonun ve tuşların biçimi önce basılı maketle, izinli bir oturumda denenmeli.

## Tek kolla kullanım

Sağ elde baston, saat sol bilekte: iki tuş da öbür eli ister. Bu yüzden komut, saatin takılı olduğu koldan verilir (kullanıcı kararı, 23 Aralık).

| Kol nerede? | Ne yapılır? | Saat ne yapar? |
|---|---|---|
| Aşağıda | Bilek iki kez hızlıca çevrilir | Titrer ve dinler. Söz bitince kendisi anlar; tuş basılı tutulmaz |
| Yukarıda, elin sırtı yazıya dönük | Bilek iki kez çevrilir, kol yaklaşık 1 saniye sabit tutulur | Kısa titrer, fotoğraf çeker, okur |
| Fark etmez, saat konuşuyor ya da çalışıyor | Bilek iki kez çevrilir | Susar, işi bırakır |
| Yol uyarısı açık | Bilek iki kez çevrilir | Soruyu dinler; uyarı kapanmaz, soru gelmezse sürer |

- **Acil yardım harekete bağlı değil.** Kol hareketi SOS'u ya da düşme alarmını başlatamaz, iptal edemez.
- Saat takılı değilken, menü açıkken ve bir tuş basılıyken hareket yok sayılır. Tuşlar aynen çalışır.
- **Göremediği yer:** saat, takılı olduğu elin tuttuğunu göremez. Kutuyu okutmak için kutu masaya konur ya da öbür elle tutulur.
- **Denenecek:** saati bileğin iç yüzüne takmak. O zaman kameraya bakmak için avuç karşıya çevrilir; hangisinin rahat olduğu kullanıcıyla sorulmalı.

**Ölçüm (yalnız bilgisayarda, yapay kol hareketleriyle).** Gerçek bilekten kayıt yok; hareketlerin hızı, açısı ve sıklığı bizim varsayımımız. Sınırlar ölçümden önce yazıldı: en az %95 yakalama, 10 saatte en çok 1 boşuna çalışma. Eşikler sabitlendikten sonra, görülmemiş 4 tohum (101–104), 400 saatlik karışık gün, 12.800 deneme:

| | Sonuç | Sınır |
|---|---:|---|
| İstenen hareket doğru işi yaptı | %98,7 (yetişkin %99,8–100, ağır el %96,0–98,8) | Geçti |
| Boşuna dinleme, 10 saatte | 0,0–0,2 | Geçti |
| Boşuna okuma, 10 saatte | **1,4–1,8** | **Geçemedi** |
| Bırakılan ilk fikir: kolu kaldırıp 1 saniye tutmak | 263–280 | Elendi |

- **Boşuna okumanın nedeni:** çoğu kavanoz ya da şişe kapağı açarken geliyor. 1.001 kapak açmanın 52'sinde (≈%5) saat boşuna fotoğraf çekti. Yalnız yürürken boşuna çalışma görülmedi.
- **Kol kaldırmak neden komut değil:** telefonu kulağa götürmek, otobüste tutunmak ve eli masaya koymak sensöre aynı görünüyor.
- **Sözün bittiğini anlama:** yapay seslerin 1.200'ünden 1.165'i (%97) tam alındı, ortanca 1–2 saniye sonra gönderildi. Gürültülü sokakta, kimse konuşmasa da kaydın yarısından çoğu "söz" sanılıp kendi sunucumuza gidiyor; sessiz odada hiç gitmiyor.

Yeniden ölçmek için `tests/media/arm_gesture_benchmark.cpp` ve `scripts/tests/eval_speech_end.py`. Kullanıcıya vermeden önce en az birkaç kişinin bileğinde, izinli bir oturumda kayıt alınmalı ve eşikler onunla yeniden kurulmalı.

**Gerçek kol kaydı (parça almadan, henüz yapılmadı).** Telefon uygulamasındaki [Kol hareketi kaydı](../../apps/android/README.md#kol-hareketi-kaydı-23-aralık-2026) bunun içindir:

1. Telefon sol önkola, bileğin hemen gerisine esnek bantla bağlanır: üst kenarı ele, ekranı dışarı.
2. Önce "Dururken dene", sonra "Yürürken dene", sonra bir ya da birkaç günlük kayıt. Telefon ne yapılacağını söyler.
3. Kayıtlar bilgisayara alınır: `.tools/placement-python/bin/python scripts/tests/eval_arm_recordings.py kol-*.csv`. Araç kaç hareketin tanındığını, kaç kez boşuna komut verildiğini, bileğin gerçekte ne hızla ve ne kadar çevrildiğini yazar.

- Eşik bir kişinin kaydıyla ayarlanırsa başka kişilerin kaydıyla ölçülür; aynı kayıt iki işte kullanılmaz. Yukarıdaki sınırlar değişmez.
- "10 saatte en çok 1 boşuna okuma" sınırını sınamak için en az 10 saat günlük kayıt gerekir; birkaç yarım saat yalnız fikir verir.
- Telefon saatten ağır ve uzundur; koldaki hareketi biraz yavaşlatabilir. Son söz saatin kendisiyle yapılacak denemenindir.
- Başkasının kolunda kayıt için izin alınır; 18 yaşından küçükse veli izni de gerekir. Dosyaya ad yazılmaz.

## Telefonsuz, internetten

Saat günlük kullanımda telefona bağlanmaz: Wi-Fi'ye kendisi girer, soruyu ve fotoğrafı doğrudan evdeki sunucuya gönderir. Telefon yalnız ilk kurulumda ve yeni bir Wi-Fi eklerken gerekir.

| Nerede? | Saat internete nasıl çıkar? | Ne gerekir? |
|---|---|---|
| Evde | Ev Wi-Fi'si | Bir şey gerekmez |
| Okul, iş, tanıdık evi | Oranın Wi-Fi'si (en çok 3 ağ saklanır) | Sunucu internete açılmış olmalı. Tarayıcıdan giriş isteyen ağlar olmaz |
| Sokakta | Çantada ya da cepte 4G modem | Modem, SIM kart, aylık hat; sunucu internete açılmış olmalı |
| Hiçbir yerde ağ yok | — | Saat "bağlantı yok" der. Durum, dokunsal saat ve hatırlatıcı çalışır; okuma ve SOS gönderme çalışmaz |

- **Sunucuyu internete açmak:** evdeki bilgisayarda Tailscale Funnel; adımlar [servis belgesinde](../../services/ocr/README.md#saat-evin-dışında-telefonsuz-internetten). Ücretsiz planda var, modemin ayarına dokunulmaz, aradaki sunucu içeriği okuyamaz.
- **Ev bilgisayarı açık kalmalı.** Okuma, ses tanıma ve Gemma orada çalışır. Uyursa ya da elektrik giderse saat okuyamaz.
- **Ağ değiştirmek:** evden çıkınca saat, ortada olmayan her ağı ≈2,4 saniyede geçer (eskiden 12). Üç kayıtlı ağın sonuncusuna benzetimde 8 saniyeden kısa sürede geçti; kartta denenmedi.
- **Kota (hesap):** denemedeki bir okuma 55 KB gönderdi, 29 KB aldı. Günde 30 okuma ayda ≈75 MB; gerçek fotoğraf büyük çıkarsa birkaç katı. Canlı bakış çok daha fazla harcar.
- **Cep modemi:** TP-Link M7200, 94 × 56,7 × 19,8 mm, üretici "8 saat" diyor; 2,4 GHz (saatin bandı). Her gün o da şarj edilmeli. 3.499 TL okundu (idefix.com, 23 Aralık; stok yazmıyordu).
- **4G neden saatin içinde değil?** Baktığımız hazır A7670E kartı 37 × 37 mm, saatin içi 36 mm genişlikte ve dolu. Kart en az 3 bacak ister, boşta 1 bacak var. Pil ve anten de büyür. Hücresel saat Rev A'nın (nRF9151) işidir, o da bu bütçeye sığmaz.

## Şarj istasyonu

![Boş istasyon, saat inerken, saat otururken](istasyon.png)

Kayıt: [istasyon.json](istasyon.json). Çizim: [istasyon.scad](istasyon.scad). Denetim: `python3 scripts/hardware/v13_station.py` (`--cad` katı modeli yeniden üretir). Baskı dosyaları: [taban](stl/istasyon-taban.stl), [yuva](stl/istasyon-yuva.stl).

1. İstasyon masada yerinde durur; USB kablosu bir kez takılır.
2. El önce 64 mm yüksekteki sırt kılavuzunu bulur. Tabandaki kabarık çizgi yuvanın önünü gösterir.
3. Saat, **kamera çıkıntısı aşağıda ve öne bakacak** biçimde kılavuza yaslanıp bırakılır. Kayış kapalıysa halka gibi kılavuzdan geçer; açık da olabilir.
4. Yuvanın ağzı yanlarda ve önde 3 mm geniştir, saat kayarak ortalanır; son milimetrede mıknatıs çeker.
5. Saat titreşir ve "Şarj başladı" der. Ses gelmezse ters konmuştur.

- **Önü açık:** kapalı bir ön duvar, saat inerken DUR tuşuna basardı.
- **Konnektör:** 3 uçlu, 17 × 4 × 4 mm (satıcının ölçülü çizimi). İki ucundaki mıknatısların kutupları farklıdır, ters gelince iter. Orta uç +5 V, yanlar eksi.
- **Ölçülen (bilgisayarda):** çizilen kasa inerken ve otururken, kamera kapağı açıkken de kapalıyken de istasyona değdiği yer 0,000 mm³. Baskı 23 g, dolgusuyla ≈307 g; taban 62 × 84 mm.
- **Şarj süresi:** modülün şarj akımı ≈110 mA olduğundan boş pil ≈4–5 saatte dolar (hesap).
- **Gece ve gözetimsiz şarj yok:** ısı anahtarı ve [ısınma deneyi](#isı) tamamlanana kadar saat yalnız gündüz ve gözetim altında, en çok 25 °C'lik odada şarj edilir. İstasyon yanmaz bir yüzeye (ör. seramik karo) konur; yanında yatak, perde, kâğıt olmaz. Günlük kullanıma etkisi [aşağıda](#pil-ve-günlük-şarj).
- **Kalp pili uyarısı:** saatin konnektöründe, istasyonda ve sıfırlama köşesinde mıknatıs var. FDA, mıknatıslı telefon ve saatlerin vücuda takılı tıbbi cihazdan en az 15 cm uzakta tutulmasını öneriyor ([FDA](https://www.fda.gov/radiation-emitting-products/cell-phones/magnets-cell-phones-and-smart-watches-may-affect-pacemakers-and-other-implanted-medical-devices)). Kalp pili ya da benzeri cihazı olan kişi, doktoruna sormadan saati ve istasyonu denemez; saat göğse yaslanmaz. Bizim mıknatısların alanı ölçülmedi.
- **Ölçülmedi:** mıknatıs çekimi. Satıcı 450 gf diyor; konnektör 0,4 mm gömüldüğü için azalır. İstasyon ≈307 g olduğundan saat alınırken birlikte kalkabilir; o durumda ağırlık artırılır.
- **Su:** önü açık yuvadan damla akar, ama saat yine de kurulanıp konmalı.

Tam kablosuz (Qi) şarj seçilmedi: baktığımız alıcının bobini 43 mm, saatin içi 36 mm.

## Su dayanımı

Kayıt: [su.json](su.json). Hesap: `python3 scripts/hardware/v13_water.py`; su yükleri v84'ün [IP hesabından](../../docs/mechanical/IP_HESABI.md) gelir.

**Hedef IPX7:** 1 m suda 30 dakika (IEC 60529 madde 14.2.7). Yağmur, el yıkama ve kazara suya düşme içindir. Duş ve hortum jeti, sıcak ya da sabunlu su, deniz ve yüzme hedefte yok. **Hiçbir şey suya girmedi; deney geçilmeden "su geçirmez" ya da "IPX7" denmez.**

**Toz:** IP'nin ilk hanesi hedefte yok. Toz kabini ister, planımızda toz deneyi yok. Su deneyi geçilse bile "IP67" denmez.

| Suyun yolu | Kapatan |
|---|---|
| USB-C | Delik yok; kutunun içinde kalır |
| Şarj | Uç duvara epoksiyle gömülü 3 uçlu ince manyetik konnektör, arkası da epoksiyle kapalı; içte seri diyot |
| Arka kapak | 0,8 mm'lik basamakta ve kapağın 1,6 mm'lik kenarında nötr silikon; en dar yeri köşelerde ≈2,0 mm; vida deliği yok |
| İki tuş | Ayrı dökülen 0,8 mm silikon zar, kapağın içine 1,0 mm bantla yapışır; başlık zarın parçası |
| Hoparlör, mikrofon | Ø3 ve Ø2 mm delikler, içten su geçirmez yapışkanlı film |
| Kamera | Ø8,4 mm şeffaf pencere, dıştan silikonla; sürgülü kapak bunun dışındadır, su yolunun parçası değildir |
| LED | Kapağın deliğine epoksiyle gömülü; ayrı pencere yok |
| Gövdenin kendisi | Reçine baskı; PETG olursa epoksi kaplama |

Hesap, bilekten (33 °C) 15 °C'lik suya 1 m daldırma içindir (15,7 kPa):

- Üst kapak da arka kapak da ortada 0,28 mm içe çöker. Karşılıklı parçaların arasındaki boşluk, iki çökmenin toplamının en az 1,5 katıdır. 26 Aralık'a kadar yalnız üst kapak sayılıyordu; iç yükseklik bu yüzden de arttı. İlk dizmede OKU tuşunun üstü 0,20 mm idi ve su tuşa bastırırdı; iç yükseklik 0,2 mm artırıldı. Kapaklar çökerken anten kablosu da ezilmemeli: bunun için 0,2 mm daha eklendi.
- Su OKU'yu 0,71 N, DUR'u 0,85 N ile iter; tuşlar 1,57 N'da basılır.
- Ses filmi 0,32 mm şişer, hoparlöre değmez.
- Hava deliği yok. Uçakta ek yeri 0,14 MPa çekilir; silikon için 1,0 MPa varsayıldı.
- **Reçine seçilerek alınır:** bu hesaplar eğilme modülü en az 2,0 GPa olan reçine içindir. Şart ve adaylar [baskı bölümünde](#hangi-reçine).
- Film ve silikon değerleri de varsayımdır; alınan ürünün belgesiyle değiştirilmeli.

**Belgeli seçenek:** ses filmi yerine GORE GAW334 zar (belgesinde IP67 ve IP68: 2 m, 60 dakika; 4'lü paket 10 $). Yurt dışından geldiği için kargo ve vergiyle ≈1.800 TL tahmin edildi. Önce ucuz film denenir, deneyde sızarsa buna geçilir.

**Deney sırası (yapılmadı):**
1. Boş reçine gövde aynı yöntemle kapatılır, içine kuru peçete ve **kobaltsız** nem kâğıdı konur (kobalt klorür kanser yapıcı sınıfındadır). En alt noktası 1 m'de, en üstü en az 0,15 m derinde, 30 dakika. Su ile gövde arasında en çok 5 °C fark.
2. Aynı deney 33 °C'ye ısıtılmış gövde ve 15 °C suyla.
3. Tuşlara su altında 50 kez basılır, sonra açılıp bakılır.
4. Üçü de kuru çıkarsa çalışan saat kapatılır. Damla çıkarsa yer işaretlenir, düzeltilir, baştan başlanır.
5. **Tamamlanmış saatle 1. adım bir kez daha yapılır** ve saatin çalıştığına bakılır. İlk üç adım ön denemedir: IEC 60529 (m. 11.2 ve 11.5) deneyi bütün parçaları takılı, temiz ve yeni örnekle ister. "IPX7" sözü bu adım geçmeden kullanılmaz. Su girerse saat bozulabilir; ekip bu adımı bunu göze alarak yapar.

**Kullanıma etkisi:**
- Kapak yapışık: pil değişimi için silikonun kesilip yeniden yapılması gerekir.
- USB içeride: yazılım kapanmadan önce yüklenir. Sonrası için kablosuz güncelleme yazıldı, kartta denenmedi. İlk yazılım imza anahtarıyla derlenmiş olmalı (açık iş 8).
- Takılırsa dıştan mıknatısla sıfırlanır (içte reed anahtar).
- Islakken istasyona konmaz; saatin alt ucu silinip kurutulur. Kamera penceresi ıslaksa görüntü bozulur.

## Sığma denemesi

Görünüş: [dıştan](../gorseller/iki-saat-dis.png), [katman katman](../gorseller/iki-saat-ic.png), v14 ile yan yana. Parça yerleri dizme kaydından, kabuk [çizilen kasadan](#kasa-ve-kamera-kapağı); renkler temsilîdir.

Kayıt: [dizme.json](dizme.json). Denetim: `python3 scripts/hardware/v13_module_fit.py`.

15 parça kutusu, aralarında en az 0,3 mm ile **59,4 × 40,0 × 14,1 mm** bir gövdeye diziliyor; kamera sırtında, kapağıyla kalınlık 19,8 mm. 26 Aralık'ta 0,7 mm kalınlaştı: pile bant hariç 0,5 mm şişme payı verildi (kendi kuralımız: kalınlığın %10'u), iki kapağın çökmesi birlikte sayıldı ve kablolara yer açıldı. Kamera kapağı da sırtı 1,2 mm yükseltti. Bazı kutu ölçüleri tahmindir (dosyada yazıyor).

| | v84 + Rev A | Modüllü saat | Yarışma prototipi (v82) |
|---|---|---|---|
| Boy × en | kolda 35 mm | 59 × 40 mm (kulaklarla 49) | 82 × 63 mm |
| Kalınlık | ortada 9,5 mm | 14,1 mm (kamerada 19,8) | 37,5 mm |
| Ağırlık | ≈17 g (hesap) | ≈45–50 g, kayışsız (tahmin) | — |
| Kamera | 40° ileri | düz yukarı | motorlu |
| Su dayanımı | tasarımda IP67 hedefi, deney yok | tasarımda IPX7 hedefi, deney yok | yok |
| Şarj | manyetik beşik | manyetik istasyon | USB |

- **Kalan işlevler:** okuma, bas-konuş, sesli cevap, titreşim, düşme algılama, Wi-Fi üzerinden SOS. GPS ve nabız yok (eklemenin bedeli aşağıda). Rev A gibi bu da **acil durum cihazı değildir**.
- **Bacaklar:** 10 bağlantı, 11 boş bacağa sığıyor ([bağlantı tablosu](#bağlantı-tablosu)). İki tuş ve istasyon algısı derin uykudan uyandırabilen bacaklarda.
- **Pil (hesap):** bugünkü yazılımla, günde 30 okuma ve günde 8 saat kıpırdayan bilekle bir şarj beklenen **20 saat** gider. Ayrıntısı hemen aşağıda.
- **Eski sayı neden değişti?** Burada 113 saat yazıyordu; o, okumalar arasında tam (derin) uyku içindi. Yazılımda öyle bir kip yok: düşme algılama ve tuşlar çalışsın diye saat hafif uyur, bilek kıpırdadıkça işlemci uyanıktır.

### Pil ve günlük şarj

Gece şarjı yasak olduğu için gündüz zaman ayırmak gerekir. **Hepsi hesaptır, hiçbir akım bu saatte ölçülmedi.** Akımlar belgelerden ([isi.json](isi.json), `akimlar`), hesap [`v13_heat.py`](../../scripts/hardware/v13_heat.py), sonuç [isi-sonuc.json](isi-sonuc.json) (`pil_omru`). Pil 450 mAh, şarjda pile giden ≈100 mA.

| Kullanım (günde 30 okuma) | Pil, beklenen (saat) | Pil, kötü (saat) | Bir günü geri koymak, beklenen (saat) | Kötü |
|---|---|---|---|---|
| Bilek hep duruyor: saat uyur, düşme algılama ve tuşlar çalışır | 33 | 16 | 2,5 | 3,9 |
| **Bilek günde 8 saat (kötü 14) kıpırdıyor:** Wi-Fi kapalı, işlemci uyanık | 20 | 4,9 | 3,9 | yetişmez |
| Bilek hiç durmuyor: Wi-Fi hiç kapanmaz | 10 | 3,3 | 7 | yetişmez |
| Ses dinleme (alarm, siren, cam) hep açık: saat uyumaz | 5,5 | 2,7 | yetişmez | yetişmez |
| Canlı bakış ya da yol uyarısı kesintisiz (okumasız; ısı yüzünden zaten ara verir) | 2,5 | 1,3 | — | — |

- **26 Aralık değişikliği az kazandırdı (19 → 20 saat).** Saat dinlenirken bilek hareketi artık Wi-Fi'yi açmıyor. Ama düşme algılama her ölçümü alsın diye işlemci 80 MHz'te uyanık kalıyor; akımın çoğu odur (37 → 33 mA, belgeden).
- **Wi-Fi ne zaman kapanır?** Son işten sonra bilek bir kez 30 saniye durunca. Hareketli saatlerde hiç durmazsa Wi-Fi açık kalır ve süre 19 saate iner.
- **Kötü sütun:** Wi-Fi hiç kapanmaz ve uyuyamaz (93 mA), pilin %70'i kullanılır. Kıpırdama saatleri varsayımdır.
- **Dürüst sonuç:** bir şarj, tipik günde bir tam günü çıkarmaz. Kötü durumda şarj da yetişmez.
- **Kullanana bedeli:** gece şarj yasak olduğu için saat her gün, uyanıkken ve yanında biri varken ≈4 saat (bölünebilir) koldan çıkar; o sürede düşme algılama ve kol hareketi yoktur, gündüz doldurulmazsa gece kolda kapanabilir.
- **En çok harcayan:** bilek kıpırdarken işlemcinin uyanık beklemesi. Bu akım kartta ilk ölçülecek sayılardandır.
- Isı anahtarı takılıp ısınma deneyi geçilirse bu kural yeniden değerlendirilir. O zamana kadar gece şarjı önerilmez.

### Bağlantı tablosu

Kaynak: [dizme.json](dizme.json); yazılım aynı bacakları kullanır ([`XiaoS3Board.h`](../../firmware/poc/XiaoS3Board.h)), ikisini test karşılaştırır. **25 Aralık'ta değişti; kartta denenmedi.**

| Ne | Karttaki ad | GPIO | Nasıl bağlanır |
|---|---|---|---|
| OKU tuşu | D9 | 8 | Öbür ucu eksiye |
| DUR tuşu | D10 | 9 | Öbür ucu eksiye |
| İstasyon algısı | D0 | 1 | Şarj ucunun +5 V'u (ısı anahtarından ve diyottan önce) → 4,7 kΩ → D0 → 10 kΩ → eksi |
| Okuma ışığı | D1 | 2 | 22 Ω → LED → eksi; transistör yok |
| Pil ölçümü | D3 | 4 | 100 kΩ / 100 kΩ ortasından |
| Hareket sensörü | D4, D5 | 5, 6 | SDA, SCL |
| Ses | D6 | 43 | RC süzgecinden yükseltece |
| Yükselteç anahtarı | D7 | 44 | Transistör, yükseltecin eksisini keser; **4,7 kΩ** ile kapalı tutulur |
| Titreşim motoru | D8 | 7 | Transistörle; motorun artısı pilden |
| Boş | D2 | 3 | Bağlanmaz. İsteğe bağlı [sağ yan motoru](YON_TITRESIMI.md) buraya gelir: 1 kΩ, transistör, 10 kΩ ile kapalı tutulur |

- **Değerler, besleme ve lehim planı:** [DEVRE.md](DEVRE.md). Kartın 3V3 ucu boş kalır.
- **Neden değişti?** Kart, D9 ve D10'u SD kart için 4,7 kΩ ile 3,3 V'a bağlıyor ([üretici şeması](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/XIAO_ESP32S3_Exp_Board_v1.2_SCH_PDF_260810.pdf)). İstasyon algısı D9'dayken saat kendini hep istasyonda sanıyordu: düşme algılama kapalı kalır, saat hiç uyumazdı. Tuşlar zaten boşta 3,3 V'ta durur; bu iki bacak onlara uygundur.
- **Isı anahtarı:** şarj ucunun +5 V'u, istasyon algısının ayrıldığı noktadan **sonra** ve diyottan **önce** ısı anahtarından geçer. Pil ısınınca şarj kesilir, saat istasyonda olduğunu bilmeye devam eder; şarjın kesildiğini ancak pil geriliminden, geç anlar ([ısı](#isı)). Ne zaman yeniden bağlayacağı kesin değil (geri kapanma payı 15 °C'ye kadar). **USB-C'den şarj bu anahtarı atlar:** kartın kendi girişidir. Kapak kapandıktan sonra USB'ye zaten ulaşılamaz.
- **Karttaki J3 köprüsü kesilmez.** Kesilirse iki tuş birbirine bağlanır; birine basınca öbürü de basılmış sayılabilir. SD yuvası boş kalır.
- **Hesaplanan gerilim:** istasyon dışında 0 V; istasyonda 2,70–3,57 V (sınır 2,48 V). Kapak kapanmadan önce ölçülür; "Şarj başladı." ve "Şarjdan çıktı." sesleri de dinlenir.

### GPS ve nabız bu saate eklenirse (25 Aralık, hesap)

| Seçenek | Boy | Bedel | Not |
|---|---|---|---|
| İkisi de yok (bugünkü) | değişmez | 10.210, en çok 14.851 TL | Sınırın altında |
| Yalnız nabız, masada deneme | değişmez | küçük bir kart | Gelen kartta MAX30102 yerine MAX30100 çıkabilir; kimliği okunmalı. `REHBER_POC_WEAR_GATE 0` olmalı, yoksa düşme alarmı susabilir |
| İkisi birden, hazır L86 alıcıyla | 59,4 × 44,0 × 17,2 mm | en çok 17.699 TL | **15.000 TL sınırını aşar.** Montajı kendimiz yaparsak 8.890–12.539 TL |

Son iki satır 25 Aralık hesabıdır; 26 Aralık'ta eklenenler (en pahalı hesapta 258 TL, 0,7 mm kalınlık) içinde değildir. GPS ve nabız [v14 anakartında](../v14-anakart/README.md) çizildi; bu saate eklenmedi.

### Uyku düzeni (24 Aralık)

Yazıldı, kartta denenmedi, akımı ölçülmedi ([`RestSleep.h`](../../firmware/poc/RestSleep.h)). Bu saatte 30 saniye tuş, iş ve bilek hareketi olmazsa Wi-Fi kapanır (kamera zaten kapalıdır), işlemci 100 ms'lik dilimlerle uyur.

- **Uykuda çalışanlar:** düşme algılama, alarm, hatırlatıcı, tuşlar, acil çağrı. Benzetimde uykuya rastlayan 86 düşme anının hepsi yakalandı.
- **Bilek kıpırdarsa (26 Aralık'ta değişti):** uyku kesilir, işlemci 80 MHz'te uyanık kalır, Wi-Fi kapalı durur. Bilek 5 saniye durunca saat yeniden uyur. Wi-Fi açılırken ivme ölçümü durur ve düşme kaçabilirdi.
- **Wi-Fi'yi açanlar:** tuş, SOS, algılanan çarpma, alarm, hatırlatıcı, istasyon. Wi-Fi yeniden bağlanırken okuma ve soru başlar, gönderme bağlantıyı bekler. Ne kadar sürdüğü kartta ölçülecek.
- **Uyumadığı durumlar:** çevre sesi dinlerken, telefonla kurulumda, bilgisayara USB ile bağlıyken.
- **Kazancın sınırı:** bilek kıpırdadıkça işlemci uyanık kalır. Kazanç çoğunlukla gece ve saat çıkarılmışkendir; süreler [pil tablosunda](#pil-ve-günlük-şarj).
- Saat uykudayken kayar; Wi-Fi saatte bir ve alarmdan önce, bilek dururken kısa süre açılıp düzeltir.

## Kasa ve kamera kapağı

**26 Aralık'ta çizildi; hiçbiri basılmadı. Ölçüler parça gelince doğrulanacak.**

![Kamera kapağı açık, kapalı, üst kabuğun içi, arka kapak](kasa/kasa.png)

- **Bütün ölçüler tek yerde:** [dizme.json](dizme.json) (parça kutuları ve `kasa` bölümü). Parça gelince kumpasla ölçülür, değer değiştirilir, sonra `v13_station.py --cad` ve `v13_case.py --cad` çalıştırılır. Ölçülecekler `kumpas` listesindedir.
- **Çizim:** [kasa.scad](kasa/kasa.scad). **Baskı dosyaları:** [üst kabuk](kasa/stl/ust-kabuk.stl), [arka kapak](kasa/stl/arka-kapak.stl) (reçine); [dört deneme kapağı](kasa/stl/kamera-kapagi-seti.stl) (tek dosya, düz üstleri tablada), [durdurucu](kasa/stl/kapak-durdurucu.stl), [tuş kalıbı](kasa/stl/tus-kalibi.stl) (PETG).
- **Denetim:** `python3 scripts/hardware/v13_case.py`; kayıt [kasa-sonuc.json](kasa/kasa-sonuc.json).
- **Kayış:** iki yanda 22 mm kayışa göre kulak; araları 22,5 mm, mil deliği Ø1,2 mm.

### Hangi reçine?

**Şart:** kürlenmiş reçinenin belgesinde eğilme modülü en az **2,0 GPa**, eğilme dayanımı en az **74 MPa** yazmalı ve deriye değme deneyleri (ISO 10993-5 ve -10) geçmiş olmalı. Baskıcıya reçinenin adı sorulur; ELEGOO Standard gibi 0,7 GPa'lık olmaz: onunla kapaklar suda ≈0,8 mm çöker, kablolar ve parçalar ezilir.

| Reçine (belgesinden, 26 Aralık'ta okundu) | Eğilme modülü | Eğilme dayanımı | ISO 10993-5 ve -10 | Uyar mı? |
|---|---|---|---|---|
| [Formlabs BioMed Clear](https://cdn.shopify.com/s/files/1/2104/4351/files/2001432-TDS-ENUS-0.pdf) | 2,3 GPa | 84 MPa | geçti | **evet, önerimiz** |
| [Formlabs BioMed Amber](https://cdn.shopify.com/s/files/1/0151/1735/files/2001403-TDS-ENUS-0.pdf) | 2,5 GPa | 103 MPa | geçti | evet |
| [Formlabs BioMed White](https://formlabs-media.formlabs.com/datasheets/2201601-TDS-ENUS-0.pdf) | 2,02 GPa | 74,5 MPa | geçti | sınırda |
| [Formlabs Standard](https://www.protolabs.com/services/3d-printing/plastic/formlabs-resins/formlabs-standard-resin/) | 2,2 GPa | sayfada yok | sayfada yok | bilinmiyor |
| [ELEGOO Standard](https://123-3d.nl/pdf/Elegoo_Standaard_Resin_TDS_EN.pdf) | 0,71 GPa | 30 MPa | belgede yok | **hayır** |

- **Bir reçine iki şartı birden karşılıyor:** BioMed Clear hem yeterince sert hem deri deneylerinden geçmiş. Geçen şey reçinenin numunesidir, bizim saatimiz değil; belgedeki yıkama ve kürleme (60 °C, 60 dakika) aynen uygulanmazsa sayılmaz. Silikon ve kayış ayrıca seçilecek.
- **Bedel hesabındaki satır uyuyor mu? Bilinmiyor.** Satır [KTÜ tarifesinden](https://hplab.ktu.edu.tr/metamen/service-fee) (43 TL/ml): "White", "Clear", "Grey" ve "Biomed" reçine aynı fiyatta, ama marka ve model yazmıyor. "Biomed" dedikleri yukarıdaki üçünden biriyse fiyat değişmeden uyar. BioMed Durable olursa uymaz (yumuşak). Teklif alınmadı.

**Baskıcıya sorulacak metin** (gönderilmedi):

> İki parça (üst kabuk ve arka kapak, toplam 12 ml), ikişer adet, SLA reçine. Kullanacağınız reçinenin tam adını ve teknik belgesini yazar mısınız? Kürlenmiş hâlde eğilme modülü en az 2,0 GPa, eğilme dayanımı en az 74 MPa olmalı; deriye değeceği için ISO 10993-5 ve ISO 10993-10 sonucu gerekli (örneğin Formlabs BioMed Clear). ELEGOO Standard gibi 0,7 GPa'lık reçine olmaz. Yıkama ve kürlemeyi üreticinin tarifine göre mi yapıyorsunuz?

### Arka kapağa bastırınca ne olur?

[`v13_plate.py`](../../scripts/hardware/v13_plate.py) hesabı, kayıt [levha.json](levha.json). Arka kapak, kenarından oturan ince bir levha sayıldı; parmak (30 N, 91 mm²) her yerinde denendi. Sınırımız, reçine dayanımının üçte biri. Deneyi yok.

| 2,0 GPa'lık reçineyle bugünkü çizim | Çökme | En büyük gerilme | Kabloya kalan en dar yer |
|---|---|---|---|
| 1 m su | 0,28 mm | 5,6 MPa | 0,14 mm |
| 30 N parmak | 0,61 mm | 23,9 MPa (sınır 24,7) | 0,03 mm |
| İkisi aynı anda | 0,85 mm | 29,2 MPa | **−0,32 mm: kablo ezilir** |

Saat sudayken arkasına kuvvetle bastırılmaz.

### Tuşlar

| | OKU | DUR |
|---|---|---|
| Biçim | Yuvarlak, Ø6 mm | Çubuk, 4,4 × 7,4 mm |
| Yüksekliği | Kapaktan 0,4 mm aşağıda, huni biçimli çukurda | Kapaktan 1,0 mm yukarıda |
| Üstündeki işaret | Nokta: Ø1,5, yüksekliği 0,6 mm | Çubuk: 0,9 × 5,0, yüksekliği 0,6 mm |

İşaretler ISO 24503:2011'e göre seçildi: nokta "başlat", çubuk "durdur" demektir; ölçüler Tablo 1 ve 2'nin içindedir ([açık önizleme](https://cdn.standards.iteh.ai/samples/46173/79fe107037fa428497748337079bcf59/ISO-24503-2011.pdf); standardın tamamı ücretli, okunmadı). Basma kuvveti 1,57 N (tuşun değeri; silikon zarın payı ölçülmedi). [EN 301 549 V3.2.1](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/03.02.01_60/en_301549v030201p.pdf) madde 8.4.2.2 en çok 22,2 N ister. Masa başında denetlendi, kimse denemedi.

### Kamera kapağı

Kameranın penceresinin dışındaki sırtta, bilek boyunca 11,6 mm kayan bir eyerdir. **İçinde mıknatıs yok:** konnektörü ve sıfırlama anahtarını etkilemez, kalp pili uyarısına yeni bir şey eklemez.

- **Elle anlaşılır:** kapak kapanınca arkasındaki sırt açılır ve üstündeki enine çizgiler (tırtık) parmağa gelir. Kapak açıkken bu çizgiler onun altındadır. Kapağın kendi üç çizgisi iki durumda da vardır; yalnız itmek içindir. EN 301 549 madde 5.6.1 de durumun dokunarak anlaşılmasını ister. Kimse denemedi.
- **Tek parmakla itilir:** kavramak, sıkmak ya da bükmek gerekmez (aynı belge, madde 5.5.1). Kenarları 0,4–0,5 mm pahlıdır, keskin kenar yoktur.
- **Kendiliğinden kaymaz (hesap):** iki uçta esnek bir dil, 0,6 mm'lik çukura oturur. Yerinden oynatmak ≈2,8 N ister. Dilin kalınlığı (0,7–0,9 mm), plastiğin esnekliği (1500–2000 MPa) ve kapağın oyunu birlikte sayılınca **0,8–4,7 N** çıkar; dil en çok %1,4 esner.
  - Üst uçlar kendi sınırlarımızın içindedir (5 N ve %1,5).
  - **Alt uç, hedefimiz olan 2,5 N'un altındadır:** en gevşek parçada kapak kolay kayar. Yine de kendi ağırlığının ≈145 katını tutar.
  - Bu değerler, sürtünme (0,3) ve baskı payı **varsayımdır**; basılan parçada ölçülür.
- **Dört deneme kapağı basılır, biri takılır** ([hangisi nasıl seçilir](#hangi-kapak-takılır)).
- **Kol aşağıdayken** yerçekimi kapağı kapanma yönüne çeker; açılmaya değil. Kapağın ağırlığı (0,6 g) itme kuvvetinin yanında çok küçüktür.
- **Siyah ve opak basılır:** merceğin üstünde en ince yeri 0,8 mm'dir. İnce ve açık renkli plastik ışık geçirir. Basılınca karanlıkta altından fenerle bakılır; ışık görünürse kapak kalınlaştırılır ya da boyanır.
- **Kayıp parça olmaz:** iki yandaki tırnak kapağı sırta, iki uçtaki durdurucu yola hapseder. Arkadaki durdurucu epoksiyle yapıştırılır.
- **Işık:** LED sırta yaklaştı; sırt, onun ışığını başparmak tarafına doğru yatayla ≈43°'nin altında keser (hesap). Karşıdaki yazıyı etkilemesi beklenmez, geniş karenin kenarı koyu çıkabilir; denenmedi.
- **Görüş:** 120°'lik koni açıkken tamamen boş (en az 0,18 mm pay), kapalıyken tamamen örtülü (en az 0,76 mm fazla). Koninin çıkış yeri varsayımdır.
- **Yazılım kapağın durumunu bilmez.** Kapalıyken okuma istenirse kare karanlık çıkar.

#### Hangi kapak takılır?

Kapak ile sırt ayrı basılır; kuralımıza göre her biri ±0,2 mm şaşabilir. İkisi birden en çok ±0,4 mm eder, rastgele şaşarlarsa ≈±0,28 mm. **Tek kapak buna yetmez:** yalnız 3 numara basılsa, 0,2 mm sıkı baskıda takılmaz, 0,4 mm gevşek baskıda dil ancak 0,1 mm esner. Bu yüzden yalnız tırnağı farklı dört kapak basılır. Başparmak kenarındaki çukur noktalar numarasıdır. **Bu seçimi ekip montajda bir kez yapar; saati kullanan kişi kapak seçmez.**

| Nokta | Tırnak | Bu kapak, toplam sapma şu kadarken uyar |
|---|---|---|
| 1 | 0,9 mm | 0,4–0,2 mm sıkı |
| 2 | 1,1 mm | 0,2–0 mm sıkı |
| 3 | 1,3 mm | 0–0,2 mm gevşek (ölçüler tam tutarsa bu) |
| 4 | 1,5 mm | 0,2–0,4 mm gevşek |

1. Seçim, takılacak gövdenin **gerçek sırtında** yapılır. PETG deneme gövdesinde seçilen kapak, reçine gövde için geçerli değildir.
2. Önce 4 denenir; en sıkısı odur. Zorlamadan geçiyor ve tek parmakla iki uca da gidiyorsa o seçilir. Olmazsa 3, sonra 2, sonra 1.
3. Seçilen kapak yukarı çekilirken itilir: dil iki uçta da takılmalı. Saat ters çevrilip sallanınca kapak yerinde kalmalı.
4. 1 de girmiyorsa ya da 4 de tutmuyorsa parça yeniden basılır. Yanlardaki boşluk her yanda 0,2 mm'dir; iki parça da en kötü yöne şaşarsa sıfıra iner. O zaman sırtın yanları hafifçe zımparalanır.
5. Durdurucu, seçim bitmeden yapıştırılmaz.

Tırnaklar 0,2 mm arayla artar, çünkü baskının bir katmanı 0,2 mm'dir; daha küçük fark katmanda kaybolabilir. Noktaların parmakla sayılıp sayılamadığı denenmedi.

### Hareket sensörünün yönü

GY-521 arka kapağa, **parçalı yüzü yukarı, VCC ucu parmak yönündeki oka, iki vida deliği başparmak kenarına** gelecek biçimde konur. İki pim, kartın ters dönmesini önler; yüzüstü konmasını önlemez.

Bu durumda sensörün +Y'si ele, +Z'si kapaktan dışarı bakar. Yazılımın varsayılanı zaten budur; eksen değiştirmek gerekmedi. `XiaoS3Board.h` yönü yazar; bir test çizimi yazılımın ayarıyla, bir test de bu yönü kasa testinin hesabıyla karşılaştırır. Yön, satıcının fotoğrafındaki oklardan okundu; **kartta denenmedi.** İlk montajda kasa testi ("eli yere doğrult") geçilmeden kapak kapatılmaz.

### Denetimin sonucu

| Denetim | Sonuç |
|---|---|
| Kabuk × arka kapak × parçalar × anten × zarlar × kablolar | 0,000 mm³ |
| 22 mm kayış iki kulağın arasında | 0,000 mm³ |
| Kamera kapağı açık, kapalı ve yolda × kasa | 0,000 mm³ |
| Kasa × istasyon: otururken ve inişin 7 ara yüksekliğinde, kapak açık ve kapalı | 0,000 mm³ |
| Montaj yolu: her parça, anten ve karta lehimli teller, önce takılmış olanlara ve kabuğa | 0,000 mm³ |
| Anten kablosu, çevresinde 0,15 mm pay ile × öbür bütün teller | 0,000 mm³ |
| Kapak kalkmış ve geri itilmişken dil hâlâ dayanıyor | Evet |
| Dört kapağın üstündeki nokta, katı modelden sayılınca | 1, 2, 3, 4 |
| Dört kapakta ve durdurucuda elin değdiği keskin kenar | 1 mm'den az |
| Su yolu, bütün kapatıcılar takılıyken | İç boşluk dışarıdan ayrı |
| Katılar | Hepsi kapalı, tek gövde |
| En ince duvar | 0,8 mm; merceğin dayandığı halka 0,6, dilin çukurunun altı 0,7, dilin yanındaki pahlı kenar 0,5 mm |
| PrusaSlicer'da dilimleme | Beş dosya da dilimlendi (dört kapak tek dosyada); basılmadı |

Denetim 16 bilinçli bozmayla sınandı, hepsini yakaladı. Aralarında bağımsız denetçinin bulduğu dört hata da var: kapağı tutmayan kısa burun, 22 mm kayışın girmediği dar kulak, en sona kalan anten ve bacakları metal konnektöre inen LED.

### Kablolar

16 kablo ya da tel demeti kutu olarak dizmeye girdi ([dizme.json](dizme.json), `kablolar`); hiçbirinin boyu ve kalınlığı ölçülmedi. Denetim, karttan kullanılan 12 deliğin hepsinden bir tel çıktığına ve her kutuya içindeki tellerin yan yana sığdığına da bakar.

| Kablo | Yolu | Sınırı |
|---|---|---|
| Anten kablosu, 80 mm | Karttaki yuvadan, tuş kartlarının arkasından dolaşıp antene | Dönüş yarıçapı en az 5 mm (Seeed belgesi, Tablo 7-7, bükülmeye 5 mm yer öneriyor) |
| Pil teli, 2 adet | Kartın altındaki BAT yüzeylerinden; arka kapaktaki 0,4 mm'lik kanaldan | İnce tel, kılıfıyla en çok Ø0,6 mm |
| Kabuk–kapak demeti, 10 ince tel; dördü yukarıdan iner | İşlemci kartının yanından iki kart arasına | Aynı ince tel |
| Sıfırlama teli (EN), Ø0,2 mm emaye | Kartın altındaki TP6 ucundan, köpüğün içinden pil tellerinin yanına | Altına kapton konur |
| Demetin payı | Hoparlörün altında ilmek | Kapak bu payla açılıp yana yatırılır |
| Duvar tarafındaki altı tel: 5V, GND, D10, D9, D8, D7 | Kartın deliklerinden yukarı, iki kartın arasından USB yuvasının ucuna, onunla kameranın arasından tuşlara doğru | Kart duvara 0,45 mm: tel kenardaki yüzeye değil **deliğe, üstten** lehimlenir |
| Aynı tellerin üç kolu | DUR tuşuna; OKU tuşu ile küçük karta; demetle arka kapağa | Anten kablosunun üstünden geçer |
| Öbür kenarın dört teli: D3 (pil ölçümü), D4 ve D5 (hareket sensörü), D6 (ses) | Kartın üstünden, anten kablosunun **altından** demete; D6 ayrılır, OKU kartının altından küçük karta gider | Deliğe üstten lehimlenir; **önce bu teller, sonra anten fişi** |
| D0 (istasyon algısı) ve D1 (okuma ışığı) | Delikten yukarı, USB yuvasının yanındaki köşeye | Üç direnç o köşede: 4,0 × 3,6 × 3,0 mm |
| Konnektörün iki teli | +5 V, köşedeki dirence uğrayıp ısı anahtarına; eksi, köşedeki eksiye | Anten kablosunun üstünden geçer |
| LED'in iki bacağı | Konnektörün yanından aşağı, sonra yana | Makaronla yalıtılır; metal konnektöre 0,5 mm |

**Bu paylar dardır, gelen parçada ölçülecek.** Anten kablosu işlemci kartına 0,15, hareket sensörüne ve tuş kartlarına 0,17, konnektöre 0,22, küçük karta 0,37 mm. Altı tel, kartın iki katı arasında 0,25 mm payla geçiyor; ama kartların arasına bakan küçük parçalar ve lehimin yüksekliği üreticinin 3B dosyasında yok. Gelen kartta oradan geçmiyorsa yeni yol çizilmeden kapak kapatılmaz.

**Öbür kenar çizimde sığıyor, ama payı dar.** Kart ile anten kablosu arasında 1,62 mm var; iki kat tel (1,2) ve anten kablosuna bırakılan 0,15 çıkınca lehime 0,27 mm kalıyor. Lehim daha yüksekse dört tel sığmaz. Teller anten kablosuna 0,17, pil çıtasına 0,15, ses teli küçük karta 0,05 mm uzakta. Köşede yalnız üç küçük direnç var ([DEVRE.md](DEVRE.md)); transistör gerekmedi.

**Çizilmeyenler:**

- Kart dışarıdayken bağlanan tellerin montaj payı. Nereye katlanacağı ilk montajda belli olur.
- Küçük karttan motora ve yükseltece, yükselteçten hoparlöre giden teller.

Yollar ince tele (30 AWG) göre çizildi; bedel listesinde bunun için 5 m ince tel var (fiyatı tahmin). Okunan mağazalarda Ø0,6 mm'den ince olanı yok, yerelden aranacak. Hazır "jumper" kablosu yalnız masada deneme içindir, gövdeye sığmayabilir. Pil soketi de sığmıyor: pil lehimlenir, **önce kutuplar ölçülür.**

### Montaj sırası

1. Tuş zarları kalıpta dökülür, arkası sıyrılır, kuruyunca kapağın içine yapıştırılır. İşaretler dışa bakar.
2. Üst kabuğa sırayla: pencere ve filmler, LED (bacakları makaronlu), **konnektör**, tuş kartları, **anten**. Konnektör tuşlardan önce girer: 2,1 mm geride indirilir, sonra ileri itilir. Tuş kartları, ucu zara değene kadar itilip dört duvara epoksiyle yapıştırılır. OKU kartının üstünden geçen beş tel, kart yapışmadan önce yatırılır. Anten yan duvara ve tavana yapıştırılır, üstüne bastırılmaz; kablosu arka ağızdan dışarı sarkar. **Anten sona bırakılamaz:** tavana kıvrılan 7,2 mm'si yükselteç, motor ve küçük kartın üstünde kalır.
3. Hoparlör, yükselteç, motor ve küçük kart yerleşir. **Kamera kablosu, anten kablosu ve karttan çıkan teller (12 delik, iki pil teli, EN) dışarıda bağlanır; kamera ile işlemci kartı birlikte iner.** Sıra: önce D3–D6 lehimlenir, sonra anten fişi takılır; fiş üstlerini kapatır. 80 mm'lik kabloyla kart, anten yapışıkken arka ağızdan en çok 64 mm dışarıda durabilir (hesap). Kart inince kablolar çizilen yola yatırılır.
4. Arka kapağa pil, ısı anahtarı, hareket sensörü ve sıfırlama anahtarı yerleşir. Pil telleri kanala yatırılır. İşlemci kartının altına köpük, üstüne ince bir yastık konur (ısıyı taşımaz, kartı tutar).
5. [Seçilen kamera kapağı](#hangi-kapak-takılır) arkadan sırta geçirilir, durdurucu yapıştırılır.
6. Kutup, şarj, sensör yönü ve [ısı](#isı) ölçülür. Hepsi geçerse arka kapak silikonla kapatılır.

### Isı

**Bu hâliyle kapak kapatılmaz.** Kapalı kasa 26 Aralık'ta hesaplandı. O günden önceki yazılımla 10 dakikalık canlı bakışta bilek yüzü 40 °C hedefimizi neredeyse her durumda, 43 °C'yi çoğu durumda aşıyordu. Yazılım aynı gün değişti; bugünkü yazılım bunu 41 °C dolayına indiriyor. Ama kartta denenmedi ve yetmediği hâller var. **Bu bir hesaptır, ölçüm değildir;** son sözü ısınma deneyi söyler.

**Nasıl hesaplandı?** ([`v13_heat.py`](../../scripts/hardware/v13_heat.py), girdiler [isi.json](isi.json), bütün sonuçlar [isi-sonuc.json](isi-sonuc.json)) Model önce Seeed'in açık havadaki iki ölçümüne oturtuldu: 25 °C odada, bir saatten uzun kablosuz görüntüde kartın **arka** yüzü 77,9 °C, soğutucuyla 53,5 °C (belgesi, Tablo 6-10). Sonra aynı kart çizimdeki kasaya kondu. Kartın bu sıcak yüzü bileğe bakıyor; arada 0,5 mm köpük ve arka kapak var. Ayrı yazılmış ikinci bir hesap kesintisiz canlı bakışta yakın sonuç verdi (44–46 ve 45–47 °C).

Girdilerin çoğu varsayım ya da başka ürünün belgesi. Bu yüzden her biri kendi aralığında oynatıldı, 1000 birleşim hesaplandı. Tabloda birleşimlerin %5 ve %95 değeri ile ortası var.

| Saat kolda, **bilek yüzü** °C | 26 Aralık'tan önceki yazılım, 25 °C oda | Önceki, 35 °C oda | Bugünkü yazılım, 25 °C oda | Bugünkü, 35 °C oda |
|---|---|---|---|---|
| Kamera kapalı, hafif uyku | 31–36, orta 34 | 33–37, orta 35 | 31–36, orta 34 | 33–37, orta 35 |
| Bilek kıpırdıyor, saat uyanık, iş yok | 38–46, orta 42 | 40–48, orta 44 | 33–40, orta 36 | 35–41, orta 38 |
| Tek okuma ve sonraki 2 dakika, bilek kıpırdarken | 36–42, orta 39 | 38–43, orta 40 | 34–39, orta 36 | 35–40, orta 38 |
| Ses dinleme hep açık (alarm, siren, cam) | 40–49, orta 44 | 41–51, orta 45 | 35–42, orta 38 | 37–44, orta 40 |
| Yarım saat ard arda okuma | 41–51, orta 46 | 43–52, orta 47 | 38–43, orta 40 | 38–44, orta 41 |
| **Canlı bakış, yol uyarısı** (önceki: 10 dakika kesintisiz; bugünkü: bir saat, soğudukça yeniden açılarak) | 40–50, orta 45 | 42–52, orta 46 | 37–41, orta 39 | 37–41, orta 39 |

- **26 Aralık'tan önceki yazılım:** kamera boşta da çalışıyordu; saat uyanıkken hiçbir iş yapmasa bile ısınıyordu. İşlemcinin sınırı 70 °C idi.
- **Bugünkü yazılım** ([`PocRuntime.h`](../../firmware/poc/PocRuntime.h), `closedCase`): kamera son kareden 15 saniye sonra, işlemcinin yüksek hızı son işten 30 saniye sonra kapanır. Bilek bir kez 30 saniye durunca Wi-Fi de kapanır; sonraki hareket onu açmaz, yalnız işlemciyi uyanık tutar. Canlı bakış işlemci 50 °C'ye gelince kapanır; 42 °C'nin altında "Bileklik soğudu. Kamera hazır." denir ve kullanan yeniden açar. Tek okuma işlemci 46 °C'nin altındayken başlar. Üç dakikalık dinlenme soğutmazsa 60 °C'nin altında **bir** okuma açılır; saat bütünüyle susmasın diye. Yazıldı, kartta denenmedi.
- **Bunun bedeli:** canlı bakış ve yol uyarısı, her soğumada hemen yeniden açılsa bile, bir saatin ancak ≈%41'inde (25 °C oda) ya da ≈%32'sinde (35 °C oda) çalışır.
- **Sınırlar:** 40 °C kendi hedefimiz. 43 °C, 8 saatten uzun takılan yüzey için verilen aralığın alt ucu; 48 °C, 1 dakika ile 8 saat arası değen yüzey içindir ([kaynak ve notu](../../docs/verification/STANDARTLAR.md), ikinci el).
- **İşlemci sınırı nerede yetmez?** Canlı bakıştaki 41 °C ve aşağıdaki sayılar, birleşimlerin %95'inin altında kaldığı değerdir. Canlı bakışta 1000 birleşimin en kötüsü 42,4; bütün girdiler aynı anda en kötü ucunda olsa 45–46 °C.
  - İşlemcinin algılayıcısı arka yüzden 5 °C düşük okursa canlı bakışta 43–44, ard arda okumada 44–45 °C. 8 °C yüksek okursa bilek serin kalır ama okuma seyrekleşir: yarım saatte ≈9. Bu fark ölçülmedi.
  - Kayış gevşekse 42 °C, ikinci hesapta 43 °C.
  - Algılayıcı okunamazsa saat kuralı işler: 30 saniye çalış, 3 dakika dinlen. Saat dinlenirken uyursa 38–40, uyumazsa (bilek kıpırdıyorsa) 41–43 °C.
  - Başlayan okuma yarıda kesilmez; ard arda okumada 42–44 °C.
- **Kolda değilken** ısı bileğe geçemez. Canlı bakışta arka yüz önceki yazılımla 45–63, orta 53 (25 °C oda) ve 55–73, orta 63 (35 °C oda), bugünkü yazılımla 40–44, orta 41 ve 42–45, orta 43 °C. Masada çalışmış saat soğumadan takılmaz.
- **En belirsiz girdiler:** canlı bakışın çektiği akım (120–245 mA; kesintisiz çalışsa tek başına bilek yüzünü 42'den 51 °C'ye götürür), kasanın bileğe ne kadar iyi değdiği (42–49) ve derinin altındaki sıcaklık (42–46). Seeed'in wiki sayfası aynı yüz için 27 °C odada 63,6 °C yazıyor; ona oturtulsa orta değer 1 °C düşer. Güneş hesapta yok.
- **Kasa sensörü tek başına yetmez:** işlemcinin altında değil, yandaki karttadır. Bilek yüzü 40 °C'ye vardığında o 33–36 °C, işlemci 50–60 °C'dir. Bu yüzden asıl sınır işlemcinin sıcaklığıdır (`comfortStep`).

**İstasyonda şarj.** Son sütun: 40 °C'lik anahtarın sağlam pilde **boşuna** şarj kesme payı. Anahtarın 35 ile 45 °C arasında eşit olasılıkla açtığı varsayıldı.

| İstasyonda | Pil, 25 °C oda | Pil, 35 °C oda | Boşuna kesme, 20 / 22 / 25 / 28 °C oda, % |
|---|---|---|---|
| 26 Aralık'tan önceki: saat uyanık, kamera açık (0,60 W; varsayım) | 36–45, orta 40 | 46–55, orta 50 | 9 / 23 / 51 / 79 |
| Karşılaştırma: saat uyanık kalırsa, kamera kapalı (0,45 W) | 34–40, orta 36 | 44–50, orta 46 | 0 / 1 / 15 / 44 |
| **Bugünkü:** kamera kapalı, saat 30 saniye sonra uyur (0,22 W) | 29–33, orta 31 | 39–43, orta 41 | 0 / 0 / 0 / 1 |

**Şarj en çok 25 °C odada önerilir.** O odada şarjdan çıkan saatin arkası 36–43, orta 39 °C'dir; soğumadan takılmaz.

**Çizim ve akım önlemleri.** Hiçbiri uygulanmadı; dış ölçüyü değiştirmezler. Yazılım sınırı olmadan, 10 dakikalık kesintisiz canlı bakışta bilek yüzü, °C:

| Önlem | 25 °C oda | 35 °C oda | Bedeli |
|---|---|---|---|
| Arka kapakta, işlemcinin metal kapağının altında 0,5 mm derin, 10,6 × 12,6 mm hava cebi | 39–48, orta 43 | 40–50, orta 44 | Kart ≈2 °C daha ısınır; kapak orada 1,1 mm kalır (aşağıda) |
| Canlı bakışın ortalama akımını 100 mA'e indirmek | 37–42, orta 39 | 38–44, orta 41 | Kareler arasında işlemci ve Wi-Fi uyur. Ulaşılabildiği ölçülmedi |
| İkisi birden | 36–41, orta 38 | 37–43, orta 40 | — |
| İşlemcinin arkasından üst kabuğa bakır folyo | 37–45, orta 41 | 39–48, orta 43 | **Para ister, yalnız seçenek:** 15.000 TL sınırında neredeyse yer yok. Pedlere ve antene değmemeli |

**Hava cebi çizilmedi.** İstenen 0,8 mm derinlik 30 N parmak baskısında tutmuyor: reçine 32 MPa zorlanıyor (sınır 84 / 3 = 28) ve bir kablo eziliyor ([levha.json](levha.json)). 0,5 mm derini BioMed Clear ve Amber ile tutuyor (24 MPa, en dar yer 0,04 mm), White ile tutmuyor. Bugünkü yazılımla bilek yüzünün %95 değerini canlı bakışta 40–41 yerine 39, ard arda okumada 42–44 yerine 41–42 °C yapar. Kazanç 1–2 °C, kabloya kalan pay ise 0,04 mm olduğu için bu da çizilmedi; ısınma deneyi yetmezse yeniden bakılır.

Kartı ters çevirmek olmuyor: kamera kablosu yetmiyor (≈9 mm boş, ≈17 mm gerekir).

- **Isı anahtarı:** normalde kapalı KSD9700, **40 °C'lik** seçildi. Pilin karta yakın kenarına yapışır ve şarjı keser. 45 °C'lik olan payıyla 50 °C'ye kadar açmayabilir; Li-Po hücrelerin çoğu 45 °C'nin üstünde şarja izin vermez. Yalnız istasyondan şarjı keser; görüntü aktarırken oluşan ısıya karşı korumaz.
- **Anahtarın payı bilinmiyor:** satıcının sayfası yazmıyor; başka bir satıcı ±5 °C, [Rui Chi belgesi](https://static.chipdip.ru/lib/634/DOC009634768.pdf) ±3 ya da ±5 °C diyor. Yani 35 ile 45 °C arasında açabilir. **Gelen parçanın açma sıcaklığı ölçülür; 37–43 °C dışında açan kullanılmaz.** Geri kapanması 15 °C'ye kadar soğuma isteyebilir.
- **Bedeli:** sıcak odada (yukarıdaki pil sıcaklığı) anahtar normal şarjı da kesebilir. İstasyon algısı bunu göstermez; saat pil geriliminden anlamaya çalışır ([`ChargeWatch.h`](../../firmware/poc/ChargeWatch.h)). Pil 4,0 V'un altındaysa ve gerilim yükselmiyorsa en geç ≈65 dakikada "Saat şarj olmuyor. Isınmış olabilir…" der; gece ve sessiz kipte bunu istasyondan alınınca bildirir. 4,0 V'un üstünde bir şey söylemez. Bilgisayarda benzetimle denendi, **kartta denenmedi**.
- **Hücrenin belgesi hâlâ yok,** bu yüzden sınırın 45 °C olduğu da varsayımdır. Belgeli tek aday [Jauch LP503030JU](https://jauch.com/downloadfile/6656dfa0259dd598ff0561692b13c1f98/lp503030ju.pdf): 15–45 °C'de şarjımız uyuyor, 15 °C'nin altında uymuyor. Kargosuz bile en pahalı hesabı 15.138 TL'ye çıkarır, yuvası 0,1 mm yükselmelidir; Türkiye'ye gönderilip gönderilmediği doğrulanamadı.
- **Deney (yapılmadı):** kapak yapışmadan önce canlı bakış 10 dakika, sonra **istasyondan** tam şarj; USB'den şarj anahtarı atlar. **Bilek yüzünde ve pilde hedef en çok 40 °C** (kendi sınırımız). Geçmezse saat kapatılmaz.
- **Deneyde nereye bakılır?** İlk deneme insanda yapılmaz; hesap 43 °C'nin üstünü gösteriyor.
  1. **Bilek yüzünde işlemcinin tam altı:** parmak tarafındaki kenardan ≈16, başparmak tarafındaki kenardan ≈11 mm içeride (çizimde işlemcinin metal kapağının ortası). En sıcak yer burasıdır; pilin altına bakmak yanıltır.
  2. Aynı anda kasa sensörünün ve işlemcinin (`chipTempC`) gösterdiği. Aradaki fark, yazılımın gerçek sınırını belirler.
  3. Canlı bakışta, boşta ve istasyonda çekilen **ortalama akım**. Hesabın en belirsiz girdisidir; ölçülünce isi.json'daki `akimlar`a yazılıp hesap yenilenir.
  4. Şarjda pilin üstü ve odanın sıcaklığı.

## Açık işler

1. **Anten:** kitteki anten 37,4 × 17,5 mm. Yan duvara konunca en yakın metale 0,8 mm kalıyor; hedefimiz 3 mm idi. Wi-Fi menzili gövdede denenmeli.
2. **Kamera değişiyor:** üretici kiti OV3660'tan OV5640'a geçiriyor, hangisinin geleceği belli değil. OV5640 başının ve kablosunun ölçüsü gelen parçada doğrulanmalı.
3. **Yazılım bu karta uyarlandı, kartta denenmedi (24 Aralık).** `bash scripts/firmware/build_poc.sh modullu` derler: 1,63 MB, uygulama yuvasının %48'i. Tuşlar, pil ölçümü, kamera, kartın mikrofonu, titreşim, okuma ışığı, yükselteç anahtarı ve istasyon algısı bağlıdır ([`XiaoS3Board.h`](../../firmware/poc/XiaoS3Board.h)). İstasyona konunca "Şarj başladı.", temas kötüyse "Şarj teması zayıf…", alınınca "Şarjdan çıktı." der; istasyondayken düşme algılama kapanır, alarm çalar. Uyku düzeni ve iki yuvalı bölüm 24 Aralık'ta eklendi. Hareket sensörünün yönü [çizildi](#hareket-sensörünün-yönü), kartta denenmedi. Kalan: kameranın görüş açısı yazılımda hâlâ eski kameranındır (54° × 41°); gelen kamerada ölçülüp girilecek.
4. **Ses:** yükselteç PAM8403'tür; bu kartla denenmedi. Boşta pil çekmemesi için eksisini bir transistör keser ([devre](DEVRE.md)); yazılım bunu yapıyor (ses gelmeden 80 ms önce açar, 600 ms sonra kapatır; süreler ölçülmedi). Açılışta 4,7 kΩ onu kapalı tutar (hesap): kart açılırken ses bacağından tanı yazısı çıkar. Transistörün sesi ne kadar bozduğu dinlenip ölçülecek.
5. **Kasa çizildi, basılmadı.** Ölçüler parça gelince doğrulanacak. Sırayla: kumpas listesi, PETG deneme baskısı, sonra reçine. Mikrofonun modüldeki yeri belgede yazmıyor: deliğin yeri tahmindir. Karttan çıkan tellerin hepsinin yolu çizildi, küçük parçalar seçildi ([DEVRE.md](DEVRE.md)); gerçek boylar ve montaj payı açık ([çizilmeyen teller](#kablolar)).
6. **Pil güvenliği:** modülün pil girişinde ters bağlama koruması yok; kutuplar bağlamadan önce ölçülmeli.
7. **Ses filmi:** sesi ne kadar kıstığı ölçülmedi.
8. **Kablosuz güncelleme yazıldı, kartta denenmedi (24 Aralık)** ([sözleşme §4.19](../../docs/architecture/TELEFONSUZ_AJAN.md)). Kapak kapanmadan önce, sırayla: `firmware_release.py anahtar` (bir kez; yedeği alınır), `firmware_release.py kablo --yapi 1` ve USB ile yazma, `firmware_release.py paket --yapi 2` ve istasyonda "Saati güncelle". Bozuk yazılımda eskisine döndüğü de denenmeli. Anahtarsız yazılımla kapatılan saat bir daha güncellenemez.
9. **Kamera kapağı çizildi, basılmadı.** Basılan parçada dört kapaktan uyanı seçilecek; itme kuvveti (hesap 2,8 N; 0,8–4,7), tutuşu ve ışık geçirip geçirmediği (fenerle) ölçülecek. İzinli bir oturumda kullanıcıyla denenecek: açık mı kapalı mı dokunarak anlaşılıyor mu, kapağın hemen yanındaki 1,1 mm çıkan LED üçüncü bir tuş sanılıyor mu?
10. **Kameranın netliği:** odağı sabit tek kamera hem 30 cm'deki menüyü hem yolu net göremez. Gelen kamerada merceğin okumaya ayarlanıp ayarlanmadığı denenmeli. Buna çare olabilecek [dönen ayna](BAKIS.md#bırakılan-deneme-dönen-ayna) uzunluğu, fiyatı ve riski yüzünden bırakıldı.

11. **Kol hareketi:** gerçek bilekte denenmedi, eşikleri benzetimden geliyor. Telefonla kayıt yolu hazır, kayıt alınmadı. Uyku düzeni sensörü açık tutar, ama 100 ms'de bir baktığı için uykudaki ilk çevirme kaçabilir; denenmedi. Titreşimin sensörü şaşırtıp şaşırtmadığı ölçülecek.

12. **İnternetten deneme:** sunucu 23 Aralık'ta internete açıldı; denetim, okuma ve sesli soru bilgisayardan geçti. Kartla, ev ağı dışından denenmeli. Modem o zamana kadar alınmamalı.

13. **Isı çözülmedi, hesap kötü çıktı:** yazılım 26 Aralık'ta değişti (kamera boşta kapalı, işlemci sınırı 50 °C), kartta denenmedi; hesapta bilek yüzü yine 40 °C hedefini aşabiliyor ([ısı](#isı)). Sırada: (a) canlı bakışın ve boşta beklemenin akımını ölçmek; (b) beklemeden dönen kameranın rengine bakmak: bir [Seeed forum](https://forum.seeedstudio.com/t/xiao-esp32s3-sense-camera-sleep-current/271258?page=2) kullanıcısı OV3660'ta yalnız pembe görüntü aldığını yazmış, OV5640 için bilgi yok; **kartta ilk bu denenir**; (c) ısınma deneyi. Sınır pilde ve bilek yüzünde 40 °C (kendi sınırımız). Geçmeden kapak kapatılmaz.

14. **Pilin belgesi:** ısı anahtarı seçildi (40 °C), hücrenin belgesi hâlâ yok. Ekip satıcıdan ister ya da belgeli hücre seçer ([ısı](#isı)). O zamana kadar şarj yalnız gündüz, gözetim altında ve sıcak olmayan odada yapılır.

15. **Bedel:** en pahalı hesapta sınıra yalnız 149 TL kalıyor; kur ya da bir teklif bunu aşırabilir. İşlemci kartının 100 $'lık sepet şartı ayrıca çözülmeli (iki saat, yedek kart ya da stok gelirse başka mağaza). Önerilen yol, montajı ekibin eldeki aletlerle yapması: en çok 10.651 TL. Kartın teslimi 3–4 hafta.

[Rev A numune listesi](../v12-hissedilmez/SIPARIS_LISTESI.md) bu saat için gerekmez.

16. **Pil ≈20 saat gidiyor (hesap):** bilek kıpırdarken Wi-Fi kapalı ama işlemci uyanık. O sırada da kısa dilimlerle uyusa ≈33 saat olur; ama düşme algılama her ölçümü istiyor. Kartta sınanmadan yapılmaz.

17. **Sağ yan motoru (27 Aralık, isteğe bağlı):** çizimi ve hesabı [YON_TITRESIMI.md](YON_TITRESIMI.md)'de. Kasa basılmadan önce karar verilmeli, çünkü duvarda iki tel deliği ister. Önce [masa denemesi](YON_TITRESIMI.md#masa-denemesi) yapılır; solu sağdan ayırmaya yardım etmiyorsa takılmaz.
