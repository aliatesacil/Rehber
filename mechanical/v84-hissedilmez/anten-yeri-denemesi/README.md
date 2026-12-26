# Wi-Fi/BLE antenine gövdede yer var mı? (deneme)

23 Aralık 2026. **Çizim hesabıdır: anten alınmadı, verim ve menzil ölçülmedi.** Ana çizim ([hissedilmez84.scad](../hissedilmez84.scad)) değişmedi; [deneme kartında](../../../hardware/v12-hissedilmez/yerlesim-denemesi/README.md) fişin yanındaki parçalar oynatıldı.

## Kısa cevap

**Kablo artık geçiyor, ama yedi bedenin hepsinde yalnız en küçük antene ulaşıyor; o antenin fişi de `J5`'e uymuyor.**

1. `J5` konnektöründen çıkan kablo, önceki yerleşimde işlemcinin (`U1`) kenarına 0,08 mm giriyordu ve hiçbir yol bulunamıyordu. Konnektör ve uyum devresi oynatıldı; kablo artık `U1`'e 0,32, bobine 0,39 mm uzaktan geçiyor.
2. [G2 kapısının](../../../docs/architecture/FINAL_URUN.md) istediği 3 mm'lik metalsiz bölgeye, bakılan üç antenden yalnız en küçüğü sığıyor. Hazır kablosunun fişi `J5`'e uymuyor; özel kısa kabloyla istenmesi gerekir.
3. 3 mm zaten az: okunan üretici belgeleri 10–20 mm istiyor.

## Antenin yeri

Anten tavanın iç yüzüne yapışık sayıldı; en yakın metale (kart, pil, motor, hoparlör, kamera, tuş kubbesi, yaylı pim) uzaklığı en büyük yapan yer arandı.

