# v53 — Görme engelli kullanıcı için büyük tuşlar

Tarih: 1 Kasım 2026. Hedef: düğmeleri büyütmek ve dokunarak kullanımı kolaylaştırmak; tasarım değişikliğine izin verildi.

![v53 büyük tuşlar](preview/rehber-v53-large-keys.png)

## Ne değişti

| | v52 | **v53** |
|---|---|---|
| Tuş boyutu | 3,6 × 2,2 mm | **13 × 12 mm** (alan 19,7 kat) |
| Tuş merkezleri arası | 3,3 mm | **15,2 mm** |
| Tuşlar arası | sırt | 2,2 mm boşluk + yükseltilmiş ayırıcı sırt |
| Dokunsal ayırt etme | 1 / 2 nokta | READ: **Ø5 mm kubbe**; STOP: **iki çubuk ‖** (duraklat işareti) |
| Basma kuvveti (tuş ortası) | ≈ 1 N | **≈ 2,5 N** (kazara basmayı azaltır) |
| Parmak hareketi (tuş ortası) | 0,08 mm | **≈ 0,17 mm** + anahtar klik hissi |
| Geri bildirim | yalnız READ işaretleri | + **STOP'ta tek uzun titreşim** (400 ms) |
| Gövde yüksekliği | 9,85 mm | tuş bölgesinde **11,5 mm**; geri kalan 9,85 mm |

Elektronik değişmedi: tuşlar, ana karttaki mevcut READ (SW201) ve STOP (SW202) anahtarlarına kaldıraçla basıyor.

## Nasıl çalışıyor

[SCAD](large_keys53.scad):
- Her tuş, LSR ile kaplanmış 0,55 mm'lik bir PC plaka.
- Plakanın dış kenarı yapıştırılmış bir LSR menteşe; bu kenar dönme ekseni.
- İç kenardaki LSR yay kolonu, 0,25 mm ön hareketten sonra düz sızdırmaz zara ve onun altındaki iticiye basıyor.
- Tuşlar su sınırının **dışında**. Sızdırmazlığı 0,25 mm'lik LSR zar sağlıyor; zar, iticilerin çelik/PC tavan üstündeki deliklerine yapışık. Her delik çevresinde en az 1,05 mm yapışma payı var.

## v52'de bulunan sızdırmazlık hatası

v52'de deri cebi servoya çarpmasın diye y ≥ 19,07'ye kaydırılmıştı. Oysa itici delikleri y 18,6 ve 18,75'e kadar iniyor. Her iki deliğin yaklaşık 0,4 mm'lik bir şeridi örtülmüyordu. O zamanki 10 çakışma sorgusu örtmeyi kontrol etmediği için bu görünmedi. v53'teki üst yüzey zarı bu hatayı gideriyor; [kontrol](../../hardware/v10/research/v57-decisions/large-keys-check.json) örtmeyi 2B geometriyle ayrıca doğruluyor.

## Kontroller

[check_large_keys_v53.py](../../scripts/hardware/check_large_keys_v53.py) → [large-keys-check.json](../../hardware/v10/research/v57-decisions/large-keys-check.json). **14/14 sorgu beklendiği gibi:**
- Tuşlar dinlenmede ve basılıyken kapak/körük süpürmesine (0–45°), kasaya, ayırıcıya ve birbirine çarpmıyor.
- Basılı tuşun yay kolonu zarı yalnız ≈ 0,08 mm bastırıyor; eğim yüzünden uzak kenarda +0,02 mm.
- İticiler iç gövdelerle, kapakla ve kasayla çakışmıyor.
- Zar ile kasa arasında yalnız yapışma yüzeyi teması var.

## Yazılım: STOP onayı

[RehberU575KeyFeedback](../../firmware/stm32u575/RehberU575KeyFeedback):
- Bir işlem sürerken STOP'a basılınca `LidReadCue::Stopped` → tek, 400 ms'lik uzun titreşim. Bu desen navigasyon ve READ desenlerinden belirgin şekilde ayrılıyor.
- Boştayken, bekletilen görüntü tutulurken veya kablo nedeniyle durdurmada titreşim yok.
- Titreşim başarısız olsa bile STOP engellenmiyor.
- Testler: [u575_key_feedback_test.cpp](../../tests/stm32u575/u575_key_feedback_test.cpp) 12 senaryo / 31 doğrulama. Eski 48 senaryoluk READ testi yeni başlıkla da geçiyor. ASan/UBSan açık.
- ARM derlemesi: [build_u575_key_feedback.py](../../scripts/firmware/build_u575_key_feedback.py), Cortex-M33, kod bölümü 137 220 bayt.

## Erişilebilirlik gereksinimlerine göre değerlendirme (tasarım düzeyi)

| Gereksinim | v53 | Sonuç |
|---|---|---|
| EN 301 549 §5.5.2: her tuş görmeden ve çalıştırmadan ayırt edilebilmeli | READ kubbe, STOP ‖ çubuklar; tuşlar 0,3 mm kabartılı ve ayırıcı sırtla bölünmüş. Keşif dokunuşu (≈ 0,5–1 N) 2,5 N eşiğinin altında, tuşu çalıştırmıyor | Tasarımda karşılanıyor |
| EN 301 549 §5.5.1: sıkıca kavrama, sıkıştırma veya bilek çevirme gerekmemeli | Tek parmakla yukarıdan basma; döner veya sıkıştırmalı kontrol yok | Karşılanıyor |
| ADA 2010 §309.4: çalıştırma kuvveti ≤ 22,2 N | ≈ 2,5 N | Karşılanıyor |
| Çalıştığının görmeden anlaşılması | Klik + READ titreşimleri + STOP'ta 400 ms titreşim | Karşılanıyor |
| ISO 24503 dokunsal nokta ölçüleri | Standardın sayısal değerleri elde yok | Doğrulanmadı |

Bu değerlendirme bir kullanıcı testi değildir. Gerçek kullanılabilirlik ancak görme engelli kullanıcılarla yapılacak denemeyle gösterilebilir.

## Açık işler

- LSR menteşe ve yay kolonu malzeme sertliği; basma kuvvetinin 2–3 N'da ölçülmesi
- Görme engelli kullanıcılarla dokunsal ayırt etme ve kazara basma denemesi
- Tuş yükseltisinin (≈ 1,65 mm) kol/kazak sürtünmesiyle kazara basmaya etkisi
- Fiziksel prototip ve IP67 testi (vent ve zar)
