# Bileklikte kamera ve operatör bağımsız eSIM seçimi

1 Ekim 2026. Kullanıcı tercihi: Android desteği korunacak; bileklikte kendi GPS alıcısı ve kamera bulunacak; telefonsuz yazı okuma, eSIM interneti üzerinden yapılacak. Bu belge ilk donanım seçim çalışmasıdır. Seçimler daha sonra [v0.3 şema, PCB yerleşim taslağı ve yazılımına](../versions/V03.md) eklendi. Önceki v0.2 kartları kamera/LTE içermez; bu araştırmadaki ilk güç/veri hesabı ile v0.3 MP3 hesabı ayrı senaryolardır.

**Mühendislik önerisi:** Kamera için ESP32-S3 Sense, bağlantı için Quectel EG915U-EU ve operatör/entegratör tarafından profillenmiş, uzaktan profil değiştirebilen MFF2 eUICC kullanılması. Bağımsız SAM-M10Q GPS ve nRF52840 yönlendirme denetleyicisi korunur. Henüz hiçbir modem biriminin Türkiye IMEI kaydı, hiçbir eSIM sipariş kodunun üç operatörle uyumu veya abonelik fiyatı doğrulanmış değildir.

## Operatör karşılaştırması

| Operatör | Resmî kaynakta görülen hizmet | Bu bileklik için açık kalan konu |
|---|---|---|
| Turkcell | Endüstriyel MFF2 ve tek/çok profilli seçenekler; çok profilli çözümde uzaktan profil değişimi. Kurumsal IoT cihazları için müşteri yöneticisi üzerinden tedarik ve profil yükleme görüşülüyor. | Seçilen eUICC sipariş kodu, profil standardı, başka operatöre geçiş koşulları, tek prototip için tedarik ve OCR verisine uygun tarife. |
| Vodafone Business | M2M hizmetinde eSIM profillerinin uzaktan yüklenmesi ve değiştirilmesi anlatılıyor. | MFF2 sipariş kodu ve pin uyumu, profil yönetim standardı, ilk aktivasyon yöntemi, başka operatöre geçiş ve tek cihaz aboneliği. |
| Türk Telekom | Kurumsal M2M veri hizmeti var. İncelenen tarife özel APN ve kullanım amacı koşulları getiriyor. | Özel bileklik için MFF2 eUICC/profil desteği kamuya açık bilgilerle doğrulanamadı. OCR fotoğrafı gönderme ve sentezlenmiş ses indirme kullanımının uygun tarifeyle yazılı kabulü gerekli. |

