# Hoparlör bilgileri düzeltilmiş KiCad projesi

**47 × 41 × 9,85 mm / kordon dahil en fazla 60 g hedefi devam ediyor.** Bu proje, son 241 parçalı native kartın hoparlör bilgilerini düzeltir. Yerleşim sonucu veya yeni bir donanım küçültmesi değildir.

[KiCad projesi](rehber-pico1.kicad_pro) · [PCB](rehber-pico1.kicad_pcb) · [Şema](rehber-pico1.kicad_sch) · [BOM](bom.csv) · [Denetim](reports/check.json)

LS401'in parça numarası ve footprint'i zaten PUI **AS01208MS-SC12-WP-R** idi. Buna rağmen BOM notu eski Same Sky hoparlörün 0,8 W / 1,5 g bilgisini, şema da eski parçanın veri sayfasını taşıyordu. PUI üretici belgesinin ilk sayfası yeniden indirildi ve görsel olarak incelendi: **8 Ω ±%15, nominal giriş gücü 0,3 W, maksimum giriş gücü 0,5 W, nominal kütle 0,8 g**. Kaynak, 17 Ekim 2022 tarihli B revizyonudur; PDF hash'i önceki incelemeyle eşleşir. [PUI veri sayfası](https://api.puiaudio.com/file/3227349b-f609-45d7-8701-506dd10fd557.pdf)

Doğru bilgiler `design.json`, BOM, hoparlör şeması ve PCB özelliklerine işlendi. Şemadaki ek alanlar gizlidir; sembol özelliklerinden görülebilir. Fiziksel parça değişmediği için bu düzeltme yeni bir 0,7 g kazanç anlamına gelmez. Toplam bileklik ağırlığı tartılmadı.

241 footprint'in bütün konumları, geometrileri, padleri, UUID'leri ve ağları önceki native projeyle aynı kalır. 779 bağlı pin-net, BOM/şema/PCB parça eşleşmesi ve XML netlist geri okuması geçti. KiCad 9.0.2 ERC **0 ihlal** verdi. Kart hâlâ yolsuzdur. [Kaynak ve değişiklik kaydı](manifest.json)

Eşleşen yazılım `release/firmware/pico1-wlp-ov3660-experimental` profilidir. 6 dB donanım kazancı için mevcut sayısal 3 dB telafisi korunur; firmware değiştirilmedi. Bu düzeltme gerçek hoparlörde güç, sıcaklık, ses anlaşılabilirliği veya mekanik yer değiştirme sınaması değildir. Maksimum güç, sürekli çalışma hedefi olarak kullanılmamalı.

Hoparlör temaslarının gövdeye göre konumu/polaritesi, yay baskısı ve akustik boşluk hâlâ doğrulanmadı. Üreticinin hoparlör IPX8 bilgisi bilekliğe aktarılmaz. Eski mekanik toplu modeldeki Same Sky kutusu da otomatik olarak düzeltilmiş sayılmaz; yeni mekanik birleştirme yapılmalıdır.

[Son bütün-parçalı arama](../charger-flexible-bootstrap/README.md) **65 çakışmalı** kalır; PCB'ye uygulanmadı. Önceki araştırma dosyaları, kaynak hash'lerini korumak için değiştirilmedi. Güncel hoparlör bilgileri için bu proje kullanılmalıdır; klasörün bağlı yerel kütüphanelerini içeren tüm dağıtım paketini birlikte taşıyın.

Yeniden üretim: `source scripts/env.sh`, `python3 scripts/hardware/build_v11_speaker_metadata.py`, KiCad XML netlist ve JSON ERC dışa aktarımı, ardından `python3 scripts/hardware/check_v11_speaker_metadata.py`.
