# Telefonla ilk kurulum, sonra telefonsuz kullanım (PoC)

Telefon yalnız ilk kurulumda gerekir: bilekliğin Wi-Fi'si, sunucusu, profili ve acil kişileri telefondan bir kez gönderilir. Sonrasında bileklik iki tuşla ve bas-konuş yapay zekâ ajanıyla kullanılır. Telefon kapalı, uzakta ya da hiç yok olabilir.

Sözleşme ve teknik ayrıntı: [docs/architecture/TELEFONSUZ_AJAN.md](../architecture/TELEFONSUZ_AJAN.md).

## 1. Sunucu (bir kez)

OCR/yapay zekâ servisi bileklikle aynı Wi-Fi'den ya da internetten HTTPS ile erişilebilir olmalı. Kurulum [services/ocr/README.md](../../services/ocr/README.md) ve `services/ocr/compose.yaml` ile yapılır. Telefonsuz kullanım için `.env`'de şunlar ayarlanır:

| Değişken | Ne için |
|---|---|
| `REHBER_TOKEN` | Bilekliğin belirteci (en az 32 karakter); telefon kurulumda bileğe yazar |
| `REHBER_STT_ENGINE=whisper`, `REHBER_WHISPER_MODEL=small` | Bas-konuş sesini sunucuda yazıya çevirmek (ses saklanmaz) |
| `REHBER_AGENT_LLM=1`, `REHBER_OLLAMA_URL`, `REHBER_OLLAMA_MODEL` | Kalıp dışındaki serbest sorular, sahne anlatımı ve cam taraması için yerel Gemma (Ollama; varsayılan `gemma4:e4b-it-q4_K_M`). Kare ve konuşma sunucudan çıkmaz, "bulut izni" gerekmez. Claude kullanılmaz. |
| `REHBER_SCENE_ENABLED=1` | "Önümde ne var?" gibi sahne soruları (yerel Gemma ile) |
| `REHBER_SOS_NOTIFIERS=webhook,telegram` ve ilgili adres/anahtarlar | Telefonsuz acil yardım: mesaj bir SMS geçidine (webhook) ve/veya Telegram'a gider. **Ayarlanmazsa imdat çağrısı kimseye gitmez.** `run_server.py` bunu açılışta yazar; Docker'da yazmaz |

## 2. Bileklik ve telefon (ilk kurulum)

1. Bileklik yazılımını yükle: [firmware/poc/README.md](../../firmware/poc/README.md). Bas-konuş için mikrofonlu devre farkı ve `REHBER_POC_VOICE=1` gerekir (sözleşme §2).
2. Bilekliğin kendi cümlelerini ses dosyası yap (134 cümle; v14 anakartında 158). Bunlar "Bağlantı yok", "Acil yardım gönderildi" gibi uyarılar ve mikrofonsuz kartta ajan menüsünün seçenek adlarıdır. Dosya yoksa yalnız ton duyulur, yani **mikrofonsuz kartta menü bu dosyalar olmadan kullanılamaz.**
   ```sh
   python3 scripts/firmware/poc_prompt_clips.py --out release/poc-prompts --image
   ```
   Betik `espeak-ng` (ya da `--piper MODEL`) ve `ffmpeg`/`lame` ister. Sesleri tek bir paket dosyasına koyar (`/prompts.rpk`, biçim [`firmware/poc/PromptPack.h`](../../firmware/poc/PromptPack.h)). Sonunda yazdırdığı `esptool.py … write_flash 0x2B0000 …` komutuyla görüntü yüklenir. 10 Aralık 2026'dan beri PoC kendi bölüm tablosunu kullanır (`firmware/esp32/RehberPoc/partitions.csv`): ses bölümü 896 KiB'tan 1.280 KiB'a büyüdü ve `0x2B0000`'da başlar. Bu yüzden yazılım ve ses görüntüsü birlikte yeniden yüklenmeli; kayıtlı ayarlar silinmez. Paketi 9 Aralık 2026 ve sonrasının firmware'i okur; eski görüntüdeki `/p/NN.mp3` dosyalarını da okumaya devam eder. `--check` her sesi Whisper'a geri dinletir (`.tools/agent-e2e/bin/python` ile). Yüklenen paketin kartta doğru okunduğunu [`RehberSesPaketiTest`](../../firmware/esp32/RehberSesPaketiTest/README.md) denetler (9 Aralık 2026: 93/93; 10 Aralık 2026, yeni bölümde: 109/109).

   9 Aralık 2026'da bu makinede Piper `tr_TR-dfki-medium` sesiyle üretildi: `release/poc-prompts/` (git dışı). İçerik:
   - 93 ses, 654 KiB, 24 kbit/s 16 kHz mono MP3, tek pakette. LittleFS'te ≈688 KiB tutuyor; bölüm 896 KiB. Ayrı dosyalar ≈924 KiB tutardı ve sığmazdı. Nedeni: LittleFS her dosyaya bütün 4 KiB'lik bloklar veriyor; 93 dosyanın yarı dolu son blokları ≈190 KiB ediyor. Ses kalitesini 16 kbit/s'ye düşürmek yerine paket seçildi ("s" ve "ş" sesleri korunuyor).
   - Görüntü açıldı. Paketteki 93 ses hem Python okuyucusunda hem firmware'in C++ ayrıştırıcısında dosyalarla bayt bayt aynı çıktı.
   - Her cümle Whisper'a geri dinletildi (`whisper-check.json`): 92/93 anlaşıldı. Kaçan tek cümle "Rehber hazır": cihazın adı "Fehbar hazır" duyuldu.
