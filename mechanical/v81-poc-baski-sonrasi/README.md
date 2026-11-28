# v81 — Baskıdan sonra çıkabilecek hatalara karşı denetim

> **Yeni sürüm: [v82](../v82-poc-dilimlenmis/README.md).** v82'de parçalar PrusaSlicer'la dilimlendi. Dilimleyici yalnız tamburda bir köprü uyarısı verdi; tamburun tabladan uzak ucundaki duvarın altına pah eklenerek giderildi. Ayrıca bütün geçmeleri 37 dakikada denemek için bir deneme tablası eklendi. Öbür parçalar v81 ile aynı.

Tarih: 15 Kasım 2026. Önceki: [v80](../v80-poc-baski-oncesi/README.md) (değiştirilmedi). CAD: [poc81.scad](poc81.scad).
- Kontroller: [check_poc81.py](../../scripts/mechanical/check_poc81.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc81.py](../../scripts/mechanical/print_check_poc81.py) → [print-check.json](print-check.json)
- Parça listesi: [REHBER-PoC-malzeme-listesi.xlsx](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.xlsx)

![v81 taban, arkadan: USB-C deliği, hoparlör ızgarası, güçlendirilmiş kayış kulağı](preview/1-base.png)

**İstek:** Denetimlere devam etmek ve baskıdan sonra çıkabilecek hataları olabildiğince azaltmak.

## 1. v80'in ince yer taraması hatalıydı

v80'deki tarama her 0,2 mm'lik katmanda parçanın kesitini alıyor, sonra kesilen küçük çizgileri uç uca ekleyerek konturları kuruyordu. İki uç birbirini ≈0,003 mm kaçırınca kontur kapanmıyor ve tarama o konturu hiç görmüyordu. Örneğin bazı katmanlarda tabanın dış duvarları kesitte yoktu. Yani v80'in "ince yer yok" sonucu eksikti.

Yeni tarama konturları ağın kendi kenarlarından kuruyor: kesilen her kenara tek nokta düşüyor, konturlar her zaman kapanıyor. İki şeyle kendini denetliyor:
- Her katmanda açık kontur kalmamalı.
- Katman alanlarının toplamı parçanın hacmine eşit olmalı (%3 içinde; bütün parçalarda tutuyor).

Yeni tarama v80'in parçalarında da çalıştırıldı ve aşağıdaki hataları buldu. v81'de hepsi düzeltildi.

## 2. Bulunan hatalar

| # | Parça | Sorun (v80) | Düzeltme (v81) |
|---|---|---|---|
| 1 | Ara raf | Sol arka köşede, kablo yarığı B ile GPS rafı çıkıntısının çentiği arasında **0,25 mm'lik** bir duvar vardı; basılamaz | Yarık çentiğe ve rafın arka kenarına açıldı |
| 2 | Ara raf | Sağdaki iki direğin pim deliklerinin çevresinde **0,15, 0,35 ve 0,45 mm'lik** duvarlar vardı: rafın kenarı ve yarık A deliklere çok yakın | Sağdaki iki direkte pim yok; raf yalnız üstlerine oturuyor ve orada dolu. Rafı ortadaki iki direğin pimleri yerinde tutuyor |
| 3 | GPS rafı | Kablo yarığının sağında 0,7 mm × 9 mm'lik bir şerit vardı | Yarık rafın kenarına açıldı |
| 4 | Tuş plakası | Sağ tuşun bacak deliklerinin sağında 0,55 mm'lik duvarlar vardı | Bu delikler kenara açıldı (sol tuşunkiler zaten açıktı). Arkadaki delik plakanın arka kenarına da açıldı; yoksa vida direği çentiğiyle arasında **kopuk bir parça** kalıyordu |
| 5 | Kapak | Kapak dudağında üç zayıf yer vardı: kartın üstünde arkada 0,65 mm'lik bir şerit, kubbe açıklığı ile ön sol vida direği arasında 0,5 mm'lik bir parça, sağ tuşun deliğinin yanında küçük kamalar | Kartın üstündeki kesim dudağın iç kenarında bitiyor (arkada dudak tam 1,2 mm). Öbür iki parça kaldırıldı |
| 6 | Taban | Sağ arka tuş direği vida direğine **0,33 mm** yaklaşıyordu, 22 mm boyunca. Dilimleyici böyle bir aralığı ya kaynaştırır ya da üstünden iplik çeker | İki direk 1,15 mm'lik bir perdeyle birleştirildi; 2,2 mm'lik, 22 mm boyundaki direk de sağlamlaştı |
| 7 | Kapak | İki tuş deliği arasındaki kapak 0,8 mm'ydi. Delik payını büyütünce 0,6'ya inecekti | Tuş başlıkları 7,6 mm'den **7,2 mm**'ye indi; deliklerin arası 1,0 mm |
| 8 | Kubbe | Kubbe 0,5 mm kayık yapıştırılırsa servo kablosunu sıkıştırırdı (bölüm 3) | Kablo yolu kubbe duvarlarından 0,6 mm uzakta |

