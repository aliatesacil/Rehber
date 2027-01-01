# v14'ün ucuz sürümü: beş saat birlikte yapılırsa ≈9.800 TL

**Durum (26 Aralık 2026): hesap ve çizim.** Hiçbir şey sipariş edilmedi, basılmadı, ölçülmedi. Bu sürüm için teklif alınmadı; dosyaları hiçbir siteye yüklenmedi. Seçim ekibindir: [bugünkü v14](../README.md) yerinde duruyor.

**10.000 TL'nin altına yalnız şu üç koşul birlikteyken iniliyor:** beş saat birlikte yapılır (toplam ≈48.800 TL), montajı ekip yapar, konum alıcısı ve nabız ölçer çıkar. Hesabın aralığı 8.800–12.100 TL'dir; söz değildir.

## Fiyat nasıl iniyor?

| Adım (üst üste) | Saat başına | Fark |
|---|---|---|
| Bugünkü v14 | ≈16.000 TL | |
| Montajı ekip yapar | ≈13.600 TL | Ücretli lehim ve montaj yok; işi ve hata riskini ekip üstlenir |
| Sarf malzemesi beş saate bir paket alınır | ≈12.800 TL | Saatte fark yok |
| Konum alıcısı çıkar | ≈11.700 TL | "Neredeyim?" yok, acil çağrı konumsuz |
| Nabız ölçer çıkar | ≈9.800 TL | "Nabzımı ölç" yok |
| İki parça çeşidi birleştirilir | ≈9.800 TL (−56 TL) | Kullanıcı için fark yok |

Geri eklemek (ucuz sürümün üstüne): konum **+1.500 TL**, nabız **+1.900 TL**. İkisi de kalırsa ≈12.800 TL.
İki saat yapılırsa ≈15.700 TL, tek saat ≈26.500 TL. **Tek saat gerekiyorsa [v13](../../v13-modullu/README.md) daha ucuzdur** (10.210–14.851 TL).

## Ne değişiyor?

| Konu | Bugünkü v14 | Ucuz sürüm |
|---|---|---|
| "Neredeyim?" | Konumu arar, söyler | "Konumunu bilmiyorum" der |
| **Acil çağrı** | Konum bulunursa eklenir | **Konumsuz gider** |
| Nabız | Sorulunca ölçer | "Bu bileklikte nabız ölçer yok" der |
| Wi-Fi yokken saat ayarı | Uydudan da alabilir | Yalnız Wi-Fi'den |
| Arka kapak | Saydam nabız penceresi var | Düz: su girebilecek bir yer eksik, deriye değen 0,7 mm'lik çıkıntı yok |
| Elle lehim | Kartın altında alıcı, nabız kartının dört teli | İkisi de yok |
| Montaj | Ücretli | Ekip |
| Sonradan ekleme | | Konum ve nabız bu kartlara elle takılamaz, yeni kart ister |
| Dizilen parça / çeşit | 96 / 46 | 77 / 32 |

**Aynı kalanlar:** eğik kamera ve otomatik odak, mikrofon, hoparlör, titreşim, düşme algılama, iki tuş, pil, istasyon, üst kabuk, yazılım. Ana kartın bakır çizimi de aynıdır; yalnız bazı yerleri boş kalır, bu yüzden yeniden yol çizmek gerekmez.

## Süre

| | Bugünkü sıra | Hızlı sıra |
|---|---|---|
| Kasa | Yurt dışında basılır, denenir: 28–40 gün | Yerelde basılır, denenir: 3–7 gün (tahmin) |
| Kart ve kamera | Kasadan sonra: 21–28 gün | Aynı gün istenir: 21–28 gün |
| Montaj (tahmin) | 7–10 gün | 4–7 gün |
| **Toplam** | **56–78 gün** | **28–42 gün** |

- Süreyi en çok **kasayı yerelde bastırmak** kısaltır. Bu, bugünkü v14 için de geçerlidir.
- Satıcı dizili karta 20–25 gün diyor. Kameranın 3–4 haftası uzun kablolu eşinin süresidir; 21 mm'lik modülünki satıcıya sorulmalı.
- **4 Ocak 2027'ye hiçbir yolla yetişmez.** Yarışmaya sunulan saat v13'tür.

## Fiyatı bozabilecekler

- **Satıcı payı tahmindir.** JLC'nin birim fiyatları okundu, Türkiye'deki satıcının eklediği okunmadı.
- **Kamera:** hesapta 1.484 TL var. Beş kamera Çin'den ayrı kuryeyle gelirse saat başına ≈+300 TL, gümrük müşaviri istenirse ≈+1.300 TL eklenir. O zaman 10.000 TL aşılır.
- **Yedek kart yok:** beş karttan biri çalışmazsa dört saat çıkar.

## Bakılıp bırakılanlar

| Yol | Neden olmadı |
|---|---|
| Ucuz kamera (OV2640, 240–600 TL) | Odağı sabit, [60 cm'den yakını net değil](https://docs.deneyapkart.org/en/Moduls/Deneyap-Camera/Technical-Specifications): kutu ve ilaç yazısı okunmaz |
| Hazır nabız modülü ([MAX30102, 118 TL](https://www.direnc.net/arduino-kalp-hizi-nabiz-sensoru-max30102)) | Fotoğraftan ≈18 × 14 mm; kasada boş yer 13,4 × 12,3 mm |
| Altın kaplama yerine kalay | Saat başına ≈290 TL ucuz; 0,5 mm aralıklı uçlarda lehim hatası riski |
| Kartı doğrudan Çin'den almak | Beş kart ≈5.000 TL daha pahalı (gümrüğün sabit gideri); kamera yine 3–4 hafta sürdüğü için saat erken bitmez |
| Daha ucuz konum alıcısı (ATGM336H) | Aynı yere oturmaz, uykusu ve yazılımı farklı |

## Dosyalar

[uretim/](uretim/): `kart-gerber.zip` (70 × 70 mm panel, **tek tasarım**), `parca-listesi.csv`, `parca-konumlari.csv`, `baski-stl.zip`, `kesim.dxf`. Sipariş ayarları [bugünkü v14'ünkiyle](../uretim/SIPARIS.md) aynıdır; farklar:

- Röntgen yalnız U1, U2, U3, U4, U7, U9 ve MK1 içindir. Alıcı (U10) alınmaz. Isı pedlerindeki maske kapakları ve sipariş notu burada da geçerlidir; pile yapışan telli NTC de takılır. J9'un çerçevesi basılır ama oraya tel gelmez.
- Boş yerler bilerek boştur: U10, U11, FL1, D2, J8, L2, C50–C53, R50, R53, F1, Q3, TH1. Fabrika sorarsa "takılmayacak" denir.
- `kesim.dxf`'teki nabız penceresi ve bakır şerit kesilmez. [Takma sırasında](../README.md#kasa) anten şeridi ve nabız adımları atlanır.
- Kapak [kapak.scad](kapak.scad), denetimi [kapak.json](kapak.json): kapalı tek gövde, en ince yer 0,8 mm, parçalarla iç içe geçme yok.

Hesap [hesap.json](hesap.json), betik `scripts/hardware/v14_ekonomik.py`:

```bash
.tools/placement-python/bin/python scripts/hardware/v14_ekonomik.py --check
```