3. Bilekliği aç. Hiç kurulmamış bileklikte kurulum kendiliğinden açıktır ("Kurulum açık. Ayarları telefondan gönder."). Daha önce kurulmuşsa **STOP'a basılı tutarak aç** ya da bilekliğe "kurulum kipini aç" de; kurulum 5 dakika açık kalır. "Kurulum kapalı. Ayarlar kaydedilmedi." derse Bluetooth açılamamıştır: bilekliği kapatıp aç. Yine olursa telefonla kurulamaz; ayarlar bilgisayardan kabloyla yüklenir.
4. Telefonda REHBER uygulamasını aç. **Bilekliği bul ve bağlan** ile eşleştir.
5. Uygulamada **Bileklik kurulumu** ekranını aç ve şunları doldur:
   - Wi-Fi ağları (en çok 3). **Telefonun bağlı olduğu ağı kullan** düğmesi ağ adını yazar ve imleci şifre alanına götürür. Telefon o ağa 5 ya da 6 GHz'den bağlıysa uyarır: bileklik yalnız 2,4 GHz'e bağlanır.
   - Sunucu adresi, belirteç ve kök sertifika. En kolayı: sunucuda `docker compose run --rm ocr python setup_qr.py` çalıştır, telefonda **Sunucu karekodunu tara**'ya bas ve uçbirimdeki karekodun fotoğrafını çek. Adres ve belirteç kendiliğinden dolar; sunucu Caddy ile Let's Encrypt sertifikası kullanıyorsa kök sertifika da eklenir. Elle doldururken kök sertifika için **Let's Encrypt kökünü kullan** düğmesi yeter.
   - Profil, düşme algılama, bulut izni, bilek tarafı, konuşma hızı ve adın
   - Acil kişiler (en çok 3)

   **Gönder**'e bas. Bileklik "Ayarlar kaydedildi. Bağlantıyı kontrol ediyorum." der.
6. **Bekle (en çok bir dakika).** Bileklik telefonun gönderdiklerini hemen dener: önce Wi-Fi'yi, sonra sunucuyu. Sonucu kendisi söyler; telefon ekranında da ne yapılacağıyla birlikte görünür:
   - "Kurulum tamam." ve ardından tuşların kısa anlatımı: ağ ve sunucu çalışıyor. **Bu deneme acil yardımı kapsamaz.** Kişilerinize haber verip bir deneme çağrısı yapın.
   - "Kablosuz ağ bulunamadı.": ağ adı yanlış ya da ağ yalnız 5 GHz. Bileklik 2,4 GHz ağlara bağlanır.
   - "Şifre yanlış, kablosuz ağa girilemedi.": Wi-Fi şifresini yeniden yaz.
   - "Sunucu adresi bulunamadı." / "Sunucuya ulaşamadım.": sunucu adresini, sunucunun açık olduğunu ve portu kontrol et.
   - "Sunucu sertifikası doğrulanamadı.": kök sertifika yanlış.
   - "Sunucu cihaz belirtecini kabul etmedi.": belirteci sunucudakiyle aynı yaz.

   Düzeltip 3–5. adımları tekrarla. Ayrıntı: [TELEFONSUZ_AJAN.md §3.4](../architecture/TELEFONSUZ_AJAN.md).
7. Artık telefon gerekmez. Ayarları değiştirmek istersen 3–5. adımları tekrarla.

## 3. Günlük kullanım (telefonsuz)

