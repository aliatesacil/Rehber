# Çürütme notları: işlemci iddiaları P1–P42

25 Aralık 2026. Belge okuması ve hesaptır. Hiçbir şey ölçülmedi, çizilmedi, sipariş edilmedi. Araştırmacının dosyalarına dokunulmadı.

**Sonuç:** 41 iddianın kendi cümlesi doğru çıktı. P19'un bir parçası yanlış. Ama birçok iddiada "etkisi" ya da eksik koşul kartı yanlış yaptırabilir; onlar "düzeltme" sütununda.

Kaynak kısaltmaları (sayfa = basılı sayfa):
- **W** WROOM-1/1U v1.8 · **S** ESP32-S3 v2.2 · **H** Hardware Design Guidelines v1.9 (PDF = +3)
- **OV** OV5640 v2.03 · **OVN** OV5640 Hardware Application Notes R1.0 · **OV3** OV3660 v1.3 · **MAX** MAX98357A/B 19-6779 Rev 7 (2/16)
- W, H, OV, OVN, OV3 ve FXP74 dosyalarını kendim yeniden aldım; SHA256 araştırmacınınkiyle aynı.

## 1. Kartı çizmeden önce (önem sırasıyla)

1. **Kamera soketi ters bağlanabilir.** `bacaklar.json` içindeki "kamera_soketi_24_uc" numaraları soketin değil, kamera kablosunun uçlarıdır. Alt temaslı AFC07-S24FCA-00 + mercek yukarı + KiCad ayak izinde **ped n = kamera ucu 25−n**. n = n çizilirse 1,5 V (uç 10) kameranın toprağına (uç 15), 2,8 V (uç 4 ve 11) veri uçlarına (21 ve 14) gider. Üst temasta ya da kablo bir kez katlanınca sıra yine döner. EasyEDA numarası üreticininkinden farklı olabilir (kamera ajanının notu). Numaraya değil yere göre bağlanmalı, 1:1 kâğıt maketle bakılmalı. Elde denenmedi.
2. **P13'ün etkisi yanlış.** İndirme kipinde GPIO40 3,3 V sürer. Kamera kapalıysa SDA ucunun sınırı 1,0 V'tur (P33). Yani "kapalı tut" korumaz, tersine zorlar. GPIO38, 39, 40 ve 18 hatlarına kameradan önce **330 Ω seri** konur: akım ≈8 mA ile sınırlanır, SCCB düşük düzeyi 0,18 V kalır (hesap).
3. **Odak uçları 23/24.** Dört adet 0 Ω yeri, hepsi boş gelir; modül ölçülünce yalnız doğru çift takılır.
4. **Yükselteç izni (SD_MODE) GPIO21 ya da 46.** Parça ajanı 44 yazmış; o bacak açılışta yukarı çekili. Yükselteç SYS/pilden besleniyorsa araya ≈2 kΩ (MAX s.4 ve 17).
5. **Pil bölücüsü 220k/100k + 100 nF**, yazılımda çarpan 3,2 ve 6 dB aralık. 100k/100k ve parça ajanının 2 × 1 MΩ'u yasak aralıkta.
6. **İstasyon bölücüsü 10k/18k.** Kod bu bacakta iç aşağı çekmeyi açıyor (`RehberPoc.ino:959`). 100k'lı bölücüler 5 V'ta 1,2–1,6 V verir, eşik 2,475 V.
7. **Kamera açılışı:** tek anahtar yeter; 1,5 V regülatörünün izni 2,8 V çıkışından; RESET 10k + 2,2 µF ile 2,8 V'a; yazılım ≥50 ms bekler (yazılım ajanının 30 ms'si bu RC ile yetmez).
8. **Pil tepe akımı.** P25'in 632 mA'i pilden 0,63–0,77 A demektir; seçilen pilin sürekli sınırı 0,43 A.
9. **Yer:** modül kartta 19,5 mm değil ≈20,3 mm boy, ≈19,5 mm en ister.

