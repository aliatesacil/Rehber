# Ses, titreşim, hareket, mikrofon: şema incelemesi (v14)

25 Aralık 2026. Bakılan sürüm: `design.json` 02:18. Kart yok; hiçbir değer ölçülmedi. Sayılar belgeden ya da benim hesabımdandır.
Hesaplar `ses_calisma/hesap.py`, mikrofon çevresindeki yollar `ses_calisma/mic_route.py` ile yeniden üretilir.

## Sonuç

- Kartı çalışmaz yapan hata bulmadım.
- Mikrofon kılıfında ayna hatası yok.
- İki küçük sorun var. İkisi de yalnız **yedek** parçalarla ilgili; asıl parçalar etkilenmiyor.
- Eski bir çelişki kapandı: MAX98357A'nın fırın sınırı 260 °C'dir, 230 °C değil.

## Bulgular

### SES-1 (küçük): BMI270 yedeği pedlere oturur ama aynı davranmaz

U9 notu: "Adres 0x6A. Aynı pedlere BMI270 de oturur."

| | LSM6DS3TR-C (DocID030071 Rev 3) | BMI270 (BST-BMI270-DS000-05) |
|---|---|---|
| 1. bacak GND iken adres | 0x6A (s.39) | 0x68 (s.138) |
| 1. bacak sol üstteyken eksenler | X sağa, Y yukarı (s.18) | X yukarı, Y sola (s.155–156) |
| Açılış | yazmaçlar | 8 kB ayar dosyası yüklenir (s.27) |

- Dönüşüm (ivme): X_lsm = −Y_bmi, Y_lsm = X_bmi, Z aynı.
- Yazılım bilmezse yedek parça cevap vermez. Yalnız adres düzeltilirse düşme ve kol hareketi yanlış eksenden okunur.
- `bom/entegre.json` yalnız "yazılım sürücüsü farklı" diyor; adresi ve eksenleri yazmıyor.
- Bacaklar ve pedler uyuyor (BMI270 s.144–147, s.157). Kart değişmez, yalnız not düzelir.
- Jiroskop işaretlerini doğrulamadım; sürücü yazılırken denenmeli.

### SES-2 (küçük): MP34DT05TR-A yedeğinin toprak halkası sinyal yollarının üstüne geliyor

- MSM261DHP006'nın toprağı dört ayrı çubuktur, köşeleri boştur (DS-042 s.9). Kılıfımız da böyle.
- MP34DT05-A'nın toprağı kapalı halkadır: dış 2,8 × 3,8 mm, iç 2,1 × 3,1 mm (DS12239 Rev 5 s.14, şekil 11).
- `is/e1` altındaki 13 deneme kartının 13'ünde MIC_VDD, MIC_CLK ve MIC_DAT_R açık köşelerden çıkıyor.
- 4 kartta bir sinyal geçişi tam halkanın yerinde. Örnek: `tohum-9`, MIC_CLK, parça ekseninde (−1,05; −1,55).
- Yedek takılırsa halka ile bu yollar arasında yalnız lehim maskesi kalır: kısa devre riski.
- `bom/entegre.json` "toprak pedi halka olarak çizilmeli" diyor. Bu kart kurallarıyla olmaz: iç ped ile çubuk arası 0,40 mm, geçiş 0,45 mm (boşluklarla 0,70 mm). Kapalı halkada iç uçlar dışarı çıkamaz.
- Öneri: yedek notunu kaldırmak. Yedek mutlaka istenirse iç uçlar köşeden değil, ped içindeki geçişle alttan çıkmalı.

## Kapanan konu: MAX98357A fırın sıcaklığı

`islemci/CURUTME.md` P20, Rev 7 ve 8'deki 230 °C sınırının modülün istediği 235–250 °C ile çeliştiğini yazmıştı.
Yerelde Rev 11 (5/18) var: `bom/denetim_entegre/pdf/max98357.pdf`. s.4'te sınır **+260 °C**. Değişiklik listesi (s.38): Rev 10 (8/17), "Updated soldering temperature". Sorun yok.