| Hareket | Ne olur |
|---|---|
| READ kısa | Önündeki yazıyı okur |
| READ iki kez | Son cevabı tekrarlar |
| **READ basılı tut, konuş, bırak** | Bileklik ajanına sorar ya da komut verir (mikrofonlu bileklik). Bırakınca cevap sesli gelir. |
| READ uzun (mikrofonsuz bileklik) | **Ajan menüsü.** Kısa READ sıradaki, çift READ önceki seçenek; uzun READ seçer; STOP kapatır. Seçenekler: durum, son kullanma tarihi, ilaç dozu, para ve fiyat, renk, önümde ne var, yerde kırık cam var mı, karekod, ışığı bul, son okumanın özeti, yavaş tekrar, bugünün tarihi, sessiz kip, kurulum kipi ve en sonda **tuşlar nasıl kullanılır**. Menü açılınca çift READ ile doğrudan son seçeneğe, tuş kılavuzuna gidilir. Seçilen soru aynı yapay zekâ ajanına gider. |
| STOP kısa | Her şeyi durdurur: konuşmayı, okumayı, geri sayımı |
| Alarm çalarken | STOP kapatır; READ 5 dakika erteler; READ basılı tutulunca susar ve dinler |
| STOP uzun | Ses düzeyi |
| READ + STOP 3 sn | Acil yardım: yakınlarına konumlu mesaj (sunucu üzerinden), telefon bağlıysa telefondan SMS de. "Telefona gönderildi" telefonun haberi aldığını söyler, SMS'in gittiğini değil. Ardından "Acil yardım isteği gönderilemedi." derse telefon da kimseye ulaşamamıştır: başka bir yoldan yardım iste (112) |
| Düşme | 30 sn soru; STOP iptal eder, yoksa acil yardım gider |

Ajana söylenebilecekler (örnekler):

| Söyle | Bileklik |
|---|---|
| "Oku", "Ne yazıyor?" | Okuma |
| "Son kullanma tarihi ne?", "Dozu ne?", "Gluten var mı?", "Fiyatı ne?", "Bu ne kadar?" | Kamerayla bakar, soruyu cevaplar |
| "Bu kaç lira?" | Banknotu söyler |
| "Bu ne renk?" | Renk |
| "Karekodu oku" | Karekod içeriği (sunucuda karekod okuyucu kuruluysa) |
| "Önümde ne var?" | Sahne betimleme (sunucudaki yerel modelle; model kapalıysa yazıyı okur) |
| "Işık açık mı?", "Işığı bul" | Işık düzeyi / ton ile ışık arama |
| "Özetle", "Yavaş tekrar et", "Tekrar et" | Son okuma üzerinde |
| "Saat kaç?", "Bugün günlerden ne?", "Pil ne durumda?" | Sesli cevap |
| "Sessiz saat" | Saati titreşimle verir |
| "Sessiz moda geç", "Sesi aç", "Daha yavaş konuş" | Ayar değişir ve kalıcı olur |
| "Yaşlı profiline geç", "Engel uyarısını kapat", "Düşme algılamayı aç" | Ayar |
| "Neredeyim?" | Konum biliniyorsa yaklaşık adres (sunucuda adres servisi açıksa) |
| "İmdat", "Acil yardım", "Yardım edin", "Düştüm" | 5 sn geri sayım (STOP iptal eder), sonra acil yardım |
| "Yardım!", "Yardım et", "Yardım lazım" | "Acil yardım mı istiyorsun?" diye sorar. "Evet" ya da yeniden "Yardım!" geri sayımı başlatır; "Hayır" kullanım listesini verir |
| "Alarm dinle", "Çevre sesini dinlemeyi kapat" | Duman alarmı, siren, korna, kapı zili ve cam kırılması uyarısı (titreşim + ses) açılır/kapanır |
| "Cam ara", "Kırık parça var mı?", "Cam kırıldı" | Kol taramasıyla kırık parça arar (sunucuda yerel model açık olmalı; §3.1) |
| "Öksürüğü de bildir", "Kedi sesini bildirme", "Bütün sesleri dinle", "Yalnız alarmları dinle", "Hangi sesleri dinliyorsun?" | Hangi seslerin bildirileceği (§3.3) |
| "Ne duydun?", "Kapı mı çaldı?" | Son 10 dakikada tanınan son ses |
| "Ne yapabilirsin?", "Komutlar", "Yardım menüsü" | Kısa liste, sonra "Hangisini anlatayım?"; "tuşlar", "okuma", "alarm", "sipariş" gibi bir konu adıyla cevap verilir |
| "Tuşlar nasıl kullanılır?", "Hangi tuş ne yapar?" | Tuşları dört cümleyle anlatır |
| "Tuşları deneyelim", "Tuş alıştırması" | Bastığın tuşun ne yaptığını söyler ama yapmaz. İki kez DUR bitirir. **Acil yardım gerçekten başlar:** iki tuşu birlikte tutarsan 5 saniye içinde DUR'a bas |
| "On dakika sonra hatırlat", "Saat dokuzda ilacımı hatırlat", "Beş dakikalık zamanlayıcı kur" | Hatırlatıcı (§3.4); vakti gelince titrer, "Hatırlatma zamanı." der, sonra senin sözlerini söyler |
| "Hatırlatıcılarım neler?", "Ertele", "Hatırlatıcıları sil" | Liste, 5 dk erteleme, hepsini silme |
| "Yarın sabah yediye alarm kur", "Hafta içi her gün yedi buçuğa alarm kur", "Alarmlarım neler?", "Alarmı sil" | Çalar saat (§3.5) |
| "Menüyü oku", sonra "Tatlılar neler?", "En ucuz çorba hangisi?" | Lokanta menüsünü okur, on dakika boyunca o menü hakkında soru cevaplar |
| "Yola çıkıyorum", "Canlı bak" | Kamera açık kalır; önünde değişeni ve kırmızı ışığı söyler (§3.6) |
| "Tuvalet kağıdı sipariş et" | Tanıtılan mağazada siparişi hazırlar, sesli "evet"inle verir (§3.7) |
| "Bunu hatırla: …", "Neler hatırlıyorsun?" | Senin istediğin bilgiyi saklar ve söyler |
| "Evet", "Hayır", "Biraz daha", "Tekrar bak", "Ya bu?", "Geri al" | Bir önceki cevaba göre (§3.4) |
| "Sesi aç ve oku" | İki komut birlikte: önce ayar, sonra okuma |
| "Kurulum kipini aç" | Telefonla ayar değişikliği için 5 dk kurulum penceresi |
| "Sürümün ne?" | Saatin modelini ve yazılım sürümünü söyler; sunucuda yenisi varsa onu da (§3.8) |
| "Her şeyi unut", "Hafızanı tamamen sil", "Talimatları sil", "Bütün alarmları sil" | Verilerini siler. Hangisi neyi siler: §3.9 |

