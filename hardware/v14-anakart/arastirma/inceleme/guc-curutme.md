# Güç bulgularını çürütme denemesi (GUC-1, GUC-2, GUC-3)

25 Aralık 2026. Belgeleri kendim açtım, hesabı kendi betiklerimle yaptım (`guc_curutme_is/betik/`). `guc.md` ve `guc_calisma/hesap.txt` dosyalarını en son okudum. Kart yok; hiçbir şey ölçülmedi. Sayfa numaraları PDF sayfasıdır.

`design.json` 09:55'te yenilendi: C4 artık 22 µF (C59461), TH1 artık ERTJ0ER103H (C236281). Yani GUC-1'in tamamı ve GUC-3'ün 1. maddesi işlenmiş durumda.

| Bulgu | Karar |
|---|---|
| GUC-1 | kısmen: sayılar ve düzeltme doğru, önemi abartılı |
| GUC-2 | kısmen: pil sınırı doğru, "saat kapanır" bugünkü 13 dBm'de çıkmıyor |
| GUC-3 | doğru: ama düzeltme bugünkü sayfa notuyla boşa gidebilir |

## GUC-1 (C4)

**Tutan yanlar**
- TPS63802 girişte en az 4 µF etkin sığa ister (SLVSEU9D s.5). Kondansatör VIN ve PGND'ye olabildiğince yakın olmalı, sığa "sınırsız" artırılabilir (s.19).
- Samsung eğrisini kendi betiğimle yeniden okudum (tipik, 25 °C). CL10A106KP8NNN: 3,7 V'ta 3,94, 4,2 V'ta 3,46, 5 V'ta 2,83 µF. Bulguyla aynı.
- CL10A226MQ8NRN: 4,2 V'ta 7,69, 5 V'ta 6,35 µF. %20 toleransla 6,15 ve 5,08 µF. Şart sağlanıyor.
- OUT en çok 5,6 V (SLUS810N s.12), parça 6,3 V. OUT'ta 4,7–47 µF isteniyor (s.8); yeni toplam 42,1 µF anma.

**Abartılı yan**
- Eksik kalan yalnız C4'ün kendisi. VSYS hattının tamamında C3 ve C40 ile 4,2 V'ta 10,4, 5 V'ta 8,5 µF etkin sığa vardı. Bunlar U3'e 13–15 mm uzakta.
- TI'ın kendi listesi de 10 µF 0603 parçalar öneriyor (s.19, çizelge 10-4). TI'ın deneme kartında aynı boyda 10 µF var, ama yanında 150 µF'lık bir kondansatör de var (SLVUBH9B s.8–9).
- Giriş dalgalanması hesabım: 5 V, 0,72 A, 2,83 µF ile 36 mV. TI'ın izin verdiği uç durumda (4 µF, 2 A) 70 mV. Yani arıza değil, pay kaybı.

**Yan etki**
- VSYS'te yalnız ≈5 µF anma payı kaldı (47 − 42,1). GPS ya da nabız parçası VSYS'e bağlanırsa kondansatörü bu paya sığmalı. 3V3'e konan kondansatör bu sayıya girmez.

## GUC-2 (tepe akım)

**Tutan yanlar**
- Pil en çok 430 mA; koruma 1,0–2,6 A; darbe sınırı yazmıyor (Jauch LP503030JU s.2).
- Wi-Fi 355 mA @20,5 dBm (WROOM-1 v1.8 s.28). Kamera en çok 177 mA, odak 100 mA.
- Hesabım (3,24 V, verim %92 varsayım, işlemci 50 mA): kamera + Wi-Fi 0,49–0,62 A, odakla 0,57–0,73 A. Bulguyla aynı.
- Kamera ve Wi-Fi gerçekten üst üste biniyor: `PocCamera.cpp` sürekli çekim kipinde, kare gönderilirken kamera çalışmaya devam ediyor.
- Koruma keserse 320 kΩ'luk R8+R9 yüzünden DW01 tipi yonga açılmaz (DW01-G s.8). İstasyonda BQ24075 korumayı kapatmayı dener (SLUS810N s.27).

**Abartılı yan**
- 0,9–1,1 A yalnız tam güçte (20,5 dBm) ve her şey aynı anda çalışırken çıkıyor. Bugünkü yazılım 13 dBm kullanıyor (`RehberPoc.ino:266` ve `:347`).
- 13 dBm'in Wi-Fi akımı belgede yok. BLE satırlarından ara değerle ≈235 mA kestirdim. Bununla:

| 13 dBm (kestirim) | 4,2 V | 3,7 V | 3,3 V |
|---|---|---|---|
| kamera + Wi-Fi | 0,39 A | 0,44 A | 0,49 A |
| hepsi, odak dahil | 0,75 A | 0,85 A | 0,96 A |