Taramaya iki kontrol daha eklendi. Hiçbir parçada sorun bulmadılar:
- **Havada başlayan yer:** her katmanda yeni basılan alanın altında malzeme olmalı. Havada başlayan ada, 1 mm'den uzun tek taraftan tutulan çıkıntı ya da iki ucu tutulmamış köprü yok.
- **Birbirine çok yakın yer:** iki ayrı parçanın birbirine 0,5 mm'den fazla yaklaşmaması (6. hatayı bu buldu).

## 3. Baskının parçalara yaptıklarına karşı

| Etki | Ne olurdu | v81 |
|---|---|---|
| **İlk katman yayılır** (≈0,2 mm, "fil ayağı") | Kapak ters basılıyor, yani kapağın üst yüzü ilk katman. Tuş deliklerinin payı orada 0,1 mm'ye inerdi (tuşlar sürter). 2,4 mm'lik vida delikleri de M2 vidanın dişine kadar daralırdı | Tuş delikleri başlığın çevresinde 0,4 mm (önceden 0,3). Vida delikleri 2,6 mm. Kayış yuvalarının tabla tarafında 0,4 mm pah. Yeni kontroller her geçme yerinin ilk katmanını 0,35 mm büyütüp deniyor (69–74) |
| **Basılan iki parçanın birbirine geçmesi** | v80 bu boşlukları 0,2 mm'yle sınıyordu. Tambur mili U yuvasında yalnız 0,25 mm'yle dönüyordu | Basılan parçalar arasındaki bütün boşluklar 0,3 mm'yle sınanıyor. Mil payı 0,35 mm |
| **Büzülme** (PETG ≈%0,2–0,5) | Duvarlar içeri doğru gelir | Basılan kasa yatayda %0,5 küçültüldü. Her modül oturduğu yüzeyle birlikte kaydırıldı (hoparlör ve anahtar dayandıkları duvarla), 0,15 mm büyütüldü ve kasaya karşı denendi (68, 19 modül) |
| **Köprü sarkar** | USB-C deliğinin üstü 13,8 mm'lik bir köprü; sarkınca fiş üst kenara değebilir | Deliğin üstünde 0,4 mm daha yer var |
| **Kubbe kayık yapıştırılır** | Servo kablosunun kubbe altındaki yolu kubbenin duvarlarına 0,1 mm'ye kadar uzanıyordu. Kubbe 0,5 mm kayık yapıştırılınca kabloyu sıkıştırırdı (denetim 67 bunu buldu) | Kablo yolu kubbenin duvarlarından ve bacasından 0,6 mm uzakta. Kubbe dört yöne 0,5 mm kaydırılıp denendi (67) |
| **Kayış kulağı kırılır** | Dış çubuk 1,2 × 4 mm'ydi, 22,5 mm açıklıkta. Kayış ≈25 N'la çekilince PETG'nin akma sınırını aşardı | Çubuk 2,0 × 5 mm; hesapla ≈85 N. Bu, iki ucu sabit kiriş ve PETG akma dayanımı 50 MPa varsayımıyla yapılmış bir tahmin; denenmedi |
| **İnce işaretler** | Tuş başlığındaki STOP çizgileri 0,8 mm'ydi: tam iki çizgi, payı yok | 1,0 mm |