**Tuşları unutursan:** bileklik onları kendi sesiyle, bağlantısız anlatır. Kurulum bitince kendiliğinden çalar; sonra menüden "Tuşlar nasıl kullanılır"ı seç ya da ajana "tuşlar nasıl kullanılır" de.

Wi-Fi yoksa ajan cevap veremez. Bileklik bunu söyler; nedenini biliyorsa onu da söyler ("Şifre yanlış, kablosuz ağa girilemedi."). Kendi bildiklerini (pil, bağlantı, engel, saat) yine verir. Okuma ve acil yardım bağlantı gelince yeniden denenir. Acil yardım en çok 4 kez, 20 sn arayla gönderilmeye çalışılır. Wi-Fi yoksa 2 dakika boyunca bağlantı beklenir.

### 3.1 Cam kırılınca ve kırık parça arama

Tasarım: [CAM_PARCASI_VE_SESSIZ_YON.md](../architecture/CAM_PARCASI_VE_SESSIZ_YON.md). **Henüz donanımda ve kullanıcıyla denenmedi.**

1. **Uyarı.** "Alarm dinle" açıksa (yalnız mikrofonlu PoC), cam ya da tabak kırılma sesi duyulunca bileklik beş hızlı kısa vuruşla titrer: `. . . . .`. Bu titreşim başka hiçbir uyarıya benzemez, konuşma olmadan da tanınır. Sessiz kipte değilsen "Dikkat! Cam kırılma sesi duydum…" ve "Parçaları aramak için okuma tuşuna bas." de söylenir.
   - Algılayıcı her kırılmayı yakalamaz: hazır kayıtlarda kırılmaların yalnız dörtte birini buldu. Uyarı gelmedi diye yerin temiz olduğunu varsayma.
2. **Taramayı başlat.** Üç yol var:
   - Uyarıdan sonraki 60 sn içinde okuma tuşuna kısa bas.
   - Ajana "cam ara" de.
   - Mikrofonsuz kartta menüden "Yerde kırık cam var mı"yı seç.
3. **Tara.** Kolunu öne ve yere doğru, el feneri gibi tut ve bir an bekle. Fotoğraf çekilince tek, kısa bir tık hissedersin. Sonra kolunu yana çevirip yine bekle. En çok üç fotoğraf çekilir; kol 4 sn durursa elindekiler gönderilir. İlk fotoğrafın yönü "saat 12" sayılır.
4. **Sonuç.**
   - **Parça bulunduysa:** Sessiz kipte değilsen yön ve uzaklık söylenir ("Saat iki yönünde, yaklaşık bir adım ötede…"). Ardından en yakın parçanın yönü titreşimle verilir (§3.2). Sonra 20 sn boyunca kolunu çevirerek parçaları arayabilirsin:
     - Her saat diliminde hafif bir tık (kadran gibi).
     - Parçaya doğru gelince güçlü tık; tuttukça tık tekrarlanır.
     - Parça bir adımdan yakınsa çift tık.
     - Süre bitince yumuşak bir vuruş; STOP hemen bitirir.
   - **Parça görülmediyse:** `. . — —` titreşir (iki kısa, iki uzun, yavaş). "Göremedim" demek "temiz" demek değildir: saydam küçük parçalar kaçabilir.
   - **Hata, karanlık ya da model kapalıysa:** "okunamadı" titreşimi (`— —`) çalar ve nedeni söylenir.

