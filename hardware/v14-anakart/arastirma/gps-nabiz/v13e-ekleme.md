# Modüllü saate (v13) GPS ve nabız eklemek: karar özeti

25 Aralık 2026. Hesap, belge ve mağaza sayfası okumasıdır. **Hiçbir parça alınmadı, hiçbir şey ölçülmedi.** Kaynaklar (K1…K24), bütün aday satırları ve hesaplar `veriler.json` içinde. Üç dizilimin resmi: `img/dizme_son.png`.

## Öneri

1. **GPS'i v13'e koymayın.** Konumu çevredeki Wi-Fi noktalarından (ya da yanındaysa telefondan) alın. GPS, v14 kartının işi.
2. **Nabız istenirse konabilir** (MAX30102 kartı, 118 TL), ama önce masada denenmeli. Asıl kazancı "takılı mı" ve cilt sıcaklığı bilgisidir. Nabız sayısı "deneme" diye sunulmalı, sağlık iddiası yapılmamalı.
3. **Önce v13'ün iki mevcut sorunu çözülmeli.** GPS ve nabızla ilgileri yok; hemen aşağıda.

| | Bugünkü v13 | + nabız | + GPS (L86) | İkisi |
|---|---|---|---|---|
| Dış ölçü, mm (en × kalınlık; boy 59,4) | 40,0 × 13,4 | **44,1** × 13,4 ya da 40,0 × **16,0** | 40,0 × **17,2** | **44,0 × 17,2** |
| Üreticinin istediği 3 mm anten payıyla | – | – | 40,0 × 19,7 | 44,0 × 18,7 |
| Beklenen … en çok, TL | 10.012 … 14.942 | 10.698 … **16.141** | 11.078 … **16.493** | 11.770 … **17.699** |
| Seeed'in en az sepeti sayılırsa, TL | 14.632 … 19.270 | 15.318 … 20.469 | 15.699 … 20.821 | 16.390 … 22.028 |
| Pil, saat (beklenen / kötü) | 113 / 49 | 109 / 47 | 103 / 41 | 100 / 39 |
| Yeni bacak | – | 0 | 2 | 2 |
| Su açıklığı | 8 | 9 | 8 | 9 |

Pil satırı: günde 5 nabız ölçümü, günde 10 konum, yalnız istenince. **26 Aralık notu:** bu satır arada derin uyku varsayar; yazılımda o kip yok. v13'ün bugünkü hesabı ≈20 / 4,9 saat ([v13](../../../v13-modullu/README.md#pil-ve-günlük-şarj)); öbür sütunlar yeniden hesaplanmadı.

## Önce: v13'te bulduğum iki sorun

**A. Saat kendini hep istasyonda sanacak.** XIAO Sense kartında GPIO8 ve GPIO9, 4,7 kΩ ile 3,3 V'a çekili; bunları bağlayan J3 köprüsü fabrikada kapalı (K5, K6, K7). v13 istasyonu GPIO8'den algılıyor. Boşta 2,99 V okunur (hesap); "istasyonda" sınırı 2,475 V (K8). Koddaki sonucu (K21): **düşme algılama kapalı kalır, saat hiç uyumaz (pil 113 yerine en çok ≈8,5 saat, hesap), pil azaldı uyarısı gelmez.** Çare: J3'ü beyaz çizgiden kesmek. Kartta denenmedi.

**B. XIAO tek başına sipariş edilemiyor görünüyor.** Stokta olduğu tek yer Seeed Türkiye; sayfasında "minimum sipariş 100 $ + KDV" yazıyor (K14). Bu ≈6.190 TL eder (hesap), XIAO 2.340 TL. `maliyet.json` bunu bilmiyor. Mağazaya sorulmadı, sepette denenmedi. Teslim 3–4 hafta: bugün sipariş edilse 15–22 Ocak'ta, yani 4 Ocak başvurusundan sonra gelir.

## a) Bacaklar