## 4. Her geçme yerinin payı

Her geçme yerinin baskı hatasına ne kadar dayandığı ölçüldü: parça yanlara doğru 0,35, 0,4, 0,5 ve 0,6 mm büyütülüp denendi. Tablodaki değer, parçanın hâlâ değmediği en büyük büyütme.

| Pay | Modül, basılan parçanın içinde | Basılan parça, basılan parçanın içinde |
|---|---|---|
| 0,6 mm ve üstü | Pil, PAM8403, 2 × 6 konnektör, GPS modülü, GPS anteni, hoparlör | |
| 0,5 mm | Titreşim motoru | |
| 0,4 mm | ADS1115, ön regülatör kartı, titreşim sürücüsü, tuş başlığı flanşları | Tuş başlıkları kapakta |
| 0,35 mm | Nabız sensörü, servo, tuş plakası, IC206 anahtarı | GPS rafı, tambur mili |
| 0,3 mm | ESP32-CAM + MB, TP4056, MPU6050, bölme kartı | Ara raf, kapak dudağı |

"0,3 mm", 0,3'ün geçtiği ama 0,35'in değdiği anlamına geliyor. En sıkı yerlerin payı modüller için 0,3 mm, basılan parçalar arasında 0,3 mm. İkisi de bu sürümün hedefi.

En sıkı modüllerin (kart, TP4056, MPU6050, bölme kartı) ölçüleri tahmin. Gerçek ölçüler gelince bu tablo değişir: ölçüleri `poc81.scad` başına yazıp `check_poc81.py`'yi yeniden çalıştırın; tablo `check.json` içinde ("fit_margins").

## 5. Kontroller: 127/127 temiz

v80'in bütün kontrolleri, artı yenileri:

| Grup | Sonuç |
|---|---|
| Yerleşim, erişim, kablo kanalları, servo yüksekliği ±0,9 mm | 19/19 |
| Montaj sırası | 19/19 |
| Sökme | 8/8 |
| Destekler | 14/14 |
| Baskı toleransı: modüller 0,3 mm büyütülmüş | 19/19 |
| Kablo ağı ve her kablolu parçanın bir kanala değmesi | bağlı; 14/14 |
| Basılan parçalar birbirine karşı, iki kapakla da | 2/2 |
| Basılan parça boşlukları; **0,3 mm** büyütülmüş (v80: 0,2) | 5/5 |
| **Yeni:** kubbe 0,5 mm kayık yapıştırılmış | 1/1 |
| **Yeni:** ilk katman 0,35 mm büyütülmüş: kapak, raf, GPS rafı, tuş plakası, tuş flanşları, tambur | 6/6 |
| **Yeni:** kasa %0,5 büzülmüş, modül başına | 19/19 |
| Kamera kablosu | 6,4 mm artıyor (v80 ile aynı) |
| Baskı: desteksiz basılabilir, tek gövde; **yeni katman taraması**: iki çizgiden (0,84 mm) ince yer yok, havada başlayan yer yok, birbirine 0,5 mm'den yakın iki parça yok | 9/9 parça + tabla, ≈53 g PETG |
| Yazılım testleri (yazılım değişmedi) | 248 senaryo / 2.394 kontrol ve 32 senaryo geçti |

Raf ilk katman denetiminde (70) pim deliklerinin payı tam sınırda: 0,35 mm büyütmede yalnız temas var (0,0006 mm³). Delik basılınca dar çıkarsa 2 mm'lik matkap ucuyla elle açın.

## Basılacaklar

[stl/](stl/) klasöründe, baskı yönünde hazır. Hepsi tek tablada: `poc81-build-plate.stl` (199 × 189 mm, ≈53 g PETG). En az 200 × 200 mm'lik tabla gerekir. Daha küçük bir tablada parçaları ayrı ayrı basın; en büyüğü taban (82 × 63 mm).

