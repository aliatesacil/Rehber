# OCR ve görsel soru-cevap servisi

Sınırlı boyutta JPEG alır, ön-kontrol ve düşük ışık iyileştirmesi yapar, soru niyetine göre doğrudan Türkçe cevap (veya 16 kHz mono MP3) döndürür. Kullanıcı izin verirse açık uçlu sorular ("Önümde ne var?", "Hangi otobüs?") için bulut görsel modeline (Claude Opus 5.5) başvurur; bu cevaptaki kritik sayılar yerel OCR ile çift okunarak doğrulanır. Üretimde Caddy arkasında HTTPS ile çalışır.

## Bileşenler

| Dosya | Görev |
|---|---|
| `app.py` | WSGI uygulaması; `/v1/read`, `/v1/read/stream`, `/v1/ask`, `/v1/ask/stream`, `/v1/preflight`, `/v1/light`, `/v1/color`, `/v1/describe`; ön-kontrol, düşük ışık/parlama iyileştirmesi, soru-niyet yönlendirmesi, yaş profilleri ve bellek içi LRU önbellekler |
| `scene.py` | Bulut sahne katmanı: `SceneDescriber` (Claude Opus 5.5, yapılandırılmış JSON çıktı), görüntü gizlilik adımı, çift okuyucu doğrulaması, güvenlik süzgeci ve profil bazlı uzunluk sınırı |
| `Dockerfile` | Servis imajı (`gunicorn --workers 1 --threads 4 --keep-alive 15`) |
| `compose.yaml` | OCR + Caddy birlikte çalıştırma (`REHBER_TTS_ENGINE`, `REHBER_PIPER_MODEL`, `REHBER_AUDIO_GAIN`, `REHBER_SCENE_ENABLED`, `ANTHROPIC_API_KEY` geçişli) |
| `Caddyfile` | HTTPS, 2 MiB istek sınırı, akış yolları için `flush_interval -1` ve 60 sn zaman aşımı |
| `requirements.txt` | Python bağımlılıkları (`Pillow`, `gunicorn`, `anthropic==1.17.0`) |
| `.env.example` | Ortam değişkeni örneği |

## Uç noktalar

Tüm uç noktalar `POST`, `Content-Type: image/jpeg`, `Authorization: Bearer <token>` ve 32 haneli hex `X-Request-Id` ister. İsteğe bağlı parametreler hem sorgu dizesi (`?question=...&profile=...&mode=...&speech_rate=...&guidance_audio=1&audio=1&cloud=1`) hem de HTTP başlıkları (`X-Question`, `X-Profile`, `X-Read-Mode`, `X-Speech-Rate`, `X-Guidance-Audio`, `X-Want-Audio`, `X-Stream-Audio`, `X-Cloud-Consent`) üzerinden verilebilir.

