# Kart yüzü düzeltmesi ve bütün parçalarla yerleşim araması

Hedef **47 × 41 × 9,85 mm**, kordon/toka dahil **en fazla 60 g**. Bu çalışma, [237 parçalı mevcut KiCad adayının](../bias-consolidation/rehber-pico1.kicad_pro) yerleşim aracını düzeltir. Devrede parça silinmedi; PCB üzerindeki konumlar veya bakır yollar değiştirilmedi. Önceki başlangıç yerleşiminin 62 çakışması devam eder.

## Bulunan hata ve düzeltme

Gerçek `problem.json` dosyası elektriksel pinlerin yüzünü `0` (ön) / `1` (arka) olarak kaydediyordu. Çözümleyici `int(side == 'B')` kullandığı için ikisini de ön yüz sayıyordu. Hareketli, dondurulmuş ve sabit pinlerde aynı hata vardı. Böylece aynı yüzde olması gereken iki parça için karşılıklı yüzleri kabul edebiliyordu.

Yeni dönüştürme hem `0/1` hem `F/B` biçimini açıkça kabul eder; tanınmayan biçimi reddeder. Küçük karşı örnekte aynı 1 × 1 alandaki iki parça karşılıklı yüzlere fiziksel olarak sığar; aynı-yüz elektriksel kuralı eklenince çözüm kalmamalıdır. **Eski kod bu örneği yanlış kabul etti; düzeltilmiş kod reddeder.** Sabit pinle geçerli aynı-yüz örnekleri de korunur. [Önce/sonra kaydı](reports/regression-history.json).

Eski 43 örneklik sınama yalnız metin yüz bilgisi kullanıyordu; bu nedenle hatayı yakalamadı. Yeni [27 senaryo](reports/face-regression.json), sayısal/metin/karma kodlamayı ve üç pin durumunu kapsar. Önceki [43 örnek ve 38.856 olasılık](reports/neighborhood-oracle.json) kontrolü de geçer.

Bu hata, önceki `UNKNOWN` sonucunu geçerli bir yerleşime dönüştürmez. Önceki başlangıç adayının bağımsız sayısal pin denetimi ve 62 çakışma sayısı etkilenmez. Eski arama kayıtları tarihsel kanıt olarak korunur; düzeltilmiş çözümleyiciyle yapılmış sayılmaz.

## Aramada aynı parçaların sırasını sabitleme

Aynı geometrili bağımsız direnç/kondansatörlerin yer değiştirmesi, mevcut kutu modelinde aynı fiziksel yerleşimi yeniden üretir. Yeni seçenek bu eşdeğer sıralamalardan birini arar. **Her parça hâlâ zorunludur.** Yüz/dönüş seçenekleri, ölçüler, izinli konum alanları ve bölge sınırları tamamen eşleşmeden parçalar aynı gruba girmez. Elektriksel pin kurallarındaki ve zorunlu çiftlerdeki parçalar dışarıda bırakılır; karşı yüz rezervi veya birden fazla elemanı bulunan gruplar da birleştirilmez.

[Bağımsız dolu-hücre kontrolü](reports/symmetry-oracle.json), beş küçük problemde 7.849 yerleşimi taradı. Bulduğu 1.998 geçerli yerleşimin her biri sıralama sonrası geçerli bir temsilciye sahip. Normal ve sıralamalı çözümleyici bu örneklerde aynı yapılabilirlik sonucunu verir. Bu sınama büyük kartın sığdığını veya henüz modele girilmemiş yönlendirme/yükseklik koşullarını kanıtlamaz.

## Yeni aramanın kapsamı

6 Ekim çalıştırması **120,09 saniyede `UNKNOWN`** ile bitti; geçerli çözüm yok, imkânsızlık kanıtı da yok. Sekiz sıralama grubunda toplam 123 R/C yer alır; kalan gerekli parçalar da aramada korunur. Başlangıç adayındaki 62 çakışma giderilmiş sayılmaz.

[Tam arama kaydı](all-required.json), 179 yerleşim girdisini, bunların içindeki 124 bağımsız R/C'yi, sekiz elektriksel yakınlık kuralını ve üç zorunlu çakışmama çiftini korur. Sabit parça, pil, anten, kasa ve düğme rezervleri değiştirilmez. Sonuç yalnız bu kayıt ve varsa bağımsız denetimden geçen `solution` alanıyla değerlendirilmelidir. `UNKNOWN`, zaman sınırında çözüm veya imkânsızlık kanıtı bulunmadığı anlamına gelir.

## Güç devresi için incelenen alternatif

[nRF93M1 güç incelemesi](modem-power-screen.json): 4,5 V üst sınırı mevcut modeme göre daha fazla pay sağlar. Ancak üreticinin 2,8 V alarmı 3,3 V çalışma alt sınırını korumaz; tipik ortalama akım tepe akım garantisi değildir. Şarj entegresinin tipik +50 mV SYS farkı da azami gerilimi sınırlandırmaz. Modem ve güç dönüştürücüsü değiştirilmedi; kazanılmış alan sayılmadı. Kesin kaynak bağlantıları ve ölçüm koşulları JSON kaydındadır.

## Tekrar çalıştırma

Depo kökünde, OR-Tools 9.14.6206 içeren Python ile:

```bash
python3 tests/placement/face_encoding_regression.py
python3 tests/placement/neighborhood_oracle.py
python3 tests/placement/symmetry_oracle.py
python3 scripts/hardware/solve_v11_symmetric_layout.py --seconds 120
```

Gerçek üretim, pil/anten/RF davranışı, mekanik sığma, 60 g ve sahada yardımcı kullanım hâlâ doğrulanmadı. Bu rapor üretime hazır kart veya çalışan fiziksel bileklik iddiası değildir.
