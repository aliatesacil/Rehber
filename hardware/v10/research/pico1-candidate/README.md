# PICO-1 işlemci adayı — 242 parçalı devre

Güncel hedef **47 × 41 × 9,85 mm**, kordon ve toka dahil **en çok 60 g**. Bu klasör, bu hedef için hazırlanan ayrı bir elektrik devresi adayıdır. **Tam yerleşim veya üretime hazır PCB değildir.**

[Gerçek MFF2 eSIM ile ayrı inceleme](../esim-mff2-placement/README.md), küçük U604 rezervini gerçek footprint ve iki kondansatörle değiştirir. Bu yeni koşullarla henüz bütün kart çözümü bulunamadı. Aşağıdaki 210/32 sonucu eski U604 rezervini kullanır; gerçek eSIM’in yerleştiği anlamına gelmez.

## Güncel yerleşim sonucu

[Yerleşim KiCad PCB'si](joint-placement/rehber-pico1-placement.kicad_pcb) ve [önizleme](joint-placement/preview.png): **210 gerçek footprint içeride / 32 dışarıda**. 242 parçanın tamamı dosyada korunur. Dışarıdaki 29 direnç/kondansatör ve üç kesinleşmemiş arayüz (J2, J701, U604), [eksik parça listesinde](joint-placement/remaining-parts.csv) bulunur. Bu üç arayüzün kart üzerindeki kutuları, gerçek footprint'in yerleştiği anlamına gelmez.

[Bağımsız KiCad denetimi](joint-placement/readback-check.json) bütün 242 parçanın pad/net/geometrisini, içerideki 909 padin kart sınırını, beş SiP/GNSS, 30 güç, 16 kamera ve altı LTE yakınlık koşulunu doğrular. Üç RF ve üç delik karşı yüz rezervi, beş yükseklik/yüz kuralı ve iki motor bağlantı bölgesi korunur. Eksik parça, yanlış besleme neti ve kaydırılmış kondansatörle yapılan üç olumsuz deneme denetim tarafından reddedildi.

Yeni [yerleşim modeli](whole-board-cp/problem.json), 190 giriş ve 54 zorunlu giriş içerir; bazı girişler birlikte taşınan güç/kamera gruplarıdır. Kalan girişler arama açısından isteğe bağlıdır, elektrik devresinden çıkarılamaz. 186 giriş, önceki sabit alanlar ve engeller aynen korundu. U201/C201/C202/L203 için gerçek footprint'ten 32 yön seçeneği yeniden üretildi. SiP'in içindeki kristal ve besleme ağına ait eski koşullar kaldırıldı; iki GNSS koşulu korundu. Harici C202 için U201 pin 2/3'e aynı yüzde en çok 1,5 mm L1 uzaklık ve C201–C202 arasında en çok 3 mm L1 uzaklık **proje hedefidir**, üreticinin verdiği mesafe değildir. Bunlar bakır yol uzunluğunu veya toprak dönüşünü kanıtlamaz.

55 saniyelik, eski zorunlu grupları sabitleyen arama 203/39; bu konum kısıtlarını kaldıran 120 saniyelik arama 208/34 sonucunu verdi. Altı deterministik doldurma denemesi ek parça yerleştiremedi. Daha sonra doğrulanmış 54 zorunlu girişi sabitleyip tüm 136 pasif girişi birlikte yeniden düzenleyen 150 saniyelik arama **210/32** sonucunu verdi. Bu sonuçlar optimum veya fiziksel imkânsızlık kanıtı değildir. Toplam kutu alanı alt sınırı 1053,35 mm², sabit alanlar sonrası iki yüzde toplam alan 1144,36 mm²'dir; pozitif alan farkı bütün şekillerin yerleşebildiği veya yolların çizilebildiği anlamına gelmez.

Mevcut şema adayı ve aşağıdaki devre açıklaması değişmedi. Yerleşim dosyasındaki C201/C202 artık kart içindedir; kök klasördeki ilk devre adayında dışarıda bekleyen konumları korunur. Tam yükseklik, yollar, antenler, üretim, fiziksel çalışma ve 60 g hâlâ açık.

KiCad 9'da [projeyi](rehber-pico1.kicad_pro), [şemayı](rehber-pico1.kicad_sch) veya [PCB'yi](rehber-pico1.kicad_pcb) açın. Kütüphane yolları diğer proje klasörlerine de bağlıdır; ZIP'in tamamını çıkartın. PCB'de kart dışında bekleyen parçalar vardır; C201 ve C202 özellikle yeniden yerleştirme için dışarı alınmıştır. Yollar çizilmemiştir.

## Değişiklik

U201 için **ESP32-S3-PICO-1-N8R2** kullanıldı. Bu varyant 8 MB flash ve 2 MB Quad PSRAM içerir; mevcut firmware'in 35 GPIO ataması aynı fiziksel pinlerde korunur. N8R8, kullanılan GPIO33–37 nedeniyle doğrudan alternatif değildir. Kaynak: [Espressif v1.2 veri sayfası](https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf), pin tablosu ve basılı 28–30. sayfalar.

