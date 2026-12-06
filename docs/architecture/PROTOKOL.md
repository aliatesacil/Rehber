# REHBER BLE protokolü v1 — v0.2 GPS uzantıları

Servis: `b87a0000-1e75-4bd0-a6f5-2d7b739a1000`
Komut karakteristiği: `b87a0001-1e75-4bd0-a6f5-2d7b739a1000` — Write with response, 4 bayt.
Olay karakteristiği: `b87a0002-1e75-4bd0-a6f5-2d7b739a1000` — Read/Notify, 8 bayt.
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
Örnek sol komutu, sıra 7: `01 01 07 A2`.

Genişletilmiş opcode'lar (`firmware/protocol/BleAssistProtocol.h`, Android `Protocol.java`). 5 Aralık 2026 itibarıyla PoC `RehberPoc` (`PocRuntime::onBleCommand`) hepsini işler; nRF52 `RehberBileklik` 9–22'yi kabul eder ama 15 ve 22 için yalnız bayrak kurar, okuyan kod yoktur:

| Opcode | Ad | Bileklikte |
|---|---|---|
| 8 | WAIT_FIX | Yalnız yerel; BLE'den gelirse reddedilir |
| 9 / 10 | WAIT_ACK / WAIT_TICK | Soru duyuldu vuruşu / bekleme tiki (`AnswerWait`) |
| 11–14 | ALERT_SMOKE / SIREN / HORN / DOORBELL | Telefonun duyduğu ses uyarısı → alarm ailesi titreşimi |
| 15 | HAPTIC_CLOCK | Sessiz dokunsal saat |
| 16 / 17 | QUIET_ON / QUIET_OFF | Sessiz kip (alarmlar susmaz) |
| 18–21 | PROFILE_CHILD / STANDARD / SENIOR / EXPERT | Kullanım profili |
| 22 | LIGHT_CHECK | Işık durumunu ölç, `LIGHT_STATE` olayıyla bildir |

STOP_ALL her zaman durdurur. Diğer komutlarda son görülen sırayla aynı sıra tekrar alınırsa işlenmez. Bu yalnızca hemen yinelenen paketi süzer; geniş pencereli güvenlik amaçlı replay koruması değildir. Geçersiz uzunluk/sürüm/opcode/checksum motor başlatmaz. Motora giden komutlar en az 2 saniye aralıklıdır. STOP bu kısıta tabi değildir. Android tek GATT yazımını uçuşta tutar, kuyruğu üç komutla sınırlar; STOP ve STOP_ALL bekleyen kuyruğu temizler.

## Olay

| Bayt | İçerik |
|---|---|
| 0 | Sürüm 1 |
| 1 | 0 durum, 1 ACK, 2 oku, 3 tekrarla, 4 fiziksel durdur, 5 heartbeat kaybı, 6 düşük pil (ayrılmış), 7 kamera sonucu, 8 sesli soru, 9 düşme şüphesi (sonuç = kalan sn), 10 düşme onaylandı, 11 düşme iptal, 12 SOS, 13 ışık durumu (0 karanlık … 3 parlama), 14 ısıl durum, 15 oturuş önerisi |
| 2 | ACK için komut sırası; diğerleri için olay sayacı |
| 3–4 | Pil mV, little endian |
| 5 | bit0 USB, bit1 düşük pil, bit2 telefonlu mod etkin (titreşim hazır), bit3 GPS beslemesi açık, bit4 kullanılabilir GPS konumu, bit5 bağımsız mod, bit6 hafızada rota, bit7 bağımsız mod bekliyor. Tek tanım: `protocol::kFlag*` sabitleri. Uygulama yön komutunu yalnız bit2 varken yollar; bu yüzden bir hedef bu bitleri başka anlamla kullanamaz (5 Aralık 2026'da `WristbandAssistRuntime` bit2'yi "takılı", bit3'ü "sessiz kip" yazıyordu; düzeltildi ve testle kilitlendi). |
| 6 | ACK sonucu: 0 kabul, 1 reddedildi; diğer olaylarda 0 |
| 7 | `0xA5 XOR ilk yedi bayt` |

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
