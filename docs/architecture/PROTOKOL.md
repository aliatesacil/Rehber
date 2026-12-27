# REHBER BLE protokolü v1 — v0.2 GPS uzantıları

Servis: `b87a0000-1e75-4bd0-a6f5-2d7b739a1000`
Komut karakteristiği: `b87a0001-1e75-4bd0-a6f5-2d7b739a1000` — Write with response, 4 bayt.
Olay karakteristiği: `b87a0002-1e75-4bd0-a6f5-2d7b739a1000` — Read/Notify, 8 bayt.
Konum karakteristiği (yalnız konumu telefondan isteyen modüllü saatte): `b87a0004-1e75-4bd0-a6f5-2d7b739a1000` — Write with response, 18 bayt ([YOL_TARIFI.md §5](YOL_TARIFI.md)).
Standart CCCD: `00002902-0000-1000-8000-00805f9b34fb`.

Her ikisi de BLE şifreli bağlantı ister. Android sistem eşleştirmesi/bonding kullanılır. Ekransız bileklikte **Just Works** vardır; MITM koruması iddia edilmez. CRC kimlik doğrulama değildir. İlk eşleştirme kontrollü ortamda yapılmalı. Bağlantıdan sonra motorlar için yerel iki-düğme etkinleştirmesi gerekir; bu, kriptografik kullanıcı doğrulamasının yerine geçmez. Prototip eşleştirilmiş telefonlar için kalıcı tek-sahip beyaz listesi uygulamaz. Unutulmuş/eski eşleşmeleri temizlemek için telefon Bluetooth ayarları ve kartın bond belleği yönetimi/yeniden programlanması gerekir.

## Komut

| Bayt | İçerik |
|---|---|
| 0 | Sürüm: 1 |
| 1 | Opcode |
| 2 | Sıra: 0…255, taşarak artar |
| 3 | `0xA5 XOR bayt0 XOR bayt1 XOR bayt2` |

Opcode 0 heartbeat; 1 sol; 2 sağ; 3 düz; 4 varış; 5 telefonlu yön titreşimini durdur; 6 bul; 7 STOP_ALL (iki modu kapat).

**5 ile 7 aynı şey değildir.** STOP (5) kullanıcının sözü değildir: uygulama onu rota bitince, bekleyince ya da ekran kapanınca kendisi yollar. Bileklikte yalnız telefonun yön titreşimini keser; düşme ve SOS geri sayımına, çalar saate, okumaya dokunmaz ve olay 4 üretmez. Geri sayımı yalnız bileklikteki DUR tuşu ya da kullanıcının uygulamadaki açık durdurması (STOP_ALL, 7) iptal eder. Düşme şüphesini, soru sorulmadan (olay 9) önceki DUR ya da 7 silmez: tuşa düşen bilek çarpmış olabilir. Düşme geri sayımı sürerken SOS akoruna basılırsa iki çağrı gider (akor ve düşme); bu bilerek böyledir: iki haber, kaçan bir haberden iyidir. 26 Aralık 2026'ya kadar PoC `RehberPoc` 5'i 7 gibi işliyordu; düzeltildi ve testle kilitlendi (`tests/poc/poc_runtime_test.cpp`, `WristbandAssistRuntime` için `tests/media/all_ages_assist_integration_test.cpp`; kartta denenmedi). nRF52 `RehberBileklik` 5'te çalan her titreşimi keser (duman uyarısı dahil); orada düşme ve SOS geri sayımı yoktur. Baytlar değişmedi, eski telefon sürümü de çalışır.

Örnek sol komutu, sıra 7: `01 01 07 A2`.

Genişletilmiş opcode'lar (`firmware/protocol/BleAssistProtocol.h`, Android `Protocol.java`). 5 Aralık 2026 itibarıyla PoC `RehberPoc` (`PocRuntime::onBleCommand`) hepsini işler; nRF52 `RehberBileklik` 9–22'yi kabul eder ama 15 ve 22 için yalnız bayrak kurar, okuyan kod yoktur:

