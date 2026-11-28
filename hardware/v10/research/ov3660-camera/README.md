# OV3660 kamera: şekil üzerinden yerleşim adayı

**Sonraki yazılım güncellemesi:** [Deneysel OV3660 profili](../ov3660-profile/README.md) artık 0x3C/16 bit SCCB ve harici 1,5 V güç sırasını destekler. Aşağıdaki eski yazılım eksikleri araştırmanın yapıldığı durumu anlatır; varsayılan firmware ve aktif kart OV2640 olarak kalır. [IADIY DCM3M120M7](../iadiy-camera/README.md) ayrı bir sipariş ailesi adayıdır; bu Seeed çizimiyle eşdeğer sayılmadı.

**Sonraki montaj denetimi düzeltmesi:** Buradaki 230/24 sonucu J201 deliklerinin karşı yüzünü ve U202/U501 alt yüz yüksekliğini hesaba katmıyordu. [Bu kuralları uygulayan güncel inceleme](../assembly-clearance/README.md) 221/33 verir. Bu dosya önceki şekil araştırmasının kaydıdır; tam montaj kanıtı olarak kullanılmamalıdır.

**Mekanik inceleme; aktif M0031 kamera değiştirilmedi.** Önceki küçük parça/hoparlör seçenekleriyle aynı inceleme kartında, kamera gövdesi ve açılmamış esnek bağlantısı ayrı alanlara ayrıldı. Kablo altına parça veya katlanmış kablo kazancı yazılmadı.

- [KiCad projesi](joint-placement/joint-xy-review.kicad_pro), [PCB](joint-placement/joint-xy-review.kicad_pcb), [görünüş](joint-placement/preview.png).
- [Kaynak çizimden aktarılan veri](source.json), [pin/optik/uyumluluk değerlendirmesi](screen.json), [bağımsız PCB kontrolü](joint-placement/readback-check.json).

## Yerleşim

80 sıralama sonunda **230 gerçek footprint içeride, 24 dışarıda** kaldı; toplam 254. Önceki sonuç 192/62 idi. Kart sınırları içinde kamera tahsisinin azalması 59,246 mm². Toplam alan açığı sıfır; modelde 58,932 mm² alan artıyor. Ancak kalan alanın şekli 21 dirence yer vermedi; J2/J701/U604 elektrik footprint'leri de aday alan kutularıyla temsil edildiği için dışarıdadır. Bu sonuç tam yerleşim değildir. Daha fazla deneme yapılmadan geometrik imkânsızlık sonucu da çıkarılamaz.

951 padin sınır kutusu köşeleri, bütün pin/net eşleşmeleri, üç karşı yüz RF yasağı ve alan hesabı kontrol edildi. Çakışma bulunmadı. Yükseklikler, yollar, anten, şarj tutucusu, ses haznesi ve tam montaj dahil değildir. Aktif PCB'nin SHA256 değeri değişmedi.

## Kaynak ve seçim sınırı

Seeed'in [30 Haziran 2025 değişiklik bildirimi](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/PCN-XIAO_ESP32-S3_Sense_Series_Camera_Upgrade.pdf), kendi XIAO Sense ürünlerinde OV2640 üretiminin sona ermesi nedeniyle OV3660'a geçildiğini bildiriyor. Bu, Arducam M0031'in stok veya satış durumunu tek başına kanıtlamaz. M0031 üretici sayfası hâlâ erişilebilir. Yeni seçimde sensör ömrü ayrıca doğrulanmalı.

Seeed'in yayımladığı [OV3660 modül çizimi](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/new-res/OV3660_Camera_Module_Specification.pdf) görsel incelendi: gövde 8 × 8 mm, toplam zarf 21,2 × 12,5 × 5,3 mm. Çizimdeki tolerans ve ilave varsayımsal montaj payıyla üç bitişik alan kutusu oluşturuldu. Ölçüsüz boyun geçişi için genişletilen omuz bir proje varsayımıdır; üreticinin onayladığı montaj sınırı değildir. Tam sipariş kodu, kontrollü güncel çizim, kontak geometrisi ve eşleşen soket henüz yoktur. Açılmış kablonun mevcut J701'e ulaşması da çözülmedi.

## Elektrik ve firmware geçişi

24 mantıksal pinin işlev/net eşleşmesi mevcut J701 ile uyuşuyor; bu fiziksel soket uyumluluğu değildir. [OV3660 sensör veri sayfasına](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/OV3660_datasheet.pdf) göre çekirdek 1,5 V ister; mevcut 1,3 V besleme uymaz. Harici çekirdek beslemesinde sıra DOVDD → AVDD → DVDD'dir. Mevcut OV2640 sırası farklıdır. Dahili regülatör bağlantısı belirlenmeden harici kaynağa karar verilmemeli.

SCCB adresi 0x3C ve register adresi 16 bittir; mevcut `CameraSccb.cpp` yalnız 0x30'a izin verir ve 16 bit işlemleri reddeder. Güç sırası, reset/beklemeler, kimlik denetimi ve sürücü birlikte güncellenmelidir. KiCad inceleme dosyasında bu uyumsuzluk açıkça yazılıdır. Dosyadaki mevcut 1,3 V devreyi bu kameraya bağlamayın. 2 MB PSRAM ve 512 KiB JPEG sınırı ayrıca gerçek ayrıntılı görüntülerle sınanmalıdır.

## Yazı okuma ödünleşimi

Çizimdeki geniş açıyla ideal perspektif hesabı yapıldı; odak veya OCR testi değildir. 150 mm uzaklıkta 3 mm örnek ayrıntı, mevcut dar açılı M0031 modelinde yaklaşık 41 pikselken adayda tam 2048 genişlikte yaklaşık 22 piksel olur. Mevcut 1600 genişlik ayarında yaklaşık 17 piksele iner. Daha yüksek sensör çözünürlüğü tek başına daha iyi yazı okuma sağlamaz. Odak mesafesi, pencere etkisi, hareket ve lens bozulması doğrulanmalıdır.

Bu adayın yüksekliği daha elverişlidir, fakat yerleşim kazancı için okuyabilirliği kaybetmek kabul edilmez. Aynı montajla daha dar açılı lens seçeneği veya doğrulanmış yakın çekim performansı gerekir. Henüz kütle ya da çalışma süresi kazancı yazılmadı.

## Yeniden üretme

```bash
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --ov3660-outline --trials 80
python3 scripts/hardware/check_v11_joint.py --ov3660-outline
python3 scripts/hardware/preview_v11_joint.py --ov3660-outline
python3 scripts/hardware/screen_v11_ov3660.py
```

Aktif kamera, firmware ve üretim seçimi aynı kaldı. Bu dosya çizime dayalı mekanik alternatifi ve geçişin gerektirdiği değişiklikleri birlikte tutar.
