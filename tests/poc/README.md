# PoC testleri

PoC tuş merdiveni ve ESP32-CAM testleri.

- `assembly_check_test.cpp`: kasa testi yazılımının ([RehberPocKasaTest](../../firmware/esp32/RehberPocKasaTest/README.md)) kararları (`firmware/poc/AssemblyCheck.h`).
- `usb_bench_control_test.cpp`: masa kartının flaş ısıl koruması, çekim flaşı ısı kovası, fener yumuşak tavanı, görünürlük nabzı ve düğme olayları (`firmware/poc/UsbBenchControl.h`).
- `factory_wipe_test.cpp`: fabrika ayarı sırasında güç kesintisi, her flaş yazımından önce ve sonraki açılışta bir daha (`firmware/poc/FactoryWipe.h`).
- `bluetooth_start_test.cpp`: açılırken takılan Bluetooth: yeniden başlamalar biter, saat nedenini söyler, sonra yeniden dener (`firmware/poc/BluetoothStart.h`).
- `firmware_wiring_test.py` (23): bilgisayarda derlenmeyen Arduino dosyalarındaki tek satırlık bağlantılar (fabrika ayarı, SOS'un bağlantı denetimini kesmesi, yeniden başlatmadan önce sorulması, uyuyan ya da aralığı değişen hareket sensörü). Kaynağa bakar; kartta denemenin yerini tutmaz.
- `sensor_gain_test.cpp`: az ışık kazanç tavanının sensöre göre değeri; OV3660'a hiçbir zaman 1×'in altında tavan yazılmaz (`firmware/poc/SensorGain.h`).
- `stt_turkish_test.py`: masa köprüsünün yerel konuşma tanıması: WAV okuma (16-bit, 32-bit kayan noktalı, stereo), 48/44,1 → 16 kHz yeniden örnekleme, sessizlik ve Whisper'ın altyazı uydurmalarının reddi, yerel sunucunun tarayıcı isteğini reddetmesi (`scripts/hardware/stt_turkish.py`). Model gerekmez; modelli ölçüm `scripts/tests/eval_stt_turkish.py`.
- `usb_read_bridge_test.py` ve `bridge_tools_test.py` içindeki `VoiceRequestTest`, `SttClientTest`, `VoiceRouteTest`, `ShotPlanTest`: sözlü isteğin işe yönlendirilmesi ("Rehber" uyandırma sözcüğü, başkasının konuşmasının yok sayılması) ve her isteğin kendi fotoğrafı (yazı loşsa flaşlı, uzak sahne flaşsız, kişi hiç flaşsız).
- `bridge_settings_test.py` (11): masa köprüsünün ayarları: cevap hızı sözleri, kalıcı talimatın kullanıcının sözüyle kaydı, güvenlik kuralını kaldırmaya çalışan talimatın reddi (elle düzenlenmiş dosyada da), en çok 5 talimat, dosyanın yalnız kullanıcıya (0600) yazılması, istemde önce kurallar, "unut" (`services/ocr/bridge_settings.py`).
- `live_look_test.py` (27): canlı bakış: sağ/sol Gemma'nın sözünden değil kutudan, kişi yalnız "bir kişi", canlı karedeki sayılar söylenmez, aynı cümle kısa sürede tekrarlanmaz, soru yön verir ve süresi geçer; ortak döngüde aralık başına tek çağrı, değişmeyen ya da bulanık kareye bakılmaz, okuma için kesilen çağrı hata sayılmaz, 3 model hatası canlı bakışı cümleyle bitirir (`services/ocr/live_look.py`). Model sahte.
- `panel_guide_test.py` (16): panel rehberi: sözden aranan düğme, parmak ucu (bilekten gelmeyen ya da çok küçük "parmak" sayılmaz), kutulardan yön ve "bas", iki karede aynı çıkmayan yön söylenmez, komşu düğmenin etiketi aranan sayılmaz, parmağın kapattığı etiket yalnız "galiba", hiçbir zaman "bas" değil (`services/ocr/panel_guide.py`). Kutular 16 Aralık'ta gerçek Gemma'nın verdiği sayılar; modelli ölçüm `scripts/tests/eval_panel_guide.py`.
- `desk_control_test.py` (41, 2 atlanır): bilgisayarı sesle kullanma (16 Ara akşamından beri çok adımlı görev kipi de: `services/ocr/desk_task.py`, adım adım onay, gizli bilgi yazılmaz, cihaz anahtarı, 20 sn bütçe): komut ve evet/hayır sözleri, .desktop uygulamaları, önce sor sonra yap, yalnız güvenli düzenlenebilir alana yazma, geri alınamayabilir düğmede uyarı, pencere değiştiyse basmama, erişilebilirlik kapalıysa nasıl açılacağını söyleme, ekranın yalnız Gemma'ya gitmesi ve uzun numaraların söylenmemesi, geçici ekran dosyasının silinmesi (`services/ocr/desk_control.py`, `desk_atspi.py`). AT-SPI, ekran, uygulama başlatma ve Gemma sahte; canlı deneme `REHBER_DESK_LIVE=1` ile kendi GTK penceresinde basar ve yazar.
- `bridge_skydive_test.py` (20): yukarıdakilerin köprüde birlikte çalışması (`scripts/hardware/usb_read_bridge.py`): hız ve talimat için kullanıcının "evet"i, başka istek ya da geç "evet" soruyu düşürür, "unut", Durdur, canlı bakış (Gemma ve kamera ister, soru yön verir, okuma GPU'yu alır, tarih/doz sorusu doğrulanmış okumaya gider), sesle panel rehberi düğmede biter, bilgisayar eylemi yalnız `--desk` ve "evet"le, yeni HTTP uçları. Kart `FakeDevice`, Gemma sahte `ModelChannel`.

- `bridge_memory_test.py` (22): köprüde konuşma bağlamı ve uzun süreli hafıza (`services/ocr/memory.py`): devam sorusunun Gemma istemi önceki soru-cevabı taşır, "bunu hatırla" / "neler hatırlıyorsun" / "… unut", "unut" bağlamı siler ama hafızayı silmez, `--connectors` araç yönlendiricisi (sahte), bağlayıcı ve hafıza eylemleri yalnız açık "evet" ya da Evet düğmesiyle ("tamam", "devam" onaylamaz), e-posta metni başka istemlere ve sayı kaynaklarına girmez.

- `sunum_test.py` (25, ≈3 sn): jüri ekranı ve sergi sabahı denetimi, kartsız: `SERGI_GUNU.md` tablolarından 10 dakikalık plan, ölçülmemiş sonucun okunmaması, uyuşmayan değerin gösterilmemesi, çizimlerin "üretilmedi, ölçülmedi" yazısı, tuşlar ve belgedeki karşılıkları, başka siteden erişimin reddi; priz, kart, model, ses, ekran kilidi; `sergi.sh`'in verdiği komutlar.
- `sunum_browser_test.py` (6, ≈30 sn): jüri ekranı gerçek başsız Firefox'ta: yalnız söylenen değere "söyledi" denmesi, Dur tuşu, Esc, tam ekran, başka pencereden silme ve susturma, kablo dönünce arızanın kalkması. Ses çıkışı ister.
- `bridge_page_test.py` (18, ≈3 sn): köprü sayfasının mikrofon hesabı tarayıcısız: yeniden örnekleme (örtüşme yok), konuşma algılama süreleri, WAV, uyandırma sözü penceresi, sayfa kendi sesine sağır. Sayfadaki kodun kendisi, sistemdeki JavaScriptCore'da sanal saatle koşar (`page_js.py`); kitaplık yoksa bu bölüm atlanır.
- `bridge_page_browser_test.py` (27, ≈65 sn): aynı sayfa gerçek başsız Firefox'ta (`firefox_bidi.py`): AudioWorklet ve ScriptProcessor yedeği, sesli cevap, Escape, odak, köprünün yeniden başlaması. Sahte ses gerçek zamanda çaldığı için uzun sürer; `scripts/check.sh` içinde değildir, `bridge_page.html` değişince elle koşulur:

```sh
.tools/placement-python/bin/python -W error -m unittest tests/poc/bridge_page_browser_test.py
```

Köprü ayarları, canlı bakış, panel rehberi, bilgisayar denetimi ve hafıza testleri:

```sh
REHBER_SCENE_ENABLED=0 REHBER_AGENT_LLM=0 REHBER_GLASS_VLM=0 .tools/placement-python/bin/python -W error -m unittest \
  tests/poc/bridge_settings_test.py tests/poc/live_look_test.py tests/poc/panel_guide_test.py \
  tests/poc/desk_control_test.py tests/poc/bridge_skydive_test.py tests/poc/bridge_memory_test.py
```
