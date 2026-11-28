# LTE beslemesine yakın kondansatörlerle yerleşim

Bu ayrı KiCad çalışması 47 × 41 × 9,85 mm hedefini kullanır. Altı modem besleme kondansatörü, modemin VBAT42/43 pedlerinin arkasında alt yüze sabitlendi. İşlemci U201 alt yüzde yeniden yerleştirilebilir. Aktif elektrik PCB'si, yazılım ve kasa modeli değiştirilmedi; kasa içindeki eski işlemci kutusu bu çalışma için geçerli değildir.

## Güncel sonuç

**233 gerçek footprint içeride, 21 dışarıda:** 18 kondansatör ve J2/J701/U604 arayüzleri. 512 denemelik ilk arama (seçilen seed 120) 228/26 verdi. Ardından 120 saniyelik CP-SAT araması, 171 serbest R/C'nin 148 yerine 153'ünü yerleştirdi. FEASIBLE sonucu optimum kanıtı değildir.

957 yerleştirilmiş padin dört köşesi gerçek PCB sınırı içinde; aynı yüz alan kutularında çakışma yok. 254 pin-net haritası, 109 modem pedi ve 16 kamera çifti kontrol edildi. CP-SAT adımında 80 gerçek sabit parça ile 86 sabit alan kutusu değişmedi. On göreli kütüphane yolu çözümlendi. Kısa başarısız denemenin önceki dosyaları bozmadığı ayrıca denetlendi; bu denetimin hash'leri CP-SAT öncesi dosyalarındır.

İşlemci merkezi, kasa koordinatlarında (29,5; 13,0) yerine **(37,119; 14,827) mm**, alt yüzdedir. C15 ve C16 için önceki 32,272 / 27,584 mm yatay uzaklıklar 1,080 / 1,678 mm oldu. C17 ve C601–C603 önceki çalışmada kart dışındaydı; sahneleme uzaklıkları fiziksel tasarım ölçüsü olarak kullanılmaz.

[KiCad PCB](joint-placement/joint-xy-review.kicad_pcb) · [Bütün kart kontrolü](joint-placement/readback-check.json) · [LTE yakınlık kontrolü](lte-bypass-check.json) · [CP-SAT bağımsız kontrolü](solver-readback-check.json) · [Dışarıda kalanlar](remaining-passives.csv).

![Gerçek pedlerle LTE yakınlığı](closeup.png)

![Bütün kart yerleşimi](joint-placement/preview.png)

Tam yerleşim ve yönlendirme tamamlanmadı. C5/C8/C10/C18/C20 gibi başka güç kondansatörleri, MCU/GNSS/ses bypassları ve SIM kapasitesi hâlâ dışarıda veya yakınlıkları belirsiz. Bunları kaldırmak çözüm değildir. Bir sonraki yerleşim adımına güç dönüştürücü akım döngüleri ve diğer entegre besleme grupları eklenmelidir.

## Elektriksel gerekçe ve sınırlar

[Quectel EG800Q V1.1 bölüm 3.4, basılı sayfa 27–28](https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf), 3,3–4,3 V besleme ve en az 2 A kaynak ister. Yaklaşık 100 µF toplu kapasiteye ek olarak 100 nF / 33 pF / 10 pF filtrelerinin VBAT'a yakın yerleşmesini ve en az 2 mm besleme izi önerir. Kaynakla tasarım tercihlerinin ayrımı [source.json](source.json) içindedir.

Bu denemede C601–C603 için en yakın VBAT pediyle **1,6 mm**, C15–C17 için **2,5 mm** yatay mesafe hedefi seçildi. Bu sayılar ve karşı yüz tercihi üreticinin sayısal sınırı değildir. Her altı ayak izi, değer ve pin/net bağlantısı korunur. Üç 47 µF'nin nominal toplamı, gerilim altında 100 µF etkin kapasite sağlandığını kanıtlamaz.

Yakınlık hesabı iki yüzün XY izdüşümüdür. Via ve toprak dönüşü, besleme genişliği/darboğazları, akım döngüsü empedansı, kondansatör yükseklikleri, etkin kapasite/ESR ve 2 A yük geçişi henüz doğrulanmadı. Bu çalışma yerleşim koşulunu düzeltir; besleme performansı onayı değildir.

## Korunan koşullar

- 254 gerçek footprint ve pin-net eşleşmeleri; üç arayüz hâlâ yalnız aday alan kutusudur.
- Modemin 109 gerçek pedi ve azami gövde çevresindeki montaj alanı.
- Kamera devresindeki 16 yakın besleme çifti ve üç koşullu küçük LDO çıkış kondansatörü.
- Üç RF ve üç servis deliği karşı yüz boşluğu, beş yükseklik/yüz kuralı ve iki motor çıkış bölgesi.
- Hiçbir devre elemanı sığdırmak için kaldırılmadı. Eski bakır yalnız inceleme kopyasında kaldırılır.

## Yeniden üretme

```sh
source scripts/env.sh
python3 scripts/hardware/prepare_v11_ldo_packing.py --lte-bypass
python3 scripts/hardware/pack_v11_joint.py --lte-bypass --trials 512
python3 scripts/hardware/check_v11_joint.py --lte-bypass
python3 scripts/hardware/check_v11_camera_cells.py --lte-bypass
python3 scripts/hardware/check_v11_lte_bypass.py
python3 scripts/hardware/preview_v11_joint.py --lte-bypass
python3 scripts/hardware/preview_v11_lte_bypass.py
```

Proje ve kütüphane ayarları komşu `camera-ldo-packing/joint-placement` çalışmasıyla aynı göreli dizin yapısını kullanır. Paket açıldığında bu kardeş dizinleri birlikte tutun.

İsteğe bağlı ikinci adımda sabit koşulları koruyarak kalan R/C parçaları için süre sınırlı CP-SAT araması yapılabilir:

```sh
python3 scripts/hardware/prepare_v11_passive_solver.py --lte-bypass
# OR-Tools 9.14.6206 kurulmuş ayrı Python ortamıyla:
python scripts/common/solve_v11_passives.py hardware/v10/research/lte-bypass-packing/cp-sat/problem.json --seconds 120
# Tekrar KiCad Python ortamıyla:
python3 scripts/hardware/apply_v11_passive_solver.py --lte-bypass
# İyileştirme uygulandıysa ayrıca:
python3 scripts/hardware/check_v11_ldo_packing.py --lte-bypass
```

Yalnız daha çok R/C yerleşen doğrulanmış çözüm uygulanır; önceki dosyalar `cp-sat/baseline` altında korunur. Sonrasında yukarıdaki üç yerleşim kontrolü tekrarlanmalıdır. Çözücü durumunun FEASIBLE olması en iyi çözümün bulunduğunu göstermez. Bütün parçaların yerleşmesi bile tek başına tam yönlendirme veya kasa uyumu onayı değildir.
