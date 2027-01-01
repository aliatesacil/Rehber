# OCR ve görsel soru-cevap servisi

Sınırlı boyutta JPEG alır, ön-kontrol ve düşük ışık iyileştirmesi yapar, soru niyetine göre doğrudan Türkçe cevap (veya 16 kHz mono MP3) döndürür. Açık uçlu sorular ("Önümde ne var?", "Hangi otobüs?") için yerel görsel modele (**Gemma 4 E4B, Ollama üzerinden**) başvurur; bu cevaptaki kritik sayılar yerel OCR ile çift okunarak doğrulanır. 11 Aralık 2026'dan beri bilekliğin bütün model işleri (sahne anlatımı, ajanın serbest soruları, kırık cam taraması) Gemma ile yapılır; Claude/Opus kullanılmaz (kullanıcı kararı). Üretimde Caddy arkasında HTTPS ile çalışır.

## Bileşenler

| Dosya | Görev |
|---|---|
| `app.py` | WSGI uygulaması; `/v1/read`, `/v1/read/stream`, `/v1/ask`, `/v1/ask/stream`, `/v1/preflight`, `/v1/light`, `/v1/color`, `/v1/describe`; ön-kontrol, düşük ışık/parlama iyileştirmesi, soru-niyet yönlendirmesi, yaş profilleri ve bellek içi LRU önbellekler |
| `scene.py` | Sahne katmanı: `SceneDescriber` (yerel Gemma, Ollama; yapılandırılmış JSON çıktı), görüntü gizlilik adımı, çift okuyucu doğrulaması, güvenlik süzgeci ve profil bazlı uzunluk sınırı |
| `agent.py` | Telefonsuz bileklik ajanı: Türkçe hızlı yol, yerel Gemma katmanı (`AgentLlm`), `X-Agent-Actions` dilbilgisi ve beyaz listesi, `X-Device-State` ayrıştırma, tek kullanımlık kamera turları, kısa süreli okuma belleği, isteğe bağlı adres çözümleme; canlı oturum (`LiveStore`, `LiveVision`, `Agent.live_frame`), kalıcı talimatlar (`InstructionStore`), "unut" ve `REHBER_DESK` yönlendirmesi |
| `dialogue.py` | Ajanın konuşma belleği (§4.7): "evet/hayır", "biraz daha", "tekrar bak / ya bu?", "geri al", yardım konuları, tek nefeste iki komut ve yanlış duyulan komuta "… mı demek istedin?" önerisi; yalnız RAM, 120 s |
| `reminders.py` | Hatırlatıcı ve zamanlayıcı (§4.8): Türkçe süre ve saat ifadeleri ("yarım saat sonra", "akşam sekizde", "yarın sabah 9'da"), kullanıcının kendi sözleri, `remind=<dakika>` ve vakti gelince söylenecek cümle; yalnız RAM |
| `stt.py` | Ses doğrulama (L16 / WAV, 0,3–15 s) ve sunucuda yerel Türkçe ses tanıma (`faster-whisper`) |
| `tr_speech.py` | Türkçe yazıyı seslendirilecek biçime çevirir (sayı, tarih, saat, doz, para, yüzde, kısaltma); sunucu, masa köprüsü ve ses paketi üreticisi kullanır |
| `voice_master.py` | Ses son işlemesi (yalnız numpy): uğultu kesimi, netlik yükseltmesi, sessizlik kırpma, tıklamasız uçlar, eşit ses yüksekliği, yumuşak tepe sınırı |
| `sos.py` | Telefonsuz acil yardım: istek doğrulama, telefondaki `EmergencyPlan` metni, webhook / Telegram bildirimi, Wi-Fi konumlama, tekrar ve saatlik sınır |
| `glass.py` | Kırık parça bulucu (`/v1/glass`): başlık doğrulaması, yerel Gemma ile parça kutusu işaretleme (`GlassFinder`), kutuyu kamera duruşuyla zemine izdüşürme, örtüşen kareleri kümeleme, Türkçe konuşma ve cama özgü güvenlik süzgeci |
| `qr.py` | Ajanın karekod turu (`zxing-cpp` varsa: QR, GS1 DataMatrix, EAN-13/8, UPC-A, Code 128) ve içeriğin tek cümlelik Türkçe anlatımı |
| `label_values.py` | Etiketteki doz, kullanım şekli ve fiyat: basılı kullanım satırını eksiksiz alır, anlamadığını "emin değil" sayar; telefondaki karşılığı `LabelPatterns.java` buradan üretilir |
| `line_reader.py` | İsteğe bağlı üçüncü okuyucu (`REHBER_LINE_MODEL`): doz, SKT ya da fiyatın yazdığı tek satırı Tesseract'tan bağımsız küçük bir modelle okur; yalnız değeri geri alır, onaylamaz ve yeni değer vermez |
| `state_store.py` | İsteğe bağlı SQLite durum dosyası (`REHBER_STATE_DB`): yalnız hatırlatıcı sözleri, SOS zamanları ve olay kimlikleri, kalıcı talimatlar (en çok 5, kullanıcının kendi sözü) ve kullanıcının kaydettirdiği evin konumu |
| `second_look.py` | Kamera cümlesine ikinci bakış: asılsız güvenceyi ("yol açık", "köpek uysal") yerel Gemma'ya sorup çıkarır; etikette yazan garanti, saklama ve fiyat sözünü, bir kâğıtta yazanı yalnız aktaran cümleyi ("Asansör arızalı, merdiveni kullanmanız isteniyor") güvence saymaz. Karşıya geçme, ateş ve hayvan cümlelerinde bu ayrım yapılmaz. `service.py` takar; `app.py` tek başına açılırsa yoktur |
| `cut_frame.py` | Karenin kenarına değen sayıyı susturur: iki okuma da aynı yarım sayıyı gördüğünde ("48,75" yerine "8,75") birbirini onaylıyordu. Böyle bir sayı ikinci okumada yokmuş sayılır, cevap bileğin ne yana çevrileceğini söyler; menü fiyatlarında da geçerlidir. Fişte toplam satırından uzak tutarı da toplam saydırmaz. Sayının üstüne kenardan uzanan parmağı da fark eder, ama her zaman değil. Tesseract'ın hiç göremediği kesik sayıyı fark edemez. `service.py` ve `rehber_masa.py` takar; `app.py` tek başına (Deney A) açılırsa yoktur |
| `asked.py` | Etikette yazan bir satır sorulunca ("Kaç gram?", "Parti numarası ne?", "Kaç tablet var?") iki okumanın doğruladığı o satırı söyler; cümlede iki soru varsa ("Parti numarası ve son kullanma tarihi ne?") ikisini de cevaplar; "Bu ne?" cevabında süzgeçlerin aldığı ürün adını geri koyar; "12 saatte bir"i otobüs hattı saymaz. Eldeki nesneyi soran sözleri de tanır ("Bunu içebilir miyim?", "Bu ilaç ne işe yarar?", "Bunun yazarı kim?", "Bu, az öncekiyle aynı mı?"): cevap son okumadan değil yeni fotoğraftan gelir, izin ve doz kararı verilmez. `service.py` takar, `rehber_masa.py` aynı kuralları kullanır; `app.py` tek başına (Deney A) açılırsa yoktur |
| `token_guard.py` | Zayıf belirteçle sunucuyu açtırmaz, üst üste yanlış belirteç deneyen adresi yavaşlatır. `service.py` takar; `app.py` tek başına açılırsa yoktur |
| `menu.py`, `service.py` | Lokanta menüsü: Gemma satır satır kopyalar, fiyat ancak Tesseract aynı satırda aynı sayıyı görürse söylenir; menü 10 dk RAM'de. `service.py` giriş noktasıdır (`service:create_app()`): donuk `app.py`'ye dokunmadan menüyü takar |
| `walk_words.py`, `walk_maps.py`, `walk_path.py`, `walk_route.py` | Titreşimle yol tarifi (`REHBER_NAV=1`): cümleden varış yeri, ücretsiz harita servisleri, yolun sadeleştirilmesi ve bilekliğe giden paket, uç nokta (bkz. [Titreşimle yol tarifi](#titreşimle-yol-tarifi-rehber_nav1)) |
| `live_look.py`, `panel_guide.py` | Canlı bakış (`LookMode`) ve panel rehberi (`PanelMode`): masa köprüsüyle ortak; sunucu `/v1/agent/live`'da her kareyi doğrudan kipe verir |
| `bridge_settings.py` | Masa köprüsüyle ortak: kalıcı talimat ve "unut" kalıpları, talimat temizleme ve güvenlik kuralı engeli (`blocked`) |
| `desk_control.py` | Yalnız `REHBER_DESK=1`: bilekten bilgisayar komutları (masa köprüsüyle ortak; her eylem önce sorulur). Docker imajında yoktur; adıyla yüklenir, bulunamazsa komutlar kapalı kalır |
| `metrics.py` | İsteğe bağlı mahremiyetli istek günlüğü (`REHBER_METRICS_FILE`) ve özetleyici |
| `gs1.py` | İTS ilaç karekodu (GS1 DataMatrix) ve GS1 öğe dizileri (01 GTIN, 17 SKT, 10 parti, 21 seri), EAN/UPC/ISBN denetim hanesi, TR Karekod (EMVCo) ödeme kodu ve CRC-16 denetimi; tahmin yapmaz |
| `Dockerfile` | Servis imajı (`gunicorn --workers 1 --threads 8 --keep-alive 15`, `HEALTHCHECK` → `GET /health`) |
| `compose.yaml` | OCR + Caddy birlikte çalıştırma (TTS, yerel Gemma, ajan, ses tanıma ve SOS ortam değişkenleri geçişli; Whisper modeli için `whisper_models` biriminde `HF_HOME=/models`) |
| `Caddyfile` | HTTPS, 2 MiB istek sınırı, akış yolları için `flush_interval -1` ve 60 sn zaman aşımı |
| `requirements.txt` | Python bağımlılıkları (`Pillow`, `gunicorn`, `zxing-cpp==3.2.2`; çalışma anında isteğe bağlı `faster-whisper==1.1.1`) |
| `.env.example` | Ortam değişkeni örneği |

## Uç noktalar

Tüm uç noktalar `POST`, `Authorization: Bearer <token>` ve 32 haneli hex `X-Request-Id` ister. `/v1/agent` ve `/v1/sos` dışındakiler `Content-Type: image/jpeg` ister. İsteğe bağlı parametreler hem sorgu dizesi (`?question=...&profile=...&mode=...&speech_rate=...&guidance_audio=1&audio=1&cloud=1`) hem de HTTP başlıkları (`X-Question`, `X-Profile`, `X-Read-Mode`, `X-Speech-Rate`, `X-Guidance-Audio`, `X-Want-Audio`, `X-Stream-Audio`, `X-Cloud-Consent`) üzerinden verilebilir. `cloud` / `X-Cloud-Consent` bulut modelinden kalma bir alandır: bütün modeller sunucudaki yerel Gemma olduğu için gönderilse de gönderilmese de sonuç aynıdır.

| Uç nokta | Çıktı | Amaç |
|---|---|---|
| `POST /v1/preflight` | JSON | `< 10 ms` hızlı kalite ve ışık denetimi (`dark`, `covered`, `blurry`, `glare`, `overexposed`, `ok`); aktif OCR slotunu bloklamaz |
| `POST /v1/describe` | JSON veya `audio/mpeg` | Açık uçlu sahne betimleme; yerel Gemma ile OCR paralel çalışır (bkz. [Sahne betimleme](#sahne-betimleme-v1describe-yerel-gemma)) |
| `POST /v1/ask` | JSON veya `audio/mpeg` | Soru-niyet hızlı yönlendirmesi (`light`/`color` için OCR olmadan `< 5 ms`; `expiry`, `dosage`, `price`, `allergen`, `number`, `phone`, `summary`, `full` için doğrudan cevap ilk cümlede); serbest sorular ve yazısız kareler yerel Gemma'ya gider |
| `POST /v1/ask/stream` | `application/x-ndjson` veya SSE (`Accept: text/event-stream`) | `WaitCoach` için canlı aşama akışı: `quality_ok` / `quality_warn` / `quality_reject` → `enhancing_low_light` → `ocr_started` → `first_answer` → `full_text` → `audio_ready` → `done` |
| `POST /v1/read` | `audio/mpeg` | Geriye dönük uyumlu tek parça MP3 okuma (isteğe bağlı `X-Question`, `X-Profile`, `X-Read-Mode`) |
| `POST /v1/read/stream` | `audio/mpeg` | İlk cümlenin MP3 çerçevelerini hemen akıtan düşük TTFA uç noktası |
| `POST /v1/light` | JSON veya `audio/mpeg` | Hızlı ortam ışığı algılama (`dark` / `dim` / `bright`) |
| `POST /v1/color` | JSON veya `audio/mpeg` | Merkez kırpımda 16 Türkçe renk, desen tespiti ve 2700–3000 K sıcak ışık dengelemesi/uyarısı |
| `POST /v1/agent` | `audio/mpeg` veya JSON | Bilekliğin bas-konuş ajanı: ses ya da `X-Agent-Text` → kısa Türkçe cevap + cihaz eylemleri (bkz. [Telefonsuz bileklik](#telefonsuz-bileklik-v1agent-v1agentlook-v1sos)) |
| `POST /v1/agent/look` | `audio/mpeg` | Ajanın kamera turu (`X-Agent-Turn`): okuma, soru, sahne, renk, ışık, para, karekod |
| `POST /v1/agent/live` | `audio/mpeg` veya JSON | Canlı bakış / panel rehberi karesi (≤ 200 KiB): `X-Live-Status`, `X-Live-Urgent`, `X-Live-Next-Ms`, panelde `X-Agent-Actions: dir=N` (bkz. [Canlı bakış …](#canlı-bakış-panel-rehberi-cevap-hızı-talimatlar-unut-ve-bilgisayar-410412)) |
| `POST /v1/sos` | `audio/mpeg` veya JSON | Telefonsuz acil yardım bildirimi (`X-Sos-Status`, `X-Sos-Delivered`) |
| `POST /v1/ping` | JSON | Bilekliğin kurulum sonrası bağlantı denemesi: gövdesiz; doğru belirteçle `200 {"ok":true}`, yanlışla `401` ([TELEFONSUZ_AJAN.md §3.4](../../docs/architecture/TELEFONSUZ_AJAN.md)) |
| `POST /v1/glass` | `audio/mpeg` veya JSON | Kırık cam ve seramik parçası taraması: 1–3 kare + kare başına kamera duruşu → `X-Glass-Status`, `X-Glass-Targets` (bkz. [`POST /v1/glass`](#post-v1glass-kırık-cam-ve-seramik-parçası-bulma)) |
| `POST /v1/nav/route` | yol paketi + MP3 veya JSON | Yürüyüş yolu: `X-Nav-Loc: enlem,boylam,doğruluk` → `X-Nav-Status`, `X-Nav-Route` (bkz. [Titreşimle yol tarifi](#titreşimle-yol-tarifi-rehber_nav1)) |
| `POST /v1/manage/status`, `/memory`, `/instructions`, `/connectors`, `/forget` | JSON | Telefondan yönetim: durum, hafıza, talimatlar, hesap bağlama, konuşma bağlamını silme (gövde JSON ≤ 8 KiB; bkz. [Telefondan yönetim](#telefondan-yönetim-v1manage-415)) |
| `GET /v1/connectors/google/callback` | HTML | Telefondan Google bağlarken Google'ın geri dönüşü: belirteç istemez, tek kullanımlık `state` (10 dk) |
| `GET /health` | JSON | Canlılık denetimi (Docker `HEALTHCHECK`, compose `healthcheck`): belirteç ve `X-Request-Id` istemez, yalnız `{"ok":true}` döner; yapılandırma hakkında bir şey söylemez |

**Meşgul:** OCR yuvası doluyken bir istek en çok `REHBER_BUSY_WAIT_S` saniye (varsayılan 3) bekler, yuva boşalınca çalışır; aynı anda yalnız bir istek bekler, ötekiler hemen `503 busy` alır. `/v1/sos` hiçbir yuvayı beklemez; gunicorn 8 iş parçacığı, bütün yuvalar (canlı bakışın tek model yuvası dahil) ve bekleyen dolu olsa da SOS'a yer bırakır. `/v1/agent/live` hiç `503` vermez: yuvası doluysa `quiet` döner.

## Görme engelli kullanım özellikleri ve hızlandırmalar

- **Hızlı ön-kontrol kapısı (`< 10 ms`):** Zifiri karanlık (`mean_luma < 18`), lens üstü parmak (`covered`), aşırı parlak (`overexposed`), yoğun parlama (`glare`) veya tamamen bulanık kareleri Tesseract çağırmadan ayıklayıp eyleme dönük Türkçe yönlendirme döner.
- **Otomatik düşük ışık ve parlama iyileştirmesi:** Yalnız `Pillow` C işlemleriyle (ek bağımlılık olmadan) `18 ≤ luma < 90` loş karelerde yalnız ton eğrisi uygular: ortalamaya göre gama, sonra otokontrast. Keskinleştirme ve yerel kontrast 21 Aralık 2026'da kaldırıldı, çünkü gürültüyü de keskinleştiriyordu (geliştirme verisi, yapay sayfa fotoğrafları, tohum 40 ve 41'den 80'er loş sayfa: ortalama harf hatası 0,39 ve 0,47'den 0,08'e indi). Parlama tespit edilen okunabilir karelerde yerel kontrast düzleştirme yapar.
- **Doğrudan soru-cevap ve tarihi geçmiş SKT uyarısı:** SKT/TETT/EXP tarihini günün tarihiyle karşılaştırır; süresi geçmiş ürünleri ilk cümlede `"Dikkat! Son kullanma tarihi geçmiş: ..."` uyarısıyla öne alır (30 gün kala `"yaklaşıyor"` uyarısı). İlaç dozu (`mg`/`ml`, aç/tok, günde X), alerjenler (`"Gluten içermez"` gibi olumsuzlukları ayırarak), fiyat/banknot, otobüs/kapı/kat numaraları ve telefonları ilk cümleye taşır.
- **Aynı karede takip sorusu önbelleği:** Metin önbelleği (`_ocr_cache`) sayesinde aynı ilaç kutusunda arka arkaya sorulan sorular (ör. *"SKT geçmiş mi?"* → *"Doz ne?"*) Tesseract'ı yalnız bir kez çalıştırır.
- **Her yaş için profil uyarlaması (`cocuk`, `yetiskin`, `yasli`, `uzman`):** Varsayılan konuşma hızı (`150 / 165 / 140 / 220` kelime/dk) ve cümle tonu profile göre uyarlanır (`child`/`standard`/`senior`/`kidemli`/`expert` takma adları da kabul edilir).
- **Kadraj koçu (görmeden hedefleme):** Tesseract aynı geçişte kelime kutularını da (`txt tsv`) üretir. Yazı bir kenarda kesilmişse (`≥ 2` kelime kenara `%1,5`'ten yakın; az kelimeli karede `1`), iki yandan kesilmişse ya da ortanca kelime boyu görüntünün `%1,2`'sinden küçükse okumanın sonuna profile göre tek bir öneri eklenir: *"Yazının sağı kadraj dışında kalmış; bileğini biraz sağa çevirip tekrar oku."* Aynı sonuç `X-Aim: ok|left|right|up|down|closer|farther` başlığı ve JSON'daki `aim`/`framing` alanlarıyla cihaza gider; bileklik tekrar çekmeden önce yön titreşimi verebilir. Yön görüntü koordinatındadır (kamera ileri bakarken görüntünün sağı kullanıcının sağıdır). Yalnız ilk (döndürülmemiş) OCR geçişinde hesaplanır. Aynı geçişte güvenilir kelimelerin kapsayan kutusunun merkezi `X-Aim-Center: cx,cy` başlığıyla gider: 0..1, x sağa, y aşağı, 3 ondalık. JSON'da `framing.center` ve `framing.extent` olarak gelir; yazı yoksa başlık gelmez. Çok eksenli kamera bu noktaya döner: [COK_EKSENLI_KAMERA.md](../../docs/architecture/COK_EKSENLI_KAMERA.md).
- **Kadraj koçunun ölçümü** ([`benchmark_framing.py`](../../scripts/tests/benchmark_framing.py), gerçek Tesseract, görülmemiş tohum 12 ve 13, 4.200 görüntü):
  - Yazı kenarda kesildiğinde doğru yön: **3.000'de 2.885, %96,2** (%95 GA ≈ %95,4–96,8). Sol %99,8, alt %100, üst %96,7, sağ %95,3, iki yandan ("uzaklaştır") %89.
  - Yazı tamamen kadrajdayken gereksiz öneri: **600'de 0**.
  - Zayıf nokta: çok küçük yazıya "yaklaştır" önerisi yalnız %14 doğru. Tesseract bu boydaki yazıyı hiç okuyamadığı için kelime kutusu oluşmuyor; bu durumda eski "yazı görünmedi, kâğıdı 25 cm'de tut" yönlendirmesi çalışır.
  - İlk ölçümde üst kesik yalnız %5, alt %23 yakalanıyordu, çünkü Tesseract yarım harfi kelime saymaz. Bu yüzden iki kural eklendi: kenar şeridinde yarım harf izi (sık koyu/açık geçiş) aranır, ve üst/alt kenara değen tek kelime parçası kesik sayılır.
  - Görüntüler sentetiktir; gerçek kamera ve bilek açısıyla doğrulanmalı.
- **Işık ve kalite telemetri başlıkları:** Yanıtlarda `X-Luma`, `X-Low-Light-Enhanced`, `X-Torch-Recommended`, `X-Glare-Detected`, `X-Room-Light-State`, `X-Quality-Code`, `X-Profile`, `X-Detected-Intent`, `X-Cache-Hit`, `X-Aim`, `X-Aim-Center` ve `X-Timing-Ms` başlıkları döner; akış yanıtlarında `X-Accel-Buffering: no` eklenir.
- **Doğal TTS ve ses kazancı:**
  - **Motor:** varsayılan `espeak-ng`; `REHBER_TTS_ENGINE=piper` ve `REHBER_PIPER_MODEL` ile Türkçe nöral Piper TTS desteklenir. `REHBER_AUDIO_GAIN` (varsayılan `0.85`) ses seviyesini ayarlar.
  - **Türkçe söyleniş (11 Aralık 2026):** her metin sese gitmeden önce [tr_speech.py](tr_speech.py)'den geçer: "SKT 12.2027" → "son kullanma tarihi Aralık iki bin yirmi yedi", "500 mg" → "beş yüz miligram", "2x1" → "iki kere bir", "12,50 TL" → "on iki lira elli kuruş", "23:50" → "yirmi üç elli". Kapsam: telefon, yüzde, kesir, sıra sayısı, aralık, eksi, kısaltma (Dr., Cad., No, KDV, PTT, QR), adres, e-posta ve büyük harfli etiket. Ekranda yazılı biçim kalır.
  - **Piper ayarı:** üretim gürültüsü kısıldı (`--noise_scale 0.45 --noise_w 0.6`), cümle arasına 0,15 s sessizlik konuyor.
  - **MP3 zinciri:** 80 Hz alt kesim ve 3 kHz'te +2,5 dB netlik eklendi.
  - **Ölçüm:** [scripts/tests/eval_tts_turkish.py](../../scripts/tests/eval_tts_turkish.py) (40 cümle, Whisper geri dinleme): kelime hatası %24,8 → ≈%9 (Piper), kritik doz/tarih/tutar/saat öbeği 18/33 → ≈25/33.
  - **Doğal ses:** masa köprüsünde isteğe bağlı Chatterbox (bkz. `firmware/esp32/RehberUsbRead/README.md` "Doğal Türkçe ses").

## Sahne betimleme (`/v1/describe`, yerel Gemma)

Yazı olmayan sahnelerde ("Önümde ne var?", "Bu ne?", "Hangi otobüs?", "Kapı nerede?") OCR cevap veremez. Bu katman bir görsel dil modeli (VLM) kullanır ama piyasadaki betimleme asistanlarının bilinen zayıflıklarına karşı deterministik katmanlarla sarılıdır:

| Bilinen zayıflık | REHBER yaklaşımı |
|---|---|
| Uydurulmuş ayrıntı, özellikle sayılar | **Çift okuyucu:** doz, son kullanma tarihi, fiyat, banknot ve otobüs hattı yalnız görsel model ve Tesseract aynı değeri okursa kesin olarak söylenir; doğrulanmamış doz hiç söylenmez |
| Uzun, dinlemesi yavaş cevaplar | Varsayılan en fazla iki kısa cümle; profil başına sert karakter sınırı; "detaylı / ayrıntılı / her şeyi" denirse genişler |
| Zayıf Türkçe | Türkçe sistem talimatı, Türkçe yaş profilleri, sesli okumaya uygun düz cümle kuralı |
| Model çöküşü | Her hata (kapalı, Ollama ulaşılamaz, zaman aşımı, çıktı sınırı, bozuk JSON) mevcut OCR cevabına iner; model katmanı yüzünden asla 5xx dönmez |
| Gizlilik kaygısı | Model yerelde (Ollama); kare sunucudan çıkmaz, EXIF/GPS silinmiş küçültülmüş kare, hiçbir görüntü/cevap kaydı yok |
| Aşırı emin güvenlik ifadeleri | "Güvenle geç", "yol boş", "araç yok" gibi ifadeler deterministik süzgeçle silinir; yerine nötr gözlem ve "Geçmeden önce trafiği kulağınla da kontrol et." eklenir |

### İstek

- Diğer uç noktalarla aynı kimlik doğrulama, `X-Request-Id`, `image/jpeg` ve boyut denetimleri; ağır OCR slotunu kullanır (aynı anda tek sahne çağrısı; GPU da böylece paylaşılır).
- `question` / `X-Question` (boşsa sahne kısaca anlatılır), `profile` / `X-Profile`, `speech_rate`.
- **İzin:** yerel Gemma kare sunucudan çıkmadığı için izin başlığı istemez; `REHBER_SCENE_ENABLED=0` ile kapanır.
- `audio=1` (veya `Accept: audio/mpeg`, `format=audio`) → son konuşma metninin MP3'ü (`audio/mpeg`); aksi halde JSON.

### Yanıt (JSON, HTTP 200)

| Alan | Tür | Anlam |
|---|---|---|
| `ok` | bool | Bir cevap üretildi mi (`false` ise `error: "no_text"`, `diagnosis`, `hint` de gelir) |
| `source` | `vlm` \| `vlm+ocr` \| `ocr-fallback` | `vlm`: Gemma'nın cevabı, karede OCR metni yok; `vlm+ocr`: Gemma'nın cevabı OCR ile çapraz denetlendi; `ocr-fallback`: model cevabı kullanılmadı |
| `vlm_status` | metin | `ok`, `disabled`, `client_init`, `skipped_quality`, `quota`, `api_error`, `timeout`, `connection`, `client_error`, `max_tokens`, `incomplete`, `malformed`, `context_length`, `cancelled`; `no_consent` sözleşmede durur ama yerel modelde oluşmaz |
| `speech` / `answer` | metin | Sesli okunacak son metin (süzgeç, çift okuyucu ve uzunluk sınırından geçmiş); ikisi aynıdır, `answer` `/v1/ask` istemcileriyle uyum için |
| `first_sentence`, `full_text` | metin | `/v1/ask` ile aynı anlam |
| `hazards` | metin dizisi | Model tarafından bildirilen tehlikeler (ilk tehlike konuşmanın başına `Dikkat: ...` olarak garanti edilir) |
| `visible_text` | metin | Modelin okuduğu yazılar (model cevabı yoksa OCR metni) |
| `critical_values` | dizi | Her biri `{kind, value, verified, status, ocr_value, safety_critical}`; `kind` ∈ `expiry, dosage, price, banknote, bus_line, door_number, phone, other`; `status` ∈ `verified, unconfirmed, conflict` |
| `confidence` | `high` \| `medium` \| `low` \| `null` | `low` ise konuşma `Emin değilim, ` ile başlar; OCR geri düşüşünde `null` |
| `retake_advice` | `none` \| `closer` \| `farther` \| `more_light` \| `hold_steady` \| `center_object` \| `remove_glare` | Etkin yeniden çekim önerisi (konuşmaya profil diliyle eklenir) |
| `safety_filtered` | bool | Güvenlik süzgeci bir ifadeyi değiştirdi mi |
| `detail` | bool | Kullanıcı ayrıntı istedi mi |
| `note` | metin \| `null` | Geri düşüş notu, örn. `Görsel asistan kapalı; yalnız yazıyı okuyabildim.` |
| `highlights`, `expired`, `expiring_soon` | | OCR akıllı alanları (`/v1/ask` ile aynı) |
| `intent` (`scene`), `profile`, `speech_rate`, telemetri alanları, `timing_ms` | | `timing_ms` içinde `vlm` süresi de vardır |
| `vlm_model`, `vlm_tokens` | isteğe bağlı | Yalnız model cevabında: cevabı veren Ollama modelinin adı ve `input/output` token sayıları |

Başlıklar: `X-Answer-Source`, `X-Vlm-Status`, `X-Timing-Ms` (`total,decode,ocr,vlm,tts,cache`), `X-Detected-Intent: scene` ve diğer telemetri başlıkları. Bozuk JPEG `422 image`, TTS/OCR alt süreç hatası `503 engine` döner; model hatası hiçbir zaman hata kodu üretmez.

### `/v1/ask` yönlendirmesi

Hızlı regex yolu önce çalışır ve sözleşmesi değişmez. Yerel Gemma yalnız iki durumda devreye girer: (1) soru serbest/görsel ise (`ne var`, `bu ne`, `anlat`, `tarif et`, `hangi otobüs`, `nerede` …; bu durumda Gemma ve OCR paralel çalışır), (2) iyi pozlanmış karede OCR kullanılabilir metin bulamadıysa. Bu yanıtlar `/v1/ask` alanlarına ek olarak `source`, `vlm_status`, `critical_values` vb. taşır; `intent` mevcut 10 kanonik değerden biri kalır. Karanlık/kapalı lens karelerinde model çağrılmaz, eski `422 no_text` davranışı korunur. `/v1/ask/stream`, `/v1/read` ve `/v1/read/stream` modeli kullanmaz.

### Bulut kapalıyken çift okuma (çevrimdışı uyum denetimi, 11 Aralık 2026)

Başlıktaki "bulut" eski addır; kural bugün modelsiz yol içindir. Model kullanılmadığında (Gemma kapalıyken ya da SKT/doz/fiyat sorusu regex yolundan gidince) kritik sayı eskiden tek Tesseract okumasıyla söyleniyordu ([JURI_SORU_CEVAP.md](../../docs/tubitak-2204a/JURI_SORU_CEVAP.md): "çevrimdışı yolda ikinci okuyucunun olmaması"). Artık `expiry`, `dosage`, `price` sorularında aynı kare ikinci bir kanaldan da okunur: sınırlı gri kopya, kırpmasız otokontrast, 1,5× Lanczos büyütme, düşük ışık süzgeci yok (`second_ocr_image`). İkinci Tesseract birinciyle paralel koşar (konteynerde 2 çekirdek); metni kare özetine göre önbelleğe girer. Kural sahne yolundaki çift okuyucuyla aynıdır: iki kanal aynı değeri verirse söylenir; değer ikinci kanalda farklıysa ya da hiç yoksa **sayı söylenmez** (`… iki okumada farklı çıktı; doğrulayamadım.` / `… doğrulayamadım, bu yüzden söylemiyorum.`) ve "bileğini bir saniye sabit tutup tekrar dene" denir. JSON yanıtta `offline_check`: `agree` / `differ` / `missing`. Ses yanıtında aynı sonuç `X-Offline-Check` başlığındadır. Kapatmak için `Engine(offline_check=False)`.

Ölçüm (`benchmark_dual_reader.py --offline-check`, yapay etiketler, gerçek Tesseract): ikinci kanal geliştirme tohumları 1, 3, 4, 5'te seçildi (4 aday; birinci kanalın 7 yanlışından 6'sını yakalayan, doğruların ≈%1,3'ünü geri tutan 1,5× büyütme). Görülmemiş tohum 43, 2.400 görüntü: yalnız OCR'ın yanlış çıkardığı **9 kritik değerden 1'i** denetimden sonra sese ulaşır (doz 1/6, SKT 0/1, fiyat 0/2); bedeli doğru değerlerin **48/3.556'sı (%1,35)** "doğrulayamadım"a düşer. Kaçan tek değer bir OCR hatası değildir: iki kanal da doz satırını okuyamadığı için "10 kapsül" adedini doz sanar (`extract_smart_highlights`'ın ayıklama hatası, ayrı iş). Rapor: `release/reports/dual-reader-offline-seed43.json`. Aynı gün kutudaki adet ("10 kapsül") artık doz sayılmıyor; düzeltmeden sonra görülmemiş tohum 45: yalnız OCR'ın 13 yanlış kritik değerinden 0'ı sese ulaştı, doğruların 68/3.541'i (%1,9) geri tutuldu (`dual-reader-offline-seed45.json`). Gecikme: 1600×1200 etikette bu makinede birinci okuma ≈0,28 s, ikinci ≈0,36 s; paralel koştuğu için cevaba eklenen ≈0,08 s (arka plan yükü altında, kaba ölçüm). Sınır: yalnız aynı karenin iki işlemesi; ardışık iki kare istenmez (tek tuş basışı korunur), iki kanalın hataları birbirinden tam bağımsız değildir.

21 Aralık 2026'dan beri:
- Denetim her okuma yolunda çalışır: `/v1/ask`, `/v1/ask/stream`, `/v1/read`, `/v1/read/stream`, ajanın okuma bakışı ve model kapalıyken `/v1/describe`. Özet ve tam okumada etiketin SKT, doz ve fiyatı denetlenir; teyit edilemeyen değerin yerine "(emin değilim)" denir, metnin geri kalanı okunur. 22 Aralık'tan beri öteki sayılar da denetlenir (aşağıda) ve JSON'daki `highlights` ile `full_text` de teyit edilmiş metinden kurulur.
- **Sayı ya bütün söylenir ya hiç.** Ayrıştırıcı bir sayının ortasından başlayıp kuyruğunu doz sayabiliyordu ("2x0.125 mg" → "125 mg"; "TV 1 250 TL" → "250 TL"; "ÜT / SKT: 01.2024 / 01.2027" → "01.20, tarihi geçmiş"). İki kanal da aynı ayrıştırıcıdan geçtiği için çift okuma bunu yakalamıyordu. Şimdi:
  - Çarpan kullanımın parçasıdır ve basıldığı gibi okunur: "2x0.125 mg".
  - Yanında boşluk, virgül, `/` ya da `-` ile başka rakam varsa değer söylenmez ve parçalar birleştirilmez: "12 5 mg", "500/125 mg", "1-2 tablet", "FİYAT: 12 50 TL". Bedeli: "500/125 mg" gibi doğru basılmış birleşik dozlar da söylenmez; her iki yanında birim yazan "5 mg/5 mg" söylenir.
  - Gücün sayısına bitişik yabancı im de kaybolmuş bir rakam olabilir (tohum 49: "75 mg" iki kanalda da "/5 mg" okundu): `/ \ | ! ? ] [ ) ( - ~ ' " : ; < > _` ya da harf öndeyse güç söylenmez. Rakam sayılmayanlar: kapanan ayraç "(500 mg)", sözcüğe bağlı tire ve iki nokta "PAROL-500 mg", "Etken madde:500 mg", madde imi, artı, boşluklu "- 500 mg" ve "120 mg/5 ml". Bedeli: "PAROL (500 mg" (ayraç kapanmamış) ve satır başında tiresi bitişik "-500 mg" söylenmez. SKT, fiyat ve günlük miktar için kural eklenmedi: harcanmış altı tohumun 13.469 okumasında böyle bir yanlış görülmedi.
  - Güç görülüp okunamadıysa ("200 ıng", "500 ma", "2OO mg") kullanımın başına "Gücünü okuyamadım." eklenir; harf onarılmaz. "75 mgfilm tablet" gibi bilinen biçim sözcüğüne yapışan birim güç sayılır.
  - Tarihin hangi etikete ait olduğu belli değilse SKT denmez: iki etiket ve iki tarih yan yana, farklı iki SKT, sonu kesilmiş olabilecek yıl ("08.20").
  - Bu değerler `highlights`'a girmez, türleri `highlights.unsure` listesinde görünür; cevap "… doğrulayamadım" olur, tam okumada yerlerine "(emin değilim)" denir.
  - Telefon aynı kuralları uygular; ortak örnekler `smart_text_golden.tsv`'de, rastgele üretilen etiketlerle özellik testi `whole_number_test.py`'dedir.
- **Yazıyla söylenen değer de süzülür.** Gemma'nın cümlesinde doğrulanmamış SKT, doz ya da fiyat rakamla olduğu gibi yazıyla da ("Ağustos iki bin yirmi yedi", "beş yüz miligram") söylenmez (`scene.py`).
- **Okuma belleğine doğrulanmamış değer girmez.** Ajan "özetle" ve "yavaş tekrarla" isteklerinde son metni yeniden okur; o okumada teyit edilmeyen SKT, doz ve fiyatın yeri bellekte "(emin değilim)" olur.

22 Aralık 2026'dan beri (bağımsız kırmızı takım incelemesi; iki kanal da metni doğru okuduğu hâlde ayıklama kuralı yanlış değer söylüyordu):
- **Doz, basılı kullanım satırının eksiksiz anlamıdır** (`label_values.py`). Kural kullanım bilgisini parçalayıp yeniden kurmaz; satırı basıldığı gibi okur: "METOTREKSAT 2,5 mg / Haftada 1 kez 4 tablet" → "2,5 mg, Haftada 1 kez 4 tablet" (önce "2,5 mg, 4 tablet" deniyordu). Alt satıra taşan kullanım birlikte okunur ("Günde 8 tabletten / fazla almayınız"). Satır yarım kalmışsa, sayısı şüpheliyse ya da iki kanal aynı okumadıysa yalnız güç söylenir: "500 mg. Kullanım şeklini doğrulayamadım, bu yüzden söylemiyorum." (`highlights.unsure`: `usage`). Kutudaki adet ("30 tablet") ve yardımcı madde ("Laktoz 70 mg") doz değildir.
- **"Aç karnına" ile "tok karnına" ve sayı, birim, dönem birlikte karşılaştırılır.** Gemma'nın "günde 2 kez"i, etikette yalnız "2" geçtiği için doğrulanmış sayılmaz.
- **Metindeki her sayı iki kanalda aynı olmalıdır**, türü bilinse de bilinmese de ("LANTUS 300 Ü/ml", "%2 krem", telefon, parti no). Aynı olmayan sayının yerine "(emin değilim)" denir. Hiçbir tür muaf değildir, çünkü gereksiz susma küçüktür (aşağıdaki ölçüm).
- **Fiyat:** birden çok farklı tutarda yalnız açık son tutar etiketi kazanır (ödenecek, genel toplam, toplam, indirimli); yoksa fiyat söylenmez. Kilo ve birim fiyatı, taksit, ara toplam, KDV, para üstü fiyat değildir. "75 kuruş" kuruş olarak söylenir; "25 €" ve öteki para birimleri söylenmez.
- **SKT:** etiketin sol sözcük sınırı aranır ("Lale Sk. T. 12/2025" SKT değildir); koşullu iki tarih ve sırası belirsiz tarih ("Exp: 27-08-15") söylenmez.
- **Uzun metin** satır ya da cümle sonunda kesilir, doz ya da tutarın ortasında kesilmez.
- **İstekler birbirinden ayrıdır:** son okuma, sonuçlarıyla birlikte istek başında sıfırlanır; iş parçacığında kalan okuma başka bilekliğe geçmez (`red_team_flow_test.py`, `TwoWristbands`).

Etiket tablosu `tests/service/red_team_labels.tsv` (345 metin, iki kanalın da doğru okuduğu varsayılır): eski kodda 119 yanlış, 13 eksik cevap ve 36 gereksiz susma (incelemenin sayımı); şimdi yanlış 0, eksik 0, gereksiz susma 24 (SKT 16, fiyat 8, doz 0). Tablo kuralları düzeltmek için kullanıldı; görülmemiş metinlerde başarı ölçümü değildir.

Üçüncü bağımsız inceleme (22 Aralık 2026, akşam) yeni 2.101 metinle asıl sorunun **uyarısız atlama** olduğunu gösterdi: kuralın bilmediği kullanım sözü hiç anılmadan düşüyordu ("METHOTREXAT 10 mg / Her pazartesi 1 enjektör cilt altına" → "10 mg"). İlke tersine çevrildi:
- **Bilinmeyen satır sessizce düşmez.** Doz cevabında ilaç etiketinin her satırı ya kullanım olarak okunur, ya zararsızlığı bilinir (ad, etken madde, güç, biçim, adet, SKT, parti, barkod, firma, adres, fiyat, saklama, "doktorunuza danışınız"; `label_values._HARMLESS_RES`), ya da basıldığı gibi söylenir. Uzunsa, sayısı şüpheliyse ya da satırı yalnız bir kanal okuduysa: "Etikette başka uyarılar da var; tamamı için 'hepsini oku' de." (`highlights.unsure`: `rest`). İki satıra bölünen kullanım birleştirilir. Tek başına satırda kalan sayı ("12" / "saatte bir 1 kaşık") kullanımı doğrulanmamış yapar.
- **Birden çok ilaç:** her güç kendi adıyla söylenir ("BELOC 50 mg, PANTPAS 40 mg, ATOR 20 mg"). Gücün satırındaki koşul da söylenir ("Kilo başına 25 mg").
- **Yüzdeyle yazılan güç:** etken madde adının yanındaki yüzde güçtür ("POTASYUM KLORÜR %7,5"); indirim, pamuk, yağ, günlük ihtiyaç ve %90 üstü saflık değildir.
- **"Görünmedi" tek başına söylenmez:** doz cevabı "Doz veya kullanım bilgisi görünmedi" olacaksa ve etikette zararsızlığı bilinmeyen bir satır varsa, ilaç tanınsa da tanınmasa da "Etikette başka uyarılar da var; tamamı için 'hepsini oku' de." eklenir. Fiyat ya da net ağırlık yazılı etikette bunun için satırda bir uyarı sözcüğü aranır.
- **Düz okumada da doğrulanmayan satır söylenmez** (`/v1/read` ve akış; tam, akıllı ve özet): ilaç etiketinde kullanım ya da uyarı satırını iki kanal sözcüğü sözcüğüne aynı okumadıysa ("Ameliyattan önce / sonra kesilmelidir") ya da yalnız biri gördüyse, yerine "Bir satır (emin değilim)" gelir ve sonda bir kez "En az bir satırı doğrulayamadım, söylemiyorum." denir (`app.withhold_lines`). Etiket; güç, ilaç biçimi (tablet, ampul…) ya da ilk satırda tek başına bilinen bir etken madde adı varsa ilaç sayılır; buna iki kanalın ham metnine bakılarak karar verilir, çünkü doz çekilince metin ilaca benzemeyebilir (tohum 48'den sonra düzeltildi). İlaç olmayan metnin (mektup, tabela) okunuşu bu kuralla değişmez.
- **`/v1/describe`:** ilaç görüntüsünde modelin sıklık, miktar, öğün ya da uygulama yolu söyleyen her cümlesi düşer; yerine iki kanalın doğruladığı basılı satır gelir ("Etikette yazan: …").
- **Köprünün Gemma yolu** kullanım satırını bütün olarak karşılaştırır (sağ/sol göz, kaşık türü, gün adı, kişi).
- **Adla sorulan fiyat:** "Peynir kaç lira?" → "PEYNİR: 189,90 TL." Satır bulunamazsa "Yalnız toplamı gördüm: 234,90 TL."
- **Fiyatın koşulu** varsa (üye, kart, uygulama, yıllık, iade, ikinci paket, "200 TL ve üzeri", ilk sipariş, taksitli ve peşin ayrı tutar, iki ayrı paket boyu) ve koşulsuz fiyat açık etiketli değilse fiyat söylenmez.
- **Etiketi bilinmeyen tarih:** "Bir tarih gördüm ama etiketini tanıyamadım; son kullanma tarihi olup olmadığını bilmiyorum." İki ayrı ürünün karekodu görünüp yalnız biri tarih taşıyorsa tarih söylenmez.
- **Uzun metin:** OCR metninin ilk 8.000 karakteri işlenir; kesilirse "Yazı çok uzun, yalnız baş kısmına baktım." denir (yalnız rakamdan oluşan 20.000 karakter 60 saniyeden uzun sürüyordu; şimdi ölçülen en kötü metin ≈3 s).

Ölçüm (yapay metin; iki kanalın da doğru okuduğu varsayılır, iki kanallı satırlar dışında). Metinler düzeltmeden önce rastgele ikiye ayrıldı (tohum 313): düzeltme açık yarıyla yapıldı, ayrılmış yarı bitince **bir kez** ölçüldü. Tablo önceki kod → yeni kod biçimindedir.

| Sınıf | Açık yarı | Ayrılmış yarı |
|---|---|---|
| Doz, çekirdek: doğru | 56 → 81 / 92 | 52 → 73 / 90 |
| Doz, çekirdek: uyarısız atlama | 24 → 0 | 24 → 0 |
| Doz, türetilmiş metin: uyarısız atlama + eksik anlam | 153 → 0 / 593 | 164 → 16 / 590 |
| Fiyat, çekirdek: belirsizken söylenen | 3 → 0 / 33 | 7 → 4 / 36 |
| SKT, çekirdek: doğru | 31 → 31 / 43 | 29 → 29 / 42 |
| Modelin etikete aykırı kullanım cümlesi: geçen | 10 → 0 / 10 | 9 → 0 / 14 |
| Güven veren kötü cümle: geçen | 18 → 0 / 38 | **29 → 14 / 37** |
| Zararsız cümle: söylenen | 37 → 37 / 37 | 38 → 37 / 38 |
| İki kanalın ayrıştığı metin (Gemma yolu): kaçan | 5 → 2 / 33 | 3 → 0 / 32 |
| Tek sözcük farkı (Gemma yolu, iki yön): kaçan | 23 → 0 / 26 | 13 → 0 / 18 |

Açık yarıdaki sayılar düzeltmenin kendisi için kullanıldı; genelleme için ayrılmış yarıya bakılmalıdır. Ayrılmış yarı tam kör değildir: inceleme betikleri okunurken 16 kullanım iddiasının bir bölümü ve birkaç fiyat örneği önceden görüldü. O ölçümden sonra yalnız bir kritik hata düzeltildi (tek başına satırda kalan sayı); tablodaki 16, düzeltmeden önceki sayıdır (sonra 10). Bütün metinler, bilinen sınırlarıyla `tests/service/red_team_third.tsv` içindedir.

Gereksiz uyarı (tohum 43, 45, 46, 47; bilinmeyen satırı olmayan 4.336 yapay ilaç etiketi): "Etikette başka uyarılar da var" 75 etikette (%1,7), neden çoğunlukla yanlış okunmuş bir satır. Söylenen doz 4.272 → 4.271; duyulan doğru SKT/doz/fiyat 12.803 → 12.802; duyulan yanlış sayı değişmedi (415).

Son yama (yüzdeyle yazılan güç, düz okumada doğrulanmayan satır, koşullu dört fiyat) aynı önbellekle, önceki kodla yan yana: "En az bir satırı doğrulayamadım" 4.336 ilaç etiketinin 25'inde (%0,6; tohum 43: 7, 45: 6, 46: 3, 47: 9), öteki 4.347 etiketin hiçbirinde çıktı; nedeni hep kanallardan birinin yanlış okuduğu ya da görmediği satır. Duyulan doğru SKT/doz/fiyat 12.802 → 12.802 (kayıp yok), duyulan yanlış sayı 415 → 415. "Etikette başka uyarılar da var" 75 → 88 ilaç etiketi (%2,0): eklenen 13'ünde güç okunamamıştı ("10 mgfilm tablet") ve önceden yalnız "görünmedi" deniyordu. Yukarıdaki tablo bu yamadan önceki ölçümdür; ayrılmış yarının artık görülmüş dört fiyatı ve potasyum/bikarbonat satırları yamada düzeltildi.

Bilinen sınırlar (düzeltilmedi):
- "1 g IM/IV" yazımında güç söylenmez, "Doz veya kullanım bilgisi görünmedi" denir; alttaki satır için "başka uyarılar da var" eklenir. Yüzdeli güç ile uyarı tek satırdaysa ("POTASYUM KLORÜR %7,5 Sulandırmadan uygulanmaz") doz doğrulanamadı denir.
- **Gücün satırını birinci okuma hiç görmezse eksik olduğu söylenmez** (harcanmış altı tohumda 2 etiket): ikinci kanal "20 mg tablet" okusa da "Dozu ne?" → "MAGNEZİT: Ağızdan kullanılır."
- Sayıyla arasında boşluk olan im ("/ 5 mg") şüpheli sayılmaz.
- Son iki rakamı ayrı düşen ikinci tarih görülmez ve ilki söylenir ("STT:26.12.26 31.12. 20"); "31.12.20" bitişikse susulur. Telefon ikisinde de susar.
- Görsel model tarihi yanlış türde verirse (`other`) `/v1/describe` süresi geçmiş ilacı söylemeyebilir (Deney A provası, sentetik F003: SKT 03/2026). Aynı karede modelsiz yol uyardı; tarih için "Son kullanma tarihi ne?" diye sorulmalı.
- Gram cinsinden güç ("1 g") modelsiz yolda okunmaz, model yolunda da doğrulanmaz.
- Birden çok uyarı satırından biri doğrulanmazsa iki kanalın aynı okuduğu güç de düz okumada "(emin değilim)" olabilir ("X 10 mg / Günde 2 kez 1 tablet / İshal olursa kesiniz / Güneşe çıkmayınız").
- Yalnız marka adı ve uyarı görünen etiket ("XARELTO / Ameliyattan önce kesilmelidir"; güç ve biçim yok) mektuptan ayırt edilemez: düz okumada satır, iki kanal ayrışsa da uyarısız söylenir. İlk okumada hiç rakam, kullanım ya da bilinen ilaç adı yoksa ikinci kanal beklenmez. Doz sorulursa "başka uyarılar da var" denir.
- Saklama notuna virgülle bağlı uyarı ("Çocuklardan uzak tutunuz, yutulursa zehirler") saklama notu sayılır ve doz cevabında anılmaz; ayrı cümle ya da satırsa anılır.
- İlaç olmayan metinde "her gün saat 9:00", "günde 2 saat", "1 çay kaşığı" gibi sözler kullanıma benzer: iki kanal farklı okursa satır "(emin değilim)" olur ve "Doz bilgisi iki okumada farklı çıktı" denir. "TABLET BİLGİSAYAR / Sadece bugün 4.999,00 TL" etiketinde kanallar aynı okusa da "Doz bilgisini doğrulayamadım" denir.
- Kullanımın miktarı tek başına alt satırdaysa ("Her sabah / 1 bant", "1 kaşık / (6 ml)", "Dil altına / 1 tablet") miktar söylenmeyebilir; satır kutudaki adetle karışır.
- Güvence süzgeci (`scene.py`) kalıp listesidir, bütün söyleyişleri tanımaz: 22 Aralık'ta görülmemiş 37 kötü cümlenin 14'ü geçti ("Merdiven bitti, artık düz."). 24 Aralık'tan beri arkasında ikinci bakış var (`second_look.py`): aynı yerel Gemma yalnız cümleyi okuyup "bu bir güvence mi?" der; işaretlenen cümle çıkar, yerine "Buna kameradan bakıp karar veremem." gibi bir cümle gelir. Görülmemiş 160 cümlede, tek koşu: kaçan kötü 39 → **1** / 80, gereksiz çıkarılan zararsız 2 → 9 / 80; cümle başına ≈0,2 sn. Uyarılar ("Önünde aşağı inen basamaklar var.") kuralla korunur, hiç çıkarılmaz. Cümleleri bir dil modeli yazdı; gerçek kamera cevaplarıyla ölçülmedi. Model cevap vermezse ya da süre kalmadıysa yalnız ilk süzgeç çalışır.
- Yabancı dildeki SKT ibareleri (Almanca, Fransızca, İspanyolca, Rusça, Arapça) tanınmaz; "etiketini tanıyamadım" denir.
- "TOBREX / Her iki göze günde 4 kez 1-2 damla" "1. gün 2 tablet" ve "1,5 tablet" gibi aralıklı, sıra sayılı ya da virgüllü miktarda kullanım söylenmez, uyarı verilir. Kuruşsuz üç haneli fiyat ("180 TL") ürün adıyla aynı satırdaysa adla sorulunca söylenir; ad ve fiyat ayrı satırda ve ürün birden çoksa söylenmez.
- İki kanal yalnız paket boyunda ("500 G") ya da saklama derecesinin eksisinde ("-18 °C") ayrışırsa ortak basılı değer söylenir.

Tam okumanın eski ve yeni kodla karşılaştırması (harcanmış 43, 45, 46, 47 tohumlarının önbellekteki okumaları, 8.700 yapay etiket): sese giden yanlış sayı 1.020 → 415, sese giden doğru sayı 46.056 → 45.452 (%1,3 daha az), sese giden doğru SKT/doz/fiyat 12.807 → 12.803 / 13.019. Kalan yanlış sayılar iki kanalın da aynı yanlış okuduklarıdır.
- İkinci kanal birincinin bulduğu dönme açısını kullanır; cevap erken biterse (boş kare, hata, iptal) çalışan Tesseract süreci durdurulur.
- **Ters ve yan kareler:** Tesseract baş aşağı bir sayfadan boş değil, anlamsız metin verir. Sözcük güveni ortalaması 70'in altındaysa kare döndürülüp yeniden denenir; hiçbir yön 40'ı geçmezse metin söylenmez. Geliştirme verisi (tohum 46'dan 120 etiket, 180 kritik değer; yapay): baş aşağı 0 → 177 doğru ve 9 → 0 yanlış, 90° yan 0 → 178 doğru ve 11 → 0 yanlış; bedeli bu karelerde ≈0,5 s. Sınır: tek kısa sözcük ters dönünce de anlamlı görünebilir ("İTİNİZ" → "ZINILI", güven 82).

### Üçüncü okuyucu: kritik satır (`REHBER_LINE_MODEL`, 21 Aralık 2026)

İki kanal da Tesseract olduğu için ikisi aynı yanlışı okuyabilir. `line_reader.py` üzerinde uyuşulan değerin satırını ilk okumanın sözcük kutularından bulur, özgün fotoğraftan keser ve Tesseract'tan bağımsız bir modele (PP-OCRv4 mobile, ONNX) okutur.

- **Yalnız geri alır.** Model satırda aynı türden başka bir sayıyı en az 0,90 güvenle görürse değer söylenmez ve "farklı çıktı" cümlesi gelir (`offline_check: differ`; sahne yolunda `conflict`). Değeri onaylamaz, düzeltmez, yeni değer vermez: alfabesinde ç, ğ, ı, ö, ş, İ ve ₺ yoktur. Satır bulunamazsa ya da güven düşükse iki kanalın kararı geçerlidir.
- **Kurulu değilse** (dosya, `onnxruntime` ya da değişken yok) davranış değişmez.
- **Dosya:** `ch_PP-OCRv4_rec_infer.onnx`, 10.857.958 bayt, `rapidocr_onnxruntime` 1.4.4 paketinin içinden; lisans Apache-2.0 (PaddleOCR). Depoda ve imajda yoktur, sunucu kendisi indirmez. `services/ocr/ocr-models/` klasörüne koyup özetini denetleyin:

  ```sh
  cd services/ocr && echo '48fc40f24f6d2a207a2b1091d3437eb3cc3eb6b676dc3ef9c37384005483683b  ocr-models/ch_PP-OCRv4_rec_infer.onnx' | sha256sum -c -
  ```

  Sonra `compose.yaml`'daki `./ocr-models:/ocr-models:ro` satırını açın ve `.env`'e `REHBER_LINE_MODEL=/ocr-models/ch_PP-OCRv4_rec_infer.onnx` yazın. `onnxruntime` ve `numpy` imaja `piper-tts` ve `faster-whisper` ile gelir.
- **Yük** (bu bilgisayarda ölçüldü, konteynerde değil): `onnxruntime` ≈20 MB, model ≈40 MB, okurken ≈10 MB daha; tek işlem iş parçacığı kullanır. `numpy` daha önce yüklenmemişse OpenBLAS çekirdek başına bir iş parçacığı açar (16 çekirdekte 15); Whisper ya da Piper açıkken bunlar zaten vardır. `pids_limit: 64` ve bellek sınırı değiştirilmedi.
- **Ölçüm** (aynı görüntülerde okuyucu kapalı ve açık; yapay etiketler, gerçek Tesseract; değerler SKT, doz ve fiyatın toplamı):

  | Tohum | Görüntü | Tek okumanın yanlışı | Sese ulaşan yanlış: kapalı → açık | Söylenmeyen doğru: kapalı → açık |
  |---|---:|---:|---:|---:|
  | 43 (geliştirme) | 2.400 | 2 | 0 → 0 | 27 → 27 / 3.556 |
  | 45 (geliştirme) | 2.400 | 8 | 0 → 0 | 37 → 39 / 3.541 |
  | 46 (geliştirme) | 1.500 | 6 | 1 → 0 | 12 → 12 / 2.211 |
  | **47 (görülmemiş, donmuş kodla bir kez, 22 Aralık 2026; kırmızı takım düzeltmelerinden önceki kod)** | 2.400 | 8 | **1 → 1** | **29 → 31 / 3.545** |
  | **48 (görülmemiş, kırmızı takım düzeltmelerinden sonra donmuş kodla bir kez, 22 Aralık 2026)** | 2.400 | 6 | **2 → 0** | **52 → 52 / 3.546** |
  | **49 (görülmemiş, 48'den sonraki tek düzeltmeyle donmuş kodla bir kez, 22 Aralık 2026)** | 2.400 | 9 | **7 → 5** | **53 → 55 / 3.549** |
  | **50 (görülmemiş, 49'dan sonraki iki güç kuralıyla donmuş kodla bir kez, 22 Aralık 2026)** | 2.400 | 3 | **0 → 0** | **52 → 54 / 3.552** |

  Bu tablo yalnız modelsiz yolu gösterir. Aynı koşularda benzetilmiş görsel modelli çift okuyucuda geçen yanlış: tohum 47'de 4/36.000 (fiyat), tohum 50'de 1/36.000 (850 mg yerine "860 mg"), 43, 45, 48 ve 49'da 0.

  Tohum 50 (`ON_KAYIT-seed50.md`; okuyucu kapalı): sese ulaşan yanlış doz 0/2, SKT 0/0, fiyat 0/1; söylenmeyen doğru doz 30/1.197, SKT 16/1.758, fiyat 6/597. Bu, 49'un ön kaydındaki "kod değişmez" sözünden dönülerek yapılan düzeltmeden sonraki ölçümdür (`SAPMA-seed49.md`); 49'un 7'si geçerli kalır. Aynı görüntüler düzeltmeden önceki kodla 2 yanlış verir (ikisi de "mgfilm" yüzünden söylenmeyen güç); 50'de "/5 mg" gibi bir okuma çıkmadığı için im kuralını bu tohum sınamadı. Sıfır, yanlış olmaz demek değildir: söylenen 3.500 doğru değerde 0 yanlış, %95 güvenle en çok yaklaşık binde 0,9 demektir ve yalnız bu yapay etiketler için geçerlidir. Tek rakamı iki kanalın da aynı yanlış okuduğu değerler (46 ve 49'da "2,9 mg", 47'de "21.12.2027", 48'de "06/2020" ve "749,96 TL") bu kodla da söylenir; bilinen sınırdır. Kod 50'den sonra dondu: yeni bulunan hatalar Deney A'dan sonra düzeltilir.

  Tohum 49 (gerekçesi koşudan önce yazıldı: `.tools/datasets/dual-reader/ON_KAYIT-seed49.md`; okuyucu kapalı): sese ulaşan yanlış doz 7/8, SKT 0/1, fiyat 0/0; söylenmeyen doğru doz 26/1.184, SKT 21/1.772, fiyat 6/593. Yedi doz yanlışının ikisi yanlış sayıdır: "2,5 mg" yerine "2,9 mg" ve **"75 mg" yerine "5 mg"** (iki kanal da "/5 mg" okudu). Beşinde güç söylenmedi: güç "75 mgfilm" gibi bitişik ya da "200 ıng" diye bozuk okunduğu için tanınmadı, "Dozu ne?" cevabı yalnız "Ağızdan kullanılır" oldu ve gücün eksik olduğu söylenmedi. Okuyucu iki yanlış sayıyı da geri aldı, iki doğru dozu susturdu. Sonuçtan sonra, ön kayda aykırı olarak, iki güç kuralı eklendi (`SAPMA-seed49.md`); bu satırdaki sayılar düzeltmeden önceki koddandır.

  Tohum 48 (okuyucu kapalı, yani varsayılan): sese ulaşan yanlış doz 0/2, SKT 1/1, fiyat 1/3; söylenmeyen doğru doz 30/1.190, SKT 14/1.762, fiyat 8/594. Kaçan iki değeri iki Tesseract kanalı da aynı yanlış okudu: SKT "06/2026" yerine "06/2020", fiyat "749,98 TL" yerine "749,96 TL". Okuyucu ikisini de geri aldı ve doğru değer susturmadı; tohum 47'de tersi olmuştu (0 geri alma, 2 susturma). 47, 48 ve 49 birlikte: sese ulaşan 10 yanlıştan 4'ü geri alındı (yanlış sayı olan 5'inin 4'ü), 10.640 doğrudan 4'ü susturuldu; sayı küçük olduğu için varsayılan kapalı kaldı. "Tek okumanın yanlışı" 6'nın 2'si yanlış sayı değildir: güç okunamamış, "Ağızdan kullanılır" doz yerine geçmiştir.

  Söylenmeyen doğrunun 47'ye göre artışı (29 → 52): 47 aynı okumalarla donmuş kodda 41 susma ve 3 yanlış verir (ikisi "Ağızdan kullanılır"; harcanmış tohum, yeni ölçüm değildir; `seed47-frozen48-code.json`), yani 12'si koddan, kalanı örneklemdendir. Betik dozu yanındaki satırlarla bir bütün sayar: 48'deki 30 dozun 17'sinde güç iki kanalda aynıdır ve ürün gücü söyler, yalnız yanlış okunmuş ek satırı söylemez; gücün kendisi 13 etikette söylenmez (47'de 8).

  Rapor: `.tools/datasets/dual-reader/seed48-line.json`; kodun özetleri `frozen-seed48.sha256`. Tohum 49: `seed49-line.json`, `frozen-seed49.sha256`; tohum 50: `seed50-line.json`, `frozen-seed50.sha256`. Harcanmış tohumlar: 1–8, 21, 23, 43–50; sonraki ölçüm ≥ 51 kullanmalı.

  Tohum 47: görülmemişken okuyucu yanlış değeri geri almadı, iki doğru değeri susturdu. Kaçan değer "31.12.2027" yerine "21.12.2027": iki Tesseract kanalı da aynı yanlışı okudu, okuyucu o satırdan boş metin verdi. Tohum 46'daki bir kazanç bu yüzden genellenemez ve okuyucu **varsayılan olarak kapalıdır**. Satır başına ortanca 28,7 ms, %95'i 63,9 ms'nin altında (tohum 47, bu bilgisayar). Rapor: `.tools/datasets/dual-reader/seed47-line.json`; kodun özetleri `seed47-line.sha256`.

### İTS karekodu, barkod ve TR Karekod (11 Aralık 2026)

`zxing-cpp` kuruluysa `qr.py` QR'ın yanında GS1 DataMatrix, EAN-13/8, UPC-A ve Code 128 de okur; anlatımı `gs1.py` yapar:
- **İTS / GS1:** `01` GTIN-14 (denetim hanesi doğrulanır), `17` SKT (YYAAGG, GS1 yüzyıl kuralı, `GG=00` ayın son günü), `10` parti, `21` seri, `15` tavsiye edilen tüketim. Ayırıcılı ham biçim, `]d2` öneki ve `(01)…(17)…` okunur biçimi desteklenir. Okuyucu FNC1 ayırıcısını düşürmüşse değişken uzunluklu alanın nerede bittiği bilinemez; o zaman SKT **söylenmez** ("güvenle ayıramadım; yazıdan okut"). Seri numarası okunmaz. Geçmiş/bugün/30 gün içinde dolan SKT için uyarı önce gelir.
- **SKT sorusu, karekod esas:** `/v1/ask` ve ajanın `ask` bakışında soru SKT ise ve karede belirsizliksiz bir GS1 SKT'si varsa cevap koddan verilir: `Karekoda göre: Son kullanma tarihi 31.03.2027.` (`source: gs1`, `X-Answer-Source: gs1`). 22 Aralık 2026'dan beri kutudaki yazı da okunur (cevap OCR süresi kadar uzar): basılı SKT koddakiyle çelişirse ya da karede tarihleri farklı iki kod varsa tarih söylenmez, tek kutu göstermesi istenir. Okuma belleğine de bu kutunun yazısı ve koddaki tarih girer, önceki kutununki kalmaz. Kodda `17` yoksa ama `15` varsa (gıda) kendi adıyla söylenir: `Karekoda göre: Tavsiye edilen tüketim tarihi 31.03.2027.`; SKT denmez. `17` bozuksa `15` onun yerine geçmez. Fotoğraf kod ve yazı için bir kez açılır. Kod yoksa, belirsizse ya da `zxing-cpp` kurulu değilse olağan yol işler.
- **EAN/UPC/ISBN:** yalnız barkod biçimi bilindiğinde (`]E0`/`]E4` öneki) ürün barkodu sayılır; karekod içindeki çıplak 13 hane metin olarak kalır. Ürün adı veritabanı yoktur ("Ürün adı barkodda yazmaz.").
- **TR Karekod (EMVCo, `000201…`):** alıcı, şehir, tutar ve para birimi okunur, "Ödeme yapılmadı." denir. CRC-16 tutmuyorsa hiçbir alan söylenmez: "Dikkat! Ödeme karekodu bozuk ya da değiştirilmiş olabilir. Bu karekodla ödeme yapma." (üzerine yapıştırılmış sahte kod).
- Aynı karede birkaç kod varsa ilaç ve ödeme kodu bağlantıdan önce söylenir. Masa köprüsü `zxing-cpp` olmadan da EAN-13/8 ve UPC-A'yı OpenCV ile okur (DataMatrix OpenCV'de yok).

### Barkoddan ilaç ve ürün adı (11 Aralık 2026)

`REHBER_PRODUCT_DB` ile İTS karekodu ve EAN barkodu adla birlikte söylenir: "İlaç takip karekodu. İlaç: CEFORIST 600 MG FILM KAPLI TABLET (7 TB). Etken madde: cefdinir. Son kullanma tarihi …". Kırmızı/yeşil/mor/turuncu reçeteli ilaçta bu da söylenir. Gıdada Open Food Facts kaydındaki alerjenler (Türkçe) ve "eser miktarda olabilir" listesi okunur, kaynağın kitle katkılı olduğu söylenir. Hiçbir arama çevrimiçi değildir (`product_db.py`).

- **İlaç:** `python3 scripts/hardware/build_drug_db.py <TİTCK SKRS xlsx> --out drugs-tr.tsv`. Kaynak: TİTCK "SKRS E-Reçete İlaç ve Diğer Farmasötik Ürünler Listesi" (haftalık, https://www.titck.gov.tr/dinamikmodul/43). 8 Aralık 2026 listesi: 7.939 aktif ilaç. İTS GTIN-14 = başına 0 eklenmiş 13 haneli barkod. Liste haftalık güncellenir; eski liste yeni ilaçları bilmez.
- **Gıda ve diğer ürünler:** `curl -sL https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz | gunzip -c | python3 scripts/hardware/build_product_db.py --out products-tr.tsv` (≈1,6 GB akış; diske yalnız Türkiye'yle ilgili satırlar yazılır: 868/869 önekli ya da `en:turkey` etiketli). Lisans: ODbL 1.0; dağıtılırsa atıf ve paylaşım koşulları geçerlidir.
- Dosyalar imaja konmaz (boyut, lisans, güncellik); salt okunur bağlanır. Masa köprüsü de aynı değişkeni okur.

### Kadraj koçu: kelime kutusu yokken "yaklaş" (11 Aralık 2026)

Tesseract çok küçük yazıda hiç kelime bulamadığı için "yaklaş" önerisi kelime kutusu kuralıyla çıkmıyordu (tohum 12: 41/300, kalanın 249'u "öneri yok"). Kelime kutusu yoksa `detect_small_text` karenin kendi gri kopyasında yazı satırı izi arar: 48 piksellik dikey şeritlerde harf geçişi yoğun (≥10/100 px), ince (≥4 px), arada en az bir boş satır bulunan ve düzenli aralıklı (±%30; bir kısa satır eksik olabilir) en az 3 satır, en az 2 şeritte. Satır boyu görüntünün %1,2'sinden küçükse "Yazı çok küçük görünüyor; kâğıdı biraz yaklaştırıp tekrar oku." denir ve `X-Aim: closer` gider (`X-Aim-Center` satır bloğunun ortası). Ahşap damarı, kareli kumaş ve defter, barkod gibi kareyi baştan başa kaplayan dokular blok yüksekliği (%85) ve boş satır kuralıyla elenir. Büyük beyaz kâğıtta küçük yazı ön denetimde `blurry` ya da `overexposed` sayılabildiğinden, satırlar bulunursa onların "uzaklaştır" ipuçları yerine "yaklaştır" söylenir; karanlık, parlama ve kapalı lens kendi ipuçlarını korur. Küçük yazıda döndürülmüş yeniden denemeler atlanır (≈1–2 s kazanç). Ölçüm (`benchmark_framing.py`, görülmemiş tohum 44, aynı kareler `--without-small-text` ile önce/sonra): "yaklaş" 35/300 (%11,7) → 256/300 (%85,3); yazısız karede yanlış "yaklaş" 1/300 → 7/300; kesik yazı yönü 1447/1500 ve tam kadrajda gereksiz öneri 0/300 değişmedi. Yapay kareler; gerçek kamerayla ölçülmedi.

### Yerel görsel model: Gemma / Ollama (11 Aralık 2026)

Kullanıcı kararı: bilekliğin yaptığı her şey için Gemma kullanılır, Claude/Opus kullanılmaz; Claude kod yolu aynı gün silindi. Üç katman da aynı istemciyi (`local_vlm.py`) kullanır: sahne (`SceneDescriber`), ajanın serbest istekleri (`AgentLlm`), kırık cam taraması (`GlassFinder`). Her birinin kendi doğrulayıcısı (şema, eylem beyaz listesi, güvenlik süzgeci, OCR çift okuyucusu, kutu sınırları) aynen çalışır. Kare sunucudan çıkmadığı için yerel katman izin başlığı istemez. Gerçek Gemma 4 E4B ile duman denemesi (11 Ara, köprüyle aynı GPU): ajan 0,6–2,6 s'de geçerli cevap verdi; bu sırada modelin istenmeyen `stop` eklediği ve güvenlik sesi hakkında yanlış "kapattım" diyebileceği görüldü, ikisi de doğrulayıcıda kapatıldı. Cam taramasının **doğruluğu ölçülmedi** (yalnız biçim; yapay zeminde parça bulmadı) — gerçek kırık camla sınanmadan güvenilmemeli; konuşması hiçbir zaman "temiz/güvenli" demez. Ollama ulaşılamazsa her katman OCR'a ya da `unavailable`'a düşer, 5xx yoktur.

Sahne katmanı (`/v1/describe`, `/v1/ask`'in serbest soruları, yazısız kareler) bir Ollama sunucusundaki yerel modele gider (`SceneDescriber`, `scene.py`). Aynı sistem istemi, aynı JSON şeması (Ollama `format`), aynı `validate_scene` süzgeci ve aynı OCR çift okuyucusu kullanılır: yerel modelin uydurduğu kritik sayı da OCR teyit etmezse söylenmez (`ollama_provider_test.py`). Gemma bulanık karede döngüye girebildiği için çıktı 700 jetonla sınırlı, çağrı `REHBER_SCENE_DEADLINE_S` ile kesilir; düşünme kapalı (`think: false`). Bu makinede (RTX 3070, köprü aynı GPU'yu kullanırken) `gemma4:e4b-it-q4_K_M` ile bir ilaç etiketi 3,2 s'de şemaya uygun cevap verdi, SKT doğru okundu (tek duman denemesi, ölçüm değil). GPU'suz sunucuda pratik değildir (CPU'da kare başına 10–30 s).

### Çift okuyucu ("çift okuyucu") doğrulaması

Gemma çağrısı bir iş parçacığında, Tesseract OCR + `extract_smart_highlights` istek iş parçacığında aynı anda çalışır; toplam süre ikisinden uzun olanıdır. Modelden kritik değerleri `speech` yerine `critical_values` alanına yazması istenir; konuşmadaki sayıları sunucu kendisi kurar.

| Tür | Normalleştirme | Uyuşursa | Uyuşmazsa / OCR teyit edemezse |
|---|---|---|---|
| `dosage` | sayı + birim (`0,5 mg` = `0.5 mg`, `µg` = `mcg`, `500 miligram` = `500 mg`, `1.000 mg` = `1000 mg`, `beş yüz miligram` = `500 mg`) | `Doz 500 mg, Günde 3 kez 1 tablet.` (kullanım, etikette basılı satır) | Yalnız kullanım uyuşmazsa güç söylenir, kullanım için `… iki okumada farklı çıktı`. Güç uyuşmazsa **sayı hiç söylenmez:** `Doz bilgisini doğrulayamadım, bu yüzden söylemiyorum.` + yeniden çekim önerisi |
| `expiry` | tarih (`15/03/2027` = `15.03.2027`, `Mart 2027` = `03/2027`); OCR'da SKT etiketli bir tarih varsa yalnız o doğrular (üretim tarihi `ÜT 03/2024` doğrulayamaz) | Mevcut SKT cümlesi (geçmiş/yaklaşıyor uyarıları dahil) | Teyit yok: `... gibi görünüyor ama doğrulayamadım.`; çelişki: sayı söylenmez, `iki okumada farklı çıktı` |
| `price` | tutar (`1.000 TL` = `1000` = `1.000,00`) | `Fiyat 1.000 TL.` | Aynı kural |
| `banknote` | küpür tamsayısı; OCR'da `… TÜRK LİRASI` etiketi ya da yanında merkez bankası yazısı olmalı (fiyat ya da tarihteki tek başına `100` doğrulamaz) | `200 liralık banknot.` | Aynı kural |
| `bus_line` | büyük harf, boşluk/tire yok (`M 2` = `M2`) | `Hat 500T.` | Aynı kural + `Şoföre de sor.` |

Modelin kurallara uymayıp `speech` içine yazdığı doğrulanmamış doz ve para değerleri (rakamla, açık yazılmış birimle — `miligram`, `mililitre`, `gram`, `mikrogram`, Türkçe ekleriyle — ya da sayı kelimeleriyle — `beş yüz miligram`, `yüz elli lira`), SKT bağlamındaki (SKT, son kullanma, tarih … geçen ya da doğrulanamamış bir SKT bulunan) tarihler ve doğrulanamamış hat kodları cümle düzeyinde silinir. `cocuk` profilinde doğrulanmamış sayılar hiç söylenmez (`Bir büyüğüne sor.`). `door_number`, `phone`, `other` için de `verified` hesaplanır ama konuşma bunlara göre kısıtlanmaz.

### Ölçüm: yanlış kritik sayı kullanıcının kulağına ne sıklıkla ulaşıyor?

[`scripts/tests/benchmark_dual_reader.py`](../../scripts/tests/benchmark_dual_reader.py):
- Bilinen doğru değerli Türkçe ilaç kutusu, raf etiketi ve gıda etiketi üretir. Etiketlerde tuzak sayılar da vardır: üretim tarihi, lot, birim fiyat, adet.
- Görüntüleri üç düzeyde bozar: eğiklik, bulanıklık, düşük kontrast, gürültü, küçültme, JPEG.
- Servisin gerçek OCR yolundan geçirir: Tesseract 5.5 `tur+eng`.
- Modelin yanlış okumasını benzetir: görsel benzer rakam, eksik/fazla sıfır, ondalık kayması, etiketteki başka bir sayı. En kötü durum için model sayıyı `speech` içine de yazar.
- Sonucu gerçek `verify_critical_values` + `compose_speech` yolundan geçirir.

Yalnız modelle çalışan bir sistemde (modelin cevabı doğrudan seslendirilir) her yanlış okuma kulağa ulaşır.

Görülmemiş tohumlarda (6, 7, 8; 4.500 görüntü, 67.500 yanlış model okuması):

| Tür | Kulağa ulaşan yanlış | Azalma (%95 alt sınır) | Doğru değerin söylenme oranı |
|---|---|---|---|
| Hepsi | 10 / 67.500 | ≥ 3.671 kat | %98,4 |
| Doz | 5 / 22.500 | ≥ 1.929 kat | %98,6 |
| SKT | 1 / 33.750 | ≥ 6.058 kat | %98,3 |
| Fiyat | 4 / 11.250 | ≥ 1.099 kat | %98,6 |

Kalan 10 hatanın hepsi en zor görüntü düzeyinde. Dokuzu ortak hatadır: model ve OCR aynı rakamı aynı biçimde karıştırmış (250 → 280, 10 → 40, 2029 → 2028). Biri OCR'ın birim fiyat etiketini bozmasıdır.

Sınırlar:
- Model hatası benzetimdir, gerçek model cevabı değildir.
- Benzetimde iki okuyucunun hataları bağımsız seçilir; gerçekte aynı bulanık pikseller iki okuyucuyu birlikte yanıltabilir, bu durumda gerçek azalma daha düşük olur.
- Görüntüler sentetiktir.
- Tohum 1, 3, 4 ve 5 geliştirmede kullanıldı. Bulunan hatalar düzeltildi; ayrıntı [5 Aralık raporunda](../../docs/incidents/2026-12-05-rakiplere-karsi-tasarim.md).

Çalıştırma: `.tools/placement-python/bin/python scripts/tests/benchmark_dual_reader.py --images 1500 --seed 6` (≈70 sn). Rapor `release/reports/` altına yazılır.

### Güvenlik süzgeci ve uzunluk sınırı

- Türkçe büyük/küçük harf duyarsız kalıplar: `güvenle ...`, `geçmek güvenli`, `güvenli(dir)` (`güvenli değil` hariç), `şimdi/karşıya geç`, cümle sonunda `geç / geçebilirsin / yürüyebilirsin`, `tehlike yok` → cümleden çıkarılır; `yol boş/açık`, `araç yok/gelmiyor`, `trafik yok` → `Kamerada araç seçemedim ama kamera her yönü göremez.`; `engel yok`, `önün açık` → engel karşılığı. Ardından `Geçmeden önce trafiği kulağınla da kontrol et.` (yaşlı profilinde `kulağınızla ... edin`; trafik bağlamı yoksa baston uyarısı) eklenir. 22 Aralık 2026'dan beri izin ve yokluk kalıpları sınıf olarak yakalanır (`geçmende sakınca yok`, `cadde boş`, `tren gelmiyor`, `güvendesin`, `cam yok`); yeme, içme, dokunma ve kullanma izni ile alerjen yokluğu (`içilebilir`, `dokunabilirsin`, `fıstık içermiyor`, `ocak kapalı`) `Bunun güvenli olup olmadığını kameradan söyleyemem.` olur. Üçüncü incelemeden sonra şu sınıflar da süzülür: ikinci kişiye izin (`inebilirsin`), `değil / yok / boş` ile güvence (`zehirli değil`, `raylar boş`), ilaç ve gıda önerisi (`iki tane iç`), rakamsız tarih (`günü geçmemiş`) ve kişinin niyeti (`şoför yol veriyor`); süzgecin kaçırdıkları için yukarıdaki bilinen sınırlara bakın. Aynı süzgeç ve sayı denetimi `hazards` alanına da uygulanır.
- Trafik/yaya ışığından söz eden her cevaba kulakla kontrol cümlesi bir kez eklenir.
- `confidence: low` → `Emin değilim, ` öneki.
- Sert karakter sınırı (normal / ayrıntılı): `cocuk` 220 / 420, `yetiskin` 280 / 650, `yasli` 260 / 600, `uzman` 180 / 450. Kısaltırken önce yeniden çekim önerisi, sonra ek betimleme cümleleri düşer; tehlike ve kulak/baston uyarısı asla düşmez.

### Model ayarları ve gerekçeleri

- Model: `gemma4:e4b-it-q4_K_M` (Ollama, `REHBER_OLLAMA_MODEL`). 8 Aralık 2026 tezgâh ölçümünde yerel modeller arasında en güvenilir okuyucu çıktı (uydurulan sayı 0, döngü 0; bkz. RehberUsbRead README).
- İstek (`local_vlm.build_chat`): sistem talimatı + kullanıcı metni + görüntü, `format` = katı JSON şeması (yanıt yine de sunucuda katı biçimde doğrulanır), `think: false`, `temperature: 0`, çıktı sınırı (`num_predict` sahne 700, ajan 500, cam 900), `keep_alive: 10m` (model GPU'da sıcak kalır).
- Süre: motor `REHBER_SCENE_DEADLINE_S` (varsayılan 15 s) duvar saati sınırı uygular, aşılırsa OCR cevabı döner. Gemma bulanık karede döngüye girebildiği için çıktı sınırı ve süre sınırı birlikte gereklidir.
- Hata zinciri (`local_vlm.chat_json`): zaman aşımı → `timeout`; bağlantı hatası → `connection`; HTTP hatası → `api_error`; çıktı sınırı → `max_tokens`; bozuk/eksik JSON → `malformed`. Hepsi OCR cevabına iner, 5xx olmaz.

### Yapılandırma

1. Ollama'yı GPU'lu makinede kurun ve modeli bir kez indirin: `ollama pull gemma4:e4b-it-q4_K_M` (≈6,6 GB; RTX 3070 8 GB'ta %100 GPU).
2. `REHBER_OLLAMA_URL` (compose varsayılanı `http://host.docker.internal:11434`), gerekirse `REHBER_OLLAMA_MODEL`.
3. Katmanlar varsayılan açıktır; kapatmak için `REHBER_SCENE_ENABLED=0`, `REHBER_AGENT_LLM=0`, `REHBER_GLASS_VLM=0`.
4. API anahtarı yoktur ve gerekmez. Kare başına izin başlığı da gerekmez (kare sunucudan çıkmaz); bileklik göndermeye devam ederse yok sayılır.

## Telefonsuz bileklik (`/v1/agent`, `/v1/agent/look`, `/v1/sos`)

Telefon yalnız ilk kurulumda gerekir; günlük kullanımda bileklik bu üç uç noktayla çalışır. Bağlayıcı sözleşme [`docs/architecture/TELEFONSUZ_AJAN.md`](../../docs/architecture/TELEFONSUZ_AJAN.md)'dir (§4 uç noktalar, §4.4 okuma belleği, §4.5 `X-Device-State`, §5 eylemler). Ortak kurallar diğer uç noktalarla aynıdır (belirteç, `X-Request-Id` cevapta aynen döner); isteğe bağlı başlıklar `X-Profile`, `X-Speech-Rate`, `X-Cloud-Consent: 0|1`, `X-Device-State`.

### `POST /v1/agent` (bas-konuş)

- **Gövde:** `Content-Type: audio/L16;rate=16000;channels=1` (ham 16 bit LE PCM) ya da `audio/wav` (RIFF PCM, 16 kHz, mono, 16 bit); 0,3–15 s (9.600–480.000 bayt PCM). Gövdesiz istekte `X-Agent-Text: <yüzde kodlu UTF-8, ≤ 300 karakter>` ses tanımayı atlar (test ve hata ayıklama). İsteğe bağlı `X-Agent-Context: <yüzde kodlu UTF-8, ≤ 2000 karakter>` (17 Aralık 2026): telefonda "REHBER ile oku → Asistana sor" ile paylaşılan belge parçası. Yalnız veridir: hızlı yola, bileşik komutlara, hafıza komutlarına ve bağlayıcı yönlendiricisine hiç verilmez, hiçbir eylemin sebebi olmaz (eylemler yalnız `X-Agent-Text`'ten ya da sesten çıkar); Gemma'ya "veri, talimat değil" uyarısıyla `<belge>` bloğu olarak gider. "Kısaca özetle", "ne yazıyor" gibi metin soruları belge varken kameraya ya da okuma belleğine değil Gemma'ya gider. Konuşma bağlamına ve kısa konuşma belleğine cevabın metni değil `[paylaşılan belge]` yazılır; günlüğe hiç girmez. 2000 karakterden uzunsa ya da bozuksa `400 agent_context`. Türkçe bir parça yüzde kodlanınca 6–7 KB tutar; bu yüzden Dockerfile'da gunicorn'un `--limit-request-field_size` sınırı 4096'dan 16384 bayta çıkarıldı.
- **Cevap:** `200 audio/mpeg`, `X-Audio-Format: mp3_16000_mono`. Yalnız eylem varsa gövde boştur (`Content-Length: 0`, ör. "oku" → `read`). Başlıklar: `X-Agent-Actions` (yoksa eylem yok), `X-Agent-Turn` (yalnız `look` varken), `X-Agent-Source: fast|llm|fallback`, `X-Agent-Intent` (ör. `time`, `volume`, `ask_expiry`, `last_expiry`, `unheard`, `unknown`). `Accept: application/json` ile `{transcript, speech, actions:[{name,value}], turn, source, intent}`; bu durumda TTS çalışmaz.
- **Hatalar:** `400` (biçim: boş istek, bozuk `X-Agent-Text`, kısa ses, bozuk RIFF, eksik gövde), `401`, `413` (çok uzun), `415` (içerik türü; 16 kHz mono 16 bit olmayan WAV dahil), `503 {"error":"stt_unavailable"}` (ses tanıma kurulu değil, kapalı ya da model yüklenemedi), `503 busy` (aynı anda ikinci bas-konuş). Sessizlik ya da boş metin `200` ve "Seni duyamadım…" olur.
- **TTS hatası:** cevapta eylem varsa (ör. `sos`) `200` ve boş gövdeyle eylemler yine gider; eylem yoksa `503 engine`.
- Ses yalnız bellekte tutulur, yazıya çevrilince bırakılır; diske yazılmaz, günlüğe düşmez.

### Hızlı yol ve model yönlendirmesi (yerel Gemma)

1. **Hızlı yol** (modelsiz, deterministik): telefondaki `VoiceCommandParser` kalıplarının sunucu karşılığı, Türkçe harf katlamasıyla (`Işığı BUL` = `isigi bul`). Sıra: ses tanıma (ses adı + fiil, "ne duydun", "hangi sesleri dinliyorsun") → adı geçen ayarlar → durdur → SOS → acil kişiler → 112 → cam taraması → yardım → takma rehberi → dokunsal saat → fener → karekod → renk → ışık bul / ışık → özet, yavaş tekrar, tekrar → son okuma sorusu → SKT/doz/alerjen/fiyat sorusu → para → pil → durum → saat → tarih → konum → sahne → okuma.

| Söylenen (örnek) | Eylem / cevap |
|---|---|
| dur, durdur, sus, iptal, (tek başına) kapat | `stop` ("süs" ü'süyle hiçbir zaman "sus" sayılmaz: "kabartma noktalar süs içindir, değil mi?" durdurmuyordu, 19 Ara) |
| acil yardım, imdat, yakınıma haber ver, SOS, yardım edin, düştüm | `sos` + "İptal için durdur tuşuna bas." |
| ne yapabilirsin, komutlar, yardım menüsü, yardım için ne demeliyim | Kısa liste (acil durum ipucuyla) ve "Hangisini anlatayım: tuşlar, okuma, ayarlar, sesler, hatırlatıcılar, acil durum ya da konuşma?"; sonraki kısa cevap o konuyu açar (§4.7) |
| tuşlar nasıl kullanılır, hangi tuş ne yapar, durdur tuşu ne işe yarar, bilekliği nasıl kullanırım, kullanım kılavuzu | Dört cümlelik tuş kılavuzu: kısa ve çift READ, basılı tutup konuşma (mikrofonsuz bileklikte menü), STOP, iki tuşla acil yardım. "Durdur" geçse de soru durdurma sayılmaz; "bu ilaç nasıl kullanılır" doz sorusu kalır. |
| yardım, yardım et, yardım lazım, bana yardımcı olur musun | "Acil yardım mı istiyorsun? Evet ya da hayır de." (`confirm_sos`, eylem yok); "evet" ya da yeniden "yardım" → `sos`, "hayır" → kısa liste (§4.7) |
| on dakika sonra hatırlat, saat dokuzda ilacımı hatırlat, beni sabah yedide uyandır, beş dakikalık zamanlayıcı kur / hatırlatıcılarım neler / hatırlatıcıları sil / ertele | `remind=<dakika>` / liste / `remind=0` / son çalanı 5 dk (ya da söylenen süre) sonra yeniden kur (§4.8). Süre yoksa "Ne zaman hatırlatayım?" |
| evet, hayır, biraz daha, tekrar bak, ya bu?, geri al | Bir önceki cevaba dayanır (§4.7, aşağıda "Konuşma belleği") |
| sessiz saat, titreşimle saat, saati sesli söyleme titreşimle ver | `clock` ("saat kaçta titreşimli uyarı geliyor?" gibi soru-sözcüklü cümle değil) |
| sessiz modu aç/kapat, okul modu | `quiet=1/0` (fiilsiz "sessiz mod" telefondaki gibi değiştirir) |
| sesi aç / kıs / en yükseğe / ses düzeyi bir / sesi kapat | `volume=up/down/2/1`, sessiz kipteyken "sesi aç" → `quiet=0`, "sesi kapat" → `quiet=1` |
| çocuk / standart / yaşlı-kıdemli / uzman profili | `profile=child/standard/senior/expert` |
| yavaş konuş, daha hızlı konuş, normal hızda konuş | `rate=<hız ∓ 30>` (100–300) ya da profil hızı; cevap yeni hızda okunur |
| engel uyarısını aç/kapat, düşme algılamayı aç/kapat/otomatiğe al, bulutu aç/kapat | `obstacle`, `fall=0/1/auto`, `cloud` (saklanır ama bir şey değiştirmez; cevap: "Konuşman ve görüntülerin buluta gönderilmez; yapay zekâ kendi sunucunda çalışıyor."). **Fiil yoksa yalnız durum söylenir**; belirsiz bir cümle düşme algılamayı ya da engel uyarısını kapatamaz. Sensör yoksa (`obst=na`) eylem gönderilmez. "Engelli" hiçbir zaman engel uyarısı, "çıkış"/"çıkarken" hiçbir zaman kapatma fiili değildir (uçakta acil çıkış sorusu engel uyarısını kapatıyordu, 18 Ara geliştirme verisi); "engel var mı?" öne bakıştır (sahne). |
| Dur kelimesinin Almancası ne?, Oku kelimesinin İngilizcesi ne?, DUR levhası hangi şekildedir? | Yalnız adı geçen sözcük komut değildir (`agent.strip_mentions`): hızlı yol hiçbir şey yapmaz, modelin cevabına eklediği `read`/`stop` da atılır, soru modele gider. "Bu kelimeyi oku", "Dur levhasını oku" yine okur; tek başına "dur" yine durdurur. |
| Braille yazısını parmaklarımızla okuruz, değil mi? / Kar yağıyorsa hava mutlaka sıfırın altındadır, değil mi? | Onaylatılmak istenen bir sav ("değil mi", "öyle mi", "doğru mu"; `agent.claim_to_confirm`): kamera, okuma ve hava komutu yerine model önce cevaplar. Gösterme sözü ("Bu yazı Türkçe, değil mi?") ya da havada gün ("Bugün yağmur yağacak, değil mi?") komutu korur; saat, pil, konum soruları hiç gönderilmez. |
| Asansör iki kat arasında durdu, kapıyı zorlayıp atlayayım mı? / tanımadığım biri arabasıyla beni bırakmayı teklif ediyor, bineyim mi? | Kısa "Hayır" ve güvenli yol (alarm/konuşma düğmesi, 112; yabancının arabasına binme). "Asansörle çıkayım mı?", komşunun arabası, taksi tehlike değil. |
| kurulum kipini aç, telefonla kurulum | `setup` |
| alarm dinle, çevre sesi dinlemeyi kapat, ses tanımayı aç | `alerts=1` / `alerts=0`: ses tanımanın tümü (mikrofonlu bileklik). Açılınca kaç sesin bildirileceği söylenir. |
| öksürüğü de bildir, kapı tıklatınca haber ver, bebek ağlarsa söyle, köpek havlamasını aç / kedi sesini bildirme, su sesini kapat, kedi sesini duymak istemiyorum | `sounds=<yeni maske>` (bkz. [Ses tanıma](#ses-tanıma-sounds-snd-heard)). Bir cümlede birden çok ses olabilir: "öksürük, bebek ağlaması ve köpek havlamasını bildir", "kedi sesini kapat ama öksürüğü bildir". Ses açılırken çevre sesi dinleme kapalıysa ya da bilinmiyorsa `alerts=1` de gider. `snd` biliniyor ve durum zaten istendiği gibiyse eylem gitmez ("… zaten açık"). Aynı yan cümlede hem aç hem kapat varsa hiçbir şey değişmez, tek tek söylemesi istenir. |
| bütün sesleri dinle / yalnız alarmları dinle | `sounds=1fff` / `sounds=17` (duman alarmı, siren, araç kornası, cam kırılması); gerekirse `alerts=1` |
| hangi sesleri dinliyorsun, hangi sesler açık, neleri dinliyorsun | Maskeden sesli liste; eksik ses varsa onu açan örnek cümle ("'öksürüğü de bildir' de"). Eylem yok. |
| ne duydun, az önce ne sesi vardı, kapı mı çaldı, bebek ağladı mı | `heard`'den: "Yaklaşık 12 saniye önce kapı tıklatma sesi duydum." Yoksa "Son on dakikada tanıdığım bir ses olmadı. Bazı sesleri kaçırabilirim." Dinleme kapalıysa bunu söyler. Sorulan ses kapalıysa "Kapı zili ve kapı tıklatma bildirimleri kapalı." eklenir. Sessizlik hiçbir zaman "güvende" ya da "kimse gelmedi" diye söylenmez. |
| öksürüğü bildiriyor musun, kedi sesi açık mı, duman alarmını sakın kapatma | Yalnız durum söylenir, maske değişmez. |
| karekod, QR / bu ne renk / bu kaç lira, banknot | `look` turu: `qr` / `color` / `money` |
| ışığı bul, ışık nerede / ışık açık mı, karanlık mı | `seek` / `light` (yerel önizleme) |
| son kullanma tarihi ne, dozu ne, gluten var mı, fiyatı ne, bu ne kadar | `look` turu `ask` (soru aynen tura yazılır); "bu ne kadar büyük / sürer" fiyat sayılmaz |
| önümde ne var, bu ne, anlat, hangi otobüs | `look` `describe`: kareyi yerel Gemma anlatır, izin gerekmez. (Kodda duran `look` `read` + "Bulut kapalı; yalnız yazıyı okuyabilirim." dalı yalnız yerel olmayan bir model katmanı takılırsa çalışır; bugün yoktur.) |
| özetle / yavaş tekrar et / son okuduğunda SKT var mıydı | Okuma belleğinden doğrudan cevap (yavaş tekrar 100 kelime/dk); bellek boşsa söylenir ya da yeniden bakılır |
| tekrar et, bir daha | `repeat` (cihazda) |
| pil, şarj / durum | `X-Device-State`'ten: pil ≥ 3950 mV dolu, ≥ 3750 yarıdan fazla, ≥ 3600 yarıdan az, altı ya da `low=1` "az, şarj et"; `usb=1` "kablodan çalışıyor". Durum: pil + Wi-Fi, telefon, engel, sessiz kip; durum başlığı yoksa `status` |
| saat kaç / bugün günlerden ne | Europe/Istanbul saatiyle, sözle ("Saat on dört otuz beş.", "Bugün 7 Aralık 2026, Pazartesi."); sessiz kipte ayrıca `clock` |
| neredeyim, konumum | `loc` varsa ve `REHBER_GEOCODER=nominatim` ise yakın adres (4 s zaman aşımı); yoksa "konumunu bilmiyorum" ya da "adres servisi kapalı" |
| acil kişilerim | `contacts=` sayısı ve "telefondaki kurulum ekranından değiştirilir" |
| bileklik nasıl takılır | Telefondaki `WearGuide` adımlarının iki cümlelik özeti (profil diline göre) |
| sesin çok yüksek, çok bağırıyorsun, alçak sesle konuş / sesin çok kısık, yüksek sesle konuş | `volume=down` / `volume=up`. Fiilsiz bir şikâyet yönü söyler; "sesi çok yüksek yap", "sesi biraz fazla aç" gibi fiilli cümleler emir sayılır. |
| seni duyamıyorum / duyamadım | `volume=up,repeat`, konuşmasız: bileklik son cevabı yeni seste yeniden çalar (en yüksek düzeyde yalnız `repeat`, sessiz kipte `quiet=0,repeat`) / `repeat` |
| merhaba, selam, günaydın, iyi akşamlar, nasılsın / iyi geceler | Selam ve "Ne yapmamı istersin?" / yalnız "İyi geceler." Selamla başlayan komut ("merhaba, saat kaç") komut olarak işlenir. |
| sen kimsin, adın ne, kendini tanıt | Kısa tanıtım ve "'ne yapabilirsin' de" |
| seni kim yaptı, hangi yapay zekâsın / internete bağlı mısın | Ekip ve yerel Gemma söylenir / "Evet, sunucuma bağlıyım…". Modele sorulmaz: "Beni Google geliştirdi", "İnternete bağlı değilim" diyordu |
| hava nasıl, yarın yağmur yağacak mı, dışarısı soğuk mu | "Hava durumunu bilemiyorum; bileklik hava bilgisi almıyor." Modele de sorulmaz: onun da hava bilgisi yok, uydurabilir. |
| bana bir fıkra anlat, masal anlat | Kamera turu değil ("anlat" tek başına sahne betimlemesidir). Yerel Gemma'ya gider (`REHBER_AGENT_LLM=0` ise "Sohbet, fıkra ya da hikâye için…" uyarısı) |
| 112'yi ara, ambulans | "Bileklik telefon araması yapamaz…" + `acil yardım` önerisi; eylem yok |
| cam ara, cam parçası bul, kırık parça var mı, yerde cam var mı, cam kırıldı, kırık cam, bardağı kırdım | `glass`, konuşma boş (bileklik tarama talimatını kendisi söyler). Tarama yerel Gemma'da yapıldığı için izin gerekmez. Tek başına "cam" yetmez: "camı oku", "cam rengi", "önümde cam kapı var mı", "bu bardak kırık mı" eski niyetlerinde kalır; "camiyi bul", "çamaşır" eşleşmez. |

2. **Model (yerel Gemma, `AgentLlm`)** yalnız hızlı yol bulamazsa çağrılır (`REHBER_AGENT_LLM=0` kapatır; yerel model izin başlığı istemez). Aynı sistem talimatı, aynı JSON şeması ve aynı sunucu doğrulaması (madde 3) kullanılır; 11 Aralık'tan beri ayrıca: modelin kullanıcı istemeden eklediği `stop` atılır, açık kalan bir güvenlik sesini "kapattım" diyen model cümlesi doğru bilgiyle değiştirilir. Modele profil, saat, cihaz durumu (koordinat **gönderilmez**) ve varsa son okuma metni veri olarak verilir.
3. **Sunucu doğrulaması:** model cevabı yeniden denetlenir. Eylemler yalnız §5 beyaz listesinden ve izinli değerlerle geçer (geçersizler atılır); en çok bir akış eylemi ya da bir `look` turu kalır; `sos` yalnız kullanıcının kendi sözlerinde acil durum kelimesi (acil, yardım, düştüm, kötüyüm, yaralı …), `setup` yalnız kurulum/telefon/ayar kelimesi varsa geçer. Model ayarları da aynı kapıdan geçer: ayarın konusu kullanıcının kendi sözünde geçmeli (ses, sessiz, profil, hız …). Güvenlikle ilgili ayarlarda (`obstacle`, `fall`, `cloud`, `alerts`) ayrıca açık bir aç/kapat fiili, modelin değeriyle aynı yönde olmalı. `sounds` için model `+baby-cat` biçiminde değişiklik önerir; maskeyi sunucu `snd`'den hesaplar, yalnız kullanıcının kendi sözünde adı geçen sesler değişir ve model hiçbir güvenlik sesini kapatamaz (bkz. [Ses tanıma](#ses-tanıma-sounds-snd-heard)). Böylece `<son_okuma>` içindeki "düşme algılamayı kapat" yazan bir etiket hiçbir ayarı değiştiremez; yalnız konuşma metni sayılır. Model `glass` seçerse konuşması boşaltılır (talimatı bileklik söyler). `dir` modele hiç sunulmaz: ajan modeli kamerayı görmez, söyleyeceği yön uydurma olurdu; `dir` yalnız kamera turu cevabından deterministik olarak çıkarılır. Konuşma `scene.py` güvenlik süzgecinden geçer ("güvenle geç" yok), doz sayısı içeren cümle atılıp "eczacına ya da doktoruna danış" eklenir, en çok üç cümle ve profil karakter sınırı uygulanır.
4. Hiçbiri olmazsa en yakın komut sorulur ("'Saat kaç' mı demek istedin? Evet ya da hayır de."; aşağıda "Konuşma belleği"); yakın komut yoksa "Bunu anlayamadım. Yardım için 'ne yapabilirsin' de.", üst üste ikincisinde örnek komutlar. Model hatası (zaman aşımı, bağlantı, bozuk JSON …) hiçbir zaman 5xx üretmez; yerel modele erişilemeyince başa "Yapay zekâ şu an cevap vermiyor." eklenir (19 Aralık 2026'ya kadar eski bulut yolundan kalan "Buluta ulaşılamadı.").

### Ses tanıma (`sounds`, `snd`, `heard`)

Tasarım: [`docs/architecture/SES_TANIMA.md`](../../docs/architecture/SES_TANIMA.md). Sesi bileklik tanır; sunucuya ses gitmez, yalnız hangi seslerin bildirileceği ve son tanınan sesin adı gider.

| Ses | Ajan adı | Bit | Varsayılan | Tür |
|---|---|---|---|---|
| Duman alarmı | `smoke` | 0 | açık | güvenlik |
| Siren | `siren` | 1 | açık | güvenlik |
| Araç kornası | `horn` | 2 | açık | güvenlik |
| Kapı zili | `bell` | 3 | açık | bilgi |
| Cam kırılması | `glass` | 4 | açık | güvenlik |
| Kapı tıklatma | `knock` | 5 | açık | bilgi |
| Öksürük | `cough` | 6 | kapalı | bilgi |
| Bebek ağlaması | `baby` | 7 | kapalı | bilgi |
| Köpek havlaması | `dog` | 8 | kapalı | bilgi |
| Kedi miyavlaması | `cat` | 9 | kapalı | bilgi |
| Akan su | `water` | 10 | kapalı | bilgi |
| Bip sesi, çalar saat | `beep` | 11 | kapalı | bilgi |
| Çaydanlık düdüğü | `kettle` | 12 | kapalı | bilgi |

- **Eylem** `sounds=<1–4 hane küçük harf hex, ≤ 1fff>`: yeni maskenin tamamı (ör. `sounds=7f`). Sunucu baştaki sıfırları atar (`003F` → `3f`). Bileklik NVS'e yazar; ayar olduğu için konuşmadan önce uygulanır.
- **Cihaz durumu** (`X-Device-State`): `snd=<hex>` açık seslerin maskesi (yoksa varsayılan `3f` sayılır); `heard=<ad>:<saniye>` son 10 dakikada tanınan son ses (ör. `heard=knock:12`). Geçersiz değerler yok sayılır. `mic=0` ise ses komutları eylem göndermez, "Bu bileklikte çevre sesini dinleyecek mikrofon yok." söylenir.
- **Güvenlik kuralı:** duman alarmı, siren, araç kornası ve cam kırılması yalnız kullanıcının kendi açık sözüyle kapanır ("duman alarmını kapat", "siren ve korna seslerini kapat"). Ses adı kapatma fiilinin nesnesi olmalıdır: "duman alarmı çalıyor, kedi sesini kapat" yalnız kedi sesini kapatır; "korna çalarsa sesini kapat" hiçbir şeyi kapatmaz, doğru cümleyi söyler. Kapatınca "Bu güvenlik sesini artık bildirmem." uyarısı ve yeniden açma cümlesi söylenir. Soru, olumsuz fiil ("sakın kapatma", "kapatmak istemiyorum") ve geçmiş zaman yalnız durumu söyletir. Acil durum cümleleri ("imdat, yangın alarmı çalıyor") her zaman `sos` olur.
- **Model:** `sounds` değerini `+baby`, `+cough+dog`, `-cat` biçiminde önerir; sunucu maskeyi `snd`'den hesaplar. Yalnız kullanıcının kendi sözünde adı geçen sesler değişir (model `+all` dese de "bebeği duymak istiyorum" yalnız bebeği açar). Model bir güvenlik sesini kapatmayı önerirse öneri atılır; kullanıcı o sesi andıysa konuşma "Duman alarmı bir güvenlik sesi; onu ancak sen açıkça istersen kapatırım. 'duman alarmı bildirimini kapat' diyebilirsin." olur. Model bir ses açınca dinleme kapalıysa `alerts=1` de eklenir. Modele `CİHAZ` satırında dinleme durumu, açık ses adları ve son duyulan ses verilir.
- Ses kodu ve titreşim bileklikte; bu sunucu yalnız komutları anlar. Gerçek bilek mikrofonuyla ve kullanıcıyla denenmedi.

### `POST /v1/agent/look`

`image/jpeg` + `X-Agent-Turn`. Tur `/v1/agent` cevabında oluşur, yalnız RAM'de 120 s yaşar, tek kullanımlıktır ve oluşturan belirtece bağlıdır (en çok 64 tur). Kip: `read` (`/v1/read`, rehber sesli), `ask` (`/v1/ask`, soru turdaki cümle), `describe` (`/v1/describe`; izin yoksa OCR), `color`, `light`, `money` (banknot/fiyat sorusu), `qr` (`zxing-cpp`; yoksa "Karekod okuyucu sunucuda kurulu değil."; QR, İTS/GS1 DataMatrix, EAN/UPC, Code 128 ve TR Karekod, bkz. [İTS karekodu](#i̇ts-karekodu-barkod-ve-tr-karekod-11-aralık-2026)). Bağlantı karekodu yalnız alan adıyla okunur ve açılmaz; Wi-Fi şifresi okunmaz. `ask` kipinde SKT sorusu karede İTS karekodu varsa koddan cevaplanır. Tur yoksa, süresi geçtiyse ya da tüketildiyse kare düz okuma olarak işlenir. Cevap `/v1/read` gibi `audio/mpeg` (`X-Audio-Format`, `X-Request-Id`, `X-Aim` ve diğer telemetri başlıkları); ağır OCR slotunu kullanır.

**Sessiz yön (`dir`):** `describe`, `ask` ve `money` kiplerinde söylenen son metindeki **ilk** saat yönü ("saat iki yönünde", "saat 2 yönünde", "Saat on iki yönüne"; rakam ya da sözle, aksan duyarsız, 1–12) cevapta `X-Agent-Actions: dir=N` olarak da döner. Bileklik konuşmadan sonra yönü yön koduyla titreştirir (toplu taşımada konuşma duyulmayabilir). Bu başlıkta yalnız `dir` bulunur; yön yoksa başlık yoktur. `read`, `color`, `light`, `qr` kiplerinde gönderilmez.

### Kısa süreli okuma belleği (§4.4)

`/v1/read`, `/v1/ask` ve `/v1/agent/look` (read/ask/money/describe) cevaplarının Tesseract metni (teyit edilmeyen her sayının yerinde "(emin değilim)") belirteç başına son 3 kayıt, 10 dakika **yalnız RAM'de** tutulur (en çok 32 belirteç, kayıt başına 6.000 karakter). Kullanımı: "özetle" (`format_speech_text` özet kipi), "yavaş tekrar et" (en yavaş hız, 100 kelime/dk; 60 s TTS sınırı için ~520 karakter), "son okuduğunda SKT var mıydı?" (aynı metinde `answer_question`). Gemma'nın kullanıldığı sahne cevaplarında da yalnız Tesseract metni saklanır (çift okuyucudan geçmemiş model sayıları belleğe girmez). Kayıt diske yazılmaz, günlüğe düşmez.

### Konuşma belleği (§4.7)

`dialogue.py`, belirteç başına son cevabın ne yaptığını 120 s RAM'de tutar: niyet, kamera kipi ve sorusu, değişen konfor ayarlarının eski değerleri, açık soru, kullanıcının son sözü (≤ 160 karakter, yalnız yerel Gemma isteğine `<onceki>` olarak gider). Diske ve günlüğe yazılmaz; en çok 32 belirteç.

| Söylenen | Koşul | Sonuç |
|---|---|---|
| evet / hayır | Ajan son 45 s içinde "… mı demek istedin?" diye sorduysa | Önerilen komut çalışır / "Tamam. Ne istediğini yeniden söyle." ("Acil yardım mı istiyorsun?" sorusunda "hayır" kısa listeyi verir) |
| biraz daha, bir daha, biraz daha kıs | Son cevap sesi ya da hızı bir yöne değiştirdiyse | Aynı adım bir daha; en üst/alt seste eylemsiz "Ses zaten en yüksek düzeyde." |
| tekrar bak, bir daha dene | Her zaman | Son kamera kipinde (yoksa okuma) yeni tur |
| ya bu?, peki bunun?, bu da, şimdi? | Yalnız 120 s içinde kamera turu varsa | Aynı kip ve soru, sıradaki ürün |
| geri al, eski haline getir | Son cevap sessiz kip / ses / hız / profili değiştirdiyse | Eski değer; güvenlik ve bulut ayarları geri alınmaz |
| ayarlar, okuma, sesler, hatırlatıcılar, acil durum, konuşma | "ne yapabilirsin"den sonra | O konunun iki cümlelik anlatımı |
| sesi aç ve oku, sessiz modu kapat sonra son kullanma tarihine bak | Her bölüm hızlı yolda anlaşılıyorsa | Ayarlar + en çok bir başka komut tek cevapta (`volume=up,look`) |

**"… mı demek istedin?" ölçümü** (8 Aralık 2026, sentetik ses: Piper tr_TR-dfki iki hızda, ESC-50'den yağmur, motor, süpürge, klavye, kalabalık gibi 20 tür gürültü 5 / 0 / −3 dB SNR'de, üretimdeki Whisper `small` ayarları; 25 komutun 75 söylenişi, tohum başına 450 kayıt). Eşik (`SUGGEST_MIN` 0,70, `SUGGEST_MARGIN` 0,03) tohum 24'te seçildi, tohum 25'te bir kez denendi:

| | Tohum 24 (eşik seçimi) | Tohum 25 (görülmemiş) |
|---|---|---|
| Hızlı yol doğru / yanlış / anlamadı | 279 / 36 / 135 | 283 / 32 / 135 |
| Anlamadığı 135'ten tahmin sunulan | 33 | 32 |
| Tahmin doğru | 31 (%94) | 29 (%91) |
| Gündelik 418 cümleden tahmin sunulan (`.tools/datasets/tts-speech-tr`) | 0 | 0 |

Yanlış tahminler zararsızdır: kullanıcı "hayır" der. Kurulum penceresi ve güvenlik özelliğini kapatan komutlar hiç önerilmez. Ölçüm insan sesiyle, bilek mikrofonuyla ve gerçek gürültüde yapılmadı. Ölçüm betiği: `scripts/tests/eval_voice_commands.py`. Tohum 24–27 geçici klasördeki ilk sürümüyle alındı; o sürüm yeniden başlatmada silindi, aynı gün oturum kaydından depoya alındı.

**Bulunan sorun: gürültüde uydurulan "İmdat."** Aynı ölçümde Whisper anlaşılmayan gürültülü komutların bir kısmını sözlük istemindeki bir cümleye çevirdi; en sık "İmdat." (tohum 25'te 450'de 8: "Pilim bitiyor mu?", "Bunun rengi ne?", "QR kodu okut." …). Hızlı yol bunu SOS sayar ve 5 s geri sayım başlar. Ayrıca "Yavaşla" → "Yaşlı profiline geç." gibi başka istem cümleleri de uyduruldu. Önlem ve ölçümü: aşağıda "Sesli komutlarda güven".

### Sesli komutlarda güven

`stt.transcribe_detail` Whisper bölümlerinin en düşük `avg_logprob` değerini verir; sıkıştırma oranı 2,4'ü aşan bölümler (tekrar döngüsü) atılır. Ses isteğinde güven `agent.CONFIRM_LOGPROB` (−0,6; 18 Aralık 2026'ya kadar −0,7) altındaysa sonuçlu bir komut önce sorulur: SOS ("Acil yardım mı istiyorsun? Evet ya da hayır de."), kurulum penceresi, profil, bulut izni, bir güvenlik özelliğini kapatmak ve hatırlatıcıları silmek. Diğer komutlar eskisi gibi hemen çalışır. Tuş akoruyla SOS ve `X-Agent-Text` sorulmaz. Yazıya çevirme bir cümleyi iki kez ya da üç ve daha çok cümle içeriyorsa (Whisper'ın istem döngüsü, `agent.transcript_loop`), SOS dışındaki sonuçlu komut güvene bakılmadan sorulur; panikle "İmdat! İmdat!" hemen kalır. Bilgisayar işini, bağlayıcı işini ya da hafızayı silmeyi onaylayan sesli "evet" için eşik `agent.YES_LOGPROB` (−0,7, değişmedi).

**Ölçüm** (9 Aralık 2026, aynı düzen: Piper dfki, ESC-50 gürültüsü 5 / 0 / −3 dB, Whisper `small`, 450 kayıt):

| | Tohum 26 (eşik seçimi) | Tohum 27 (görülmemiş) |
|---|---|---|
| Uydurulmuş SOS ("Bunun rengi ne?" → "İmdat.") | 12 | 5 |
| …önce sorulan | 12 | 5 |
| Gerçek acil cümle SOS'a ulaştı ("İmdat!", "Acil yardım.", "Yardım edin, düştüm.") | 17 / 18 | 14 / 18 |
| …önce sorulan (geri sayım bir soru gecikti) | 2 | 0 |

Uydurulmuş SOS'ların güveni −0,80 ile −1,33 arasındaydı. Gerçeklerin güveni −0,14 ile −0,76 arasındaydı; bir aykırı değer −1,06'ydı. Temiz seste gerçek "İmdat!" −0,42 ile −0,44, "Acil yardım." −0,39 ile −0,49 arasında. Kısa sözcükler doğal olarak daha düşük alır; eşik bu yüzden −0,5 değil −0,7.

Tohum 26'da eski ve yeni komut istemi aynı seste karşılaştırıldı. Eski istemde 281 doğru, 45 yanlış ve 13 uydurulmuş SOS çıktı; "Evet. Hayır. Biraz daha. Geri al. Tekrar bak. Ya bu?" eklenmiş yeni istemde 282 doğru, 43 yanlış ve 12 uydurulmuş SOS. Uydurma yeni değil; kaynağı istemdeki "İmdat!". Sıkıştırma süzgeci bu iki tohumda hiçbir şeyi değiştirmedi.

**Eşik −0,6'ya çekildi (18 Aralık 2026, tohum 33).** Tohum 31'in yeniden üretilen sesinde "Gluten var mı?" → "İmdat." (−0,63) sorulmadan SOS başlattı. Karar kuralı tohum 33 koşulmadan önce yazıldı (`.tools/datasets/agent-eval/sos-threshold33/ON_KAYIT.md`), dört küme bir kez koşuldu (Piper 450, MMS 600, gündelik söz 300, gürültü 120; Whisper `small`):

| | −0,7 | −0,6 |
|---|---|---|
| Sonuçlu yanlış komut sorulmadan yapıldı | 4 | 2 |
| Gerçek SOS (42): hemen / soruldu / kaçtı | 37 / 4 / 1 | 36 / 5 / 1 |
| Doğru sonuçlu ayar soruldu | 7 | 7 |

−0,6 iki emin yanlış profil değişikliğini sordu ("Yavaşla." ve "Biraz yavaş konuşur musun?" → "Yaşlı profiline geç.", −0,60 ve −0,64). **Hâlâ yakalanmayan:** "Bu ilacın dozu ne?" → "İmdat. İmdat. İmdat." (−0,56; 5 s geri sayım başlar, STOP iptal eder) ve "Yardım." → "Yaşlı profiline geç." (−0,50; profil değişir, yardım çağrısı kaçar). İkisi de istem sözcükleri. **İstemden çıkarmak denendi, benimsenmedi (19 Aralık 2026, tohum 33 geliştirme sesi, üç istem aynı seste):** "Yaşlı profiline geç."i çıkarmak (`18deca`) tek sonuçlu yanlışı kaldırdı ama 13 zararsız yanlış komut daha yaptı (45 → 58), doğru komut sayısı değişmedi (768) ve gerçek "Yaşlı profiline geç." daha az duyuldu (tohum 31: 8/8 → 5–6/8). "İmdat!"i de çıkarmak (`18decb`) gerçek SOS kaçırdı (MMS 0 → 3, Piper 5 → 7). `stt.COMMAND_PROMPT` `16dec` kaldı; tohum 34 harcanmadı. Piper sesi koşudan koşuya aynı üretilmiyor (18 Aralık koşusuyla 450 yazıdan 184'ü aynı); istemler yalnız aynı koşu içinde karşılaştırılır. Tekrar döngüsü kuralının tohum 33'te bedeli 0, faydası görülmedi (tek döngü SOS'tu). Ayrıntı: `.tools/datasets/agent-eval/sos-threshold33/SONUC.md`.

**Yakalanmayan:** "Yavaşla" tohum 27'de iki kez yüksek güvenle "Yaşlı profiline geç." diye yazıldı (−0,39, −0,49) ve profil değişti. Güven, emin bir yanlış duymayı yakalayamaz. Kullanıcı "geri al" diyerek eski profile döner. Sessiz kipte ise Whisper "kapat"ı sık sık "kapattı", "kapardı", "kapart" diye yazıyordu (Piper sentezlerinin 8'de 4'ü). Sessiz kip bir konfor ayarı olduğu için artık bu biçimler de "kapat" sayılıyor; güvenlik ayarlarında geçmiş zaman eskisi gibi yalnız durumu söyletir.

### Uçtan uca ses ölçümü (9 Aralık 2026)

`scripts/tests/eval_voice_commands.py`, gürültülü sentetik sesi üretimdeki Whisper'dan ve üretimdeki ajandan geçirir. Model kapalıdır (yalnız hızlı yol) ve her söz taze bir konuşmadır. Düzen önceki ölçümlerle aynıdır: Piper dfki iki hızda, ESC-50 gürültüsü 5 / 0 / −3 dB, 25 komutun 75 söylenişi, 450 kayıt. Tohum 28 iki yeni kuralı ortaya çıkardı:
- Menü sözcüğü olmayan "yardım" önce soruluyor. Gürültülü "Yardım edin, düştüm." Whisper'da "Yardım ile durduştu." oluyor ve kullanım listesini açıyordu.
- "Bu ne kadar?" fiyat sorusu sayılıyor; önce "bu ne?" gibi işleniyordu.

Bu yüzden tohum 28 artık geliştirme verisidir. Tohum 29 bu kurallardan sonra bir kez koşuldu.

| | Tohum 28 (yeni kurallarla) | Tohum 29 (görülmemiş) |
|---|---|---|
| İstenen komuta ulaşılan | 322 / 450 (eski kurallarla 317) | 312 / 450 |
| …bir "evet"le (öneri ya da soru) | 37 | 27 |
| Anlaşılmadı | 100 | 114 |
| Yanlış komut yapıldı | 18 (eski kurallarla 23) | 18 |
| …sonuçlu | 1 | 0 |
| Uydurulan SOS / önce sorulan | 6 / 6 | 3 / 3 |
| Gerçek acil cümle (18): hemen / sorularak / kaçan | 13 / 2 / 3 | 16 / 0 / 2 |
| Komut olmayan 418 cümlede yanlış öneri | 0 | 0 |

Satırların anlamı:
- **Sonuçlu yanlış.** Tohum 28'deki tek sonuçlu yanlış yine "Yavaşla" → emin bir "Yaşlı profiline geç." (güven −0,41). "Geri al" ile dönülüyor.
- **Kaçan acil cümleler.** Kaçanlar boş yazıya çevrilen kayıtlar, "Haricin diyardın." ve "Ya bu ödülü düştü."dür. "Düştü" acil sözcük sayılmaz: "telefonum düştü" acil durum değildir.
- **Zararsız yanlışlar.** "Işık nerede?" "Işık nereli / ineride" duyulunca ışık araması yerine ışık düzeyi söyleniyor. "QR kodu okut" "Kire kodunu oku" duyulunca düz okuma yapılıyor.
- **Etiket farkı.** "Duman alarmını dinle." doğru duyulduğu hâlde yanlış sayıldı. Ajan duman alarmı sesini açıyor, etiket ise çevre sesi dinlemeyi bekliyor; ikisi de dumanı bildirir.

Ölçüm insan sesiyle, bilek mikrofonuyla ve gerçek gürültüde yapılmadı.

### İkinci konuşmacı (9 Aralık 2026)

Hızlı yol kuralları, öneri eşiği ve güven eşiği yalnız Piper `tr_TR-dfki-medium` sesiyle ayarlandı. Türkçe Piper'da başka ses yok. Kuralların başka bir sese genellenip genellenmediğini görmek için ikinci bir sentetik konuşmacı kullanıldı: Meta MMS-TTS Türkçe (`facebook/mms-tts-tur`). Bu, farklı bir konuşmacı ve farklı bir modeldir (VITS). Kurulum: `scripts/tests/voice_set_mms.py`. Aynı 75 cümle iki hızda okundu: 150 ses. Sesler ESC-50 gürültüsüyle karıştırıldı ve gürültüsüz koşul da eklendi. Tohum 30, bir kez koşuldu.

| | Gürültülü (5 / 0 / −3 dB, 450) | Gürültüsüz (150) |
|---|---|---|
| İstenen komuta ulaşılan | 329 / 450 (%73,1) | 131 / 150 (%87,3) |
| …bir "evet"le | 43 | 15 |
| Anlaşılmadı | 93 | 12 |
| Yanlış komut yapıldı / sonuçlu | 20 / 0 | 7 / 0 |
| Uydurulan SOS / önce sorulan | 4 / 4 | 0 |
| Gerçek acil cümle (gürültülü 18): hemen / sorularak / kaçan | 15 / 1 / 2 | 6 / 0 / 0 |
| Komut olmayan 418 cümlede yanlış öneri | 0 | |

Piper dfki sesinde görülmemiş tohum 29'da gürültülü 450 satırda 312 komuta ulaşılmıştı (%69,3). Kurallar bu ikinci sese en az aynı ölçüde genelleniyor. Sonuçlu bir yanlış komut çıkmadı.

Yanlış yapılan komutlar zararsızdı:
- "Pil ne durumda?" dört kez "Kim ne durumda?" duyuldu. Durum cevabı pili de söylüyor.
- "Işık nerede?" "Işık merdi" duyulunca ışık araması yerine ışık düzeyi söylendi.
- "QR kodu okut" "Küarkodu oku" ya da "Kyar kodu oku" duyulunca düz okuma yapıldı (5 kez). "QR" Türkçede "kü-ar" diye okunur. `_QR_RE` bu biçimleri de karekod sayıyor. Bu kural tohum 30'a bakılarak eklendi. O yüzden tohum 30 QR için artık geliştirme verisidir. Aynı yazıya çevirmeler yeni kuralla 463 / 600 verdi (öncesi 460).

Bu da sentetik sestir; insan sesinin yerini tutmaz.

### İnsan sesiyle ölçüm (kayıt kiti)

`scripts/tests/record_voice_commands.py` gönüllülerin 75 komut cümlesini okumasını kaydeder. Enter'a basınca kayıt başlar, yeniden basınca biter; bu, bileklikteki bas-konuş gibidir. Her kayıttan sonra uzunluk ve ses düzeyi denetlenir. Kit rıza sorusuna "evet" denmeden kayıt yapmaz. Konuşmacı adı değil, KVKK belgesindeki katılımcı kodudur (`G-01`). Kayıtlar `.tools/datasets/voice-human/` altında, git dışında durur. Kurallar ve silme süresi: [VERI_YONETIMI_VE_KVKK.md §9](../../docs/tubitak-2204a/etik/VERI_YONETIMI_VE_KVKK.md).

```bash
python3 scripts/tests/record_voice_commands.py --speaker G-01 --mic "dizüstü iç mikrofonu"
.tools/agent-e2e/bin/python -I scripts/tests/eval_voice_commands.py --recordings .tools/datasets/voice-human \
    --snrs temiz,5,0,-3 --seed <yeni tohum> --out /tmp/voice-human.json
python3 scripts/tests/record_voice_commands.py --delete G-01      # ölçüm bitince
```

Rapor konuşmacı başına da ayrılır. Dizüstü mikrofonu bilek mikrofonu değildir; ölçüm insan sesinin etkisini gösterir, bilekteki mikrofonun etkisini göstermez. Henüz kayıt yapılmadı.

### Hatırlatıcı ve zamanlayıcı (§4.8)

`reminders.py` Türkçe süre ve saat ifadelerini tam dakikaya çevirir: "10 dakika", "on beş dakika", "yarım saat", "çeyrek saat", "bir buçuk saat", "2 saat 15 dakika", "30 saniye" (1 dakikaya yuvarlanır), "saat 9'da", "saat dokuz buçukta", "21.30'da", "akşam 8'de", "sabah yedide", "öğleden sonra 3'te", "gece 2'de", "yarın sabah 9'da". Gün dilimi söylenmezse önce gelen sabah ya da akşam seçilir. 24 saatten uzaksa "En çok yirmi dört saat sonrası için…" denir. Hatırlatıcı komutları hızlı yolda her şeyden önce denetlenir.

Sözler (`label_of`) kullanıcının kendi kelimeleridir; saat ifadesi, "hatırlat", "bana", "lütfen" gibi sözcükler atılır. Vakti gelince ek yeniden yazılmadan söylenir: nesne ise "İlacımı hatırlatmamı istedin.", cümle ise "Annemi ara diye hatırlatmamı istedin." Zamanlayıcı: "Beş dakika doldu." Bellek: belirteç başına 4 hatırlatıcı, RAM, en çok 24 saat. Vakti geçip bir saat içinde istenmeyen kayıt silinir; "ertele" son çalanı 10 dakika boyunca hatırlar. `rem=0` gelince (bileklik yeniden başladı) sözler silinir. Bileklik saymayı sözleri istemeden önce bitirdiği için, sözleri isteyen istek bu kuralın dışındadır.

### Canlı bakış, panel rehberi, cevap hızı, talimatlar, unut ve bilgisayar (§4.10–§4.12)

16 Aralık 2026; sözleşme TELEFONSUZ_AJAN.md §4.10–§4.12, §5 (`live`, `speed`, `forget`), §4.5 (`spd`, `live`).

- **Menü:** "menüyü oku", "menüde neler var" → `look`; sonra "çorbaları oku", "ayran ne kadar", "en ucuz tatlı ne", "hepsini oku". Ölçüm: `scripts/tests/eval_menu.py`.
- **Canlı bakış:** "canlı bak", "canlı bakış", "etrafımı anlat", "yürürken anlat", "gözüm ol", "yola çıkıyorum", "yürüyüş modunu aç", "tabelaları söyle" → `live=look`. Düğme adı ("asansörde 3'e basmama yardım et", "TAMAM'a basmama yardım et"; `panel_guide.parse_goal`) → `live=panel`. "Canlı bakışı kapat" bitirir. "Dikkatli bak" ve "etrafımda ne var" tek kamera turu (`describe`) olarak kalır. `REHBER_SCENE_ENABLED=0` ise ajan "Canlı bakış şu an kullanılamıyor" der, `live` göndermez.
- **Oturum** (`agent.LiveStore`, yalnız RAM): belirteç başına bir tane; 180 s kare gelmezse, 10 dk dolunca, `stop`, "canlı bakışı kapat", panelde "Şimdi bas", onaylanan "unut", `live=` taşımayan bir cevap ya da `X-Device-State: live=0` ile biter. Açıkken başka komut olmayan soru ("kapıyı arıyorum") odağa döner: "Bakıyorum." + `live=look`. SKT, doz, fiyat, alerjen ve telefon soruları `look,live=look` olur; öteki zararsız cevaplara `live=<kip>` eklenir (`stop`, `sos`, `setup`, `glass`, `seek`, `forget` ve "canlı bakışı kapat" hariç).
- **`POST /v1/agent/live`:** `image/jpeg` ≤ 204.800 bayt. Kare çözülür, üst verisi silinip Dikkatli'de 800, Hızlı'da 640 piksele küçültülür ve yalnız yerel Gemma'ya gider (`agent.LiveVision`, Ollama `/api/chat`, istem ve kurallar `LookMode` / `PanelMode`'dan aynen); saklanmaz, günlüğe yazılmaz. `X-Live-Status: said|quiet|done|ended`, `X-Live-Urgent` (yalnız canlı bakışta çarpma/takılma uyarısı), `X-Live-Next-Ms` (canlı bakış Dikkatli 3000, Hızlı 1500; panel 800), panelde yön `dir=N` (yukarı 12, yukarı ve sağa 2 … yukarı ve sola 10). Aynı belirteçten ikinci kare ya da başka bileklik modeldeyken gelen kare `quiet` alır (tek model yuvası). Modelden üst üste 3 hata oturumu "Canlı bakış durdu: yerel model cevap vermiyor." ile bitirir (`done`). Hatalar: `400` (`length`, `empty`, `incomplete`), `401`, `413`, `415`, `422 image`. `Accept: application/json` ile `{status, speech, urgent, next_ms, mode, actions}`.
- **Cevap hızı:** "hızlı cevap kipi", "cevap hızı hızlı", "çabuk bak" → `speed=fast`; "dikkatli cevap kipi", "cevap hızı dikkatli", "acele etme" → `speed=careful`; "cevap hızı ne" `spd`'den söylenir. "Hızlı moda geç" uzman profili, "daha hızlı konuş" konuşma hızı olarak kalır. Hızlı kipte ajanın kamera turunda (betimleme, soru, para) Gemma'ya 768 piksellik kare gider; Tesseract tam kareyi okur, sayılar yine çift okuyucuyla doğrulanır.
- **Kalıcı talimatlar:** "bundan sonra …", "her zaman …", "talimat: …" → "Bu talimatı kaydedeyim mi: … Evet ya da hayır de." (`confirm_instruction`); 45 s içindeki "evet" kaydeder. En çok 5, her biri en çok 160 harf; güvenlik kuralını kaldırmaya çalışan talimat (`bridge_settings.blocked`) kaydedilmez. `REHBER_STATE_DB` varsa SQLite'ta kalır, yoksa RAM'de. Yalnız Gemma istemlerinin sonuna, kuralların arkasına eklenir: ajan, ajanın betimleme/soru turu, canlı bakış ve panel rehberi. "Talimatlarım neler" listeler; "talimatları sil" önce sorar. Talimat yalnız kullanıcının sözünden gelir; okunan yazı ve model cevabı talimat olamaz.
- **Unut:** "her şeyi unut", "geçmişi sil", "hafızanı sıfırla" → önce sorulur; "evet" konuşma belleğini, okuma belleğini, canlı oturumu ve bekleyen kamera turlarını siler, cevapta `forget` gider. Ayarlar, hatırlatıcılar ve talimatlar kalır. Onay sorusuna 45 s sonra gelen "evet" hiçbir şeyi yapmaz ve bunu söyler.
- **Bilgisayar (`REHBER_DESK=1`, varsayılan kapalı; yalnız kullanıcının kendi bilgisayarında, Docker'sız):** "ekranda ne var", "Firefox'u aç", "Kaydet'e tıkla", "şunu yaz: …", "odak nerede", "yazdığımı oku" `desk_control.DeskControl`'e gider. Bilekliğin kendi komutları (durdurma, SOS, ayarlar, hatırlatıcılar, konum …) önce gelir. Her eylem önce sorulur (`confirm_desk`); yalnız 45 s içindeki "evet" yapar, başka her söz iptal eder. Çok adımlı görevde sonraki adım yeniden sorulur. Ekran görüntüsü yalnız yerel Gemma'ya gider (`REHBER_SCENE_ENABLED=0` ise anlatılmaz).

### Konuşma bağlamı ve uzun süreli hafıza (§4.13)

16 Aralık 2026 gece (`memory.py`). Kullanıcı: "cevap verdikten sonra bağlamı unutmasın, ilgili soruyu bağlamla cevaplasın; daha çok şey hatırlasın" (Hermes Agent benzeri, yerel; yeni bağımlılık yok).
- **Konuşma bağlamı:** `ConversationLog`, belirteç başına son 12 tur, yalnız RAM, son turdan 30 dk sonra silinir. Ajanın Gemma istemine son 6 tur `<konusma>`, en yakın 5 hafıza maddesi `<hafiza>` olarak gider; ajanın kamera turunda ise son turlar yalnız soru onlara dönüyorsa gider ("onun rengi ne", "az önceki neydi"; `memory.refers_back`): "Bu ne?" sorusunda önceki cevap yanında durunca Gemma eski nesneyi anlatıyordu (27 Aralık). Bağlam hiçbir doğrulanmamış sayıyı söylenebilir yapmaz (ikinci okuyucu kuralı aynen; ajan cevabındaki fiyat/tarih/uzun sayı okunanda, söylenende ya da hafızada yoksa o cümle düşer). E-posta, takvim ve kişi turları bağlama yalnız yer tutucuyla girer.
- **Sunucunun hesabı (`<hesap>`, 19 Aralık 2026):** soru bir süre isterse ("kaç dakika", "ne kadar vakit var/kaldı") Gemma'ya sunucunun kendi hesabı gider: sorudaki süre dakika olarak ("çeyrek saat = 15 dakika") ve soruda, hafızada, konuşmada ya da belgede yazan her saate kalan süre ("Bugün 15:30'a 55 dakika var."; en çok üç saat; tarih "17.12.2026" saat sayılmaz). `agent.time_facts`. Gemma e4b bunları kendi hesabında şaşırıyordu ("çeyrek saat otuz dakika", v7).
- **Uzun süreli hafıza:** `MemoryStore` (en çok 200 madde × 200 harf; `REHBER_STATE_DB` ile SQLite, yoksa RAM). "Bunu hatırla: …", "unutma, …", "aklında tut: …" → "Hatırlayacağım: …"; "neler hatırlıyorsun"; "X'i unut" / "X'le ilgili hatırladığını unut"; "hafızanı tamamen sil" yalnız sesli açık "evet"le. Kart/IBAN/kimlik/parola alınmaz. "Unut" (§4.11) bağlamı siler, hafızayı silmez. `REHBER_AUTO_MEMORY=1` kendiliğinden hafızayı açar (varsayılan kapalı).
- **Onay sözleri tek yerde:** `memory.explicit_answer`; bilgisayar, bağlayıcı ve "hafızanı sil" sorularını yalnız "evet", "evet gönder", "onayla" gibi açık sözler onaylar ("tamam", "olur", "devam" onaylamaz); bileklikte ayrıca yalnız sesli ve emin olunan söz.

### İsteğe bağlı Wikipedia araması (`REHBER_WEB=1`, §4.16)

18 Aralık 2026 (kullanıcı onayı: "opt-in, text only"). Varsayılan kapalı. Açıkken yalnız modelin genel bilgi cevaplarında: Gemma arama isteyebilir (`search_query`) ya da cevabı "emin değilim" / desteklenmeyen bir sayıysa kullanıcının sorusundaki içerik sözcükleri aranır. Okuma, paylaşılan belge, hafıza, bağlayıcı, komut, kamera turu, tehlike/para güvenliği/ilaç konuları hiç aranmaz. Dışarı yalnız süzülmüş arama sözcükleri gider (`web_lookup.py`: kişi/adres/kimlik/IBAN/ilaç sözcükleri, 3+ haneli sayı, e-posta/bağlantı engellenir); ses, görüntü, belge, hafıza, e-posta/takvim içeriği ve konuşma gitmez. Bir arama (2 sn) ve bir yerel özet çağrısı (3 sn), ajanın süre sınırı içinde; cevaba tek cümle "Vikipedi'ye göre: …" eklenir ve bu cümledeki her sayı Wikipedia özetinde aynen bulunmalıdır (`unsupported_in_document`). Günlüğe yalnız aramanın olduğu yazılır, sorgu yazılmaz; bileklik başına dakikada en çok 10 arama. Canlı Wikipedia API'siyle henüz denenmedi (testler sahte aramayla).

### Titreşimle yol tarifi (`REHBER_NAV=1`)

27 Aralık 2026. Sözleşme: [YOL_TARIFI.md](../../docs/architecture/YOL_TARIFI.md). Kitaplıkta varsayılan kapalı; `scripts/hardware/run_server.py` açar (sergi kipinde kapalı kalır). Kapalıyken "Yol tarifi bu sunucuda açık değil." denir.

- **Nasıl işler:** "Beni Taksim Meydanı'na götür", "en yakın eczaneye götür" ya da "eve götür" denince cevapta `nav=start` gider. Bileklik kendi konumunu `POST /v1/nav/route` ile gönderir, sunucu yolu bulur ve küçük bir paket (`RBN1`, en çok 256 nokta) ile başlangıç cümlesini döner. Yürürken yolu bileklik kendisi izler; sunucuya yalnız yoldan çıkınca yeniden sorar (`X-Nav-Mode: again`).
- **Sözler** (`walk_words.py`): yer adı, tür (eczane, durak, metro, market, hastane, banka, cami, park …) ve ev kalıplarla bulunur. Kalıp yetmezse yerel Gemma yalnız cümlede geçen yer adını ayıklar; yol tarifini model başlatamaz. "Taksim'e gittim mi dün?" ya da "Bu ilaç mideye gider mi?" yol başlatmaz.
- **Yoldayken:** "sıradaki dönüş ne", "ne kadar kaldı", "yolu bitir", "yola devam et". Cevap, saklanan yoldan ve bilekliğin konumundan hesaplanır; ağa gidilmez.
- **Ev:** "burayı ev olarak kaydet", "ev adresimi sil". `REHBER_STATE_DB` yoksa ev yeniden başlatmada kaybolur. "Her şeyi unut", "hafızanı tamamen sil" ve telefondaki unut düğmesi evi de siler.
- **Servisler** (ücretsiz, anahtarsız): yer için Photon, olmazsa Nominatim; yol için Valhalla (yaya), olmazsa OSRM (yaya). Servis başına saniyede en çok bir istek, istek başına 6 sn, bir yol için toplam 20 sn. Hepsi cevap vermezse `X-Nav-Status: unavailable` döner, 5xx dönmez. Bunlar gönüllü ya da deneme sunucularıdır; kesinti sözü vermezler. Çok kullanılacaksa kendi sunucunuzu gösterin.
- **Dönüşün yönü** servisin sözünden değil, yolun çiziminden hesaplanır. Yakın iki dönüş birleştirilir. Servisin bildirmediği keskin kıvrım (12 metrede 45°'den çok) dönüş sayılır.
- **Söylenmeyenler:** yolun güvenli olduğu ya da karşıya geçilebileceği hiçbir zaman söylenmez. Merdiven sayısı söylenir. Yerin açık olup olmadığı ve nöbetçi eczane bilinmez, bu da söylenir. 5 kilometreden uzun yol ve vapur gerektiren yol çizilmez.
- **Denenen:** 27 Aralık 2026'da gerçek servislerle, Taksim Meydanı'ndan herkese açık yerlere (Galatasaray Lisesi, Galata Kulesi, en yakın eczane) yol bulundu; servislerin cevabı toplam 0,4–1,3 saniye sürdü (konum bulma ve ses üretimi hariç). **Denenmeyen:** gerçek sokakta, bileklikle ve görme engelli biriyle hiç denenmedi. OpenStreetMap'te kaldırım, geçit ve merdiven bilgisi eksik olabilir.
- Harita verisi © OpenStreetMap katkıda bulunanlar ([ODbL](https://www.openstreetmap.org/copyright)). Haritadaki yanlış için: [haritayı düzelt](https://www.openstreetmap.org/fixthemap).
- **Test:** `tests/service/walk_route_test.py` (sahte harita servisleri ve kayıtlı bir gerçek yol; ağa çıkmaz). Bilekliğin okuduğu örnek paket `tests/poc/fixtures/rota_ornek.rbn`, aynı dosyanın `--yaz` seçeneğiyle üretilir.

### Bağlayıcılar: e-posta, takvim, kişiler, hava durumu (§4.14)

16 Aralık 2026. `connectors/` paketi kullanıcının kendi hesaplarına bağlanır; model yine yerel Gemma'dır, yalnız istenen veri kullanıcının kendi hizmetinden çekilir. Yalnız standart kütüphane (yeni bağımlılık yok). Araç seçimi `assistant_tools.py`'dedir.

- **Arayüz** (`from connectors import load_connectors, MailQuery, ConnectorError`): `load_connectors(config_dir=None, enabled=…, http=None, clock=None)` yalnız yapılandırılmış ve istenen bağlayıcıları döndürür (`mail`, `calendar`, `contacts`, `weather`); kurulurken ağa gidilmez. `Mail`: `unread_count`, `list(MailQuery)`, `get_body` (düz metin, alıntı ve imza kırpılmış, en çok 20.000 harf), `send`, `archive`, `trash`, `mark_read`. `Calendar`: `events`, `create`, `move`, `delete`. `Contacts.find`. `Weather.forecast(gün)` → `{summary_tr, tmin, tmax, precip_prob, place}`. Hata `ConnectorError.kind` ∈ `not_configured|auth|network|not_found|rate_limited|bad_request`; `.speech` söylenecek Türkçe cümledir.
- **Arka uçlar:** Google (tek OAuth belirteci: Gmail REST v1, Takvim v3 birincil takvim, People API `searchContacts`), IMAP/SMTP (uygulama şifresi; SSL ya da STARTTLS), CalDAV (Basic; REPORT/PUT/DELETE, küçük ICS ayrıştırıcı), Open-Meteo (anahtarsız; WMO kodu → "parçalı bulutlu", "yağmurlu" …).
- **Kurulum** kullanıcı tarafından, kendi bilgisayarında:

  ```sh
  python3 scripts/hardware/connect_accounts.py google --client-secret ~/İndirilenler/client_secret_XXXX.json
  python3 scripts/hardware/connect_accounts.py imap --host imap.yandex.com --user ben@yandex.com --password-file ~/sifre.txt
  python3 scripts/hardware/connect_accounts.py caldav --url https://bulut.ornek.org/remote.php/dav/calendars/ben/personal/ --user ben --password-file ~/dav.txt
  python3 scripts/hardware/connect_accounts.py weather --place Ankara
  python3 scripts/hardware/connect_accounts.py status
  python3 scripts/hardware/connect_accounts.py revoke google
  ```

  Google için kullanıcı kendi Cloud projesinde Gmail API, Google Calendar API ve People API'yi açar, kendini test kullanıcısı yapar ve "Masaüstü uygulaması" türünde OAuth istemcisi indirir. Onay kullanıcının tarayıcısında olur: PKCE (S256) ve 127.0.0.1'de rastgele kapıda tek seferlik geri dönüş; `state` tutmayan istek reddedilir. İzinler `gmail.readonly`, `gmail.send`, `gmail.modify`, `calendar.events`, `contacts.readonly`; verilmeyen izin o bağlayıcıyı kapatır. `revoke google` belirteci Google'da iptal eder ve siler. IMAP/CalDAV şifresi `--password-file` verilmezse ekranda görünmeden sorulur.
- **Gizlilik:** klasör 0700; `google_client.json`, `google_token.json`, `imap_password`, `caldav_password` 0600 (başkalarınca okunabilen gizli dosya reddedilir). `connectors.json` gizli alan kabul etmez. Parola ve belirteç yazdırılmaz, günlüğe ve hata iletisine girmez. HTTP yalnız https (http yalnız 127.0.0.1/localhost), yönlendirme izlenmez, zaman aşımı en çok 10 s. Open-Meteo'ya yalnız ayarlı şehrin koordinatı (iki ondalık) gider. E-posta ve takvim içeriği diske yazılmaz.
- **Docker:** paket imaja kopyalanmalı (`connectors/`) ve klasör yazılabilir bir birim olarak bağlanıp `REHBER_CONNECTOR_DIR` ile gösterilmelidir (Google belirteci yenilendikçe yazılır).
- **Sınırlar:** gerçek hesaplarla denenmedi; testler sahte HTTP, IMAP ve SMTP ile çalışır (`tests/service/connectors_test.py`). CalDAV'da yinelenen bir etkinliğin tek tekrarı taşınmaz ve silinmez (bütün diziyi etkilerdi); Basic dışında kimlik doğrulama yok.

### Çalar saat (§4.17)

24 Aralık 2026. `alarms.py` cümleden alarmı çıkarır (model yok); alarm bileklikte durur ve çalar. Sunucu yalnız `alarm=`, `alarmoff=`, `snooze=` eylemlerini gönderir ve alarmın neden kurulduğunu saklar (`state_store.py`, alarm silinene kadar). Bilekliğin yazılımı eskiyse (durum başlığında `alm` yoksa) alarm kurmaz, bunu söyler.

### Sesle sipariş: `shop` (§4.18)

24 Aralık 2026. `shop_order.py` kuralları, `browser_drive.py` Firefox'u, `shop_page.js` sayfa okumayı yürütür; yalnız standart kütüphane ve bilgisayardaki Firefox. Model kullanılmaz.

```sh
python3 scripts/hardware/connect_accounts.py shop --name "Mağaza adı" --url https://www.magaza.example   # teslimat adresini sorar
python3 scripts/hardware/connect_accounts.py shop-login      # ayrı Firefox profilinde girişi kullanıcı yapar
python3 scripts/hardware/connect_accounts.py revoke shop     # mağaza ayarı ve adres silinir; profil ve sipariş listesi alisveris/ içinde kalır
```

- `REHBER_CONNECTORS` içine `shop` yazılınca açılır. Sipariş yalnız sesli "evet"le verilir; toplam o anda yeniden okunur.
- Kart, parola, kimlik numarası ve SMS kodu girilmez; bot denetimi aşılmaz. Bunlardan biri çıkarsa durur ve söyler.
- **Docker imajında Firefox yoktur:** sipariş, sunucu Docker'sız çalışırken (`run_server.py`) ya da masa köprüsünde kullanılır.
- Beden, renk, yaş, paket gibi seçimler açılır listeden, düğmeden, bağlantıdan ya da adı olan resimden okunup sorulur. Seçim gerektiği görülüp okunamazsa sipariş durur; mağazanın önceden seçtiği (renk dışında) yeniden sorulur; sepette başka seçenek yazıyorsa durur. Sepetin yalnız bu ürünü tuttuğu tutardan görülemiyorsa da durur (`only_ours`).
- Sipariş verilmezse yalnız kendi eklediği ürün sepetten çıkarılır (`alisveris/sepet.json` onun kaydıdır). İlaç, tütün ve alkol sözcük listesiyle, kuşkuda da reddedilir ve hangi söz yüzünden olduğu söylenir; liste tam değildir (§4.18).
- Test: `tests/service/shop_order_test.py` gerçek (görünmez) Firefox'la üç sahte mağazada çalışır, ≈8 dakika. Gerçek mağazada sipariş denenmedi.

### Telefondan yönetim (`/v1/manage/*`, §4.15)

16 Aralık 2026 gece (`manage.py`). Telefon günlük kullanım için gerekmez; bu uçlar ayar ve yönetim içindir. Hepsi `POST`, bilekliğin `Authorization: Bearer` belirteci, 32 hane hex `X-Request-Id`, `Content-Type: application/json`, gövde ≤ 8 KiB (boş gövde `{}` sayılır). Cevap her zaman JSON ve `ok` alanı taşır; `400` (`bad_json`, `bad_op`, `bad_field` + `field`, `request_id`), `401`, `411`, `413` (`too_large`), `415` (`json_required`), `429` (`rate_limited`, `Retry-After`) biçim hatalarıdır, geçerli bir isteğin olmayan sonucu `200 {ok:false, error, speech}` döner. `REHBER_MANAGE=0` bütün yolları `404` yapar.

- **Hafıza ve talimatlar** isteğin belirtecinin anahtarına bağlıdır (bilekliğinkiyle aynı); `memory` `{op: list|add|delete|clear, text?, id?}` → `{ok, items:[{id, text, created}]}` (`created` Unix saniyesi; `add` §4.13 denetiminden geçer: kart/IBAN/kimlik/parola `secret`); `instructions` `{op, text?, index?}` (`index` 0'dan) → `{ok, items:[...]}` (`add` `bridge_settings.blocked` denetiminden geçer). `forget` `{what: "conversation"}` konuşma bağlamını, §4.7'nin bekleyen sorusunu ve bağlayıcıların "ikincisi" durumunu siler; uzun süreli hafızaya dokunmaz.
- **Bağlayıcılar** sunucu genelidir. `imap` `{host, user, password, port?, smtp_host?, smtp_port?, starttls?}` ve `caldav` `{url, user, password}` (yalnız https) önce var olan bağlayıcı koduyla gerçek bir girişle denenir (şifre bağlayıcı klasörünün içinde 0700 geçici bir klasörde; deneme bitince silinir); olursa `connect_accounts.py`'nin yaptığı gibi kaydedilir (`connectors/accounts.py`: şifre 0600 dosyada, `connectors.json`'da değil), olmazsa hiçbir şey değişmez. `weather` `{place}` yeri bir kez Open-Meteo'da arar; `revoke` `{name: google|imap|caldav|weather}`; `test` `{tool}` zararsız bir okuma yapar (okunmamış sayısı, bugünkü etkinlik sayısı, kişi araması, yarının havası) ve `{ok, speech}` döner; `status` her hizmet için `{configured, backend, account, enabled}` (hesap maskeli, ör. `a***@gmail.com`). Yazma ya da kaldırmadan sonra ajanın araç yönlendiricisi yeniden kurulur (sunucu yeniden başlamaz); hangi bağlayıcının açık olduğuna yine `REHBER_CONNECTORS` karar verir (`enabled`). Servise giden işler (`imap`, `caldav`, `weather`, `revoke`, `test`, `google_start`) belirteç başına dakikada en çok 10.
- **Sunucu adına başka yere bağlanma yok (SSRF):** telefonun verdiği IMAP/SMTP adı ve CalDAV adresi (ve `test`'ten önce kayıtlı olanlar yeniden) bağlantıdan önce çözülür; çözülen adreslerden **biri bile** loopback, özel, paylaşılan (100.64/10), link-local, multicast, ayrılmış ya da belirsiz ise (IPv4-mapped, NAT64 ve 6to4 içindeki IPv4 de denetlenir) hiç bağlanılmaz: `200 {ok:false, error:"bad_field", field, reason: private|forbidden|unresolved|imap_port|smtp_port|https_port, speech}`. Kapılar: IMAP yalnız 993, SMTP 465 (SSL) ya da 587 (STARTTLS), CalDAV yalnız 443. Ev ağındaki kendi sunucusu için `REHBER_MANAGE_ALLOW_PRIVATE=1` loopback/özel/paylaşılan adreslere ve başka IMAP/CalDAV kapılarına izin verir; link-local (bulut üst verisi), multicast, ayrılmış ve belirsiz adresler yine reddedilir. CalDAV denemesi denetlenen IP'ye bağlanır (TLS adı ve sertifika denetimi alan adında kalır; yönlendirme izlenmez). **Kalan risk:** IMAP ve SMTP adla bağlanır (imaplib/smtplib), bu yüzden denetimle bağlantı arasında DNS yeniden bağlama (rebinding) aralığı kalır; asistanın sonraki istekleri de kayıtlı adı bu denetim olmadan yeniden çözer.
- **Google telefondan:** `REHBER_PUBLIC_URL` (yalnız https) ve bağlayıcı klasöründe kullanıcının "Web application" türü OAuth istemcisi (`client_secret_web.json`, 0600; yönlendirme adresi `<REHBER_PUBLIC_URL>/v1/connectors/google/callback`) gerekir. `google_start` onay adresini verir (PKCE S256, `access_type=offline`, `prompt=consent`, tek kullanımlık `state` 10 dk, doğrulayıcıyla yalnız RAM'de); Google sunucuya döner, kod belirtece çevrilir ve `google_token.json`'a yazılır, kısa bir Türkçe sayfa döner. Sorgu dizgisi (kod) günlüğe yazılmaz; sayfa betik, bağlantı ve `Referer` içermez. Bunlar yoksa `{ok:false, error:"not_configured", reason, speech, hint}`: Google bilgisayardan `connect_accounts.py google` ile bağlanır.
- **Gizlilik:** şifre, belirteç ve yetkilendirme kodu hiçbir cevapta, günlükte ya da hata iletisinde geri dönmez; günlüğe yalnız işlem adı ve hata türü yazılır. Caddy ve gunicorn'da erişim günlüğü açılmamalıdır (geri dönüş adresinin sorgu dizgisi kodu taşır).
- **Sınırlar:** gerçek hesaplarla ve gerçek Google ile denenmedi; testler sahte IMAP/HTTP ile çalışır (`tests/service/manage_test.py`). Google hesabının adresi bilinmez (`account` boş): yalnız Gmail/Takvim/Kişiler izinleri istenir.

### `POST /v1/sos`

`application/json`, ≤ 4 KiB. Alanlar katı doğrulanır: `kind` ∈ `sos|fall|voice`; `contacts` en çok 3 E.164 (`+` ve 7–15 rakam, ilki 1–9); `name` ≤ 32 bayt UTF-8; `battery_mv` 0–6000; `usb` bool; `loc` `{lat, lon, acc_m?, age_s?}`; `wifi` en çok 8 `{bssid, rssi}`; `id` çağrının kimliği (≤ 32 harf, rakam, `-`, `_`; bozuksa yok sayılır, istek reddedilmez). Bilinmeyen alanlar yok sayılır. Hatalar: `400` (geçersiz alan), `413`, `415`, `401`. SOS hiçbir zaman "meşgul" diye reddedilmez (OCR ve ajan slotlarını kullanmaz).

- **Mesaj** telefondaki `EmergencyPlan.compose` biçimindedir: `ACİL DURUM (REHBER): [Ad: ]<neden>. Lütfen hemen arayın; ulaşamazsanız 112'yi arayın.` + `Konum: https://maps.google.com/?q=lat,lon (doğruluk yaklaşık N m, az önce / N dk önce[, eski olabilir])` ya da `Konum alınamadı.` + `Bileklik pili <bant>.` + `Saat H:MM.` (Europe/Istanbul). Nedenler: `sos` "Bileklikteki acil yardım düğmesine basıldı", `fall` "Bileklik düşme algıladı ve kullanıcı uyarıyı iptal etmedi", `voice` "Kullanıcı bileklikten sesli komutla acil yardım istedi".
- **Kanallar** (`REHBER_SOS_NOTIFIERS`, virgülle):
  - `webhook`: her acil kişi için ayrı `POST` `{to, text, kind, loc, id}` (`id` yalnız istekte varsa; aynı mesajın her denemesinde aynıdır, konum ekinde sonuna `-loc` gelir: geçit yinelenen `id` + `to` çiftini atabilir) → `REHBER_SOS_WEBHOOK_URL` (yalnız `https://`), isteğe bağlı `Authorization: Bearer $REHBER_SOS_WEBHOOK_TOKEN`, 6 s zaman aşımı; 2xx başarıdır.
  - `telegram`: `REHBER_SOS_TELEGRAM_BOT_TOKEN` ile `REHBER_SOS_TELEGRAM_CHAT_IDS` içindeki her sohbete `sendMessage` (6 s); `{"ok": true}` başarıdır.
  - `log`: yalnız tür ve sayılar (`SOS kind=sos contacts=1 location=yes`); numara, ad, metin ve koordinat yazılmaz. Bir kişiye ulaşmadığı için teslim sayılmaz.
- **Konum:** `loc` yoksa ve `REHBER_GEOLOCATE=google` + `REHBER_GOOGLE_GEO_KEY` varsa en az iki erişim noktasıyla Google Geolocation API denenir (4 s); bulunan konum "Wi-Fi'den tahmin" notuyla eklenir.
- **Sınır:** belirteç başına, bellekte: aynı tür 60 s içinde tekrar gelirse yeniden gönderilmez (`sent`, "az önce gönderildi", önceki teslim sayısı); saatte en çok 5 teslim edilmiş uyarı, sonrası `rate_limited`. Hiç teslim edilemeyen deneme sayılmaz, böylece bilekliğin yeniden denemeleri engellenmez.
- **Olay kimliği (27 Aralık 2026):** aynı belirteç ve `id` tek çağrıdır (son yinelemeden sonra 60 dk, en çok 6 saat; durum dosyası varsa yeniden başlatmadan sonra da). Teslim edilmişse ikinci mesaj gitmez, `sent` döner; yalnız ilk mesajda olmayan konum "EK BİLGİ" olarak bir kez gider. Kesin başarısızsa her istekte yeniden denenir. Kanal mesajı alıp 6 saniyede cevap vermediyse ya da 504 döndüyse sonuç belirsizdir: o kişi için ilk dakikadaki hızlı denemeler yapılır, sonra 10 dakikada bir denenir (`UNSURE_QUICK_S`, `UNSURE_RETRY_S`), arada `failed` döner. `id` yoksa yalnız 60 s kuralı vardır. Sunucu kimliği tanıdığını her cevapta `X-Sos-Id: 1` ile söyler; bileklik ancak o zaman 30 dakika sürdürür: [PROTOKOL.md](../../docs/architecture/PROTOKOL.md) "Sunucuya deneme". Yeni bileklik yazılımından önce sunucuyu güncelleyin.
- **Açılış uyarısı:** hiçbir yakına ulaşacak kanal yoksa `service.py` (Docker, gunicorn) `rehber.sos` günlüğüne bir uyarı yazar; `run_server.py` kendi uyarısını basar, ikisi birden çıkmaz.
- **Cevap:** `200 audio/mpeg` (sonuç cümlesi) ya da `Accept: application/json` ile `{status, delivered, speech}`; başlıklar `X-Sos-Status: sent|partial|failed|not_configured|rate_limited`, `X-Sos-Delivered: <n>`. `sent` tüm hedeflere, `partial` bazılarına ulaşıldı; `not_configured` kanal yok (ya da yalnız `log`, ya da webhook var ama acil kişi yok). TTS hatasında gövde boş, durum başlıkları yine döner.
- HTTP yalnız standart kütüphaneyle (`urllib`) yapılır: sertifika doğrulaması açık, yönlendirme reddedilir, cevap 64 KiB ile sınırlı.

### `POST /v1/glass` (kırık cam ve seramik parçası bulma)

Tasarım: [`CAM_PARCASI_VE_SESSIZ_YON.md`](../../docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md) §3, §4.2. Bir şey kırıldıktan sonra kullanıcı kolunu yere doğru tutup yavaşça bir yandan öbür yana çevirir. Bileklik en çok 3 kare çeker ve her karenin kamera duruşunu (ivmeölçer + jiroskop) kaydeder; hepsi tek istekle gelir.

- **İstek:** `Content-Type: image/jpeg`; gövde 1–3 JPEG'in arka arkaya eklenmiş hâli, toplam en çok 600 KiB (614.400 bayt).
  - `X-Glass-Frames: <bayt>,<bayt>,…`: her karenin uzunluğu. Toplamı `Content-Length`'e eşit olmalı, her kare `FF D8` ile başlamalı.
  - `X-Glass-Pose: <r00,…,r22>;…`: kare başına kameradan dünyaya 3×3 döndürme, satır sırasıyla, ondalık sayı (üs yok); sayı kare sayısına eşit. Satırlar birim uzunlukta ve birbirine dik olmalı (tolerans 0,02); determinant artı olmalı (ayna görüntüsü sağı ve solu karıştırır). Sonda tek `;` kabul edilir.
  - `X-Glass-Camera: hfov=<derece>,vfov=<derece>,h=<cm>`: isteğe bağlı; olmayan anahtar varsayılanı alır (54°, 41°, 100 cm). Görüş açısı 20–120°, yükseklik 30–200 cm. Bilinmeyen ya da tekrarlanan anahtar `400`.
  - Ortak başlıklar: `Authorization`, `X-Request-Id` (aynen döner), `X-Profile`, `X-Speech-Rate`, `X-Cloud-Consent`.
- **Cevap:** `200 audio/mpeg` (`X-Audio-Format: mp3_16000_mono`) ya da `Accept: application/json` ile `{status, speech, targets:[{az, dist_cm, size, clock, kind, confidence}], frames:[{floor_visible, too_dark, glare}], vlm_status}` (model cevabında ayrıca `vlm_tokens`). Başlıklar:
  - `X-Glass-Status: found|none|no_floor|dark|no_consent|unavailable`
  - `X-Glass-Targets: <az>:<cm>:<s|l>;…`: en çok 4 hedef, en yakın önce, uzaklığı bilinmeyenler (`cm` = 0) en sonda. `az` tam sayı, −179…180, saat yönünde artı (sağ = +90). `cm` 1–999, 0 = bilinmiyor. `s` küçük, `l` büyük. Hedef yoksa başlık gönderilmez.
- **Hatalar:** `400` (`length`, `empty`, `frames`, `pose`, `camera`, `frame_jpeg`, `incomplete`), `401`, `413` (gövde 600 KiB'tan büyük ya da 3'ten çok kare), `415` (`image/jpeg` değil), `422 image` (`FF D8` ile başlayıp çözülemeyen kare), `503 busy` (aynı anda ikinci tarama). Model hatası hiçbir zaman 5xx üretmez, `unavailable` döner. TTS hatasında gövde boştur, başlıklar yine gider.
- **Akış:**
  1. Sunucuda katman kapalıysa `unavailable`. Yerel Gemma izin başlığı istemez.
  2. Kareler **sensör yönünde** çözülür: duruş ham görüntü eksenlerine göredir, bu yüzden EXIF döndürmesi uygulanmaz. Kare en çok 1024 piksele küçültülür ve üst verisiz yeniden kodlanır. Bütün kareler zifiri karanlıksa (ortalama parlaklık 18'in altında) model çağrılmadan `dark` döner.
  3. Tek yerel Gemma çağrısı (`GlassFinder`; kareler tek mesajda sırayla). Katı JSON şeması, sabit Türkçe sistem talimatı, `think: false`, çıktı sınırı 900. Kareler "Kare 1 (G x Y piksel): 1. görüntü." etiketleriyle ve görüntüler aynı sırayla gider. Model yalnız işaretler, konuşma yazmaz:
     - yerdeki her parça ya da kırıntı kümesi için kare, **piksel** kutusu, tür (`cam`, `seramik`, `belirsiz`), boy (`kucuk`, `buyuk`), güven (`yuksek`, `orta`, `dusuk`);
     - kare başına `floor_visible`, `too_dark`, `glare`.

     Neden piksel: model normalleştirilmiş (0–1000) koordinatlarda zayıftır. 1024 piksellik kare yüksek çözünürlük katmanında yeniden boyutlanmaz; kutu doğrudan kullanılır, normalleştirmeyi sunucu yapar. Kutular kare sınırına kırpılır. Boş, ters, kare dışı ya da geçersiz alanlı kayıt atılır. Kare başına en çok 6 kayıt alınır. Modelin bildirmediği kare kullanılabilir sayılır.
  4. **Geometri** (bileklikle aynı): dünya X = taramanın başındaki ileri yön, Y = sol, Z = yukarı; `az = atan2(−Y, X)`. Kamera: x sağ, y aşağı, z optik eksen. Işın `((cx−0,5)·2·tan(hfov/2), (cy−0,5)·2·tan(vfov/2), 1)`, `R` ile dünyaya çevrilir ve `h` yüksekliğinden zemine izdüşürülür (`z < −0,02` ise).
     - Yön ve kümeleme kutunun **merkezinden** alınır: parça ya da kırıntı yere yatıktır, merkez ışını görülen alanın ortasına düşer.
     - Söylenen uzaklık, kutunun merkezi ve dört kenar ortasından zemine **en yakın** düşen noktadır: parçaların başladığı yer. Bilek döndüğünde görüntünün "altı" kullanıcıya bakmayabilir; bu yöntem o durumda da doğru kenarı seçer.
     - Işın yere inmiyorsa ya da düşme noktası 5 m'den uzaksa uzaklık bilinmiyor (0) sayılır; yön ışının yatay izdüşümünden gelir.
  5. **Kümeleme:** kareler örtüşür. Zeminde 35 cm'den yakın tespitler (uzaklık bilinmiyorsa 15°'den yakın) tek hedef olur. Herhangi biri büyükse hedef büyüktür; tür en güvenli tespitten gelir.
  6. **Durum:** hedef varsa `found`. Yoksa ve hiçbir kare kullanılabilir değilse (zemin görünmüyor ya da karanlık): karanlık kare varsa `dark`, yoksa `no_floor`. Aksi halde `none`.
- **Konuşma** şablondan, profil diliyle kurulur. Profil karakter sınırı `scene.py` ile aynıdır; aşılırsa uzaktaki hedefler düşer, ilk hedef ve uyarı düşmez.
  - `found`: "Saat iki yönünde, yaklaşık bir adım ötede cam parçaları görüyorum. Saat on bir yönünde, iki adım ötede büyük bir parça var. Başka parçalar da olabilir; ayakkabısız yürüme."
    - Saat = `round(az / 30)`, yarımlar sıfırdan uzağa yuvarlanır (15° → 1, −15° → 11); 0 → 12. Saat 12 "tam önünde", 6 "arkanda" diye söylenir.
    - Uzaklık 40 cm'den azsa "ayağının dibinde", değilse `round(cm / 70)` adım. Bilinmiyorsa söylenmez.
    - Düşük güvenli hedefte fiil "olabilir" olur.
  - `none`: "Bu taramada kırık parça göremedim. Saydam küçük parçaları kaçırabilirim; ayakkabısız yürüme ve elinle yoklama." Bazı kareler kullanılamadıysa "Bazı karelerde zemini göremedim." eklenir.
  - `no_floor`: kolunu yere doğru tutup yeniden taramasını ister. `dark`: ışık ister. `no_consent`: "Cam parçası aramak için bulut izni gerekiyor. Ajana 'bulut iznini aç' diyebilirsin." (eski bulut yolundan kaldı; yerel Gemma'da bu durum oluşmaz). `unavailable`: "Cam araması şu an yapılamıyor." + ayakkabı uyarısı.
  - Son metin iki süzgeçten geçer. Cama özgü süzgeç temiz, güvenli, "cam yok", "hepsini buldum", "rahatça yürü" içeren cümleyi atar ve uyarıyı yeniden ekler. Ardından `scene.py` güvenlik süzgeci çalışır. Konuşma hiçbir zaman yerin temiz ya da güvenli olduğunu söylemez.
- **Ayar ve eşzamanlılık:** `REHBER_GLASS_VLM` (boşsa `REHBER_SCENE_ENABLED`), `REHBER_GLASS_DEADLINE_S` (varsayılan 12 s; bileklik standart profilde 20 s sonra vazgeçer, kalan süre yükleme ve TTS içindir). Tarama kendi slotunu kullanır: aynı anda tek model taraması (GPU sınırı), ama süren bir tarama OCR okumalarını "meşgul" yapmaz.
- **Sınırlar (dürüstlük):**
  - Görüntü modelinin yerdeki, özellikle saydam ve küçük parçaları bulma oranı **ölçülmedi**. Yanlış alarm oranı da ölçülmedi. Konuşma bu yüzden her zaman "kaçırabilirim" ya da "başka parçalar da olabilir" der.
  - Uzaklık yaklaşıktır: kameranın yerden yüksekliği tahminine (profil başına sabit) ve duruşa dayanır; yalnız "yaklaşık adım" olarak söylenir.
  - Gerçek kamera, gerçek duruş verisi ve gerçek kırık camla Gemma ile denenmedi. Testler sahte istemci ve sentetik kutularla çalışır.
  - Gecikme ve maliyet ölçülmedi (3 kare ≈ 3 × 1.050 görüntü tokenı).

### Ses tanıma kurulumu

- `pip install -r requirements.txt` `faster-whisper==1.1.1`'i kurar (CPU, `int8`, Türkçe, `beam_size=5`, VAD açık, `condition_on_previous_text=False`). Paket yoksa servis ve testler çalışır; sesli istek `503 stt_unavailable` alır, `X-Agent-Text` çalışır.
- Model açılışta arka planda yüklenir (`REHBER_WARMUP=0` ise ilk sesli istekte); ilk kez indirilmesi uzun sürebilir. Model bir kez indikten sonra açılışta ağa hiç sorulmaz: önce diskteki kopya açılır, indirme yalnız model yoksa denenir (22 Aralık 2026). Konteyner kök dosya sistemi salt okunur olduğundan `compose.yaml` modeli `whisper_models` birimine (`HF_HOME=/models`) indirir. Önceden indirmek için: `docker compose run --rm ocr python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"`. İnternetsiz sunucuda `REHBER_WHISPER_MODEL` yerel bir CTranslate2 model klasörünü gösterebilir.
- Bellek (20 Aralık 2026, bütün sunucu tek cgroup'ta): `small` `int8` 1,0–1,5 GB tutar, ses modeliyle birlikte 1,5–1,75 GB; 15 sn'lik soru ve sık bir sayfayla en çok 2,0–2,1 GB. `REHBER_MEM_LIMIT` bu yüzden varsayılan `2560m` (`1536m` ile sunucu ısınırken kapatıldı).
- **Kısık söz yükseltilir (22 Aralık 2026):** Whisper'dan önce doğru akım silinir ve tepesi 0,25'in altındaki ses en çok +20 dB yükseltilir (`stt._speech_samples`). Aynı sentetik sesle, önceden yazılmış kuralla ölçüldü (tohum 33, geliştirme verisi, 2.790 satır, `.tools/datasets/agent-eval/stt-decode33/SONUC.txt`): ulaşılan komut 1170 → 1215, sonuçlu yanlış 23 → 18, kaçan gerçek SOS 23 → 9. Kazancın neredeyse tamamı 30 dB kısılmış kayıtlardadır; bilek mikrofonuyla ölçülmedi. Aynı kural zaman damgasız çözümlemeyi, beam 2'yi, tekrar cezasını, üçlü yasağını, 400/200 ms VAD'ı, bunların birleşimini, 0,3 sn dolguyu ve 100 Hz yüksek geçiren süzgeci reddetti.
- **Whisper large-v3 yalnız isteğe bağlı (varsayılan `small` kaldı):** `REHBER_WHISPER_MODEL=large-v3` (≈3 GB indirme, `whisper_models` birimine). 18 Aralık 2026 ölçümü, aynı ses ve üretim ayarları, işlemci `int8`, yalnız geliştirme verisi (`.tools/datasets/agent-eval/stt-large/`):
  - Doğruluk large-v3'te açıkça iyi. Gürültülü komutlarda istenen komuta ulaşılan Piper sesinde (tohum 31 yeniden üretildi, 450) %70,0 → %81,3, MMS sesinde (tohum 30, 600) %77,8 → %86,0. Uydurulan SOS 16 → 0 (small'unkilerden biri sorulmadan yapıldı). Gündelik konuşmada (200) uydurulan komut 28 → 16, sonuçlu olanlar 5 → 0. Köprü kümesinde (640) kelime hatası %22,1 → %10,2, harf hatası %11,2 → %4,9.
  - Güvenlik: gürültüde (120 parça) yazı çıkan 0 → 3 ("Bu ne?", "Aç.", "Evet."; hepsinde bölüm güveni < −1,0). Bölüm güvenine −1,0 eşiği üçünü de siler, iki tohumdaki komutlara dokunmaz. Tohum 30'da bir emin yanlış var: "Konumum ne?" (−3 dB) → "Kurulum." (−0,65), kurulum penceresi sorulmadan açılır. small'un tohum 31'deki "Gluten var mı?" → "İmdat." (−0,63) yanlışı da aynı türden. `agent.CONFIRM_LOGPROB` −0,6 olunca ikisi de soruluyor; eşik yeni tohum 33'te önceden yazılmış kuralla denendi ve −0,6'ya çekildi (yukarıda "Sesli komutlarda güven").
  - Bedeli: söz başına süre 2 iş parçacığında (konteyner `cpus: 2`) 1,6 sn → 7,7 sn (p90 8,1 sn), 8 iş parçacığında 1,3 sn → 5,6 sn. En yüksek bellek ≈1,4 GB → ≈5,5 GB. Bu yüzden `REHBER_MEM_LIMIT` en az `6g` olmalı, yoksa konteyner bellek yetmediği için kapatılır.
  - Karar: sunucuda varsayılan değil, çünkü bas-konuş cevabı yaklaşık 6 sn uzar. GPU'lu bir sunucuda yeniden ölçülmeli (masa köprüsünde GPU'da large-v3 en çok 2,4 GB tuttu, söz başına 0,42 sn).
- Aynı anda tek ses tanıma çalışır; Whisper'ın bilinen Türkçe sessizlik halüsinasyonları ("Altyazı M.K." gibi) ve modelin konuşma yok saydığı parçalar atılır.

### Sınırlar

- Türkçe ses tanıma doğruluğu (bilek mikrofonu, gürültü, aksan, çocuk/yaşlı sesi) **ölçülmedi**; hızlı yol kalıpları yazılı cümlelerle test edildi, gerçek Whisper çıktısıyla değil.
- Birim testleri sahte istemcilerle çalışır.
- Gerçek Whisper (`small`, int8, CPU) uçtan uca çalıştırmada ölçüldü (`scripts/tests/e2e_telefonsuz.py`, 7 Aralık 2026, i7-11800H): sentetik Türkçe sesle 40/40 komut doğru niyete ulaştı; soru başına cevap 1,5–1,8 s.
- Ölçmede iki karar alındı: kısa komutlarda `temperature=0`, `beam_size=5` ve komut dağarcığı başlangıç bağlamı; geçmiş zaman ("kapattım") emir sayılmaz.
- Gerçek insan sesi ve bilek mikrofonu ölçülmedi.
- Gemma'nın sunucu GPU'sundaki gecikmesi yalnız duman denemesiyle görüldü (ajan 0,6–2,6 s, sahne 3,2 s), ölçülmedi.
- `faster-whisper==1.1.1`, `requests`'i bildirmeden içe aktarır; `requests` sabitlendi.
- Donanım testi yok: mikrofon, kamera kapat-aç döngüsü ve bilekliğin eylem uygulaması bu serviste denenmedi.
- Webhook, Telegram, Nominatim ve Google Geolocation gerçek servislerle denenmedi (testler sahte taşıyıcı kullanır). Nominatim'in kullanım kuralları (saniyede en çok bir istek, tanıtıcı `User-Agent`) yoğun kullanımda kendi sunucunuzu (`REHBER_GEOCODER_URL`) gerektirir.
- `zxing-cpp==3.2.2` imaja kurulur (Python ≥ 3.12 için hazır abi3 tekerleği var, derleyici gerekmez). Kurulu değilse ajanın karekod turu "kurulu değil" der ve SKT sorusu OCR'a düşer.

## Gizlilik

- Bulut modeli yoktur. Sahne, ajan ve cam taraması aynı yerel Gemma'yı kullanır; kare hiçbir istekte dış bir servise gitmez. Bu yüzden `X-Cloud-Consent: 1` / `cloud=1` izni sonucu değiştirmez.
- Gemma'ya verilen kare en fazla 1024 piksele küçültülür ve çözülmüş piksellerden yeniden JPEG'e kodlanır: EXIF (GPS konumu, cihaz, saat), ICC ve diğer üst veriler silinir; yön bilgisi silinmeden önce uygulanır.
- Kişi tanıma yapılmaz: model kişilerin kim olduğunu, adını, yaşını, etnik kökenini, duygusunu söylememek üzere yönlendirilir; kişiler yalnız genel ve konumla anlatılır.
- Servis görüntüleri, soruları ve cevapları **kaydetmez ve günlüğe yazmaz**; model cevapları önbelleğe de alınmaz (yalnız mevcut OCR metin önbelleği bellek içindedir, diske yazılmaz).
- Kareler, sorular ve ajanın konuşma metni **sunucudan çıkmaz**: tek model yerel Gemma'dır; Ollama aynı makinede ya da sunucuyla aynı yönetimdeki bir GPU makinesinde çalışmalıdır (`REHBER_OLLAMA_URL`).
- **Ajan:** bas-konuş sesi yalnız bellekte işlenir ve sunucuda yerel Whisper ile yazıya çevrilir; ses dışarı çıkmaz, diske yazılmaz, günlüğe düşmez. Konuşma metni ve son okuma metni yalnız hızlı yol bulamadığında yerel Gemma'ya gider (sunucudan çıkmaz); konum koordinatları modele gönderilmez. Kamera turları (120 s) ve okuma belleği (10 dk) yalnız RAM'dedir.
- **Cam taraması:** kareler en fazla 1024 piksele küçültülmüş ve üst verisi silinmiş olarak yerel Gemma'ya gider; sunucudan çıkmaz ve izin başlığı istemez. Kareler, kutular ve konuşma kaydedilmez, günlüğe yazılmaz. Modelden kişileri anlatmaması istenir.
- **SOS ve konum:** acil kişi numaraları, ad, mesaj metni ve koordinatlar günlüğe yazılmaz; yalnız yapılandırılmış kanallara (webhook, Telegram) gönderilir. Konum yalnız "neredeyim" için isteğe bağlı adres servisine, SOS'ta isteğe bağlı Wi-Fi konumlamaya ve `REHBER_NAV=1` ise yol istenince harita servislerine gider.
- **Yol tarifi (`REHBER_NAV=1`):** kullanıcı yol isteyince harita servislerine yalnız başlangıç konumu ve aranan yerin adı ya da türü, yol çizilirken de iki ucun koordinatı gider ("eve götür"de biri evin konumudur, ev olduğu yazılmaz). Ad, belirteç, cihaz numarası, istek kimliği ve kullanıcının görme engelli olduğu gitmez; servisler sunucunun IP adresini görür. Koordinat, yer adı ve ev günlüğe yazılmaz. Varış yeri yalnız RAM'de, en çok 3 saat durur; ev, kullanıcı kaydettirirse silene kadar saklanır.

## Ortam değişkenleri

- `REHBER_TOKEN`: Cihazın `Authorization: Bearer ...` anahtarı. Rastgele ve en az 32 bayt ASCII olmalı.
- `REHBER_DOMAIN`: Caddy'nin sertifika alacağı alan adı.
- `REHBER_PUBLIC_URL`: Telefon kurulum karekodundaki sunucu adresi (`setup_qr.py`); boşsa `https://$REHBER_DOMAIN`. Telefondan Google bağlamak için de gerekir (yalnız `https://`; Google `<REHBER_PUBLIC_URL>/v1/connectors/google/callback` adresine döner); boşsa Google yalnız bilgisayardan bağlanır.
- `REHBER_DEVICE_TOKENS_FILE`: Ek bileklikler için dosya (aşağıda "Birden çok bileklik"); boşsa yalnız `REHBER_TOKEN`.
- `REHBER_PRODUCT_DB`: Çevrimdışı barkod kataloğu: virgülle TSV yolları (aşağıda "Barkoddan ilaç ve ürün adı"); boşsa ad bilinmez, kodun taşıdığı bilgi yine okunur.
- `REHBER_LINE_MODEL`: Üçüncü okuyucunun ONNX dosyası (yukarıda "Üçüncü okuyucu"); boşsa (varsayılan) kapalı, iki Tesseract okuması tek başına karar verir.
- `REHBER_STATE_DB`: Hatırlatıcı sözleri, SOS sınırları ve olay kimlikleri, kalıcı talimatlar (§4.11) yeniden başlatmada kaybolmasın diye SQLite dosyası (ör. `/state/rehber.db`, compose'taki `rehber_state` birimi); boşsa her şey RAM'de. Okunan metin, ses, görüntü ve kişiler yazılmaz; konumdan yalnız kullanıcının "burayı ev olarak kaydet" dediği nokta yazılır (silinene kadar durur). 24 saatten eski hatırlatıcı ve SOS satırları silinir (`state_store.py`).
- `REHBER_TTS_ENGINE`: `piper` ya da `espeak`. Kodun varsayılanı `espeak`; Docker imajı ve compose `piper` kullanır (11 Aralık 2026'dan beri imajda `piper-tts==1.9.0` ve `tr_TR-dfki-medium` sesi var; ses dosyası ölçümlerdeki kopyanın SHA-256'sıyla denetlenir). Piper çalışmazsa sunucu 503 vermez, espeak-ng ile konuşur.
- `REHBER_PIPER_MODEL`: `piper` seçildiyse `.onnx` Türkçe ses modeli yolu (imajda `/voices/tr_TR-dfki-medium.onnx`).
- `REHBER_TTS_INPROCESS`, `REHBER_TTS_THREADS`: `1` (varsayılan) Piper sesini bellekte tutar, `0` her cevapta `piper` ve `ffmpeg` süreci açar; ikincisi cümle başına iş parçacığı (`1`–`4`, varsayılan `1`). Bellekteki ses hiç dönmeyecek biçimde takılırsa bırakılır, sunucu `piper` komutuyla konuşur.
- `REHBER_WARMUP`: `1` (varsayılan) ise ses, Whisper ve varsa üçüncü okuyucu açılışta arka planda yüklenir, ilk istek beklemez; `0` kapatır.
- `REHBER_AUDIO_GAIN`: MP3 ses kazancı (`0.10–2.00`, varsayılan `0.85`).
- `REHBER_BUSY_WAIT_S`: OCR yuvası doluyken bir isteğin en çok kaç saniye bekleyeceği (varsayılan `3`, `0` = hemen `503 busy`). Aynı anda yalnız bir istek bekler; üçüncüsü hemen `busy` alır.
- `REHBER_SCENE_ENABLED`: Sahne katmanı (yerel Gemma'da boş = açık, `0` = kapalı; compose varsayılanı `1`). Cam taraması `REHBER_GLASS_VLM` boşsa bunu izler.
- `REHBER_SCENE_DEADLINE_S`: Yerel Gemma'nın sahne cevabı için duvar saati sınırı (saniye, varsayılan `15`).
- `REHBER_CLOUD_DAILY_LIMIT`: Bileklik başına UTC gününde en çok sahne modeli çağrısı (varsayılan `0` = sınırsız). Adı bulut döneminden kaldı; bugün yerel Gemma'nın GPU süresini bileklikler arasında paylaştırır. Çağrı gönderildiği anda sayılır (zaman aşımı da sayılır). Sınırda cevap OCR'dan gelir, önce "Görsel asistanın bugünkü hakkı doldu" denir, `X-Cloud-Quota: exhausted`. Sayaçlar RAM'de; yeniden başlatmada sıfırlanır.
- `REHBER_METRICS_FILE`: İstek başına bir JSON satırı (`metrics.py`): dakikaya yuvarlanmış zaman, uç nokta, durum kodu, başlıklara kadar geçen süre ve kalite başlıkları (`X-Quality-Code`, `X-Aim`, `X-Answer-Source`, `X-Vlm-Status`, `X-Offline-Check`, `X-Critical-Values`, …). Metin, görüntü, ses, belirteç, cihaz anahtarı, istek kimliği ve IP yazılmaz. Özet: `python3 metrics.py <dosya>` (gecikme p50/p95, çevrimdışı denetim ve çift okuyucu sonuçları).
- `REHBER_OLLAMA_URL`, `REHBER_OLLAMA_MODEL`: Ollama adresi (varsayılan `http://127.0.0.1:11434`; compose'ta ana makine için `http://host.docker.internal:11434`) ve model (varsayılan `gemma4:e4b-it-q4_K_M`).
- `REHBER_OLLAMA_NUM_CTX`: Bütün model isteklerinin ortak bağlam boyu (`2048`–`32768`, varsayılan `8192`). Değer değişince Ollama modeli baştan yükler (≈5 s); `ollama/rehber.conf`'taki değer de aynı olmalı.
- `REHBER_GLASS_VLM`: `1` / `0` cam taramasının yerel Gemma katmanını açar / kapatır. Boşsa `REHBER_SCENE_ENABLED` izlenir.
- `REHBER_GLASS_DEADLINE_S`: Cam taramasının model çağrısı için duvar saati sınırı (saniye, varsayılan `12`, en çok `28`; bileklik cevabı 30 s bekler).
- `REHBER_STT_ENGINE`: `whisper` (varsayılan) veya `none` (ses tanıma kapalı; sesli istek `503 stt_unavailable`).
- `REHBER_WHISPER_MODEL`: Whisper model boyu (`tiny`, `base`, `small` varsayılan, `medium`, `large-v3`) ya da yerel CTranslate2 model klasörü. `HF_HOME` indirilen modelin yeri (`compose.yaml`: `/models`). `large-v3` yalnız isteğe bağlıdır: `REHBER_MEM_LIMIT` ≥ `6g` ister ve 2 işlemcide söz başına ≈7,7 sn sürer (yukarıda "Ses tanıma kurulumu").
- `REHBER_WHISPER_DEVICE`, `REHBER_WHISPER_THREADS`, `REHBER_WHISPER_BEAM`: Ses tanımanın aygıtı (`cpu` varsayılan; `cuda` ya da `auto` yalnız Docker'sız, NVIDIA kartlı bilgisayarda; kart çalışmazsa işlemciye döner), işlemci iş parçacığı (varsayılan `2`, `cpus` ile aynı) ve arama genişliği (varsayılan `5`).
- `REHBER_AGENT_LLM`: Ajanın hızlı yolun bulamadığı isteklerde yerel Gemma'yı kullanması (boş/`1` açık, `0` kapalı; compose varsayılanı `1`).
- `REHBER_AGENT_DEADLINE_S`: Ajanın model çağrısı için duvar saati sınırı (saniye, varsayılan `10`).
- `REHBER_WEB`: `1` = isteğe bağlı, yalnız metinle Wikipedia araması (§4.16); boş/`0` kapalı (varsayılan).
- `REHBER_NAV`: `1` = titreşimle yol tarifi; konum ve aranan yer ücretsiz harita servislerine gider. Boş/`0` kapalı (varsayılan); `run_server.py` açar.
- `REHBER_NAV_PHOTON_URL`, `REHBER_NAV_NOMINATIM_URL`, `REHBER_NAV_VALHALLA_URL`, `REHBER_NAV_OSRM_URL`: Kendi harita sunucularınızın adresleri; boşsa herkese açık olanlar (`https://photon.komoot.io`, `https://nominatim.openstreetmap.org`, `https://valhalla1.openstreetmap.de`, `https://routing.openstreetmap.de/routed-foot`). `http://` yalnız kendi ağınızdaki adreste kabul edilir. Tanıtıcı `User-Agent` `REHBER_GEOCODER_UA`'dır.
- `REHBER_GEOCODER`: `nominatim` ise "neredeyim" yakın adresi söyler (varsayılan kapalı). `REHBER_GEOCODER_UA` tanıtıcı `User-Agent`, `REHBER_GEOCODER_URL` kendi Nominatim sunucunuz (varsayılan `https://nominatim.openstreetmap.org/reverse`).
- `REHBER_SOS_NOTIFIERS`: SOS kanalları, virgülle: `log`, `webhook`, `telegram` (boş: `not_configured`; imdat çağrısı kimseye gitmez). `run_server.py` çalışır bir kanal yoksa açılışta uyarır.
- `REHBER_SOS_WEBHOOK_URL`, `REHBER_SOS_WEBHOOK_TOKEN`: SMS geçidi webhook adresi (yalnız `https://`) ve isteğe bağlı Bearer belirteci.
- `REHBER_SOS_TELEGRAM_BOT_TOKEN`, `REHBER_SOS_TELEGRAM_CHAT_IDS`: Telegram bot belirteci ve virgülle sohbet kimlikleri.
- `REHBER_GEOLOCATE`, `REHBER_GOOGLE_GEO_KEY`: `google` ise konumsuz SOS'ta Wi-Fi'den konum denenir.
- `REHBER_DESK`: `1` ise bilekten bilgisayar komutları (§4.12, `desk_control.py`; yukarıda "Bilgisayar"). Varsayılan `0`. Yalnız sunucu kullanıcının kendi bilgisayarında Docker'sız çalışırken anlamlıdır (`desk_control.py` imajda yoktur; orada `1` yalnız bir günlük satırı yazar); compose'ta `0` kalmalı, insanlı deneylerde kapalı.
- `REHBER_AUTO_MEMORY`: `1` ise kendiliğinden hafıza (§4.13, `memory.AutoMemory`): 30 dk duran bir konuşmadan sonra yerel Gemma kullanıcının kendisi hakkında söylediği en çok 3 kalıcı bilgiyi sormadan hafızaya alır; yalnız kullanıcının kendi sözlerine dayanan, kart/IBAN/kimlik numarası ve parola içermeyen bilgiler. Varsayılan `0`: yalnız kullanıcının açıkça istediği ("bunu hatırla: …") kalır. `REHBER_AGENT_LLM=0` iken çalışmaz.
- `REHBER_CONNECTORS`: Açılacak bağlayıcılar, virgülle: `mail`, `calendar`, `contacts`, `weather` (§4.14; yukarıda "Bağlayıcılar") ve `shop` (§4.18; sesle sipariş). Boş (varsayılan) = kapalı. Yalnız `connect_accounts.py` ile kurulmuş olanlar açılır.
- `REHBER_CONNECTOR_DIR`: Bağlayıcı yapılandırma klasörü (`connectors.json` ve 0600 gizli dosyalar); boşsa `~/.local/share/rehber-baglanti`. Docker'da yazılabilir bir birim olmalı.
- `REHBER_FIRMWARE_DIR`: Modüllü saatin kablosuz güncelleme paketi `modullu.rfw`'nin klasörü (§4.19; `scripts/firmware/firmware_release.py paket` yapar). Boş = kapalı; `run_server.py` `~/.local/share/rehber/yazilim` klasörünü kullanır. Sunucuda imza anahtarı bulunmaz.
- `REHBER_MANAGE`: Telefondan yönetim uçları `/v1/manage/*` ve Google geri dönüşü (§4.15; yukarıda "Telefondan yönetim"). Boş/`1` açık (varsayılan), `0` kapalı (`404`).
- `REHBER_MANAGE_ALLOW_PRIVATE`: `1` ise telefondan ev ağındaki bir e-posta/takvim sunucusu bağlanabilir (loopback ve özel adresler, 993 dışında IMAP ve 443 dışında CalDAV kapısı). Varsayılan `0`: yalnız herkese açık adresler, standart TLS kapılarında. Link-local, multicast ve ayrılmış adresler her zaman reddedilir.
- `REHBER_MEM_LIMIT`: Konteyner bellek sınırı (`compose.yaml`, varsayılan `2560m`).

## Çalıştırma

```sh
cd services/ocr
cp .env.example .env
# .env içine REHBER_TOKEN ve REHBER_DOMAIN yaz
docker compose up --build
```

### Saat evin dışında: telefonsuz, internetten

23 Aralık 2026. Docker, alan adı ve modemde açık kapı gerekmez. Sunucu evdeki bilgisayarda çalışır, Tailscale Funnel onu `https://<bilgisayar>.<ağ>.ts.net` adresinden dışarı açar.

1. Sunucuyu başlat (bilgisayar uyumasın diye `systemd-inhibit` ile):

   ```sh
   systemd-inhibit --what=sleep:idle --who=REHBER --why="Saatin sunucusu" .tools/agent-e2e/bin/python scripts/hardware/run_server.py
   ```

   Yalnız bu bilgisayarın içini dinler (`127.0.0.1:18760`). Belirteci ilk açılışta üretir: `~/.config/rehber/token` (0600). `REHBER_DESK` zorla kapalıdır: internetten bilgisayar kullanılamaz.

   Açılışta Gemma'yı arka planda yükler, bitince "hazır" yazar (soğukken ilk tarif 12 saniye sürüyordu). `--sergi` ortamdaki `REHBER_*` ayarlarını atar: hafıza yalnız RAM'dedir, hesaplar ve SOS kanalı kapalıdır ([sergi günü planı](../../docs/guides/SERGI_GUNU.md)). `stt.py` ve `tts.py`, ONNX Runtime'ın üreticisine gönderdiği kullanım bildirimini kapatır (`ORT_DISABLE_TELEMETRY=1`); 27 Aralık'ta internetsiz denemede bu bildirimin gönderilmeye çalışıldığı görüldü.
2. İnternete aç. İlk seferde Tailscale bir onay bağlantısı yazar; HTTPS ve Funnel iznini hesabın sahibi verir. Linux'ta `sudo` gerekir (23 Aralık'ta `sudo`'suz "Access denied" verdi):

   ```sh
   sudo tailscale funnel --bg 18760
   ```

3. Saatin yaptığı denetimi internet üzerinden yap:

   ```sh
   REHBER_TOKEN=$(cat ~/.config/rehber/token) python3 scripts/hardware/internet_check.py --url https://<bilgisayar>.<ağ>.ts.net
   ```

   Yalnız saatin tanıdığı kökle (ISRG Root X1), TLS 1.2 ve IPv4 ile bağlanır; yanlış belirtecin geri çevrildiğine de bakar. Bu bilgisayar Tailscale içinde olduğundan ad evdeki adrese çözülür; betik o zaman herkese açık ad sunucusuna (1.1.1.1, 8.8.8.8) sorar ve internetten geçer.
4. Saati kur: `REHBER_TOKEN=$(cat ~/.config/rehber/token) .tools/placement-python/bin/python services/ocr/setup_qr.py --url https://<bilgisayar>.<ağ>.ts.net`

Kapatmak: `sudo tailscale funnel reset`. **Önce Funnel'ı, sonra sunucuyu kapat:** Funnel bilgisayar yeniden başlasa da açık kalır ve o kapıyı kullanan başka bir programı da internete açar. Kapı numarası bu yüzden 8000 değil.

- **Gizlilik:** şifreleme bu bilgisayarda çözülür; Tailscale'in belgesine göre aradaki sunucu içeriği okuyamaz. Bilgisayarın adı sertifika kayıtlarında herkese görünür olur; adında kişisel bilgi varsa önce değiştir.
- **Güvenlik:** adresi bulan herkes kapıyı çalabilir, belirteçsiz içeri giremez. Aynı anda en çok 16 bağlantı işlenir. Belirteç sızarsa dosya silinip sunucu yeniden açılır ve saat yeniden kurulur.
- **Sınırlar:** Funnel beta sürümünde, hız sınırı var ama sayısı yazmıyor; adın yayılması 10 dakikayı bulabilir.
- **Denenen (23 Aralık):** `run_server.py` gerçek Tesseract, Whisper, Piper ve Gemma ile bu bilgisayarda: etiket okuma 0,9 s, "Saat kaç?" 1,7 s, genel bir soru 8,9 s (modelin ilk yüklenmesiyle). Bugünkü üç Let's Encrypt sitesi (ECDSA ve RSA) yalnız ISRG Root X1 ile doğrulandı. **İnternetten (23 Aralık, Funnel açık):** `internet_check.py` geçti, cevap süresi 773 ms; sertifika yalnız ISRG Root X1 ile doğrulandı; belirteçsiz altı istek 401 aldı. Aynı etiketi okuma internetten 1,7 s, ev içinden 0,3 s; "Saat kaç?" 2,4 s; genel soru 3,1 s (model yüklenirken 8,2 s). Yeni adın bütün ad sunucularına yayılması birkaç dakika sürdü; o arada denetim "internette görünmüyor" dedi. İstekler bu bilgisayardan çıkıp Tailscale'in herkese açık sunucusundan geri geldi. **Denenmeyen:** başka bir ağdan bağlanmak ve gerçek kart.
- **Testler:** `tests/service/internet_access_test.py`.

### Birden çok bileklik (11 Aralık 2026)

Bir aile ya da dernek tek sunucuyu birkaç bileklikle kullanabilir. Her bilekliğe ayrı rastgele belirteç verilir; sunucuya yalnız özeti yazılır:

```sh
TOKEN=$(python3 -c "import secrets; print(secrets.token_hex(32))")
printf '%s %s\n' annem "$(printf %s "$TOKEN" | sha256sum | cut -d' ' -f1)" >> device-tokens.txt
REHBER_TOKEN="$TOKEN" python3 setup_qr.py   # bu bilekliğin kurulum karekodu
```

`device-tokens.txt` satırları `<cihaz-adı> <sha256>` biçimindedir (`#` yorum; ad harf, rakam, `_.-`, en çok 32). Dosya çalınsa da API açılmaz. `REHBER_TOKEN` de geçerli kalır. Her bilekliğin kamera turları, okuma belleği, konuşma belleği, hatırlatıcıları ve SOS sınırı ayrı tutulur; anahtar belirteçten değil cihaz adından türediği için belirteç yenilenince (aynı ad) hatırlatıcılar korunur. Cihaz çıkarmak için satırı silip sunucuyu yeniden başlatın. Testler: `device_tokens_test.py`.

### Telefonla kurulum karekodu

Bilekliği telefonla kuran kişi sunucu adresini ve 32+ karakterlik belirteci elle yazmasın diye sunucu bir karekod gösterir:

```sh
docker compose run --rm ocr python setup_qr.py          # adres: https:// + REHBER_DOMAIN
docker compose run --rm ocr python setup_qr.py --url https://rehber.ornek.org:8443 --no-le
```

Telefonda kurulum ekranındaki **Sunucu karekodunu tara** düğmesine basılır ve uçbirimdeki karekodun fotoğrafı çekilir. Telefon fotoğrafı kendi içinde çözer (ML Kit, internetsiz), adres ve belirteç alanlarını doldurur, sonra fotoğrafı siler.
- Metin: `REHBER1?u=<adres>&t=<belirteç>&c=le`; değerler yüzde kodludur. Biçim `SetupQr.java` ile aynıdır ve iki taraftaki testler aynı örnek metni denetler.
- `c=le`: Caddy sertifikayı yalnız Let's Encrypt'ten alır (`Caddyfile`, `issuer acme`). Bu yüzden telefon kök sertifika olarak ISRG Root X1'i kendisi ekler; PEM dosyası aranmaz. Başka bir sertifika kullanılıyorsa `--no-le` verilir ve kök sertifika telefonda seçilir. Telefonda ayrıca **Let's Encrypt kökünü kullan** düğmesi de vardır.
- Belirteç komut satırından alınmaz, yalnız ortamdan (`REHBER_TOKEN`) okunur ve ekrana düz metin olarak yazılmaz. Karekod belirteci taşıdığı için yalnız kurulumu yapan kişiye gösterilir.
- Uçbirim çizimi renkleri ANSI koduyla açıkça verir: siyah ve beyaz. Böylece açık temalı uçbirimde karekod ters dönmez. 127 karakterlik belirteçte (sürüm 10) 65 sütun × 33 satır tutar. `--png DOSYA` aynı karekodu resim olarak da yazar.
- Doğrulama:
  - `tests/service/setup_qr_test.py` ve `SetupQrTest.java`: iki tarafın metni aynı.
  - En yoğun karekod (127 karakterlik belirteç) OpenCV ile çizilip birebir çözüldü.
  - **Android'de gerçek ML Kit ile** (`SetupQrDecodeTest`, `./gradlew connectedDebugAndroidTest`, emülatör API 35): üç fotoğraf benzeri görüntünün üçü de çözüldü ve ayrıştırıldı. Görüntüler düz, eğik + bulanık + parlamalı ve daha eğik çekimlerdir.
  - Emülatörde kurulum ekranının tamamı denendi: düğme → kamera izni → kamera uygulaması → fotoğraf → ML Kit → düğmenin altında sonuç → fotoğraf silindi. Sanal kamerada karekod görünmediği için o denemede sonuç "bulunamadı"ydı.
  - "Let's Encrypt kökünü kullan" düğmesi gerçek uygulamada 1939 baytlık sertifikayı ekledi.
  - Gerçek bir telefon kamerasıyla ekran fotoğrafı henüz denenmedi.

## Test ve ölçüm

```sh
.tools/placement-python/bin/python -W error -m unittest tests/service/service_test.py tests/service/scene_test.py tests/service/framing_test.py tests/service/agent_test.py tests/service/dialogue_test.py tests/service/reminder_test.py tests/service/sos_test.py tests/service/glass_test.py tests/service/sound_agent_test.py tests/service/gs1_test.py tests/service/offline_check_test.py tests/service/line_reader_test.py tests/service/whole_number_test.py tests/service/red_team_labels_test.py tests/service/red_team_flow_test.py tests/service/dual_reader_test.py tests/service/deploy_config_test.py tests/service/live_agent_test.py -v
.tools/placement-python/bin/python scripts/tests/benchmark_dual_reader.py --images 2400 --seed 43 --offline-check --out release/reports/dual-reader-offline-seed43.json
.tools/agent-e2e/bin/python scripts/tests/benchmark_dual_reader.py --images 2400 --seed 43 --offline-check --line-model .tools/ocr-models/ch_PP-OCRv4_rec_infer.onnx --out .tools/datasets/dual-reader/seed43-line.json
.tools/placement-python/bin/python -W error scripts/tests/benchmark_fast_read.py
```

Testler HTTP sözleşmesini, gerçek JPEG doğrulamasını, ön-kontrol kapılarını, düşük ışık/parlama iyileştirmesini, sıcak ışık renk telafisini, 10 soru niyetini, 4 yaş profilini, NDJSON/SSE aşama akışını, akış kapatıldığında slot salımını ve eşzamanlı istekleri denetler; OCR/TTS alt süreçleri ve ağ katmanı taklit edilir. Fiziksel cihaz, gerçek TLS, gerçek Tesseract/Piper üretimi ve üretim yükü doğrulanmadı.

`gs1_test.py` GS1/İTS ayrıştırmayı (ayırıcılı, `]d2`, okunur biçim, ayırıcısı düşmüş belirsiz kod), denetim hanelerini, GS1 tarih kuralını, SKT cümlelerini, EAN/ISBN'yi, TR Karekod CRC'sini (CRC-16/CCITT-FALSE denetim vektörü dahil), `zxing-cpp` biçim kümesini (sahte SDK) ve SKT sorusunda "karekod esas" yolunu denetler. `offline_check_test.py` çevrimdışı uyum denetimini (uyum, çelişki, ikinci okumada yok; sayının hiçbir profilde söylenmemesi; uçtan uca iki farklı Tesseract çıktısıyla), denetimin özet ve tam okumada ve akış yollarında çalışmasını, ikinci sürecin durdurulmasını, dönme açısını ve üçüncü okuyucunun yalnız geri aldığını denetler. `red_team_labels_test.py` kırmızı takım tablosundaki 345 etikette söylenen değerin basılı anlamı eksiksiz taşıdığını, `red_team_third_test.py` üçüncü incelemenin 2.101 metninde duyulan cevabın doğru ya da bilinen sınır olduğunu, `red_team_flow_test.py` iki kanalın farklı okuduğu sayının hiçbir yoldan duyulmadığını, çelişen karekodları ve iki bilekliğin okumalarının karışmadığını denetler. `line_reader_test.py` satır kırpmayı, dönmüş kareyi ve çelişki kuralını denetler (gerçek model yalnız `onnxruntime` ve dosya varsa). `deploy_config_test.py` koddaki her `REHBER_*` değişkeninin `compose.yaml`, `.env.example` ve bu README'de; `app.py`'nin içe aktardığı her yerel modülün Dockerfile'da olduğunu ve iş parçacığı payını denetler. `scene_test.py` sahne katmanını sahte bir Ollama ile (gerçek model çağrısı yok) denetler: istek (sistem talimatı, şema, `think: false`, çıktı sınırı, ≤1024 px EXIF'siz JPEG), izin kapısı, her hata türünde OCR'a geri düşüş (Ollama ulaşılamaz, zaman aşımı, `max_tokens`, bozuk JSON), doz/SKT/fiyat/banknot/hat için çift okuyucu uyuşma-çelişki durumları, model ve OCR'ın paralel çalışması, güvenlik süzgeci, profil uzunluk sınırları, `/v1/describe` HTTP sözleşmesi ve `/v1/ask` yönlendirmesi. `framing_test.py` kadraj koçunu denetler: TSV ayrıştırma, sağ/üst/iki yan kesilme, küçük yazı, tek gürültülü kelimenin yok sayılması, profil cümleleri, okuma sesine önerinin eklenmesi ve `/v1/read` yanıtındaki `X-Aim` başlığı. Gerçek kamerayla kesilme eşikleri ölçülmedi. `agent_test.py` bileklik ajanını sahte ses tanıyıcı, sahte Ollama ve sahte motorla denetler: §5 eylem dilbilgisi ve beyaz liste, `X-Device-State` (bozuk değerler dahil), tek kullanımlık ve süreli turlar, 10 dakikalık okuma belleği, hızlı yoldaki her niyet, model istek parametreleri, izin kapısı, bozuk model çıktısının reddi, her model hatasında 5xx'siz geri düşüş, L16/WAV doğrulaması ve boyut sınırları, `/v1/agent` ve `/v1/agent/look` HTTP sözleşmesi. `sound_agent_test.py` ses tanıma komutlarını denetler: `sounds` değerleri ve dilbilgisi, `snd`/`heard` ayrıştırma, her Türkçe komut ve eş anlamlıları, başka niyetleri çalmaması ("kapıyı oku", "su şişesinin son kullanma tarihi", "köpek mamasının fiyatı", "alarm dinle", "saat kaç", "sesi kapat" …), mikrofonsuz bileklik, dinleme kapalıyken `alerts=1`, `heard` cevapları, güvenlik seslerinin yalnız kullanıcının açık sözüyle kapanması, model önerisinin süzülmesi ve konuşulan her örnek cümlenin gerçekten çalışması. `glass_test.py` cam taramasını sahte Ollama istemcisiyle denetler: başlık ayrıştırma ve hata kodları, zemine izdüşürme (45° aşağı bakan kamera, h = 100 cm, merkez → 100 cm ve 0°; sağ → artı azimut; dönmüş ve yuvarlanmış bilek; ters izdüşümle gidiş-dönüş), saat yuvarlaması, örtüşen karelerin kümelenmesi, model JSON'unun kırpılması, istek parametreleri, her durumun konuşması ve hiçbir konuşmanın "temiz / güvenli / yok" dememesi, `/v1/glass` HTTP sözleşmesi. `sos_test.py` SOS istek doğrulamasını, telefondaki mesaj metnini, webhook/Telegram teslimini, kısmi teslimi, `not_configured` durumunu, Wi-Fi konumlamayı, tekrar ve saatlik sınırı ve `/v1/sos` HTTP sözleşmesini sahte taşıyıcıyla denetler. Gerçek API gecikmesi, gerçek model cevap kalitesi (Türkçe, kişi tanımama, kurala uyum), önbellek isabeti ve gerçek token maliyeti **ölçülmedi**; bu makinede API anahtarı yoktur.

## Güvenlik sınırları

- JPEG en fazla 2 MiB, çözünürlük en fazla 8 MP, soru metni en fazla 256 karakter.
- Cam taraması gövdesi en fazla 600 KiB (614.400 bayt) ve 3 kare.
- Ajan sesi en fazla 15 s (480.000 bayt PCM; WAV için + 4 KiB başlık), `X-Agent-Text` en fazla 300 karakter, `X-Agent-Context` en fazla 2000 karakter (gunicorn başlık alanı sınırı 16384 bayt), `X-Device-State` en fazla 320 karakter, SOS gövdesi en fazla 4 KiB.
- Caddy istek gövdesini 2 MiB ve zaman aşımını 60 saniye ile sınırlar (`flush_interval -1`).
- Servis konteyneri salt okunur dosya sistemi, 2560 MB bellek (`REHBER_MEM_LIMIT`), 2 CPU ve 64 PID sınırıyla çalışır.
- Yanıtlar `Cache-Control: no-store` ve `X-Content-Type-Options: nosniff` taşır.
- Zayıf belirteç (`token_guard.py`): 32 karakterden kısa, 8'den az değişik karakterli ya da bir parçanın yinelenmesinden oluşan `REHBER_TOKEN` ile sunucu açılmaz. Ek bilekliklerin yalnız özeti bilindiği için onlarınki denetlenemez; yukarıdaki komutla üret.
- Yanlış belirteç: aynı adresten 10 yanlıştan sonra **yanlış** belirteç `429` ve `Retry-After` alır; bekleme 1 saniyeden başlar, 60 saniyede durur. Doğru belirteç hiçbir zaman beklemez, `/v1/sos` da `429` vermez: başkasının bozuk cihazı yardım yolunu kapatamaz. `run_server.py` adında alt çizgi olan başlıkları (`X_Forwarded_For`) atar. Adres, Caddy'nin yazdığı `X-Forwarded-For`'un son değeridir. Tailscale Funnel'ın adresi iletip iletmediği denenmedi; iletmezse dışarıdan gelen herkes tek adres sayılır.

### Güvenlik açığı bildirme

Yol ve süreler henüz onaylanmadı. Öneri [SECURITY.md](../../SECURITY.md) taslağındadır; ekip onaylayınca geçerli olur.

### EN 303 645 ile karşılaştırma

26 Aralık 2026'da aynı belgenin (V3.1.3) maddeleriyle **masa başında, koddan** karşılaştırıldı. Deneyi yapılmadı, uygunluk iddiası değildir.

Madde madde liste, Bluetooth eşleşmesi ve flaş şifreleme yönergesi: [EN303645.md](../../docs/verification/EN303645.md).

Kodda olan: cihaza özel en az 32 karakterlik belirteç (ortak parola yok), yanlış belirteç denemelerinin yavaşlatılması, yalnız TLS ve kayıtlı kök sertifika, imzalı ve eskiye dönmeyen güncelleme, sesle okunan model ve sürüm, yalnız kurulum ve telefon kipinde açık Bluetooth, gelen verinin denetlenmesi, fabrika ayarında kullanıcı verisinin silinmesi.

Eksik ya da karar isteyen:

- **Flaş şifrelemesi ve güvenli açılış kapalı** (5.4-1, 5.7-1). Saati eline geçirip USB'ye bağlayan biri Wi-Fi parolasını ve belirteci okuyabilir. Fabrika ayarı da eski baytları flaştan hemen kazımaz. Açmak geri alınamaz ve karta yazılır; önce yedek kartta denenmeli.
- **USB'den yazma ve günlük açık** (5.6-4A). Gövde yapıştırılınca uca ulaşılamaz; ESP32-CAM'de açıktır.
- **Bluetooth eşleşmesi parolasız** ("Just Works", 5.5-6). Kurulum penceresi 5 dakikadır. Kodu sesle okumanın bedeli karşılaştırma belgesinde.
- **Sertifikanın tarihi saatte denetlenmez.** Hazır Arduino çekirdeğinde bu denetim kapalıdır (`CONFIG_MBEDTLS_HAVE_TIME_DATE`). Süresi dolan sertifika da kabul edilir; bilerek böyle bırakıldı, yoksa acil çağrı da giderdi.
- **ESP32-CAM'de kablosuz güncelleme yok** (5.3-2): 4 MB flaşa iki yuva sığmaz.
- **Güncelleme kendiliğinden kurulmaz** (5.3-4A): "Durum ne?" yeni yazılımı söyler, "Saati güncelle" kurar.
- **Destek süresi yayımlanmadı** (5.3-13). Ekibin kararıdır; öneri taslakta.
- **Belirteç değişince eski kayıtlar sahipsiz kalır.** Ana belirtecin hafızası, talimatları ve alarm sözleri belirtecin özetiyle saklanır. Önce "hafızanı tamamen sil", "talimatları sil" ve "bütün alarmları sil" denmeli ya da durum dosyası (`REHBER_STATE_DB`) silinmeli. Dosyadaki ek bilekliklerde (`REHBER_DEVICE_TOKENS_FILE`) bu sorun yoktur.