### 3.2 Sessiz yön (toplu taşıma, ders, toplantı)

Bileklik bir yön söylediğinde (cam parçası ya da "Önümde ne var?" cevabındaki "saat üç yönünde") yönü titreşimle de verir. Sessiz kipte konuşma olmaz; titreşim tek bilgi kanalıdır.

- **Başlangıç işareti:** `. — — .`. "Bu bir yön" demektir. Saatte kısa vuruş hiçbir zaman uzundan önce gelmez; bu yüzden kısa vuruşun hemen ardından uzun geldiyse bu saat değil, yöndür.
- **Kısa bir ara.**
- **Saat:** dokunsal saattekiyle aynıdır. Uzun vuruş 5, kısa vuruş 1 sayılır:

  | Yön | Titreşim | Yön | Titreşim |
  |---|---|---|---|
  | 12 (önün) | `— — . .` | 6 (arkan) | `— .` |
  | 1 | `.` | 7 | `— . .` |
  | 2 | `. .` | 8 | `— . . .` |
  | 3 (sağın) | `. . .` | 9 (solun) | `— . . . .` |
  | 4 | `. . . .` | 10 | `— —` |
  | 5 | `—` | 11 | `— — .` |

Standart tempoda en uzun kod (saat 9) 3,9 sn sürer. Titreşim, LRA'lı (doğrusal motorlu) yapıda ERM'den çok daha keskin hissedilir. Ayrıntı: [firmware/haptics/README.md](../../firmware/haptics/README.md), [poc-lra-taptic](../../hardware/v10/research/poc-lra-taptic/README.md).

### 3.3 Ses tanıma

Tasarım: [SES_TANIMA.md](../architecture/SES_TANIMA.md). Apple'ın Ses Tanıma özelliğine benzer. **Henüz donanımda, bilek mikrofonunda ve kullanıcıyla denenmedi.**

- **Nerede çalışır:** Yalnız mikrofonlu bileklikte ve "alarm dinle" açıkken. Ses kaydedilmez, gönderilmez; tanıma bileklikte yapılır.
- **Hangi sesler:**
  - Güvenlik: duman alarmı, siren, araç kornası, cam kırılması.
  - Bilgi: kapı zili, kapı tıklatma, öksürük, bebek ağlaması, köpek havlaması, kedi miyavlaması, akan su, cihaz uyarı sesi (bip, çalar saat), çaydanlık düdüğü.
  - Başta açık olanlar: güvenlik sesleri, kapı zili ve kapı tıklatma. Diğerlerini ajana söyleyerek açarsın: "öksürüğü de bildir", "bebek ağlarsa söyle".
- **Nasıl bildirilir:**
  - Güvenlik sesleri bugünkü alarm titreşimiyle bildirilir.
  - Bilgi sesinde sessiz kip kapalıysa "ses duydum" titreşimi gelir ve sesin adı söylenir ("Kapı tıklatılıyor.").
  - Sessiz kipte konuşma olmaz, sesin numarası titreşir: önce "ses" işareti `. . . —` (üç kısa, bir uzun), kısa bir ara, sonra numara. Numara dokunsal saatteki gibi okunur: uzun 5, kısa 1.

    | No | Ses | Titreşim | No | Ses | Titreşim |
    |---|---|---|---|---|---|
    | 1 | Kapı zili | `.` | 5 | Cihaz uyarısı / bip | `—` |
    | 2 | Kapı tıklatma | `. .` | 6 | Çaydanlık | `— .` |
    | 3 | Bebek ağlaması | `. . .` | 7 | Akan su | `— . .` |
    | 4 | Öksürük | `. . . .` | 10 | Köpek | `— —` |
    |   |   |   | 11 | Kedi | `— — .` |

    Uzun vuruş yoksa kapı ya da insan sesi, bir uzun varsa ev sesi, iki uzun varsa hayvan sesidir.
  - Okuma ya da konuşma sürerken bilgi sesi bekler; 10 sn içinde sıra gelmezse söylenmez. Yine de "ne duydun?" sorusuyla öğrenilebilir.
- **Sınırlar:** Model az örnekle (ESC-50) eğitildi ve bilekte denenmedi. Hazır kayıtlarda sınıfına göre seslerin yarısı ile dörtte üçü arasını yakaladı (kedi en zayıf: 22/40). Bazı sesleri kaçırabilir ya da karıştırabilir. Ses bildirilmedi diye o sesin olmadığını varsayma.

### 3.4 Konuşma ve hatırlatıcılar (9 Aralık 2026)