| Anten | Boyu (mm) | Metale en çok | 3 mm ölçütü | Üreticinin verimi | Fişi `J5`'e uyar mı |
|---|---|---|---|---|---|
| [Linx/TE ANT-2.4-FPC-SAH50M4](https://cdn.sparkfun.com/assets/9/0/e/a/e/ant-2_4-fpc-sah-ds.pdf) | 12,4 × 8,2 | 2,33 mm | Tutmuyor | %28 | Evet |
| [Molex 2069941100](https://www.farnell.com/cad/3048165.pdf) | 15,4 × 6,4 | 2,64 mm | Tutmuyor | Bulunamadı | Evet |
| [Taoglas FXP75](https://www.taoglas.com/datasheets/FXP75.07.0045B.pdf) | 5,9 × 4,1 | 3,19 mm | Tutuyor | %36 | **Hayır** (MHF I) |

Anten kapağın dış yüzünde olsaydı üçü de 3 mm'yi geçerdi (3,1–4,5 mm), ama kablonun ya da temasın sızdırmaz kapaktan geçmesi gerekirdi.

**Metale yakınlık neden önemli?** Molex'in bir başka anteni için yayımladığı ölçümde verim, karşısında metal yokken %64–70, 5 mm uzakta toprak düzlemi varken %11–24 ([AS-2042810100](https://www.farnell.com/datasheets/2609292.pdf) s. 21; grafikten okundu, 90 × 90 mm toprakla). Aynı belge en az 15 mm öneriyor (s. 18), [Taoglas](https://www.taoglas.com/wp-content/uploads/pdf/APN-11-8-004.C.pdf) 20 mm. **2–3 mm için üretici sayısı bulunamadı;** 5 mm'dekinden kötü olması beklenir. Bilek de verimi düşürür; bu hesapta yok.

## Kablonun yolu

Kablo düz çıkar, bir yay çizer, tavana yükselir. En küçük bükme yarıçapı üreticiden (0,81 mm kablo için 4 mm, 1,13 mm için 5 mm), her yanda 0,1 mm boşluk.

| Durum | Linx (0,81 mm kablo) | Molex (1,13 mm) | Taoglas (0,81 mm) |
|---|---|---|---|
| Önceki yerleşim | 0 / 7 beden | 0 / 7 | 0 / 7 |
| **Bugünkü yerleşim** | 0 / 7: kablo çıkıyor, antenin yerine varamıyor | 3 / 7 (küçük bedenler), metale 1,4–1,6 mm | **7 / 7**, metale 3,1 mm, kablo 8,6 mm |
| `U1`, `L101`, `C110`, `C111` kablonun yanından bütünüyle çekilse | 7 / 7, ama metale 2,0 mm | 3 / 7 | 7 / 7, metale 3,1 mm, kablo 8,6 mm |

- **Önce neden çarpıyordu?** Takılı fişte kablonun ekseni karttan ≈0,65 mm yukarıda, `U1`'in üstü 0,90 mm. Kablo işlemcinin yanından geçmek zorunda ve kenarına giriyordu. Yükseklik [I-PEX 20611 çiziminden](https://www.i-pex.com/sites/default/files/downloads/pdf/2D_MHF_4_PLUG_20611.pdf) ölçeklendi; üretici sayı vermiyor. Aynı çizim, fiş takılıyken kabloyu yukarı ya da aşağı çekmeyi yasaklıyor.
- **Düzeltme:** bu sayfanın ilk sürümü engelin `L101` bobini olduğunu yazıyordu. Yanlıştı. Eski kartta yalnız `L101` çıkarılınca yine yol yok; yalnız `U1` çıkarılınca 1.078 yol var. Ayrı bir yapay zekâ oturumu bu betiği okumadan aynı uzaklıkları buldu.
- **Pay yeter mi?** İlk düzeltmede 0,09–0,12 mm kalmıştı; fişin ≈1° dönük durması kabloyu `U1`'e değdiriyordu. Şimdi 3 mm boyunca ≈6° dönmesi gerekir. Yine de anma ölçüsüdür: 0,05 mm'lik bir dizgi kayması payı 0,3 mm'nin altına indirir. Lehim yüksekliği hesapta yok; `U1`'in bacak pedleri kabloya yandan 0,1 mm yakın.
- **Kablo 3 mm'den sonra dönmeli ya da yükselmeli:** dümdüz giderse 5,6 mm'de `C401`'e değer.
- **Kablo fazla uzun:** hazır antenlerin en kısa kabloları 45–100 mm, gereken 9–21 mm. Fazlasına yer yok; kısa kablo özel istenmeli.

## Seçenekler

| Seçenek | Artısı | Eksisi |
|---|---|---|
| **A. En küçük anten, özel kısa kablo ve MHF4 fiş** (öneri) | 3 mm ölçütünü yedi bedende tutan tek kablolu yol; deneme kartında kablosu 0,3 mm payla geçiyor | Özel sipariş; açıkta bile verim %36; karttaki anten hattı 4,0 → 6,4 mm uzadı |
| **B. Kablosuz:** `J5` yerine karttan tavandaki antene basan yaylı temas | Kablo ve fiş kalkar, kart yerleşimi az değişir. Tavan orada karttan 4,3–4,7 mm yüksekte; [Harwin S7191-45R](https://www.harwin.com/products/S7191-45R) 3,9–4,4 mm'de çalışır, antenlerde kullanıldığını üreticisi yazıyor | Anten `J5`'in üstüne gelmeli: metale uzaklık 1,4 mm. Temasın gövdesi 4,6 × 3,0 mm, `J5`'ten büyük; yeri ölçülmedi. Çıplak uçlu hazır anten bulunamadı |
| **C. Anten kayışta** | Pil ve karttan uzak | Kablo sızdırmaz duvardan geçer, kayış değişince kopar, deriye yakın. Hesaplanmadı |

Hangisi seçilirse seçilsin menzil ancak gerçek kart gövdedeyken ve bilekteyken ölçülerek bilinir. Kart sipariş edilmeden seçim yapılmalı: A kartın yerleşimini, B kartın parçasını değiştirir.

## Bu deneme neyi göstermez

- Işıma hesaplanmadı; yalnız uzaklık ölçüldü. Uzaklık verimin yerine geçmez.
- Kapak mıknatısı, tuş/LED esnek devresi ve teller çizimde olmadığı için sayılmadı; gerçek uzaklık daha az olabilir.
- Kablo yolu düz-yay-düz biçiminde arandı. Daha karmaşık bir kıvrımla öbür iki antene de ulaşılabilir; bakılmadı.
- Hücre boyu 0,1 mm. Parçalar anma ölçüsüyle alındı, dizgi sapması yok.
- Üretici sayıları kendi düzeneklerinde ölçülmüştür (2 mm plastik levha gibi). Stok ve fiyat bakılmadı.

**Sınama:** tavanın altına bilerek metal levha konunca uzaklık 2,33'ten 1,40 mm'ye indi. Önü boşaltılmış fişte 1.124 yol geçiyordu; önüne bilerek duvar konunca hiçbiri geçmedi.

## Dosyalar

| Dosya | İçerik |
|---|---|
| [sonuc.json](sonuc.json) | Yedi bedenin bütün sayıları |
| [v84_antenna_room.py](../../../scripts/mechanical/v84_antenna_room.py) | Ölçüm; `--check` kaydın bugünkü çizime ve karta ait olduğunu denetler |