## U7 MAX98357A (Rev 11)

- **Bacaklar (s.15):** 1 DIN, 2 GAIN_SLOT, 3/11/15 GND, 4 SD_MODE, 5/6/12/13 boş, 7/8 VDD, 9 OUTP, 10 OUTN, 14 LRCLK, 16 BCLK, ısı pedi GND. Hepsi şemayla aynı.
- **Kazanç (s.28, çizelge 8):** GAIN_SLOT doğrudan VDD'de = 6 dB (5,4–6,6 dB).
- **SD_MODE (s.7, s.17):** eşikler B0 en az 0,08 V, B2 en çok 1,5 V; iç direnç 92–108k.
  - 3,24 V × 100k / 104,7k = 3,09 V. En kötü durumda (çıkış 0,8 × VDD, iç direnç 92k) 2,47 V. Her zaman sol kanal.
  - VSYS düşerse belge ≈2k seri direnç ister; 4,7k bunu karşılıyor.
- **Açılış (ESP32-S3 v2.2 s.16–19):** GPIO42'de çekme yok, açılış darbesi listesinde de yok. 50 nA sızıntı 5 mV yapar; kapalı eşiği 80 mV. Yükselteç kapalı başlar. TX ucundan çıkan açılış yazısı (I2S_DIN) o sırada duyulmaz.
- **Hoparlör gücü (8 Ω):**

| Durum | Çıkış | 8 Ω | 6,8 Ω |
|---|---|---|---|
| Tam ölçek sinüs, 6 dB | 2,54 Vrms | 0,81 W | 0,95 W |
| Tam ölçek sinüs, 6,6 dB | 2,72 Vrms | 0,93 W | 1,09 W |

  Bu değerler yalnız istasyondaki 5 V'ta ve sürekli tam ölçek seste. Konuşmanın ortalaması çok altında. 1 W hoparlör yeterli.
- **"3,7 V pilde kırpmaz" notu:** %1 bozulma sınırı 0,77 W = 2,48 Vrms (s.5). Tam ölçek bunun 0,2 dB üstünde, yani sınırda. 3,3 V'ta sınır tam ölçeğin ≈1,2 dB altına iner. Ses dosyası 1–1,5 dB pay bırakırsa kırpma olmaz.
- **Besleme:** 2,5–5,5 V, mutlak 6 V (s.4). BQ24075 çıkışı en çok 5,6 V (s.12), ama girişten yüksek olamaz; 5 V istasyonda sınır içinde. 10 µF + 100 nF belgedeki gibi (s.33).
- **Hız (s.6, s.16):** 16 kHz ve BCLK 512 kHz (32 kat) destekleniyor. 22,05 ve 24 kHz desteklenmiyor. Bileklikte bütün sesler 16 kHz (`PocAudio.cpp:27`, sunucu `mp3_16000_mono`).
- Yazılım kuralı: BCLK sürerken LRCLK durmasın; hoparlöre doğru akım gidebilir (s.16).

## U8 DRV2605L (SLOS854D)

- 10 bacak s.5 ile aynı. IN/TRIG kullanılmıyor ve GND'de: belge bunu istiyor. 6. bacak VDD'ye bağlanabilir.
- REG'de 1 µF, VDD'de 1 µF: belge ikisini de istiyor.
- 3,24 V, 2–5,2 V aralığında (s.6). EN sürekli açık; beklemede 4,1 µA (s.7).
- ERM ve LRA sürer. LRA 125–300 Hz olmalı (s.6). İki motor ucu da sürücü çıkışında, toprağa giden yok.

## U9 LSM6DS3TR-C

- 14 bacak s.20 ile aynı. CS 3V3'te: I2C açık. SA0 GND'de: 0x6A. SDx/SCx VDDIO'ya bağlanabilir. 10 ve 11 boş ve lehimli: belge bunu istiyor.
- INT1 → GPIO1. Bu bacakta açılışta çekme yok, yalnız 60 µs düşük darbe var; çakışma yok.
- KiCad kılıfı üstten bakışa göre doğru. Belgedeki bacak çizimi alttan bakıştır.

