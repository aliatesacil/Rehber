# Yazılım haritası: konum ve nabız

25 Aralık 2026. **Kartta hiçbir şey çalıştırılmadı, bilekte hiçbir şey ölçülmedi.** "Denendi" yazan her şey bilgisayarda, kodun ayrı bir kopyasında, yapay sinyal ve yapay sesle denendi. Projede hiçbir dosya değişmedi. Tam yollar ve bütün aday satırları `veriler.json` içinde.

## Karar için

1. **Konum kodunun çoğu hazır ama kapalı.** Modüllü saatte (v13) alıcı kodu hiç derlenmiyor; v14 için derleme anahtarı henüz yok. "Neredeyim?" bugün hep "bilmiyorum" diyor.
2. **GPS tek başına "Neredeyim?" sorusunu cevaplamaz.** Adres servisi de açılmalı; bugün kapalı. GPS'in hemen işe yaradığı tek yer SOS mesajı.
3. **Nabız hesabı bu hâliyle açılmamalı.** Nabız olmayan yüzeyde 200 denemenin 193–200'ünde sayı veriyor. Önce kalite kuralı gerekir.
4. **Nabız sayısını bileklik söylesin; sayı sunucuya gitmesin.** Ses paketinde bugün sayı sözü yok, eklenmeli.
5. **Donuk dosyalar engel değil.**
6. Kopyada denenen değişikliğin tamamı 5 dosya, +194/−17 satır. Üç eski test kırıldı; düzeltilince 15 C++ programı ve 31 Python dosyası geçti. Modüllü kart için derleniyor (+2.080 bayt). **Eksik olan, parçalarla konuşan taraf:** (6)'da "hayır" yazan satırlar.

## (1) "Neredeyim?"