Kaynaklar: [Turkcell M2M SIM](https://www.turkcell.com.tr/kurumsal/dijital-is-servisleri/iot-nesnelerin-interneti/turkcell-m2m-esim), [Vodafone M2M ve eSIM](https://www.vodafone.com.tr/vodafone-business/m2m-data-hatti-ve-sim-karti), [Türk Telekom M2M tarifesi](https://kurumsal.turktelekom.com.tr/mobil/tarifeler/m2m-mobil-data-tarifesi). Türk Telekom sayfasının tam metni bu oturumda açılamadı; koşullar resmî alan adının arama dizinindeki metninden kontrol edildi, teklif aşamasında yeniden doğrulanmalı.

Bu karşılaştırma kapsamayı veya fiyatı sıralamaz. Kullanılacak şehir ve güzergâhlarda ölçüm olmadan bir operatörün daha iyi çekeceği söylenemez. Kurumsal hizmetin belgelenmiş olması, bireysel kullanıcının aynı hizmeti tek cihaz için alabileceğini göstermez.

## Operatör bağımsızlık nasıl sağlanır

Modem operatöre kilitli olmamalı; APN ve bağlantı ayarları değiştirilebilir olmalı. Ancak bunlar yalnız bağlantı katmanını çözer. SIM profilini değiştirmek için hem eUICC hem profil yönetim hizmeti bunu desteklemelidir. Birden fazla operatörle sözleşme ve uyumlu profiller olmadan cihaz otomatik olarak üç şebekenin hepsine bağlanmaz.

**MFF2 yalnız fiziksel paket biçimidir.** Tek profilli lehimli SIM, uzaktan operatör değiştirebilen eUICC ile aynı satın alma kalemi değildir. Telefon için verilen QR kodunun bu bileklikte doğrudan kullanılabileceği varsayılmayacak.

ST4SIM-200M, 5 × 6 mm MFF2 paketli ve SGP.02 tabanlı bir adaydır; başlangıç bağlantı profilini tedarik ortağı sağlar. Bu parçayı boş olarak almak abonelik veya profil yönetim hizmeti sağlamaz. SGP.32 ise IoT cihazları için başka bir yönetim mimarisidir; SGP.02 parçasına yalnız yazılım ekleyerek uyum sağlandığı varsayılmayacak. **Kesin eUICC sipariş kodu, hizmet sağlayıcısının desteklediği mimariye göre belirlenecek.** [ST veri özeti](https://www.st.com/resource/en/data_brief/st4sim-200m.pdf), [GSMA IoT ve tüketici standartları](https://www.gsma.com/solutions-and-impact/technologies/esim/esim-specification/).

## Modem ve kamera adayları

EG915U-EU, 23,6 × 19,9 × 2,4 mm boyutunda LTE Cat 1 bis modüldür; LTE FDD B1/3/5/7/8/20/28 destekler. Fotoğraf aktarımı için bu sınıfı seçmek mühendislik önerisidir; gerçek aktarım hızı anten ve şebekede ölçülecek. **EU varyantı, AT firmware sürümü ve eUICC desteği birlikte tedarik şartına yazılmalı.** Modül ailesinin sertifikaları belirli bir ürünün Türkiye IMEI kaydı değildir. [Quectel teknik özellikleri](https://developer.quectel.com/en/wp-content/uploads/sites/2/2024/11/Quectel_EG915U_Series_LTE_Standard_Module_Specification_V1.3.pdf).

Kamera adayı XIAO ESP32-S3 Sense; üretici güncel kamera kartında OV3660 kullanıldığını belirtiyor. Lens, bileği yazıya doğrultacak şekilde yerleştirilecek. Sabit odak ve bilek hareketi nedeniyle küçük yazı okuma mesafesi, ışık ve bulanıklık gerçek kartta sınanmalı. Bu modül seçiminde Wi-Fi bulunması, internet için telefon gerekeceği anlamına gelmez; hedef veri yolu LTE modemidir. [Seeed başlangıç rehberi](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/).

Hedef akış: fiziksel okuma düğmesi → kamerayı uyandır → JPEG çek → TLS ile yapılandırılmış OCR sunucusuna gönder → Türkçe ses yanıtını indir → bileklikte ses çıkışından oynat → kamera, ses yükselteci ve modemi kapat. nRF52840, GPS ve titreşim görevini ayrı yürütür. Bulut hatasında anlaşılır bir hata bildirimi gerekir; eski OCR yanıtı yeni çekimin sonucu gibi okunmamalı. İnternet yokken kayıtlı rota takibi korunur, yeni yazı okuma kullanılamaz. Bu akış henüz firmware'e eklenmedi.

## Türkiye IMEI kabul koşulu

IMEI modemin kimliğidir; eSIM profili ve EID ayrı kimliklerdir. Gerekli olan üretici tarafından atanmış özgün IMEI ve Türkiye'deki uygun kayıt durumudur. Satın alınacak fiziksel birimin IMEI'si, tedarikçi belgesi ve cihazdan okunan değerle eşleştirilmeli; [BTK e-Devlet IMEI sorgulaması](https://www.turkiye.gov.tr/imei-sorgulama) ile kontrol edilmelidir. Bu hizmet yasal ithalat ve kayıp/çalıntı durumunu sorgular. Genel model adı veya satıcıdaki “IMEI var” ifadesi yeterli kanıt sayılmaz.

Bu çalışma IMEI üretmedi, değiştirmedi, bir cihaz kaydetmedi ve abonelik açmadı. İmalat/ithalat yoluna uygun kayıt sorumluluğu tedarik sözleşmesinde belirlenmeli; prototipin ve seri ürünün süreci aynı varsayılmamalı.

## Güç ve PCB değişiklikleri

EG915U donanım kılavuzu modem rayı için 3,3–4,3 V aralığı; yalnız LTE kullanımında 2 A, GSM de kullanılacaksa 3 A sağlayabilen kaynak ister. UART 1,8 V seviyesindedir. Mevcut ana kartın 0,5 A sigortası ve XIAO/MCP1700 beslemesi modem yolu olarak kullanılamaz. Ayrı yüksek akım hattı, gerilim seviyesi dönüşümü ve kapalı devrelere sinyal üzerinden geri beslemeyi önleyen düzen gerekir. [Quectel donanım kılavuzu, bölümler 2.5 ve 3.5](https://quectel.com/content/uploads/2024/02/Quectel_EG915U_Series_Hardware_Design_V1.1.pdf).

**Pin eşlemesi açısından kritik:** Standart AT modül kılavuzunda MAIN_RXD=34, MAIN_TXD=35, MAIN_CTS=36, MAIN_RTS=37. QuecOpen dokümanındaki işlev eşlemesiyle karıştırılmamalı. PCB, satın alınacak kesin firmware/donanım varyantının dokümanına göre yapılmalı.

Başlangıç pil adayı korumalı 1S 1000 mAh veya üzeridir; kapasite tek başına yeterli değil, deşarj akımı, koruma kartı, kablo, anahtar ve konektör de darbe yükünü karşılamalı. Modem rayı düşük pilde 3,3 V altına düşmeden LTE kapatılmalı veya uygun regülasyon sağlanmalı. Şarj ve güç yolu yeniden tasarlanmalı; iki XIAO şarj çıkışı aynı pile gelişigüzel paralellenmemeli. LTE anteninin bilek/kasa üzerindeki ayarı, GNSS ile birlikte çalışması ve sıcaklık ölçümü yeni kartın kabul testlerine dahildir. Eski kasanın yeni parçaları alacağı varsayılmadı.

## Pil ve veri hesabı

`python3 scripts/common/cellular_budget.py` aşağıdaki **ölçülmemiş senaryoyu** yeniden hesaplar. Akımlar pil tarafına indirgenmiş toplam ek akımlardır; dönüştürücü kayıpları da ölçümde bu değerlere dahil edilecek.

- Pil: 1000 mAh, kullanılabilir pay %80; temel tüketim 3 mA.
- GPS: günde 2 saat boyunca 18 mA ek tüketim.
- Titreşim: günde 300 kez, her biri 0,22 saniye ve 60 mA.
- Bir okuma: bağlantı/çekim/aktarım için 30 saniye boyunca 450 mA ek; ardından 20 saniye ses için 120 mA ek tüketim. Bunlar üretici ölçümü değil, tasarım varsayımıdır. Ses aşamasında modem kapalı kabul edilir.
- Her okumada 200 kB JPEG ve 640 kB PCM ses; aktarım ek yükü için %20 pay. kB/MB burada onluk birimdir.

| Günde okuma | Hesaplanan pil süresi | 30 günlük veri tahmini |
|---|---:|---:|
| 10 | 125,3 saat | 302,4 MB |
| 30 | 79,5 saat | 907,2 MB |
| 60 | 51,3 saat | 1814,4 MB |

30 okuma/gün senaryosunda 72 saat için aynı varsayımlarla yaklaşık 906 mAh nominal kapasite gerekir. Bağlantı/aktarım aşaması 30 yerine 60 saniye sürerse 1000 mAh pil hesabı 54,2 saate düşer; 72 saat için yaklaşık 1328 mAh gerekir. Bu sonuçlar pil seçimi veya garanti değildir; bağlantı süresi ve zayıf sinyal sonucu ciddi değiştirir. Mevcut 500 mAh sürüm için verilen 72 saat hedefi kamera/LTE sürümüne taşınamaz. Fotoğraf boyutu, ses sıkıştırması ve yerel seslendirme seçimi veri kullanımını değiştirir.

## Tedarikçiye verilecek koşullar

1. EG915U-EU kesin sipariş kodu ve AT firmware sürümü; desteklenen eUICC, UART/TLS/PPP ve profil yönetimi yollarının belgeleri; operatör kilidi olmaması.
2. MFF2 **çok profilli eUICC** kesin kodu, EID, başlangıç profili ve Türkiye'de aktivasyonu; SGP.02 veya SGP.32 sürümü ve yönetim hizmeti; başka yerli operatöre geçişin teknik ve sözleşmesel koşulları.
3. Tek prototip ve sonraki adetlerde ayrı fiyat/MOQ; çip, aktivasyon, aylık veri, profil yükleme/değiştirme ve yönetim bedelleri. Görsel OCR yükleme ve ses yanıtı indirme kullanımına uygun paket/APN.
4. Teslim edilecek birimlerin özgün IMEI listesi, fatura/ithalat veya imalat kayıt süreci ve BTK sorgusunda görülecek durum. Kabul testinde IMEI ile seri numarası eşleştirmesi.
5. Telefon kapalıyken eSIM üzerinden HTTPS fotoğraf gönderme/ses alma; yeniden başlatma, zayıf sinyal, kota bitmesi ve operatör profili değişimi testleri. Pille akım/gerilim kaydı ve gerçek kullanım ömrü ölçümü.

Bu koşullar hazırlanmıştır; hiçbir operatöre veya tedarikçiye mesaj gönderilmedi. Yeni kart üretimi için kesin modem/eUICC tedariki, güç devresi, pin/ayak izi doğrulaması ve PCB yerleşimi henüz tamamlanması gereken işlerdir. Mevcut v0.2 ERC/DRC ve firmware test sonuçları bu yeni tasarıma ait değildir.