| Opcode | Ad | Bileklikte |
|---|---|---|
| 8 | WAIT_FIX | Yalnız yerel; BLE'den gelirse reddedilir |
| 9 / 10 | WAIT_ACK / WAIT_TICK | Soru duyuldu vuruşu / bekleme tiki (`AnswerWait`) |
| 11–14 | ALERT_SMOKE / SIREN / HORN / DOORBELL | Telefonun duyduğu ses uyarısı → alarm ailesi titreşimi |
| 15 | HAPTIC_CLOCK | Sessiz dokunsal saat |
| 16 / 17 | QUIET_ON / QUIET_OFF | Sessiz kip (alarmlar susmaz) |
| 18–21 | PROFILE_CHILD / STANDARD / SENIOR / EXPERT | Kullanım profili. Telefon her bağlantıda yollar: açık olan profil hiçbir şeyi değiştirmez; yenisi de başlamış bir düşme şüphesini, geri sayımı, SOS'u ya da basılı tutulan tuşu sıfırlamaz (26 Aralık 2026) |
| 22 | LIGHT_CHECK | Işık durumunu ölç, `LIGHT_STATE` olayıyla bildir |
| 23 | SOS_SENT | Telefon, SOS mesajının en az bir kişiye gittiğini sistemden öğrendi. "Telefona gönderildi" daha söylenmediyse söylenir; başka söz yok |
| 24 | SOS_FAILED | Telefon hiç kimseye gönderemedi (kişi, izin ya da SIM yok, sınır, gönderim hatası). Sunucu da teslim almadıysa "Acil yardım isteği gönderilemedi." ve başarısızlık titreşimi, SOS başına bir kez; sessiz kipte yalnız titreşim |

**23 ve 24 (26 Aralık 2026).** Telefon, bir SOS ya da onaylanmış düşme olayından (12, 10) sonra birini yollar. Kullanıcı telefonda iptal ederse bunları değil, STOP_ALL (7) yollar. Bileklik ikisini yalnız şifreli bağdan ve yalnız süren (yavaş evre dahil) ya da son 5 dakikada başlamış bir SOS için kabul eder; yoksa ACK sonucu 1 olur, hiçbir şey değişmez. İkisi de SOS'u, düşme geri sayımını ve sunucu denemelerini durdurmaz. 24'ten sonra sunucu teslim alırsa "yakınlarına gönderildi", telefondan 23 gelirse "telefona gönderildi" denir. Olayı bağdan hiç çıkmamış bir SOS için 23/24 kabul edilmez. 23 ve 24 numara taşımaz: önceki SOS'un sonucu gelmeden ikincisi başladıysa ilk gelen 23 hangisinin belli değildir, kabul edilir ama iyi haber sayılmaz; 24 yine sayılır. Bunları yollamayan eski uygulamada sözler eskisi gibidir. nRF52 ikisini de tanımaz: reddeder, motor çalışmaz.

STOP_ALL her zaman durdurur. Diğer komutlarda son görülen sırayla aynı sıra tekrar alınırsa işlenmez. Bu yalnızca hemen yinelenen paketi süzer; geniş pencereli güvenlik amaçlı replay koruması değildir. Geçersiz uzunluk/sürüm/opcode/checksum motor başlatmaz. Motora giden komutlar en az 2 saniye aralıklıdır. STOP bu kısıta tabi değildir. Android tek GATT yazımını uçuşta tutar, kuyruğu üç komutla sınırlar; STOP ve STOP_ALL bekleyen kuyruğu temizler.