| Dosya | Adet | v80'e göre |
|---|---|---|
| `poc81-base.stl` | 1 | Tuş direği vida direğine bağlandı; kayış kulakları kalın; USB-C deliği 0,4 mm yüksek; ortadaki iki direkte pim var, sağdakilerde yok |
| `poc81-lid-dev.stl`, `poc81-lid-closed.stl` | 1 + 1 | Tuş delikleri 8,0 mm; vida delikleri 2,6 mm; dudakta ince yer yok |
| `poc81-shelf.stl` | 1 | Yarık B arkaya açık; iki pim deliği |
| `poc81-deck.stl` | 1 | Yarık kenara açık |
| `poc81-keyplate.stl` | 1 | Sağ tuşun bacak delikleri kenara açık |
| `poc81-caps.stl` | 1 | Başlıklar Ø7,2 mm; çizgiler 1,0 mm |
| `poc81-hood.stl` (2), `poc81-drum.stl` | | Aynı |

Baskı ayarları: PETG (kuru), 0,2 mm katman, 3 duvar, %25 gyroid, destek yok, yalnız tambura 3 mm brim. Dilimleyicide fil ayağı telafisi (elephant foot compensation) varsa 0,1–0,15 mm verin. Dikişi parçanın arkasına koyun.

![baskı tablası](preview/build-plate.png)

## Basmadan önce ve bastıktan sonra

1. Dosyaları dilimleyicide açın. Ağ hatası uyarısı çıkmamalı; dilimlenmiş önizlemede ince duvarların ve direklerin basıldığına bakın. Bu makinede dilimleyici yok: buradaki tarama bir dilimleyiciye yakın, ama onun yerini tutmaz.
2. Önce yalnız tabanı basın. Nabız sensörünü, anahtarı, servoyu ve kartı yerine koyarak deneyin.
3. Kamera kablosunun yolunu 13 mm × 64 mm'lik bir kağıt şeritle deneyin.
4. Geri kalanı basın. Montajdan önce her parçayı deneyin (Excel'de "Baskı kontrolü" adımı):
   - Tuş başlıkları kapaktaki deliklerinde kendi ağırlığıyla kaymalı.
   - Tambur mili U yuvasına zorlanmadan girip dönmeli.
   - Raf iki pime ve duvar rafına oturmalı.
   - M2 vida kapak deliğinden elle geçmeli.
   - Kayış iki kulaktan geçmeli.
   - USB-C fişi deliğin üst kenarına değmemeli.

   Sıkı olan yeri iğne eğe ya da zımparayla açın; zorlamayın, PETG çatlar.
5. Kapağı önce vidasız oturtun; her kenarda boşluksuz oturmalı.

## Sınırlar

- **Fiziksel deneme ve dilimleyici denemesi yapılmadı.** Payların hepsi PETG ve 0,4 mm'lik nozül için seçildi; başka bir yazıcıda delikler ve boşluklar farklı çıkabilir. Önce tabanı basmak bunu gösterir.
- Bazı modül ölçüleri hâlâ tahmin: SG90'ın kablo ucu ve yüksekliği, IC206, 470 µF, kamera kablosu, kart yığını, GPS, TP4056, ADS1115. Parçalar gelince ölçülüp `poc81.scad` başına yazılmalı ve iki kontrol yeniden çalıştırılmalı.
- Kayış kulağının dayanımı basit bir kiriş hesabı; katman yapışması, gyroid dolgu ve PETG'nin markası sonucu değiştirir. Cihazı kayışından sallamayın.
- Sol tuş direği (2,2 mm, 22 mm boy) yanındaki parçalar yüzünden kalınlaştırılamadı. Tuş plakası yalnız basma kuvveti taşıyor, bu yüzden yeterli; yine de baskıda sallanırsa yavaşlatın.
- v80'den kalan sınır: OpenSCAD tabanın STL dosyasına sıfır alanlı (çizgi) üçgenler yazıyor. Ağ kapalı ve tek gövde; dilimleyiciler bunları yok sayar.
