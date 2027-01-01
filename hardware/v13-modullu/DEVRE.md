# v13 küçük devre: modüllerin arasındaki parçalar

1 Ocak 2027. **Seçim ve hesaptır; hiçbir parça alınmadı, lehimlenmedi, kartta denenmedi.** Kayıt [devre.json](devre.json), denetim `python3 scripts/hardware/v13_circuit.py`. Alım: [SIPARIS.md](SIPARIS.md).

Bu güne kadar motorun ve yükseltecin nereden besleneceği yazılı değildi ("besleme" deniyordu) ve küçük parçalar seçilmemişti.

## Kararlar

| Konu | Karar | Neden |
|---|---|---|
| Motor, yükselteç ve hareket sensörünün artısı | **Doğrudan pil** (koruma devresinden sonra) | Kartın 5V ucu pildeyken ölüdür. 3,3 V rayı pildeyken kartla birlikte en çok 650 mA verir ([Seeed belgesi](https://files.seeedstudio.com/wiki/XIAO/Seeed_Studio_XIAO_ESP32-S3_Series_Datasheet-26.11.3.pdf), Tablo 4-2); hepsi oraya bağlansa tepe ≈680 mA olurdu (hesap). Yazılım da motoru pilden besleniyor sayar |
| Kartın 3V3 ucu | Boş | Hareket sensörü kartının kendi regülatörü var. En sıkışık demet yedi telden altıya indi |
| Yükselteç anahtarı | BC817-40, eksiyi keser | AO3400A MOSFET iki mağazada da yok. Bacakları aynı sırada: bulunursa aynı deliklere takılır, R2 yerine tel gelir |
| Yükselteci kapalı tutan direnç | **4,7 kΩ** (eskiden 10 kΩ) | GPIO44 açılışta içeriden 3,3 V'a zayıf çekilidir (30 kΩ varsayıldı). 10 kΩ ile hat 0,82 V'a çıkar, yükselteç açılışta cızırdayabilir; 4,7 kΩ ile 0,45 V |
| Ses bölücüsünün altı | Yükseltecin kendi eksisi | Kartın eksisine bağlanırsa transistörün düşümü sese karışır |
| Okuma ışığı | GPIO2 → 22 Ω → LED → eksi; transistör yok | En çok 13 mA. Köşedeki dar yerde yalnız üç direnç kalır |
| Sıfırlama | Reed anahtar: bir ucu kartın **EN** ucu, öbürü eksi | EN, kartın alt yüzündeki TP6'dır (belge Şekil 3-4, 7-2). Ø0,2 mm emaye telle, köpüğün içinden gider; altına kapton konur |

## Hesap

| | Sonuç | Sınır |
|---|---|---|
| Motor transistörü, baz akımı | 1,44 mA | 0,48 gerekir |
| Hoparlöre giden güç | 0,10 W; R6 4,7 kΩ olursa 0,29 W | hoparlör 1 W |
| Yükseltecin tepe akımı | 72 mA; R6 4,7 kΩ olursa 205 mA | transistör 500 mA |
| Transistörün sese karışması | en çok %15 (0,25 V düşüm varsayımıyla) | dinlenip ölçülecek |
| Yükselteç kapalıyken kaçak | en çok 0,32 mA | kendi sınırımız 0,5 mA |
| Okuma ışığı | 6 mA dolayı; 0–13 mA | LED 4 mA'de en çok 3,07 V düşürmeli |
| Pil dolsun diye konnektörde, yük altında | en az 4,80 V | iyi bir USB adaptör ve kısa kablo ister; gelince ölçülür |

İç direnç, transistör düşümü, LED gerilimi ve şarj yongasının payı **varsayımdır** ([devre.json](devre.json), `kaynak`).

## Küçük kart 1: motor, yükselteç, ses

Delikli karttan 5 × 3 delik, 12,0 × 7,4 mm kesilir. **Bakır yüzünden bakış.** Dirençler ve kondansatörler komşu iki deliğe, SOT-23 dört deliklik bir kareye oturur; tek bacağı yazan deliğe bükülür, öbürüne değmez.

<!-- ara_kart_1 -->
| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| C | **D8** R1 | **Q1_BAZ** Q1.B R1 | **MOTOR_EKSI** Q1.C D1.A | **PIL+** D1.K | **EKSI** Q2.E |
| B | — | **EKSI** Q1.E C1 | **SES_3** R6 R7 | **YUKSELTEC_EKSI** Q2.C R7 | **Q2_BAZ** Q2.B R2 |
| A | **D6** R4 | **SES_1** R4 C1 R5 | **SES_2** R5 C2 R6 | **EKSI** R3 C2 | **D7** R2 R3 |

- **Arkadan iki köprü:** üç EKSI deliği (B2, A4, C5) ince telle birleşir.
- **Kartın dışına giden teller:** D8, D7, D6, PIL+ (üç tel: gelen besleme, motorun artısı, yükseltecin artısı), EKSI, MOTOR_EKSI (motor), SES_3 (yükseltecin L girişi), YUKSELTEC_EKSI (yükseltecin eksisi ve boş R girişi).
- Değerler: R1, R2, R4, R5, R7 = 1 kΩ; R3 = 4,7 kΩ; R6 = 10 kΩ; C1, C2 = 10 nF; Q1, Q2 = BC817-40; D1 = 1N4148WS (çizgili ucu PIL+).

## Küçük kart 2: pil ölçümü, şarj diyotu

5 × 2 delik, 13,4 × 4,5 mm; arka kapakta, pilin yanında.

<!-- ara_kart_2 -->
| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| B | **PIL+** | — | **D3** R8 R9 | **PIL+** R8 | **EKSI** |
| A | **EKSI** | **D3** C4 | **EKSI** R9 C4 | **5V** D2.K | **ANAHTARDAN** D2.A |

- **Köprüler:** PIL+ (B1–B4), D3 (A2–B3), EKSI (A1–A3–B5).
- Pilin iki teli, hareket sensörünün beslemesi, reed anahtarın eksi ucu ve ısı anahtarından gelen tel burada buluşur.
- Değerler: R8, R9 = 100 kΩ; C4 = 100 nF; D2 = B5819W (çizgili ucu 5V).

## Köşe: okuma ışığı ve istasyon algısı

Delikli kart sığmaz. Üç direnç havada lehimlenir, makaronla yalıtılır: R11 = 22 Ω (D1 → LED'in uzun bacağı), R12 = 4,7 kΩ (şarj +5 V → D0), R13 = 10 kΩ (D0 → eksi). Yer 4,0 × 3,6 × 3,0 mm.

## Lehimden sonra, pil takılmadan önce

İlk üç ölçüm, küçük kartlar modüllere bağlanmadan yapılır.

1. PIL+ ile EKSI arası **kısa devre değil**. Pil ölçüm bölücüsü yüzünden ≈200 kΩ okunur.
2. D7 ile EKSI arası 4,7 kΩ, D8 ile EKSI arası birkaç yüz kΩ'dan büyük.
3. 5V ile ANAHTARDAN arası: diyot kademesinde tek yönde ≈0,2–0,3 V.
4. Modüller bağlanınca, akım sınırlı kaynakla (100 mA) PIL+'ya 3,8 V: hareket sensörünün lambası yanar, motor dönmez, hoparlörden ses gelmez.
5. Ancak bundan sonra pil, **kutupları ölçülerek** bağlanır. Kartta ters bağlama koruması yok.