- Boş tek bacak **GPIO3**. Açılış bacağıdır ama varsayılan ayarda yok sayılır (K8, s. 35); Sense kartında bağlı değildir (K5).
- **Nabız yeni bacak istemez:** hareket sensörünün I²C hattına girer (0x57; hareket sensörü 0x68).
- **GPS en az 2 bacak ister:** veri GPIO3'e, güç anahtarı bir başkasına. İkincisi için iki tuş dirençlerle tek bacağa iner, GPIO2 boşalır. Seviyeler kâğıtta ayrılıyor (0,58 / 0,30 / ikisi birden 0,21 V). Ama SOS iki tuşla veriliyor: uyanma ve iki tuş baştan denenmeli.
- **Nabız kartı düzeltilmeden bağlanmamalı.** Ucuz kartlarda I²C dirençleri 1,8 V'a bağlı (K13); satılan kartın fotoğrafı aynı düzende. Hat 2,28–2,82 V'a iner (hesap), sınır 2,475 V: hareket sensörü, yani düşme algılama da susabilir. Üç direnç sökülür, 1,8 V hattı ölçülür.

## b) Yer

Projenin kutuları ve kurallarıyla kesin arama yapıldı: bu kurallarla daha küçüğü yok. Sonuçlar projenin kutu, su ve istasyon denetleyicilerinden hatasız geçti. Kablo ve kasa çizimi hesapta yok; kasa zaten henüz çizilmedi.

- **v13 dolu.** 12 × 10 × 1 mm'lik bir nabız kartı bile saati 1,0 mm kalınlaştırır (ya da 4,1 mm genişletir). Satılan kart mağazanın yazdığı gibi 12,7 × 12,7 mm çıksa da nabız sonucu değişmez.
- **Nabız deriye şöyle değer:** kart tabana gömülür, algılayıcı aşağı bakar. Önünde 1 mm şeffaf pencere, çevresinde siyah ışık engeli olur; pencere deriye 1 mm kabarır. İstasyonun sırt kılavuzuna yuva açılır. Tek parça kayış saatin altından geçerse pencereyi kapatır; iki parçalı kayış gerekir.
- **GPS'in yeri kötü:** pile ve hoparlöre 0,3 mm, Wi-Fi anteninin duvarına 1,9 mm. Üretici yüksek metalden 10 mm, kart kenarından 5 mm, 30 × 30 mm boş toprak düzlemi ve uzakta duran bir Wi-Fi istiyor (K9, s. 31–33). Bu gövdede sağlanamıyor. Uydu görüp görmeyeceği hesapla söylenemez.
- 18,1 mm'den kalın kasada kamera çıkıntısı kaybolur; kamera da yükselmeli.

## c) Mağazalar (25 Aralık'ta okundu, KDV dahil)

