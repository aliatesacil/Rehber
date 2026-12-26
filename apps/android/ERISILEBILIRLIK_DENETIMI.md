# Erişilebilirlik ve güvenlik denetimi (`app` modülü)

**Gerçek telefonda TalkBack denemesi yapılmadı.** Bu belge bir uygunluk belgesi değildir: 26 Aralık 2026'da masa başında, kaynak koddan, birim testleriyle ve emülatörde (Android 15; 393, 360 ve 320 dp genişlik) yapılan denetimdir. Emülatör imajında TalkBack, konuşma motoru ve konuşma tanıma yoktur; sesli komutun akışı sahte bir tanıyıcıyla denendi (`SpeechTurnTest`). Görme engelli bir kullanıcı denemedi.

Ölçütler açık metinlerden okundu: [WCAG 2.2](https://www.w3.org/TR/WCAG22/) (A ve AA) ve [EN 301 549 V4.1.1 (2026-09)](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf), madde 11. EN'deki madde numarası "11." ile WCAG numarasıdır: 1.4.3 → 11.1.4.3. "Sorun bulunmadı" yalnız yazılan yolla bakıldığını anlatır.

## Erişilebilirlik

| Ölçüt | Nasıl bakıldı | Sonuç | Kalan |
|---|---|---|---|
| 1.1.1 Resimlerin karşılığı | Kaynak testi, lint | Sorun bulunmadı: her resim ya adlı ya gizli | – |
| 1.3.1, 2.4.6 Başlıklar ve etiketler | Kaynak testi, emülatörde durak listesi | Sorun bulunmadı | TalkBack'in okuyuşu |
| 1.3.2, 2.4.3 Sıra | Emülatörde klavye (Tab) ve durak listesi | **Düzeltildi:** Geri'den sonra klavye odağı sayfa başına kaçıyordu; açılan satıra dönüyor | Yalnız ana ekranda klavyeyle gezildi |
| 1.3.3 Yalnız yer, renk ya da biçimle anlatım | Metin taraması | **Düzeltildi:** açılış sözü düğmeleri yalnız yeriyle ("en alttaki sol düğme"), 112 yönergesi rengiyle ("yeşil arama tuşu") anlatıyordu; şimdi adları söyleniyor | – |
| 1.3.4 Yön | Manifest, emülatörde döndürme | **Düzeltildi:** ekran dikey kilitliydi. Ayarlar → "Ekran dönsün" kilidi kaldırır ([W3C G214](https://www.w3.org/WAI/WCAG22/Techniques/general/G214) tekniği). Dönünce form ve sayfa kaybolmuyor | Varsayılan hâlâ dikey: dönen ekran düğmelerin yerini değiştirir |
| 1.3.5 Alanın amacı | Kaynak testi | **Düzeltildi:** kullanıcının adı ve e-posta alanları otomatik doldurmaya tanıtıldı; şifreler bilerek dışarıda | – |
| 1.4.1 Yalnız renkle anlatım | Kaynak testi | Sorun bulunmadı: durumlar yazıyla da var | – |
| 1.4.2 Kendiliğinden çalan ses | Kod, cihaz testi (düğmenin yeri) | Her ekrandaki "Durdur" konuşmayı keser | TalkBack konuşurken sesin kesilmesi telefonda dinlenmeli |
| 1.4.3 Yazı karşıtlığı (4,5:1) | `ContrastTest`, iki tema, 38 çift | **Düzeltildi:** bilgi kutularının başlığı 4,22:1, sayfadaki örnek yazı 4,48:1 idi. Şimdi en düşük çift 5,88:1 | Ekranda ölçülmedi, renk kaynaklarından hesaplandı |
| 1.4.4 Yazıyı %200 büyütme | Cihaz testi, bütün ekranlar | **Düzeltildi:** "Durdur", "Konuş", "Bekleniyor", "Dokunduğumu" ikiye bölünüyordu | 320 dp ekranda iki kat yazıyla sözcük hâlâ bölünüyor; içerik kaybolmuyor |
| 1.4.5 Resim içinde yazı | Kaynak dosyaları | Sorun bulunmadı: resimler çizim simgesi, içlerinde yazı yok | – |
| 1.4.10 Dar ekran (320) | Emülatörde 320 dp | **Düzeltildi:** alt düğmelerin yazısı bölünüyordu. Yana kaydırma yok. 360×760 dp telefonda ana sayfanın son satırı alttan kesikti, şimdi sığıyor | 320 dp'de ana sayfanın son satırları için aşağı kaydırılır |
| 1.4.11 Yazı dışı karşıtlık (3:1) | `ContrastTest`, iki tema, 30 çift | En düşük 3,30:1 (karanlık pencerede alan kenarı) | – |
| 1.4.12 Harf ve satır aralığı | EN metni | Uygulanmaz: EN bunu kullanıcının aralık değiştirebildiği işaretleme dilleri için ister, ekranlar burada Java koduyla kurulur | – |
| 1.4.13 Üzerine gelince ya da odakta açılan içerik | Kod taraması | Böyle içerik yok | – |
| 2.1.1, 2.1.2 Klavye | Emülatörde klavye | Ana ekranda her satıra gidiliyor, takılma yok | Öteki ekranlar klavyeyle gezilmedi |
| 2.2.1 Süre sınırı | Kod | Geri sayımlar: SOS 3–8 sn (çocuk ve yaşlı profilinde ekrandaki onaydan sonra beklemez, 0; ekran karanlıksa onay sorulmaz, 5 ve 8 sn sayılır); düşme 5–10 sn, telefonun "işlem yapma süresi" ayarı uzunsa en çok 30 sn. "İptal" denirken mesaj cümlenin bitmesini bekler, geri sayım başına bir kez ve en çok 5 sn. **Düzeltildi:** televizyon konuşurken bu bekleme bitmiyordu; telefon kendi "iptal de" cümlesini duyup geri sayımı durdurabiliyordu | İkisi de ölçütün kapatma, ayarlama ve uzatma seçeneklerini karşılamaz; "temel" istisnasına dayanır, bu yorum ekibindir. Dinleme süresinin de (12 ve 4,5 sn; telefon numarasında 22 sn; asistanda 15 sn) ayarı yok: "Konuş"a yeniden basmak ölçütteki seçeneklerden biri değildir, **açık kaldı** |
| 2.4.2 Pencere adı | Kaynak testi | Sorun bulunmadı | – |
| 2.4.4 Bağlantının amacı | Kod taraması | Bağlantı gibi çalışan yazı yok; tarayıcıyı açan tek düğmenin adı var | – |
| 2.4.7, 2.4.11 Görünen odak | Kaynak testi, emülatör görüntüsü | **Düzeltildi:** odak yalnız hafif bir gölgeydi; şimdi 4 dp çerçeve | Android'in kendi pencere düğmeleri platformun gösterimini kullanır |
| 2.5.1, 2.5.7 Hareket ve sürükleme | Kod | "Dokunduğumu söyle" dışında kaydırma hareketi isteyen iş yok; o kapalı başlar | – |
| 2.5.2 Dokunmayı geri alma | Kod | Düğmeler parmak kalkınca çalışır. Asistandaki isteğe bağlı "basılı tut" kipi basınca kayda başlar, bırakınca gönderir | O kipte ekrandan vazgeçme yolu yok, ses kısma tuşu iptal eder; kip kapalı başlar |
| 2.5.3 Görünen yazı adda geçer | Kaynak testi | **Düzeltildi:** 6 düğme ekranda yazandan başka adla okunuyordu (kol kaydında bitirme, kol ve yer; Kopyala; kayıttayken Konuş; acil kişiyi sil) | – |
| 2.5.4 Hareketle çalıştırma | Kod | Telefonu sallayarak ya da çevirerek yapılan komut yok; kol kaydı ölçümün kendisidir | – |
| 2.5.8 Dokunma hedefi (24 px) | Kaynak ve cihaz testi | Bütün düğmeler en az 48 dp ([Android önerisi](https://developer.android.com/guide/topics/ui/accessibility/apps)) | Kayıttan "basılı tut" ile çıkılır; ekran okuyucuyla dokunmak yeter |
| 3.1.1 Dil | Emülatörde pencerenin dili soruldu | **Düzeltildi:** İngilizce telefonda pencere "en-US" diyordu, şimdi "tr" | Android 12 ve öncesinde uygulama dilini bildiremez; pencerenin dili Android 14'ten beri sorulabilir |
| 3.2.1, 3.2.2 Odakta ya da girişte beklenmedik değişiklik | Kod taraması | Sorun bulunmadı: odak hiçbir ekranı açmaz; alana yazmak yalnız durum yazısını ve e-posta portuna uyan STARTTLS kutusunu değiştirir | – |
| 3.2.4 Aynı işe aynı ad | Metin taraması | **Düzeltildi:** "Tekrar oku düğmesine bas" deniyordu, düğmenin adı "Baştan" | – |
| 3.3.1, 3.3.3 Hata | Kaynak testi | **Düzeltildi:** hücresel ayar, acil kişi ve ad verme penceresinde hata alanın üstünde gösterilir, odak oraya gider; boş ad pencereyi kapatmaz | – |
| 3.3.2 Etiket ya da yönerge | Kaynak testi (1.3.1 ile) | Sorun bulunmadı: her alanın görünen etiketi var, biçim isteyenlerde örnek yazılı | Yönergelerin anlaşılırlığı bir kullanıcıyla denenmeli |
| 3.3.4 Geri alınamayan iş | Kaynak testi | **Düzeltildi:** acil kişi ve ad verilmiş eşya sorulmadan siliniyordu | – |
| 3.3.7 Aynı bilgiyi yeniden isteme | Kod | Kayıtlı acil kişiler bileklik kurulumuna hazır gelir; kurulumda girilen sunucu, "evet" denirse asistan ekranı için de saklanır | Bütün akışlar baştan sona gezilmedi |
| 3.3.8 Giriş yapma | Kod | Uygulamanın kendi girişi yok. Belirteç karekodla alınabilir, şifre alanlarına yapıştırma engellenmiyor | Şifre alanları otomatik doldurmaya bilerek kapalı; şifre yöneticisiyle denenmedi |
| 4.1.2, 11.5.2.x Ad, rol, durum | Kaynak ve cihaz testi | Sorun bulunmadı: anahtarlar açık/kapalı, listeler değer bildirir | TalkBack'in okuyuşu |
| 4.1.3 Durum iletileri | Kaynak testi, [TalkBack'in açık kaynağı](https://github.com/google/talkback) | Her ekranda canlı bölge var. **Düzeltildi:** TalkBack, kulaklık yokken mikrofon açıksa konuşmaz (`shouldSilenceSpeechWhenMicrophoneActive`); acil cümleden önce mikrofon artık kapanır ve cümleyi uygulama söyler | **Açık:** "Çevre seslerini dinle" mikrofonu sürekli açık tutar; aynı kurala göre TalkBack susabilir. Telefonda denenmeli |
| 11.6.2 Platformun erişilebilirlik özelliklerini bozmama | Kod | "Dokunduğumu söyle" TalkBack açıkken susar | Uygulama ses tuşlarını kullanıyor; Android'in iki ses tuşlu erişilebilirlik kısayolu denenmedi |
| 11.7 Kullanıcı ayarları | Kod, emülatör | Yazı boyutu, karanlık tema ve "animasyonları kaldır" izlenir | Karşıtlık ve renk düzeltme ayarları denenmedi |

Uygulamada karşılığı yok: video ve altyazı (1.2.x), kendiliğinden kayan içerik (2.2.2), yanıp sönme (2.3.1), harf kısayolu (2.1.4). EN 301 549 şu ölçütleri web dışı yazılım için boş bırakır: 2.4.1, 2.4.5, 3.1.2, 3.2.3, 3.2.6.

## Güvenlik ([OWASP MASVS](https://mas.owasp.org/MASVS/) başlıkları)

Kaynak denetimidir; sızma testi yapılmadı.

| Başlık | Sonuç | Kalan |
|---|---|---|
| STORAGE-1, STORAGE-2 | Dosyalar uygulamanın kendi klasöründe; bulut yedeği ve telefondan telefona aktarma kapalı; sistem günlüğüne hiçbir şey yazılmıyor. FileProvider yalnız `ocr/` ve `kol/` klasörlerini açar | Acil kişi numaraları uygulama ayarlarında ayrıca şifrelenmeden durur |
| CRYPTO-1, CRYPTO-2 | Sunucu belirteci Android Keystore'daki AES-GCM anahtarıyla saklanır | Gerçek telefonun Keystore'unda denenmedi |
| NETWORK-1 | Düz HTTP kapalı; tek bağlantı yolu `HttpsClient` | – |
| NETWORK-2 | Kullanıcının kendi kök sertifikası varsa bağlantı ona sabitlenir | Öteki sunucularda sabitleme yok: sunucu adresini kullanıcı belirler |
| PLATFORM-1 | **Düzeltildi:** USB izin alıcısı Android 13'ten eski sürümlerde başka uygulamalara açıktı (`UsbRouteLink`, iki modül). Dışa açık bileşenler: ana ekran, "REHBER ile oku" ve yalnız sistemin bağlayabildiği üç hizmet; birleşik manifestte ayrıca androidx'in `ProfileInstallReceiver`'ı (yalnız `DUMP` izni olan çağırabilir). Bütün `PendingIntent`'ler değişmez; bu yüzden Android USB cevabına cihazı ekleyemez ve eski kod cevabı tanımıyordu. **Düzeltildi:** cevap, izin istenen cihaza bakılarak değerlendirilir | USB'li telefonda denenmedi |
| PLATFORM-2 | WebView yok | – |
| PLATFORM-3 | Belirteç ve şifre girilen ekranlarda ekran görüntüsü kapalı | – |
| CODE-1, CODE-3 | Hedef Android 16 (`targetSdk 36`), en düşük Android 8.0 (`minSdk 26`): uygulama eski telefonlara da kurulur, en düşük sürümü yükseltmek ekibin kararıdır. Derleme çevrimdışı | `androidx.core` ve `exifinterface`'in daha yeni sürümü var; internet açıkken yükseltilmeli |
| CODE-2 | Uygulanmadı | Zorunlu güncelleme yok; uygulama mağazada değil |
| AUTH-1 | Sunucuya her istek HTTPS üzerinden cihaz belirteciyle gider; yetkiyi sunucu denetler | Sunucu bu denetimin dışındadır |
| AUTH-2, AUTH-3 | Uygulama kilidi ve hassas işlerden önce ek doğrulama **yok**: silme ve bağlantı kaldırma yalnız onay ister | Kilidi açık telefonu eline alan hepsini yapabilir; karar ekibindir |
| PRIVACY-1 | İzinler iş başlayınca sorulur; kamera görüntüsü telefonda kalır; ML Kit'in kullanım günlüğü gönderimi kapalı | İzinleri reddederek bütün ekranlar gezilmedi |
| PRIVACY-2 | Kod taramasında cihaz kimliği, reklam kimliği ve analiz kodu bulunmadı | Ağ trafiği dinlenmedi |
| PRIVACY-3 | "Asistan ve hesaplar" ekranı neyin nerede saklandığını yazar | Gizlilik politikası ve mağaza veri beyanı yok (uygulama mağazada değil) |
| PRIVACY-4 | Acil kişi, ad verilen eşya, sunucu bilgisi, konuşma geçmişi ve hafıza uygulamadan silinir | Bütün silme yolları cihazda denenmedi |
| RESILIENCE-1 … 4 | Bakılmadı; kurcalama ve tersine mühendislik önlemi eklenmedi | [MASVS](https://mas.owasp.org/MASVS/11-MASVS-RESILIENCE/) bunların yokluğunu tek başına açık saymaz |
| CODE-4 | Paylaşılan dosya, karekod ve sunucu cevabı boyut ve biçim denetiminden geçer | – |

## Testi yeniden koşma

```sh
source scripts/env.sh && cd apps/android
./gradlew --offline testDebugUnitTest lintDebug assembleDebug
./gradlew --offline :app:connectedDebugAndroidTest   # açık emülatör ya da telefon ister
```

## Telefonda denenecekler

1. TalkBack açıkken ana sayfadan "Yazı oku" ve "Acil yardım"a ulaşma, Geri'den sonra okumanın yeri.
2. "Saat kaç? Göğsüm çok ağrıyor" sözü: acil soru gelmeli. "Dur": ses hemen susmalı. Telefonun kendi konuşma tanımasıyla bekleme süreleri; "düştüm" derken ekranı kapatma. Arkada televizyon açıkken "dur" ve geri sayımda "iptal". Dinlerken düşme uyarısı gelmesi: telefon kendi "Durdur'a bas" sözüne uymamalı.
3. TalkBack açık, kulaklık yokken "Çevre seslerini dinle"yi açmak: TalkBack konuşmaya devam ediyor mu?
4. İngilizce dilli bir telefonda TalkBack'in Türkçe sesle okuması.
5. İki ses tuşuna birlikte basarak TalkBack açma (uygulama öndeyken).
6. "Ekran dönsün" açıkken kamera ekranı; klavye ya da anahtar erişimiyle bütün ekranlar.
