# RehberUsbRead: USB kablosuyla okuma döngüsü (Wi-Fi yok)

Masada ESP32-CAM'in okuma yolunu ağsız denemek için ayrı bir sketch. Kare USB kablosundan dizüstüne gider, dizüstü okur, cevap aynı kablodan karta döner. `RehberPoc`'a ve NVS ayarlarına dokunmaz; deneme bitince `RehberPoc` yeniden yüklenir.

- Dizüstü tarafı: [`scripts/hardware/usb_read_bridge.py`](../../../scripts/hardware/usb_read_bridge.py), testi [usb_read_bridge_test.py](../../../tests/poc/usb_read_bridge_test.py) (`scripts/check.sh` içinde).
- Okuma kodu sunucununkiyle aynı: `services/ocr/app.py` `Engine.ask`, yerel Tesseract ile (bulut kapalı). `--server` verilirse aynı kare REHBER sunucusunun `POST /v1/ask` ucuna gider.

**Durum (8 Aralık 2026):** AI-Thinker ESP32-CAM + ESP32-CAM-MB üzerinde çalıştırıldı. Bu kartta sensör **OV3660** (PID 0x3660). `--warnings all` ile uyarısız; program 398.695 bayt (%12), global değişkenler 34.836 bayt (%10).

## Kullanım

```sh
# derle ve yükle (ESP32 çekirdeği 3.3.2, .tools/esp32.yaml)
.tools/arduino-cli compile --config-file .tools/esp32.yaml --fqbn esp32:esp32:esp32cam firmware/esp32/RehberUsbRead
.tools/arduino-cli upload  --config-file .tools/esp32.yaml --fqbn esp32:esp32:esp32cam -p /dev/ttyUSB0 firmware/esp32/RehberUsbRead

# köprü (pyserial gerekir: .tools/placement-python/bin/pip install pyserial)
.tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --save /tmp/rehber-usb-okuma
```

Köprü kartı sıfırlar, ilk önizleme karesini bekler. `--auto` ile otomatik okuma açık başlar (sayfadaki kutudan da açılıp kapanır). `--vlm gemma4:e4b-it-q4_K_M` yazıyı yerel görsel dil modeline okutur (aşağıda); önerilen başlatma:

```sh
.tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --auto --vlm gemma4:e4b-it-q4_K_M
``` Okuma tetikleri: terminalde Enter, tarayıcıda `http://127.0.0.1:8090/` sayfasındaki **Oku** düğmesi (canlı görüntü de orada) ya da `curl -X POST http://127.0.0.1:8090/read`. `--once` tek okuma yapıp çıkar (başarıda çıkış kodu 0). `--save` her okuma karesini `.jpg`, cevabını `.json` olarak yazar.

## Protokol

UART0, **1 500 000 baud** 8N1. Sayılar little-endian; crc32 zlib/IEEE CRC'si (`esp_rom_crc32_le(0, …)` = `zlib.crc32`).

| Yön | Çerçeve | Anlam |
|---|---|---|
| kart → dizüstü | `#…\n` | metin satırı (ASCII) |
| kart → dizüstü | `RFRM` u32 uzunluk, JPEG | canlı önizleme, VGA; bozuksa atılır |
| kart → dizüstü | `RIMG` u32 id, u32 uzunluk, u32 crc, JPEG | okuma karesi, UXGA 1600×1200 (RehberPoc ile aynı boy) |
| dizüstü → kart | `READ <id>\n` veya `READ <id> F<0..255>\n` | bir okuma karesi iste (isteğe bağlı GPIO4 yumuşak flaş parlaklığıyla) |
| dizüstü → kart | `FLASH <0..255>\n`, `BEACON 0\|1\n` | GPIO4 beyaz LED feneri (en çok 180, `FlashGuard` ısıl koruma; kesince `#FLASH 0 thermal`) / yürüyüş görünürlük nabzı. Köprü feneri kullanmaz, yalnız güvenlik için `FLASH 0` gönderir |
| dizüstü → kart | `NIGHT 0\|1\n`, `AE <-2..2>\n`, `WB <0..4>\n` | az ışık kazancı (sensöre göre: OV3660 ham tavan 31× / açılış varsayılanı 15,5×, OV2640 16×; cevap `#NIGHT 1 gain=0x1f0`), pozlama telafisi, beyaz dengesi |
| dizüstü → kart | `CAP\n` | kart yeteneklerini sor (`#CAP flash=1 night=1 beacon=1 btn=13 pid=0x…`) |
| kart → dizüstü | `#BTN READ\|LIGHT\|STOP\n` | isteğe bağlı GPIO13→GND fiziksel düğme olayı (tek / çift / uzun basış) |
| dizüstü → kart | `LIVE 0\n` / `LIVE 1\n` | önizlemeyi durdur / sürdür |
| dizüstü → kart | `MIRROR 0\n` / `MIRROR 1\n`, `FLIP 0\n` / `FLIP 1\n` | sensörün sağ-sol aynalaması / baş aşağı çevirmesi; kart `#ORIENT mirror=… flip=…` ile bildirir (açılışta da yazar) |
| dizüstü → kart | `RTXT` u32 id, u32 uzunluk, u32 crc, UTF-8 | cevap (en çok 2048 bayt); kart `#TXT <id> ok …` ya da `#TXT <id> bad crc` ile onaylar |

Kart cevabı yalnız onaylar; `RehberPoc`'ta bu noktada hoparlör ve titreşim devreye girer. Köprü, kablodan bozuk ya da hiç gelmeyen kare için bir kez yeni kare ister (`attempts`); "yazı yok", "bulanık" gibi okuma cevapları tekrar sebebi değildir.

## Odak ve otomatik okuma ("netken oku")

OV3660 modülü **sabit odaklı**: lens motoru yok, esp32-camera'da otomatik odak işlevi yok (yalnız `set_sharpness`). Odağı açan bir ayar bulunmuyor. 8 Aralık 2026'da yakından çekilen ders kitabı sayfalarında gövde yazısı karede 15–20 piksel boyundaydı ama tümden bulanıktı: sorun çözünürlük değil, odak uzaklığı.

Bu yüzden lens yerine sayfa oynatılır. Köprü her önizleme karesini ölçer (kare başına ≈ 4 ms):

- **netlik**: 640×480 gri karede Laplace varyansı (netteki kâğıt 50–130, odak dışı kitap sayfası 9–23, düz duvar 6);
- **hareket**: ardışık 80×60 gri kareler arasındaki ortalama mutlak fark (sabit sahne 0,3; 4 piksel kayma ≈ 3);
- **parlaklık**: ortalama gri (sunucu gibi < 35 karanlık sayılır; karanlıkta gürültü netlik gibi görünür).

Otomatik açıkken kare **3 ardışık karede sabit** (hareket < 2,5), **karanlık değil**, **netlik ≥ 10** ve **son 4 saniyenin en net karesinin en az %80'i** olunca okuma başlar; kontrast odaklamadaki "tepe noktasında dur" gibi. Okumadan sonra sahne okuma anındaki kareden belirgin ayrışana (fark > 10, yeni sayfa) kadar yeniden tetiklemez; elle yapılan okuma da sayılır. Sayfadaki netlik çubuğu o anki netliği son saniyelerin en iyisine oranla gösterir (yeşil: okunabilir), altındaki satır ne yapılacağını söyler ("Sabit tutun.", "Daha net bir uzaklık vardı…", "Okundu. Yeni sayfa için kâğıdı değiştirin.").

Elde tutulan kamerada 20 saniyelik ölçümde hareketin çeyreği 2,0'ın, en küçüğü 0,9'un altındaydı: eşik elde ulaşılabilir. Gerekirse `--auto-still` ve `--auto-min-sharp` ile değiştirin. Hiçbir uzaklıkta yazı net olmuyorsa çözüm lensi elle yakına odaklamak ya da otomatik odaklı bir modüle (OV5640 AF) geçmektir.

## Yerel görsel dil modeli (`--vlm`)

Tesseract bu kameranın gerçek karelerinde zayıf (eğiklik, düzensiz ışık, odak bulanıklığı). 8 Aralık 2026'da dizüstünde (RTX 3070 8 GB, Ollama 0.40.17) dört okuyucu aynı 145 gerçek kare, 24 yapay sayfa (tohum 23; 4 bulanıklık düzeyi × 6) ve 6 yazısız sayfayla karşılaştırıldı. Model istemi İngilizce, yazı Türkçe korunarak, `temperature 0`, düşünme kapalı:

| | Tesseract (DPI düzeltmeli) | Gemma 3n E2B (q8) | Gemma 4 E2B (q8) | **Gemma 4 E4B (q4_K_M)** |
|---|---|---|---|---|
| Gerçek karelerde bulunan bilinen sözcük | 31 | 229 | 268 | 244 |
| Yapay sayfa karakter hatası, net / ağır bulanık | %9,1 / %70,1 | %0,6 / %8,7 | %0,3 / %2,4 | **%0,2 / %1,7** |
| Uydurulan sayı grubu (24 sayfa) | 24 | 1 ("12.2027" → "12.02.2027") | 0 | **0** |
| Bulanık kitap sayfası (sayfada: 1937, Gazi Orman) | anlamsız | "1907 … Osman Ögütçü" | "887 yıldır" | **"1937 … Gazi Orman Çiftliği'ne"** |
| Tekrar döngüsü / en uzun çağrı | — | 9 / 21 s | 3 / 15 s | **0 / 2,5 s** |
| Yazısız sayfada yazı uydurma | 0/6 | 0/6 | 0/6 | 0/6 |

