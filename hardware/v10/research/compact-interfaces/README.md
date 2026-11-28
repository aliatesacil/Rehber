# Küçük RF bağlantıları — 47 × 41 × 9,85 mm incelemesi

J301 (GNSS) ve J601 (LTE) için **I-PEX 20449-001E-03 / MHF4** adayları ayrı inceleme PCB'sine eklendi. Eksik WiFi bağlantısı J202 de aynı ayak iziyle, şemadaki RF/GND ağlarına bağlıdır. Aktif elektrik PCB'si ve şema değiştirilmedi. Mevcut U.FL kabloları bu soketle eşleşmez; uygun anten/kablo takımı henüz seçilmedi.

- [KiCad inceleme kartı](joint-placement/joint-xy-review.kicad_pcb)
- [İki yüzün görünüşü](joint-placement/preview.png)
- [Parça ve kaynak kaydı](manifest.json)
- [Ayak izi kontrolü](geometry-check.json), [yerleşim kontrolü](joint-placement/readback-check.json)

## Ölçülü ayak izi

Üreticinin [20449 rev22 çiziminin](https://www.i-pex.com/sites/default/files/downloads/pdf/2D_MHF_4_RECEPTACLE_20449_1C22.pdf) 4. sayfasından bakır şekilleri ve dört ayrı pasta açıklığı oluşturuldu. Projede pin1 RF, pin2 üç GND lehim alanıdır; bu numaralandırma üreticinin pin numarası iddiası değildir. 0,12 mm şablon önerisi kaydedildi. Ortadaki bakır/lehim maskesi yasağı ayak izinde tanımlıdır; katman kapsamı kesinleşene kadar altı bakır katmana uygulanır.

[20611-001R fiş çizimi](https://www.i-pex.com/sites/default/files/downloads/pdf/2D_MHF_4_PLUG_ASSEMBLY_20611C3.pdf) 0,81 mm kablo ve azami 1,2 mm eşleşmiş yüksekliği verir. Bizim 3,2 × 5,0 mm montaj kutumuz fiş/kablo kökü için geçici tahsistir; üretici tarafından onaylanmış montaj boşluğu değildir. Tam kablo yolu, büküm, tutucu, yükseklik toleransı ve kapalı kasada erişim çözülmedi. [Montaj kılavuzunun](https://www.i-pex.com/sites/default/files/downloads/pdf/MANUAL_MHF_4_HIM-10003-08EN.pdf) 2–4. sayfaları kablo yönünden giren aparat ve karta dik eşleştirme gerektirir; bu erişim kutu hesabına dahil değildir.

## Birlikte yerleşim sonucu

63 küçük direnç adayı korunarak 80 deterministik sıralama denendi. Üç RF soketinin merkezi bakır yasağı karşı yüzde de 1,50 × 1,58 mm dikdörtgenle ayrıldı; boşluğu iki kez kullanılabilir saymamak için alan hesabına eklendi.

| İnceleme | İçeride / dışarıda gerçek footprint | Model alan açığı |
|---|---:|---:|
| Yalnız 63 küçük direnç | 148 / 104 | 78,9873 mm² |
| Dirençler + üç MHF4 arayüzü | 156 / 97 | 68,2180 mm² |

Yeni incelemede toplam 253 footprint vardır: önceki 252 referans korunur, J202 eklenir. İki RF footprint değiştirilirken sinyal/GND eşleşmesi korunur; ek GND lehim alanı aynı ağa bağlanır. J1 hâlâ yer tutucudur. J2 ve J701 için aday kutular ayrılmıştır; mevcut, uyumsuz elektrik footprint'leri dışarıda tutulur. Bu nedenle kutu sayısı gerçek yerleşmiş footprint sayısı değildir.

Bu modelde ek **10,7693 mm²** kazanıldı. Pah köşelerinin tüm alanını geri vermek bile modeldeki açığı kapatmaz (56,2180 mm² kalır). Bu, fiziksel imkânsızlık kanıtı veya gerçek üretim alanı kazancı değildir. Seçilen muhafazakâr kutular ve varsayımlar için karşılaştırmadır.

Bağımsız KiCad okumasında 761 pad köşesi kart sınırına göre, bütün pin-net eşleşmeleri ve üç karşı yüz rezervi kontrol edildi; kutu çakışması bulunmadı. Dört bakır pad, dört pasta açıklığı, maske/keepout şekli ve 93 kondansatörün değişmediği ayrıca doğrulandı. Sabit modüllerin önceki montaj kutusu taşmaları korunur. Bu kontroller **DRC, RF veya üretilebilirlik onayı değildir**.

Tam yerleşim, 50 Ω geçişler, antenler, yüksek akım yolları, bypass yakınlığı, montaj, kasa çakışmaları ve gerçek çalışma açık kalır. İnceleme kopyasında taşınmış parçalara ait eski yollar kaldırılmıştır; kart üretime hazır değildir.

## Yeniden üretme

Proje kökünde, yerel KiCad ortamı kuruluysa:

```bash
source scripts/env.sh
python3 scripts/hardware/build_v11_compact_rf.py
python3 scripts/hardware/pack_v11_joint.py --compact-rf --trials 80
python3 scripts/hardware/check_v11_joint.py --compact-rf
python3 scripts/hardware/check_v11_compact_rf.py
python3 scripts/hardware/preview_v11_joint.py --compact-rf
```

Kaynak PDF'ler dağıtım paketine eklenmez. Üreteç mevcut kaynak manifestindeki SHA256 kayıtlarıyla çevrimdışı çalışabilir; bu işlem PDF'yi yeniden doğruladığını iddia etmez. İlk kaynak denetiminde URL'den indirilen PDF ve hash kaydı birlikte kontrol edilmelidir.