**Telefonda iptal (7).** Bileklik STOP_ALL'u SOS ya da onaylanmış düşme olayından sonraki 45 saniyede, 23/24 ve sunucu teslimi yokken alırsa telefonun mesajını iptal edilmiş sayar; "telefona gönderildi" son söz kalmaz. Sunucu denemesi bitmişse bir kez "Acil yardım iptal edildi." der (sessiz kipte yalnız titrer). Deneme sürüyorsa onu durdurmaz, sonucu sunucu yolu söyler. Bilekliğin DUR tuşu da telefonun geri sayımını iptal eder (olay 4); telefon buna 7 ile cevap verir. DUR'dan sonraki 5 saniyede gelen ilk 7 bu cevaptır: yalnız yukarıdaki söz söylenir, hiçbir şey ikinci kez durdurulmaz, o arada başlayan yeni bir geri sayım sürer. İptal sırasında bağ kopuksa telefon bağ gelince 7 değil 24 yollar: 7 o arada başlamış bir düşme geri sayımını bitirebilirdi, 24 hiçbir şeyi bitirmez. İki durumda bileklik iptali öğrenmez ve "telefona gönderildi" son söz kalabilir: bağ çağrıdan 45 saniyeden geç gelirse, ya da telefonda önceki çağrının mesajı hâlâ sonuç bekliyorsa.

**Sunucu yanıtı.** Her SOS isteğinin bir numarası vardır (yalnız bileklikte, `PocRuntime::sosRequest()`); önceki çağrının geç gelen yanıtı yenisine sayılmaz.

**Sunucuya deneme: hızlı evre ve yavaş evre (27 Aralık 2026; bilgisayar testiyle sınandı, kartta denenmedi).**

1. **Hızlı evre** değişmedi: en çok 4 gönderim, 20 saniye arayla. Olmazsa "Acil yardım isteği gönderilemedi." Bu söz (benzetimde) sunucuya hemen "ulaşılamıyor" cevabı alınıyorsa 60 sn, Wi-Fi yoksa 120 sn, cevap hiç gelmiyorsa 150 sn sonra gelir; karışık durumda 3 dakikayı geçmez. DUR bu evrede gönderilmeye başlamış çağrıyı iptal etmez.
2. **Yavaş evre** bu sözden sonra sessizce başlar: 60 saniyede bir deneme, en çok 30 dakika. Giderse "Acil yardım isteği yakınlarına gönderildi." denir. Süre dolarsa "gönderilemedi" bir kez daha söylenir. Okuma, soru ve öteki işler kullanılır; deneme süren okumanın bitmesini bekler. Bir deneme yoldayken başlayan okuma ya da soru da onu bekler (en çok 30 saniye); kendi süresi o kadar uzar.
3. **DUR yavaş evreyi bırakır** ve "Acil yardım iptal edildi." denir. DUR başka bir iş için (cevabı susturmak, alarmı kapatmak) basılsa da böyledir. Uygulamadaki açık durdurma (7) ve sesli "dur" da bırakır; kol hareketi bırakmaz. O anda yolda olan deneme geri çağrılamaz; teslim edildiyse gönderildiği söylenir.
4. **Yeni SOS** (geri sayımı dahil) eskisinin yerine geçer ve yeni olaydır.
5. **Telefon:** 23 geldiyse yavaş evre başlamaz, sürüyorsa sessizce biter. 24 onu sürdürür. Telefonda iptal edilen çağrı için başlamaz. Telefon haberi aldı ama 23 yollamadıysa (eski uygulama) denemeler sessizce sürer ve sessizce biter.
6. Kurulmamış bileklikte, sunucuda kanal yoksa ve saatlik sınırda yavaş evre yoktur; bunların kendi sözü vardır.

**Olay kimliği.** İstekteki `id` (en çok 32 harf, rakam, `-`, `_`; bileklik 6 onaltılık hane yollar) aynı çağrının bütün denemelerinde aynıdır. Rastgele üretilir, NVS'teki `sos` kaydında türle birlikte tek yazmada saklanır; sıfırlanan bileklik 5 saniyelik geri sayımdan sonra aynı kimlikle sürdürür (en çok 3 açılış). Sunucu aynı belirteç ve kimliği (tür ne olursa olsun) son yinelemeden sonra 60 dakika, en çok 6 saat tanır (`services/ocr/sos.py`, `EVENT_WINDOW_S`, `EVENT_MAX_S`; bileklik başına en çok 32 olay). Kimliksiz ya da kimliği bozuk istekte 60 saniye kuralı aynen geçerlidir. Bilinen olay yinelenince:

- **Teslim edilmişse** ikinci mesaj gitmez, cevap `sent` olur. İlk mesajda konum yoktu ve yineleme konum getiriyorsa konum "EK BİLGİ" olarak bir kez gider; eski ya da Wi-Fi'den tahmin edilen konumdan sonra taze konum da bir kez gider.
- **Kesin başarısızsa** (bağlantı kurulamadı, 4xx, 5xx) her istekte yeniden denenir.
- **Sonucu belirsizse** (kanal mesajı aldı ama cevap vermedi ya da 504 döndü) o kişi için ilk dakikadaki hızlı denemelerin hepsi yapılır, sonra 10 dakikada bir denenir: hiç cevap vermeyen kanalda yarım saatte kişi başına en çok 7 deneme; arada saate `failed` döner. Mesaj gitmiş olabilir ama saat "gönderilemedi" der. Öteki kişiler ve kanallar bundan etkilenmez.

**Karışık sürümler.** Sunucu her cevabında `X-Sos-Id: 1` yollar. Bileklik bunu sunucunun adresiyle birlikte saklar (NVS `sid`) ve yavaş evreyi yalnız bunu söylemiş sunucuya başlatır. Eski sunucuda davranış eskisi gibidir: 4 deneme ve "gönderilemedi". İşaret olmasaydı, cevabı hep kaybolan bir düşme ya da sesli çağrı eski sunucudan yakınlara 31 mesaja kadar gönderebilirdi (tuş akorunda saatlik sınır 5). Kalan iki durum: yeni sunucudan daha hiç cevap almamış bileklikte yavaş evre yoktur; sunucu eski sürüme döndürülürse bileklik bunu ilk cevapta öğrenir. **Önce sunucu güncellenir.**

## Olay

