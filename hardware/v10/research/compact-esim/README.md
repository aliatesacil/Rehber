# Küçük eSIM alanı — ST4SIM-300M WLCSP adayı

**6 Ekim devam çalışması:** [24 ped ve bağlantı yolları bulunan ayrı inceleme kartı](../esim-wlcsp-escape/README.md) eklendi. ERC/DRC ve yol bağlantısı denetlendi; A1 yönü ve üretim süreci hâlâ doğrulanmadı. Aşağıdaki eski çalışma yalnız kutu modelini anlatır; tarihsel alan potansiyeli ana kartta kazanılmış alan değildir.

47 × 41 × 9,85 mm hedefinde eSIM için daha küçük paket incelendi. **Aktif ST4SIM-200M devresi değiştirilmedi.** İnceleme PCB'sinde eski U604 elektrik footprint'i dışarıda durur; içeride yalnız yeni paket için bir alan kutusu vardır. Bağlı WLCSP footprint'i veya üretime hazır pin yerleşimi yapılmadı.

[KiCad inceleme kartı](joint-placement/joint-xy-review.kicad_pcb) · [İki yüzün görünüşü](joint-placement/preview.png) · [Sayısal inceleme](screen.json) · [Bağımsız kontrol](check.json).

ST'nin [DB5207 Rev5](https://www.st.com/resource/en/data_brief/st4sim-300m.pdf), tablo 8/9/13 verileri: WLCSP24 en çok 1,837 × 2,614 × 0,330 mm; adım 0,400 mm; pad 0,225 mm; maske açıklığı 0,275 mm; önerilen yol 0,080 mm. Pin işlevleri screen.json'da kayıtlıdır. Aynı kaynak 100 nF + 1 µF besleme süzmesi önerir. Beş kullanılmayan IO ile iki I²C pini için son bağlantı kararı verilmedi. Pin tablosundaki diğer toplar GND olarak kaydedildi. PDF metni okunabildi; indirme ve görsel pin yönü kontrolü tamamlanamadı.

