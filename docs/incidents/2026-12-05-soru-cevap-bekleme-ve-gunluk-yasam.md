# REHBER — En hızlı cevap, bekleme deneyimi, günlük yaşam ve her yaş için eklemeler

5 Aralık 2026 · Sorular: Kullanıcı soru sorduğunda cevabı en hızlı nasıl alır? Cevabı beklerken ne olmalı? Görme engelli birinin günlük hayatında başka ne kolaylaştırılabilir (az ışık gibi)? Bileklik her yaşa nasıl uyar? Ergonomide eksik kalan ne var?

Bu rapor [4 Aralık ergonomi raporunun](2026-12-04-hissedilmeyen-bileklik-ergonomisi.md) ve [29 Kasım hız raporunun](2026-11-29-hiz-ve-yeni-ozellikler.md) devamıdır; onlarda yapılanlar burada tekrarlanmaz.

## Kısa cevap

- **En hızlı cevap, telefondan hiç çıkmayan cevaptır.** Saat, tarih, pil ve "bilekliğim nerede" artık kamera ve ağ kullanılmadan, soru tanındığı anda cevaplanıyor. Cümleler sorulan bilgiyle başlıyor ("Saat 14:05."). Kesin tanınan sorular kullanıcı susmadan, ara sonuçtan çalışıyor.
- **Beklerken sessizlik olmamalı, ama gevezelik de olmamalı.** Soru duyulduğu an tek vuruş; ilk saniye sessiz; sonra hafif tik; 2,5. saniyede tek kısa cümle ("Bakıyorum."); 6. saniyede "hâlâ çalışıyorum"; 10. saniyede vazgeçme yolu; 20. saniyede nedenini söyleyen son. Cevap geldiği an hepsi kesilir. Aynı düzen telefonda (`WaitCoach`) ve bileklikte (`AnswerWait`) çalışıyor.
- **Az ışık:** "Işığı bul" modu parlaklığı sese çevirir (ışığa döndükçe ses incelir ve hızlanır). Bileklik çekimden önce ışığa göre pozlama/LED seçer, loşta kolun durduğu anı bekler, karanlıkta yürürken isteğe bağlı görünürlük ışığı yakar.
- **Günlük yaşam:** sessiz dokunsal saat, cevap öncesi soran düşme algılama, "Neredeyim?" sorusuna sokak adresi, pilin volt yerine yüzde olarak söylenmesi.
- **Her yaş:** dört kullanım profili (Çocuk, Standart, Kıdemli, Uzman) ve iki çocuk bedeni (3XS, XXS). Çocuk bileklerinde (115–140 mm) basınç sınırının altında kalan bilek sayısı 15/30'dan 26/30'a çıktı.
- **Bulunan ve düzeltilen eksikler:** canlı okuma ekranı TalkBack kapalıyken yazı ararken hiç ses vermiyordu; pil yalnız volt olarak görünüyordu; "Neredeyim?" cevap vermek yerine paylaşım penceresi açıyordu.

