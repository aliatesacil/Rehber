# LIS2DW12 PCB ayak izi adayı — v23

24 Ekim 2026. `rehber-v23-health-motion-land.kicad_pro` dosyasını KiCad 9 ile açın. Bu kopya, v22 besleme izleme devresine U1561 LIS2DW12TR ayak izini ekler. Sensör inceleme için **x310/y145 mm, gövde dışında** durur; yerleşmiş ürün değildir. Batarya, servo ve kapalı kamera ana gövdede kalmalıdır; 47 × 41 × 9,85 mm / toplam60 g uyumu kanıtlanmadı.

354 şema elemanından353'ünün PCB ayak izi var; Y1501 kristalinin gerçek parça seçimi ve ayak izi açık. Önceki352 ayak izinin tüm S-ifadesi, eski pin–işlev–ağ eşleşmeleri, yollar/vialar/bölgeler/kenarlar ve üretim kuralları korunur. U1561'in12 fiziksel pedi şemayla eşleşir; NC/INT1/INT2 yolları çekilmez. Sürücü FIFO'yu sorgular; hareket sensörü çıktısı henüz sağlık merkezine verilmez.

## Geometri ve kaynak

[ST DS11811 Rev9](https://www.st.com/resource/en/datasheet/lis2dw12.pdf), sayfa4 pin tablosu ve sayfa56 Şekil18/DM00170568_7 incelendi. Doğrudan ST indirmesi zaman aşımına uğradı; aynı ST belgesinin üçüncü taraf kopyası görsel olarak kontrol edildi. Köken ve SHA256 `source-review.json` içindedir; ST sunucusundaki dosyayla kriptografik özdeşlik ileri sürülmez. Yerel kaynak PDF ve sayfa görüntüsü `sources/` altında, dağıtım ZIP'inin dışında tutulur.

Çizimin alt görünüşü PCB üst görünüşüne yatay aynalanır: sol sütun yukarıdan aşağı1–4; alt orta soldan sağa5–6; sağ sütun aşağıdan yukarı7–10; üst orta sağdan sola11–12. Nominal2×2 mm paket, azami2,1×2,1×0,7 mm. Köşe yan ped merkezlerinin y konumu±0,75 mm; üst/alt orta ped merkezlerinin y konumu±0,7625 mm'dir. Çizimdeki0,125 mm referans payı yan köşe pedlerine,0,1 mm pay üst/alt orta pedlere aittir; bu ikisi karıştırılmaz.

[ST TN0018 Rev8](https://www.st.com/resource/en/technical_note/tn0018-surface-mounting-guidelines-for-mems-sensors--in-an-lga-package--stmicroelectronics.pdf) §3.7'de nominal ped aralığı200 µm'den büyük olduğunda terminal boyutlarına0,1 mm eklenir. Bu adayın0,275×0,25 mm nominal terminallerden türeyen bakırı0,375×0,35 mm'dir. Bu genel kılavuz uygulamasıdır; parça özelinde doğrulanmış montaj süreci değildir. Tüm12 pad aynı alandadır; üst/alt orta padler90° döner.

Proje maskesi her kenarda25 µm açılır; **TN0018'in toplam0,1 mm ek maskesiyle aynı değildir**. Maskeler arasında nominal0,1 mm kalır. Ayrı F.Paste açıklıkları bakır alanının%80'idir; bu oran TN0018 §3.3 aralığı içindedir. Stencil kalınlığı, hizalama, transfer/reflow/yield ve fabrika kabulü doğrulanmadı. `preview/land.png` native PCB'den okunan koordinatlarla çizilir; görsel kontrol yapıldı.

## Kontrol sonucu ve kalan işler

ERC **0**. DRC **315**: önceki307 bulguya, U1561'in0,15 mm bakır aralığı için **8 yeni açıklık bulgusu** eklenir; mevcut0,2 mm kuralı değiştirilmedi ve bulgular bastırılmadı. Ayak izi/üretim süreci birlikte karara bağlanmadan üretime gönderilmez. Tam bağlantı grafiğinde **915 çekilmemiş kenar** vardır; DRC raporunun499 bağlantı maddesi tam sayı değildir. Şema–PCB tutarlılığında yalnız eksikY1501 kalır. `native-check.json`, `erc.json`, `drc.json` kanıtları içerir.

Sensörün altındaki üst katman bakır/yol/via yasağı ve simetrik dışa kaçış yerleşimde uygulanmalıdır; bu ayak izinde henüz yerel keepout yoktur. Servo/titreşim motoru, batarya/MCU ısısı, vida/buton/montaj gerilmesi ve hareket artefaktları için yerleşim/ölçüm açık. C1563'ün10 µF MLCC adayı ST bağlantı örneğindeki alüminyum kondansatörle aynı değildir; etkin kapasite/ESR/sönümleme/geçişler doğrulanmadı. Nabız/SpO₂ ölçümü, kalibrasyon, optik temas ve tam mekanik sığma kanıtlanmış değildir. Bu aşama firmware'i değiştirmez; güncel uygulama `firmware/stm32u575/RehberU575LogicPower` altında, fiziksel profil varsayılan olarak kapalıdır.