## I2C

- Aynı hatta yalnız U8 (0x5A) ve U9 (0x6A) var. Kamera ayrı hatta. BMI270 (0x68) de çakışmaz.
- 4,7k ile yükselme: 30 pF'ta 119 ns, 75 pF'ta 299 ns. Sınır 300 ns (400 kHz). Hat sığası varsayım.

## MK1 MSM261DHP006 (V1.0, DS-042)

- **Bacaklar (s.9):** 1 VDD, 2 L/R, 3 CLK, 4 DATA, 5–8 GND. Şemayla aynı.
- **Ayna denetimi (s.9):** ped çizimi **alttan bakış**. Kılıfa doğru çevrilmiş:
  - 1. ped üstten bakışta sağ alt köşede; üst yüz çizimindeki işaret de sağ altta.
  - Ses deliği üstte: gövde kenarından 1,22 mm, yani (0; −0,78). Kılıfla aynı.
  - Ped ölçüleri aynı: iç 0,45 × 0,95; çubuklar 1,30 × 0,35 ve 0,35 × 2,30.
- Üstten delikli; karta delik gerekmez. Parça üst yüzde, kasa deliği yukarıdan gelmeli.
- **Saat (s.4, s.7):** 2,048 MHz, tam başarım aralığında (1,1–4,8 MHz).
- **Kenar (s.8):** L/R = GND iken veri saatin düşen kenarında çıkar, yükselen kenarında okunur. Yarım periyot 244 ns, veri en geç 50 ns'de hazır: ≈194 ns pay.
- **Yazılım:** ESP-IDF tek kanalda "sol" yuvayı okur; başlık dosyası bunu "select ucu aşağı çekili" mikrofon diye tanımlıyor (`hal/i2s_types.h:165`). L/R = GND ile uyuşuyor.
- **Süzgeç:** 100 Ω × 0,67 mA = 67 mV, mikrofonda ≈3,17 V kalır (sınır 1,6–3,6 V). Belgenin örnek devresinde de 100 Ω seri direnç var (s.13).
- **Seviyeler:** mikrofonun yüksek çıkışı ≥2,72 V, işlemci en az 2,43 V istiyor (ESP32-S3 s.65).
- Dizgi: yıkama ve ultrasonik yok, en çok 3 fırın geçişi (s.14).
- **MP34DT05-A yedeği:** saat 1,2–3,25 MHz (s.3), L/R kuralı aynı (s.12). Tek engel SES-2.

## Q2'nin N yarısı ve ışık

- CJ3439KDW s.1: 1 S1, 2 G1, 6 D1 N kanaldır. Şemayla aynı. Yedek LBSS8402DW1T1G'nin sırası da aynı.
- Eşik en çok 1,1 V, 2,5 V'ta en çok 0,45 Ω. 3,24 V ile tam açılır.
- Akım: 3,7 V pilde ≈17 mA, 4,2 V'ta ≈30 mA. R16 en çok ≈42 mW.
- Açılışta kapalı: R17 (100k) ve GPIO45'in kendi aşağı çekmesi. GPIO45 açılış ayarı bacağıdır ve düşük kalması gerekir; bu bağlantı ona uyuyor.

## Okunamayanlar ve yapılmayanlar

- MAX98357A'nın üretici ped çizimi (90-0031) açılmadı. Kılıfın sırası ve ölçüsü yalnız paket çizimine göre mantıklı.
- EasyEDA/LCSC ped çizimleri: sunucu isteği engelledi (403). Üstüne gitmedim.
- Hoparlörün ve motorun belgesi yok, modelleri seçilmemiş. Motorun ERM mi LRA mı olacağı belli değil. 8 Ω ve 1 W şema notundan. Motor akımını hesaplamadım.
- ERC'yi yeniden çalıştırmadım; kayıtlı sonuç 0 hata.
- Deneme kartları son yerleşim değildir; SES-2'deki sayı onlar içindir.