[ST ürün sayfasında](https://www.st.com/en/secure-mcus/st4sim-300m.html) aile aktif ve SGP.32 v1.2 olarak listeleniyor. Görünen ST4SI3M004600HFW sipariş kodu büyük MFF2 paketidir; WLCSP sipariş kodu olarak kullanılamaz. Küçük paket için operatör profilli kesin SKU, bootstrap/eIM/IPA düzeni, modem uyumu ve Türkiye kabulü açık. Bu eSIM araştırması cihazın Türkiye IMEI uygunluğunu kanıtlamaz; önceki SGP.02 kurulumunun doğrudan taşınacağı varsayılmadı.

## Alan hesabı ve KiCad sonucu

Azami gövdeye kendi 0,25 mm çevre payımız ve 0,05 mm courtyard çizgisi eklendi; mikrometreye dışa yuvarlama ile **3,164 × 2,388 mm** kutu ayrıldı. Bu montaj payı üretici onayı değildir. U604'ün eski merkez/yüzü korundu; lehim pedlerinden çıkış yollarına veya ilave via'lara ayrı alan eklenmedi.

| Ölçüt | Önceki direnç + MHF4 çalışması | Küçük eSIM alanı eklenince |
|---|---:|---:|
| Gerçek footprint içeride | 156 | 176 |
| Gerçek footprint dışarıda | 97 | 77 |
| Kutu modelinin alan açığı | 68,2180 mm² | 35,7012 mm² |
| Pah alanının tamamı geri verilse bile açık | 56,2180 mm² | 23,7012 mm² |

Yerel kutu farkı **32,516868 mm²**. 80 aynı tür deterministik denemenin en iyisi seed33 oldu. Sayılardaki iyileşme ayrıca farklı paketleme sırasının etkisini içerir; 20 footprint artışını kesintisiz 20 parça alanı garantisi olarak yorumlamayın. U604 yeni pinli parça olarak sayılmadı. 253 eski/ek RF footprint korunur; bunların 77'si hâlâ dışarıdadır. J2, J701 ve U604 yalnız içeride ayrılan kutularla temsil edilir.

Bağımsız KiCad geri okuması bütün mevcut pad-net eşleşmelerini, kutular arası çakışmayı, üç karşı yüz RF yasağını ve içerideki 795 padin köşelerini kontrol etti. Aktif PCB'nin SHA256 değeri değişmedi. Yeni WLCSP bağlantılarının elektriksel kontrolü yapılmış değildir; fiziksel pad konumları henüz oluşturulmadı. Önceki yollar inceleme kopyasında kaldırılmıştır.

## Üretim ve bağlantı sınırı

Kendi hesaplamamızda komşu ped kenarları arası boşluk 0,175 mm. 0,080 mm yolu iki farklı ağdaki pad arasından düz geçirmek, her yanda en fazla **0,0475 mm açıklık** bırakır. Projenin varsayılan 0,20 mm yol + iki tarafta 0,15 mm açıklık isteği toplam 0,50 mm; bu koridora sığmaz. Varsayılan 0,30 mm mikrovia bakırı da 0,225 mm pad içine tamamen sığmaz. Projede 0,20 mm asgari mikrovia değeri bulunması, dolgu/kapama/katman geçişi veya üretici onayı değildir.

Bu, bütün çıkış yollarının imkânsız olduğunun kanıtı değildir. Via-in-pad/mikrovia veya farklı kaçış yönleri gerçek pin yönü ve üretici süreciyle çizilmelidir. Bu yollar için ilave yer gerekirse kutu hesabındaki kazanç azalır. Besleme filtresindeki mevcut 680 nF sapması da bu yeni parçada kendiliğinden çözülmez. Kasa yüksekliği, antenler, pil, toleranslar ve kordon dahil 60 g henüz doğrulanmadı.

## Diğer araştırma sonucu

100 nF kondansatörlerin önceki bias incelemesi korunur; toplu küçültme yapılmadı. Yeni bakılan [TDK C0603C0G1H150J030BA](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603C0G1H150J030BA) sayfası **Production (NRND)** gösterdiğinden bu 15 pF parça yeni tasarıma seçilmedi. Burada kondansatörlerden alan kazancı yazılmadı.

Yeniden üretim:

```bash
python3 scripts/hardware/screen_v11_compact_esim.py
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --esim-envelope --trials 80
python3 scripts/hardware/check_v11_joint.py --esim-envelope
python3 scripts/hardware/check_v11_compact_esim.py
python3 scripts/hardware/preview_v11_joint.py --esim-envelope
```

SVG önizlemesi doğrudan raporun ölçülü kutularından üretilir. PNG, aynı SVG'nin CairoSVG çıktısıdır.

## 4 Ekim 2026 arayüz kontrolü

[Kaynak ve karar kaydı](interface-research.json): ST çalışanının [12 Haziran açıklaması](https://community.st.com/interface-and-connectivity-ics-52/are-st4sim-300m-with-bootstrap-profiles-available-165991), ST4SI3M004600HFW kodunda ön yüklü profil olmadığını söylüyor. Q4 için belirtilen plan, bugün profilli ürün teslim edildiğinin kanıtı değildir. Alternatif internet ve eIM kurulumu gerekir.

[Infineon OC1230 veri sayfası](https://www.infineon.com/assets/row/public/documents/30/49/infineon-oc1230-datasheet-en.pdf) Rev1.2, basılı 29–30. sayfalarda çalışma aralığını 1,08–1,98 V, mutlak azami beslemeyi 2,5 V verir. Mevcut 1,8/3 V modem SIM arayüzüne doğrudan seçilmedi; başlangıç ve hata toparlanması dahil 1,8 V garantisi gerekir. SGP.22 profil yönetimi ve paket sürümü farkı da açık. Yerel PDF indirmesi boş döndüğünden görsel pin denetimi yapılmış sayılmadı.

PICO-1 ile açılan alanda [gerçek MFF2 eSIM yerleşimi](../esim-mff2-placement/README.md) ayrı inceleniyor. Bu çalışma küçük WLCSP kutusunu kaldırıp mevcut U604 pad/net geometrisini kullanır; eSIM sipariş/profil ve Türkiye uygunluğunu onaylamaz.