Paket içindeki kristal, besleme ve RF devreleri nedeniyle Y201, L201, L202, C203–C209, C212 ve C213 kaldırıldı: 254 yerine **242 parça**. Harici reset, başlangıç dirençleri ve anten ayar ağı korundu. Pin 2/3 doğrudan MCU_3V3'e bağlanır; 29, 53 ve 54 boş bırakılır. L203 eski referans adını koruyan 0 Ω seri RF ayar direncidir; anten uyumu doğrulanmış değildir.

C201, referans devredeki 22 µF giriş kapasitesi için **TDK C1608X5R1A226M080AC** adayıdır; C202 100 nF kalır. [Üretici sayfası](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X5R1A226M080AC) 22 µF ±%20, 10 V, X5R ve azami 1,8 × 1,0 × 1,0 mm ölçülerini verir. 3,3 V altında etkin kapasite, sıcaklık/yaşlanma ve geçici yük davranışı henüz doğrulanmadı.

## Doğrulama ve sınırlar

[Makine denetimi](reports/candidate-check.json): 242 şema bileşeni / 242 PCB footprint'i; **783 bağlı pin-net eşleşmesi**, firmware ile **35 GPIO eşleşmesi**, değiştirilmemiş **239 footprint geometrisi**, ERC **0 hata / 0 uyarı**. Üç değişen footprint U201, C201 ve L203'tür. Ana sayfa ve değişen üç alt sayfa SVG olarak görüntülendi. ERC sonucu elektriksel performans veya üretilebilirlik onayı değildir.

SiP gövdesinin azami yüksekliği 1,06 mm'dir. Projedeki 0,15 mm lehim payıyla 1,21 mm; C201 için aynı hesap 1,15 mm verir. Her ikisi de mevcut alt yüz için hesaplanan 1,40 mm sınırının altındadır. Bu yalnız iki parça için koşullu yükseklik kontrolüdür; tüm kartın montajını, toleranslarını veya kasaya sığmasını doğrulamaz.

**U201 lehim alanı proje türetimidir.** Üretici paket çizimindeki 0,4 mm aralık ve 4,1 mm azami merkez pad esas alındı; üretici tarafından onaylanmış PCB land pattern olduğu iddia edilmez. Lehim şablonu, merkez pad/via tasarımı, toprak ve RF yolları, termal davranış ve üretim doğrulaması açık. C201 pedleri üreticinin 0,6–0,8 mm reflow aralıklarından 0,7 mm seçilerek oluşturuldu.

Önceki incelemedeki küçük direnç, hoparlör ve diğer parça adayları bu devreye aktarılmıştır; onların açık doğrulama işleri de sürer. Önceki **206 içeride / 48 dışarıda** sonucu bu yeni devre için geçerli bir yerleşim sonucu değildir. Kamera, GNSS ve LTE/eSIM devreleri korunur; Türkiye IMEI/eSIM aktivasyonu, fiziksel çalışma, pil süresi ve 60 g henüz doğrulanmadı. Firmware GPIO uyumu denetlendi; [ayrı 8 MB / 2 MB Quad PSRAM profili](firmware/README.md) derlendi. Açılış bellek kontrolü düzeltildi; fiziksel çalışma henüz denenmedi.

## Yeniden üretme

Proje kökünde, KiCad 9 ortamıyla:

```bash
source scripts/env.sh
python3 scripts/hardware/build_v11_pico1_candidate.py
kicad-cli sch export netlist --format kicadxml -o hardware/v10/research/pico1-candidate/candidate.net.xml hardware/v10/research/pico1-candidate/rehber-pico1.kicad_sch
kicad-cli sch erc --format json -o hardware/v10/research/pico1-candidate/reports/erc.json hardware/v10/research/pico1-candidate/rehber-pico1.kicad_sch
kicad-cli sch export svg -o hardware/v10/research/pico1-candidate/preview/ hardware/v10/research/pico1-candidate/rehber-pico1.kicad_sch
python3 scripts/hardware/check_v11_pico1_candidate.py
```

Yapıcı betik aday PCB'yi yeniden oluşturur; ileride elle yapılmış yerleşim değişikliklerinin üzerine çalıştırılmamalıdır. Yerleşim modeli ve bağımsız KiCad denetimi artık yukarıdaki ayrı dosyalarda hazırdır. Sonraki adım kalan 29 R/C ile üç gerçek arayüzü çözmek, besleme/RF/üretim gereksinimlerini ve bütün yükseklikleri doğrulamaktır.

Yerleşim sonucunu kayıtlı çözümden yeniden üretmek için:

```bash
source scripts/env.sh
python3 scripts/hardware/check_v11_pico1_model.py
python3 scripts/hardware/apply_v11_pico1_placement.py --solution solution-passive-repack.json
python3 scripts/hardware/check_v11_pico1_placement.py
python3 scripts/hardware/preview_v11_pico1_placement.py
python3 scripts/tests/test_v11_pico1_readback.py
```

`prepare_v11_pico1_placement.py` modeli yeniden üretir; `solve_v11_power_groups.py` OR-Tools ortamında çalışır. Yeni aramalar için `whole-board-cp/verified-best-hint.json` mevcut doğrulanmış sonucu içerir. Sadece süreyi uzatmak yerine, arama bölgesi veya donanım gerekçesi belirlenerek ilerlenmelidir. `apply_v11_power_solver.py` eski 254 parçalı devreyi kullandığından bu varyanta uygulanmaz.
