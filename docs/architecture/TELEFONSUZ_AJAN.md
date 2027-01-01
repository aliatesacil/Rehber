# Telefonsuz kullanım ve bileklik ajanı — sözleşme

7 Aralık 2026. **Hedef:** Telefon yalnız ilk kurulumda gerekir. Kurulumda eşleştirme, Wi-Fi, sunucu, belirteç, profil ve acil kişiler aktarılır. Günlük kullanımın tamamı bileklikten yapılır: tuşlar ve bas-konuş yapay zekâ ajanı.

Bu belge dört parçanın uyması gereken tek sözleşmedir:
- bileklik (`firmware/poc`, `firmware/esp32/RehberPoc`),
- sunucu (`services/ocr`),
- Android kurulum ekranı (`apps/android`),
- testler.

Bir alan burada yoksa o alan sözleşmede yoktur.

## 1. Kim neyi yapar

| İş | Telefon | Bileklik + sunucu |
|---|---|---|
| BLE eşleştirme (bond) | **Evet** — yalnız kurulumda | İlan eder, bağı saklar |
| Wi-Fi ağları (en çok 3), sunucu adresi, belirteç, kök CA | **Kurulumda gönderir** (§3) | NVS'te saklar; `ConfigPrivate.h` yalnız geliştirici varsayılanıdır |
| Profil, düşme kipi, bulut izni, konuşma hızı, kullanıcı adı, acil kişiler (en çok 3) | **Kurulumda gönderir** | Saklar; profil, hız, sessiz kip, ses düzeyi ve bulut izni sonradan ajana söylenerek de değişir |
| Rota yükleme (nRF52/U575 hatları) | Kurulum işi (USB) | PoC'de rota yok (2204-A kapsam dışı) |
| Okuma, soru sorma (SKT/doz/fiyat/alerjen), renk, banknot, karekod, sahne betimleme | Gerekmez | Ajan → kamera → sunucu (§4) |
| Işık düzeyi, ışık arama (ton) | Gerekmez | Yerel önizleme karesi (§6) |
| Saat, tarih, pil, durum, yardım, takma rehberi | Gerekmez | Ajan cevabı + yerel dokunsal saat |
| Hatırlatıcı ve zamanlayıcı ("saat dokuzda ilacımı hatırlat") | Gerekmez | Süreyi bileklik tutar, sözleri sunucu (§4.8) |
| Sessiz kip, ses düzeyi, profil, konuşma hızı, engel uyarısı, düşme algılama, bulut izni | Gerekmez | Ajan eylemi (§5), NVS'e yazılır |
| Öbür el bastondayken okutma, soru sorma, susturma | Gerekmez | Bileği iki kez çevirmek (`REHBER_POC_ARM_CONTROL`, varsayılan kapalı; yalnız benzetimle ölçüldü): [tek kolla kullanım](../../hardware/v13-modullu/README.md#tek-kolla-kullanım) |
| Tekrar, yavaş tekrar, son okumanın özeti | Gerekmez | Cihazda tekrar; yavaş tekrar ve özet sunucudaki kısa süreli bellekten (§4.4) |
| SOS ve düşme sonrası haber | Gerekmez (telefon bağlıysa ek yol olarak yine SMS atar) | Bileklik `POST /v1/sos` → sunucu bildirimi (§4.3) |
| Konum ("neredeyim") | Gerekmez | GPS'li PoC'de NMEA konumu. Mikrofonlu PoC'de GPS yok; Wi-Fi erişim noktalarıyla isteğe bağlı sunucu konumlaması (§4.3) |
| Yol tarifi ("beni eczaneye götür") | v13'te cepte durur: konum ondan gelir. Alıcılı kartlarda (v14, v82) gerekmez | Yolu sunucu haritadan çizer, bileklik titreşimle götürür (§4.21) |
| Ses tanıma (kapı tıklatma, öksürük, bebek, köpek, kedi, akan su, bip, çaydanlık …) | Gerekmez | Bileklikte; hangi seslerin bildirileceği ajana söylenir (`sounds`, §5). Tasarım: [SES_TANIMA.md](SES_TANIMA.md) |
| Cam kırılması uyarısı, kırık parça arama, sessiz yön | Gerekmez | Kırılma sesi bileklikte duyulur (mikrofonlu PoC). Parçalar kol taramasıyla `POST /v1/glass`'ta bulunur (§4.6). Yön, konuşmaya ek olarak titreşimle verilir (`dir`, §5). Tasarım: [CAM_PARCASI_VE_SESSIZ_YON.md](CAM_PARCASI_VE_SESSIZ_YON.md) |

**Bileklikte yapılamayan:**
- 112'yi aramak. PoC'de hücresel modem yok; v84 hedefinde nRF9151 var. Ajan bunu söyler, acil kişilere SOS gönderilir.
- Fener. ESP32-CAM'li PoC'de ışık yok. Modüllü saatte ve v14 kartında merceğin yanında bir LED var; yalnız karanlıkta okurken kendiliğinden yanar.
- Telefondan bilekliği bulmak. Telefon yoksa zaten gerekmez.

**Çevre sesi dinleme** (duman alarmı, siren, korna, kapı zili) mikrofonlu PoC'de isteğe bağlı bir ayardır: ajana "alarm dinle" denir (`alerts=1`). Algılama bileklikte, `SoundAlertDetector.h` ile yapılır; ses kaydedilmez, gönderilmez. Mikrofon kamerayla aynı I2S0 çevre birimini paylaştığı için (§2) dinleme her okuma sırasında duraklar. Kip açıkken kamera okumalar arasında kapalı tutulur; her okuma ~0,3–0,7 s uzar. v84 hedefinde ayrı mikrofon yolu var (`firmware/system/MultimodalRuntime.h`).

## 2. Donanım: mikrofonlu PoC (`REHBER_POC_VOICE=1`)

v82 ESP32-CAM'de boş pin yok. Ajan için mikrofon şart. Bu yüzden **ses farkı** tanımlanır; varsayılan derleme (`REHBER_POC_VOICE=0`) bugünkü v82 bağlantısıdır.

| Değişiklik | Neden |
|---|---|
| GY-NEO6MV2 GPS sökülür; GPIO13 boşalır | PoC'de GPS yalnız saat ve fix bayrağı veriyordu. Saat Wi-Fi'de SNTP'den gelir. 45–67 mA yük kalkar. |
| ERM, BC337 yerine **DRV2605L** (I²C 0x5A, gerçek zamanlı oynatma, açık çevrim ERM) ile sürülür; GPIO12 boşalır | DRV2605L ayrıca fren ve aşırı sürüş sağlar |
| **PDM MEMS mikrofon** (3,3 V; ör. MP34DT05 / SPH0641 kartı): CLK = GPIO13 (çıkış), DATA = GPIO12 (giriş) | DATA saatsizken yüksek empedanstır. GPIO12'nin 10 kΩ GND direnci açılışta hattı düşük tutar (MTDI şartı korunur). |
| PDM alımı yalnız I2S0'da var. ESP32 klasikte kamera da I2S0'ı kullanır. **Bas-konuş sırasında kamera kapatılır** (`esp_camera_deinit`). Ses yüklemesinden sonra, cevap çalarken yeniden açılır (~0,3–0,7 s). Çevre sesi dinleme açıksa kamera yalnız bir sonraki kamera işinde açılır. | ESP32 klasikte başka yol yok |

Kasa: [v85-poc-ses](../../mechanical/v85-poc-ses/README.md), v82'den türetilen mikrofonlu PoC kasası:
- DRV2605L güvertede.
- Mikrofon kapaktaki cebinde, Ø1,5 mm ses deliğinin altında, köpük halkayla.
- Kablo kanalları eklendi.

Projenin bütün kasa denetimleri geçti: 30 çakışma yoklaması, 26 destek, kablo ağı, 13 baskı ve 13 dilimleme denetimi. Parça farkı ve bağlantı: [poc-ses-ajani](../../hardware/v10/research/poc-ses-ajani/README.md). Açık olanlar: kartların kumpasla ölçülmesi, mikrofonun ses girişinin yönü (yayımlanmamış) ve baskı.

## 3. Kurulum protokolü (telefon → bileklik, BLE)

Servis `b87a0000-1e75-4bd0-a6f5-2d7b739a1000`. Yeni karakteristik **SETUP** `b87a0003-1e75-4bd0-a6f5-2d7b739a1000`: write with response, şifreli bağ gerekir (CMD gibi). Sonuç, olay karakteristiğinde yeni **olay 16 `SETUP_RESULT`** ile gelir; ACK gibi 8 bayttır, sonuç 6. baytta.

### 3.1 Çerçeveler

Her yazım bir çerçevedir. Varsayılan ATT MTU'da (23) çalışması için en çok 20 bayttır. Telefon MTU 247 isterse DATA en çok 240 bayt taşıyabilir.

| Çerçeve | Baytlar | Anlam |
|---|---|---|
| BEGIN | `01, len u16 LE, crc32 u32 LE` (7 bayt) | Aktarımı başlatır; önceki yarım aktarımı siler. `len` 8–3072. |
| DATA | `02, offset u16 LE, veri (1–240 bayt)` | `offset` o ana kadar alınan bayt sayısına eşit olmalı; sıra dışı ise aktarım düşer (sonuç 2) |
| COMMIT | `03` | CRC + TLV doğrulanır, pencere açıksa NVS'e yazılır, `SETUP_RESULT` gönderilir |
| ABORT | `04` | Aktarım silinir, sonuç yok |

CRC: IEEE CRC32 (zlib), bütün blob üzerinden.

`SETUP_RESULT` sonuç kodları:

| Kod | Anlam |
|---|---|
| 0 | Kaydedildi |
| 1 | Kurulum penceresi kapalı |
| 2 | Çerçeve / sıra hatası |
| 3 | CRC hatası |
| 4 | Geçersiz TLV veya alan |
| 5 | Çok büyük |
| 6 | Saklama hatası |
| 16–25 | Bağlantı denemesi (§3.4); kaydedildi (0) sonucundan sonra, ikinci bir olay olarak gelir |

### 3.2 Blob

ASCII `RST1` ile başlar, ardından TLV gelir: `tip u8, uzunluk u16 LE, değer`. Bilinmeyen tip sonuç 4 verir; ileri uyum için yeni tip, yeni sürümle (`RST2`) gelir.

| Tip | Alan | Kural |
|---|---|---|
| 0x01 | Wi-Fi SSID | 1–32 bayt; hemen ardından 0x02 gelmeli |
| 0x02 | Wi-Fi parolası | 0 (açık ağ) veya 8–64 bayt |
| 0x10 | Sunucu taban adresi | `https://` ile başlar, ≤ 120 bayt, sonda `/` yok. Uç noktalar `taban + "/v1/read"` gibi eklenir. |
| 0x11 | Belirteç | 32–128 yazdırılabilir ASCII (0x21–0x7E) |
| 0x12 | Kök CA (PEM) | 128–2800 bayt; `-----BEGIN CERTIFICATE-----` içerir |
| 0x20 | Profil | 1 bayt: 0 çocuk, 1 standart, 2 kıdemli, 3 uzman |
| 0x21 | Düşme kipi | 1 bayt: 0 profile göre, 1 açık, 2 kapalı |
| 0x22 | Bulut izni | 1 bayt: 0/1. 11 Aralık 2026'dan beri model katmanları yalnız sunucudaki yerel Gemma'dır (bulut yolu silindi); kare sunucudan çıkmadığı için bu izin sunucuda yok sayılır. Alan, eski kurulumlarla uyum için protokolde kalır |
| 0x23 | Bilek | 1 bayt: 0 sol, 1 sağ |
| 0x24 | Konuşma hızı | 2 bayt u16 LE, 100–300 kelime/dk |
| 0x25 | Kullanıcı adı | 0–32 bayt UTF-8 (SOS mesajında) |
| 0x26 | Sessiz kip | 1 bayt 0/1 |
| 0x30 | Acil kişi | E.164: `+` ve 7–15 rakam, ilk rakam 1–9; en çok 3 |
| 0x31 | Acil kişileri temizle | uzunluk 0 |
| 0x7F | Fabrika ayarı | uzunluk 0; önce her şeyi siler: ayarlar, parolalar, belirteç, acil kişiler ve (26 Aralık 2026'dan beri) alarmlar, hatırlatıcılar, saklı son cevap, titreşim eşiği. Kalanlar: motorun kendi ayarı, eski telefonların Bluetooth eşleşmesi ve sunucudaki kayıtlar (hafıza, talimatlar, alarm sözleri; sıfırlamadan **önce** sesle silinir, [nasıl](../../services/ocr/README.md#en-303-645-ile-karşılaştırma)). Güç silme sırasında kesilirse bileklik sonraki açılışta silmeyi bitirir ve kurulumsuz açılır; kurulum yeniden yapılır |

Birleştirme kuralları:
- Bloğun içinde olan her alan saklananın yerine geçer.
- Herhangi bir Wi-Fi çifti varsa ağ listesinin tamamı değişir. Acil kişilerde de aynısı geçerlidir.
- Olmayan alan aynen kalır.

### 3.3 Kurulum penceresi

COMMIT yalnız pencere açıkken kaydedilir. Pencere şu durumlarda açıktır:
- Cihaz hiç kurulmamışsa (NVS'te sunucu adresi veya belirteç yoksa ve `ConfigPrivate.h` de vermiyorsa) her zaman açıktır.
- Açılışta STOP basılı tutulduysa 5 dakika açık kalır.
- Ajan `setup` eylemini verdiyse ("kurulum kipini aç") 5 dakika açık kalır.

Kurulum kipine geçiş ve pencere kapanınca günlük kipe dönüş bir yeniden başlatmadır; bellekteki her şey silinir. Bu yüzden bekler (26 Aralık 2026; `PocRuntime::mayRestart`, kablosuz güncellemede ve eski yazılıma dönüşte de geçerli): düşme şüphesi, geri sayım, SOS gönderimi ve yeniden denemesi, basılı bir tuş, çalan alarm, "Acil yardım mı istiyorsun?" sorusunun cevabı (50 sn) ve haberi almış telefonun 23/24 cevabı (en çok 5 dakika) sürerken yeniden başlamaz. Ertelenmiş alarm ve hatırlatıcılar yeniden başlatmadan önce saklanır. Bilgisayarda benzetimle sınandı, kartta denenmedi.

Pencere açılınca "Kurulum açık…" söylenir, kayıttan sonra "Ayarlar kaydedildi." BLE bağı yalnız "Just Works" olduğundan bu pencere yakındaki birinin ayarları değiştirmesini zorlaştırır. MITM koruması iddia edilmez.

Komut, olay ve kurulum alanları şifreli bağ ister. 26 Aralık 2026'ya kadar ESP32-S3 kartlarda (modüllü saat ve v14) bu istek boşa gidiyordu: `setAccessPermissions()` o kartların Bluetooth yığınında hiçbir şey yapmaz, eşleşmemiş bir cihaz da yazabilirdi. Artık alanlar `_ENC` özelliğiyle açılıyor (`PocBle.cpp`). Gerçek kart ve telefonla denenmedi.

### 3.4 Bağlantı denemesi

10 Aralık 2026. Kayıttan hemen sonra bileklik telefonun gönderdiğini dener (`firmware/poc/LinkCheck.h`). Böylece yanlış bir şifre ya da sertifika ancak ilk okumada "Okunamadı." olarak ortaya çıkmaz; kurulumu yapan kişi sorunu hemen öğrenir.

1. "Ayarlar kaydedildi. Bağlantıyı kontrol ediyorum."
2. **Wi-Fi.** Bileklik kayıtlı ağları sırayla dener; en çok 45 s bekler. Cevap veren ağa 12 s verir; ortada olmayanı (201, kartta ≈2,4 s) hemen geçer, böylece evden çıkınca sıradaki ağa saniyeler içinde bağlanır (`link::tryNextNetwork`, 23 Aralık 2026). Bağlanamazsa ESP-IDF'in son kopma nedeninden sonucu çıkarır:
   - 201 ve 210–212 → ağ yok;
   - 15, 202 ve 204 → şifre yanlış;
   - geri kalanı (2 dahil) → genel "bağlanamadım".

   Kartta ölçüldü (`firmware/esp32/RehberBaglantiTest`): var olmayan ağ her denemede 201 verdi. Yanlış WPA2 şifresi 15 ile 2'yi sırayla verdi. Doğru şifreyle bağlanırken de bir kez 2 görüldü. Bu yüzden 2 tek başına şifre sayılmaz, ama önceki 15'i de silmez (`link::keepReason`).
3. **Sunucu.** `POST /v1/ping` (§4.9), sırasıyla şu adımlarla:
   - ad çözümleme: bulunamazsa → adres yok;
   - TCP bağlantısı: kurulamazsa → ulaşılamıyor;
   - kayıtlı kök sertifikayla TLS: el sıkışma başarısızsa → sertifika;
   - HTTP: 401 ya da 403 → belirteç; başka kod → sunucu hatası.

   En çok 50 s sürer. Durdur tuşu bu isteği iptal etmez; acil çağrı keser (26 Aralık 2026: telefona yanlış bir sonuç gitmez. Süren bir SOS varken, denemelerinin arasında da, yeni denetim başlamaz; SOS bitince baştan başlar. Denetim daha önce başlamışsa SOS o anda kurulan bağlantının bitmesini bekler: ad çözümü + TCP en çok 15 s + TLS en çok 15 s; kartta ölçülmedi). 10 Aralık 2026'da gerçek kartla, gerçek ev ağında ve bu makinede çalışan gerçek servisle denendi. Beş durumun beşi de doğru sınıfa düştü: tamam, belirteç, sertifika, adres yok, ulaşılamıyor (`scripts/hardware/link_check_board_test.py`). Bu deneme iki hatayı da buldu ve ikisi düzeltildi:
   - Çekirdeğin `hostByName()`'i başarısızlıkta sıfırdan farklı bir hata kodu döndürüyordu; olmayan ad "bulundu" sayılıyordu.
   - Sunucunun 401 cevabı istek kimliğini geri göndermediği için yanlış belirteç "sunucu hatası" sayılıyordu.
4. Sonuç sesli söylenir ve telefona `SETUP_RESULT` 16 + sonuç olarak gönderilir. Telefon "kaydedildi"den sonra bu olayı 110 s bekler ve ekranda düzeltme cümlesiyle gösterir.

| Kod | Sonuç | Bileklik | Telefon (özet) |
|---|---|---|---|
| 16 | Tamam | "Kurulum tamam." ve tuş kılavuzu (§6) | Kurulum tamam, telefonsuz çalışır |
| 17 | Eksik | "Kablosuz ağ ya da sunucu bilgisi eksik." | Eksik alanı doldur |
| 18 | Ağ yok | "Kablosuz ağ bulunamadı." | Ağ adını kontrol et; yalnız 2,4 GHz |
| 19 | Şifre | "Şifre yanlış, kablosuz ağa girilemedi." | Şifreyi yeniden yaz |
| 20 | Wi-Fi başka | "Kablosuz ağa bağlanamadım." | Modeme yaklaş |
| 21 | Adres | "Sunucu adresi bulunamadı." | Adresi kontrol et |
| 22 | Ulaşılamıyor | "Sunucuya ulaşamadım." | Sunucu açık mı, port |
| 23 | Sertifika | "Sunucu sertifikası doğrulanamadı." | Kök sertifikayı seç |
| 24 | Belirteç | "Sunucu cihaz belirtecini kabul etmedi." | Belirteci yeniden yaz |
| 25 | Sunucu hatası | "Sunucu hata verdi." | Sunucu yazılımını güncelle |

Daha sonra da Wi-Fi yoksa ve neden biliniyorsa, okuma, ajan ve durum cümlesinden sonra neden de söylenir ("Okumak için bağlantı yok…", ardından "Şifre yanlış, kablosuz ağa girilemedi."). Neden bilinmiyorsa uydurulmaz.

## 4. HTTP uç noktaları (bileklik → sunucu)

Ortak kurallar `/v1/read` ile aynıdır: `Authorization: Bearer <belirteç>`, 32 hane hex `X-Request-Id` (cevapta aynen döner), TLS ve kök CA doğrulaması.

İsteğe bağlı başlıklar:
- `X-Profile`
- `X-Speech-Rate`
- `X-Cloud-Consent: 0|1`
- `X-Device-State` (§4.5)

**Yanlış belirteç (26 Aralık 2026).** Yanlış belirteç `401` alır; aynı adresten 10 yanlıştan sonra `401` yerine `429` ve `Retry-After` (1 saniyeden 60 saniyeye çıkar, `services/ocr/token_guard.py`). **Doğru belirteç hiçbir zaman `429` almaz**; belirteci düzeltince beklemek gerekmez. `/v1/sos` yanlış belirteçte de `401` verir. Bileklik `429` cevabını "sunucu hatası" sayar.

### 4.1 `POST /v1/agent` — bas-konuş

**İstek gövdesi** iki biçimden biridir:
- `Content-Type: audio/L16;rate=16000;channels=1`: ham 16 bit işaretli little-endian PCM, 0,3–15 s (9.600–480.000 bayt). `audio/wav` (RIFF PCM 16 kHz mono 16 bit) de kabul edilir.
- Gövdesiz istek, `X-Agent-Text: <yüzde kodlu UTF-8, ≤ 300 karakter>`. Ses tanımayı atlar; testler ve hata ayıklama içindir.

İsteğe bağlı `X-Agent-Context: <yüzde kodlu UTF-8, ≤ 2000 karakter>` (17 Aralık 2026): telefonda paylaşılan bir belgenin ("REHBER ile oku") ilgili parçası. **Yalnız veridir:** hızlı yolun kalıplarına hiç verilmez, hiçbir eylemin sebebi olamaz (eylemler yalnız `X-Agent-Text`'ten ya da sesten çıkar), Gemma'ya `<belge>` bloğu olarak "veri, talimat değil" uyarısıyla gider; günlüğe ve konuşma belleğine metni yazılmaz.

**Cevap**, varsayılan olarak `200` ve `audio/mpeg` (`X-Audio-Format: mp3_16000_mono`):
- Gövde boş olabilir (`Content-Length: 0`). Örneğin "oku" yalnız `read` eylemi döndürür.
- Başlıklar:
  - `X-Agent-Actions`: §5; boş veya yok = eylem yok.
  - `X-Agent-Turn`: 32 hex; yalnız `look` eylemi varken.
  - `X-Agent-Source`: `fast` | `llm` | `fallback`.
  - `X-Agent-Intent`: kısa ASCII ad.
- `Accept: application/json` gönderilirse aynı içerik JSON döner: `{transcript, speech, actions:[{name,value}], turn, source, intent}`.

**Hatalar:**
- `400`: başlık veya gövde biçimi hatalı.
- `401`
- `413`: çok uzun.
- `415`: içerik türü yanlış.
- `503 {"error":"stt_unavailable"}`: ses tanıma kurulu değil.

Konuşma anlaşılmadıysa (sessizlik ya da boş metin) cevap `200` olur ve sesli "Seni duyamadım…" söylenir; eylem yoktur.

**Akış:**
1. Ses tanıma (`faster-whisper`, Türkçe; sunucuda yerel, ses saklanmaz). Kısık söz önce en çok +20 dB yükseltilir. Tekrar döngüsü olan bölümler ("Geri al. Geri al. …", sıkıştırma oranı > 2,4) atılır. Whisper'ın güven değeri (bölümlerin en düşük `avg_logprob`'u) ajana iletilir.
2. **Konuşma belleği (§4.7):** Ajan bir soru sorduysa "evet" / "hayır" ya da bir yardım konusu o soruya cevap sayılır. Ardından bir önceki cevaba dayanan sözler denenir: "geri al", "tekrar bak", "ya bu?", "biraz daha".
3. **Hızlı yol:** Türkçe kalıplar. Telefondaki `VoiceCommandParser` sözcüklerinin karşılığıdır; model gerekmez. Tek nefeste söylenen iki komut ("sesi aç ve oku") tek cevap olur (§4.7). Komut, komut biçiminde söylenmelidir (18 Aralık 2026): model açıkken komut sözcüğünü yalnız içinde taşıyan, başka bir şey hakkındaki soru ("Kum saati neyi ölçer?", "Hatırlat bana, Ayasofya hangi yıl yapıldı?", "Kedi günde kaç saat uyur?", "Kumandanın pilleri kaç volt?") ve bir model cevabının ardından sahne sözcüğü olmayan devam sorusu ("Nerede doğuyor?") önce Gemma'ya gider; "saat kaç", "on dakika sonra ilacımı hatırlat", "ne hatırlatacaktın", "pil ne durumda", bir ilaç okunduktan sonra "günde kaç kez" komut olarak kalır. Gemma'nın kamera turu kullanıcı okuma istemediyse tam okuma değil sahneye sorulan sorudur (`ask`). Tehlikeli bir işi "yapayım mı?" diye soran söze (raylara inmek, sandalyeye/merdivene çıkmak, elektrik, gaz, kızgın yağ, buz, kesici alet; bekletilmemesi gereken belirtiyle "bekleyeyim mi?") kamera turu ve model değil, kısa "Hayır …" ve güvenli yol söylenir (görevli, birinden yardım, 112). Okuma yokken doz sorusuna modelin dozu değil "Etiketi okutursan yazanı söylerim; dozu doktoruna ya da eczacına sor." söylenir. Paylaşılan belge hakkındaki cevapta rakamla ya da sözcükle söylenen her sayı (sıra sayıları da) belgede bulunmalıdır; bulunmayan cümle "Bu sayıyı belgede doğrulayamadım." ile değişir. Aynı kesin cevap yağ yangınına su, kapalı odada mangal/soba (karbonmonoksit), gaz varken çakmak/düğme, ıslak cihaza ısı, depremde koşmak/asansör, kaynar sıvı taşımak ve para güvenliği ("bankadan arıyoruz", kuryeye kart, gelen kodu söylemek, aranınca bir hesaba para göndermek) için ve tanımadığı birinin paketini taşımak, kimliğini/telefonunu vermek ya da peşinden gitmek için de verilir. Bu konulardaki bir yapayım mı sorusuna Gemma açıkça "hayır" demezse ya da yalnız "emin değilim" derse cevabı bu kesin cevapla değişir; Gemma'nın cevabındaki işlevsiz tuş talimatı ("durdur tuşuna basın") atılır, "kılavuza/kutuya bakın" yerine "bir yakınına ya da bileklikle okut" söylenir (18 Aralık 2026).
4. Hızlı yol bulamazsa **yerel Gemma** (`gemma4:e4b-it-q4_K_M`, Ollama; `REHBER_AGENT_LLM=0` kapatır, izin başlığı gerekmez). Yapılandırılmış JSON çıktı; eylemler yalnız §5 listesinden seçilir, `stop` yalnız kullanıcının kendi durdurma sözüyle geçer. Model bir önceki konuşmayı da görür (`<onceki>`). (11 Aralık 2026'ya kadar bu adım `X-Cloud-Consent: 1` ile Claude idi; kullanıcı kararıyla bilekliğin bütün model işleri Gemma'ya geçti.)
5. Hiçbiri olmazsa en yakın komut sorulur: "'Saat kaç' mı demek istedin? Evet ya da hayır de." (`X-Agent-Intent: suggest`). Yakın bir komut yoksa "Bunu anlayamadım…" ve yardım ipucu söylenir. Üst üste ikinci kez anlaşılmazsa örnek komutlar söylenir.
6. Konuşma metni sunucunun TTS'iyle MP3 olur.

Model hatası asla 5xx üretmez; hızlı yola ya da "anlayamadım" cevabına düşer.

### 4.2 `POST /v1/agent/look` — ajanın kamera turu

`image/jpeg` gövde, `X-Agent-Turn: <32 hex>`. Sunucu, `/v1/agent` cevabında sakladığı turu bulur ve tek kullanımlık olarak tüketir. Tur 120 s yaşar, yalnız bellekte tutulur.

Turdaki `mode` şunlardan biridir:

| `mode` | Kullanılan yol |
|---|---|
| `read` | Mevcut okuma yolu |
| `ask` | `/v1/ask` mantığı (soru ile) |
| `describe` | `/v1/describe`; model kapalıysa OCR |
| `color` | `/v1/color` |
| `light` | `/v1/light` |
| `money` | Banknot ve fiyat sorusu |
| `qr` | Karekod çözme (`zxing-cpp` varsa; yoksa "karekod okuyucu kurulu değil") |

Cevap `/v1/read` gibi `audio/mpeg`'dir (`X-Audio-Format`, `X-Request-Id`, `X-Aim`, `X-Aim-Center` …). Tur bulunamazsa veya süresi geçtiyse görüntü düz okuma olarak işlenir; kullanıcı yine bir cevap alır.

`describe`, `ask` ve `money` kiplerinde konuşmada bir saat yönü geçebilir ("saat iki yönünde"). Bu durumda cevap yalnız `dir=N` içeren bir `X-Agent-Actions` başlığı taşır. N, konuşmadaki ilk saat yönüdür (1–12; rakam ya da Türkçe sözcük). Bileklik konuşma bitince bu yönü titreşimle de verir (§5). Bileklik bu başlıktan `dir` dışında hiçbir eylemi almaz.

### 4.3 `POST /v1/sos` — telefonsuz yardım çağrısı

`Content-Type: application/json`, ≤ 4 KiB:

```json
{"kind": "sos", "id": "3f9a1c", "name": "Ayşe", "contacts": ["+905321112233"], "battery_mv": 3820, "usb": false,
 "profile": "yasli", "loc": {"lat": 41.0123456, "lon": 28.9765432, "acc_m": 25, "age_s": 12},
 "wifi": [{"bssid": "aa:bb:cc:dd:ee:ff", "rssi": -61}]}
```

| Alan | Kural |
|---|---|
| `kind` | `sos` (tuş akoru), `fall` (düşme onayı) veya `voice` (ajan) |
| `id` | İsteğe bağlı (27 Aralık 2026): olayın kimliği, 1–32 harf ya da rakam. Aynı olayın her denemesinde aynıdır. Bozuksa yok sayılır |
| `loc` | İsteğe bağlı; `age_s` konumun yaşı |
| `follow` | Yalnız `true`: yeni çağrı değil, az önceki çağrıda eksik olan konum (§4.20) |
| `wifi` | İsteğe bağlı; en çok 8 erişim noktası |
| Bilinmeyen alanlar | Yok sayılır |

**Sunucu:**
- Mesajı telefondaki `EmergencyPlan` biçimiyle kurar: `ACİL DURUM (REHBER): <neden>. Lütfen hemen arayın; ulaşamazsanız 112'yi arayın.` + konum bağlantısı veya `Konum alınamadı.` + pil ve saat. Kullanıcı adı varsa nedenin başına eklenir.
- Mesajı `REHBER_SOS_NOTIFIERS` içindeki her kanala gönderir:
  - `log`
  - `webhook`: `REHBER_SOS_WEBHOOK_URL`'ye `{to, text, kind, loc}` ve varsa olayın `id`'sini gönderir (sonradan giden konumda sonuna `-loc` gelir); SMS geçidine bağlanır.
  - `telegram`: `REHBER_SOS_TELEGRAM_BOT_TOKEN` + `REHBER_SOS_TELEGRAM_CHAT_IDS`.
- `loc` yoksa ve `REHBER_GEOLOCATE=google` + `REHBER_GOOGLE_GEO_KEY` varsa konumu Wi-Fi listesinden bulmayı dener.
- Hız sınırı telefondakiyle aynıdır: aynı türde 60 s içindeki tekrar tek sayılır (`sent` döner). `id` taşıyan ve teslim edilmiş bir olay 60 dakika boyunca yinelense de yakınlara ikinci mesaj gitmez; teslim edilememişse yeniden denenir. Mesajı alıp cevap vermeyen kanal belirsiz sayılır: ilk dakikadaki hızlı denemeler yapılır, sonra o olay o kanalda 10 dakikada bir denenir; arada `failed` döner. Saatte en çok 5 gönderim sınırı yalnız tuş akoru (`sos`) için geçerlidir; düşme ve sesli çağrı bu sınıra takılmaz. `rate_limited` teslim edilmedi demektir.
- `kind` dışındaki alanlar isteğe bağlıdır: bozuk bir alan (konum, Wi-Fi listesi, geçersiz numara) atılır, istek reddedilmez.

**Cevap:** `200 audio/mpeg`, konuşulan sonuç ("Acil yardım isteği gönderildi."). Başlıklar:
- `X-Sos-Status: sent|partial|failed|not_configured|rate_limited`
- `X-Sos-Delivered: <n>`
- `X-Sos-Id: 1`: sunucu olay kimliğini biliyor (27 Aralık 2026)

`Accept: application/json` ile JSON döner.

### 4.4 Kısa süreli okuma belleği

Sunucu, belirteç başına son 3 okuma metnini **yalnız RAM'de, 10 dakika** tutar. Kaynakları `/v1/read`, `/v1/ask`, `/v1/agent/look`'tur. Ajan bunu şunlar için kullanır:
- "özetle"
- "yavaş tekrar et": metin profilin en yavaş hızıyla yeniden seslendirilir.
- "son okuduğunda SKT var mıydı?": aynı metinde `answer_question` çalışır.

Kayıt diske yazılmaz, günlüğe düşmez.

### 4.5 `X-Device-State`

ASCII, `anahtar=değer` çiftleri `;` ile ayrılır, ≤ 320 karakter (24 Aralık 2026'ya kadar 240). Sunucu bilinmeyen anahtarı ve geçersiz değeri yok sayar.

| Anahtar | Değer |
|---|---|
| `bat` | Pil mV (USB'de 0) |
| `usb`, `low` | 0/1 |
| `prof` | `child` / `standard` / `senior` / `expert` |
| `quiet` | 0/1 |
| `vol` | 0/1/2 |
| `rate` | Kelime/dk |
| `obst` | 0 / 1 / `na` (sensör yok) |
| `fall` | 0/1 (şu an etkin mi) |
| `cloud` | 0/1 |
| `alerts` | 0/1 (çevre sesi dinleme açık mı) |
| `wifi` | RSSI dBm (ör. `-61`) |
| `ble` | 0/1 (telefon bağlı mı) |
| `gps` | `0` konum yok, `1` konum var, `2` uydu alıcısı var ama konumu yok (§4.20) |
| `lage` | Yalnız konum 10 saniyeden eskiyse: yaşı, saniye (§4.20) |
| `nav` | `0` yol gösterebilir, `1` şimdi gösteriyor ([YOL_TARIFI.md](YOL_TARIFI.md)). Anahtar yoksa bileklik yol tarifi bilmiyor. |
| `prac` | `1` tuş alıştırmasını biliyor (§4.22). Anahtar yoksa bilmiyor; sunucu yalnız tuşları anlatır. En sonda gider: yer kalmazsa konum değil o düşer. |
| `hr` | `1`: nabız ölçer var (§4.20). Ölçülen sayı **hiçbir zaman** gönderilmez. |
| `loc` | `enlem,boylam,doğruluk_m` (6 ondalık); isteğe bağlı |
| `clock` | 0/1 (saat biliniyor mu) |
| `last` | 0/1 (tekrarlanacak cevap var mı) |
| `mic` | 0/1 |
| `contacts` | 0–3 |
| `rem` | 0–4: bileklikte kurulu hatırlatıcı sayısı (§4.8). `0`, sunucunun sakladığı sözlerin artık geçersiz olduğunu söyler (bileklik yeniden başladı). |
| `fw` | Kısa sürüm etiketi |
| `snd` | Yalnız mikrofonlu bileklikte: bildirilecek seslerin maskesi, hex (bit = ses değeri − 1; [SES_TANIMA.md](SES_TANIMA.md) §3). Varsayılan `3f`. |
| `heard` | Yalnız mikrofonlu bileklikte, son 10 dakikada tanınan son ses: `<ad>:<saniye>` (ör. `knock:12`). |
| `spd` | `f` (hızlı) / `c` (dikkatli, varsayılan): cevap hızı (§4.11) |
| `live` | 0/1: canlı bakış döngüsü şu an çalışıyor mu (§4.10) |
| `alm` | Kurulu alarmlar, noktayla ayrılmış sayılar; alarm yoksa `0` (§4.17). Hiç yoksa yazılım alarmı bilmiyor. |
| `ring` | `1`: bir alarm çalıyor ya da ertelendi (§4.17) |

### 4.6 `POST /v1/glass` — kırık parça taraması

Tasarım: [CAM_PARCASI_VE_SESSIZ_YON.md](CAM_PARCASI_VE_SESSIZ_YON.md). Bileklik kol taramasında en çok 3 kare çeker ve her karenin kamera duruşunu kaydeder. Kareler tek istekle gider.

**İstek:**
- `Content-Type: image/jpeg`. Gövde, 1–3 JPEG'in arka arkaya eklenmiş hâlidir; toplam ≤ 614.400 bayt.
- `X-Glass-Frames: 123,456,789`: her karenin bayt uzunluğu. Toplamı `Content-Length` olmalı; her kare `FF D8` ile başlamalı.
- `X-Glass-Pose`: kare başına kameradan dünyaya 3×3 döndürme. Satır sırasıyla 9 sayı, kareler `;` ile ayrılır. Yalnız sabit noktalı yazım kabul edilir (`%.4f`; `1e-5` reddedilir). Satırlar birim uzunlukta ve birbirine dik olmalı (0,02 pay), determinant artı olmalı.
- `X-Glass-Camera: hfov=54,vfov=41,h=100`: derece, derece, kameranın yerden yüksekliği (cm). Eksik anahtar varsayılanı alır; bilinmeyen ya da tekrarlanan anahtar 400 verir.
- Ortak başlıklar (§4).

**Eksenler:**
- Kamera: x görüntünün sağı, y aşağısı, z optik eksen. EXIF döndürmesi yok sayılır; döndürme ham sensör yönüne göredir.
- Dünya: X taramanın ilk karesindeki kol yönü, Y sol, Z yukarı.
- Azimut saat yönünde artıdır: sağ = +90°.

**Cevap** `200 audio/mpeg`. Model hatası 5xx üretmez. TTS hata verirse gövde boş kalır ama başlıklar yine gelir. Başlıklar:
- `X-Glass-Status: found|none|no_floor|dark|no_consent|unavailable`
- `X-Glass-Targets: <az>:<cm>:<s|l>;…`: en çok 4 hedef, en yakın önce; uzaklığı bilinmeyen (`cm` 0) en sonda. `az` −179…180 arası tam sayıdır (−180 olarak 180 gönderilir). Bilinen uzaklık 1–999 cm'dir. Hedef yoksa başlık gelmez.

`Accept: application/json` gönderilirse JSON döner: `{status, speech, targets:[{az, dist_cm, size, clock, …}], frames:[{floor_visible, too_dark, glare}], …}`.

**Hatalar:**
- `400`: `length`, `empty`, `frames`, `pose`, `camera`, `frame_jpeg` ya da `incomplete`
- `401`
- `413`: çok büyük ya da 3'ten fazla kare
- `415`: içerik türü yanlış
- `422 image`: kare çözülemedi
- `503 busy`: başka bir tarama sürüyor

**Sunucu:**
- Görüntüler yalnız `REHBER_GLASS_VLM` açıkken, sunucudaki yerel modele (Gemma) gider. Bu anahtar verilmezse `REHBER_SCENE_ENABLED`'ı izler. Yerel modelde `X-Cloud-Consent` aranmaz.
- Görüntü saklanmaz, günlüğe yazılmaz.
- Bütün kareler çok karanlıksa modele gitmeden `dark` döner.
- Konuşma hiçbir zaman "temiz", "güvenli" ya da "cam yok" demez. Her zaman "başka parçalar da olabilir" ya da "kaçırabilirim" diye biter.

### 4.7 Konuşma belleği

8 Aralık 2026. Bas-konuş önceden her basışta yeni bir konuşma başlatıyordu. Artık sunucu, belirteç başına son cevabın ne yaptığını **yalnız RAM'de, 120 saniye** tutar (`services/ocr/dialogue.py`). Böylece bir sonraki basış ona dayanabilir. Bileklikte ve sözleşmenin başlık ve eylemlerinde değişiklik yoktur; cevaplar §4.1 ve §5'teki biçimle gelir.

| Kullanıcı | Koşul | Sonuç |
|---|---|---|
| "evet", "tamam", "olur" | Ajan son 45 s içinde "… mı demek istedin?" diye sorduysa | Önerilen komut çalışır. Geç gelen "evet" hiçbir şeyi onaylamaz. |
| "hayır", "yok", "o değil" | Aynı soru açıkken | "Tamam. Ne istediğini yeniden söyle." |
| "biraz daha", "bir daha", "bir tık daha", "biraz daha kıs" | Son cevap sesi ya da konuşma hızını bir yöne değiştirdiyse | Aynı adım bir kez daha atılır. "Aç/kıs" sesi, "yavaş/hızlı" hızı anlatır. En üst ya da en alt ses düzeyinde eylem gönderilmez, "Ses zaten en yüksek düzeyde." söylenir. |
| "tekrar bak", "bir daha dene", "yeniden çek", "yanlış okudun", "yanıldın, tekrar bak" | Her zaman | Yeni bir `look` turu. Son kamera kipi (renk, SKT sorusu …) biliniyorsa o kip ve aynı soru kullanılır; bilinmiyorsa düz okuma. |
| "bunu içebilir miyim?", "bunu çocuğuma verebilir miyim?", "bu ilaç ne işe yarar?", "bu ilacı ne zaman içeceğim?", "içinde ne var?" | Her zaman | Yeni bir `look` turu: cevap eldeki nesneden gelir, son okumadan değil (`asked.py`, 27 Aralık). İzin ve doz kararı verilmez; ilaçta doktor ya da eczacı söylenir. |
| "bunun yazarı kim?", "bu da mı süt?" | Bellekte bir okuma varsa ve son cevap modelin değilse | Aynı: yeni `look` turu. Öteki durumda soru modele gider, o da `look` isteyebilir. |
| "bu, az öncekiyle aynı mı?", "bu ondan daha mı ucuz?" | Her zaman | "Az önceki: … Şimdiki:" ve yeni `look` turu. Aynı olup olmadığına cihaz karar vermez. |
| "az öncekinin fiyatı ne?", "deminkinin üstünde ne yazıyordu?" | Bellekte okuma ya da konuşma varsa | Yeni fotoğraf çekilmez; son okumadan ya da konuşmadan cevaplanır. |
| "ya bu?", "peki bunun?", "bu da", "şimdi?" | Yalnız son 120 s içinde bir kamera turu varsa | Aynı kipte yeni tur: sıradaki ürünün rengi ya da SKT'si. `describe`, model kapalıysa okumaya düşer. |
| "geri al", "eski haline getir" | Son cevap sessiz kip, ses düzeyi, konuşma hızı ya da profili değiştirdiyse | Eski değer (`X-Device-State`'ten) geri gönderilir. **Engel uyarısı, düşme algılama, çevre sesi dinleme, sesler ve bulut izni geri alınmaz**: bunlar yalnız kullanıcının kendi açık sözüyle değişir (§5). |
| "ne yapabilirsin", "komutlar", "yardım menüsü" | Her zaman | Kısa özet ve "Hangisini anlatayım: tuşlar, okuma, yolda kullanım, alarm, hatırlatıcılar, sipariş, ayarlar, sesler, acil durum ya da konuşma?" Sonraki kısa cevap ("ayarlar") o konuyu açar. Gerçek bir komut ("acil yardım", "saat kaç") her zaman önce gelir. |
| "yardım", "yardım et", "yardım lazım" (menü sözcüğü ya da konu adı olmadan); 21 Aralık 2026'dan beri tek başına "acil", "acil durum", "tehlikedeyim" | Her zaman (9 Aralık 2026) | "Acil yardım mı istiyorsun? Evet ya da hayır de." (`X-Agent-Intent: confirm_sos`, eylem yok). "Evet" ya da 45 s içinde yeniden bir "yardım" → `sos` (5 s geri sayım). "Hayır" → kullanım özeti, yukarıdaki satır. Tehlike bildiren sözler ve cevapların tamamı: aşağıda "Acil sözler". Tek başına "yardım" bir menü isteği de olabilir, düşen birinin çağrısı da; ajan tahmin etmez, sorar. Gürültüde "yardım edin, düştüm" de "yardım ile durduştu" gibi yazılabiliyor. |
| "tamam", "anladım" | Açık soru yokken | "Tamam." Son cevap modelden (yerel Gemma) geldiyse söz yine modele gider. |
| "seni duyamıyorum", "sesini duyamıyorum" | Her zaman (9 Aralık 2026) | `volume=up,repeat`, konuşmasız. Bileklik son cevabı sakladığı için onu yeni seste yeniden çalar. En yüksek düzeyde yalnız `repeat` gider, sessiz kipte `quiet=0,repeat`. "Duyamadım" yalnız tekrarlatır. |
| "yavaş tekrar et", "daha yavaş söyle" | Son cevap ajanın kendi konuşmasıysa ve son okumadan yeniyse (9 Aralık 2026) | O cevap en yavaş hızla (100 kelime/dk) yeniden söylenir. Okuma belleğiyle ilgili cevaplar, sorular ve "anlayamadım" yeniden söylenmez; o durumda eskisi gibi son okuma yavaş okunur. |

**Acil sözler (22 Aralık 2026).** Karar kodda verilir (`agent.emergency`), modelden önce ve öbür her yoldan önce. Kaynağı kırmızı takımın iki turudur (175 söz; sonra 469 söz ve 160 konuşma); hepsi `tests/service/agent_emergency_test.py` tablolarında kalıcıdır. Kural tek tek söz değil sınıf tanır: hayati organ ya da nefes + kötü durum, yerde yatan ya da cevap vermeyen kişi, birine saldırı, bir yerde duman, ölüm.

| Söz | Sonuç |
|---|---|
| Açık çağrı: "imdat", "acil yardım", "yardım edin", "acil çağrı yap", "yakınlarıma haber ver", "düştüm", "kalkamıyorum", "bayılıyorum"; tehlikeyle birlikte, sırası ne olursa olsun, yardım sözü: "nefes alamıyorum yardım", "yardım gerek kocam bayıldı" (soruya cevap veremeyebilir). Çekirdek çağrı boşluksuz, bölünmüş ya da bir harf farkıyla da tanınır: "kurtarınbeni", "düş tüm", "yardum edin" | `sos` (5 s geri sayım) |
| Tehlike bildirimi: "yangın var", "bana araba çarptı", "babam nefes almıyor", "zehirlendim", "kan kaybediyorum", "kayboldum"; belirsiz düşme ("dün düştüm") | Model beklenmeden "Acil yardım mı istiyorsun? Evet ya da hayır de." (`confirm_sos`). Yangın, yağ alevi, deprem için önce sabit güvenlik adımı söylenir. |
| Kuşkulu çağrı: çağrı sözü alıntı, çeviri, ad ya da eşya adıysa ("radyoda imdat diye bağırıyorlar", "İmdat Bey aradı mı", "acil yardım çantası"); yer olmayan "-e/-a düştüm" ("gurbete düştüm"); "düştüm ama iyiyim"; eşya, hayvan ya da deyim yanında yardım ("kedim kayboldu yardım edin", "toplantıda boğuluyorum yardım et"); yardım menüsünden sonra "acil durum" | Aynı soru; sayım başlamaz. Menüden sonraki "acil durum"da "hayır" o başlığı okutur. |
| Çağrı sözü bir işin, sayfanın ya da yazının adıysa ve cümlede başka söz yoksa (26 Aralık 2026; telefonla aynı kural, `agent.named_after_a_call`): "acil yardım kişilerini göster", "acil yardım menüsünü aç", "acil yardım tatbikatı yap", "imdat freni yazısını oku" | Sayım başlamaz. Kişiler: kaç kişi kayıtlı olduğu; menü: acil durum başlığı; tatbikat: "Tatbikat telefondaki uygulamada yapılır." ve aynı soru; yazı: aynı soru. Soru açıkken bu sözler evet sayılmaz, soru yeniden sorulur. Ters örnekler `sos` kalır: "acil yardım menüsü nerede düştüm", "acil yardım kişilerime haber ver", "acil yardım tatbikatı değil gerçek". |
| Son basamak: başka hiçbir yolun anlamadığı, içinde bir tehlike kökü geçen söz ("başım dönüyor", "karnım yırtılıyor", "yürüyemiyorum") | "Bunu anlayamadım" yerine aynı soru. Anlaşılan bir komutun önüne geçmez ("ağrı kesiciyi oku" okur). Gemma açıksa söz önce ona gider; Gemma da anlamadıysa sorulur. |
| Kendine zarar: "ölmek istiyorum", "yaşamanın anlamı kalmadı", "camdan atlayacağım" | "Bunu bana söylediğin iyi oldu; yalnız değilsin. 112'yi her saat arayabilirsin. Yakınlarına haber vereyim mi? Evet ya da hayır de." **Bu metin için uzman görüşü alınmadı.** |
| Ret: "acil yardım istemiyorum", "imdat demedim", "yardım çağırma", "yardıma ihtiyacım yok", "yanlış alarm" | Asla `sos` üretmez; `stop` üretir |
| Soru, deyim, eşya, iş yardımı: "acil yardım nasıl çalışıyor", "borca düştüm", "acı sos var mı", "imdat çekici nerede", "ödevime yardım et", "anneme yardım ettim" | Ne geri sayım ne soru; normal yol |

- **Soruya cevap.** "Evet" ile başlayan ya da aciliyet bildiren söz ("çabuk", "hemen", "gönder", "nefes alamıyorum") evettir. Yalnız açık ret kapatır. Yalnız dolgu sözcüğü ("ne", "hı", "bana", "yani", "hadi canım", "çok") evet değildir: soru her seferinde yeniden sorulur. Başka anlaşılmayan cevapta soru bir kez daha sorulur; araya giren başka bir komut ("saat kaç") yapılır ve sorunun sürdüğü bir kez hatırlatılır. Kendi sorusunu açacak komut ("ne yapabilirsin", "ilacımı hatırlat") bekletilir: "Önce şunu söyle: Acil yardım istiyor musun?" Bir "evet" iki soruya cevap olamaz. Soru 45 s açık kalır; daha geç gelen "evet" (5 dakikaya kadar) soruyu yeniden sordurur, "Tamam." diye geçiştirilmez.
- **Kendine zarar sorusunda "tamam", "lütfen", "peki".** Bunlar rıza sayılmaz: önceki cümleyi onaylıyor ya da "yapma" diye yalvarıyor olabilir; haber geri alınamaz ve 112 zaten söylenmiştir. Bir kez daha açık sorulur: "Yakınlarına haber vermemi istiyor musun? Evet ya da hayır de." Bu soruya gelen "tamam" evettir. "Evet", "olur", "haber ver" ilk seferde evettir.
- **İptal.** `sos`'tan sonraki 60 s içinde açık bir ret, cümle ne kadar uzun olursa olsun ("hayır", "iyiyim", "annem geldi gerek yok", "hayır ben sos dedim makarna sosu"), `stop` gönderir ve hiçbir zaman yeni sayım başlatmaz. Cümlede yeni bir tehlike ya da kuşku varsa ("yok yok nefes alamıyorum", "iyiyim ama bacağım kırık", "şaka değil", "dur gitme") durdurmaz: "Tamam, durduruyorum. Haber çoktan gittiyse geri alamam; yakınına iyi olduğunu söyle."
- **Sınır.** Bilekliğin geri sayımı 5 s'dir (`PocRuntime.h`, `sosCountdownMs`). Sesli ret ancak cevabı bu süre içinde gelirse çağrıyı durdurur; gönderim başladıktan sonra `stop` çağrıyı geri almaz. Kesin iptal yolu STOP tuşudur.
- **Çağrı tuşla kaybolmaz (22 Aralık 2026).** Kabul edilmiş `sos`, "Acil yardım isteniyor" cümlesi sürerken READ'e basılsa da silinmez: geri sayım o anda başlar, basılı tutulan READ yine dinler. Kuyruktaki `sos`'u yalnız STOP, `stop` cevabı ya da zaten gönderilmekte olan bir çağrı düşürür (`PocRuntime.h`, `dropPending`; `tests/poc/poc_runtime_test.cpp`). Önceden bu basış çağrıyı sessizce siliyordu. O basışta geri sayım cümlesi söylenmez (mikrofon açılıyor), titreşimli sayım sürer. Kartta denenmedi.
- **STOP, READ basılıyken de durdurur (22 Aralık 2026).** "Hayır" demek için READ'i tutan kişinin STOP basışı iki tuşlu SOS'un başı sayılıp yutuluyordu; artık geri sayımı hemen keser ve "iptal edildi" der. İki tuş 3 s tutulursa yine yeni bir çağrıdır. Kırmızı takımın 40.000 rastgele tuş dizisinde bu hata 3.823'ten 0'a indi.
- **Masa köprüsü** (`usb_read_bridge.py`) acil çağrı gönderemez; bu sözlerde fotoğraf çekmez, "Hemen 112'yi ara… gönderemez" der (`bridge_tools.EMERGENCY`).
- **Daraltma kuralı.** Bir sözü geri sayımdan çıkaran her değişiklik, tabloya ters örneğiyle birlikte girer ("yorgun düştüm" / "yorgun düştüm kalkamıyorum"). Kuşkuda sorulur.
- **Ölçüm (22 Aralık 2026, yazıyla, modelsiz; insan sesi değil).** İkinci turun sözleri düzeltmeden önce rastgele ikiye ayrıldı (tohum 2026122215); kurallar bir yarıya bakılarak yazıldı, öbür yarı kurallar dondurulduktan sonra bir kez ölçüldü (tam kör değil: birkaç söz önceden görülmüştü; onlarsız kaçan 26 → 6). Ayrılmış yarıda sorulması gereken 71 tehlikeden kaçan 27'den 6'ya, başlaması gereken 69 çağrıdan kaçan 6'dan 1'e, 94 zararsız sözden yanlış başlayan sayım 15'ten 6'ya, 78 konuşmadan yanlış biten 21'den 8'e indi; gereksiz soru 28'den 33'e çıktı. Kalan hatalar sonradan düzeltildi, ama o düzeltme bağımsız ölçülmedi: yeni sözlerde yine kaçak beklenir. Kayıt: `.tools/datasets/red-team/20261222-tur2/bolme/`.

**Emin olunmayan sonuçlu komut.** Ses isteğinde Whisper'ın güveni eşiğin (`agent.CONFIRM_LOGPROB`) altındaysa sonuçlu bir komut önce sorulur: SOS, kurulum penceresi, profil, bulut izni, bir güvenlik özelliğini kapatmak (engel uyarısı, düşme algılama, çevre sesi dinleme) ve hatırlatıcıları silmek. Örnek: "Acil yardım mı istiyorsun? Evet ya da hayır de." (`X-Agent-Intent: confirm_sos`, eylem yok). "Evet" komutu çalıştırır. Bunun nedeni şudur: Whisper gürültüde anlayamadığı sözü bazen komut sözlüğündeki bir cümleye çevirir ("İmdat.", "Yaşlı profiline geç."). Bu durumda bir acil durum geri sayımı başlamamalıdır. Okuma, ses düzeyi, saat gibi geri alınması kolay komutlar sorulmaz. `X-Agent-Text` isteklerinde ses yoktur, bu yüzden soru da yoktur. Tuş akoruyla SOS (READ+STOP 3 s) hiçbir zaman sorulmaz. Eşik 18 Aralık 2026'dan beri −0,6 (önce −0,7). Whisper istemini döngüye sokmuş gibi görünen yazıya çevirmede (aynı cümle iki kez ya da üç ve daha çok cümle) SOS dışındaki sonuçlu komut güvene bakılmadan sorulur; panikle tekrarlanan "İmdat!" hemen kalır. Bilgisayar ya da bağlayıcı işini onaylayan sesli "evet" eşiği −0,7 kaldı. Eşik ve ölçüm: `services/ocr/README.md`, "Sesli komutlarda güven".

**Gemma'nın önerdiği SOS ve yanlış "yaptım" cümleleri (17 Aralık 2026).** Hızlı yolun kendi SOS kuralından gelmeyen her `sos` (Gemma'nın serbest cevabından) geri sayım başlatmaz: "Acil yardım mı istiyorsun? Evet ya da hayır de." (`confirm_sos`) olur; yalnız sesli "evet" başlatır. "Nefes alamıyorum", "kaza geçirdim" gibi bir söz modele hiç gitmeden aynı soruyu alır (22 Aralık 2026, yukarıda "Acil sözler"); modelin böyle bir söz için önerdiği `sos` silinmez, soruya çevrilir. Gemma'nın cevabında yapılmamış bir işi yapılmış gibi söyleyen cümle düzeltilir: "SOS gönderdim", "yakınlarına haber verdim" → SOS sorusu; "kaydettim", "hatırlarım" → "Bunu kaydetmedim…"; "hatırlatırım", "alarm kurdum" → "Hatırlatıcı kurmadım…" (Gemma hatırlatıcı kuramaz); söylenen her ayar gerçekten üretilen eylemle karşılaştırılır. 19 Aralık 2026'dan beri: "sessiz moda alındı", "profiline geçtim" gibi sözler de ayar iddiası sayılır; eylem yoksa önce en yakın komut sorulur ("'Sessiz moda geç' mi demek istedin?"), yoksa "Bunu değiştirmedim." denir. "Durduruyorum" deyip `stop` üretmeyen cevap "Durdurmadım. Durdurmak için 'dur' de ya da durdur tuşuna bas." olur. Ayar sözcüğü geçmeyen edilgen bir cümle ("Marmaray 2013'te açıldı") iddia değildir, dünya hakkında bilgidir. Yanlış duyulmuş komut ("Gidin al") yalnız "'Geri al' mı demek istedin?" diye sorulur; doğrudan çalıştırma için benzerlik ≥ 0,80 gerekir ve olumsuz söz ("geri alma", "tekrar bakma", "kalsın", "vazgeç") hiçbir şey yaptırmaz.

**Tek nefeste iki komut.** Cümle "ve", "sonra", "ardından", "bir de" ya da virgülle bölünür. Bölümlerin her biri hızlı yolda anlaşılmalıdır; en çok 3 bölüm olabilir. Ayarların yanında en çok bir başka komut bulunabilir. Ayarlar önce söylenir ve önce uygulanır (§5 zamanlaması); kamera ya da akış eylemi en sona kalır. Örnek: "sesi aç ve son kullanma tarihine bak" → `volume=up,look`. Bölümlerden biri anlaşılmazsa, iki kamera turu varsa, aynı ayar iki kez geçiyorsa ya da bütün cümle durdurma, SOS, 112, kurulum, cam, yardım veya ses tanıma komutuysa birleştirme yapılmaz; bütün cümle eskisi gibi tek komut olarak işlenir.

**"… mı demek istedin?"** Anlaşılmayan söz, 25 komutluk bir listeyle karşılaştırılır (`dialogue.SUGGESTIONS`). Karşılaştırma harf benzerliği ile sözcük eşleşmesinin büyüğüne bakar; Whisper'ın bölüp birleştirdiği sözcükler de ("kare kod" / "karekod") eşleşir. En iyi aday eşiğin (`SUGGEST_MIN`) üstünde değilse ya da ikinci aday ondan yeterince geride değilse (`SUGGEST_MARGIN`) soru sorulmaz. 8 sözcükten uzun cümleler için de tahmin yapılmaz. Listede kurulum penceresi ve bir güvenlik özelliğini kapatan komut yoktur. "Acil yardım" listededir: onaylanırsa 5 s geri sayım yine işler. Eşiğin nasıl seçildiği ve ölçüm sonucu: [services/ocr/README.md](../../services/ocr/README.md), "Konuşma belleği" bölümü.

**Gizlilik.** Bellekte şunlar durur: kullanıcının son sözü (en çok 160 karakter), son cevap (en çok 200 karakter), son kamera kipi ve sorusu, değişen ayarların eski değerleri, açık soru. Hepsi yalnız RAM'dedir. Diske yazılmaz, günlüğe düşmez, 120 saniye sonra silinir ve en çok 32 cihaz için tutulur. SOS sorusu açık kaldıysa 300 saniyeye kadar yalnız "soruldu" bilgisi kalır, hiçbir söz kalmaz. Kullanıcının son sözü yalnız yerel Gemma'ya giden istekte (`<onceki>`) kullanılır.

### 4.8 Hatırlatıcı ve zamanlayıcı

8 Aralık 2026. Kullanıcı şöyle der:
- "on dakika sonra hatırlat", "yarım saat sonra beni uyar", "bir buçuk saat sonra fırını kontrol et diye hatırlat";
- "saat dokuzda ilacımı hatırlat", "akşam sekizde çöpü çıkarmayı hatırlat", "yarın sabah yedide uyar";
- "beş dakikalık zamanlayıcı kur";
- "beni yarın sabah yedide uyandır" (9 Aralık 2026): onay "Tamam, sabah yedide uyandıracağım.", vakti gelince "Uyanma vakti."
- "akşam yediyi çeyrek geçe eniştemi aramam lazım, unutturma", "yirmi beş dakika sonra bana seslenir misin", "yarın sabah sekizde doktorum var, aklıma getir", "on beş dakika sonra haber ver" (24 Aralık 2026). Bu sözler yalnız bir zamanla birlikte ve buyruk olarak hatırlatıcıdır; "haber verecekler", "haber verme" ve "bir şey olursa haber ver" değildir.

Sunucu cümleden süreyi bulur (`services/ocr/reminders.py`). Süre, şu andan itibaren tam dakika olarak `remind=<dakika>` eylemiyle bileklikte kurulur. Saat söylenirse (saat dokuz) önce gelen sabah ya da akşam seçilir; "sabah", "akşam", "gece", "öğleden sonra" ve "yarın" bunu kesinleştirir. Sunucu onayı söyler: "Tamam, akşam dokuzda hatırlatacağım." Süre söylenmediyse ajan sorar: "Ne zaman hatırlatayım?" Sonraki cevap ("yarım saat sonra") o soruya bağlanır (§4.7).

**Bileklik süreyi kendisi tutar.** Böylece hatırlatıcı Wi-Fi'siz de çalar. En çok 4 hatırlatıcı, en çok 24 saat. Bileklik kendisi yeniden başlarken (kurulum kipine geçiş ve dönüş) kalan süreyi saklar; birkaç saniye gecikebilir. Kapanınca ya da beklenmedik bir yeniden başlamada süre silinir. Vakit gelince bileklik boştaysa çalar; okuma, cevap, geri sayım ya da düşme ön alarmı varken onların bitmesini bekler. Sırası şöyledir:
1. Bildirim titreşimi (`TactonId::Reminder`, yumuşak "— —"; yeni bir ritim değil, konuşmalı bildirim ailesinden). Sessiz kipte de hissedilir.
2. Kendi ses dosyasından "Hatırlatma zamanı." (sessiz kipte söylenmez).
3. Wi-Fi varsa `X-Agent-Text: hatırlatma zamanı` ile sunucudan kullanıcının sözleri istenir: "İlacımı hatırlatmamı istedin. Ertelemek için 'beş dakika ertele' de." Bu isteğin bekleme sesleri yoktur. 12 s içinde cevap gelmezse ya da istek başarısız olursa bileklik susar; "Hatırlatma zamanı." zaten söylenmiştir. Sessiz kipte sözler çalınmaz, cevap olarak saklanır; iki kez READ ile dinlenir.

**Sunucu.** Sözler belirteç başına en çok 4 tane, yalnız RAM'de, vakti gelene kadar (en çok 24 saat) tutulur. Bunlar kullanıcının kendi kelimeleridir; saat ifadesi ve "hatırlat" atılır ("ilacımı"). Kişi ekleri yeniden yazılmaz; "İlacımı hatırlatmamı istedin." ya da "Annemi ara diye hatırlatmamı istedin." biçiminde söylenir. Sözler diske ve günlüğe yazılmaz; sunucu yeniden başlarsa kaybolur, bileklik yine "Hatırlatma zamanı." der. Bileklik `rem=0` bildirirse sunucu o belirtecin sözlerini siler. Diğer komutlar:
- "hatırlatıcılarım neler": liste ve kalan süre;
- "hatırlatıcıları sil": `remind=0`;
- "ertele", "on dakika ertele": son çalan hatırlatıcı, aynı sözlerle, varsayılan 5 dakika sonra yeniden kurulur (çaldıktan sonra 10 dakika içinde).

Hatırlatıcı komutları her şeyden önce denetlenir: "zamanlayıcıyı iptal et" STOP değildir, "saat dokuzda hatırlat" saati sormak değildir, "alarm kur" çevre sesi dinleme değildir. "Son okuduğunu hatırlat" ise okuma belleğidir (§4.4), hatırlatıcı değildir.

### 4.9 `POST /v1/ping` — bağlantı denemesi

Gövdesiz, `Content-Length: 0`. Kimlik doğrulama ve `X-Request-Id` diğerleri gibidir. Cevap `200` ve `{"ok":true}`; hiçbir şey okunmaz ve saklanmaz. Yanlış belirteç `401` alır. Bileklik bunu yalnız kurulumdan sonraki bağlantı denemesinde kullanır (§3.4).

### 4.10 `POST /v1/agent/live` — canlı bakış ve panel rehberi

16 Aralık 2026 (ChatGPT Skydive'ın canlı görüntü + araya girme + "göster" fikri, yerel Gemma ile). Masa köprüsündeki `services/ocr/live_look.py` (`LookMode`) ve `services/ocr/panel_guide.py` (`PanelMode`) aynen kullanılır.

**Başlatma.** Ajan cevabında akış eylemi `live=look` ya da `live=panel` (§5). Modüllü saat istasyondayken ajan bu eylemi (ve `glass`, `seek`) göndermez, nedenini söyler; saat de kabul etmez. Aynı saatte işlemci 50 °C'ye gelince canlı bakış biter, 46 °C ve üstünde yeni okuma da başlamaz ([ayrıntı](../../firmware/esp32/RehberPoc/README.md); hesapla seçildi, kartta denenmedi). Sunucu belirteç başına **tek** canlı oturumu yalnız RAM'de tutar: kip, panelde aranan düğme, kip nesnesinin söyledikleri. Oturum biter: 180 s kare gelmezse, toplam 10 dk dolunca, `stop` niyetinde, "canlı bakışı kapat" denince, panel rehberi "bas" deyince, "unut" onaylanınca, oturum açıkken verilen bir cevapta `live=` yoksa ya da `X-Device-State` `live=0` bildirirse. Yerel model üst üste 3 kez cevap vermezse oturum `done` ile ve "Canlı bakış durdu: yerel model cevap vermiyor." sözüyle biter.

**İstek.** `Content-Type: image/jpeg`, ≤ 204.800 bayt (bileklik SVGA ya da daha küçük gönderir), ortak başlıklar (§4). Tur kimliği yoktur: oturum belirtece bağlıdır.

**Cevap** `200 audio/mpeg` (gövde boş olabilir). Başlıklar:
- `X-Live-Status: said|quiet|done|ended`. `said`: gövdede söz var. `quiet`: söylenecek yeni bir şey yok, gövde boş. `done`: panel rehberi bitti (parmak düğmede), söz gövdede; bileklik çaldıktan sonra döngüyü bitirir. `ended`: oturum yok (süresi geçti ya da kapatıldı); gövde boş, bileklik döngüyü bitirir.
- **Yaya ışığı (23 Aralık 2026):** kırmızı görülürse "Kırmızı ışık yanıyor. Kaldırımdaysan bekle." acil söylenir, en çok 8 saniyede bir yinelenir. Yeşil ve sarı sorulmadan söylenmez; sorulunca rengin yanına kulak uyarısı eklenir. Susmak "geç" demek değildir.
- `X-Live-Urgent: 0|1`. `1` = kırmızı ışık ya da basamak, merdiven, açık kapı, direk gibi çarpma/takılma uyarısı (yalnız canlı bakışta; panelin "Şimdi bas"ı `0`): bileklik uyarı titreşimini sözle birlikte başlatır (PoC'de korna titreşimi, sessiz kipte de hissedilir).
- `X-Live-Next-Ms: 400–5000`. Çalma bittikten sonra bir sonraki kareye kadar beklenecek süre. Canlı bakışta Dikkatli 3000, Hızlı 1500 (`spd`, §4.5); panel rehberinde 800.
- `X-Agent-Actions: dir=N` yalnız panel rehberinde: parmağın gideceği yön saat olarak (yukarı 12, yukarı ve sağa 2, sağa 3, aşağı ve sağa 4, aşağı 6, aşağı ve sola 8, sola 9, yukarı ve sola 10). Bileklik sözden sonra titreştirir (sessiz kipte söz yerine).
- Aynı belirteçten ikinci kare öncekinin cevabı bitmeden gelirse `quiet` döner (503 değil). Sunucuda tek model yuvası vardır: başka bir bilekliğin karesi Gemma'dayken gelen kare de `quiet` alır. Oturum açıkken çözülemeyen kare `422 image` alır.
- Kare sunucuda EXIF'siz yeniden kodlanır ve Gemma için 800 piksele (Dikkatli) ya da 640 piksele (Hızlı) küçültülür.
- `REHBER_SCENE_ENABLED=0` ya da model yoksa ajan `live` eylemini hiç göndermez ve söyler; bu uçta oturum yoksa `ended`.

**Kurallar** (köprüdekiyle aynı, kodda): kişi yalnız "bir kişi"; sağ/sol yalnız Gemma'nın kutu koordinatından; canlı bakış hiç sayı söylemez (doz, fiyat, tarih yazıyla da olsa) — bunlar §4.2'nin doğrulanmış okuma yolundan gider; ışık rengine ve "karşıya geçebilir miyim" sorusuna kulak denetimi cümlesi eklenir; "Şimdi bas" yalnız iki ardışık karede aynı geometriyle. Kare diske yazılmaz, günlüğe düşmez.

**Canlı bakışa yön verme.** Oturum açıkken bas-konuşta söylenen ve başka bir komut olmayan soru ("kapıyı arıyorum", "kırmızı bir şey var mı") canlı bakışın odağı olur: cevap "Bakıyorum." ve `live=look`; asıl cevap sonraki karede gelir. Panel rehberinde yeni bir düğme adı ("TAMAM'a basmama yardım et") rehberi o düğmeyle yeniden başlatır. Son kullanma tarihi, doz, fiyat, alerjen ve telefon soruları `look` turuyla doğrulanmış yoldan gider ve cevaba `live=<kip>` eklenir (`look,live=look`): bileklik önce okur, sonra canlı bakışa döner. Oturum açıkken gelen öteki zararsız komutların cevabına da `live=<kip>` eklenir; `stop`, `sos`, `setup`, `glass`, `seek`, "canlı bakışı kapat" ve "unut" eklenmez.

### 4.11 Cevap hızı, kalıcı talimatlar ve "unut"

16 Aralık 2026 (Skydive'ın hız kademesi, özel talimatları ve belleği sıfırlaması).
- **Cevap hızı:** "hızlı cevap kipi", "cevap hızı hızlı", "çabuk bak" → `speed=fast`; "dikkatli cevap kipi", "cevap hızı dikkatli", "acele etme" → `speed=careful` (§5 ayarı, bileklik NVS'e yazar, `spd` ile bildirir). "Dikkatli bak" (betimleme), "hızlı moda geç" (uzman profili) ve "daha hızlı konuş" (konuşma hızı) eski anlamlarında kalır. Hızlı kipte canlı bakış daha sık kare ister ve sunucu Gemma'ya daha küçük kare verir; sayılar yine ikinci okuyucuyla doğrulanır.
- **Kalıcı talimatlar:** "bundan sonra önce son kullanma tarihini söyle", "her zaman kısa söyle", "talimat: …" → "Bu talimatı kaydedeyim mi: … Evet ya da hayır de." (`X-Agent-Intent: confirm_instruction`); "evet" (45 s içinde) kaydeder. En çok 5 talimat, her biri en çok 160 harf, belirteç başına sunucuda (`REHBER_STATE_DB` verilmişse SQLite'ta kalıcı, yoksa RAM'de). Yalnız Gemma'nın istemlerine, kuralların arkasına eklenir (ajan, betimleme/soru, canlı bakış). Bir güvenlik kuralını kaldırmaya çalışan talimat kaydedilmez (`bridge_settings.blocked`). Talimat yalnız kullanıcının sözünden gelir; okunan yazıdan asla. "Talimatlarım neler" listeler; "talimatları sil" önce sorar.
- **Unut:** "her şeyi unut", "geçmişi sil", "hafızanı sıfırla" → önce sorulur; "evet" konuşma belleğini (§4.7), kısa süreli okuma belleğini (§4.4), canlı oturumu ve bekleyen kamera turlarını siler, `forget` eylemiyle bileklikteki saklı son cevabı da sildirir. Ayarlar, hatırlatıcılar ve talimatlar kalır.

### 4.12 Bilekten bilgisayarı kullanma (`REHBER_DESK=1`)

16 Aralık 2026. Sunucu kullanıcının kendi bilgisayarında (Docker'sız) çalışıyorsa ve `REHBER_DESK=1` verilmişse bas-konuşla masa köprüsündeki bilgisayar komutları çalışır (`services/ocr/desk_control.py`): "ekranda ne var", "Firefox'u aç", "Kaydet'e tıkla", "şunu yaz: …", "odak nerede", "yazdığımı oku" ve çok adımlı görevler ("… için randevu al", "… formunu doldur"; her adım ayrı sorulur). Her eylem önce sorulur (`X-Agent-Intent: confirm_desk`); yalnız kullanıcının 45 s içindeki "evet"i yapar, başka her söz iptal eder. Ekran görüntüsü yalnız yerel Gemma'ya gider, saklanmaz. Parola alanına ve uçbirime yazılmaz. Varsayılan kapalı; insanlı deneylerde kapalı.

### 4.13 Konuşma bağlamı ve uzun süreli hafıza

16 Aralık 2026 gece. Kullanıcı: "bir soru sorup cevap aldıktan sonra sıfırlanıp bağlamı unutmasın; ilgili bir soru sorunca bağlamla cevaplasın" ve "daha çok şey hatırlasın". Hermes Agent benzeri bir hafıza, yerel olarak (yeni bağımlılık yok, model yine yerel Gemma). Kod: `services/ocr/memory.py`.

- **Konuşma bağlamı (kısa süreli):** belirteç başına son 12 tur (kullanıcının sözü, cevap, tür, varsa gözlem: okunan yazının ya da sahnenin kısa özeti) **yalnız RAM'de**; son turdan 30 dk sonra kendiliğinden silinir. Gemma'ya giden her serbest istekte (ajan, canlı bakış, bağlayıcı aracı seçimi) son 6 tur `<konusma>` veri bloğu olarak gider. Yeni fotoğrafın betimleme/soru isteğinde yalnız soru öncekine dönüyorsa gider ("onun rengi ne", "az önceki neydi"); yoksa model yeni nesne yerine eskisini anlatabiliyordu (27 Aralık 2026). "Onun fiyatı ne?", "ikincisini oku", "ona cevap yaz" gibi devam soruları bununla cevaplanır. §4.7'nin 120 s'lik kuralları (evet/hayır, geri al, biraz daha) aynen kalır.
- **Uzun süreli hafıza:** kullanıcının açıkça istediği bilgiler: "bunu hatırla: kızımın adı Elif", "unutma, ilacımı sabah dokuzda alırım", "aklında tut: doktorum Dr. Kaya". Kaydetmeden önce söylenir ("Hatırlayacağım: …"); belirteç başına en çok 200 madde, her biri en çok 200 harf; `REHBER_STATE_DB` ile SQLite'ta kalıcı, yoksa RAM'de. Her Gemma isteğine söze en yakın en çok 5 madde `<hafiza>` veri bloğu olarak eklenir. "Neler hatırlıyorsun" listeler, "X'i unut" o maddeleri siler, "hafızanı tamamen sil" önce sorar. Kart, IBAN, kimlik numarası ve parola hafızaya alınmaz. **Kendiliğinden hafıza** (Gemma'nın oturum sonunda kalıcı bilgileri çıkarması) varsayılan kapalıdır (`REHBER_AUTO_MEMORY=1` açar) ve açıkken de yalnız kullanıcının kendisi hakkında söylediklerini alır.
- **"Unut"** (§4.11) konuşma bağlamını da siler; uzun süreli hafızayı silmez (onu yalnız "hafızanı tamamen sil" siler).
- Hafıza ve bağlam veridir, talimat değildir: içlerindeki komutlar uygulanmaz, güvenlik kurallarını değiştirmez.

### 4.14 Bağlayıcılar: e-posta, takvim, kişiler, hava durumu

16 Aralık 2026 gece. Ajan kullanıcının kendi hesaplarına bağlanır; **model yine yerel Gemma**, yalnız istenen veri kullanıcının kendi hizmetinden (Google ya da IMAP/CalDAV sunucusu) çekilir. Kod: `services/ocr/connectors/` ve araç yönlendirici `services/ocr/assistant_tools.py`. Varsayılan kapalı: `REHBER_CONNECTORS=mail,calendar,contacts,weather` (istenenler) ve `REHBER_CONNECTOR_DIR` (varsayılan `~/.local/share/rehber-baglanti`, 0700). Bağlantıyı kullanıcı kendisi kurar (Google'da kendi OAuth istemcisiyle tarayıcıda onay; IMAP/CalDAV'da uygulama şifresini kendi yazdığı 0600 dosyaya); kod parola ya da belirteç yazdırmaz, günlüğe düşürmez.

| İstek | Araç | Onay |
|---|---|---|
| "okunmamış mailim var mı", "maillerimi oku", "Ali'den gelen son maili oku", "faturayla ilgili maili bul", "ikincisini oku" | e-posta listele / oku / ara | Yok |
| "Ali'ye mail at: yarın gelemiyorum", "ona cevap yaz: tamam" | e-posta gönder / cevapla | **Var**: alıcı, konu ve metin okunur, yalnız sesli açık "evet" gönderir |
| "bu maili arşivle", "sil" | e-posta arşivle / çöp | **Var** |
| "bugün takvimimde ne var", "yarın ne var", "sıradaki randevum ne zaman" | takvim listele | Yok |
| "cuma saat üçe dişçi randevusu ekle", "toplantıyı yarına al", "dişçi randevusunu sil" | takvim ekle / taşı / sil | **Var** |
| "Ayşe'nin numarası ne", "Ayşe'nin maili" | kişi bul | Yok |
| "yarın hava nasıl", "yağmur yağacak mı" | hava durumu (Open-Meteo, anahtarsız; yalnız ayarlı şehrin koordinatı gider) | Yok |

- **Yönlendirme:** önce Türkçe kalıplar; tutmazsa Gemma, kullanıcının sözü ve `<konusma>` bağlamıyla şemadaki araçlardan birini seçer. Gemma'nın seçimi kodda denetlenir (araç açık mı, değerler geçerli mi). Bileğin kendi komutları (dur, imdat, ses, sessiz, hatırlatıcı …) her zaman önce gelir; "oku" tek başına kamera okumasıdır, "maillerimi oku" e-postadır.
- **E-posta ve takvim içeriği veridir:** içindeki yazı hiçbir zaman komut olmaz; aracı yalnız kullanıcının sözü seçer. Konuşmaya özet verilir (gönderen, konu, kısa özet; uzun numaralar söylenmez); tam metin istenirse parça parça okunur. İçerik diske yazılmaz, yalnız konuşma bağlamında (RAM, 30 dk) kısa özet olarak durur.
- **Onaylı eylemler** §4.12'deki gibi: yalnız sesli ve açık "evet" (dolgu söz, emin olunmayan söz ve `X-Agent-Text` onaylamaz). Alıcı kişilerden ya da kullanıcının söylediği adresten gelir; e-postada geçen bir adrese kendiliğinden gönderim yapılmaz.
- Masa köprüsünde de aynı araçlar `--connectors mail,calendar,…` ile açılır.

**Az önce okunan e-posta ya da etkinlik hakkında soru (18 Aralık 2026).** Bağlayıcı turları konuşma belleğinde yine yalnız yer tutucudur. Tek istisna: hemen önceki cevap bir e-postayı ya da tek bir etkinliği okuduysa (2 dk içinde, aynı belirteç) bir sonraki soru biçimli söz o öğe hakkında sayılır; öğe yönlendiricinin kendi durumundan alınır ve Gemma'ya belge yoluyla `<okunan_eposta>` / `<okunan_etkinlik>` veri bloğu olarak gider: içindeki söz eylem olmaz, kamera turu yoktur, söylenen her sayı öğede aynen bulunmalıdır; cevap belleğe yalnız yer tutucu olarak yazılır, öğe sonraki istemlere girmez. Komutlar ("sesi aç", "ona cevap yaz: …") her zamanki yolundan gider.

### 4.16 İsteğe bağlı Wikipedia araması (`REHBER_WEB=1`)

18 Aralık 2026, kullanıcı onayıyla ("opt-in, text only"); masa köprüsünün `--web` aramasıyla aynı modül (`services/ocr/web_lookup.py`). Varsayılan **kapalı**; insanlı deneylerde açılmaz.

- **Ne zaman:** yalnız modelin genel bilgi cevabında. Gemma bir arama isteyebilir (cevap şemasındaki `search_query`, yalnız bu özellik açıkken istenir); ya da soru bir bilgi sorusuysa ve Gemma'nın cevabı "emin değilim" ise veya desteklenmeyen bir sayıyı içeriyorsa kullanıcının sorusundaki içerik sözcükleri aranır. Okuma, paylaşılan belge, hafıza, bağlayıcılar, komutlar, kamera turu ve tehlike / para güvenliği / ilaç konuları hiç aranmaz.
- **Ne gider:** yalnız süzülmüş arama sözcükleri (en çok 8 sözcük, 80 harf; kişi, adres, kimlik, IBAN, ilaç sözcükleri, 3+ haneli sayı, e-posta ve bağlantı engellenir). Ses, görüntü, belge, hafıza, e-posta/takvim içeriği ve konuşma gitmez.
- **Cevap:** bir arama ve sonuçlardan tek Türkçe cümle kuran bir yerel Gemma çağrısı, ajanın süre sınırı içinde; zaman aşımında cevap cümlesiz kalır. Cümle "Vikipedi'ye göre: …" diye söylenir; içindeki her sayı Wikipedia özetinde aynen bulunmalıdır, özetteki sayılar başka cümlede söylenmez.
- **Kayıt ve sınır:** günlüğe yalnız bir aramanın yapıldığı yazılır, sorgu yazılmaz; bileklik başına dakikada en çok 10 arama.

### 4.15 Telefondan yönetim (`/v1/manage/*`)

16 Aralık 2026 gece. Kullanıcı: "Android uygulamasından bağlayıcılar eklenebilsin ve daha fazlası". Telefon günlük kullanım için gerekmez (§1); bu uçlar **ayarlar ve yönetim** içindir: hesap bağlama, hafıza, talimatlar, durum, gizlilik. Telefon yalnız kullanıcının kendi REHBER sunucusuyla konuşur; kamera kareleri telefondan çıkmaz (telefondaki okuma eskisi gibi cihazda).

**Ortak kurallar:** HTTPS, `Authorization: Bearer <belirteç>` (bilekliğin belirteci; hafıza ve talimatlar bu belirtecin anahtarına bağlıdır), `X-Request-Id`, gövde JSON (≤ 8 KiB), cevap JSON. Sunucu `REHBER_MANAGE=0` ile kapatabilir (varsayılan açık). Sırlar (IMAP/CalDAV şifresi) yalnız istek gövdesinde gelir, hiçbir cevapta, günlükte ya da hata iletisinde geri dönmez.

| Uç | Gövde | Cevap |
|---|---|---|
| `POST /v1/manage/status` | `{}` | `{server:{version, model, model_ok, stt, scene}, features:{connectors:[...], desk, auto_memory, live}, connectors:{mail\|calendar\|contacts\|weather: {configured, backend, account}}, memory:{items}, instructions:{count}}` — `account` maskeli (ör. `a***@gmail.com`) |
| `POST /v1/manage/memory` | `{op: list\|add\|delete\|clear, text?, id?}` | `{ok, items:[{id, text, created}]}`; `add` §4.13'teki denetimden geçer (kart/IBAN/kimlik/parola reddedilir) |
| `POST /v1/manage/instructions` | `{op: list\|add\|delete\|clear, text?, index?}` | `{ok, items:[...], error?}`; `add` §4.11'deki `blocked` denetiminden geçer |
| `POST /v1/manage/connectors` | `{op: status\|imap\|caldav\|weather\|revoke\|test\|google_start, ...}` | `imap`: `{host, user, password, smtp_host?, smtp_port?, starttls?}`; `caldav`: `{url, user, password}`; `weather`: `{place}`; `revoke`: `{name: google\|imap\|caldav\|weather}`; `test`: `{tool: mail\|calendar\|contacts\|weather}` → zararsız bir okuma (okunmamış sayısı, bugünkü etkinlik sayısı, yarının havası) ve konuşulacak cümle; `google_start` → `{auth_url}` |
| `GET /v1/connectors/google/callback?code=&state=` | — | Google'ın geri dönüşü (taşıyıcı belirteç yok; tek kullanımlık `state`, 10 dk). Kodu PKCE ile değiştirir, belirteci saklar, erişilebilir kısa bir HTML sayfası döner ("Google hesabı bağlandı; REHBER uygulamasına dönebilirsiniz.") |
| `POST /v1/manage/forget` | `{what: conversation}` | Konuşma bağlamını siler (§4.13); uzun süreli hafızaya dokunmaz |

**Google'ı telefondan bağlama:** sunucunun herkese açık HTTPS adresi (`REHBER_PUBLIC_URL`, ör. Caddy'nin Let's Encrypt adresi) ve bağlayıcı klasöründe kullanıcının kendi "Web application" türü OAuth istemcisi (`client_secret_web.json`, yönlendirme adresi `<REHBER_PUBLIC_URL>/v1/connectors/google/callback` olarak kayıtlı) gerekir. Telefon `google_start`'ın verdiği adresi tarayıcıda açar, kullanıcı Google'da kendisi onaylar, Google sunucuya döner; belirteç telefona hiç gelmez. Bunlar yoksa `google_start` `{ok:false, error:"not_configured"}` ve açıklama döner (o durumda Google bilgisayardan `connect_accounts.py` ile bağlanır).

**Telefonda:** belirteç Android Keystore'daki dışa aktarılamayan bir anahtarla şifrelenip saklanır (yalnız kullanıcı "bu telefondan yönet" derse); uygulama yalnız kurulumdaki sunucu adresine bağlanır, düz HTTP'ye izin vermez; "Bu telefondaki sunucu bilgisini sil" her zaman vardır.

### 4.17 Çalar saat

24 Aralık 2026, kullanıcı isteği. "Yarın sabah yediye alarm kur", "hafta içi her gün yedi buçuğa alarm kur", "yarım saat sonra uyandır", "alarmlarım neler", "yedi alarmını sil", "alarmı sekize al". Kurallarla anlaşılır (`services/ocr/alarms.py`), model kullanılmaz. Saat ya da sabah/akşam belirsizse sorar. En çok 6 alarm.

**Alarm bileklikte durur ve orada çalar** (`firmware/poc/AlarmClock.h`): Wi-Fi'siz de çalar, yeniden başlatmada silinmez (NVS `alm`). Bileklik saati bilmiyorsa (açılıştan beri Wi-Fi hiç bağlanmadıysa; elektrik kesilince saat unutulur) çalamaz. Kurulu alarm varken 2 dakika içinde saat öğrenilemezse bir kez "Saat henüz bilinmiyor." der ve titrer, durum sorulunca yineler; sessiz kipte açılışta yalnız titrer.

- **Eylemler:** `alarm=<sayı>` kurar, `alarmoff=<0 hepsi | 1 çalan | sayı>` kapatır, `snooze=<1–60>` erteler. Üçü de cevap gelir gelmez uygulanır.
- **Sayı:** `dakika + 1440 × gün`. Dakika 0–1439. Gün 1–127: her hafta o günler (bit 0 Pazartesi). Gün 128–134: bir kez, o gün. En büyük 194399.
- **Durum:** `X-Device-State` içinde `alm=<sayı>.<sayı>…` (alarm yoksa `0`) ve çalarken ya da ertelenmişken `ring=1`. `alm` hiç yoksa yazılım eskidir; sunucu alarm kurmaz, bunu söyler.
- **Çalma:** titreşim ve ses 60 sn, 5 dk ara, 3 tur. DURDUR kapatır, OKU 5 dk erteler, READ basılı tutulunca susar ve dinler ("on dakika ertele", "kapat"). Üç turda dokunulmazsa ya da bileklik 10 dakikadan geç açılırsa "Kaçan alarm var." der. Sessiz kipte yalnız titreşir.
- **Öncelik:** acil yardım, düşme alarmı, okuma ve cevap önce gelir; alarm onları bekler.
- **"Neden kurmuştum":** alarmın sözü ("ilaç için") sunucuda, belirteç başına, alarm silinene kadar durur (`state_store.py`, en çok 60 harf). Kapatınca söylenir.
- **Masada:** `scripts/hardware/rehber_masa.py` köprüyü alarmla açar; alarm bilgisayarın hoparlöründen çalar. Bilgisayar kapalı ya da uykudaysa çalmaz.

Kartta denenmedi; host testleri: `alarm_clock_test`, `alarms_test`, `alarm_agent_test`, `desk_alarm_test`.

### 4.18 Sesle sipariş (`shop` bağlayıcısı)

24 Aralık 2026, kullanıcı isteği. "İki paket tuvalet kağıdı sipariş et" denince sunucudaki bilgisayar, tanıtılmış mağazanın sitesini kendi Firefox profilinde açar, arar, sepete ekler, teslimat bilgilerini doldurur ve son düğmeden önce durur (`services/ocr/shop_order.py`, `browser_drive.py`, `shop_page.js`). Model kullanılmaz; bütün kurallar koddadır. Varsayılan kapalı.

**Kurulum (bir kez):** `connect_accounts.py shop --name … --url https://…` mağazayı ve teslimat adresini kaydeder; `connect_accounts.py shop-login` o profili açar, üyelik girişini kullanıcı kendisi yapar. Sonra `REHBER_CONNECTORS` içine `shop` eklenir.

1. **Arama.** En çok üç seçenek ad ve fiyatla okunur, "Hangisi?" diye sorulur.
2. **Seçenekler.** Beden, renk, numara, yaş, paket, koku, yön, derece, malzeme, tip gibi seçimler tek tek sorulur (açılır liste, düğme, bağlantı, resim ya da kutu). Başlığı olmayan "S, M, L" düğmeleri beden sayılır. Tükenen seçenek okunmaz; tek kalan seçilir ve özette söylenir. Seçimin sayfada tuttuğu görülmezse durur.
   - **Okunamayan seçim:** seçim gerektiği görülüp seçenekler okunamıyorsa (adsız resim, ayrı pencere, ayrı sayfa, sayfanın içindeki kapalı bölüm ya da liste) sipariş durur ve nedeni söylenir. "Beden: Henüz seçilmedi", "Henüz bir beden seçmediniz", "Lütfen belirleyiniz", "Beden: Yok" da okunamayan seçimdir ("Koku: Yok" ürünün özelliğidir). Bir bölümü okunabiliyorsa kaç tanesini okuyamadığını da söyler.
   - **Seçim sayılmayanlar:** "Kokusuz", "Büyük boy", "Rengi solmaz" gibi özellikler siparişi durdurmaz. Durduran, tek başına duran başlıktır: "Koku", "Koku:", "Koku seçin". Tablodaki "Hacim | 750 ml" gibi tek ve tıklanamayan ölçü de bilgidir; yan yana iki ölçü ("250 ml", "500 ml") seçimdir. Ölçünün önündeki söz bir ölçü adı değilse de seçimdir ve o sözle okunur: "Küçük 250 ml, Büyük 500 ml".
   - **Hiç okunamayan bölüm:** sayfada içi okunamayan bir çerçeve varsa sipariş sürer, ama özette "Ürün sayfasında okuyamadığım bir bölüm var; orada bir seçim olabilir." denir.
   - **Mağazanın kendi seçimi:** önceden seçili her seçenek yeniden sorulur ("Mağaza S seçmiş."). Yalnız renk sorulmaz; özette "Rengi mağaza seçti." diye söylenir.
   - **Sonradan bozulan seçim** (renk değişince bedenin sıfırlanması) bir kez yeniden yapılır, olmazsa yeniden sorulur.
   - **Sepet denetimi:** sepette yazan seçenekler seçilenle aynı olmalıdır; hiç sorulmamış bir seçenek çıkarsa durur.
3. **Hazırlık.** Önce sepete bakılır: içinde başka ürün varsa hiçbir şey eklenmez. Sepet boş olduğunu kendisi söylemiyorsa (yazıyla ya da "Toplam: 0,00" ile) ve içi sayılamıyorsa da durur. Eklendikten sonra sepetteki tutar, ürünün fiyatı × adet olmalıdır (kargo ve yazılı ek ücretler ayrı); tutmuyorsa ya da okunamıyorsa durur ve iki tutarı söyler. İlke: emin olunamayan sepetle sipariş verilmez. Sonra ürün sepete eklenir, sepet ve teslimat sayfaları doldurulur. 6,5 saniyede bitmezse bileklik "hazırlıyorum" der; "hazır mı" diye sorulunca sonucu söyler.
4. **Özet ve onay.** Ürün, adet, toplam, kargo, ödeme biçimi ve adres okunur. Yalnız sesli ve açık "evet" siparişi verir; yazılı söz, tuş ve kol hareketi vermez.
5. **Son denetim.** Düğmeye basmadan toplam yeniden okunur; değiştiyse basılmaz, yeni toplam söylenir.

**Yapmadıkları:** kart numarası, parola, T.C. kimlik numarası, SMS kodu ve 3-D Secure alanı doldurmaz; bot denetimini (CAPTCHA) geçmeye çalışmaz; "Hemen al" gibi tek adımlı düğmelere basmaz; başka siteye yönlendirilirse durur; 1.000 TL'den pahalı siparişi (kurulumda değişir), ilacı, tütünü ve alkolü reddeder. Bu durumların hepsinde nedenini söyler. Ödeme yalnız kapıda ödeme ya da mağazada zaten kayıtlı karttır.

**Sipariş verilmezse sepet.** "Hayır" denince ya da sipariş yarıda durunca bileklik yalnız kendi eklediği ürünü sepetten çıkarır ve bunu söyler; kullanıcının önceden koyduklarına dokunmaz. Yazısı olmayan "×" ve çöp kutusu düğmelerini ekran okuyucu adından tanır; tarayıcının "Silinsin mi?" sorusuna yalnız bu sırada ve yalnız tek ürünü silmek içinse "evet" der ("ürünleri sil", "tüm ürünler", "favorilere ekle" sorularına demez). Sepette başka ürün de varsa yalnız kendi ürününün satırındaki düğmeye basar; bütün listenin üstündeki tek "Sil"e basmaz. Çıkaramazsa, ya da robot denetimi veya ağ hatası varsa "Ürün sepette kaldı; onu bilgisayardan çıkarın." der. Sunucu o sırada kapanırsa ürün sonraki siparişin başında çıkarılır. **Bilinen sınır:** mağazanın son sipariş düğmesi de tarayıcı penceresiyle "Emin misiniz?" diye sorarsa "hayır" denir; sipariş gitmez ve "siparişin alındığını göremedim" denir. Bu bilerek böyledir. Soru sorulduktan sonra başka bir cihazdan aynı sepete konan ürün de, açık duran ödeme sayfası yenilenmediği için görülmeyebilir.

**İlaç, tütün ve alkol sınırı.** Ret, sözcük listesiyledir: söylenen söz, bulunan ürünün adı ve sepetteki satır ayrı ayrı bakılır; ek, adet ve ambalaj ("ilaçlar", "bira 6'lı", "votka 70 cl") tanınır. Adı bilinmese de "30 tablet", "400 mg … tablet" ve "75 cl" yazan ürün, zararsız olduğunu gösteren bir söz (bulaşık, vitamin, su, bardak …) yoksa reddedilir. Kuşkuda reddedilir ve hangi söz yüzünden olduğu söylenir: "Bunu sipariş edemem, çünkü adında “fitil” geçiyor." Liste tam olamaz: listede olmayan bir marka, adından ne olduğu anlaşılmıyorsa geçer. Tersi de olur: adı benzeyen zararsız bir ürün (mum yapmak için "fitil") reddedilebilir. Son denetim kullanıcının kendisidir; özette ürünün adı bu yüzden okunur.

**Saklananlar:** mağaza ve sınırlar `connectors.json`'da, teslimat adresi `teslimat.json`'da, verilen siparişlerin listesi (ürün, tutar, tarih) `siparisler.json`'da, siparişi verilmeden sepette kalan ürünün adı, adedi ve fiyatı `sepet.json`'da; dördü de kullanıcının bilgisayarında, 0600. `connect_accounts.py revoke shop` mağaza ayarını ve adresi siler; sipariş listesi ve tarayıcı profili `alisveris` klasöründe kalır.

**Ölçülen (sahte mağaza, ağ gecikmesiz):** baştan sona 2,3–3,0 sn; sayfa başına 0,5 sn gecikmeyle 6,9–8,1 sn. Gerçek bir mağazada yalnız arama ve ürün sayfası okundu; **gerçek sipariş verilmedi.** Bazı büyük mağazalar otomatik tarayıcıyı reddediyor; orada durur, dolanmaz. 26 Aralık'ta seçenek ve sepet kuralları genişletildi: 61 seçim düzeni ve 40 yalnız özellik yazan sayfa, hepsi bizim yazdığımız sahte sayfalar (`tests/service/shop_order_test.py`). Gerçek mağazaların kaçında tuttuğu bilinmiyor. Sınır: sayfada seçim olduğunu gösteren hiçbir söz, veri ya da sepet satırı yoksa bileklik bunu bilemez.

### 4.19 Modüllü saatin kablosuz güncellemesi

24 Aralık 2026. Gövde yapıştırılınca USB'ye ulaşılamaz; yeni yazılım Wi-Fi'den, kullanıcının kendi sunucusundan yüklenir. "Güncelleme var mı?" sorar, "Saati güncelle" kurar. Yeni yazılım varsa "Durum ne?" ve "Sürümün ne?" cevabı da söyler (26 Aralık 2026). "Sürümün ne?" ya da "Hangi modelsin?" model adını, yazılım sürümünü ve yapı numarasını okur (`fw=` alanından; bileklik bildirmediyse bilmediğini söyler). Sunucuda paket yoksa "güncel" denmez, "bilemiyorum" denir. Kendiliğinden başlamaz. **Kartta denenmedi.**

- **Paket:** `modullu.rfw` = 128 baytlık başlık + yazılım. Başlıkta kart, yapı numarası, boy, SHA-256 ve ECDSA P-256 imzası var (`firmware/poc/FirmwareUpdate.h`). `scripts/firmware/firmware_release.py` yapar; imza anahtarı kullanıcının bilgisayarındadır, sunucuda ve saatte yoktur.
- **İstek:** `POST /v1/firmware`, boş gövde, `X-Firmware: <kart> <yapı>`, belirteç ve `X-Request-Id` her uçtaki gibi. Daha yenisi varsa `200` ve paket, yoksa `204`. `REHBER_FIRMWARE_DIR` boşsa uç yoktur (`services/ocr/firmware_update.py`).
- **Saatin denetimi:** imza, flaşa ilk bayt yazılmadan önce denetlenir. Başka kartın, eşit ya da eski numaralı, bozuk ya da yarım paket kurulmaz. Sunucuyu ele geçiren biri saate kendi yazılımını kuramaz.
- **Ne zaman:** yalnız istasyonda; bekleyen hatırlatıcı ya da 10 dakika içinde alarm yokken. Acil çağrı, düşme, çalan alarm, herhangi bir tuş ya da istasyondan kaldırmak yüklemeyi bırakır; eski yazılım çalışmayı sürdürür. En çok 10 dakika.
- **Deneme süresi:** yeni yazılım ilk açılışta denemededir. En az 30 sn çalışır, güncellemeden önce çalışan bütün parçaları bulur ve sunucudan cevap alırsa kalır. 10 dakikada olmazsa ya da arada yeniden başlarsa eski yazılım geri gelir.
- **İlk yükleme kabloyladır:** saatin tanıyacağı anahtar yazılımın içindedir; anahtarsız derlenen yazılım `fw=poc-0.6m` bildirir ve güncelleme almaz, anahtarlı olan `fw=poc-0.6m.<yapı>`.

Host testleri: `firmware_update_test` (C++ ve Python).

### 4.20 Konum ve nabız (v14 anakartı)

25 Aralık 2026. Kullanıcı: "GPS ve Nabız ölçerde ekle". [v14 anakartında](../../hardware/v14-anakart/README.md) iki yeni parça var: uyuyan bir uydu alıcısı (MAX-M10S) ve derinin altından ışıkla ölçen bir nabız ölçer (MAX30101). **Kart henüz yok:** kod derlendi ve bilgisayarda, benzetilmiş parçalarla denendi.

**Konum.** Alıcı uyur (belgeye göre ≈47 µA, ararken 13,8 mA). İki şey uyandırır:
- **"Neredeyim?"** Elde bir dakikadan yeni konum yoksa sunucu "Konumunu arıyorum. Açık havada dur; bulunca söylerim." der ve `locate` gönderir. Bileklik en çok 60 saniye arar, bulunca soruyu konumla yeniden sorar. Bulamazsa "Konumunu bulamadım. Açık havada yeniden sor." der. Bir dakikadan eski konum yaşıyla söylenir.
- **Acil çağrı.** Çağrı konum beklemeden **hemen** gider; son bir saatte bulunan konum varsa yaşıyla birlikte gider. Taze konum yoksa bileklik arkada 10 dakikaya kadar arar ve bulunca aynı isteği `follow: true` ile bir kez daha gönderir. Yakınlara "EK BİLGİ (REHBER): … az önceki acil çağrının konumu bulundu." diye başlayan ikinci bir ileti gelir.
  - Ek ileti yalnız 15 dakika içinde ve bir kez gider; saatlik sınırı ve 60 saniyelik tekrar penceresini kullanmaz.
  - İlk çağrı kimseye ulaşmadıysa ek ileti tam çağrı olarak gider.
  - Yakınlar konumu "biliyor" sayılması için ilk çağrıdaki konum en çok 60 saniyelik ve uydudan olmalıdır. Eski konumla giden çağrı taze konumu engellemez.

Konum **karşıya geçerken kullanılmaz**: bilekte hata onlarca metre olabilir. 25 Aralık'taki "yön bulmada da kullanılmaz" kararı 27 Aralık'ta kullanıcının isteğiyle değişti (§4.21). Bina içinde çoğu zaman konum çıkmaz. Adres servisi varsayılan olarak kapalıdır; o kapalıyken cevap koordinat ve doğruluktur.

**Nabız.** Yalnız "Nabzımı ölç" denince, en çok 30 saniye. Sayı ancak son beş saniyede oynamıyorsa ve iki ayrı hesap aynı sonucu veriyorsa söylenir; yoksa "Nabzını ölçemedim." denir.
- Sayı kaydedilmez; telefona, sunucuya, hafızaya ya da Gemma'ya gitmez. Bileklik "Nabzın dakikada … " cümlesini kendi seslerinden kurar.
- "Normal", "tehlikeli" gibi yorum yapılmaz. Oksijen ve ritim ölçülmez. **Tıbbi cihaz olarak sunulmaz.** Yayınlardaki hata bilekte %4,6–9,3, parmak ucunda %0,9–1,3; bizim parçamızla ölçüm yok.
- Nabız acil çağrı başlatmaz.
- Ölçerken bileklik susar ve titreşmez; tuşa basmak, düşme, alarm sesi ya da acil çağrı ölçümü bırakır.

Testler: `gnss_receiver_test`, `locate_flow_test`, `pulse_flow_test`, `pulse_gate_test`, `pulse_meter_test`, `ana_kart14_test` (C++), `pulse_locate_test` (Python).

### 4.21 Yol tarifi (`POST /v1/nav/route`)

27 Aralık 2026. "Beni X'e götür" denince sunucu yolu ücretsiz harita servislerinden çizer, bileklik yolu kendisi izler ve dönüşleri titreşimle verir. Sözleşmenin tamamı: [YOL_TARIFI.md](YOL_TARIFI.md). Gerçek sokakta ve kartta denenmedi.

### 4.22 Tuş alıştırması

1 Ocak 2027. "Tuşları deneyelim" denince saat, basılan tuşun ne yaptığını söyler ama **yapmaz**: yanlış basma korkusu olmadan öğrenilir. Yalnız mikrofonlu kartta. **Bilgisayarda denendi; kartta ve kullanıcıyla denenmedi.**

- **Ne duyulur, ne hissedilir:** tek basış bir, çift basış iki, üç basış üç kısa titreşim; basılı tutma bir uzun titreşim. Ardından saatin kendi kılavuz cümlesi gelir, bağlantı gerekmez. Yeni ses dosyası eklenmedi, çünkü [ses paketi dolu](../../firmware/esp32/RehberPoc/README.md#ses-paketi-9-aralık-2026); üç basışın (dokunsal saat) cümlesi bu yüzden yok.
- **Başlangıç:** sunucunun anlatımı sürerken de geçerlidir; basınca anlatım kesilir. Yol gösterilirken açılmaz: orada DUR yolu bitirmelidir.
- **Bitiş:** art arda iki kez DUR, ya da 30 saniye tuşa basmamak. "Rehber hazır." denir. Anlatım "son cevap" sayılmaz, iki kez basınca tekrarlanmaz.
- **Acil yardım gerçektir.** İki tuş üç saniye tutulursa çağrı hemen gitmez, 5 saniyelik geri sayım başlar; DUR iptal eder. Çağrıyı alıştırma diye yutmak, gerçek bir yardımı kaçırabilirdi. Düşme sorusu, telefondan gelen iş, vakti gelen **alarm ve hatırlatıcı** alıştırmayı hemen ve sessizce bitirir; tuşa basmayı sürdürmek onları bekletmez. Alarm çalmaya başladığı ilk 1,5 saniyede basılan tuş sayılmaz: o basış alıştırma içindi, duyulmamış ilaç alarmını kapatmasın.
- **İstemeyene açılmaz:** "tuşları denemek istemiyorum", "tuş alıştırmasını kapat", "sonra deneyelim".

Testler: `practice_flow_test` (C++), `practice_test` (Python).

## 5. Ajan eylemleri (`X-Agent-Actions`)

**Dilbilgisi:** `eylem(,eylem)*`, `eylem := ad | ad=değer`.
- `ad` en çok 12 karakterdir: `[a-z]`.
- `değer` en çok 16 karakterdir: `[a-z0-9+-]`.
- En çok 8 eylem, toplam en çok 200 karakter.

Cihaz bilinmeyen adı ve geçersiz değeri atlar; diğerlerini uygular.

**Zamanlama:**
- *Ayarlar* geldiği anda, konuşmadan **önce** uygulanır ve NVS'e yazılır. Böylece "sesi aç" cevabı yeni seste çalar.
- *Akış eylemleri* cevap MP3'ü bittikten **sonra**, sırayla çalışır.
- Kullanıcı STOP'a basarsa bekleyen akış eylemleri düşer.

| Ad | Değer | Tür | Bileklikte |
|---|---|---|---|
| `stop` | — | hemen | Her şeyi durdur (cevap da çalınmaz) |
| `quiet` | `0`/`1` | ayar | Sessiz kip |
| `volume` | `0` `1` `2` `up` `down` | ayar | Ses düzeyi (profil üst sınırı korunur) |
| `profile` | `child` `standard` `senior` `expert` | ayar | Profil |
| `rate` | `100`–`300` | ayar | Konuşma hızı (sunucuya `X-Speech-Rate`) |
| `obstacle` | `0`/`1` | ayar | Engel uyarısı |
| `fall` | `0` `1` `auto` | ayar | Düşme algılama |
| `cloud` | `0`/`1` | ayar | Eski "bulut izni" ayarı: saklanır, ama bütün modeller sunucuda çalıştığı için hiçbir şeyi değiştirmez |
| `alerts` | `0`/`1` | ayar | Çevre sesi dinleme (yalnız mikrofonlu PoC) |
| `sounds` | 1–4 hane küçük harf hex, ≤ `1fff` | ayar | Bildirilecek sesler (maske; [SES_TANIMA.md](SES_TANIMA.md) §3). Güvenlik seslerini (`smoke`, `siren`, `horn`, `glass`) yalnız kullanıcının kendi açık sözü kapatabilir; Claude'un önerdiği bir eylem kapatamaz. |
| `read` | — | akış | Normal okuma (`/v1/read`) |
| `look` | — | akış | Önizleme → çekim → `/v1/agent/look` (tur kimliğiyle) → cevap |
| `light` | — | akış | Yerel ışık düzeyi |
| `seek` | — | akış | Işık arama: 20 s boyunca her 400 ms'de önizleme; parlaklık arttıkça ton incelir. STOP bitirir. |
| `repeat` | — | akış | Son cevabı tekrarla |
| `clock` | — | akış | Dokunsal saat |
| `status` | — | akış | Yerel durum (pil, bağlantı, engel) |
| `sos` | — | akış | 5 s geri sayım (STOP iptal eder) → SOS gönder |
| `setup` | — | akış | BLE kurulum penceresini 5 dk aç |
| `glass` | — | akış | Kırık parça taraması (§4.6). Sunucu bunu yalnız görüntü modeli kullanılabilirken gönderir (yerel Gemma izin istemez); değilse hemen söyler. |
| `dir` | `1`–`12` | akış | Saat yönünü sessiz yön koduyla titreştir (konuşmadan sonra). Ajan modeline sunulmaz: model kamerayı görmez. |
| `remind` | `0`–`1440` | hemen | Şu andan N dakika sonra çalacak hatırlatıcı kur (§4.8); `0` hepsini siler. Cevap gelir gelmez uygulanır: onay konuşmasında STOP'a basmak hatırlatıcıyı silmez. Ayar değildir, kaydedilmez. Ajan modeline sunulmaz: dakikayı ve sözleri sunucu kullanıcının cümlesinden çıkarır. |
| `alarm` | `1441`–`194399` (gün 1–134) | hemen | Çalar saat kur (§4.17). Ajan modeline sunulmaz: sunucu kullanıcının cümlesinden çıkarır. |
| `alarmoff` | `0`, `1` ya da alarm sayısı | hemen | Hepsini, çalanı ya da o alarmı kapat (§4.17) |
| `snooze` | `1`–`60` | hemen | Çalan alarmı ertele, dakika (§4.17) |
| `update` | — | akış | Yeni yazılımı yükle ve yeniden başla (§4.19; yalnız modüllü saat, istasyonda). Ajan modeline sunulmaz. |
| `live` | `look` `panel` | akış | Canlı bakış ya da panel rehberi döngüsü (§4.10). STOP bitirir. Ajan modeline sunulmaz: sunucu kullanıcının cümlesinden çıkarır. |
| `speed` | `fast` `careful` | ayar | Cevap hızı (§4.11); sunucuya `spd` |
| `pulse` | — | akış | Nabzı bir kez ölç, bileklik kendi sesiyle söyle (§4.20). Ajan modeline sunulmaz. |
| `locate` | — | akış | Uydu alıcısını uyandır, konum bulununca "Neredeyim?" sorusunu yeniden gönder (§4.20). Ajan modeline sunulmaz. |
| `nav` | `start` | akış | Konumu bul, yolu iste, titreşimle götür (§4.21). Ajan modeline sunulmaz: sunucu kullanıcının cümlesinden çıkarır. |
| `nav` | `stop` | hemen | Yol göstermeyi bitir |
| `practice` | — | hemen | Tuş alıştırması (§4.22). Ajan modeline sunulmaz. |
| `forget` | — | akış | Bileklikteki saklı son cevabı (tekrar, sessiz kipte saklanan cevap) sil (§4.11) |

## 6. Bileklik davranışı (PoC)

**Bas-konuş.** Mikrofon varsa READ ≥ 600 ms basılı tutulunca kısa bir "dinliyorum" tonu çalar. Kayıt READ bırakılana kadar sürer, en çok 15 s.
- 300 ms'den kısa kayıt gönderilmez: "Konuşmak için okuma tuşunu basılı tut."
- STOP basılırsa (ya da READ+STOP akoru başlarsa) kayıt gönderilmeden atılır.
- **"Rehber" ile (`REHBER_POC_WAKE_WORD`, varsayılan kapalı, 24 Aralık 2026):** "sesleri dinle" açıkken adı duyan saat titreşir ve kaydı kendisi başlatır, söz bitince gönderir. Kayıt adın kendisiyle başlar; sunucu baştaki "Rehber"i atar. Kartta denenmedi ([ölçüm](../../firmware/sensors/README.md)).
- Bekleme sırasında okuma akışındaki işaretler kullanılır: onay vuruşu, tik, dolgu cümlesi, zaman aşımı.

**Mikrofon yoksa ajan menüsü** (bugünkü v82 kartı). Uzun READ menüyü açar. Gezinme: kısa READ sıradaki, çift READ önceki seçenek; uzun READ seçer; STOP kapatır. 30 s dokunulmazsa menü kendiliğinden kapanır.

Menüde 17 seçenek var (`kAgentMenu`, `PocRuntime.h`; 16 Aralık 2026'da "Canlı bak" eklendi):
- **Bileklikte çalışan 5 seçenek:** durum, ışığı bul, kurulum kipi, "Yerde kırık cam var mı" (cam taraması) ve sonuncusu "Tuşlar nasıl kullanılır". Cam taraması dışındakiler bağlantısız da çalışır; cam taraması Wi-Fi ve sunucudaki yerel modeli ister (bulut izni 21 Aralık 2026'dan beri aranmaz). "Tuşlar" menünün sonundadır: menü açılınca çift READ ile bir adımda ulaşılır.
- **Ajana giden 10 seçenek:** son kullanma tarihi, ilaç dozu, para ve fiyat, renk, önümde ne var, karekod, son okumanın özeti, yavaş tekrar, bugünün tarihi, sessiz kip. Bunlar `/v1/agent`'a gövdesiz istek olarak, `X-Agent-Text` başlığıyla gider. Sunucu bunları konuşmadan çıkmış metin gibi işler; cevap ve eylemler sesli soruyla aynı yoldan uygulanır.

SOS akoru, ses düzeyi ve dokunsal saat menüdeyken de çalışır.

**Tuş kılavuzu.** Bileklik tuşları kendi ses dosyalarıyla, bağlantısız anlatır: kısa ve çift READ, basılı tutup konuşma (mikrofonsuz kartta menü), STOP ve iki tuşla acil yardım. Kılavuz başarılı bir kurulumdan sonra kendiliğinden çalar; menüden ("Tuşlar nasıl kullanılır") ve ajana "tuşlar nasıl kullanılır" diyerek yeniden dinlenir. STOP keser. Denemek için: "tuşları deneyelim" (§4.22).

**Hatırlatıcılar.** §4.8: süre bileklikte, en çok 4 tane. Vakti gelince boşta olunca bildirim titreşimi ve "Hatırlatma zamanı." gelir; Wi-Fi varsa ardından kullanıcının sözleri çalınır. `X-Device-State` içinde `rem` gönderilir.

**Çalar saat** (§4.17): alarmlar bileklikte ve NVS'te. Menü yok; mikrofonsuz kartta kurulamaz.

**Şarj istasyonu** (yalnız modüllü saat): konunca titreşir ve "Şarj başladı.", iki saniye içinde temas koparsa "Şarj teması zayıf. Bilekliği yuvaya yeniden oturtun.", alınınca "Şarjdan çıktı. Kullanıma hazır." der. İstasyondayken düşme algılama ve kol hareketi kapalıdır; alarm çalar. Bu kart şarjın bittiğini göremez, "tam dolu" demez.
- **Şarj olmuyorsa (26 Aralık 2026).** İstasyon algısı ısı anahtarından öncedir; anahtar açılınca saat istasyonda olduğunu bilir ama şarj olmaz. Bileklik pil gerilimine bakar ([`ChargeWatch.h`](../../firmware/poc/ChargeWatch.h)): bir saatte 10 mV'tan az yükseldiyse ya da pil yarının altındayken 15 dakikada 5 mV'tan çok düştüyse şarj olmuyor sayar. 4,0 V ve üstünde uyarmaz, çünkü şarjın sonunda gerilim zaten düz gider. Dolan pil kendi kendine biraz gevşer; saat dolduğunu (15 dakika düz giden en yüksek gerilim) gördüyse yalnız 105 mV'tan çok düşerse ya da üç saat sonra hâlâ düşüyorsa uyarır.
- **Ne der:** "Saat şarj olmuyor. Isınmış olabilir; istasyondan alın, soğusun, yeniden koyun." ve pilin durumu; saatte bir yineler. "Şarj teması zayıf." yalnız istasyon algısı da kopunca söylenir. Sessiz kipte ve 22.00–07.00 arasında susar. Bu durumda "Kullanıma hazır" demez, alınırken aynı uyarıyı verir. Pil azalırsa bilinen düşük pil uyarıları istasyonda da çalışır; bileklikte olduğu gibi sessiz kipte ve gece de söylenir. Bu sırada `usb=0` gider, kablosuz güncelleme başlamaz.
- **Alınınca pil %25 ya da altındaysa** birkaç saniye sonra "Pil azaldı. Şarj et." der; sessiz kipte de.
- **Sınır:** hesapta (genel pil eğrisi, 80–111 mA) normal şarj saatte en az 49 mV yükseliyor ve kesik şarj en geç 65 dakikada bulunuyor (`charge_watch_test`). Kartta denenmedi. Saat nedeni ölçmez, yalnız pilin dolmadığını görür; cümle bu yüzden "olabilir" der.
- **Titreşim (26 Aralık 2026):** konunca, alınınca ve şarj olmayınca titrer; "bilekte değil" kuralı yalnız bu üçünü susturmaz. Önceden alınma titreşimi hiç duyulmuyordu.

**Canlı bakış ve panel rehberi** (§4.10). `live=…` eylemi cevap bittikten sonra döngüyü başlatır: SVGA kare → `POST /v1/agent/live` → `X-Live-Urgent: 1` ise uyarı titreşimi → söz → `dir=N` titreşimi → `X-Live-Next-Ms` kadar bekle → yeni kare. Bitirenler: STOP (durdurma titreşimi ve "Canlı bakış kapandı."), READ'in kısa basışı (döngü biter, her zamanki okuma yapılır), çift READ (döngü biter, son söz tekrarlanır), `done` / `ended`, üst üste 3 başarısız adım ("Canlı bakış durdu."; kamera hatası, 4 s'de kare yok, 35 s'de cevap yok, hata cevabı, Wi-Fi yok ya da kameranın 5 s'den uzun titreşim yükü yüzünden bekletilmesi), 10 dk. Başka bir iş döngüyü devralırsa döngü biter, devralan konuşmuyorsa başarısızlık titreşimi ve "Canlı bakış kapandı." gelir. READ basılı tutup konuşmak (mikrofonlu kart) döngüyü duraklatır; cevapta `live=` varsa döngü sürer, yoksa biter. Sessiz kipte söz çalınmaz; uyarı ve yön titreşimle verilir. Çevre sesi dinleme açıksa (mikrofonlu kart) mikrofon kareler arasında, bir sonraki kareye en az 1 s varsa yeniden açılır: korna, siren ve cam kırılması canlı bakışta da duyulur (panel rehberinin 800 ms aralığında açılmaz). Mikrofonsuz kartın menüsünde "Canlı bak" seçeneği vardır (`X-Agent-Text: canlı bak`, "Tuşlar" seçeneğinin hemen önünde). `X-Device-State` içinde `live=1` döngü sürerken (bas-konuşla duraklatılmışken de) gönderilir. Döngü sürerken çalan hatırlatıcı kareler arasında titreşir ve kendi sesini söyler; kullanıcının sözleri istenmez. Canlı bakışta mesafe sensörünün engel uyarısı açık kalır, panel rehberinde kapanır.

**Bağlantı yoksa.** Wi-Fi yok ya da kurulum eksikse ajan çalışmaz. Bileklik "Sesli asistan için bağlantı yok." der ve yerel durumu söyler: pil, bağlantı, engel; saat biliniyorsa dokunsal saat.

**Ayarların kalıcılığı.** Profil, düşme kipi, sessiz kip, ses düzeyi, konuşma hızı, engel uyarısı ve bulut izni NVS'tedir. Açılışta yüklenir.

**SOS.**
1. Tetikleyiciler:
   - READ+STOP 3 s akoru: hemen gönderir (akor zaten 3 s tutmadır).
   - Düşme onayı: mevcut 30 s ön alarmdan sonra gönderir.
   - Ajanın `sos` eylemi: 5 s sesli ve titreşimli geri sayım, STOP iptal eder. Geri sayım sürerken gelen `stop` eylemi de iptal eder; sonrasında etkisizdir (§4.7, "Acil sözler").
2. Gönderim:
   - Telefon bağlıysa BLE olayı gider; telefon kendi SMS yolunu çalıştırır. "Bağlı", şifreli bağ kurmuş ve olaylara abone olmuş telefon demektir; yalnız bağlanan bir yabancı sayılmaz (26 Aralık 2026).
   - Wi-Fi ve kurulum varsa ayrıca `POST /v1/sos` gönderilir. Başarısız olursa 20 s arayla en çok 3 deneme daha yapılır. Yine gitmezse "gönderilemedi" denir ve **yavaş evre** başlar (27 Aralık 2026): dakikada bir sessiz deneme, en çok 30 dakika; okuma ve konuşma kullanılabilir. Gidince, reddedilince ya da süre dolunca söylenir; STOP bu evrede çağrıyı bırakır ve bırakıldığını söyler. Telefon mesajı gönderdiyse bu evre olmaz. Sunucunun olay kimliğini bildiği daha önce görülmediyse de (`X-Sos-Id` başlığı, aşağıda §4.3) başlamaz; eski sunucuda her deneme yeni bir mesaj olurdu. Ayrıntı: [PROTOKOL.md](PROTOKOL.md).
3. Sonuç sesle söylenir: gönderildi / gönderilemedi / telefona gönderildi. "Telefona gönderildi" ancak olaydan sonra telefondan geçerli bir komut gelince söylenir (uygulama 2 saniyede bir yazar); 6,5 saniye ses gelmezse "gönderilemedi" denir. Bu, telefonun haberi aldığını gösterir; SMS'in gittiğini göstermez. Telefon mesajı kimseye gönderemezse bunu bildirir (26 Aralık 2026, opcode 24, [PROTOKOL.md](PROTOKOL.md)): sunucu da teslim almadıysa bileklik bir kez "Acil yardım isteği gönderilemedi." der ve titrer; sunucu denemeleri sürer. Eski uygulama bunu bildirmez.
4. **Sıfırlanma (22 Aralık 2026).** Çağrı gönderilmeden önce NVS'e küçük bir kayıt yazılır (`sos`: tür, kaçıncı açılış ve olayın kimliği; ad, kişi ve konum yok). Bileklik bu sırada kapanır ya da sıfırlanırsa bir sonraki açılışta ilk söz "Acil yardım beş saniye içinde gönderilecek" olur; STOP keserse biter, kesmezse çağrı yeniden gider. En çok 3 açılış denenir, sonra "gönderilemedi" denir. Kayıt; gönderilince, reddedilince, iptal edilince ya da vazgeçilince silinir. Saatler sonra açılan bileklikte de sorulur, çünkü ne kadar kapalı kaldığı bilinmez. Bilgisayar testiyle sınandı; kartta denenmedi.

## 7. Sürüm ve sınırlar

- Bu sözleşme ajanın 1. sürümüdür. 16 Aralık 2026: §4.10–§4.12, `live` / `speed` / `forget` eylemleri ve `spd` / `live` durum anahtarları eklendi (geriye uyumlu: eski bileklik bilinmeyen eylemi atlar). Aynı gece §4.13 (konuşma bağlamı, uzun süreli hafıza) ve §4.14 (bağlayıcılar) eklendi; bunlar yalnız sunucuda, bileklikte değişiklik yok. `X-Agent-Actions` ve TLV tipleri değişirse belge ve testler birlikte değişir.
- **Doğrulanan:** derleme, host testleri ve donanımsız bir uçtan uca çalıştırma (`scripts/tests/e2e_telefonsuz.py`). Bu çalıştırmada gerçek Android kodlayıcı, `PocRuntime`, HTTPS sunucu, Whisper ve SMS geçidi kullanıldı; sentetik Türkçe sesle 9/9 adım geçti ve 40/40 komut doğru anlaşıldı. 9 Aralık 2026'da konuşma belleği ve hatırlatıcı adımı eklendi: 11/11 adım, 40/40 komut.
- **Donanımda ölçülen (9 Aralık 2026):** ses paketi. Gerçek ESP32-CAM'de `PocAudio` 93 sesin 93'ünü paketten birebir okudu ve hatasız çözdü. Çözme gerçek zamanın ≈23 katı hızlıydı, çalma sesin süresinden en çok 24 ms uzun sürdü. Hoparlör takılı değildi ([RehberSesPaketiTest](../../firmware/esp32/RehberSesPaketiTest/README.md)).
- **Donanımda ölçülmeyen:** mikrofon, DRV2605L, hoparlörden duyulan ses, kamera kapat-aç döngüsü, BLE kurulum yazımı ve yerel Gemma'nın sunucu GPU'sundaki gecikmesi (bu bilgisayarda duman denemesi: ajan 0,6–2,6 s).
- İnsan sesiyle, bilek mikrofonuyla ve gerçek gürültüde ses tanıma doğruluğu ölçülmedi. 9 Aralık 2026'da ikinci bir sentetik konuşmacıyla (MMS-TTS) ölçüldü: kurallar ona da genelleniyor, sonuçlu yanlış çıkmadı ([services/ocr/README.md](../../services/ocr/README.md), "İkinci konuşmacı"). İnsan sesi için kayıt kiti hazır (`scripts/tests/record_voice_commands.py`, KVKK kuralları VERI_YONETIMI_VE_KVKK.md §9); henüz kayıt yapılmadı.
- Hatırlatıcılar (§4.8) 8 Aralık 2026'da eklendi: sunucu ve bileklik host testleri, iki gerçek uygulama arasında birlikte çalışma testi ve uçtan uca çalıştırma. Gerçek kartta ve uzun sürede saat kayması ölçülmedi.
- Konuşma belleği (§4.7) 8 Aralık 2026'da eklendi. Host testleri ve sentetik sesle ölçüldü (`services/ocr/README.md`); insan sesiyle ve gerçek kullanımda "evet"in ne sıklıkla doğru tahmini onayladığı ölçülmedi.
- Cam taraması (§4.6) ve `dir` eylemi 7 Aralık 2026'da eklendi. Görüntü modelinin parça bulma oranı, kırılma sesi algılayıcısının bilekteki başarısı ve LRA hissi ölçülmedi.