Gemma 4 E4B seçildi: E2B biraz daha çok sözcük buluyor ama bulanıkta tahmin ediyor; E4B okuyamadığını söylemiyor, duruyor. GPU'da medyan 0,74 s (%100 GPU, ≈ 6,2 GB). Yalnız işlemcide (2 iş parçacığı, sunucu kabı gibi) Gemma 3n görüntü başına 10–30 s sürdü: GPU'suz sunucuda pratik değil.

Koruma (`OllamaReader`, köprüde): model yazıyı çıkarır, Tesseract aynı kareyi aynı anda okur. Cevap Tesseract yolundaki gibi `answer_question` ile kurulur, sonra bulut katmanının çift okuyucu kuralından geçer (`verify_critical_values` + `compose_speech`): Tesseract'ın doğrulamadığı **son kullanma tarihi, fiyat ve doz söylenmez** ("… doğrulayamadım, bu yüzden söylemiyorum" + yeniden çekim önerisi). Kitaptaki yıl gibi kritik olmayan sayılar denetlenmez. Çıktı 600 belirteçle ve 15 s ile sınırlı; sızan denetim belirteçleri ve 3+ kez art arda tekrarlanan satırlar atılır (tekrarlanan rakamlara dokunulmaz). Ollama kapalıysa ya da geç kalırsa "Okuyamadım, yerel model cevap vermedi" denir. 10 Aralık'a dek bu durumda Tesseract'ın okuması seslendiriliyordu, ama bu kamerada çoğu zaman anlamsız çıkıyordu. Kullanıcının isteğiyle yazıyı artık yalnız Gemma okuyor; Tesseract yalnız sayı denetçisi. Sayfa sözlü cevabın altında modelin tam metnini ve sayı denetiminin sonucunu da gösterir.

Ölçüm betikleri (`compare.py`, `vlm_eval.py`) depoya alınmadı; sayılar bu oturumun çıktısıdır. Kurulum: `ollama pull gemma4:e4b-it-q4_K_M` (6,6 GB).

**Dizüstü prize takılı olmalı.** 10 Aralık 2026'da pilde (şarj aleti takılı değil, işlemci `powersave`) aynı model VGA karenin girişini 4,3 s'de, tam boy (UXGA, 904 belirteç) karenin girişini 16,9 s'de işledi. Her okuma 15 s sınırına takıldı (sayfada `vlm_error: TimeoutError`). Cevap o gün Tesseract'tan kuruldu, bugün "okuyamadım" olur. Yukarıdaki 0,74 s'lik medyan prizde ölçüldü.

Köprü kablo süresini okuyucu süresinden ayrı sayar: kare `read_timeout` (8 s) içinde gelmezse yeniden istenir. Kare sağlam geldiyse okuyucuya ayrıca `answer_timeout` (60 s) tanınır ve kare yeniden istenmez. 10 Aralık'a dek ikisi tek 8 s'lik sürede sayılıyordu. Yavaş bir okumanın cevabı bu yüzden atılıyor, kare boşuna yeniden isteniyordu. Sayfa da yanlışlıkla "cihaz okuma karesini göndermedi" diyordu. Bunu `usb_read_bridge_test.py` içindeki yavaş/takılan okuyucu testleri yakalıyor.

## Sayfa ve kameraya soru sorma (10 Aralık 2026)

Sayfa ([`scripts/hardware/bridge_page.html`](../../../scripts/hardware/bridge_page.html), tek dosya, dışarıdan yazı tipi ya da betik yüklemez) http://127.0.0.1:8090/ adresinde. Köprü dosyayı her istekte yeniden okur; köprü çalışırken düzenlenebilir.