- Yani 13 dBm'de pilin 0,43 A sınırı ≈3,7 V'un altında aşılıyor, ama korumanın en düşük sınırına (1,0 A) varılmıyor.
- "Kartta akımı sınırlayan bir şey yok" tam doğru değil: BQ24075, pil ile OUT arası 250 mV'u geçince OUT'u keser ve yeniden dener (s.12, s.24). Ama bu ≈2,5–5 A'e denk gelir; burada işe yaramaz.

**Düzeltmenin daha iyisi**
- Kamerayı CAM_EN ile kapatmak her karede yeniden kurulum ve ışık ayarı ister (OV3660'ta daha önce 0,4–1,4 s ölçüldü).
- Kısa gönderimde algılayıcıyı yazılımla uyutmak yeter: 0x3008 yazmacının 6. biti. Yazmaçlar korunur (OV3660 s.28, s.36; OV5640 s.31, s.83). v14'te PWDN bacağı GND'de, o yüzden yol yazmaçtır.
- CAM_EN ile kapatma uzun boşta kalmalara kalsın.
- Şema değişmez.

## GUC-3 (şarj sıcaklığı)

**Tutan yanlar**
- Pil 0–15 °C'de en çok 0,2C, 15–45 °C'de en çok 1C (Jauch s.2). R4 = 4,7k ile şarj 170–207 mA, yani 0,38–0,46C (SLUS810N s.13).
- CE ve EN2 GND'de. EN1 = EN2 = 0 girişi 90–100 mA ile sınırlar (s.9, s.12).
- Pencere dirençle daraltılamaz, yalnız genişler (s.30). Yani tek yol daha yüksek B'li NTC.
- Kesme sıcaklığı hesabım (parantez: parça ve yonga toleransı):

| TH1 | sıcakta durur | soğukta durur |
|---|---|---|
| B 3380 (önceki) | 51 °C (47–56) | 0 °C (−3…+2) |
| B 3900 | 47,5 °C (43–53) | 3 °C (0–6) |
| ERTJ0ER103H (şimdiki) | 45,5 °C (41–50) | 5 °C (2–7) |

**Eksik ve yanlış yanlar**
1. **Pilin kendi NTC'si var ve B'si 3435** (Jauch s.2). Bulgu bunu yazmıyor. Şemadaki not hâlâ "Üç telli pilin sarı teli (NTC) takılırsa TH1 sökülür" diyor (`v14_schematic.py:41`). Bu yapılırsa sınırlar 51 / 0,5 °C'ye döner ve düzeltme boşa gider. İkisi birlikte kalırsa sıcakta 30 °C'de durur, soğukta −12 °C'ye kadar şarj eder.
   Doğrusu: **sarı tel bağlanmaz, TH1 kalır.** Not ve J2'nin açıklaması buna göre değişmeli.
   **26 Aralık 2026'da değişti:** TH1 kartı ölçer, pili değil. Artık TH1 boş kalır, pile yapıştırılan ayrı bir 10k NTC (ERTJ0ER103H, iki telle) J2'nin orta pediyle eksisine bağlanır. Pilin sarı teli yine bağlanmaz ([README](../../README.md#tel-tablosu)).
2. **"GPIO7" yazılmamalı, "DOCK bacağı" denmeli.** `pinmap.json`'da DOCK = GPIO7, ama aday yerleşimde DOCK = GPIO1, GPIO7 = DUR tuşu. Yazılım yanlış bacağı düşük sürerse DUR basılı görünür ve saat 6–9 s'de sıfırlanır.
3. DOCK düşük sürülürken yazılım istasyondan ayrılmayı göremez; DOCK aynı zamanda uyandırma kaynağı. Arada kısa süre bırakılıp okunmalı. Sıfırlanınca kart kendiliğinden 500 mA kipine döner.
4. TH1 pilin üstünde ama kartın üst yüzünde; pili değil, kartı ölçer. Kart ısınırsa 45 °C'lik parça sıcak odada şarjı erken durdurabilir. Bu sırada /CHG "şarj oluyor" gösterir (s.29). İlk kartta TH1 ile pil arasındaki fark ölçülmeli; fark büyükse B = 3900 daha dengeli.
5. ERTJ0ER103H'ı üretici "NRFND" diye işaretliyor (Panasonic parça sayfası). Birkaç prototip için sorun değil; stok var. Seri üretimde başka parça gerekir.

15 °C kuralı doğru: 100 mA kipinde şarj en çok ≈0,22C, sistem akımı da bundan düşer. Sayaç yavaşlar, süre hatası vermez (s.25).

## Okuyamadığım ve yapmadığım
- Murata'nın gerilim eğrisi: belgede yok, sitesi şart kabul ettiriyor.
- Wi-Fi'ın 13 dBm akımı, pilin iç direnci ve koruma yongasının adı: belgelerde yok.
- %92 verim, 80 mA motor ve kart ısınması: varsayım.
- Sertec 503030'un (26 Aralık'ta seçilen aday pil) sınırları: yayımlanmamış.
