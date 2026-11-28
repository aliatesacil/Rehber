# Küçük sağlık arayüzleri ve kısmi PCB

[KiCad projesi](rehber-v14-health-compact.kicad_pro) artık [gerçek PCB dosyasını](rehber-v14-health-compact.kicad_pcb) içerir: **341 şema referansı / 312 PCB ayak izi**. U1503 ve U1504 için küçük WLCSP seçenekleri eklendi. **Diğer 29 sağlık referansının ayak izi eksiktir.** Yeni iki çip kart/gövde sınırının dışında, x=250 mm inceleme konumundadır; tam sığma gösterilmedi. Önceki aşamalar değiştirilmedi.

| Referans | Yeni sipariş kodu | İşlev |
|---|---|---|
| U1503 | TCA9406YZPR | Ana 3,3 V I²C → 1,8 V hub |
| U1504 | TXS0102YZPR | 3,3 V MCU ↔ 1,8 V MFIO |

İki paket aynı YZP0008 çizimini ve kameradaki U708 ile aynı ayak izini kullanır. Üreticinin azami paket kutusu 0,918 × 1,918 × 0,5 mm; ball aralığı 0,5 mm'dir. Kaynaklar: [TCA9406 Rev G](https://www.ti.com/lit/ds/symlink/tca9406.pdf), pin tablosu basılı5, paket/land/stencil sayfa35–37; [TXS0102 Rev L](https://www.ti.com/lit/gpn/TXS0102), pin tablosu basılı3 ve YZP ek çizimleri sayfa34–36. Çizim 4223082/A07/2016. Kaynak tabloları metinden karşılaştırıldı; kaynak PDF'nin görsel çapraz kontrolü hâlâ bekliyor.

[PCB'den üretilen yakın görünüş](preview/pcb/compact-pair-detail.png), yerel native ayak izinden okunmuş Cu/paste/pin konumlarını gösterir. 8 adet Ø0,23 mm Cu land ve ayrı 0,25 mm paste açıklığı vardır; paste köşe yarıçapı 0,05 mm'dir. Maskenin 0,04 mm radyal payı proje seçimidir. Lehimleme/maske/stencil ve üretici süreç kabulü doğrulanmadı; model bir montaj onayı değildir.

DCU ve YZP pin numaraları aynı değildir. Her iki arayüz için dönüşüm: 1→A1, 2→B1, 3→C1, 4→D1, 5→D2, 6→C2, 7→B2, 8→A2. Yeni native netlistte 16 terminal, pin işlevi–ağ eşleşmesi korunarak doğrulandı. TXS'nin kullanılmayan kanalı A2/D2 ball'larında NC kalır; MFIO yolu A1/D1'dir. I²C çevirici ile TXS'nin OE girişi C2'dir. DQE paketinin farklı pin numaraları bu çizime taşınmadı.

TXS0102DQER alternatifi 0,4 mm yüksekliğiyle daha incedir; 0,35 mm pitch ve farklı pin/land düzeni gerektirir. Bu aşamada ortak 0,5 mm YZP üretim/escape düzeni seçildi; DQE uygulanmadı. **YZP'nin 0,5 mm azami yüksekliği önceki 0,49 mm üst bölüm tahsisini karşılamaz.** Bu iki çip o bölüme yerleştirilmiş sayılmaz; yeniden yerleşim gereklidir.

[Native kontrol](native-check.json): önceki 310 footprint'in geometrisi, değerleri, konumları ve yolları korundu. Zone tanımları, kart kenarı ve diğer çizimlerin UUID/sınırları karşılaştırıldı. Beş MCU sağlık pad'i yeni ağlarına bağlandı; güncel firmware'deki 56 GPIO'nun tamamı yeni fiziksel U201 pad-net eşleşmesine uyar. Yeni iki IC'nin 16 numaralı Cu land'i ve 16 ayrı, adsız paste açıklığı gerçek PCB tekrar açıldıktan sonra kontrol edildi. Paste açıklıklarına ağ verilmedi. Şema–PCB sembol yolları root/hiyerarşi/sembol UUID'leriyle eşleşir.

[PCB eşleme kaydı](pcb-synchronization.json): eski 97 NC pad'e şemadaki tekil NC ağ adları verildi; fiziksel bakır/yol eklenmedi. KiCad'ın slash içeren NC adları için `{slash}` yazımı kullanıldı. J1/TP1101/TP1102'nin BOM bayrakları şemayla eşlendi. C501/C502/C718/C719 şema footprint kimlikleri PCB'de zaten kullanılan NoSilk varyantlarına, U909'un PCB kütüphane öneki mevcut şema kimliğine eşlendi. Bu işlemler parça geometrisini değiştirmedi. Eski koşullu DRC kuralları kaynak dosyadan byte düzeyinde korunarak taşındı; kurallar gevşetilmedi.

[KiCad kuralları](rule-check-summary.json): **ERC0; DRC307 bulgu; 499 unconnected_items; şema–PCB parity yalnız29 eksik footprint**. Kalan parity bulguları bu29 sağlık referansıdır. Yeni yol çizilmedi; 499 sayısı KiCad DRC'nin öğe sayısıdır, tamamlanmış bağlantı veya önceki başka grafik metriğine göre yönlendirme kazancı değildir. Kart üretime hazır değildir.

Yerel courtyard merkez çizgisi kutusu karşılaştırmasında mevcut DCU kütüphane örneği 4,56 × 2,5 mm, YZP adayı 1,5 × 2,5 mm'dir. İki arayüz için kutu farkı 15,3 mm² olur. Bu, tüm kartta kazanılmış kullanılabilir alan veya mevcut alan açığının kapandığı anlamına gelmez; gerçek escape/via/kapasitör/anten ve montaj payları gerekir. Paket küçülmesi için gram cinsinden ölçüm yapılmadı.

[GPIO başlangıç yazılımı](../../stm32u575-vitals-pins/README.md) korunur; MCU pin adları ve mantık sinyalleri bu paket değişiminde değişmedi. Sensör/hub protokolü, rail izleme, optik LED/fotodiyot ve IMU/algoritma, akım/ısınma/RF/başlangıç transient'i ve gerçek sağlık ölçümü açık. 47 × 41 × 9,85 mm, kordon/toka dahil ≤60 g hedefi korunur; servo/kamera/batarya ana gövdededir. Önceki57,4g mekanik bütçe sağlık donanımını içermez. Tam yerleşim, yollar, gerçek ağırlık/pil süresi, ergonomi ve servo sıkışma/tutma/dayanıklılık tamamlanmadı.

Yeniden üretim: yerel KiCad Python/runtime ortamıyla `scripts/hardware/build_wrist_vitals_compact.py`, `scripts/hardware/check_wrist_vitals_compact.py`, `scripts/hardware/audit_wrist_vitals_compact.py`, `scripts/hardware/render_wrist_vitals_compact.py`. Çalıştırma ortamı `LD_LIBRARY_PATH=/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu`, `PYTHONPATH=/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages`, `KICAD9_SYMBOL_DIR=/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols` kullanır. İnceleme paketi yerel kütüphaneleri içerir; KiCad runtime/önceki araştırma girdileri ayrı gereklidir.