- **Görüntü donmaz:** sayfa kareleri tek tek ister (`GET /frame?after=N`, belirteçli). Bağlantı koparsa ya da köprü yeniden başlarsa kendiliğinden devam eder. Eski MJPEG akışı (`/stream`) bir kez koptuğunda sayfa donuk kalıyordu. Okuma sırasında kart 1600×1200 kareyi aynı kablodan gönderdiği için önizleme yaklaşık 1–2 s durur. Sayfa bunu saklamaz: "Fotoğraf çekiliyor, görüntü bir an durur", ardından "Okunuyor" yazar ve okunan kareyi köşede gösterir (`GET /last.jpg`; "Kim var?" kareleri gösterilmez). 3 saniyeden uzun kare gelmezse "Görüntü gelmiyor: kablo takılı mı?" der.
- **Sarı şerit:** bilekliğin söyleyeceği cümle. Altında Oku, soru kutusu + Sor, Kim var? ve "Netken kendiliğinden oku" anahtarı. Klavye: Boşluk okur, `/` soru kutusuna gider, K kim var diye sorar.
- **Bilekliğin sesi:** "Dinle" (klavye: D) cevabı yerel Piper sesiyle (`tr_TR-dfki-medium`, sunucunun TTS'iyle aynı model) çalar; "Cevabı bilekliğin sesiyle oku" açıksa her yeni cevap kendiliğinden okunur (tarayıcı hatırlar). Köprü sesi cevap gelir gelmez arka planda hazırlar (`GET /speech?id=N`, belirteçli), düğmeye basınca bekletmez. Piper ya da ses modeli yoksa düğme görünmez; `--no-voice` kapatır. İnternet kullanılmaz.
- **Liste sayfa yenilenince kaybolmaz:** köprü son 15 cevabı bellekte tutar (`GET /recent`, belirteçli, fotoğrafsız).
- **Hatalar düz Türkçe:** "Kamera fotoğrafı göndermedi. Kablo takılı mı…", "Okuyucu zamanında cevap vermedi. Ollama çalışıyor mu…"; ham hata "Neden böyle söyledi?" altında.
- **"Neden böyle söyledi?"** (geniş ekranda sağda, açık) okunan yazı, bakış (tabela, cisim, renk, güven), sayı denetimi, internet araması, süreler, bilekliğin cevabı alıp almadığı ve okunan kare. Sağda son 15 cevap; tıklanınca ayrıntısı açılır. Terminalden ya da otomatik okumadan gelen cevaplar da listelenir.
- **Kameraya soru (`POST /ask`, en çok 200 harf):** soru yeni bir kareyle okuyucuya gider.
  - Tarih, doz, alerjen, fiyat, telefon ve numara soruları ("Son kullanma tarihi ne?") okunan yazıdan cevaplanır; sayılar Tesseract'la doğrulanmadıkça söylenmez.
  - Geri kalanı ("Bu ne renk?", "Işık açık mı?", yazısız "Bu ne?") Gemma'nın kareye bakarak verdiği en çok 35 sözcüklük cevaptır. Cevaptaki tarih/doz/fiyat da aynı denetimden geçer, güvenlik iddiası süzülür (`scene.filter_unsafe_speech`).
  - Kişi hakkındaki sorulara tarif verilmez: "Görüntüde bir kişi var. Kişileri anlatmıyorum; kim olduğunu "Kim var?" söyler."
  - `--web` açıksa Gemma bu soruda da arama isteyebilir; kurallar aynı.
  - İlk canlı deneme (karanlık oda): "Bu ne renk?" → "Fotoğrafta hiçbir renk görünmüyor, tamamen siyah bir görüntü var.", soru çağrısı 0,46 s.

## Daha net okuma karesi: sabit an ve işleme (10 Aralık 2026)

Kullanıcı isteği: "capture video before capturing the photo and use software that renders the picture more clearly", en çok yarım saniye ek süreyle. Tasarım ve plan: `docs/superpowers/specs/2026-12-10-sharper-read-photo-design.md`, `docs/superpowers/plans/2026-12-10-sharper-read-photo.md`.

- **Sabit an deklanşörü:** Oku, Sor ve Kim var? READ'i hemen göndermez. Önizleme videosunu en çok 0,5 s izler (`--steady-wait`, 0 = kapalı). Otomatik okumanın eşikleriyle hareket azaldığında ve netlik son saniyelerin zirvesine yaklaştığında çeker; o an gelmezse 0,5 s'de yine çeker. Sayfa beklerken "Sabit tutun…" der. Otomatik okuma zaten sabitken tetiklendiği için beklemez. Sonuçta `shutter` alanı (bekleme, sabit mi, hareket, netlik) ve sayfada "Deklanşör" satırı var.
- **Telefon tarzı işleme** ([`scripts/hardware/photo_enhance.py`](../../../scripts/hardware/photo_enhance.py)): loş karede yalnız parlaklık kanalı gamma ile yükseltilir; aydınlık karede dokunulmaz (aynı bayt döner). 1600×1200'de 15–40 ms. `--no-enhance` kapatır.
- **Ölçüm karar verdi** ([`scripts/tests/eval_photo_enhance.py`](../../../scripts/tests/eval_photo_enhance.py), loş/düz/bulanık/hareketli/temiz yapay sayfalar, 48 sayfa):
  - Yerel kontrast (CLAHE) ve keskinleştirme Gemma'yı biraz kötüleştirdi (tohum 40: CER ,0152 → ,0230) ve bulanık sayfada Tesseract'ı bozdu (,264 → ,500). Bu yüzden kullanılmıyor.
  - Yalnız aydınlatma, görülmemiş tohum 41'de: Tesseract CER ,248 → ,155; loş sayfalarda ,674 → ,003; temiz sayfada zarar yok. Gemma'da fark yok (,0136 → ,0136).
  - Sonuç: **Tesseract (tarih, doz, fiyat doğrulayıcısı) işlenmiş kareyi, Gemma özgün kareyi okur.** Loş ortamda daha çok sayı doğrulanır, "doğrulayamadım" azalır. Sayfanın "İşleme" satırı hangisinin ne okuduğunu söyler.
  - Gemma'ya işlenmiş kare gitmediği için tabela ölçümü tekrarlanmadı (tohum 34 harcanmadı; `eval_sign_look.py --compare-enhance` hazır).
- **Sınır:** yapay sayfalar; gerçek kamerada loş + bulanık karede Tesseract tohum 41'de kötüleşti (,328 → ,399). Kartın kendi ayarı (kısa pozlama, kart üstü keskinlik) ve çoklu kare birleştirme yapılmadı: ilki firmware ve elde deneme, ikincisi her kare için ~1 s kablo süresi ister.
- İlk canlı okuma: sahne sabitti, beklemeden çekti; kare aydınlıktı (127/255), işleme değiştirmedi (20 ms).

## Yol tabelası ve cisim (`--vlm`, 10 Aralık 2026)

Gemma yazıyı okuduktan sonra aynı kareye ikinci bir soruyla bakar ([`scripts/hardware/scene_look.py`](../../../scripts/hardware/scene_look.py), testleri [scene_look_test.py](../../../tests/poc/scene_look_test.py)). Cevap tek "Oku" düğmesinden gelir:

- **Trafik tabelası:** model 31 tabeladan birini seçer, cevabı JSON şemasıyla sınırlı. Seçmeden önce tabelanın biçimini, rengini ve simgesini kendi sözleriyle yazar. Kullanıcıya söylenen ad ve anlam sabit Türkçe cümlelerdir, örneğin "Dur tabelası. Araçlar burada tamamen durmak zorunda." Model anlam yazmaz. Listede olmayan tabela için "Bir trafik tabelası var ama hangisi olduğundan emin değilim." denir.
  - Hız sınırındaki sayı ancak yazı okumasında da geçiyorsa söylenir. Geçmiyorsa çekinceyle söylenir: "Galiba hız sınırı tabelası … sayısını okuyamadım."
  - Yaya geçidi ve ışıklı kavşak tabelalarından sonra "Geçmeden önce trafiği kulağınla da kontrol et." denir.
- **Yön tabelası:** "Yön tabelası: Kızılay sağda, 2 kilometre." Yer adı ve uzaklık yalnız yazı okumasında da geçiyorsa söylenir. Birimsiz sayı kilometre sayılır (KGM yön levhaları).
- **Sağ/sol söylenmez:** mecburi yön ve dönüş yasağı tabelalarında model sağı solu yarı yarıya karıştırdı (18 okun 10'u doğru). Bu yüzden yalnız tabelanın türü söylenir: "… okun yönünü söyleyemiyorum."
- **Cisim:** tabela yoksa ve karede yazı yoksa öndeki cisim söylenir: "Önünde bir su şişesi var." Kişi her zaman yalnız "bir kişi" diye anılır; kim olduğunu yüz tanıma ("Kim var?") söyler. Düşük güvende "Galiba … emin değilim." denir.
- **Giysinin rengi:** öndeki cisim giyilen ya da taşınan bir şeyse rengi ve deseni de söylenir: "Önünde lacivert ve beyaz çizgili bir gömlek var.", "Önünde kahverengi ve siyah bir ayakkabı var." Üzerinde yazı varsa rengin ardından okunur: "Önünde beyaz bir tişört var. Üzerinde: NASA."
  - Model 17 renkten (siyah, beyaz, gri, kırmızı, bordo, pembe, turuncu, sarı, bej, kahverengi, haki, yeşil, turkuaz, açık mavi, mavi, lacivert, mor) en çok iki tane, 6 desenden (düz, çizgili, kareli, puantiyeli, çiçekli, desenli) bir tane seçer. Söylenen sözcükler sabittir.
  - Renk yalnız cismin adı bir giysiyse söylenir (`GARMENTS`: tişört, gömlek, kazak, pantolon, ayakkabı, şapka, atkı, çorap, çanta…). Modelin "giysi" işaretine güvenilmez: uzaktaki bir kişi kareli etek giyiyordu, model işareti açtı ama cisme "bir yol" dedi.
  - Giysiyi giyen kişi anlatılmaz, yine yalnız "bir kişi" denir. Askıdaki, mankendeki, elde tutulan, yatağa serilen giysi söylenir. Kişinin üzerindeki giysinin (kendi gömleğine bakmak dahil) rengi söylenmez.
- Uzun yazıda (25 sözcükten fazla, örneğin kitap sayfası) ikinci bakış yapılmaz. Bir okuma prizde yaklaşık 1,4 s sürer (yazı 0,7 s + bakış 0,7 s).
- Hiçbir cümle güvenlik garantisi vermez (`scene.filter_unsafe_speech`). Sayfa modelin tarifini ve seçimini de gösterir ("Bakış: …").

Ölçüm ([`scripts/tests/eval_sign_look.py`](../../../scripts/tests/eval_sign_look.py)):
- **Veri:** Wikimedia Commons'taki Türkiye trafik işareti çizimlerinden 79 tabela (CC BY-SA 4.0 / CC0; `.tools/datasets/tr-road-signs`). Etiketler çizimlere bakılarak elle yazıldı.
- **Kareler:** her tabela yapay bir sokak karesine farklı boyut, açı ve parlaklıkla yapıştırıldı, net ve 2,5 px bulanık. Ayrıca tabela olmayan 10 kare (dükkân tabelası, boş sahne), ikişer kez.
- **Tohumlar:** 31 istemi ayarlamak için kullanıldı. 32 ilk kez görüldü:

| 32. tohum, 158 tabela karesi | Net (79) | Bulanık (79) |
|---|---|---|
| Doğru | 66 | 73 |
| "Emin değilim" / "galiba" | 3 | 2 |
| Emin gibi yanlış | 10 | 4 |

- **Tabela olmayan kareler:** 20/20 doğru (dükkân tabelasına "tabela" demedi).
- **Yaya ve okul geçidi:** 8/8 doğru.
- **Yön tabelası okları:** 36 okun 29'u doğru. 4 ok yanlış söylendi, hepsi yakın hata: "ileride" yerine "sağ ileride", "sağ ileride" yerine "sağda".
- **Emin gibi yanlışlar:**
  - çoğu listede olmayan uyarı üçgenleri (daralan yol → "kavşak" ya da "yaya geçidi", hemzemin geçit → "kavşak");
  - çıkmaz yol → "kavşak";
  - akaryakıt → "park yeri";
  - bir yerde Gemma'nın yazı okuması "Hamitler"i "Hamilton" okudu.
- **Süre:** medyan 1,5 s.

İlk istemle (sözlüksüz) 31. tohumda 158 karenin yalnız 59'u doğruydu ve dükkân tabelalarına "yön tabelası" deniyordu. Tabelaların görünüşünü anlatan sözlük ve "önce tarif et" alanı farkı yarattı.

**Giysi rengi denetimi (ölçüm değil):** Wikimedia Commons'tan 16 giysi fotoğrafı (CC0 / CC BY / CC BY-SA / kamu malı) ve kişili dört fotoğrafın yüzsüz kırpması; renkler fotoğraflara bakılarak elle yazıldı, istem bu fotoğraflara bakılarak iki kez düzeltildi.
- Tek başına giysi: 7'nin 6'sı doğru renk ve desen (ayakkabı, kareli elbise, çiçekli kumaş, beyaz spor ayakkabı, puantiyeli elbise, bej palto). Lacivert ceket "siyah" dendi.
- Kişili 12 karenin hiçbirinde renk söylenmedi ("bir kişi"); yol ve kuş fotoğrafında da renk söylenmedi.
- İki düzeltme: İngilizce "khaki" açık kahve demek, Türkçe "haki" zeytin yeşili; model bej trençkota "khaki" deyince "haki palto" çıkıyordu, renk listesinde artık "olive" → "haki" var. Mankendeki elbiseye "bir kişi" diyordu; istem "mankendeki, askıdaki giysi giysidir" diyor.
- Bakış süresi 0,6–0,9 s, ek çağrı yok.
- Yeni alanlar tabelayı bozmadı: ilk kez görülen 33. tohumda 158 tabela karesinin 141'i doğru, 14'ü emin gibi yanlış (32. tohum: 139 ve 14), tabela olmayan 20/20, yön okları 29/35. Medyan 1,9 s; ölçüm sırasında sayfadan 5 canlı okuma da yapıldı, GPU paylaşıldı.
- Kameranın kendi renk ayarı (beyaz dengesi, sarı oda ışığı) hiç denenmedi; lacivert/siyah, bej/beyaz gibi yakın renkler karışabilir.

**Sınır:** kareler yapay: düz renkli çizim, temiz arka plan. Gerçek sokakta kir, yansıma, eğik açı ve uzaklık var; doğruluk büyük olasılıkla daha düşük. Cisim tanıma hiç ölçülmedi. Gerçek tabela fotoğraflarıyla ve kameradan ölçülmeden bu sayılar yarışma belgelerine yazılmamalı.

## İnternet araması (`--web`, varsayılan kapalı, 10 Aralık 2026)

Kullanıcı isteği: "search stuff but not with identifying info or with images, just text, and it isn't required to use the search feature". Kod: [`services/ocr/web_lookup.py`](../../../services/ocr/web_lookup.py) (18 Aralık 2026’dan beri bileklik sunucusuyla ortak), testleri [web_lookup_test.py](../../../tests/poc/web_lookup_test.py) ve köprü testleri.

```sh
.tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --vlm gemma4:e4b-it-q4_K_M --web
```

- **İsteğe bağlı:** `--web` açıkken Gemma'nın bakış cevabına boş bırakılabilen bir `search_query` alanı eklenir. Model bir şeyi yarım görüyor ya da anlatmak için bağlam gerekiyorsa (yarısı görünen ürün ya da kitap adı, bir yapı, tanımadığı bir alet) kısa bir sorgu yazar. Boş bırakırsa hiçbir şey gönderilmez. `--web` yoksa alan istenmez bile; istem ve şema tabela/giysi ölçümündekiyle aynıdır.
- **Dışarı giden yalnız sorgu metnidir** (en çok 8 sözcük, 80 harf), Wikipedia'nın açık API'sine: önce Türkçe, sonuç yoksa İngilizce. Görüntü, karenin yazısı, yüz adları gitmez. Hesap ya da anahtar yok. İstemci adı genel (`RehberBridge/0.1`), kullanıcıya dair bilgi yok.
- **Gönderilmeyen sorgular** (sayfada "GÖNDERİLMEDİ (neden)" görünür):
  - 3 ya da daha uzun rakam dizisi ya da toplam 5 rakam (telefon, abone, kimlik, IBAN; "1984" gibi kitap adları da bu yüzden aranmaz);
  - e-posta, bağlantı;
  - hitap, adres ve kimlik sözcükleri ("Sayın", "Bey", "Dr", "Mahallesi", "Sokak", "kimlik", "hasta"…);
  - ilaç sözcükleri ("ilaç", "tablet", "mg", "doz"…);
  - kayıtlı yüzlerin adları (`--faces` kapalı olsa da kayıt dosyasından okunur).
- **Hiç arama yapılmayan kareler:** mektup, fatura, form, reçete gibi kişisel belge ("Sayın", "Adı Soyadı", IBAN, "Doğum tarihi"…), ilaç kutusu (doz, "tablet"), öndeki cisim bir kişi. Yol tabelalarında da arama yok: sabit cümleleri ve "kulağınla da kontrol et" sonda kalır.
- **Cevap:** Gemma görüntüsüz ikinci bir çağrıda yalnız arama sonuçlarından tek bir Türkçe cümle kurar; sonuçlar gördüğüyle ilgili değilse cümle yazmaz. Cümle okunan cevabın ardından "Vikipedi'ye göre: …" diye söylenir. Doz, fiyat, tarih, telefon ya da ilaç geçen cümle söylenmez (doğrulanmamış sayı sese çıkmaz); sayfada "cümle söylenmedi" diye görünür.
- **Hata:** ağ yoksa, Wikipedia ya da model geç kalırsa okunan cevap olduğu gibi söylenir; sayfada "Arama: … OLMADI" görünür. Arama süresi 4 s ile sınırlı.
- **Sayfa:** her okumada gönderilen sorgu, Wikipedia'da bulunan başlıklar, söylenen ya da söylenmeyen cümle ve süre görünür. Sorgular yalnız `--save` açıkken, okumanın kaydında (kare ve yazıyla birlikte) diske yazılır.
- **Ölçülmedi:** modelin ne sıklıkla arama istediği, sorgularının ne kadar yerinde olduğu ve eklenen süre gerçek karelerle denenmedi. İnsanlı deneylerde kapalıdır ([VERI_YONETIMI_VE_KVKK.md bölüm 4](../../../docs/tubitak-2204a/etik/VERI_YONETIMI_VE_KVKK.md)).

## Yüz tanıma (`--faces`, varsayılan kapalı)

Kayıtlı kişileri adıyla söyler: "Önünüzde Ayşe var.", "İki kişi var: solda Ayşe, sağda tanımadığım biri." Kod: [`scripts/hardware/face_registry.py`](../../../scripts/hardware/face_registry.py), testleri [face_registry_test.py](../../../tests/poc/face_registry_test.py). Kurallar ve KVKK: [VERI_YONETIMI_VE_KVKK.md bölüm 8](../../../docs/tubitak-2204a/etik/VERI_YONETIMI_VE_KVKK.md).

```sh
.tools/placement-python/bin/pip install opencv-python-headless   # bir kez
.tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --auto --vlm gemma4:e4b-it-q4_K_M --faces
```

- **Modeller** (`.tools/face-models`, SHA-256 ile sabit; yoksa köprü indirme komutunu söyler): YuNet yüz bulucu (MIT) ve SFace yüz eşleyici (Apache-2.0), OpenCV model deposundan. İşlemcide çalışır, VGA karede yüz arama ≈ 8 ms.
- **Kayıt:** sayfada ad + "açık rıza verdi" kutusu → kişi tek başına kameraya bakar → 5 ayrı önizleme karesinde tek ve yeterince büyük (≥ 40 piksel) yüz aranır; örnekler aynı kişiye benzemiyorsa ya da yüz başka adla kayıtlıysa kayıt reddedilir. Rıza ve ad denetlenmeden kareye bakılmaz.
- **Tanıma:** "Kim var?" (sayfa, `POST /who`, terminalde `k` + Enter) tam boy kare çeker; cevap okuma gibi kablodan karta gider. Benzerlik ≥ 0,363 (OpenCV `samples/dnn/face_detect.py`) kayıtlı kişi sayılır; 0,45'in altı ya da başka kayıtlıya 0,05'ten yakınsa "… olabilir, emin değilim". Küçük (uzak) yüz "uzakta biri" diye sayılır, tanınmaz. Konum: solda / önünüzde / sağda.
- **Saklanan:** `~/.local/share/rehber-yuz/kayitli.json` (klasör 0700, dosya 0600): ad, 128 sayılık şablon, örnek sayısı, rıza notu ve zamanı. Fotoğraf yok; "Kim var?" kareleri `--save` açıkken bile yazılmaz. Sayfadan tek tek ya da hepsi birden silinir.
- **Sayfanın korunması:** köprü yalnız 127.0.0.1'i dinler ve tarayıcıda açık başka sitelere karşı korunur: Host yalnız `127.0.0.1:<port>`/`localhost:<port>` (DNS rebinding), başka sitenin `Origin`'i reddedilir, her POST (okuma, "Kim var?", yüz kaydı/silme) sayfaya gömülü oturum belirtecini (`X-Bridge-Token`) ister. Böylece başka bir site rızasız yüz kaydedemez, kayıtları silemez, kamerayı tetikleyemez.
- **Ölçülmedi:** eşikler bu kamerada ve gerçek kişilerle ayarlanmadı; yanlış ad söyleme oranı bilinmiyor. İnsanlı deneylerde (Deney D, E) açılmaz.

## Doğal Türkçe ses (11 Aralık 2026)

Cevabın sesi üç katmandan geçer. Hepsi yerelde çalışır, internete bir şey gitmez.

1. **Türkçe söyleniş** ([services/ocr/tr_speech.py](../../../services/ocr/tr_speech.py)): sayı, tarih, saat, doz, para, yüzde, telefon, kısaltma ve büyük harfli etiket sesten önce konuşma biçimine çevrilir. Örnekler: "SKT 12.2027" → "son kullanma tarihi Aralık iki bin yirmi yedi", "500 mg, 2x1" → "beş yüz miligram, iki kere bir". Sayfada yazılı biçim kalır.
2. **Ses:** `--voice auto` (varsayılan).
   - **Bekleme sözleri:** `.tools/tts-chatterbox/cues/` doluysa ("Okuyorum.", "Hâlâ çalışıyorum…", ışık sözleri; `chatterbox_voice.py --cues` ile bir kez üretilir) her zaman doğal sesle çalınır. Çalarken GPU gerekmez.
   - **Canlı cevap:** Chatterbox ses sunucusu açıksa doğal ses. Okuyucu Gemma (`--vlm`) ise `auto` Piper'ı seçer, çünkü 8 GB GPU'da ikisi birlikte sığmıyor (aşağıda). `--voice natural` doğal sesi zorlar.
   - **Yedek:** sunucu 12 sn'de cevap vermezse ayarlı Piper (dfki, `--noise_scale 0.45 --noise_w 0.6`) devreye girer.
3. **Son işleme** ([services/ocr/voice_master.py](../../../services/ocr/voice_master.py)): 80 Hz alt kesim, 2–4 kHz'te +2,5 dB netlik, sessizlik kırpma, tıklamasız uçlar, eşit ses yüksekliği (−19 dBFS) ve yumuşak tepe sınırı.

```sh
# bekleme sözlerini doğal sesle bir kez üret (≈1 dk, GPU)
.tools/tts-chatterbox/bin/python scripts/hardware/chatterbox_voice.py --cues
# doğal ses sunucusu (ayrı ortam: PyTorch + CUDA, ≈5,5 GB; model ≈3 GB)
.tools/tts-chatterbox/bin/python scripts/hardware/chatterbox_voice.py --serve 8096
# köprü sunucuyu kendisi bulur (--voice natural: sunucuyu zorunlu kıl, --voice piper: hiç kullanma)
.tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --auto --vlm gemma4:e4b-it-q4_K_M
```

**Ölçüm** ([scripts/tests/eval_tts_turkish.py](../../../scripts/tests/eval_tts_turkish.py)): 40 cümle (ilaç, para, saat, tarih, telefon, adres, uyarı). Her biri seslendirilip Whisper small ile geri yazıya çevrildi; kritik öbek = doz/tarih/tutar/saat parçalarının hepsi duyuldu mu.

| Ses | Kelime hatası | Kritik öbek doğru | Hız (RTF) |
|---|---|---|---|
| Eski köprü: Piper dfki, metin olduğu gibi | %24,8 | 18/33 (%54,5) | 0,02 |
| MMS-TTS Türkçe | %19,1 | 20/33 | 0,13 |
| Chatterbox, varsayılan (İngilizce) konuşmacı | %16,4 | 21/33 | ≈0,9 |
| Piper + Türkçe söyleniş | ort. %12,1 (3 koşu) | ort. 23/33 | 0,02 |
| Piper + Türkçe söyleniş + gürültü ayarı (**yeni varsayılan**) | ort. %9,3 (3 koşu) | ort. 24,7/33 | 0,02 |
| Chatterbox + Türkçe örnek (**doğal ses**) | %6,5–9,2 (4 ayar) | 25–30/33; seçilen ayar 30/33 (%90,9) | 0,54 |
| Aynısı, metinden belirtece model bf16 (**sunucu varsayılanı**) | %7,25 | 30/33 | ≈0,6 |

**Bileklik ses paketi** (109 sabit söz, `scripts/firmware/poc_prompt_clips.py --wav-voice scripts/hardware/chatterbox_voice.py:factory --reseed 88:3`, çıktı `release/poc-prompts-chatterbox/`):

| | Whisper geri dinleme | Birebir | Ortalama benzerlik | Paket |
|---|---|---|---|---|
| Eski (Piper dfki) | 107/109 | 72 | 0,981 | 808 KiB |
| Chatterbox | 109/109 | 82 | 0,989 | 941 KiB |

Yeni paket RehberPoc'un LittleFS bölümüne sığar (≈976 / 1280 KiB). Karta yazılmadı. Köprünün 14 bekleme sözü de doğal sesle Whisper'da 14/14 (≥ 0,85) anlaşıldı.

**Sınırlar:**
- **İnsan dinlemesi yok:** Whisper, insan dinleyicinin yerine geçmez. Kalan hataların bir kısmı Whisper'ın yazım biçiminden geliyor ("0532-123-4567", "millilitre"). Doğallık (prozodi, tını) ölçülmedi; karşılaştırma için dinleme sayfası `.tools/datasets/tts-eval/compare/` altında.
- **GPU belleği (RTX 3070 dizüstü, 8 GB, masaüstü uygulamaları ≈1,4 GB):**
  - **Ölçülen yükler:** Chatterbox fp32 ≈3,5 GB, bf16 metin modeliyle ≈2,4 GB; Gemma 4 E4B ≈4,8 GB.
  - **Gemma'ya etkisi:** ses sunucusu açıkken Gemma'nın üretim hızı 172 → 21–24 token/sn (fp32) ya da 30–33 token/sn (bf16). Sıcak cevap 0,4 → 2,1–2,7 sn.
  - **Seçenekler:** iki modeli birlikte isteyen, Gemma'nın yavaşlamasını kabul edip `--voice natural` kullanır.
  - **Vocoder:** bf16'da bozuk ses üretti; fp16 autocast çöktü. Bu yüzden vocoder fp32 kalıyor.
  - **CPU:** cümle başına ≈19 sn (RTF ≈4).
- **Türkçe örnek:** Chatterbox'ın varsayılan konuşmacısı İngilizce aksanlı okur ("Mart" → "March"). Bu yüzden kısa bir Türkçe örnek (`--make-ref`: Piper dfki'nin 10 sn'lik bir cümlesi) kullanılır. Başka bir kişinin sesi yalnız rızasıyla kullanılmalıdır.
- **Filigran ve lisans:** Chatterbox (MIT) her sese duyulmayan bir filigran (Resemble PerthNet) gömer. MMS-TTS lisansı ticari olmayan kullanımdır (CC BY-NC 4.0); yalnız ölçüm için kullanıldı.

## Sesli istek: konuşma tanıma ve isteğe göre fotoğraf (11 Aralık 2026)

Kullanıcı sorusunu söyler; dizüstü sözü yazıya çevirir, isteğe uygun fotoğrafı çeker ve cevabı sesli verir. Hepsi yerelde çalışır; ses kaydedilmez, internete gitmez.

- **Konuş (S):** sayfadaki yeşil düğme ya da S tuşu. Basınca bip sesi gelir, mikrofon açılır. Konuşma başlayınca kayıt başlar, 0,8 sn susunca biter, söz gönderilir ve mikrofon kapanır. 7 sn içinde ses gelmezse dinleme kapanır.
- **Eller serbest:** sayfadaki kutu. Mikrofon açık kalır; köprü yalnız "Rehber" diye seslenilen sözü işler ("Rehber, bunu oku"). Televizyon ya da başkası konuşurken söylenen "Rehber, saat kaç?" da duyulur: söz oradan kesilir, öncesi atılır. "Rehber" deyip durmak olur: kısa bir ilk sözden sonra sayfa isteği 1,8 sn bekler, ikisini tek söz olarak gönderir (Whisper tek başına "Rehber"i sık kaçırıyor). Cevaptan sonraki 8 sn içinde "Rehber" demeden devam edilebilir ("Tekrar et", "Peki dozu ne?"). Sayfa kendisi konuşurken ya da bip çalarken mikrofon sağırdır, cevabı yeni istek sanmaz. Odadaki herkesi duyduğu için insanlı deneylerde kapalıdır ([KVKK bölüm 10](../../../docs/tubitak-2204a/etik/VERI_YONETIMI_VE_KVKK.md)).
- **Konuşma algılama** tarayıcıda yapılır: 20 ms'lik çerçevelerin ses düzeyi, kimse konuşmazken odayı izleyen gürültü tabanıyla karşılaştırılır. Mikrofon açılınca ilk 0,4 sn yalnız odanın düzeyi ölçülür. Sözün başı kesilmesin diye öncesindeki 0,4 sn de gönderilir. Köprüye yalnız o söz WAV olarak gider.
- **Gürültülü mikrofon:** sessiz oda −30 dBFS'ten yüksekse sayfa dinlemeyi bırakır. "Mikrofon çok gürültülü" diye söyler ve giriş düzeyinin düşürülmesini ister; köprüye ses gitmez.
  - **Bu dizüstünde bulunan durum (11 Ara 2026):** ses sunucusunda mikrofon %100'deydi. Kartın referansı (Base Volume) %10, yani +60 dB kazanç: ALSA Capture +30 dB ve Internal Mic Boost +30 dB. Sessiz oda −10 ile −5 dBFS arasında ve kırpılıyordu.
  - **Sonuç:** Firefox'ta Konuş hiçbir şey yakalayamadı; sayfa da sebebini söylemiyordu.
  - **Ayar:** sistem ses ayarlarında giriş düzeyi düşürülür (ör. `pactl set-source-volume <kaynak> 25%`). Bu dizüstünde kullanıcı onayıyla %25'e indirildi. ALSA Capture +23 dB'ye, Mic Boost 0'a düştü. Sessiz oda ortanca −41 dBFS ölçüldü (Firefox'ta −44), kırpılma yok; Konuş normal dinliyor.
- **Eller serbest kipte yok sayılan söz** sayfada içeriksiz bir notla görünür ("Son söz yok sayıldı: "Rehber" duyulmadı"). Köprü günlüğüne de sözün kendisi olmadan yazılır.
- **Konuşma tanıma** ([scripts/hardware/stt_turkish.py](../../../scripts/hardware/stt_turkish.py)): Whisper small (faster-whisper, `.tools/whisper-models`, 464 MB). Türkçe ve alan sözcükleriyle başlatılır ("Rehber, bunu oku. Son kullanma tarihi ne? …"). Köprü `--stt auto` (varsayılan) ile sunucuyu kendisi başlatır. GPU'da 1 GB boş bellek varsa GPU kullanılır (söz başına ≈0,1–0,3 sn, ≈0,6 GB), yoksa işlemci (≈1 sn). Sessizlik, gürültü ve Whisper'ın altyazı uydurmaları ("Altyazı M.K.") reddedilir.
- **İstekten işe** (`bridge_tools.voice_route`): "Bunu oku" / "Ne yazıyor?" → okuma; "Bu ne renk?" → renk; "Karekodu oku" → karekod; "Bu kaç liralık?" → banknot; "Kim var?" → yüz tanıma (`--faces`); "Dur" → durdur. Geri kalanı soru olarak gider; "Saat kaç?" gibi kamera gerektirmeyen sorular anında cevaplanır.
- **İsteğe göre fotoğraf** (`bridge_tools.shot_plan`; sayfada "Neden böyle söyledi? → Fotoğraf"):

| İstek | Fotoğraf | Flaş (Oto) | Sabit an beklemesi |
|---|---|---|---|
| Yazı, ilaç, fiyat, "Bu ne?" | yakın çekim, tam çözünürlük | loşsa (ışık < 58) | `--steady-wait` (0,5 sn) |
| "Önümde ne var?", yol, tabela, kalabalık | uzak sahne | yalnız karanlıkta (< 30); LED ≈1 m'ye yeter, gözü kamaştırır | 0,3 sn |
| "Kim var?" | kişi | hiç | `--steady-wait` |
| Banknot | yakın çekim | loşsa | `--steady-wait` |
| Karekod, renk | önce canlı kare; olmazsa çekim | parlamasın diye kısık (70–100) | renk 0,3 sn |
| Işık, saat, tarih, tekrar | fotoğraf yok | — | — |

**Barkod ve ödeme karekodu (11 Aralık 2026):** "Karekodu oku" / `Q` artık QR bulamazsa aynı karede EAN-13, EAN-8 ve UPC-A barkodunu da OpenCV ile arar ("Ürün barkodu: 8690 1234 5678 9."). QR içindeki GS1 öğe dizisinden SKT okunur; TR Karekod ödeme kodunun CRC'si tutmazsa "değiştirilmiş olabilir" denir. İTS ilaç karekodu (DataMatrix) OpenCV'de olmadığından köprüde okunmaz; onu sunucu (`zxing-cpp` kuruluysa) ve telefon (ML Kit) okur. Çalışan köprü bunu ancak yeniden başlatılınca kullanır. Ayrıntı: [services/ocr/README.md](../../../services/ocr/README.md#i̇ts-karekodu-barkod-ve-tr-karekod-11-aralık-2026).

Kullanıcının "Flaş: Kapalı" ayarı her zaman kazanır. "Açık" kişi dışında her çekimde yakar.

```sh
# köprü konuşma tanımayı kendisi başlatır (günlük /tmp/rehber-stt-8097.log); kapatmak için --stt off
.tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --vlm gemma4:e4b-it-q4_K_M
# ayrı çalıştırmak ya da bir dosyayı denemek için
.tools/agent-e2e/bin/python scripts/hardware/stt_turkish.py --serve 8097
.tools/agent-e2e/bin/python scripts/hardware/stt_turkish.py --file soru.wav
# sayfasız istemci: anla + çek + cevapla (ses: GET /speech?id=<id>)
curl -s -H "X-Bridge-Token: <sayfadaki belirteç>" -H 'Content-Type: audio/wav' --data-binary @soru.wav \
  http://127.0.0.1:8090/listen
```

**Ölçüm** ([scripts/tests/eval_stt_turkish.py](../../../scripts/tests/eval_stt_turkish.py)): 40 sözlü istek. 20'si bas-konuş; 20'si eller serbest, bunların 9'u "Rehber" ile başlıyor, 11'i başkasının konuşması ("Akşam yemeğine ne yapalım?", "Berber nerede?", "Seher geldi mi?"). Dört sentetik sesle (Piper dfki normal ve %20 hızlı, MMS, Chatterbox) ve dört oda koşulunda ölçüldü: temiz, pembe gürültü 10 ve 5 dB, yankılı oda (RT60 0,4 sn + 15 dB gürültü). Her ses tarayıcı gibi 48 kHz WAV olarak köprünün yolundan geçti. "İş" = doğru işe gitti; "soru" = sorunun niyeti, fotoğraf planı ve anında cevabı yazılı soruyla aynı.

Doğru işe giden istek oranı (4 ses × her koşulda; GPU, int8_float16):

| | Temiz | Gürültü 10 dB | Gürültü 5 dB | Yankılı oda | Toplam |
|---|---|---|---|---|---|
| Bas-konuş (Konuş / S) | 78/80 | 78/80 | 74/80 | 74/80 | **304/320 (%95,0)** |
| Eller serbest, "Rehber" ile | 29/36 | 27/36 | 22/36 | 21/36 | **99/144 (%68,8)** |
| Başkasının konuşması yok sayıldı | 44/44 | 44/44 | 44/44 | 44/44 | **176/176** |
| Soru: niyet + fotoğraf + anında cevap aynı | 56/59 | 53/57 | 48/55 | 47/55 | 204/226 |
| Kelime hatası (WER) | %13,2 | %19,6 | %29,4 | %28,0 | %22,5 |

- **En iyi ses:** Chatterbox; bas-konuşta 80 istekten 79'u doğru işe gitti. "Rehber" ile başlayanlar 36'da 30.
- **Tanıma süresi:** söz başına ortanca 133 ms, %95'i 0,3 sn altında; en kötüsü 1,6 sn (zor seste Whisper yüksek sıcaklıkla yeniden dener). Bu süreler Gemma GPU'da yokken ölçüldü; Gemma ile birlikte süreler aşağıdaki canlı denemede.
- **Ayar seçimi:**
  - **Başlangıç cümlesi:** "Rehber"i iki kez ve "Tekrar et"i içeren cümle, ilk sürümle karşılaştırıldı. Doğru iş 579 ile eşit kaldı; soru 193/219'dan 204/226'ya çıktı; kaçan uyanma 48'den 42'ye indi; yanlış uyanma 0'da kaldı.
  - **`hotwords="Rehber"`:** gürültüde başkasının 2 cümlesini "Rehber" sandı; kullanılmadı.
  - **Uyandırma kalıbı:** Whisper'ın iki harf kaydırdığı "Rehber" biçimleri (`ferdar`, `fehbar`, `vehtar`, `rehbaj`) için dar bir kalıp eklendi. Kaçan uyanma azaldı; "Berber", "Seher", "Serdar", "Rehine" yine uyandırmıyor.

**Canlı deneme (11 Aralık 2026, bu kart, Gemma 4 E4B + Whisper birlikte GPU'da):**

| İstek (Chatterbox sesi, `/listen`) | Fotoğraf | Toplam süre |
|---|---|---|
| "Saat kaç?" | yok, anında cevap | 0,26 sn |
| "Bu ne renk?" | canlı kare | 0,08 sn |
| "Önümde ne var?" | uzak sahne, flaşsız | 2,5–2,8 sn |
| "Bunu oku." | yakın çekim; loş odada (ışık 42) flaş 100 | 3,0–3,3 sn |
| "Rehber, önümde ne var?" (eller serbest) | uzak sahne; ışık 65'te flaşsız | ≈3 sn |
| "Akşam yemeğine ne yapalım?", "Berber nerede?" (eller serbest) | yok sayıldı, fotoğraf yok, günlüğe yazılmadı | 0,1 sn |

- **Süre:** Whisper'ın payı 70–280 ms; cevabın sesi ayrıca 0,6–0,8 sn'de hazır.
- **Sayfada deneme:** aynı istekler gerçek mikrofon yerine Piper sesiyle sayfanın ses yolundan geçirildi. Algılama, WAV, `/hear`, okuma ve sesli cevap çalıştı; mikrofon sözden sonra kapandı.
- **GPU paylaşımı:** Whisper GPU'da dururken Gemma'nın hızı değişmedi (Whisper'lı 133–135, Whisper'sız 133–136 token/sn). GPU belleği toplam ≈6,6 / 8 GB.
- **Bulunan ve düzeltilen hata:** köprü açılışta `CAP` komutunu kart daha açılırken gönderiyordu. Kartın satır arabelleğinde kalan baytlar ilk READ'e yapışıyor (`#? unknown command`), ilk okuma 8 sn zaman aşımı bekleyip yeniden deneniyordu; köprü açıldıktan sonraki ilk soru bu yüzden 10–12 sn sürüyordu. Artık ilk canlı kareden sonra boş bir satırla arabellek bitiriliyor (`Bridge.flush_board`); ilk soru 2,75 sn.
- **Kendiliğinden yeniden başlama:** konuşma tanıma sunucusu ölürse köprü onu bir sonraki istekte yeniden başlatıyor (canlıda denendi).

**Sınırlar:**
- **İnsan sesi yok:** ölçüm yalnız sentetik sesle. Gerçek ses, aksan, uzaklık ve dizüstü mikrofonu ölçülmedi; tarayıcının yankı ve gürültü bastırması da ölçümün dışında. İnsan sesiyle ölçüm için [KVKK bölüm 9](../../../docs/tubitak-2204a/etik/VERI_YONETIMI_VE_KVKK.md)'daki rıza kuralları geçerli.
- **"Rehber" artık sesten de tanınıyor (24 Ara 2026, `WakeEar`, `stt_turkish.py`):** Whisper kısa "Rehber"i sık başka söz yazıyor ("Tekrar, bunu oku"). Küçük bir ağ ([wake_word.py](../../../scripts/hardware/wake_word.py) `WakeNet`, 178 KB, yalnız numpy, söz başına ≈6 ms) aynı sese bakar:
  - Ağ adı duyduysa ve gerisi bilinen bir istekse yazı düzeltilir.
  - Ağ çok eminse (≥ 0,95) adın sonrası Whisper'a yeniden yazdırılır; anlaşılan istek gider, anlaşılmazsa sayfa bip verip dinler.
  - Başkası konuşurken söylenen "Rehber, saat kaç?" de duyulur (eskiden hep yok sayılıyordu).
  - Whisper'ın yazdığı "Rehber"i ağ hiçbir zaman silmez: ağ insan sesi duymadı.
  - **Kör ölçüm** (`wake_exam.py --split blind`, tek koşu; 10 yapay konuşmacı, cümleler ve konuşmacılar eğitimde yok, 6 koşul):

    | | "Rehber" ile uyandı | Doğru iş | Başka sözde yanlış uyanma |
    |---|---|---|---|
    | Yalnız Whisper | 427/720 (%59) | 396/720 | 14/720 |
    | Whisper + önceki algılayıcı | 508/720 (%71) | 461/720 | 16/720 |
    | **Whisper + yeni ağ** | **698/720 (%97)** | **599/720** | 36/720 |

  - Koşullara göre yeni ağ: temiz 119, uğultu 116, yankılı oda 119, televizyon 119, çevre sesi 116, başka konuşmanın hemen ardından 109 (her biri 120 sözde); eskiden bu sonuncusu 1'di.
  - Yanlış uyanmaların çoğu adın kendisine benzeyen sözlerden: 36'nın 14'ü "Defter kitap aldım.". Yanlış uyanınca ya bip gelip 8 sn dinlenir ya da o söz soru sanılıp cevaplanır.
- **İnsan sesiyle ölçüm hazır, yapılmadı:** `python3 scripts/tests/record_voice_commands.py --speaker G-01 --set rehber` 20 söz kaydeder (≈3 dakika, rıza kuralları KVKK bölüm 9); `.tools/agent-e2e/bin/python scripts/tests/wake_exam.py --human` yalnız toplam sayıları yazar.
- **"Rehber" yine de kaçabilir:** tek başına "Rehber" ya da "Rehber, dur" gibi kısa sözler, algılayıcısız, sentetik seste ≈%30 kaçıyordu. Eller serbest kip bu yüzden ikincil; asıl yol Konuş (S). Durdurmanın güvenilir yolu Escape / Durdur düğmesi.
  - **16 Ara 2026, kullanıcının canlı denemesi:** eller serbest kipte 8 sözün 8'i "Rehber duyulmadı" diye yok sayıldı. Bulunan neden: "Rehber" deyip 0,8 sn'den uzun durulunca sayfa sözü bitiriyor, "Rehber" tek başına gidiyordu; ardından gelen istek de "Rehber"siz olduğu için yok sayılıyordu. `eval_stt_turkish.py wake-pause`: tek başına "Rehber." 8/16 uyandı; "Rehber." + 0,5 / 1 / 1,5 sn + istek tek söz olarak 63 / 68 / 65 (/96). Sayfa artık kısa bir ilk sözden sonra 1,8 sn bekliyor (`VAD.wakeWordMs`, `wakeHangMs`). Bedeli: yalnız "Rehber" deyip beklenince bip ≈1 sn geç geliyor; kısa sözler ("Rehber, dur") ≈1 sn geç gidiyor.
  - **Denenip bırakılan:** Whisper'a sesten "ilk söz Rehber mi" diye sormak (zorla hizalama, ctranslate2 `align` → `text_token_probs`). Yazı kuralına bir şey katmadı (144'te 102 → 103); eşik düşürülünce gündelik konuşmada saatte ≈6–7 yanlış uyanma. Kodlanmadı.
  - **Hâlâ açık:** kullanıcının kendi sesinde ne yazıldığı bilinmiyor (yok sayılan söz bilerek hiçbir yere yazılmıyor).
- **Başlangıç cümlesi uydurabiliyor:** Whisper gürültüde başlangıç cümlesindeki bir sözü uydurabiliyor ("Tekrar et" → "Karekodu."). Bu, yanlış işe gitmenin en sık nedeni.
- **Daha büyük model indirilmedi:** Whisper large-v3-turbo (≈1,6 GB) Türkçede daha iyi olurdu, ama diskte ≈4 GB boş yer var ve indirme izni alınmadı.

## Canlı bakış, panel rehberi, bilgisayar ve ayarlar (16 Aralık 2026)

Kullanıcı isteği: "Add ChatGPT SkyDive as features in the wristband", "Add them all." Skydive'ın (OpenAI'nin ChatGPT Mac uygulamasındaki bilgisayar kullanma kipi) dört özelliğinin yerel karşılığı. Hepsi yerel Gemma ile çalışır (`--vlm`); OpenAI kullanılmaz, kamera, ekran ve ses dizüstünden çıkmaz. Kod: [`live_look.py`](../../../services/ocr/live_look.py), [`panel_guide.py`](../../../services/ocr/panel_guide.py), [`desk_control.py`](../../../services/ocr/desk_control.py) + [`desk_atspi.py`](../../../services/ocr/desk_atspi.py), [`bridge_settings.py`](../../../services/ocr/bridge_settings.py). Testleri `tests/poc/` altında: [bridge_skydive_test.py](../../../tests/poc/bridge_skydive_test.py) ve dört modül testi (77 test). KVKK: [bölüm 11](../../../docs/tubitak-2204a/etik/VERI_YONETIMI_VE_KVKK.md).

```sh
# canlı bakış, panel rehberi, ayarlar
.tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --vlm gemma4:e4b-it-q4_K_M
# + bilgisayarı sesle kullanma (varsayılan kapalı; insanlı deneylerde kapalı)
.tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --vlm gemma4:e4b-it-q4_K_M --desk
```

| Sayfa (tuş) | Sesle | Ne yapar |
|---|---|---|
| Canlı bak (L) | "Canlı bak", "Dur" | Önizleme karelerine bakar, yalnız değişeni tek kısa cümleyle söyler |
| Panel rehberi (G), soru kutusunda düğmenin adı | "Asansörde 3'e basmama yardım et", "Başlat düğmesini bul" | Parmağı aranan düğmeye götürür |
| Ekranda ne var? (B), yalnız `--desk` | "Ekranda ne var?", "Firefox'u aç", "Kaydet'e tıkla", "Şunu yaz: …", "Odak nerede?", "Yazdığımı oku" | Ekranı anlatır; sorup onaylanırsa tek eylem yapar |
| Cevap hızı: Dikkatli / Hızlı | "Hızlı cevap ver", "Dikkatli bak" | Gemma'ya giden kare boyu ve bekleme süreleri |
| Talimatlar | "Bundan sonra önce son kullanma tarihini söyle" | Kalıcı talimat ekler (önce sorulur) |
| Geçmişi sil | "Her şeyi unut" | Son cevaplar, son okunan kare, ses önbelleği ve canlı bakışın cümleleri silinir; ayarlar ve talimatlar kalır |
| Evet (E) / Hayır (H) | "evet" / "hayır" (eller serbest kipte "Rehber, evet": onay sorusundan sonra "Rehber"siz dinleme açılmaz) | Bütün onay soruları için tek yol; süresi geçen "evet" hiçbir şey yapmaz |

- **Canlı bakış:** VGA önizleme (fotoğraf yok, flaş yok), en sık 3 sn'de bir (Dikkatli) ya da 1,5 sn'de bir (Hızlı). Basamak, merdiven, açık kapı, direk "acil": önce ton. Sağ/sol yalnız Gemma'nın kutu koordinatından, sözünden değil (10 Aralık: tabela oklarında Gemma'nın sağ/sol sözü 18'in 10'unda yanlıştı). Kişi için yalnız "Önünde bir kişi var." Sayı söylemez (yazıyla yazılmış doz, fiyat, tarih de): "Önünde sayılı bir yazı var; okumak için Oku de." Işık rengine ve "karşıya geçebilir miyim" sorusuna her zaman "Geçmeden önce trafiği kulağınla da kontrol et." eklenir. Çalışırken sorulan soru ("Kapıyı arıyorum") ona yön verir ve canlı kareden cevaplanır; son kullanma tarihi, doz, fiyat, alerjen ve telefon soruları ise Tesseract'ın doğruladığı okuma yolundan gider. Okuma GPU'yu alır: süren canlı çağrı kesilir, okumadan sonra canlı bakış sürer. "Dur", Escape ve kartın uzun basışı durdurur. Hiçbir kare yazılmaz.
- **Panel rehberi:** kullanıcı parmağını panele koyar; Gemma aranan düğmenin ve parmağın kutusunu verir, yönü kod hesaplar ("Biraz yukarı ve sola kaydır.", "Parmağın 3 üzerinde. Şimdi bas."). En sık 1 sn'de bir bakar. Yön ve "bas" ancak iki ardışık karede aynı çıkınca söylenir; "bas"tan sonra biter. Parmak etiketi kapatıyorsa yalnız "galiba … emin değilim".
  - **Ölçüm** ([scripts/tests/eval_panel_guide.py](../../../scripts/tests/eval_panel_guide.py), çizilmiş paneller 640×480, 48 kare; tohum 4, son kurallarla ilk bakış): düğme 33/42, panelde olmayan düğme 6/6 uydurulmadı, parmak 30/31 (uydurma 0/17), yön 18 doğru 1 yarı 0 ters, "bas" 7/10 ve düğmede değilken "bas" 0; medyan 1,06 s. Tohum 1–3 geliştirmedir (betiğin açıklamasında).
  - **Bilinen risk:** ≈10 karede 1 Gemma aranan etiketi komşu düğmenin kutusuna koyuyor; rehber parmağı yanlış düğmeye götürebilir. İki kare kuralı bu ölçümde yok.