## 2. İddia iddia

| No | Karar | Kendi okumam | Düzeltme / koşul |
|---|---|---|---|
| P1 | doğrulandı | W tablo 3-1 s.11–12 ile şekil 3-1 s.10 ayrı ayrı; `XiaoS3Board.h` 20–23 aynı | – |
| P2 | doğrulandı | W tablosunda 36 GPIO; 36 − 18 − 3 = 15. S s.26 | Okuma ışığı sayılmamış. Işık + ivme kesmesi + iki UART pedi = 16 > 15. Sığan yol: motor izni yok (DRV2605L EN 3V3'te, bekleme I2C'den), DIN = 43, ivme kesmesi = 3. Yedek 0 |
| P3 | doğrulandı | W s.12 dipnot b; H s.4, tablo 5 s.10 | – |
| P4 | doğrulandı | W s.4 not 7, s.12 dipnot c; S s.17–18; H s.15 | – |
| P5 | doğrulandı | W tablo 4-2, 4-3 s.14; H s.14–15 | – |
| P6 | doğrulandı | W s.39, tablo 4-5 s.16; S tablo 3-5 s.35 | GPIO3'ün iç çekmesi yok (S s.34): izin hattı olursa dış 100k aşağı çekme şart |
| P7 | doğrulandı | S tablo 2-2 s.18–19 ve dipnot 2; H tablo 10 s.17 | GPIO18 kameranın veri hattı: kapalı kameraya 60 µs 3,3 V gider, 330 Ω orada da gerekir |
| P8 | doğrulandı | S s.17; W s.15, s.27 | – |
| P9 | doğrulandı | 10k‖100k ile 0,555 V (hesap); MAX s.7: B0 0,08/0,16/0,355 V | 44'te kapalı tutmak ≤1 kΩ ister (0,071 V). Doğrudan yüksek = yalnız SOL kanal |
| P10 | doğrulandı | H s.18, kural "ADC işlevi kullanılıyorsa" diye başlıyor | Yalnız ADC okunan bacaklar için; araştırmacının okuması doğru |
| P11 | doğrulandı | 2,8 V→1,400; 4,0 V→2,000; 220k/100k 4,2 V→1,31 V, 13,1 µA | Çarpan 3,2. ATTEN 6 dB: ±10 mV × 3,2 = ±32 mV; 12 dB kalırsa ±160 mV |
| P12 | doğrulandı | H s.15; S tablo 2-1; IDF v5.5 sleep_modes.rst | IDF iç çekmeyi HOLD ile koruyabiliyor; dış çekme zorunlu değil, güvenli seçim |
| P13 | doğrulandı | H tablo 12 s.19 | **Etkisi yanlış**, bölüm 1 madde 2. W s.14: ortak indirme kipi USB-OTG'yi de içeriyor |
| P14 | doğrulandı | H şekil 24 s.30; W şekil 10-1 s.42 | Metin "kenara yakın" diyor; "köşe" şekilden |
| P15 | doğrulandı | H şekil 26 s.31, metin s.30 | Şekil 26 antenin taşamadığı durum içindir |
| P16 | doğrulandı | FCC belgesi, 21.01.2022 | – |
| P17 | doğrulandı | W s.10, s.42–43 | 19,5 mm yalnız gövde. Pedler alttan 0,5 mm taşar, yanlardan toplam 19,0 mm tutar |
| P18 | doğrulandı | Grafik: ≈−6,2 / −10,1 / −14,4 dB | −6 dB yalnız ≈1,3 dB uyumsuzluk kaybıdır; ışıma verimini göstermez. "1U çözüm değil" sonucunu tek başına kanıtlamaz |
| P19 | **çürütüldü (kısmen)** | 40 ped tam uyuyor. Isı pedi uymuyor: belge 9 ayrı 0,9 mm kare (3,7 × 3,7), KiCad tek parça 3,9 × 3,9 mm bakır + 9 macun açıklığı. Araştırmacının betiği de yalnız 1–40'a bakıyor | Ayak izi yine kullanılabilir. Yasak bölge 48 × 21, bütün katmanlar; kart kenarı y = −6,75'e konursa tümüyle dışarıda |
| P20 | doğrulandı | W s.47–48; MSM261D3526H1CPM s.11 | MAX s.4 reflow üst sınırı 230 °C yazıyor (Rev 7 ve 8); modül 235–250 °C istiyor. Belgeler çelişiyor |
| P21 | doğrulandı | W s.27, s.41; H s.5 | – |
| P22 | doğrulandı | H s.22 | Kural çip içindir. 0,5 oz iç katmanda 0,635 mm yalnız ≈0,52 A (IPC-2221, 10 °C). Pil, SYS, yükselteç daha geniş |
| P23 | doğrulandı | H s.8–9; W s.41 | Modülün içinde EN çekmesi takılı değil (W s.39, R1 "NC"): dış direnç şart |
| P24 | doğrulandı | Kconfig.power; yerel sdkconfig LVL_SEL_7 | – |
| P25 | doğrulandı | W tablo 6-4 s.28 | 632 mA yükselteci, motoru, ışığı saymıyor (bölüm 3 madde 3) |
| P26 | doğrulandı | W s.29–30 | s.29: PSRAM'li modülde daha yüksek olabilir |
| P27 | doğrulandı | H s.19, s.30 | – |
| P28 | doğrulandı | H s.35–36 | – |
| P29 | doğrulandı | OVN s.16; OV2640 notu 1.04 s.14; H'de DVP/PDM/I2S kuralı yok | – |
| P30 | doğrulandı | S s.52; OV tablo 8-5; OV3 tablo 8-4; sürücü yorumları "10MHz PCLK" | – |
| P31 | doğrulandı | OV ve OV3 tablo 8-3 (1,62 V, 25 pF); W s.27 | Pay toleransla biter: DOVDD −%2 → −5 mV, 3V3 +%2 → −5 mV, ikisi → −55 mV. 2,9 V ±%2 en kötü +33 mV |
| P32 | doğrulandı | OV §2.7; OV3 §2.4; OVN s.7, 12–13 | OVN s.13: üçü aynı anda da açılıp kapanabilir. Sıra yalnız ayrı veriliyorsa |
| P33 | doğrulandı | OV ve OV3 tablo 8-1; OVN s.6 | Sürücü iç çekmeleri 3,3 V'a açıyor: kapalı kamerada hat başına ≈66 µA kaçak (hesap). Uykuda kapatılmalı |
| P34 | doğrulandı | Seeed MJY5OAF çizimi; Waveshare V1 ve Rev1.1 | Verilen adresteki dosya V1 (28.02.2026). Gerçek Rev1.1 (24.09.2026) 24→GND direncini **takmıyor (NC)**; kamera ajanının yerel kopyasından okundu |
| P35 | doğrulandı | OV tablo 8-3: 30+98+9 = 137, 40+125+12 = 177; OV3 28+64+6 = 98; OV §3.3 | – |
| P36 | doğrulandı | IDF v5.5 I2S sayfası, soc_caps.h | – |
| P37 | doğrulandı | IM66D132H s.9, 13; MSM261D3526H1CPM s.13; SD18OB261 s.16 | Seçilen MSM261DHP006 başka devre istiyor: 0,1 µF + **VDD'ye seri** 100 Ω + TVS (DS-042 s.13) |
| P38 | doğrulandı | MAX s.33, s.7 (92/100/108 kΩ) | – |
| P39 | doğrulandı | H s.20 | L3'te birkaç işaret hattına izin var |
| P40 | doğrulandı | Kendi betiğim: 17 → 0 | Yalnız 24 solda. 1 solda ise 74 → 91; o yön için sıfır çaprazlı harita bölüm 4'te |
| P41 | doğrulandı | W s.26; H s.19 | – |
| P42 | doğrulandı | W s.3 | – |