| Uç nokta | Çıktı | Amaç |
|---|---|---|
| `POST /v1/preflight` | JSON | `< 10 ms` hızlı kalite ve ışık denetimi (`dark`, `covered`, `blurry`, `glare`, `overexposed`, `ok`); aktif OCR slotunu bloklamaz |
| `POST /v1/describe` | JSON veya `audio/mpeg` | Açık uçlu sahne betimleme; izinli istekte bulut modeli + yerel OCR paralel çalışır (bkz. [Bulut sahne betimleme](#bulut-sahne-betimleme-v1describe)) |
| `POST /v1/ask` | JSON veya `audio/mpeg` | Soru-niyet hızlı yönlendirmesi (`light`/`color` için OCR olmadan `< 5 ms`; `expiry`, `dosage`, `price`, `allergen`, `number`, `phone`, `summary`, `full` için doğrudan cevap ilk cümlede); izinli istekte serbest sorular ve yazısız kareler bulut modeline gider |
| `POST /v1/ask/stream` | `application/x-ndjson` veya SSE (`Accept: text/event-stream`) | `WaitCoach` için canlı aşama akışı: `quality_ok` / `quality_warn` / `quality_reject` → `enhancing_low_light` → `ocr_started` → `first_answer` → `full_text` → `audio_ready` → `done` |
| `POST /v1/read` | `audio/mpeg` | Geriye dönük uyumlu tek parça MP3 okuma (isteğe bağlı `X-Question`, `X-Profile`, `X-Read-Mode`) |
| `POST /v1/read/stream` | `audio/mpeg` | İlk cümlenin MP3 çerçevelerini hemen akıtan düşük TTFA uç noktası |
| `POST /v1/light` | JSON veya `audio/mpeg` | Hızlı ortam ışığı algılama (`dark` / `dim` / `bright`) |
| `POST /v1/color` | JSON veya `audio/mpeg` | Merkez kırpımda 16 Türkçe renk, desen tespiti ve 2700–3000 K sıcak ışık dengelemesi/uyarısı |

## Görme engelli kullanım özellikleri ve hızlandırmalar

- **Hızlı ön-kontrol kapısı (`< 10 ms`):** Zifiri karanlık (`mean_luma < 18`), lens üstü parmak (`covered`), aşırı parlak (`overexposed`), yoğun parlama (`glare`) veya tamamen bulanık kareleri Tesseract çağırmadan ayıklayıp eyleme dönük Türkçe yönlendirme döner.
- **Otomatik düşük ışık ve parlama iyileştirmesi:** Yalnız `Pillow` C işlemleriyle (ek bağımlılık olmadan) `18 ≤ luma < 90` loş karelerde uyarlanabilir gama LUT + Retinex yerel aydınlatma dengelemesi + hafif gürültü azaltma uygular; parlama tespit edilen okunabilir karelerde yerel kontrast düzleştirme yapar.
- **Doğrudan soru-cevap ve tarihi geçmiş SKT uyarısı:** SKT/TETT/EXP tarihini günün tarihiyle karşılaştırır; süresi geçmiş ürünleri ilk cümlede `"Dikkat! Son kullanma tarihi geçmiş: ..."` uyarısıyla öne alır (30 gün kala `"yaklaşıyor"` uyarısı). İlaç dozu (`mg`/`ml`, aç/tok, günde X), alerjenler (`"Gluten içermez"` gibi olumsuzlukları ayırarak), fiyat/banknot, otobüs/kapı/kat numaraları ve telefonları ilk cümleye taşır.
- **Aynı karede takip sorusu önbelleği:** Metin önbelleği (`_ocr_cache`) sayesinde aynı ilaç kutusunda arka arkaya sorulan sorular (ör. *"SKT geçmiş mi?"* → *"Doz ne?"*) Tesseract'ı yalnız bir kez çalıştırır.
- **Her yaş için profil uyarlaması (`cocuk`, `yetiskin`, `yasli`, `uzman`):** Varsayılan konuşma hızı (`150 / 165 / 140 / 220` kelime/dk) ve cümle tonu profile göre uyarlanır (`child`/`standard`/`senior`/`kidemli`/`expert` takma adları da kabul edilir).
- **Kadraj koçu (görmeden hedefleme):** Tesseract aynı geçişte kelime kutularını da (`txt tsv`) üretir. Yazı bir kenarda kesilmişse (`≥ 2` kelime kenara `%1,5`'ten yakın; az kelimeli karede `1`), iki yandan kesilmişse ya da ortanca kelime boyu görüntünün `%1,2`'sinden küçükse okumanın sonuna profile göre tek bir öneri eklenir: *"Yazının sağı kadraj dışında kalmış; bileğini biraz sağa çevirip tekrar oku."* Aynı sonuç `X-Aim: ok|left|right|up|down|closer|farther` başlığı ve JSON'daki `aim`/`framing` alanlarıyla cihaza gider; bileklik tekrar çekmeden önce yön titreşimi verebilir. Yön görüntü koordinatındadır (kamera ileri bakarken görüntünün sağı kullanıcının sağıdır). Yalnız ilk (döndürülmemiş) OCR geçişinde hesaplanır.
- **Kadraj koçunun ölçümü** ([`benchmark_framing.py`](../../scripts/tests/benchmark_framing.py), gerçek Tesseract, görülmemiş tohum 12 ve 13, 4.200 görüntü):
  - Yazı kenarda kesildiğinde doğru yön: **3.000'de 2.885, %96,2** (%95 GA ≈ %95,4–96,8). Sol %99,8, alt %100, üst %96,7, sağ %95,3, iki yandan ("uzaklaştır") %89.
  - Yazı tamamen kadrajdayken gereksiz öneri: **600'de 0**.
  - Zayıf nokta: çok küçük yazıya "yaklaştır" önerisi yalnız %14 doğru. Tesseract bu boydaki yazıyı hiç okuyamadığı için kelime kutusu oluşmuyor; bu durumda eski "yazı görünmedi, kâğıdı 25 cm'de tut" yönlendirmesi çalışır.
  - İlk ölçümde üst kesik yalnız %5, alt %23 yakalanıyordu, çünkü Tesseract yarım harfi kelime saymaz. Bu yüzden iki kural eklendi: kenar şeridinde yarım harf izi (sık koyu/açık geçiş) aranır, ve üst/alt kenara değen tek kelime parçası kesik sayılır.
  - Görüntüler sentetiktir; gerçek kamera ve bilek açısıyla doğrulanmalı.
- **Işık ve kalite telemetri başlıkları:** Yanıtlarda `X-Luma`, `X-Low-Light-Enhanced`, `X-Torch-Recommended`, `X-Glare-Detected`, `X-Room-Light-State`, `X-Quality-Code`, `X-Profile`, `X-Detected-Intent`, `X-Cache-Hit`, `X-Aim` ve `X-Timing-Ms` başlıkları döner; akış yanıtlarında `X-Accel-Buffering: no` eklenir.
- **Doğal TTS ve ses kazancı:** Varsayılan `espeak-ng` yanında `REHBER_TTS_ENGINE=piper` ve `REHBER_PIPER_MODEL` ile Türkçe nöral Piper TTS desteklenir; `REHBER_AUDIO_GAIN` (varsayılan `0.85`) ile ses seviyesi ayarlanır.

## Bulut sahne betimleme (`/v1/describe`)

Yazı olmayan sahnelerde ("Önümde ne var?", "Bu ne?", "Hangi otobüs?", "Kapı nerede?") OCR cevap veremez. Bu katman bir görsel dil modeli (VLM) kullanır ama piyasadaki betimleme asistanlarının bilinen zayıflıklarına karşı deterministik katmanlarla sarılıdır:

| Bilinen zayıflık | REHBER yaklaşımı |
|---|---|
| Uydurulmuş ayrıntı, özellikle sayılar | **Çift okuyucu:** doz, son kullanma tarihi, fiyat, banknot ve otobüs hattı yalnız bulut modeli ve yerel Tesseract aynı değeri okursa kesin olarak söylenir; doğrulanmamış doz hiç söylenmez |
| Uzun, dinlemesi yavaş cevaplar | Varsayılan en fazla iki kısa cümle; profil başına sert karakter sınırı; "detaylı / ayrıntılı / her şeyi" denirse genişler |
| Zayıf Türkçe | Türkçe sistem talimatı, Türkçe yaş profilleri, sesli okumaya uygun düz cümle kuralı |
| Yalnız bulut, çevrimdışı çöküş | Her hata (izin yok, yapılandırılmamış, SDK yok, zaman aşımı, API hatası, ret, bozuk JSON) mevcut OCR cevabına iner; bulut katmanı yüzünden asla 5xx dönmez |
| Gizlilik kaygısı | İstek başına açık izin, EXIF/GPS silinmiş küçültülmüş kare, hiçbir görüntü/cevap kaydı yok |
| Aşırı emin güvenlik ifadeleri | "Güvenle geç", "yol boş", "araç yok" gibi ifadeler deterministik süzgeçle silinir; yerine nötr gözlem ve "Geçmeden önce trafiği kulağınla da kontrol et." eklenir |

### İstek

- Diğer uç noktalarla aynı kimlik doğrulama, `X-Request-Id`, `image/jpeg` ve boyut denetimleri; ağır OCR slotunu kullanır (aynı anda tek bulut çağrısı, maliyet de sınırlanır).
- `question` / `X-Question` (boşsa sahne kısaca anlatılır), `profile` / `X-Profile`, `speech_rate`.
- **İzin:** bulut modeli yalnız `X-Cloud-Consent: 1` veya `?cloud=1` varsa **ve** sunucuda `REHBER_SCENE_ENABLED=1` ile `anthropic` paketi kuruluysa çağrılır.
- `audio=1` (veya `Accept: audio/mpeg`, `format=audio`) → son konuşma metninin MP3'ü (`audio/mpeg`); aksi halde JSON.

### Yanıt (JSON, HTTP 200)

| Alan | Tür | Anlam |
|---|---|---|
| `ok` | bool | Bir cevap üretildi mi (`false` ise `error: "no_text"`, `diagnosis`, `hint` de gelir) |
| `source` | `vlm` \| `vlm+ocr` \| `ocr-fallback` | `vlm`: bulut cevabı, karede OCR metni yok; `vlm+ocr`: bulut cevabı OCR ile çapraz denetlendi; `ocr-fallback`: bulut kullanılmadı |
| `vlm_status` | metin | `ok`, `no_consent`, `disabled`, `sdk_missing`, `client_init`, `skipped_quality`, `rate_limited`, `auth_error`, `api_error`, `timeout`, `connection`, `client_error`, `refusal`, `max_tokens`, `incomplete`, `malformed` |
| `speech` / `answer` | metin | Sesli okunacak son metin (süzgeç, çift okuyucu ve uzunluk sınırından geçmiş); ikisi aynıdır, `answer` `/v1/ask` istemcileriyle uyum için |
| `first_sentence`, `full_text` | metin | `/v1/ask` ile aynı anlam |
| `hazards` | metin dizisi | Model tarafından bildirilen tehlikeler (ilk tehlike konuşmanın başına `Dikkat: ...` olarak garanti edilir) |
| `visible_text` | metin | Modelin okuduğu yazılar (bulut yoksa ham OCR metni) |
| `critical_values` | dizi | Her biri `{kind, value, verified, status, ocr_value, safety_critical}`; `kind` ∈ `expiry, dosage, price, banknote, bus_line, door_number, phone, other`; `status` ∈ `verified, unconfirmed, conflict` |
| `confidence` | `high` \| `medium` \| `low` \| `null` | `low` ise konuşma `Emin değilim, ` ile başlar; OCR geri düşüşünde `null` |
| `retake_advice` | `none` \| `closer` \| `farther` \| `more_light` \| `hold_steady` \| `center_object` \| `remove_glare` | Etkin yeniden çekim önerisi (konuşmaya profil diliyle eklenir) |
| `safety_filtered` | bool | Güvenlik süzgeci bir ifadeyi değiştirdi mi |
| `detail` | bool | Kullanıcı ayrıntı istedi mi |
| `note` | metin \| `null` | Geri düşüş notu, örn. `Bulut asistanı kapalı; yalnız yazıyı okuyabildim.` |
| `highlights`, `expired`, `expiring_soon` | | OCR akıllı alanları (`/v1/ask` ile aynı) |
| `intent` (`scene`), `profile`, `speech_rate`, telemetri alanları, `timing_ms` | | `timing_ms` içinde `vlm` süresi de vardır |
| `vlm_model`, `vlm_tokens` | isteğe bağlı | Yalnız bulut cevabında: cevabı veren model (sunucu tarafı yedek model devreye girdiyse farklı olabilir) ve `input/output/cache_read/cache_write` token sayıları |

Başlıklar: `X-Answer-Source`, `X-Vlm-Status`, `X-Timing-Ms` (`total,decode,ocr,vlm,tts,cache`), `X-Detected-Intent: scene` ve diğer telemetri başlıkları. Bozuk JPEG `422 image`, TTS/OCR alt süreç hatası `503 engine` döner; bulut hatası hiçbir zaman hata kodu üretmez.

### `/v1/ask` yönlendirmesi

Hızlı regex yolu önce çalışır ve sözleşmesi değişmez. İzinli istekte bulut modeli yalnız iki durumda devreye girer: (1) soru serbest/görsel ise (`ne var`, `bu ne`, `anlat`, `tarif et`, `hangi otobüs`, `nerede` …; bu durumda bulut ve OCR paralel çalışır), (2) iyi pozlanmış karede OCR kullanılabilir metin bulamadıysa. Bu yanıtlar `/v1/ask` alanlarına ek olarak `source`, `vlm_status`, `critical_values` vb. taşır; `intent` mevcut 10 kanonik değerden biri kalır. Karanlık/kapalı lens karelerinde bulut çağrılmaz, eski `422 no_text` davranışı korunur. `/v1/ask/stream`, `/v1/read` ve `/v1/read/stream` bulut katmanını kullanmaz.

### Çift okuyucu ("çift okuyucu") doğrulaması

Bulut çağrısı bir iş parçacığında, Tesseract OCR + `extract_smart_highlights` istek iş parçacığında aynı anda çalışır; toplam süre ikisinden uzun olanıdır. Modelden kritik değerleri `speech` yerine `critical_values` alanına yazması istenir; konuşmadaki sayıları sunucu kendisi kurar.

| Tür | Normalleştirme | Uyuşursa | Uyuşmazsa / OCR teyit edemezse |
|---|---|---|---|
| `dosage` | sayı + birim (`0,5 mg` = `0.5 mg`, `µg` = `mcg`, `500 miligram` = `500 mg`, `1.000 mg` = `1000 mg`, `beş yüz miligram` = `500 mg`) | `Doz 500 mg.` | **Sayı hiç söylenmez:** `Doz bilgisini doğrulayamadım, bu yüzden söylemiyorum.` + yeniden çekim önerisi |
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
- Model hatası benzetimdir, gerçek Claude cevabı değildir.
- Benzetimde iki okuyucunun hataları bağımsız seçilir; gerçekte aynı bulanık pikseller iki okuyucuyu birlikte yanıltabilir, bu durumda gerçek azalma daha düşük olur.
- Görüntüler sentetiktir.
- Tohum 1, 3, 4 ve 5 geliştirmede kullanıldı. Bulunan hatalar düzeltildi; ayrıntı [5 Aralık raporunda](../../docs/incidents/2026-12-05-rakiplere-karsi-tasarim.md).

Çalıştırma: `.tools/placement-python/bin/python scripts/tests/benchmark_dual_reader.py --images 1500 --seed 6` (≈70 sn). Rapor `release/reports/` altına yazılır.

### Güvenlik süzgeci ve uzunluk sınırı

- Türkçe büyük/küçük harf duyarsız kalıplar: `güvenle ...`, `geçmek güvenli`, `güvenli(dir)` (`güvenli değil` hariç), `şimdi/karşıya geç`, cümle sonunda `geç / geçebilirsin / yürüyebilirsin`, `tehlike yok` → cümleden çıkarılır; `yol boş/açık`, `araç yok/gelmiyor`, `trafik yok` → `Kamerada araç seçemedim ama kamera her yönü göremez.`; `engel yok`, `önün açık` → engel karşılığı. Ardından `Geçmeden önce trafiği kulağınla da kontrol et.` (yaşlı profilinde `kulağınızla ... edin`; trafik bağlamı yoksa baston uyarısı) eklenir.
- Trafik/yaya ışığından söz eden her cevaba kulakla kontrol cümlesi bir kez eklenir.
- `confidence: low` → `Emin değilim, ` öneki.
- Sert karakter sınırı (normal / ayrıntılı): `cocuk` 220 / 420, `yetiskin` 280 / 650, `yasli` 260 / 600, `uzman` 180 / 450. Kısaltırken önce yeniden çekim önerisi, sonra ek betimleme cümleleri düşer; tehlike ve kulak/baston uyarısı asla düşmez.

### Model ayarları ve gerekçeleri

- Model `claude-opus-5-5`; `thinking: {"type": "adaptive"}` (bu modelde düşünme kapatılamaz), `output_config.effort: "low"`: iki cümlelik, gerçek zamanlı sesli cevap için düşünmeyi kısa tutar. Varsayılan `medium` ilk token süresini uzatır; kaldırım kenarında bekleyen kullanıcı için gecikme kalite kaybından pahalıdır. Kalite düşerse ölçüp `medium`'a geçilmeli.
- Yapılandırılmış çıktı: `output_config.format` ile `additionalProperties: false` ve tüm alanları `required` olan JSON şeması; yanıt yine de sunucuda katı biçimde doğrulanır.
- Sunucu tarafı ret yedeği: `client.beta.messages.create(..., betas=["server-side-fallback-2026-07-01"], fallbacks="default")`. Son yanıtta `stop_reason: "refusal"` tüm zincirin reddettiği anlamına gelir → OCR'a düşülür. `stop_reason` içerik okunmadan önce denetlenir (`max_tokens`, `pause_turn` vb. de geri düşüş).
- İstemci: `anthropic.Anthropic(timeout=12.0, max_retries=1)` (kimlik bilgisi ortamdan); motor ayrıca `REHBER_SCENE_DEADLINE_S` (varsayılan 15 sn) duvar saati sınırı uygular, aşılırsa OCR cevabı döner.
- Sistem talimatı sabittir ve `cache_control` ile önbelleğe alınır; profil/ayrıntı/soru görüntüden sonra kullanıcı mesajındadır. Asistan ön-doldurma (prefill), `temperature`/`top_p` kullanılmaz.
- Hata zinciri (özelden genele): `RateLimitError` → `APIStatusError` (401/403 → `auth_error`) → `APITimeoutError` → `APIConnectionError` → diğer. (`APITimeoutError`, `APIConnectionError`'ın alt sınıfı olduğu için önce yakalanır.)

### Yapılandırma

1. `pip install -r requirements.txt` (`anthropic==1.17.0`; paket yoksa servis ve testler yine çalışır, durum `sdk_missing` olur).
2. Kimlik bilgisi: yerel geliştirmede `ant auth login`, konteynerde `ANTHROPIC_API_KEY` ortam değişkeni (anahtar dosyaya yazılmaz; `compose.yaml` yalnız ortamdan geçirir).
3. `REHBER_SCENE_ENABLED=1`.
4. Cihaz her istekte `X-Cloud-Consent: 1` göndermeli; izin kullanıcı ayarından gelmelidir.

### Maliyet tahmini (istek başına, **tahmindir, ölçülmedi**)

Fiyatlar: Opus 5.5 girdi $4/MTok, çıktı $20/MTok, önbellek okuma $0,20/MTok, 5 dakikalık önbellek yazma $5/MTok. Görüntü tokenı ≈ genişlik × yükseklik / 750.

| Kalem | Varsayım | Token | Maliyet |
|---|---|---|---|
| Görüntü (1024×768'e küçültülmüş) | 1024 × 768 / 750 | ≈ 1.050 | $0,0042 |
| Kullanıcı metni + çıktı şeması | kaba tahmin | ≈ 100–300 | ≈ $0,0004–0,0012 |
| Sistem talimatı (4.085 karakter) | önbellekten okuma | ≈ 1.200–1.600 | ≈ $0,0003 |
| Çıktı (kısa düşünme + JSON) | `effort: low` | ≈ 200–600 | $0,004–0,012 |
| **Toplam (önbellek sıcak)** | | | **≈ $0,009–0,018 (yaklaşık 1–2 sent)** |
| İlk istek / 5 dk sonra (önbellek yazma) | sistem talimatı $5/MTok | | **+ ≈ $0,007** |

Gerçek tüketim her bulut cevabındaki `vlm_tokens` alanından izlenmelidir (`cache_read` sıfır kalıyorsa önbellek tutmuyordur).

## Gizlilik

- Bulut modeli yalnız istek başına açık izinle (`X-Cloud-Consent: 1` / `cloud=1`) çağrılır; izin yoksa kare sunucudan dışarı çıkmaz.
- Gönderilen kare en fazla 1024 piksele küçültülür ve çözülmüş piksellerden yeniden JPEG'e kodlanır: EXIF (GPS konumu, cihaz, saat), ICC ve diğer üst veriler silinir; yön bilgisi silinmeden önce uygulanır.
- Kişi tanıma yapılmaz: model kişilerin kim olduğunu, adını, yaşını, etnik kökenini, duygusunu söylememek üzere yönlendirilir; kişiler yalnız genel ve konumla anlatılır.
- Servis görüntüleri, soruları ve cevapları **kaydetmez ve günlüğe yazmaz**; bulut cevapları önbelleğe de alınmaz (yalnız mevcut OCR metin önbelleği bellek içindedir, diske yazılmaz). Üretimde `ANTHROPIC_LOG` ayarlanmamalıdır (SDK hata ayıklama günlüğü istek gövdesini yazabilir).
- İzinle gönderilen kareler Anthropic API'sine iletilir ve Anthropic'in ticari API veri saklama koşullarına tabidir; dağıtımdan önce güncel politika kontrol edilmeli, gerekirse sıfır veri saklama (ZDR) anlaşması değerlendirilmelidir.

## Ortam değişkenleri

- `REHBER_TOKEN`: Cihazın `Authorization: Bearer ...` anahtarı. Rastgele ve en az 32 bayt ASCII olmalı.
- `REHBER_DOMAIN`: Caddy'nin sertifika alacağı alan adı.
- `REHBER_TTS_ENGINE`: `espeak` (varsayılan) veya `piper`.
- `REHBER_PIPER_MODEL`: `piper` seçildiyse `.onnx` Türkçe ses modeli yolu.
- `REHBER_AUDIO_GAIN`: MP3 ses kazancı (`0.10–2.00`, varsayılan `0.85`).
- `REHBER_SCENE_ENABLED`: `1` ise bulut sahne katmanı açılır (varsayılan kapalı).
- `ANTHROPIC_API_KEY`: Bulut katmanı için API anahtarı (yalnız ortamdan; yerel geliştirmede `ant auth login` de kullanılabilir).
- `REHBER_SCENE_DEADLINE_S`: Bulut cevabı için duvar saati sınırı (saniye, varsayılan `15`).

## Çalıştırma

```sh
cd services/ocr
cp .env.example .env
# .env içine REHBER_TOKEN ve REHBER_DOMAIN yaz
docker compose up --build
```

## Test ve ölçüm

```sh
.tools/placement-python/bin/python -W error -m unittest tests/service/service_test.py tests/service/scene_test.py tests/service/framing_test.py -v
.tools/placement-python/bin/python -W error scripts/tests/benchmark_fast_read.py
```

Testler HTTP sözleşmesini, gerçek JPEG doğrulamasını, ön-kontrol kapılarını, düşük ışık/parlama iyileştirmesini, sıcak ışık renk telafisini, 10 soru niyetini, 4 yaş profilini, NDJSON/SSE aşama akışını, akış kapatıldığında slot salımını ve eşzamanlı istekleri denetler; OCR/TTS alt süreçleri ve ağ katmanı taklit edilir. Fiziksel cihaz, gerçek TLS, gerçek Tesseract/Piper üretimi ve üretim yükü doğrulanmadı.

`scene_test.py` bulut katmanını sahte bir istemciyle (gerçek API çağrısı yok) denetler: Claude istek parametreleri (model, beta başlığı, `fallbacks`, `effort`, şema, uyarlanabilir düşünme, ≤1024 px EXIF'siz JPEG), izin kapısı, her hata türünde OCR'a geri düşüş (`anthropic` kurulu değilken dahil), ret/`max_tokens`/bozuk JSON, doz/SKT/fiyat/banknot/hat için çift okuyucu uyuşma-çelişki durumları, bulut ve OCR'ın paralel çalışması, güvenlik süzgeci, profil uzunluk sınırları, `/v1/describe` HTTP sözleşmesi ve `/v1/ask` yönlendirmesi. `framing_test.py` kadraj koçunu denetler: TSV ayrıştırma, sağ/üst/iki yan kesilme, küçük yazı, tek gürültülü kelimenin yok sayılması, profil cümleleri, okuma sesine önerinin eklenmesi ve `/v1/read` yanıtındaki `X-Aim` başlığı. Gerçek kamerayla kesilme eşikleri ölçülmedi. Gerçek API gecikmesi, gerçek model cevap kalitesi (Türkçe, kişi tanımama, kurala uyum), önbellek isabeti ve gerçek token maliyeti **ölçülmedi**; bu makinede API anahtarı yoktur.

## Güvenlik sınırları

- JPEG en fazla 2 MiB, çözünürlük en fazla 8 MP, soru metni en fazla 256 karakter.
- Caddy istek gövdesini 2 MiB ve zaman aşımını 60 saniye ile sınırlar (`flush_interval -1`).
- Servis konteyneri salt okunur dosya sistemi, 512 MB bellek, 2 CPU ve 64 PID sınırıyla çalışır.
- Yanıtlar `Cache-Control: no-store` ve `X-Content-Type-Options: nosniff` taşır.