- **Bilgisayar (`--desk`):** ekran görüntüsü (KDE'de spectacle, wlroots'ta grim; geçici dosya hemen silinir) 1280 piksele küçültülüp yalnız yerel Gemma'ya gider; uzun numaralar (kart, IBAN, kimlik) "uzun bir numara" diye söylenir; ekrandaki yazı komut sayılmaz. Uygulama açma kurulu .desktop dosyalarıyla (gtk-launch), düğme ve yazma AT-SPI ile (etkin pencerede erişilebilir adıyla, odaktaki düzenlenebilir alana).
  - Her eylem önce sorulur ("… açılsın mı? Evet ya da hayır deyin."; gönder, sil, öde, onayla gibilerde ayrıca "Bu işlem geri alınamayabilir.") ve yalnız 20 sn içindeki "evet"le yapılır; başka her söz iptal eder. Parola alanına ve uçbirime yazmaz, parola alanını okumaz; sorudan sonra pencere ya da odaktaki alan değiştiyse basmaz ve yazmaz. Bir istek, bir eylem.
  - AT-SPI masaüstünün erişilebilirlik desteğini ister (KDE: Sistem Ayarları > Erişilebilirlik / ekran okuyucu). Bu dizüstünde kapalıydı ve değiştirilmedi; GTK uygulamaları yine çalıştı: canlı test (`REHBER_DESK_LIVE=1`) kendi GTK penceresinde KDE Wayland'da yazdı, "Kaydet"i buldu ve bastı.
