# RehberSesPaketiTest — ses paketi kart testi

Bilekliğin 93 cümlesi LittleFS'te tek bir dosyada durur: `/prompts.rpk` (biçim: [`firmware/poc/PromptPack.h`](../../poc/PromptPack.h)). Bu sketch o paketi kartın kendisinde dener. `RehberPoc`'a dokunmaz ve NVS'e yazmaz. Çıplak ESP32-CAM yeter, hoparlör gerekmez.

1. **Okuma ve çözme.** Her girdi `PromptPack.h` ile ayrıştırılır. Ses PSRAM'e okunur, CRC-32'si alınır ve libhelix ile baştan sona çözülür. Döngü `PocAudio::playMp3` ile aynıdır, yalnız örnekler ring'e gitmez, sayılır.
2. **Çalma.** `RehberPoc`'un `PocAudio.cpp`'si değiştirilmeden derlenir (`PocAudioLink.cpp`). Her ses sırayla GPIO2'deki PWM'e çalınır. İstekten susmaya kadar geçen süre ölçülür. Okuma ya da çözme gerçek zamana yetişmezse çalma uzar.

Seri çıktıyı [`scripts/hardware/prompt_pack_board_check.py`](../../../scripts/hardware/prompt_pack_board_check.py) değerlendirir. Betik paketin bilgisayardaki kopyasını açar ve her ses için şunlara bakar:
- yer, uzunluk ve CRC-32 birebir aynı mı;
- hatasız mı çözüldü, bütün MP3 çerçeveleri çözüldü mü (en çok 2 eksik), sessiz mi;
- çözme gerçek zamanın en az 2 katı mı;
- çalma sesin süresinden en çok 300 ms uzun mu.

## Çalıştırma

Önce kartın yedeğini al. Kartta başka bir sketch varsa test sonunda geri yüklenir:

```bash
ESPT=/tmp/rehber-v03-tools/data/packages/esp32/tools/esptool_py/5.1.0/esptool
$ESPT --chip esp32 -p /dev/ttyUSB0 -b 921600 read-flash 0 0x400000 .tools/esp32cam-backup/once.bin
```

Sketch, `RehberPoc` ile aynı `partitions.csv`'yi taşır; ses bölümü `0x2B0000`'dadır (10 Aralık 2026'ya kadar `huge_app` ile `0x310000`). Ses paketi `scripts/firmware/poc_prompt_clips.py --image` ile üretilir ([TELEFONSUZ_KULLANIM.md §2](../../../docs/guides/TELEFONSUZ_KULLANIM.md)). Ardından derle ve sketch ile LittleFS görüntüsünü birlikte yaz:

```bash
B=/tmp/rehber-sespaket
.tools/arduino-cli compile --config-file .tools/esp32.yaml --fqbn esp32:esp32:esp32cam --warnings all \
  --output-dir $B firmware/esp32/RehberSesPaketiTest
BA=/tmp/rehber-v03-tools/data/packages/esp32/hardware/esp32/3.3.2/tools/partitions/boot_app0.bin
$ESPT --chip esp32 -p /dev/ttyUSB0 -b 921600 write-flash 0x1000 $B/RehberSesPaketiTest.ino.bootloader.bin \
  0x8000 $B/RehberSesPaketiTest.ino.partitions.bin 0xe000 $BA 0x10000 $B/RehberSesPaketiTest.ino.bin \
  0x2B0000 release/poc-prompts/rehber-poc-prompts.littlefs.bin
.tools/placement-python/bin/python scripts/hardware/prompt_pack_board_check.py --port /dev/ttyUSB0 --log kayit.txt
$ESPT --chip esp32 -p /dev/ttyUSB0 -b 921600 write-flash 0 .tools/esp32cam-backup/once.bin   # eski hali
```

Betik kartı yeniden başlatır ve `END` satırını bekler. Bu yaklaşık 4,5 dakika sürer, çünkü 93 sesin toplamı 223 saniyedir. Seri komutlar (115200): `r` testi baştan koşar, `p N` yalnız N. sesi çalar.

## Sonuç (9 Aralık 2026)

Kart: AI-Thinker ESP32-CAM + ESP32-CAM-MB, 240 MHz, 4 MB PSRAM, `huge_app` bölümleme. Paket: `release/poc-prompts`, Piper dfki, 24 kbit/s, 670.028 bayt, LittleFS'te 680 KiB / 896 KiB. Ham çıktı: [`kart-olcumu-2026-12-09.txt`](kart-olcumu-2026-12-09.txt).

| | Sonuç |
|---|---|
| Paket kartta bulundu, girdi sayısı | 93; firmware'in `Prompt` sayısı da 93 |
| Yer, uzunluk, CRC-32 bilgisayardakiyle aynı | 93 / 93 |
| Hatasız çözülen | 93 / 93 (çözme hatası 0, bit deposu eksiği 0, bütün çerçeveler) |
| Çözme hızı | Gerçek zamanın en az 22,7, ortanca 23,6 katı |
| Bir sesi paketten okuma (aç + başlık + girdi + ses) | Ortanca 7,8 ms, en çok 11,9 ms |
| `PocAudio` ile çalma, sesin süresinden fazlası | Ortanca 15 ms, en çok 24 ms |

Sonuçların anlamı:
- Paket biçimi, LittleFS görüntüsü, bölüm adresi ve `PromptPack.h` ayrıştırması kartta doğru çalışıyor.
- `PocAudio`'nun okuma–çözme–çalma zinciri gerçek zamana rahatça yetişiyor.
- Bir cümlenin başlaması yaklaşık 10 ms gecikiyor.

**10 Aralık 2026, yeni bölüm tablosuyla:** 109 ses (bağlantı denemesi ve tuş kılavuzu eklendi), paket 826.864 bayt, LittleFS'te 820 KiB / 1.280 KiB. 109/109 birebir ve hatasız; çözme gerçek zamanın en az 22,9 katı; okuma ortanca 8,2 ms; çalma en çok +24 ms. Ham çıktı: [`kart-olcumu-2026-12-10.txt`](kart-olcumu-2026-12-10.txt).

**Ölçülmeyen:** Kartta hoparlör ve PAM8403 yoktu. Sesin kulağa nasıl geldiği, RC süzgecinden sonraki ses kalitesi ve ses düzeyi duyulmadı. Ölçüm boş kartta yapıldı; kamera, Wi-Fi ve BLE aynı anda çalışmıyordu. Çözme hızındaki pay (≈23 kat) bu yükü karşılamaya yetecek kadar büyük, ama yük altında ölçülmedi.