Ajan bir önceki cevabını iki dakika hatırlar; her soruyu baştan sormak gerekmez:
- **"Biraz daha":** son ses ya da hız değişikliğini bir kez daha yapar. **"Geri al":** sessiz kipi, sesi, hızı ya da profili eski haline getirir. Engel uyarısı, düşme algılama ve bulut izni geri alınmaz; onlar açıkça söylenir.
- **"Ya bu?", "Peki bunun?":** sıradaki ürüne aynı soruyu sorar (rengi, son kullanma tarihi …). **"Tekrar bak":** yeni bir fotoğraf çeker.
- **Yanlış duyarsa** en yakın komutu sorar: "'Saat kaç' mı demek istedin? Evet ya da hayır de." Tuşa basıp "evet" demek yeter.
- **Tek başına "yardım"** kullanım listesi mi, acil durum mu, bilinemez; düşen birine özellik listesi okunmamalı. Bu yüzden önce "Acil yardım mı istiyorsun?" diye sorar. "Evet" ya da yeniden "Yardım!" geri sayımı başlatır, "hayır" listeyi verir. Listeyi doğrudan açmak için "ne yapabilirsin" ya da "komutlar" de.
- **Emin olamazsa** sonuçlu bir komutu önce sorar. Gürültüde ses tanıma bazen başka bir sözü "İmdat" sanıyor. Bu yüzden emin olmadığı "İmdat" için geri sayım yerine "Acil yardım mı istiyorsun?" diye sorar. Gerçek acil durumda "evet" ya da tuş akoru (READ + STOP 3 sn) yeter; akor hiç sormaz.

**Hatırlatıcılar** bileklikte kurulur, Wi-Fi olmadan da çalar. En çok 4 hatırlatıcı, en çok 24 saat sonrası için kurulabilir. Bileklik kapanırsa hatırlatıcılar silinir; kurulum kipine geçerken ve dönerken silinmez. Okuma ya da konuşma sürerken hatırlatma onun bitmesini bekler. Sessiz kipte yalnız titrer; sözleri dinlemek için READ'e iki kez basılır.

### 3.5 Alarm

"Yarın sabah yediye alarm kur" de. Saatin sabah mı akşam mı olduğu belirsizse bileklik sorar. En çok 6 alarm kurulur; tek seferlik ya da haftanın günlerine göre tekrarlı olur.

- Alarm bileklikte durur; Wi-Fi kesilse de, bileklik yeniden başlasa da çalar. Bilekliğin saati bilmesi için açıldıktan sonra bir kez Wi-Fi'ye bağlanmış olması gerekir. Açılıştan iki dakika sonra **"Saat henüz bilinmiyor."** derse alarmların çalmaz: Wi-Fi'yi kontrol et ya da başka bir alarm kur.
- Bir dakika çalar, dokunmazsan 5 dakika arayla iki kez daha dener. Sonra "Kaçan alarm var." der.
- Kapatmak için STOP, 5 dakika ertelemek için READ. READ'i basılı tutup "on dakika ertele" de diyebilirsin.
- Alarmı neden kurduğunu söylersen ("ilaç için yarın yediye alarm kur") kapatınca hatırlatır.
- Sessiz kipte yalnız titreşir.

**Henüz kartta denenmedi.** Önemli bir iş için ikinci bir alarm da kur. Masadaki köprüde alarm bilgisayardan çalar (`python3 scripts/hardware/rehber_masa.py …`); bilgisayar uykudaysa çalmaz.

### 3.6 Yolda

"Yola çıkıyorum" ya da "canlı bak" de. Kamera açık kalır; bileklik önünde değişeni ve kırmızı ışığı söyler. STOP kapatır.

- **Yeşil ışığı hiçbir zaman söylemez.** Sessizlik "geç" demek değildir; ışığı göremediğinde de susar.
- Kolun aşağıdayken kamera yolu görmez. Işığa bakmak için elinin sırtını karşıya çevir.
- Bastonun yerini tutmaz. Gerçek sokakta denenmedi.
- Kamera ve bağlantı sürekli çalıştığı için pil hızlı biter.
- Modüllü saat ısınınca canlı bakışı durdurur ve bunu söyler (§3.8). Durduktan sonra kırmızı ışığı da söylemez.

**Tek kolla kullanım** (öbür elde baston varken bileği iki kez çevirerek dinletme ve okutma) yazıldı ama kapalıdır: eşikleri gerçek kolda denenmedi. Açmak için yazılım `REHBER_POC_ARM_CONTROL=1` ile derlenir.

### 3.7 Sesle sipariş

Bu özellik kapalı gelir. Bir kez, sunucunun çalıştığı bilgisayarda kurulur:

```sh
python3 scripts/hardware/connect_accounts.py shop --name "Mağaza adı" --url https://www.magaza.example
python3 scripts/hardware/connect_accounts.py shop-login
```