| Parça | Mağaza | TL | Stok | Ölçü, mm | v13'te |
|---|---|---:|---:|---|---|
| **MAX30102 kartı** (DSTK6587) | [Direnc.net](https://www.direnc.net/arduino-kalp-hizi-nabiz-sensoru-max30102) | 117,99 | 219 | ≈18 × 14 (fotoğraftan tahmin; sayfa 12,7 × 12,7 diyor) | okunan mağazalarda yerli stoktaki tek MAX30102 |
| **Quectel L86-M33** (anteni içinde) | [Robotistan](https://www.robotistan.com/quectel-l86-antenli-gnss-modul) | 588,46 | 18 | 18,4 × 18,4 × 6,95; 7,6 g | anteni içinde, yerli stokta olanların en küçüğü |
| L80RE-M37 (anteni içinde) | e-komponent | 841,54 | yurt dışı, 7–10 iş günü | 16 × 16 × 6,45 | saat 16,7 kalın |
| L76K (XIAO için) | Seeed Türkiye | 1.349,45 | 3–4 hafta | 21 × 18 + ayrı anten | saat 20,7 kalın |
| GY-NEO6MV2 | Robotistan | 253,45 | 1.269 | 35 × 25 + anten 25 × 25 | saat 22,5 kalın |
| GP-02 kartı | Robotistan | 483,07 | 8 | 40 × 20 + ayrı anten | saat 24,9 kalın |

MAX30100 kartları 80–126 TL ve bol, ama yazılımımız MAX30102 için yazıldı. XIAO Sense: Robotistan, Motorobit, SAMM ve e-komponent'te tükenmiş.

## d) Para (KDV, kargo, işçilik ve %20 beklenmedik gider dahil)

- **"En çok" değer her seçenekte 15.000 TL'yi aşıyor.** Bugün 58 TL pay var; nabız kartı tek başına 177 TL, L86 883 TL.
- **Beklenen değer aşmıyor**, ama Seeed'in en az sepeti sayılırsa her eklemede o da aşıyor. Aşıran kalem sepet farkı: 4.620 TL.
- **Nabızla sınırın altında kalmanın iki yolu:** XIAO'yu Robotistan fiyatıyla almak (1.410,93 TL, bugün stok 0): 9.466 … **14.918 TL**. Ya da işçilik teklifinin 2.949 TL'yi geçmemesi (hesapta en çok 3.900; Seeed sepeti sayılmadan).
- GPS'le aynı XIAO fiyatında bile en çok 15.269, ikisiyle 16.476 TL.
- İşçilik (her ek için 200–400 TL), büyüyen gövde ve pencere bedeli tahmindir; teklif alınmadı.

## e) Su ve pil

- **Su:** GPS yeni delik açmaz. Nabız, terin ve sürtünmenin geldiği yüzde dokuzuncu açıklığı açar. Hesapla sorun yok (pencere 0,006 mm çöker); hedef IPX7'dir (su); deneyi yapılmadı, toz deneyi planda yok. Pencere su deneyine girmeli.
- **Pil (hesap):** bir konum 0,7–3,0 mAh, bir nabız ölçümü 0,6–1,3 mAh. GPS hep açık: ≈5 saat; günde 1 saat açık: 61 saat. Nabız kesintisiz: 48 saat. "Takılı mı" sürekli: 55 saat; kol hareketi zaten açıksa neredeyse bedava (35 → 34 saat).

## f) Neden GPS değil de ağ

- Saatte hücresel yok: GPS'in bulduğu konum da yalnız Wi-Fi varken sunucuya gider. Telefon yanındaysa onun kendi konumu zaten var.
- SOS'ta saat zaten çevredeki en çok 8 Wi-Fi noktasını yolluyor; sunucudaki kod hazır ama kapalı (K22). Google, iki ve daha çok noktada yarıçapı tipik ≈20 m veriyor; ayda 10.000 istek ücretsiz (K16). Yer, parça ve pil istemez.
- Eksikleri: faturalı Google hesabı ve anahtarı ile Wi-Fi adreslerinin yurt dışına gitmesi (KVKK metni) **kullanıcı kararıdır.** "Neredeyim?" sorusu bu listeyi henüz kullanmıyor. Wi-Fi noktası olmayan açık arazide konum da olmaz.
- **Yarışma metni:** jüri cevapları ve poster nabzı ve navigasyonu kapsam dışı sayıyor (K23). Nabız eklenirse bu yerler değişmeli. Bilekte harekete karşı yeşil ışık, kartın kullandığı kızılötesinden ≥10 dB daha iyi (K17); doğruluk insanla ölçülmeden söylenemez.

## Nabız eklenecekse sıra

1. J3 kesilir, istasyon algısı masada doğrulanır.
2. Kart alınır: 1,8 V hattı ölçülür, dirençler düzeltilir, iki sensör aynı hatta birlikte denenir.
3. Bilekte sinyal görülürse kasa 44,1 mm enle çizilir. Görülmezse nabız bırakılır; kayıp yalnız kart ve kargo parasıdır.
4. `RehberPoc.ino:1013` v13'te nabız sensörünü kapatıyor; açılır ve yeniden denenir.

## Bilinmeyenler

GPS'in bu gövdede uydu görüp görmeyeceği · Wi-Fi vericisinin GPS'i ne kadar bozduğu · satılan nabız kartının gerçek ölçüsü, regülatörü ve direnç yeri · GY-521'in çekme direnci · bilekte sinyal · işçilik ve baskı teklifi · Seeed'in tek kart satıp satmayacağı · PoC listesindeki MAX30102 ile GPS'in elde olup olmadığı · pil akımlarının hiçbiri ölçülmedi.