| Durum | Bugünkü cevap (`agent.py:7541`) |
|---|---|
| Konum yok (v13, v14) | "Konumunu bilmiyorum; bileklikte şu an konum bilgisi yok." |
| Konum var, adres servisi kapalı (varsayılan) | "Konum var ama sunucuda adres servisi kapalı." |
| Konum var, servis açık | "Yakınındaki adres: …" (sapma 50 m'yi aşarsa onu da söyler) |

**Var:** GPS cümlelerini okuyan kod (`NmeaTime.h:55`, `NmeaTime.h:152`), başlıktaki `loc` (`AgentLink.h:400`), sunucudaki cevap. `gnss-alici` adımının seçtiği MAX-M10S fabrikadan 9600 baud, GGA ve RMC ile geliyor [M10S-DS s.16]; bugünkü kod buna uyuyor, belgedeki örnek cümlelerle denendi.

**Eksik:**

- Alıcı ve nabız kodu v13 ve ses anahtarlarına bağlı kapalı (`RehberPoc.ino:1044`, `RehberPoc.ino:1013`, `Config.h:35`). `REHBER_POC_GPS` ve `REHBER_POC_PPG` diye iki ayrı anahtar gerekir.
- Son konum 5 saniye sonra atılıyor (`RehberPoc.ino:226`), yaşı söylenmiyor.
- Alıcının **tahmini** konumu (RMC'de "E") gerçek sayılıyor ve doğruluğuna sabit "25 m" yazılıyor (`RehberPoc.ino:68`). Reddedilmeli.
- Alıcı çoğu zaman uyuyacak, yani soru gelince uyandırılmalı. Denenen akış: "Konumunu arıyorum. Açık havada dur; bulunca söylerim." → `locate` eylemi → konum bulununca bileklik aynı soruyu kendisi yeniden sorar → adres. 60 saniyede bulamazsa "Konumunu bulamadım." der. Açık gökyüzünde ilk konum 28 s, yeni kapanmışsa 1 s [M10S-DS s.5]; bilekte bilinmiyor.

**Adres çevirme var, varsayılan kapalı** (`agent.py:2845`, `.env.example:83`). Açılınca koordinat 6 basamakla (≈10 cm, hesap) herkese açık OpenStreetMap sunucusuna gider. O sunucunun kuralı kişisel veri gönderilmemesini istiyor ve saniyede en çok 1 istek diyor [NOM-KURAL].

- **Öneri: varsayılan kapalı kalsın; açılacaksa kendi bilgisayarımızdaki Nominatim kullanılsın.** Türkiye verisi 628 MB indirme [GEOFABRIK]; ne kadar disk ve bellek isteyeceği bulunamadı.
- **Bugünkü hata:** kendi bilgisayarımızdaki `http://127.0.0.1` adresine istek hiç gitmiyor, çünkü taşıyıcı yalnız https kabul ediyor (`agent.py:2849`, `sos.py:261`). Denendi: 0 istek, "Adresi şu an bulamadım."
- Dış servis kullanılırsa koordinat 4 basamağa yuvarlansın (en çok ≈6 m kayar, hesap).
- Konum bugün **her isteğe** ekleniyor, okuma ve canlı bakış dahil (`PocNet.cpp:133`). Yalnız soruda ve SOS'ta gitsin. Kayda yazılmıyor (`agent.py:40`).

**GPS'siz yol:** SOS'ta gönderilen Wi-Fi listesi "Neredeyim?" için kullanılmıyor. Başlığa duruma göre 2–7 nokta sığar (hesap). Liste Google'a gideceği için ayrı bir karardır.

## (2) SOS'ta konum

Yol uçtan uca var: `dispatchSos` (`PocRuntime.h:2985`) → `sendSos` (`RehberPoc.ino:472`) → `doSos` (`PocCamera.cpp:580`) → `/v1/sos` (`app.py:4564`) → mesaj (`sos.py:235`). **SOS konumu beklemez; öyle kalmalı.** Nabza ve harekete bağlanmaz: ölçüm denemesinde hiç SOS başlamadı.

| Eksik | Denendi mi? |
|---|---|
| **SOS'tan sonra bulunan konum yakına ulaşmıyor.** 35. saniyede konumla gelen ikinci istek "az önce gönderildi" diye yutuluyor (`sos.py:39`) | Evet. Sunucuda 12 satırla düzeldi: konumsuz giden mesajdan sonra konumlu olan bir kez geçer, saatlik 5 sınırından düşmez. Bileklik 10 dakika içinde bulursa sessizce gönderir |
| 5 saniyeden eski konum SOS'ta da atılıyor. Oysa mesaj yaşı yazabiliyor: "21 dk önce, eski olabilir" (`sos.py:227`) | Sunucu tarafı evet, bileklik hayır |
| Eski konum varsa Wi-Fi listesi hiç gönderilmiyor (`PocCamera.cpp:580`); gelse de sunucu bakmıyor (`sos.py:479`) | Hayır |
| Alıcı, SOS geri sayımı (5 s) ve düşme sorusu (30 s) sırasında uyandırılırsa o kadar erken başlar | Hayır |

## (3) "Nabzım kaç?"

**Bugün** kural yok, soru modele gidiyor. Gerçek Gemma cevabı yetişen 7 soruda "ölçemem" dedi, sayı uydurmadı; 3 soruda süre yetmedi. Ama uydurursa durduran süzgeç yok: sahte modelin "Nabzınız dakikada 72" cevabı aynen geçti. Kural, ölçer olmayan saatte de işe yarar. "Nabzıma bak" bugün kamerayı açıyor.

| Adım | Denenen | Sonuç |
|---|---|---|
| Niyet | 42 yazılı cümle | 10'u ölçüme gitti. "Kalbim çok hızlı atıyor" gibi acil cümleler eskisi gibi SOS sorusunda kaldı. Projede kayıtlı 7.027 eski cümlede 0 değişiklik |
| Söz | Sunucudan | "Nabzını ölçüyorum. Kolunu kıpırdatma." Ölçer yoksa "Bu bileklikte nabız ölçer yok." |
| Ölçüm | `pulse` eylemi, 183 denetim | Ölçerken ses, titreşim, kamera susar. DUR ve SOS keser. Duman alarmı söylenir, düşme sorusu ölçümü bitirir |
| Süre | Yapay sinyal | Kuralla sayı ortanca 14 s'de, onda dokuzu 17 s'de. 30 s'de "Nabzını ölçemedim. Kolunu kıpırdatmadan yeniden dene." (`nabiz` adımı 60 s diyor; tek bir sabit) |
| Sonuç | 30–199 arası her sayı | "Nabzın dakikada yetmiş iki." Yorum yok, oksijen yok |

**Ses tanıma** (yapay ses, cümle başına 4 kayıt): "Nabzım kaç?" hiç doğru yazılmadı, kuralla 4'te 1 anlaşıldı. **"Nabzımı ölç" 4'te 4 anlaşıldı; kılavuz bunu öğretsin.** İnsan sesiyle denenmedi.

**Kalite kuralı:** son 5 saniyede sayı en çok 5 oynasın, vuruş aralığı ile dalganın periyodu ±%10 uyuşsun, tekrar benzerliği (özilinti) en az 0,8 olsun. Satır başına 800 yapay sinyal:

| Dalganın büyüklüğü | Bugün sayı veriyor | …5'ten çok yanlış | Kuralla sayı veriyor | …5'ten çok yanlış |
|---|---|---|---|---|
| Nabız yok | %99,8 | hepsi sahte | %0,1 | 1 sahte sayı |
| %0,2 | %99,1 | %62,9 | %0,2 | 0 |
| %0,4 | %100 | %23,2 | %40,0 | 0 |
| %1,2 | %100 | %0,2 | %100 | 0 |

Bedeli: zayıf sinyalde "ölçemedim" çoğalır. Sınırlar yapay sinyalden seçildi; bilekte ölçülünce yeniden bakılmalı. Benzerlik değeri `PpgVitals.h:40`'ta hesaplanıyor ama dışarı verilmiyor.

**Ses paketi:** 19 sayı ≈54 KiB, 5 nabız cümlesi ≈36 KiB, konum cümlesi ≈11 KiB (yapay sesle ölçüldü). Nabız sözleriyle paket 1.184 KiB olur; betik 1.152 KiB'ta durur (`poc_prompt_clips.py:300`). 8 MB'lık çizelgeye sığmaz. v14'ün belleği 16 MB (`pinmap.json:3`); kendi bölüm çizelgesi yazılmalı.

**Sunucuya gitmesi gerekli değil.** Nabız sağlık verisidir; sayı bileklikte kalırsa hafızaya, kayda ve modele hiç ulaşmaz. İki açık iş: "tekrar et" bugün sunucunun son sesini çalar (`PocRuntime.h:1852`), yani sayıyı değil "Nabzını ölçüyorum"u söyler. Sessiz kipte sayının titreşimle verilmesi de yazılmadı.

**Parmak ucu kamerada** (`nabiz` adımının önerisi): aynı eylem, söz ve kural kullanılır. Hesap kısmı saniyede 15–25 kareyle çalıştı: 800 yapay denemede en çok 3,6 vuru hata. Eksik olan, sabit pozlamalı kesintisiz parlaklık akışı; bugün kare başına tek bir 0–255 değeri var (`PocCamera.cpp:316`).

## (4) "Takılı mı" algısı

- Var: 4 Hz'lik kısa ölçüm ve karar (`RehberPoc.ino:584`, `PocRuntime.h:3179`). v13'te kapalı (`RehberPoc.ino:1013`).
- Aynı yonga ikisini birden yapamaz: kısa ölçüm durur, nabız ölçülür, sonra yeniden başlar.
- **`REHBER_POC_WEAR_GATE` v14'te 0 olmalı** (bugün 1, `Config.h:199`). Eşikler ölçülmedi; yanlışsa bilekteki düşme algısını susturur. Kodun kendi notu da bunu söylüyor.
- `nabiz` adımının devresinde bilek kartı hatta yalnız yükselteç açıkken bağlı. Açılışta yükselteç kapalı (`PocAudio.cpp:297`), ölçer ise o sırada aranıyor (`RehberPoc.ino:1013`): yükselteç açılmazsa "nabız ölçer yok" çıkar. Sürekli "takılı mı" da olmaz; yalnız ölçümden önce 1–2 s temasa bakılır.

## (5) Donuk dosyalar

| Donuk | Etkisi | Çözüm |
|---|---|---|
| `app.py` | Yok. Başlığı `agent.py`, SOS'u `sos.py` çözüyor (`app.py:4384`) | Yeni anahtarlar oraya |
| `AGENT_SYSTEM_PROMPT` (`agent.py:2943`) | Model yeni ölçeri öğrenemez; takılı olsa da "ölçemem" der | Kural modelden önce gelir; `pulse` ve `locate` modele verilmez |
| `COMMAND_PROMPT` (`agent.py`'de değil, `stt.py:74`) | İçinde "nabız" yok | "Nabzımı ölç" öğretilir |
| `tr_speech.py` | Yok; sayıları zaten okuyor | – |

## (6) En küçük değişiklik listesi

| Dosya | Değişiklik | Test | Denendi mi? |
|---|---|---|---|
| `agent.py` (+27/−5) | Nabız kuralı `agent.py:2577`'den hemen önce; `_fast_pulse`, `_fast_location`; `hr`, `lage`, `gps=2` | `agent_test` | evet |
| `agent.py` `agent.py:2849`, `agent.py:2858` | Kendi makinemize http; dış servise 4 basamak | `agent_test` | hayır |
| `dialogue.py` (+1) | "Nabzımı ölç" önerisi (`dialogue.py:340`) | `dialogue_test` | evet |
| `sos.py` (+12/−5) | Sonradan bulunan konum (`sos.py:324`, `sos.py:339`) | `sos_test` | evet |
| `AgentLink.h` (+20/−4) | `pulse`, `locate`; `gps=2` (alıcı var, konum yok), `hr=1`, `lage` (konumun yaşı) | `agent_link_test`, `agent_device_interop_test` | evet |
| `PocRuntime.h` (+134/−3) | Ölçme ve arama durumları, SOS'a konum ekleme, 25 söz | yeni: 183 + 25 denetim | evet |
| `PpgVitals.h` + yeni `PulseGate.h` | Benzerlik değeri, kalite kuralı, eski vuruşu silme | yeni test | kural evet, dosya hayır |
| `Config.h`, `RehberPoc.ino` | İki anahtar; bayt kaynağı; son konum ve yaşı; 100 Hz'e geçiş; uyandır/uyut | gerçek kart | hayır |
| `NmeaTime.h` `NmeaTime.h:55` | Tahmini konumu ("E") reddet | `nmea_gga_test` | hayır |
| Yeni `UbxFrame.h` | Alıcıyı uyutma, uyandırma, ayar | yeni test | hayır |
| `PocCamera.cpp` `PocCamera.cpp:580` | Konum eskiyse Wi-Fi listesi de gitsin | gerçek kart | hayır |
| `PocBus.cpp` | Kilitlenen hattı kurtarma; bugün yok, yalnız 20 ms bekleme sınırı var (`PocBus.cpp:10`) | gerçek kart | hayır |
| `RehberPoc.ino` `RehberPoc.ino:1080`, `FirmwareUpdate.h` | Açılış denetiminin 8 biti dolu; 16 bite çıkar | `firmware_update_test` | başlık evet (73 denetim) |
| v14 bölüm çizelgesi, 25 ses dosyası | Ayrı çizelge; 8 MB'lık değişmez | `prompt_clips_test`, `firmware_update_test` | boy ölçüldü |
| Belgeler | `TELEFONSUZ_AJAN.md` §4.1, §4.3, §4.5, §5; KVKK'ya bölüm 14; kullanım kılavuzu | – | hayır |

Eski sunucu yeni anahtarları görmezden geliyor (denendi). Yaş `loc`'un içine dördüncü sayı olarak **yazılmamalı**: eski sunucu o zaman konumu tümden atıyor. Yeni anahtarlarla başlık en çok 305–315 harf; sınır 320.

Android'de değişiklik gerekmiyor.

## (7) Kırılan testler

Denenerek bulundu, üçü de tek satır:

- `poc_runtime_test.cpp:1461` ve `poc_power_test.cpp:410`: "her söz 3 bayttan uzun" diyor; "On." tam 3 bayt.
- `agent_device_interop_test.py:30`: cihazın eylem adları listesinde `pulse` ve `locate` yok.

Kırılmayan ama dikkat isteyenler: `agent_test.py:314` (dört sayılı `loc` atılır), `agent_test.py:628` (konum cümleleri sabit).

## Öbür adımların yazılıma getirdiği şartlar

- **Alıcı her açılışta uyutulmalı;** unutulursa pil yalnız bundan ≈34 saatte biter (`gnss-alici`).
- **Konum ararken mikrofonu susturmak** isteniyor. O sürede (en çok 60 s) duman alarmı ve "Rehber" sözü duyulmaz. Denemede mikrofonu susturmadım; önce etkisi ölçülmeli.
- **GPIO44'ü boşaltmak** için şarj bilgisi istasyon bacağına katılırsa üç yer sayısal okumadan ölçüme geçmeli: `RehberPoc.ino:532`, `RehberPoc.ino:804`, `RehberPoc.ino:959`.
- **Nabız için hat 100 kHz'e, ışık ≈34 mA'e** çıkarılırsa/indirilirse iki şey değişir: hareket algılayıcısı da yavaş okunur; "deriye değiyor" sınırı (`PpgVitals.h:20`) bugünkü 7,2 mA'e göre yazılı, yeniden seçilmeli.
- Alıcının baytları uyku kipinde kaybolur; arama sürerken saat uyumamalı (denemede öyle).

## Bilinmeyenler

Bilekte gerçek nabız sinyali ve hareket · insan sesiyle tanıma · kasada ilk konumun süresi · yeni parçalar bozulunca I2C hattının ne yapacağı · Türkiye için kendi Nominatim'inin disk ve belleği (adres servisi ve Google hiç canlı denenmedi) · akım · son sesle gerçek dosya boyları.

## Onay isteyen, yapılmayan işler

- Kendi adres sunucusu için 628 MB indirme ve kurulum; adres servisini açmak.
- KVKK metnine konum ve nabız bölümü eklemek. Bugünkü metin "Konum ve GPS kaydı"nı deneylerde **toplanmaz** sayıyor (`VERI_YONETIMI_VE_KVKK.md:36`).
- Yarışmaya v13 gidiyor: jüri cevapları nabzı "kapsam dışı" (`JURI_SORU_CEVAP.md:395`) ve "sağlık ölçüyor"u söylenmeyecek söz (`JURI_SORU_CEVAP.md:48`) sayıyor. v14'e eklenmesi bu metinleri değiştirmez, ama orada anlatılmamalı.

Kaynak kodları: M10S-DS = MAX-M10S veri sayfası UBX-20035208 R08; NOM-KURAL = operations.osmfoundation.org/policies/nominatim; GEOFABRIK = download.geofabrik.de/europe/turkey.html (üçü de 25 Aralık 2026'da okundu). Denemelerin betikleri ve çıktıları bu klasörde; değişikliğin tamamı `taslak2.diff`.

