# v14 kartı: standart ve üretici kurallarıyla karşılaştırma

**26 Aralık 2026. Masa başında, çizimden.** Kart üretilmedi; akım, ısınma ve lehim ölçülmedi. Bu belge uygunluk belgesi değildir.

- **IPC metinleri ücretlidir ve okunmadı.** IPC-2221, 2152, 6012 ve 7351 satırları aşağıdaki açık sayfalardan (ikincil kaynak) alındı. Yalnız IPC-4761'in 2006 metni [Eurocircuits'in sitesinde](https://www.eurocircuits.com/content/uploads/2024/05/IPC-4761.pdf) okundu.
- Üretici sınırları JLCPCB'nin sayfalarından okundu: [kart](https://jlcpcb.com/capabilities/pcb-capabilities), [ray ve nişan](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order), [parça arası](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components). Başka satıcıda yeniden bakılır.
- Bizdeki değerler [standart.json](standart.json)'dadır. Karşılaştırma: `.tools/placement-python/bin/python scripts/hardware/v14_standard.py` (kart değişirse `--record`, KiCad ister).

## Üretici sınırları

| Kural | Sınır | Bizde (ana / nabız) | Sonuç |
|---|---|---|---|
| İz genişliği | ≥0,09 mm | 0,127 / 0,127 | Tutuyor. Fabrika payı ±%20: 0,10'a inebilir |
| Bakır aralığı (iz, geçiş, ped, dolgu) | ≥0,09 mm | 0,129 / 0,133 | Tutuyor. En dar yer C25 ile yanındaki geçiş |
| Geçiş deliği / halka | ≥0,15 / ≥0,05 mm (0,075 önerilir) | 0,30 / 0,075 | Tutuyor, önerilen değerde |
| Delik–delik (geçiş) | ≥0,2 mm | 0,2 / 0,232 | Tam sınırda |
| Geçiş deliği–başka iz | ≥0,2 mm | 0,211 / 0,217 | Tutuyor, pay az |
| Ped–ped (farklı hat) | ≥0,15 mm | 0,15 / 0,35 | Tam sınırda (Q2, Q3, U4, U9 bacakları) |
| Lehim maskesi köprüsü | ≥0,10 mm (yeşil), 0,13 (siyah, beyaz) | 0,15 / 0,35 | Tutuyor, her renkte |
| Maske açıklığı–komşu bakır (dolgu dahil) | ≥0,09 mm | 0,101 / 0,135 | Tutuyor, pay az. **U3'ün yanında 0,089'du, tutmuyordu:** maske payı panelde 0,05'ten 0,04 mm'ye indirildi (fabrika 1:1'e kadar kabul ediyor) |
| Frezeli kenar–bakır (dolgu dahil) | ≥0,2 mm | 0,295 / 0,239 | Tutuyor |
| Vida deliği–bakır | ≥0,2 mm | 0,2 / – | Tam sınırda (iç katmanlardaki dolgu) |
| Yazı çizgisi / boyu | ≥0,15 / ≥1,0 mm | 0,15 / 1,0 | Tutuyor. Kılıfların 0,12 mm'lik çizgileri (D1'in yön çizgisi de) panelde 0,15'e çıkarıldı |
| Panel | 70–250 mm, ray ≥5, aralık ≥2, köprü ≥5 mm | 70; 5; 2; 5 mm | Tutuyor |
| Isırık deliği / arası | 0,5–0,8 / 0,2–0,3 mm | 0,5 / 0,3 mm | Tutuyor |
| Nişan (fiducial) | Ø1 mm, maske açıklığı iki katı, kenara ≥3,35 mm | Ø1; Ø2; 3,85 mm; 3 adet | Tutuyor |
| QFN–komşu parça (**öneri**) | 1,0 mm | en yakın 0,321 mm (U7–C41); 33 çift 1 mm'den yakın | **Öneri tutmuyor.** Kondansatörlerin bacağa yakın olması gerekiyor, saatte yer yok. Dizgi ve elle onarım zorlaşır; bu yüzden röntgen istenir |

## IPC'den alınan kurallar (ikincil kaynaktan)

| Kural | Kaynak | Bizde | Sonuç |
|---|---|---|---|
| Aralık, 0–30 V: iç 0,05, dış kaplamasız 0,1 mm (IPC-2221) | [Sierra](https://protoexpress.com/blog/ipc-2221-circuit-board-design) | 0,129 mm; en yüksek gerilim 5 V | Tutuyor |
| Takılı parça ucu, 0–15 V: 0,13 mm (IPC-2221) | aynı | 0,15 mm | Tutuyor |
| Akım: I = k·ΔT^0,44·A^0,725 (IPC-2221) | aynı | Aşağıdaki tablo | Kısa süreli tepe akımda en çok ≈30 °C ısınma |
| Isınma, yeni yöntem (IPC-2152) | [Altium](https://resources.altium.com/p/using-ipc-2152-calculator-designing-standards) | Hesaplanmadı: abaklar ücretli metinde | Açık |
| Ped çapı = delik + 2 × halka + pay (0,2 mm; IPC-2221 C düzeyi) | [Altium](https://resources.altium.com/p/meeting-standards-ipc-6012-class-3-annular-ring) | 0,60 mm gerekir, bizde 0,45 | **Formül tutmuyor**, fabrikanın sınırı tutuyor. Delik halkadan taşabilir |
| Delik halkadan en çok 90° taşar (IPC-6012 Sınıf 2) | aynı | Karta bakılmadan bilinmez | Açık: fabrika denetler |
| Delik bakırı ortalama 20 µm (IPC-6012 Sınıf 2) | [JLCPCB](https://jlcpcb.com/blog/ipc-6012-standards) | Fabrikanın yazdığı ortalama 18 µm | **Altında.** Sınıf 2 istenirse satıcıyla ayrıca konuşulur |
| Ped içindeki geçiş: Tip VII, dolgulu ve kaplamalı (IPC-4761) | yukarıda | 19 geçiş iki yüzden maskeyle örtülü (Tip VII değil) | **Öneri tutmuyor.** Neden ve sipariş notu: [SIPARIS.md](uretim/SIPARIS.md) |
| Kılıf ölçüleri (IPC-7351) | Metin okunmadı | Her ped üreticinin çizimiyle karşılaştırıldı: [kilif.md](arastirma/inceleme/kilif.md) | IPC'ye göre bakılmadı; üretici çizimine göre hata yok |

## Akım ve ısınma (hesap)

Wi-Fi, kamera, ses, motor ve ışık birlikte çekerken (pilden 1,1 A). Formül uzun ve yalnız iz içindir; kısa iz daha az ısınır. Bu akım kısa sürer: pilin 21 saat yetmesi ortalama ≈21 mA demektir.

| Yer | Akım | Hesaplanan ısınma |
|---|---|---|
| Pil hattındaki iki tek geçiş (VBAT, BAT_RAW; Ø0,3 mm) | 1,1 A | 30,2 °C (iç katman katsayısıyla, kötü hâl) |
| VBAT, 0,20 mm genişlikte 2 mm | 1,1 A | 24,3 °C |
| 3V3, iç katman, 0,25 mm genişlikte 2 mm | 0,31 A | 18,7 °C |
| VSYS, 0,35 mm | 1,3 A (üst sınır) | 14,1 °C |

Kartı durdurmaz. Yollar yeniden çekilirse pil hattı 0,35 mm yapılır, geçişler ikiye çıkarılır.

## Macun kalıbı

TI, açıklık/duvar oranı 0,66'nın altındaysa nikel kalıp istiyor ([SLUA271C](https://www.ti.com/lit/pdf/slua271)). 0,10 mm kalıpta en küçük oranlar: U11 0,625 ve U4 0,634 (**tutmuyor**), FL1 0,673 (sınırda). Çözüm 0,08 mm ya da nikel kalıptır; satıcıya sorulacak ([SIPARIS.md](uretim/SIPARIS.md#macun-kalıbı)).