Hiçbiri gerçek kullanıcıyla ya da gerçek donanımda denenmedi. Kanıtlar birim testleri, CAD denetimi, hesap modeli ve Android emülatörüdür (bkz. [Doğrulanmayanlar](#doğrulanmayanlar-ve-sonraki-adımlar)).

## 1. Soru sorulduğunda süre nereye gidiyor?

Telefonda sesli soru için adımlar. Süreler gerçek cihazda ölçülmedi; ayar değerleri ve tipik değerlerdir.

| Adım | Süre | Kısaltmak için ne yapıldı |
|---|---|---|
| "Sesli komut"a dokunma → dinlemeye başlama | ≈0,1–0,3 sn (tahmin) | Sözlü "dinliyorum" yok; yerine anında tik ve dokunsal vuruş (bu çalışma) |
| Sorunun söylenmesi | 0,6–1,5 sn | Kısa sorular yeter: "Saat kaç", "Pil", "Yardım" |
| Konuşma bitti kararı | 450–600 ms sessizlik (ayar) | Kesin sorular ara sonuçtan çalışır; bu bekleme atlanır (`parsePartial`: "saat kaç", "pil", "yardım", "neredeyim", "ışığı bul" eklendi) |
| Soruyu anlama | < 1 ms | Yerel kural tabanlı ayrıştırıcı; ağ yok |
| Cevabı üretme | Yerel: ≈0. Kamera: açılış + 3–4 kare. Adres: ağ, 0,3–3 sn (tahmin) | Yerel cevaplar kamera ve ağdan ayrıldı (`QuickAnswer`); adres gelmeden önce bilinen kısım söylenir |
| İlk sesin çıkması | TTS motoruna bağlı | Sorulan bilgi cümlenin başında; uzun metinde ilk cümle önce (`SpeechChunker`, 29 Kasım) |

İlkeler:

1. **Önce yerelde cevapla.** Ağ ve kamera gerektirmeyen her soru (saat, tarih, pil, yardım, son okunan, kalan yol) hiç beklemeden cevaplanır.
2. **Cevap cümlenin başında.** "Saat 14:05." Kullanıcı bilgiyi alınca dinlemeyi bırakabilir.
3. **Bilineni hemen, kalanı gelince söyle.** "Neredeyim?" önce en yakın rota noktasını söyler, adres gelince ekler.
4. **Kararsız kalınacaksa bekle.** "Işık" tek başına ara sonuçtan çalışmaz; kullanıcı "ışığı bul" ya da "ışık açık mı" diyor olabilir. Yanlış komutu geri almak, 0,5 saniye beklemekten pahalıdır.
5. **Durdur her zaman önce gelir.** Bekleme sırasında da çalışır ve bütün ipuçlarını keser.

### Eklenen sorular (Android, [VoiceCommandParser.java](../../apps/android/app/src/main/java/org/rehber/bileklik/VoiceCommandParser.java), [QuickAnswer.java](../../apps/android/app/src/main/java/org/rehber/bileklik/QuickAnswer.java))

| Soru | Cevap | Kaynak |
|---|---|---|
| "Saat kaç?" | "Saat 14:05." | Telefon saati |
| "Bugün günlerden ne?", "Ayın kaçı?" | "Bugün 5 Aralık 2026, Cumartesi." | Telefon takvimi |
| "Pil ne kadar?" | "Bileklik pili yaklaşık yüzde 80. Telefon pili yüzde 64." | Son BLE telemetrisi + telefon |
| "Neredeyim?" | En yakın rota noktası, ardından sokak adresi | Son konum + sistemin adres servisi |
| "Konumumu paylaş" | Paylaşım penceresi (eski "Neredeyim" davranışı) | — |
| "Bilekliğim nerede?" | Bileklik titrer | BLE `FIND` |
| "Işığı bul" | Sesle ışık arama modu | Kamera parlaklığı |
| "Yardım", "Ne yapabilirsin?" | Sorulabilecekler listesi | — |

Okuma sayfasına dokunarak kullananlar için "Saat ve pil" ve "Işığı bul" kutucukları eklendi. Anlaşılmayan soru artık "Yardım de" diye yönlendiriyor. Yardım cümlesindeki her sorunun ayrıştırıcıda karşılığı olduğu testle denetleniyor.

**Gizlilik notu:** Uygulamada bilerek `INTERNET` izni yok. Sokak adresi Android'in sistem adres servisinden (`Geocoder`) geliyor; bu servis konumu kendi sağlayıcısına gönderir. Sorgu yalnız kullanıcı "Neredeyim?" diye sorduğunda yapılır. İstenmezse `answerWhereAmI()` içindeki adres adımı kaldırılabilir; en yakın rota noktası yerelde kalır.

## 2. Cevabı beklerken ne olmalı?

Gören kullanıcı dönen bir simge görür. Görme engelli kullanıcı için sessizlik, "duymadı" ya da "dondu" ile aynıdır. Öte yandan sürekli ses, cevabı geciktirir ve yorar.

Dayanak:
- Tepki süresi için bilinen üç eşik: ≈0,1 sn "anında", ≈1 sn "düşünce akışı bozulmaz", ≈10 sn "dikkat dağılır" (Nielsen 1993).
- Sesli asistanlarla yapılan bir sanal gerçeklik deneyinde gecikme ≈4 saniyeyi geçince deneyim belirgin kötüleşti; doğal sözlü dolgular algılanan bekleme süresini iyileştirdi, yalnız ses/simge gibi edilgen bekleme işaretleri anlamlı bir fark yaratmadı ([arXiv 2507.22352](#kaynaklar), ön baskı).
- Google'ın sesli arayüz rehberi kısa işaret seslerinin az sayıda ve birbirinden kolay ayrılır olmasını önerir ([kaynak](#kaynaklar)).

Bu yüzden tik sesi "bekleme süresini kısaltmak" için değil, yalnız "cihaz çalışıyor" bilgisini vermek için kullanılıyor; algılanan süreyi kısaltma işi tek kısa cümleye bırakıldı.

| Zaman | İpucu | Ne duyulur / hissedilir |
|---|---|---|
| 0 | `ACK` | Tek vuruş + kısa tık: "duydum". Söz yok. |
| 0–1 sn | — | Sessizlik. Yerel cevaplar burada gelir. |
| 1 sn'den sonra, 1,5 sn'de bir | `TICK` | Hafif dokunsal vuruş + kısık tık (bileklikte `WorkingTick`) |
| 2,5 sn | `FILLER` | "Bakıyorum." / "Yazıyı arıyorum." / "Konumuna bakıyorum." |
| 6 sn | `STILL_WORKING` | "Hâlâ çalışıyorum, az kaldı." |
| 10 sn | `SLOW_HINT` | "Bu biraz uzun sürdü. Beklemek istemezsen Durdur de." |
| 20 sn | `TIMEOUT` | "Cevap alınamadı. Biraz sonra tekrar dene." |

Kurallar: her sesli ipucu bir beklemede en fazla bir kez söylenir. Konuşmadan sonra 1,8 sn tik gelmez. Geç kalan yoklama yalnız o anki aşamayı alır, eski cümleleri arka arkaya söylemez. Cevap geldiğinde ya da Durdur dendiğinde hepsi kesilir.

Profile göre zamanlama: Çocuk ve Kıdemli profilde ilk cümle 1,8. saniyede, zaman aşımı 25. saniyede. Uzman profilde dolgu cümlesi yok, yalnız tik. Canlı kamera aramasında zaman aşımı yok (aramayı kullanıcı bitirir); ipuçları 3,5 / 8 / 15. saniyede. Bileklikten LTE ile okumada dolgu 2. saniyede, zaman aşımı 30. saniyede.

Nerede çalışıyor:
- [WaitCoach.java](../../apps/android/app/src/main/java/org/rehber/bileklik/WaitCoach.java): fotoğraftan okuma, "Neredeyim?" adres sorgusu ve canlı okuma ekranı.
- [AnswerWait.h](../../firmware/system/AnswerWait.h): bilekliğin ortak kütüphanesi; eski sabit 2 saniyelik tikin (`pollWorkingTick`) aşamalı karşılığı. Henüz bir cihaz hedefine bağlanmadı.

**Bulunan eksik:** [InstantReadActivity](../../apps/android/app/src/main/java/org/rehber/bileklik/InstantReadActivity.java) ipuçlarını yalnız ekrandaki yazıya yazıyordu. TalkBack kapalıyken kullanıcı kamerayı tutup yazı bulunana kadar hiçbir şey duymuyordu. Ekran artık kendi sesiyle konuşuyor (TalkBack açıksa yalnız yazıyı günceller, çift ses olmaz); karanlık ve "yazı görünmedi" ipuçları da sesli.

Emülatörde gözlenen (Android emülatörü, metin içermeyen sanal kamera sahnesi): 2. saniyede açılış ipucu, 5. saniyede "Yazıyı arıyorum.", 9,5. saniyede "Hâlâ arıyorum. Kamerayı yazının üstünde yavaşça gezdir.", 16,5. saniyede "Henüz yazı göremedim…". Çökme yok.

## 3. Az ışık

Gören biri havanın karardığını fark edip lambayı yakar; görme engelli kullanıcı bunu ancak okuma başarısız olunca öğrenir. Önceden olanlar: ışık ölçümü, karanlıkta otomatik flaş, sunucuda karanlık kare reddi.

Eklenenler:

- **"Işığı bul" ([LightSeeker.java](../../apps/android/app/src/main/java/org/rehber/bileklik/LightSeeker.java)).** Kamera çevrildikçe parlaklık sese dönüşür: 220 Hz'den 1.760 Hz'e (üç oktav, logaritmik) incelir, bip aralığı 900 ms'den 110 ms'ye kısalır. Seviye değişip üç kare sabit kalınca tek kelime söylenir ("Karanlık.", "Loş.", "Aydınlık.", "Çok parlak. Işık kaynağı bu yönde."). Kullanım yerleri: yatmadan önce ışıkların kapalı olduğunu denetlemek, yabancı bir odada pencereyi ya da aydınlık kapıyı bulmak, okumadan önce ışığın geldiği yönü öğrenmek. Bu modda flaş otomatik açılmaz (ölçümü bozar).
- **Çekim planı ([LowLightAssist.h](../../firmware/system/LowLightAssist.h)).** Bileklik çekimden önce parlaklığa bakar: aydınlıkta hemen çeker; loşta pozlamayı uzatır ve kolun durduğu ilk 150 ms'yi bekler (en çok 1,2 sn); karanlıkta LED'i yalnız çekim anında, cilt sıcaklığı bütçesi kadar yakar; LED kullanılamıyorsa boş kare yüklemek yerine hemen "Ortam karanlık. Işığı aç ya da ışığa dön" der. Eşikler mevcut `classifyAmbientLight` ile aynıdır (test ediliyor).
- **Görünürlük ışığı (`VisibilityBeacon`).** Tersinden bir sorun: karanlıkta kullanıcı da sürücülere görünmez. Kullanıcı açarsa, karanlık 20 saniye sürdüğünde ve kullanıcı yürüyorsa dış LED saniyede bir 60 ms yanar. Dururken bir dakika sonra, pil %20'nin altında, mahremiyet modunda ve bileklik takılı değilken söner. v84 gövdesinde dışa bakan bir LED'in yeri ve görünürlüğü henüz tasarlanmadı.

## 4. Günlük yaşamda başka neler

Kör yetişkinlerle yapılan bir ev içi çalışmada katılımcılar kaybolan eşyayı bulmayı zor buldu ve dijital araçlardan önce dokunsal araçları tercih etti ([Turkstra vd. 2025](#kaynaklar)). Eklemeler bu yönde seçildi:

| Eklenen | Ne işe yarar | Dosya |
|---|---|---|
| Sessiz dokunsal saat | Saati ses çıkarmadan titreşimle söyler: derste, toplantıda, ibadette, uyuyan birinin yanında. Saat için uzun = 5, kısa = 1; duraklama; dakika için uzun = 15, kısa = 5 (en yakın 5 dakikaya). 2:40 = kısa kısa, duraklama, uzun uzun kısa kısa. En uzun saat 6 saniyeden kısa. | [HapticClock.h](../../firmware/haptics/HapticClock.h) |
| Düşme algılama | Serbest düşüş → darbe → hareketsizlik görülürse bileklik titreşir ve sorar: "Düştün mü? İyiysen durdurma tuşuna bas." 30 saniyede iptal edilmezse SOS başlar. Yalnız tuş iptal eder. Takılı değilken çalışmaz. | [FallDetector.h](../../firmware/health/FallDetector.h) |
| "Bilekliğim nerede?" | Telefon bilekliği titretir; kullanıcı sesi/titreşimi izleyerek bulur. | `VoiceCommandParser` → BLE `FIND` |
| Pil yüzdesi | Pil sesli cevapta ve ekranda yüzde olarak verilir (5'e yuvarlanır); volt yanında kalır. Tek hücre Li-Po için dinlenme gerilimi eğrisi kullanılır; yük altında birkaç puan düşük gösterebilir. | `QuickAnswer.lipoPercent` |
| "Neredeyim?" adresi | Sokak, mahalle, ilçe sırasıyla sesli adres. | `MainActivity.answerWhereAmI` |

Düşme algılamanın sınırı: bilek, düşme algılama için en zor yerdir; el çırpmak ve kapı çalmak da "darbe" üretir. Standart ayar serbest düşüş ister ve bu hareketleri eler; hassas ayar (kıdemli profil) yumuşak düşmeleri de yakalar ama eli masaya sertçe koymak gibi hareketlerde ön uyarı verir. Testler sentetik ivme izleriyle yapıldı; eşikler gerçek bilek kayıtlarıyla ayarlanmadan duyarlılık ya da özgüllük iddia edilemez.

Yapılmayan ama değerli görünenler: para (banknot) tanıma ve "bu ne?" gibi açık uçlu görüntü soruları. İkisi de eğitilmiş bir model gerektirir; renk ya da kural tabanlı çözüm güvenilir olmaz.

## 5. Her yaş için

### 5.1 Kullanım profilleri

Yaşla ve deneyimle değişen ayarlar tek dokunuşla seçilir; her ayar sonradan tek tek değiştirilebilir. Android: [UserProfile.java](../../apps/android/app/src/main/java/org/rehber/bileklik/UserProfile.java) (Okuma sayfasında "Kullanım profili" düğmesi); firmware: [UserProfile.h](../../firmware/system/UserProfile.h).

| | Çocuk | Standart | Kıdemli | Uzman |
|---|---|---|---|---|
| Konuşma hızı (bileklik, kelime/dk) | 150 | 165 | 140 | 220 |
| Yönlendirme | adım adım | adım adım | adım adım | kısa |
| Ses | düşük başlar, en çok orta | orta | yüksek | orta |
| Çift basış penceresi | 450 ms | 450 ms | 650 ms | 280 ms |
| Titreşim ölçeği | 0,85× | 1× | 1,25× | 1× |
| Beklerken ilk cümle | 1,8 sn | 2,5 sn | 1,8 sn | yok (yalnız tik) |
| Düşme algılama | kapalı | kapalı | açık, hassas | kapalı |
| SOS'ta yakına haber | evet | — | evet | — |

Gerekçeler: titreşim duyarlılığı yaşla azalır (Verrillo 1980), bu yüzden kıdemli profilde titreşim güçlü başlar; kişiye özel ayar yine `AdaptiveHaptics` ile yapılır. Çocukta ses üst sınırı işitme sağlığı için ortadadır ve uzun basışla en yüksek kademeye geçilemez. Düşme algılama çocukta kapalıdır; oyun sırasında sürekli ön uyarı verirdi. Profil değerleri tasarım kararıdır, kullanıcıyla ölçülmedi.

### 5.2 Çocuk bedenleri (3XS, XXS)

v84'ün beş bedeni yetişkin bileklerine (142–191 mm) göre seçilmişti. 6–17 yaş Türk çocuklarında ortalama bilek çevresi erkeklerde 13,0–16,8 cm, kızlarda 12,5–15,5 cm ([Öztürk vd. 2017](#kaynaklar)). 115–140 mm arası 30 bilekte (6 çevre × 5 kesit biçimi) hesap:

| | Yalnız yetişkin bedenleri | Çocuk bedenleriyle |
|---|---|---|
| Tepe basınç ≤ 4,3 kPa olan bilek | 15 / 30 | **26 / 30** |
| En kötü tepe basınç | 7,56 kPa | 5,27 kPa |
| En kötü ortalama basınç | — | 3,64 kPa |

Her hücre "beden, tepe basınç (kPa)"; rahat kayış:

| Bilek çevresi \ derinlik/genişlik | 0,62 | 0,66 | 0,70 | 0,74 | 0,78 |
|---|---|---|---|---|---|
| 115 mm | XS 4,0 | XXS 4,4 ⚠ | XXS 4,1 | 3XS 4,0 | 3XS 5,3 ⚠ |
| 120 mm | XS 4,3 ⚠ | XS 3,9 | XXS 4,0 | 3XS 4,2 | 3XS 4,2 |
| 125 mm | S 3,8 | XS 3,9 | XS 4,3 | XXS 3,9 | 3XS 3,8 |
| 130 mm | S 3,6 | XS 4,4 ⚠ | XS 3,7 | XXS 3,9 | XXS 4,2 |
| 135 mm | S 3,7 | S 3,7 | XS 3,7 | XS 4,0 | XXS 3,6 |
| 140 mm | M 3,6 | S 3,4 | S 4,3 | XS 3,5 | XXS 3,9 |

- Sınırı aşan dört bilekten üçü 4,35–4,37 kPa ile model belirsizliği (≈±0,2 kPa) içinde; biri açıkça üstünde (115 mm, en yuvarlak kesit: 5,27 kPa).
- **3XS:** alt yüz R 27 mm; **XXS:** R 29,5 mm. İkisi de 8/8 parça ve 21/21 sıfır çakışma probundan geçti. Kütle 17,5 ve 17,4 g. 3XS'te pil hücreleri ilk denemede yan duvarla 13,4 mm³ çakıştı; hücre ekseni 13,9'dan 13,5 mm'ye alınınca çakışma kalmadı.
- Beden tarağına iki plaka eklendi. Çocuk plakaları nokta yerine yatay kabartma çizgiyle tanınır: 1 çizgi XXS, 2 çizgi 3XS.

**Sınır — çocukta "hissedilmez" hedefine ulaşılmadı.** Çocuk bedenleri yalnız alt yüzün eğriliğini düzeltir; gövde yetişkin boyutunda kalır: 52 mm genişlik, 35 mm boy. 125 mm çevreli bir bileğin genişliği ≈45–47 mm, 115 mm'likte ≈41–44 mm'dir; gövde bilekten geniştir ve kenarları ciltten 7,6–11,2 mm yüksekte kalır (yetişkinde 6,7–8,4 mm). Küçük çocuklar için ya bileklik önkolun daha geniş yerine takılmalı ya da daha dar bir çocuk gövdesi (daha küçük pil ve kart) tasarlanmalıdır. Çocuk yüzdelik tablosu da birincil kaynaktan doğrulanmalı; 115 mm alt ucu bir varsayımdır.

### 5.3 İleri yaş: ince ve hassas cilt

Yaşla cilt incelir ve daha kolay zedelenir ([kaynak](#kaynaklar)). Bunun için ölçülmüş bir basınç sınırı bulunamadı; model yalnız duyarlılık için kullanıldı: doku yatağı 15 yerine 25 kPa/mm alınınca (kemiğe daha yakın, daha sert yatak) yetişkin 45 bilekte sonuç:

| Kayış gerginliği | Tepe ≤ 4,3 kPa | En kötü tepe | Ortalama ≤ 2,7 kPa |
|---|---|---|---|
| Rahat (1,5 N) | 37 / 45 | 5,00 kPa | 29 / 45 |
| Bir kademe gevşek (1,0 N) | **45 / 45** | 3,86 kPa | **45 / 45** |

Sonuç: ince ciltli kullanıcıda kayış bir kademe gevşek takılmalı. Yaylı nabız adası gevşek kayışta da 45 bilekte cilde değiyor. 25 kPa/mm bir varsayımdır; ölçülmedi.

## 6. Yazılım denetimi

5 Aralık 2026'da bu makinede çalıştırıldı:

| Denetim | Sonuç |
|---|---|
| Android birim testleri (`:app:testDebugUnitTest`) | 73 test, 15 sınıf, hata yok (bu çalışmayla +28 test: `WaitCoach` 10, `QuickAnswer` 7, `LightSeeker` 5, `UserProfile` 3, `VoiceCommandParser` +3) |
| Android lint + debug APK | 0 hata, 24 uyarı (çoğu sabit metin uyarısı); APK üretildi |
| Android emülatörü | "Saat ve pil" doğru saat/tarih/pil cevabı; "Işığı bul" açıldı, seviye söylendi, dokununca sonuçla döndü; canlı okumada bekleme ipuçları beklenen anlarda; profil düğmesi çalışıyor; çökme yok |
| Firmware C++17 medya testleri (ASan/UBSan, `-Werror`) | 8/8 geçti: 7 mevcut + yeni [daily_assist_test.cpp](../../tests/media/daily_assist_test.cpp) |
| Eski bütünleşik testler (`firmware`, `gnss`, `firmware_integration`) | 3/3 geçti |
| OCR servisi | 22 test geçti |
| Rota ve sertifika Python testleri | 8 + 4 test geçti |
| Konfor modeli oracle'ı | 33 denetim geçti (+11) |
| v84 CAD, 3XS ve XXS | Her biri 8/8 parça, 21/21 prob |

Çalıştırılmayanlar: `scripts/check.sh` içindeki KiCad ERC/DRC adımı (bu makinede `kicad-cli` kurulu değil), STM32/nRF hedef derlemeleri ve yetişkin bedenlerinin CAD denetimi (bu çalışmada değişmediler).

Not: `./gradlew` için `source scripts/env.sh` gerekir; yoksa `JAVA_HOME` bulunamaz ve Gradle hiçbir test çalıştırmadan çıkar.

## Doğrulanmayanlar ve sonraki adımlar

1. **Gerçek kullanıcı.** Bekleme zamanlamaları, dolgu cümleleri, dokunsal saat kodu ve profil değerleri görme engelli kullanıcılarla (çocuk ve yaşlı dahil) denenmedi. En çok bunlar değişmeye adaydır.
2. **Gerçek cihazda süre ölçümü.** Bölüm 1'deki süreler ayar ve tahmindir. Telefonda soru → ilk ses süresi kayıtla ölçülmeli.
3. **Firmware bağlantısı.** `AnswerWait`, `FallDetector`, `HapticClock`, `LowLightAssist` ve `UserProfile` ortak kütüphanede ve host testlerinde duruyor; hiçbir cihaz hedefine bağlanmadı. BLE protokolünde dokunsal saat, profil ve düşme olayı için komut yok.
4. **Düşme eşikleri.** Gerçek bilek ivme kayıtlarıyla (günlük hareket + güvenli düşme denemeleri) ayarlanmalı.
5. **Bileklikten sesli soru.** Bugün sesli soru telefondaki düğmeyle başlıyor. Bilekliğin tuşuyla "bas-konuş" başlatmak, telefonu cepten çıkarma süresini de kaldırır.
6. **Görünürlük LED'i.** v84 gövdesinde yeri, yönü ve parlaklığı tasarlanmalı.
7. **Çocuk gövdesi.** Daha dar bir gövde ya da önkol takma düzeni; çocuk bilek yüzdelikleri birincil kaynaktan.
8. **"Işığı bul" sesi.** Emülatörde ekran ve durum doğrulandı, ses çıkışı dinlenmedi; gerçek telefonda bip gecikmesi ve ses düzeyi denenmeli.

## Kaynaklar

- Nielsen J (1993). *Usability Engineering*: tepki süresi sınırları (0,1 / 1 / 10 sn).
- Mitigating Response Delays in Free-Form Conversations with LLM-powered Intelligent Virtual Agents (2025). [arXiv 2507.22352](https://arxiv.org/abs/2507.22352) (ön baskı).
- Google, Conversation design: Earcons. [developers.google.com](https://developers.google.com/assistant/conversation-design/earcons).
- Turkstra vd. (2025). Assistive technology use in domestic activities by people who are blind. [PMC11876317](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11876317/).
- Öztürk vd. (2017). Wrist Circumference and Frame Size Percentiles in 6-17-Year-Old Turkish Children and Adolescents in Kayseri. *J Clin Res Pediatr Endocrinol* 9(4):329–336. [PMC5785639](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5785639/).
- Khojasteh vd. (2018). Improving Fall Detection Using an On-Wrist Wearable Accelerometer. *Sensors* 18(5):1350. [mdpi.com](https://www.mdpi.com/1424-8220/18/5/1350).
- Victoria Sağlık Bakanlığı, Pressure injuries and skin tears (yaşlı cildi). [health.vic.gov.au](https://www.health.vic.gov.au/patient-care/pressure-injuries-and-skin-tears).
- Verrillo RT (1980). Age related changes in the sensitivity to vibration. *Journal of Gerontology* 35(2):185–193.