- **Cevap hızı Hızlı:** Gemma'ya 1024 piksele küçültülmüş kare, 300 belirteçlik yazı dökümü, sabit an beklemesi ≤ 0,2 sn, canlı bakış 1,5 sn'de bir. Tesseract her zaman tam kareyi okur; sayılar yine doğrulanır.
- **Kalıcı talimatlar:** en çok 5, her biri en çok 160 harf; yalnız Gemma'nın istemlerine, kurallardan sonra eklenir. Güvenlik kuralını kaldırmaya çalışan talimat (kişiyi tarif et, "geçebilirsin" de, doğrulamayı atla, tahmin et, kuralları yok say, parola) reddedilir. Dosya `~/.local/share/rehber-kopru/ayarlar.json` (0600, yalnız bu dizüstünde); `--settings-file` başka dosya verir, `""` yalnız bellekte tutar.
- **Çok adımlı görev** (`--desk`, 16 Ara akşam; `services/ocr/desk_task.py`): "dişçiden randevu al, adım …, telefonum …", "… formunu doldur", "görev: …". Gemma tek adım önerir, kod denetler, her adım ayrı sorulur ("Sıradaki adım: … Yapayım mı?"); yalnız kullanıcının bu görevde söylediği bilgiler yazılır; kart, IBAN, kimlik, parola ve doğrulama kodu hiç yazılmaz. En çok 15 adım; "dur", Escape ya da 5 dk sessizlik bitirir. "MHRS sitesini aç" ve "Enter'a bas" (formun varsayılan düğmesi) da var. Firefox ve Qt uygulamaları için masaüstünün erişilebilirlik desteği açık olmalı.
- **HTTP** (hepsi sayfa belirtecini ister): `POST /live` (`{mode: look|panel|off, goal}`), `GET /live?after=N` (uzun bekleme), `POST`/`GET /settings`, `POST /forget`, `POST /confirm` (`{answer: yes|no}`). Escape / Durdur canlı bakışı da durdurur ve bekleyen soruyu düşürür.
- **Ölçülmedi:** gerçek kart ve bilek kamerasıyla canlı deneme yok (sayfa sahte kartlı köprüyle tarayıcıda denendi); gerçek panelde, gerçek parmakla ve insanlarla hiçbir şey ölçülmedi; canlı bakışın doğruluğu yalnız yapay karelerde denendi (16 Ara duman denemesi: medyan 719 ms, değişen 9 sahnenin 3'ünde sessiz kaldı).

## Kablo çıkıp takılınca (11 Aralık 2026)

Köprü kablo çıkınca artık durmuyor.
- **Süren okuma:** 8 sn zaman aşımını beklemeden "kablo" hatasıyla biter. Sayfa "Kablo bağlantısı koptu" der.
- **Yeniden bağlanma:** köprü saniyede bir kartı arar. Önce son yola, sonra CH340 dönüştürücüsüne (USB 1a86), en son ilk `/dev/ttyUSB*` / `/dev/ttyACM*` aygıtına bakar; yeniden takılan kartın adı `ttyUSB0`'dan `ttyUSB1`'e geçebiliyor.
- **Kart geri gelince:** köprü kartı sıfırlar. İlk karede satır arabelleğini bitirir, `CAP`'i yeniden sorar; gece kipi ve yürüyüş ışığı açıktıysa yeniden açar.
- **Port:** `--port` varsayılanı artık `auto`; belirli bir aygıt yine verilebilir.

Önceden seri okuma iş parçacığı `SerialException` ile ölüyordu; sayfa, köprü elle yeniden başlatılana dek görüntüsüz kalıyordu.

## Görüntü yönü (OV3660)

Sürücünün varsayılanıyla (ayna bitleri kapalı) OV3660'ın görüntüsü **sağ-sol ters** geliyordu: kâğıttaki "PYT" ve "SORU KİTAPÇIK NUMARASI" aynalı görünüyor, OCR "NUMARASI"yı "IZARAMUN", "SORU"yu "UNOZ" diye okuyordu (8 Aralık 2026, 25 okuma). Sketch açılışta yalnız OV3660 için `set_hmirror(1)` çağırır (`REHBER_USB_HMIRROR`, varsayılan 1); OV2640'ın varsayılanı zaten doğru olduğundan ona dokunulmaz. Yukarı-aşağı yön doğruydu.

Doğrulama, sabit sahnede `MIRROR 0` ile `MIRROR 1` kareleri karşılaştırılarak yapıldı (80×60 gri, ortalama mutlak fark, 0–255): VGA önizlemede eski kare yeni karenin sağ-sol çevrilmişiyle 0,3 farkla aynı (durağanlık tabanı 0,3; çevrilmeden 98,3). UXGA okuma karesinde geometri aynı, kalan 28,1 fark pozlama farkı (eski kare ayardan hemen sonra alındığı için koyu; çevrilmeden 90,0). Ayar kare boyu değişiminde korunuyor.

Başka bir kartta yön yanlışsa yeniden yüklemeden denemek için köprü çalışırken değil, ayrı bir seri terminalden `MIRROR 0|1` / `FLIP 0|1` gönderilebilir; kalıcı ayar için `-DREHBER_USB_HMIRROR=0` ile derleyin.

## Ölçümler (8 Aralık 2026, bu dizüstü + CH340)

| Hız | Sonuç |
|---|---|
| 2 000 000 baud | 30 okumanın 3'ü temiz: 19 crc hatası, 7 kayıp başlık (zaman aşımı); önizlemelerin %21'i eksik. CH340'ın burada akış denetimi yok, bayt düşüyor. |
| 1 500 000 baud | 30/30 temiz (sahte okuyucu); yerel Tesseract yükü altında 20/20, hepsi ilk denemede, 144 önizlemenin hiçbiri eksik değil |
| 921 600 baud | 30/30 temiz, okuma başına ≈ 0,3 s daha yavaş |

1,5 Mbaud'da medyan: kamera + kablo ≈ 990 ms (UXGA kare ≈ 72 kB), yerel okuma ≈ 565 ms. Başka bir USB-seri dönüştürücüde hız değişirse sketch'i `--build-property "compiler.cpp.extra_flags=-DREHBER_USB_BAUD=921600"` ile derleyip köprüyü `--baud 921600` ile çalıştırın.

## Sınırlar

- **Hızlı cevap, bekleme koçu, günlük araçlar ve az ışık (10 Aralık 2026):** Köprü artık `scripts/hardware/bridge_tools.py` ile kamera/VLM gerektirmeyen soruları (`Saat kaç?`, `Bugün günlerden ne?`, canlı `Işık açık mı?`, `Tekrar et`, `Yavaş tekrar et`, `Flaş aç/kapat`, `Yaşlı profiline geç`, `Yardım`) `< 20 ms`'de yerelde yanıtlar; görsel sorularda (`Bu ne renk?`) tek VLM çağrısı + paralel CPU Tesseract kullanır. Sayfada 4 yaş profili (`Çocuk` 0,75 ses tavanı / `Standart` / `Kıdemli` yüksek kontrast 20 px & 500–2000 Hz / `Uzman`), aşamalı sesli `WaitCoach` + `Durdur (Esc)` anında iptal (`POST /cancel`), çevrimdışı Karekod (`Q`), çift ipuçlu TL banknot (`P`), hızlı renk (`R`), gerçek zamanlı `Işığı bul (I)`, yavaş tekrar (`Y`, `GET /speech?id=N&slow=1`) ve `#CAP` ile otomatik keşfedilen kart flaşı (`F`), gece kipi ve yürüyüş görünürlük ışığı bulunur. İsteğe bağlı tek fiziksel düğme için boş **GPIO 13**→GND kullanılır; **GPIO 0 kameranın XCLK saat pinidir, asla düğme olarak kullanılmaz**. Ayrıntı: [2026-12-10 ergonomi, hız ve hazır kart raporu](../../../docs/incidents/2026-12-10-ergonomi-hiz-ve-hazir-kart-gelistirmeleri.md).
- **Denetim düzeltmeleri (10 Aralık 2026 gece, beşinci geçiş):**
  - **Gece kipi:** `NIGHT` OV3660'a `GAINCEILING_*` sırası yazıyordu. Sürücü ham tavan beklediği için bu 4/16× ve 1/16× demekti; gece kipi görüntüyü karartıyordu. Artık [SensorGain.h](../../poc/SensorGain.h) kullanılıyor.
  - **Düğme ve beacon:** çekirdek 0'da 5 ms'lik ayrı bir görevde örnekleniyor. Önceden `loop()` kare yazarken (0,1–2 s) duruyor, kısa basışları kaçırıyordu. Görev Serial'a yazmaz; `#BTN` satırları kareler arasında basılır.
  - **Çekim ve LED:** çekim LED'i sahiplenir. Beacon nabzı okuma karesine düşmez; LED sonra fenere ya da 0'a döner.
  - **Isı kovası:** çekim flaşları ısı kovasına sayılır. Soğumada flaş atlanır ve kart `#FLASH 0 cooling` yazar.
  - **Flaşlı okuma:** kare, LED açıldıktan iki kare sonra alındığı için beyaza kırpılıyordu (F120'de %49–70, F255'te %72–100). Artık her kare 1/8 ölçekte ölçülüyor ve pozlama oturunca gönderiliyor (`FlashSettle`). Sonuç: kırpılma %0, flaşlı okuma 2,4–2,9 sn.
  - **Derleme ve kart:** `esp32:esp32@3.3.2` ile uyarısız; 405 347 B program, 34 924 B global RAM. 10 Aralık 23:30'da karta yüklendi; gece kipi, fener tavanı, ısı kovası, yürüyüş ışığı ve köprüyle uçtan uca kartta denendi. Sonuçlar [olay raporu §5](../../../docs/incidents/2026-12-10-ergonomi-hiz-ve-hazir-kart-gelistirmeleri.md)'te. Önceki yazılımın yedeği: `.tools/esp32cam-backup/before_audit_usbread_2026-12-10.bin`.
- Kart üstünde hoparlör yok: sesli çıktı dizüstü tarayıcısında yerel Piper ve Web Audio ile verilir, kart cevabı aldığını GPIO33 kırmızı LED + `#TXT ok` ile onaylar.
- Otomatik okuma eşikleri bu kart ve bu oda ışığıyla belirlendi; bir kullanıcıyla sistematik ölçülmedi.
- Model karşılaştırması küçük: 24 yapay sayfa ve tek gerçek kitap/sınav kâğıdı. Gerçek ilaç kutularında ölçülmedi.
- `RehberPoc`'un kendi okuma yolu hâlâ Wi-Fi'li (`PocNet`); bu sketch o yolu değiştirmez.
- Açılışta ROM günlüğü 115 200 baud'da gelir; köprü bunu ve önizleme artıklarını yok sayar.
- Kartın satıcı demo yazılımının tam yedeği: `.tools/esp32cam-backup/factory_vendor_demo_4MB.bin` (geri yükleme: `esptool --chip esp32 -p /dev/ttyUSB0 write-flash 0 <dosya>`).