| Bayt | İçerik |
|---|---|
| 0 | Sürüm 1 |
| 1 | 0 durum, 1 ACK, 2 oku, 3 tekrarla, 4 fiziksel durdur, 5 heartbeat kaybı, 6 düşük pil (ayrılmış), 7 kamera sonucu, 8 sesli soru, 9 düşme şüphesi (sonuç = kalan sn), 10 düşme onaylandı, 11 düşme iptal, 12 SOS, 13 ışık durumu (0 karanlık … 3 parlama), 14 ısıl durum, 15 oturuş önerisi, 16 kurulum sonucu ([TELEFONSUZ_AJAN.md §3](TELEFONSUZ_AJAN.md)), 17 konum isteği (sonuç 1 = iste, 0 = bırak; [YOL_TARIFI.md §5](YOL_TARIFI.md)) |
| 2 | ACK için komut sırası; diğerleri için olay sayacı |
| 3–4 | Pil mV, little endian |
| 5 | bit0 USB, bit1 düşük pil, bit2 telefonlu mod etkin (titreşim hazır), bit3 GPS beslemesi açık, bit4 kullanılabilir GPS konumu, bit5 bağımsız mod, bit6 hafızada rota, bit7 bağımsız mod bekliyor. Tek tanım: `protocol::kFlag*` sabitleri. Uygulama yön komutunu yalnız bit2 varken yollar; bu yüzden bir hedef bu bitleri başka anlamla kullanamaz (5 Aralık 2026'da `WristbandAssistRuntime` bit2'yi "takılı", bit3'ü "sessiz kip" yazıyordu; düzeltildi ve testle kilitlendi). |
| 6 | ACK sonucu: 0 kabul, 1 reddedildi; diğer olaylarda 0 |
| 7 | `0xA5 XOR ilk yedi bayt` |

**Saat kendi yolunu gösterirken** (27 Aralık 2026) 1, 2, 3 ve 4 numaralı komutlar ACK sonucu 1 ile reddedilir: iki ayrı yol aynı bileği yönetmez. 5 yalnız telefonun başlattığı titreşimi keser, saatinkini kesmez. 7 saatin yolunu da bitirir.

Düşük pil bu sürümde durum bayrağından bildirilir; olay 6 üretilmez. Status her 5 saniyede; pil/USB ölçümü her saniye. Telefon ekranı açıkken heartbeat her 2 saniyede. Telefonlu modda son geçerli/yenilenmemiş komuttan 7 saniye sonra firmware telefonlu yön titreşimini durdurur ve yerel etkinleştirmeyi kaldırır. Telefon, 12 saniye olay alamazsa bağlantıyı kapatır. GATT işlemi 4 saniyede tamamlanmazsa bağlantı kapatılır. Motor desenlerinin süresi heartbeat'ten bağımsız olarak sınırlıdır.

## Desenler ve düğmeler

- Sol: yalnız sol motor 220 ms. Sağ: yalnız sağ motor 220 ms.
- Düz: sol 100 ms, 80 ms boşluk, sağ 100 ms.
- Varış/bul: 600 ms periyotta sol 150 ms, 100 ms boşluk, sağ 150 ms, 200 ms boşluk; üç tekrar (1,8 s toplam).
- İki motor hiçbir normal desen adımında birlikte sürülmez.
- SW2 telefonlu modda kısa → kamera; 1–3 s → son sözlü metin. Tek başına ≥3 s → bağımsız GPS modunu başlat. Bağımsız modda kısa → son yön desenini tekrar et (bekleme sırasında tekrarlanmaz).
- SW3: basınca yerel etkinleştirmeyi kaldır ve durdur.
- GPS bekleme/başlatma uyarısı: sol motor 70 ms açık / 130 ms kapalı, 6 tekrar; yön komutu değildir. BLE üzerinden bu desen istenemez.
- Her iki düğme >1,5 s basılı: bağımsız GPS kapanır; BLE bağlı, USB yok, pil yeterliyse motorları etkinleştir. Birlikte basış normal okuma/tekrar olayı üretmez.

Firmware'in `Protocol.h` dosyası donanımdan bağımsız test edilir. Telefonun `Protocol.java` dosyası aynı paket biçimini kullanır. Sistemin davranışı, fiziksel titreşim hissi ve RF iletişim testlerinin yerine geçmez.

## Bağımsız GPS ve USB

Bağımsız modda BLE yön komutları reddedilir. Heartbeat ve STOP(5) bağımsız modu durdurmaz; Android arka plan akışı STOP(5) kullanır. Kullanıcının DURDUR düğmesi STOP_ALL(7) yollar. Fiziksel STOP da iki modu kapatır. Bağımsız mod yalnız fiziksel READ uzun basışıyla başlatılır. BLE kopması/yeniden bağlanması GPS’i kapatmaz. GPS yaşı/rota koridoru ayrı kontrol edilir. Eski APK v0.2 bağımsız modun tüm kontrollerini desteklemez; v0.2 APK kullanılmalıdır.

USB CDC 115200 protokolü: USB bağlı + READ basılıyken `RBR-UPLOAD\n` gönder; `READY\n` bekle. Ardından little-endian uint16 dosya uzunluğu ve dosya baytlarını gönder. `OK\n` kalıcı kaydı doğrular; `ERR ...\n` başarısızlıktır. Düğme bırakılırsa veya 10 s veri gelmezse işlem iptal edilir. Motorlar USB’de kapalıdır.

Rota dosyası: ASCII `RBR2`, uint16 nokta sayısı, iki sıfır bayt; her nokta int32 enlem (1e-7 derece), int32 boylam (1e-7 derece), uint8 cue; son 4 bayt önceki verilerin IEEE CRC32’si. Tüm sayılar little-endian; 2–100 nokta, toplam `12 + 9*N` bayt. CRC kötü aktarımı saptar, imza değildir. Flash yazmadan önce koordinat, sıra, mesafe ve CRC doğrulanır. USB yüklemesi fiziksel düğme gerektirir.
