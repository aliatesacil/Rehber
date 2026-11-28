# v10 güç devresi — 47 × 41 × 10,7 mm hedefi

`rehber-v10-power.kicad_pro` projesini KiCad 9 ile açın ve **Schematic Editor** seçin. Üç devre sayfasında 58 eleman, 36 elektrik ağı bulunur. Bu, bilekliğin güç bölümüdür; tam bileklik şeması veya yönlendirilmiş PCB değildir. [Ana mekanik yerleşim](../rehber-v10-fit.kicad_pro) ayrı kalır.

## Devre

| Bölüm | Parça | Bağlantı ve gerekçe |
|---|---|---|
| Şarj ve sistem beslemesi | BQ25628RYKR | Korumalı pil → dahili BATFET → SYS; 5 V adaptörden anahtarlamalı şarj. Pil yolu için üretici önerisi 6 A sürekli akımdır; kartın bu akımı taşıdığı ölçülmedi. |
| Modem regülatörü | TPS63811YFFR | SYS → 3,8 V; iki çıkış yazmacı da 0x50, RANGE=0. 4,35 V hücre modeme doğrudan bağlanmaz. |
| Modem besleme anahtarı | TPS22992RXPR | PRE_3V8 → LTE_3V8. VIN ve VBIAS aynı PRE_3V8 hattında; VBIAS'ı SYS'e bağlamak yükseltme sırasında uygun olmaz. Bu standart sürüm, TPS22992S'nin kısa devre sınırlama özelliğine sahip değildir. |
| İşlemci/GPS/kamera hattı | TPS62840DLCR | 267 kΩ seçim direnciyle 3,3 V, 750 mA sınıfı. Ses yükselteci ve motorlar bu hatta dahil değildir; ayrı SYS kaynaklı devreleri birleşik elektrik projesinde bulunur. |

Şarj giriş sınırı 3,01 kΩ ile nominal 0,831 A; direnç/entegre toleranslarıyla hesaplanan aralık 0,740–0,923 A. Bu **giriş akımıdır**, hücrenin şarj akımı değildir. Hücre şarj profili ve korumalı paket onaylanmadığından **R5 ARM direnci DNP (takılmayacak)** durumundadır. CE pini SYS'e çekilir; şarj başlatma yolu fiziksel olarak açık kalır. BQ25628'in varsayılan 320 mA şarj ayarı küçük hücre için kendiliğinden uygun sayılmaz. NTC olarak gerçek pil üzerinde 103AT-2 eşdeğeri 10 kΩ eğri gerekiyor; sabit dirençle atlanmamalıdır.

## Yazılım bağlantısı

[ModemPower.h](../../../firmware/esp32/RehberV10/ModemPower.h), EN ve modem anahtarını önce kapatır; EN'yi açıp programlama arayüzünü bekler; 3,8 V yazma/geri okuma, durum yazmacı ve ADC gerilim kontrolünden sonra anahtarı açar. EN'nin kapatılması yazmaçları sıfırlamaz. Bu nedenle anahtarın ayrı olması, işlemci yeniden başlarken eski ayarla modemin beslenmesini önler.

İki başarılı örnek ve açılış zaman aşımı kullanılır. Veri yolu hatası, gerilim kaybı, düşük SYS veya termal hata çıkışı kapatır; yeniden deneme açık `begin()` çağrısı ister. `stop()` I²C'yi beklemeden iki GPIO üzerinden keser. Normal modem kapatma için uygulamanın AT kapatma süreci ayrıca gerekir.

Bu taşınabilir sürücü henüz ESP32 GPIO/ADC sürücüsüne ve modem uygulamasına bağlanmadı. ADC kalibrasyonu, zaman aşımı olan I²C erişimi, UART/USB üzerinden ters beslemeyi engelleyen I/O izolasyonu ve sıcaklığa bağlı kullanım sınırı tamamlanmalıdır.

## Doğrulama ve açık işler

