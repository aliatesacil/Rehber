# v67 — 10.000 TL bütçeyle en iyi tam sürüm

Tarih: 5 Kasım 2026. Hesap: [v67_budget_10k.py](../../../../scripts/hardware/v67_budget_10k.py) → [budget-10k.json](budget-10k.json). Kur 49,94 TL/$.

**Bu bir tahmin modelidir.** Satın alma ve fiziksel test yapılmadı.

## Yöntem

v63 ile aynı yöntem: her işlev için bir parça seçiliyor, sekiz ölçütlü ağırlıklı puan en yükseğe çıkarılıyor. Zorunlu şartlar puanla takas edilmiyor.

- **Fiyatlar ve seçenekler** [v65](../v65-tedarik-turkiye/README.md)/[v66](../v66-ucuz-yapim/README.md)'dan:
  - hazır OV3660 modülü
  - jenerik IP67 hoparlör
  - kasaya sığan Ø7 ERM
- **Yöntem:** Her işlevde en çok 3 seçenek var, bu yüzden bütün birleşimler tek tek denendi (kesin sonuç).
- **Doğrulama:** v66'nın seçimiyle model 9.329 TL'yi aynen buluyor.

**Elenen seçenekler (şart bozuyor):**
- Ø10 coin ERM: kasaya sığmıyor ([mekanik sorgu 40](../../../../mechanical/v66-ucuz-yapim/README.md)).
- DRV8833: kamera hareketi bilekte hissedilir.
- DRV5056 ve ESP32-S3R8: pin bütçesini aşıyor.

## Sonuç (KDV dahil, ekip montajı)

| Durum | Toplam | 10.000 TL'ye kalan | Ne alınıyor (v66'ya ek) |
|---|---|---|---|
| **Önerilen: sarf atölyeden, %5 pay bırakılarak** | **9.478 TL** | 522 TL | Gore VE80510 vent (+150 TL) |
| Sarf atölyeden, payın tamamı kullanılırsa | 9.934 TL | 66 TL | Gore vent, 307-105 ERM, GNSS LNA, TPS63811 modem beslemesi |
| Lehim pastası + flux satın alınırsa (silikon, yapıştırıcı vb. atölyeden) | 9.982 TL | 18 TL | Gore vent, 307-105 ERM |
| Bütün sarf satın alınırsa | en az 10.347 TL | **sığmıyor (+347 TL)** | — |

**Öneri:** 9.478 TL'lik seçim.
- Fiyatların çoğu tahmin; en belirsizi kamera modülü. 66 TL ya da 18 TL'lik pay, tek bir tahmin hatasıyla aşılır.
- Gore vent, 100 TL başına en çok kalite getiren yükseltme ve IP67 belgeli bir zar.

## Pay kalırsa sıradaki yükseltmeler

Gerçek fiyatlar tahminden düşük gelirse, sırayla:

| Yükseltme | Ek fiyat | Puan |
|---|---|---|
| SKY65943-11 GNSS LNA + SAW (binalar arasında daha iyi konum) | +120 TL | +8 |
| TPS63811 modem beslemesi (pilin sonuna kadar LTE) | +132 TL | +6 |
| Precision Microdrives 307-105 ERM (belgeli ömür; CAD'deki zarf zaten bunun) | +205 TL | +10 |
| Markalı LTE anteni | +210 TL | +8 |
| PUI LS401 hoparlör | +235 TL | +9 |

## Şart

Bütçe ancak **silikon kiti, yapıştırıcı, kaplama ve pogo pin atölyeden gelirse** tutuyor. Bütün sarf satın alınırsa en ucuz tam sürüm 10.347 TL. Bu durumda özellik çıkarmadan 10.000 TL'nin altına inilemiyor.

## Açık

- Gore VE80510'un ölçüsü, kasadaki vent yuvasıyla (`vent58`) kontrol edilmeli. Seçim kesinleşirse kontrol `mechanical/v67-...` klasöründe yapılacak.
- LCM0720 ERM'in devir şartı ve kamera modülünün tamburdaki yeri hâlâ açık (v66).
