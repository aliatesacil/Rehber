# v13 alım listesi: modüller alıma hazır mı?

1 Ocak 2027. **Hiçbir şey sipariş edilmedi; karar ekibin.** Fiyat ve stok bugün ürün sayfalarından okundu.

| Ne | Alınabilir mi? | Neden |
|---|---|---|
| **Modüller ve küçük parçalar** (aşağıda üç mağaza) | **Evet** | Hepsi stokta, devrede yeri belli, gövdede yeri çizili |
| **İşlemci kartı** | **Evet, bir kararla** | Tek satıcı var; 100 $ + KDV'lik sepet istiyor, teslim 3–4 hafta ([sepet](#işlemci-kartının-sepeti)) |
| **İnce tel** | Mağaza aranacak | Okunan iki mağazada Ø0,6 mm'den ince tel yok |
| **PETG deneme baskısı** | Parçalar gelince | Önce [kumpas](#gelince-ölçülecekler); ölçü değişirse çizim yeniden üretilir |
| **Reçine gövde** | **Hayır, şimdi değil** | Önce PETG denemesi, [ısınma deneyi](README.md#isı) ve baskıcının yazılı cevabı |

**Saat hazır değil.** Çizim, hesap ve yazılım hazır; parça yok, hiçbir şey basılmadı, kartta denenmedi.

**Önce TÜBİTAK:** başvuru 4 Ocak 2027, 17.30'da kapanıyor. [Kural](../../docs/architecture/FINAL_URUN.md) gereği bu siparişler o güne kadar ekipten zaman ya da para istemez. Bölge sergisine yetişmesi isteniyorsa ilk iş işlemci kartının siparişidir.

## İşlemci kartının sepeti

Kartı stokta gösteren tek yer [Seeed Türkiye](https://www.seeedturkiye.com/XIAO-ESP32S3-Sense-p-5639.html). Robotistan ve Motorobit'te tükenmiş. Mağaza 100 $ + KDV'nin (bugün ≈5.177 TL + KDV) altında sipariş almıyor.

| Öneri | Fiyat, KDV hariç |
|---|---:|
| 2 × XIAO ESP32-S3 Sense (biri yedek) | 3.913,80 TL |
| [OV5640 kamera, otomatik odaklı](https://www.seeedturkiye.com/OV5640-Camera-for-XIAO-ESP32S3-Sense-With-Heat-Sink-p-5739.html) | 1.241,44 TL |
| 2 × [pin başlığı](https://www.seeedturkiye.com/XIAO-Series-7-Pin-Male-Header-5-pcs-p-5460.html) (masada deneme için) | 41,42 TL |
| **Toplam** | **5.196,66 TL (KDV'yle 6.236 TL)** |

- **Neden yedek kart?** Pil girişinde ters bağlama koruması yok; kart yanarsa yenisi 3–4 hafta sonra gelir.
- **Neden ikinci kamera?** Kitteki kameranın odağı sabit; 8 punto okuyup okumadığı bilinmiyor ([açık iş 10](README.md#açık-işler)). Bu kamera onu denemek içindir. Yazılım otomatik odağı henüz sürmüyor; gövdeye sığıp sığmadığı ölçülecek.
- **Dikkat:** "Önceden lehimlenmiş" (pinli) kart alınmaz, gövdeye sığmaz.
- Saatin bedeline yalnız bir kart sayılır. Sepetin kalanı ekipte kalır ve [bedel hesabında](README.md#tek-saatin-bedeli) ayrı yazılıdır. Sepet sınırı dolara bağlıdır, sipariş günü yeniden bakılır.

## Liste

Tutarlar KDV dahildir. Kaynak: [maliyet.json](maliyet.json). Küçük parçaların görevi ve yeri: [DEVRE.md](DEVRE.md).

<!-- liste: v13_module_cost.py --siparis yazar -->

### seeedturkiye.com

| ☐ | Parça | Adet | Birim, TL | Tutar, TL |
|---|---|---:|---:|---:|
| ☐ | [Seeed XIAO ESP32-S3 Sense (işlemci, kamera, mikrofon, şarj, anten)](https://www.seeedturkiye.com/XIAO-ESP32S3-Sense-p-5639.html) | 1 | 2.348,28 | 2.348,28 |

Toplam, KDV dahil, kargo hariç: **2.348 TL**

### Pilpaketi

| ☐ | Parça | Adet | Birim, TL | Tutar, TL |
|---|---|---:|---:|---:|
| ☐ | [Sertec 503030 450 mAh LiPo, koruma devreli](https://www.pilpaketi.com/sertec-503030) | 1 | 125,80 | 125,80 |

Toplam, KDV dahil, kargo hariç: **126 TL**

### Robotistan

| ☐ | Parça | Adet | Birim, TL | Tutar, TL |
|---|---|---:|---:|---:|
| ☐ | [MPU6050 GY-521 (düşme algılama)](https://www.robotistan.com/mpu6050-6-eksen-ivme-ve-gyro-sensoru-6-dof-3-axis-accelerometer-and-gyros) | 1 | 212,81 | 212,81 |
| ☐ | [PAM8403 mini yükselteç (biri yedek)](https://www.robotistan.com/23w-mini-amfi-devresi-pam8403) | 2 | 24,55 | 49,10 |
| ☐ | [Şaftsız titreşim motoru 10 × 3 mm](https://www.robotistan.com/saftsiz-titresim-motoru-10x3mm-50mm-kablo-boyu) | 1 | 30,85 | 30,85 |
| ☐ | [Delikli pertinaks 5 × 10 cm](https://www.robotistan.com/5x10-cm-delikli-pertinaks-tek-yuzlu) | 1 | 20,02 | 20,02 |
| ☐ | [Bağlantı kablosu, 40'lı](https://www.robotistan.com/40-pin-ayrilabilen-disi-disi-f-f-jumper-kablo-200-mm) | 1 | 51,00 | 51,00 |
| ☐ | [BC817-40 transistör, SOT-23 (motor ve yükselteç; biri yedek)](https://www.robotistan.com/bc81740-npn-genel-amacli-smd-transistor) | 3 | 1,89 | 5,67 |
| ☐ | [Direnç 1 kΩ, 0805](https://www.robotistan.com/smd-805-1k-25-adet) | 10 | 0,13 | 1,30 |
| ☐ | [Direnç 10 kΩ, 0805](https://www.robotistan.com/smd-805-12k-direnc-25-adet) | 10 | 0,13 | 1,30 |
| ☐ | [Direnç 100 kΩ, 0805](https://www.robotistan.com/smd-805-100k-25-adet) | 10 | 0,11 | 1,10 |
| ☐ | [Direnç 22 Ω, 0805](https://www.robotistan.com/smd-805-22r-25-adet) | 10 | 0,11 | 1,10 |
| ☐ | [Direnç 4,7 kΩ, 1206](https://www.robotistan.com/smd-1206-4k7-25-adet) | 10 | 0,45 | 4,50 |
| ☐ | [Kondansatör 10 nF, 0805](https://www.robotistan.com/10-nf-50-v-smd-0805-kondansator-cl21b103kbannnc) | 5 | 1,19 | 5,95 |
| ☐ | [Kondansatör 100 nF, 1206](https://www.robotistan.com/100-nf-50-v-smd-1206-kondansator-cl31b104kbcnnnc) | 3 | 1,76 | 5,28 |
| ☐ | [Lehim teli, küçük tüp](https://www.robotistan.com/pinax-tup-lehim) | 1 | 48,48 | 48,48 |
| ☐ | [Lehim pastası](https://www.robotistan.com/pinax-lehim-pastasi) | 1 | 42,18 | 42,18 |
| ☐ | [Kapton bant, 6 mm × 33 m](https://www.robotistan.com/kapton-bant-6-33mm) | 1 | 73,03 | 73,03 |

Toplam, KDV dahil, kargo hariç: **554 TL**

### Motorobit

| ☐ | Parça | Adet | Birim, TL | Tutar, TL |
|---|---|---:|---:|---:|
| ☐ | [Hoparlör 24 × 15 mm, 1 W 8 Ω](https://www.motorobit.com/hoparlor-2415-8ohm-1w) | 1 | 85,06 | 85,06 |
| ☐ | [Isı anahtarı, pile yapışık (KSD9700, 40 °C, normalde kapalı; şarj hattını keser)](https://www.motorobit.com/ksd9700-250v-5a-nc-40-c-metal-thermostat) | 3 | 28,36 | 85,07 |
| ☐ | [1N4148WS diyot, SOD-323 (biri yedek)](https://www.motorobit.com/1n4148ws-7-f-75v-150ma-smd-sod-323-diyot) | 2 | 1,26 | 2,52 |
| ☐ | [B5819W Schottky diyot, SOD-123 (biri yedek)](https://www.motorobit.com/b5819w-1a-40v-smd-schottky-diyot) | 2 | 1,26 | 2,52 |
| ☐ | [3 mm beyaz LED, 10'lu paket](https://www.motorobit.com/3mm-beyaz-led-paketi-10-adet) | 1 | 8,82 | 8,82 |
| ☐ | [Tuş 6 × 6 × 4,3 mm, TC-0102 (ikisi yedek)](https://www.motorobit.com/tc-0102-6x6x43mm-4-pinli-push-buton-tact-switch) | 4 | 1,90 | 7,58 |
| ☐ | [Makaron Ø2 mm, 1 m](https://www.motorobit.com/isi-ile-daralan-makaron-2mm-1-metre) | 1 | 6,30 | 6,30 |
| ☐ | [Mıknatıs Ø10 × 10 mm (istasyonun sıfırlama çukuru)](https://www.motorobit.com/10x10mm-neodyum-guclu-miknatis-neodim-magnet) | 1 | 34,66 | 34,66 |
| ☐ | [14 mm reed anahtar (dıştan mıknatısla sıfırlama)](https://www.motorobit.com/14mm-tek-kontakt-reed-role-reed-contact) | 2 | 18,90 | 37,80 |
| ☐ | [3 uçlu ince manyetik şarj konnektörü takımı (LK-3PIN-1700404)](https://www.motorobit.com/lk-3pin-1700404-3-pin-254mm-pogo-pin-manyetik-konnektor-takimi) | 1 | 220,50 | 220,50 |

Toplam, KDV dahil, kargo hariç: **491 TL**

### Yerelden alınacaklar (fiyat tahmin)

| ☐ | Ne | Adet | Birim, TL | Tutar, TL |
|---|---|---:|---:|---:|
| ☐ | İnce tel: 30 AWG Kynar ya da Ø0,25-0,30 mm lehimlenebilir emaye tel, 5 m; Ø0,2 mm emaye, 0,5 m | 1 | 60,00 | 60,00 |
| ☐ | Isı pedi, köpük bant (işlemci kartının altı ve üstü) | 1 | 50,00 | 50,00 |
| ☐ | İstasyonun USB kablosu | 1 | 80,00 | 80,00 |
| ☐ | Nötr silikon (ek yeri, pencereler, dökme tuş zarları) | 1 | 200,00 | 200,00 |
| ☐ | Epoksi (konnektör gömme, gövde kaplama) | 1 | 150,00 | 150,00 |
| ☐ | Su geçirmez yapışkanlı film (ses delikleri) | 1 | 60,00 | 60,00 |
| ☐ | Şeffaf pencereler | 1 | 50,00 | 50,00 |
| ☐ | Ağırlık (harç, eski somun) ve kaymaz taban | 1 | 70,00 | 70,00 |

### Parçalar ölçülünce (şimdi alınmaz, fiyat tahmin)

| ☐ | Ne | Adet | Birim, TL | Tutar, TL |
|---|---|---:|---:|---:|
| ☐ | Deneme baskısı, PETG | 2 | 100,00 | 200,00 |
| ☐ | Kamera kapağı, durdurucusu ve tuş kalıbı, PETG | 2 | 25,00 | 50,00 |
| ☐ | Su geçirmez reçine gövde (biri boş su deneyi için) | 2 | 650,00 | 1.300,00 |
| ☐ | Kayış 22 mm | 1 | 150,00 | 150,00 |
| ☐ | İstasyon baskısı, PETG, iki parça | 1 | 150,00 | 150,00 |
| ☐ | Lehim, montaj ve sızdırmazlık, ücretli yaptırılırsa | 1 | 2.000,00 | 2.000,00 |

<!-- liste sonu -->

## Almadan önce sorulacaklar (gönderilmedi)

| Kime | Soru | Cevap gelmezse |
|---|---|---|
| Pilpaketi | "Sertec 503030 için üretici belgesi var mı? En yüksek şarj akımı ve şarj sıcaklığı nedir? Koruma devresi kaç amperde keser? Koruma kartı ve kabloyla tam boyu kaç mm?" | Saat 100 mA ile, yani kapasitenin yaklaşık beşte biriyle şarj eder; yine de belge gelene kadar yalnız gündüz ve gözetim altında |
| Motorobit | "KSD9700 40 °C'nin açma payı ve geri kapanma sıcaklığı nedir?" | Üç tane alınır, sıcak suda (torba içinde) ölçülür |
| Baskıcı | [Hazır metin](README.md#hangi-reçine) | Reçine basılmaz |

## Gelince ölçülecekler

Ölçü tutmazsa [dizme.json](dizme.json) düzeltilir, `v13_station.py --cad` ve `v13_case.py --cad` çalıştırılır; **gövde ondan sonra basılır.**

| Parça | Ölç | Geçer |
|---|---|---|
| İşlemci kartı | Kamera başının kalınlığı; iki kartın arası; mikrofon deliğinin yeri | Baş ≤ 5,6 mm; duvar telleri arasından geçiyor; delik çizilen yere ≤ 0,5 mm |
| İşlemci kartı | Kart kapalıyken D2 ile 3V3 arası (yalnız yan motor takılacaksa) | 5 kΩ'a yakın değil |
| Pil | En, boy, kalınlık; **kutuplar, multimetreyle** | ≤ 31 × 30 × 5,0 mm; kutuplar yazıldı |
| Hareket sensörü | Boy, en, en yüksek parça; adresi 0x68 | ≤ 21,2 × 16,4 × 3,2 mm, iğnesiz |
| Yükselteç | Boy, en, kalınlık; kartta ses düğmesi yok | ≤ 21,1 × 18,5 × 3,5 mm |
| Hoparlör, motor | Boy, kalınlık | ≤ 24 × 15 × 4 mm; ≤ Ø10 × 3,2 mm |
| Şarj konnektörü | Gövde, burun; **hangi uç artı**; iki parça doğru yönde çekiyor | 17 × 4 × 4 mm; ters çevrilince itiyor |
| Isı anahtarı (3 tane) | Açma sıcaklığı | 37–43 °C; dışındakiler kullanılmaz |
| LED (10 tane) | 4 mA'de gerilim | En düşüğü seçilir, en çok 3,07 V |
| Tuş | Yükseklik, düğmenin altı | 4,3 mm |
| Dirençler | Her değerden biri, multimetreyle | ±%5 |

Masada sıra: önce yalnız işlemci kartı USB ile yazılımı alır ve kamera, mikrofon denenir. Sonra [küçük kartlar](DEVRE.md) lehimlenir ve modüller kabloyla masada bağlanır. Akım ve ısı ölçülür. Gövdeye ancak ondan sonra geçilir.

## Alınmayacaklar

- **MAX98357 yükselteç:** üç bacak ister, bu saatte boşta tek bacak var.
- **45 °C'lik ısı anahtarı:** payıyla 50 °C'ye kadar açmayabilir.
- **2N7000, 2N7002 MOSFET:** 3,3 V ile tam açılmaz. Yükselteç için listedeki BC817-40 kullanılır.
- **ELEGOO Standard gibi yumuşak reçine:** [sertliği yetmez](README.md#hangi-reçine).
- **4G modem, GORE zar, yan motor:** isteğe bağlı; [bedelleri ayrı](README.md#tek-saatin-bedeli).