## 3. Eksikler

1. **Üç ajan üç ayrı bacak dağılımı yazdı.** İşlemci: SD=21, BCLK=45, LRCLK=46, DIN=0. Parça: DIN=43, SD=44, BCLK=21, LRCLK=7. Yazılım: BCLK=7, DIN=43, LRCLK=45, SD=46, kamera beslemesi=21, ivme=3. Tek tablo seçilmeden şema çizilmemeli. Yazılımınki P2, P7, P8, P9 ile çelişmiyor; ajan taslağın derlendiğini yazıyor, ben derlemedim.
2. **1,5 V regülatörü ısı sınırında.** OV5640 en çok 125 mA: 3,3→1,5 V'ta 0,225 W; ME6211 SOT-23 sınırı 0,25 W. 2,8 V'tan beslenirse 0,16 W, ama AVDD'ye gürültü biner (OVN s.17 AVDD için ayrı regülatör diyor).
3. **Pil:** 632 mA (3,3 V) + yükselteç 0,93 W (MAX s.5, 3,7 V, 8 Ω) + ışık 60 mA ≈ 0,96 A pilden (hesap, %90 verim varsayımı). LP503030JU sürekli 0,43 A, koruma 1,0 A'den sonra atabilir: saat kapanabilir. Wi-Fi gönderme, kamera, ses ve motor üst üste bindirilmemeli ya da pil değişmeli.
4. **Antenin taşması dizgide sorun olabilir.** JLCPCB koşulları gövde–kenar ≥2,5 mm ve ray istiyor (madde 2.3, 5.5). Taşan modülü hiçbir sayfası anlatmıyor. Sorulmalı (ekip).
5. USB çifti (ped 13/14) kamera demetinin 4 hattını keser; I2S'in BCLK/LRCLK'i de. P40 bunları saymıyor. L4 geçişleri baştan planlanmalı.
6. RESET ≥6 ms sonra yükselmeli (OVN s.13). 10k + 100 nF: 0,4–1,2 ms. 10k + 2,2 µF: 7,8–26,5 ms (0,3 ve 0,7 × DOVDD eşiğiyle, hesap).
7. PWDN kullanılmıyorsa GND'ye, RESET DOVDD'ye (OVN s.3). İkisi için de bacak yok.
8. Supertek modülü DVDD için 1,8 V yazıyor; algılayıcının sınırı 1,575 V.
9. AF modülünde temas ≈2,5 mm, AFC07 ≥3,0 mm istiyor (parça ajanının notu). Numuneyle denenmeli.
10. TX0/RX0 pedleri (37/36) antene yakın; H s.28 UART ve USB hatlarını antenden uzak istiyor. Pedler alta taşınmalı.
11. OV5640 kararlı görüntü 0–50 °C, çalışma en çok 70 °C (kavşak). Kapalı kutuda ölçülmeli.
12. Kamera kapanırken: önce XCLK düşük, sonra iç çekmeler kapalı, odak beslemesi de kesik.

## 4. 1 numaralı uç soldaysa sıfır çaprazlı harita (hesap, denenmedi)

SDA 15, SCL 16, VSYNC 17, HREF 18, D7 10, XCLK 11, D6 12, D5 13, PCLK 14, D4 47, D0 48, D3 38, D1 39, D2 40. USB ve I2S sayılmadı. Bu haritada GPIO40'ın sürdüğü uç D2 olur; 330 Ω yine gerekir.

## 5. Okunamayanlar

- MAX98357'nin güncel sürümü: analog.com cevap vermedi. 230 °C yalnız Rev 7 ve Rev 8'den.
- P13'te bacakların her indirme açılışında mı, yalnız USB-OTG kullanılırken mi sürüldüğü metinden kesin çıkmıyor.
- 2,9 V'luk uygun regülatör aranmadı.

Betiklerim: `curutme/kod/ped.py` (ayak izi yolu verilerek çalışır), `curutme/kod/hesap.py`.