- Gerçek KiCad netlistindeki 64 kritik terminal bağlantısı kontrol edildi. ERC **0 hata, 1 uyarı**: `CHARGE_ALLOW` henüz işlemci pinine bağlanmadı. Uyarı bastırılmadı.
- Dört yerel TI ayak izi KiCad ile okundu; numaralar ve pad/kortyard sınırları kontrol edildi. BQ25628 köşe pedleri 18 pin için 22 bakır şeklidir; lehim pastası, maske toleransları ve üretim süreci incelemesi gerekir.
- **J1** fiziksel ayak izi henüz atanmadı. J2 için [DF65 pil soketi adayı](BATTERY_PORT.md) eklendi; AWG24 güç kablosu, krimp ve kasa tespiti doğrulanmalı. Bobinler ve kapasitörler adaydır; malzeme listesi satın alma onayı değildir.
- C++ sürücüsü 53 bilgisayar senaryosunu ASan/UBSan ile geçti. LeakSanitizer bu ortamın ptrace kısıtı nedeniyle kapatıldı. Elektronik veya ESP32 üzerinde test yapılmadı.
- [Güç hesabı](reports/power-limits.json) düşük giriş geriliminde yaklaşık 3,244 A pil talebi gösteriyor; bu yalnız varsayımlı hesap. Sürekli 2 A modem yükü için ısıl uygunluk kanıtlanmadı. Kötü verim varsayımında referans termal hesap önerilen eklem sıcaklığını aşar. Bobinin en düşük etkin endüktans senaryosu da regülatör önerisinin altına iniyor; seçim/çalışma koşulu henüz onaylı değil.

Tam devre, yerleşim, katmanlar, PCB yolları, batarya profili, RF, güç geçişleri ve gerçek kasa sıcaklığı açık kalır. Bu alt devrenin ERC sonucu, bilekliğin çalıştığını veya 60 g sınırını sağladığını kanıtlamaz.

## Kaynak ve tekrar üretim

Pinler, paket çizimleri ve programlama dayanakları: [BQ25628 Rev C](https://www.ti.com/lit/ds/symlink/bq25628.pdf), [TPS63811 Rev C](https://www.ti.com/lit/ds/symlink/tps63810.pdf), [TPS22992 Rev A](https://www.ti.com/lit/ds/symlink/tps22992.pdf), [TPS62840 Rev D](https://www.ti.com/lit/ds/symlink/tps62840.pdf). PDF'lerin incelenen kopyalarının kimlikleri [sources.json](sources.json) içindedir; tam belgeler pakete kopyalanmadı.

Proje kökünden:

```sh
source scripts/env.sh
python3 scripts/hardware/build_v10_power.py
kicad-cli sch erc --format json --output hardware/v10/power/reports/erc.json hardware/v10/power/rehber-v10-power.kicad_sch
kicad-cli sch export netlist --format kicadxml --output hardware/v10/power/reports/power.net.xml hardware/v10/power/rehber-v10-power.kicad_sch
python3 scripts/hardware/check_v10_power.py
python3 scripts/hardware/v10_power_limits.py
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer tests/app/modem_power_v10_test.cpp -o /tmp/rehber-modem-power-test
ASAN_OPTIONS=detect_leaks=0 /tmp/rehber-modem-power-test
```

GPS entegrasyonu sırasında C14 (LTE_CT) 4,7 nF **50 V C0G** olarak netleştirildi. TPS22992 CT pininde 15 V oluşabilir; veri sayfası en az 30 V kapasitör ister. Bu değer düzeltmesi gerçek yükselme süresinin ölçüldüğü anlamına gelmez.

## Bobin ayak izleri

L1/L2/L3 için üretici çizimlerinden yerel footprint oluşturuldu. [Bobin seçim ve montaj notu](INDUCTORS.md), nominal değerler ile doğrulanmamış kullanım koşullarını ayırır. Birleşik PCB’ye altı yeni pad-net bağlantısı aktarıldı; bobinler henüz kart içine yerleştirilmedi.

SW1 için Omron B3U-1000P ve üretici ölçülerinden footprint eklendi. QON akımı, üst yüz yerleşimi ve kasa basıcısı sınırlamaları [arayüz notunda](../electrical/INTERFACES.md) açıklanır.