İlk komut teslimat adresini de sorar. İkincisi mağazayı ayrı bir Firefox penceresinde açar; üyelik girişini ve ödeme kartını mağazaya sen kaydedersin. Sonra sunucunun `REHBER_CONNECTORS` ayarına `shop` ekle; masadaki köprüde `--connectors shop` yaz.

1. "İki paket tuvalet kağıdı sipariş et" de. En çok üç seçenek okunur; "birincisi" gibi cevap ver.
2. Bileklik sepeti ve teslimatı doldurur, sonra ürünü, toplamı, kargoyu, ödeme biçimini ve adresi söyler. Uzun sürerse "hazır mı" diye sor.
3. Vermek için READ'i basılı tutup "evet" de. "Hayır" dersen ya da bir şey söylemezsen sipariş verilmez.

Bileklik kart numarası, şifre ya da SMS kodu istemez ve girmez. Mağaza bunları ya da "robot değilim" denetimini isterse durur ve nedenini söyler; sepet mağazada kalır. 1.000 TL'yi geçen siparişi, ilacı, tütünü ve alkolü vermez. **Gerçek mağazada sipariş verilerek denenmedi**; bazı büyük mağazalar otomatik tarayıcıyı reddediyor.

### 3.8 Modüllü saat: dinlenme ve güncelleme

**Dinlenme.** 30 saniye dokunmazsan ve bileğin kıpırdamazsa saat kendini dinlendirir. Bir şey yapman gerekmez: tuşa basınca uyanır. Tuştan sonraki ilk cevap, Wi-Fi yeniden bağlandığı için biraz gecikebilir. Kolunu oynatmak Wi-Fi'yi açmaz. Alarm, hatırlatıcı, düşme algılama ve acil çağrı bu sırada da çalışır.

**Kamera da dinlenir.** Saat ısınınca kamera bir süre kapanır: "Bileklik ısındı. Kamera biraz dinleniyor." Tuşlar, alarm ve acil çağrı çalışmayı sürdürür. Yeniden kullanabileceğin zaman "Bileklik soğudu. Kamera hazır." der. Saat sıcaklığını ölçemiyorsa "Kamera uzun süre çalıştı, biraz dinleniyor." der. Yolda canlı bakış da bu yüzden durabilir.

**İstasyonda.** Saati koyunca titreşir ve "Şarj başladı." der; alınca yine titreşir ve "Şarjdan çıktı. Kullanıma hazır." der. Sessiz kipte konuşmaz, yalnız titreşir.
- Saat istasyonda da uyur. Alarm, hatırlatıcı, bir tuş ya da saati almak uyandırır.
- Canlı bakış, kırık cam arama ve ışık arama istasyonda açılmaz; önce saati al. Tek bir yazıyı okutabilirsin.
- **25 °C'den sıcak odada şarj önerilmez.** Bu sınır hesapla bulundu, ölçülmedi. Saati güneşte ya da kaloriferin yanında şarj etme.
- İstasyondan çıkan saat sıcaksa koluna takmadan önce soğumasını bekle.
- "Şarj teması zayıf." derse saati yuvaya yeniden oturt.
- "Saat şarj olmuyor. Isınmış olabilir; istasyondan alın, soğusun, yeniden koyun." derse öyle yap. Saat nedeni kesin bilmez, yalnız pilin dolmadığını görür. Bunu fark etmesi bir saatten biraz uzun sürebilir. Gece 22.00–07.00 arasında bunu istasyondayken söylemez, saati alınca söyler. Sessiz kipte hiç söylemez, saati alınca titreşir. Sürerse kabloyu ve istasyonu birine kontrol ettir.

**Güncelleme.** "Güncelleme var mı?" diye sor. Varsa saati istasyona koy ve "saati güncelle" de. Bitince saat yeniden başlar. Bir tuşa basmak ya da saati kaldırmak yüklemeyi durdurur; eski yazılım kalır. Bekleyen hatırlatıcı varsa önce onun çalması beklenir.

**Bu bölümdekilerin hiçbiri kartta denenmedi.**

### 3.9 Verilerini silmek

Tek cümleyle hepsi silinmez; veriler iki yerde durur.

**Sunucudakiler.** Sesle silinir. Önce sorar, "evet" dersen siler. Alarmlarla hatırlatıcıları, sözünü iyi duyduysa sormadan siler.

| Söyle | Silinen |
|---|---|
| "Her şeyi unut" | Konuşma geçmişi, son okumalar, saatteki son cevap. Ayarlar, hatırlatıcılar ve talimatlar kalır |
| "Hafızanı tamamen sil" | "Bunu hatırla" diye sakladıkların |
| "Talimatları sil" | "Bundan sonra …" diye verdiğin talimatlar |
| "Bütün alarmları sil", "Hatırlatıcıları sil" | Alarmlar ve notları; hatırlatıcılar |

**Saattekiler.** Telefon gerekir. Saati başkasına verirken ya da geri verirken yap:

1. Önce yukarıdaki dört satırı söyle. Saat sıfırlanınca bunları sesle silemezsin.
2. "Kurulum kipini aç" de ya da saati STOP'a basılı tutarak aç.
3. Telefonda **Bileklik kurulumu** ekranında "Önce fabrika ayarına dön (bileklikteki her şeyi siler)" kutusunu işaretle ve **Gönder**'e bas.

Bu, saatteki ayarları, Wi-Fi parolalarını, belirteci, acil kişileri, alarmları, hatırlatıcıları ve son cevabı siler. Ekrandaki yeni ayarlar saate yazılır; saati verdiğin kişinin bilgilerini gir. Telefonların Bluetooth eşleşmesi saatte kalır.

**Saat kaybolursa** uzaktan silinemez. Sunucunun belirtecini ve evin Wi-Fi parolasını değiştir.

## 4. Telefonun hâlâ yaptığı işler

- **Kurulum.** Eşleştirme, Wi-Fi, sunucu, profil, acil kişiler.
- **İsteğe bağlı yedekler.** Telefon bağlıysa acil durumda telefon da SMS atar. Çevre sesi dinleme bileklikte de var ("alarm dinle"). Mikrofon kamerayla aynı birimi paylaştığı için okuma sırasında birkaç saniye duraklar. Rota takibi PoC'nin kapsamında değil.
- **Bilekliğin yapamadığı.** 112'yi aramak (PoC'de hücresel modem yok) ve flaş.

## 5. Donanımsız uçtan uca çalıştırma

`scripts/tests/e2e_telefonsuz.py`, telefondan bileğe ve sunucuya kadar zinciri gerçek kodla çalıştırır. Gerçek olanlar:
- Android'in kurulum kodlayıcısı,
- bilekliğin karar kodu (`PocRuntime`),
- HTTPS'li sunucu: faster-whisper `small`, espeak-ng + ffmpeg, Tesseract,
- yerel bir HTTPS "SMS geçidi".

Kamera karesi ve mikrofon dosyadan gelir; konuşma Piper ve espeak-ng ile üretilmiş Türkçedir.

```sh
.tools/agent-e2e/bin/python scripts/tests/e2e_telefonsuz.py   # ya da: REHBER_E2E=1 bash scripts/check.sh
```

7 Aralık 2026 sonuçları (i7-11800H, Whisper `small` int8, CPU):
- **10/10 adım geçti:** telefonla kurulum, "Saat kaç?", "Sesi aç.", "Sessiz moda geç.", kamera turu ("Bu ilacın son kullanma tarihi ne?"), okuma belleği, "Düşme algılamayı kapattın mı?" (ayar değişmedi), "Alarm dinle" + duman alarmı algılama, "İmdat!" → 2 acil kişiye SMS isteği.
- **Mikrofonsuz bugünkü kart:** tuşla ajan menüsünden "Son kullanma tarihi" seçildi, ajan kamera turuyla etiketi okudu; menüden özet de istendi.
- **Sunucu cevabı:** soru başına 1,5–1,8 s (ses tanıma + cevap + MP3).
- **Tanıma tablosu:** 20 komut × 2 sentetik ses. Piper her çalıştırmada biraz farklı ses ürettiği için sonuç 38–40/40 arasında değişti. Kaçırmalar: "kullanma" → "kullama", "bul" → "buz". Bir komut ("kapat") geçmiş zaman ("kapattı") duyuldu. Ayar değişmedi ve durum söylendi; yanlış duyma güvenli tarafta kaldı.

9 Aralık 2026: **11/11 adım**. Yeni adım konuşma ve hatırlatıcı: "Sesi kıs", "Biraz daha", "Geri al", "Bir dakika sonra ilacımı hatırlat". Ardından bileklikte çalan hatırlatma ve "İlacımı hatırlatmamı istediniz." Tanıma tablosu 40/40. Sessiz kipte "kapattı" gibi yanlış duyulan biçimler artık "kapat" sayılıyor; güvenlik ayarlarında yanlış duyma yine güvenli tarafta kalıyor.

Bu sayılar sentetik konuşmayla alındı. Gerçek insan sesi, bilek mikrofonu ve sokak gürültüsü için ayrıca ölçülmeli.

## 6. Sınırlar

Bunlar yalnız derlendi ve host testlerinden geçti; bilek üzerinde denenmedi:
- bas-konuş, mikrofon,
- DRV2605L,
- BLE kurulum aktarımı,
- Yerel Gemma yolu (uçtan uca çalıştırmada kapalı; ayrıca duman denemesi yapıldı, bkz. services/ocr/README.md "Yerel görsel model").

Türkçe ses tanıma doğruluğu, cevap gecikmesi ve gürültüde başarı ölçülmeli. Ölçmeden "anladı" ya da "hızlı" denmez.
