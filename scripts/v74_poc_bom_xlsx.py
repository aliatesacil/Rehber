"""v74 list, updated for the v79 PoC case (2026-11-14: v77 fixes against the real parts and the circuit review; v78 wire routes; v79 servo cable end, servo height, where the small circuits go; v80 lid lip, shelf pin holes, pre-print checks; v81 after-print checks: thin walls, first layer, fits, strap lugs; v82 sliced with PrusaSlicer, drum chamfer, fit-test plate): as an Excel workbook (parts, small parts, tools, consumables,
software, print files, wiring, assembly). Prices KDV dahil. 'stokta 6 Kas' = from the v72 stock scan,
'stokta 7 Kas' = shop search page showed it in stock with an add-to-cart button on 2026-11-07,
'tahmin' = estimate. Nothing was ordered."""
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule
from openpyxl.comments import Comment

R = Path(__file__).resolve().parents[1]
O = R / 'hardware/v10/research/v74-poc-malzeme'; O.mkdir(parents=True, exist_ok=True)
OUT = O / 'REHBER-PoC-malzeme-listesi.xlsx'

RB, DN, TY, AK, YR = 'Robotistan', 'Direnc.net', 'Trendyol', 'Trendyol (Alkatronik)', 'Yerel / kırtasiye / hırdavat'
S6, S7, S13, S14, T = 'stokta 6 Kas', 'stokta 7 Kas', 'stokta 13 Kas', 'stokta 14 Kas', 'tahmin'
rb = lambda p: 'https://www.robotistan.com/' + p
dn = lambda p: 'https://www.direnc.net/' + p
Z, OE, IB = 'Zorunlu', 'Önerilen', 'İsteğe bağlı'

# (parça, ne için, adet, birim TL, gerekli, al?, elimde var?, mağaza, kaynak, bağlantı, not)
ELEK = [
 ('ESP32-CAM + ESP32-CAM-MB USB-C programlayıcı + 75 mm OV2640 kamera (set)', 'Ana kart, kamera, USB', 1, 1169.00, Z, 'Evet', 'Hayır', TY, S13, 'https://www.trendyol.com/noname/esp32-cam-esp32-seri-wifi-esp32-75mm-long-ov2640-kamera-type-c-p-1099656165',
  'Trendyol ürün no 1099656165, kargo bedava. 13 Kasım\'da sayfada "Son 1 Ürün" yazıyordu. Set fotoğrafına göre 75 mm kamera modülü dahil, kablo ≈64 mm; v77–v82 kasası buna göre'),
 ('MAX30102 nabız / SpO₂ modülü', 'Nabız ölçümü', 1, 276.50, Z, 'Evet', 'Hayır', AK, S13, 'https://www.trendyol.com/alkatronik/max30102-nabiz-kalp-atis-hizi-sensoru-biyosensor-i2c-kandaki-oksijen-konsantrasyonu-olcumu-oksimetr-p-140753279', '20,6 × 15,5 mm (ürün fotoğrafı); v77 kasası buna göre. Sensör yüzü aşağı takılır'),
 ('Hoparlör 14 × 20 mm, 1 W 8 Ω', 'Sesli okuma', 1, 89.90, Z, 'Evet', 'Hayır', AK, S13, 'https://www.trendyol.com/alkatronik/hoparlor-1w-8ohm-14x20mm-8cm-kablolu-mini-speaker-ses-muzik-amfi-urun-muze-otomobil-telefon-sesli-yo-p-898848236', ''),
 ('SG90 servo motor, 180°', 'Kamera tamburunu döndürür', 1, 83.29, Z, 'Evet', 'Hayır', RB, S13, rb('tower-pro-sg90-rc-mini-servo-motor'), ''),
 ('PAM8403 mini amfi (2 × 3 W)', 'Hoparlör yükselteci', 1, 22.05, Z, 'Evet', 'Hayır', RB, S13, rb('23w-mini-amfi-devresi-pam8403'), ''),
 ('MPU6050 ivme + jiroskop (GY-521)', 'Düşme / hareket algılama', 1, 122.49, Z, 'Evet', 'Hayır', RB, S13, rb('mpu6050-6-eksen-ivme-ve-gyro-sensoru-6-dof-3-axis-accelerometer-and-gyros'), ''),
 ('Şaftsız titreşim motoru 10 × 3 mm', 'Titreşimli uyarı', 1, 71.66, Z, 'Evet', 'Hayır', RB, S13, rb('saftsiz-titresim-motoru-10x3mm-50mm-kablo-boyu'), '3 V\'ta 13.500 dev/dk'),
 ('IC206 90° sürgülü anahtar', 'Açma / kapama', 1, 6.31, Z, 'Evet', 'Hayır', RB, S13, rb('ic206-90-derece-surgulu-switch'), '10,5 × 5,7 × 10 mm (Robotistan). Sağ duvardaki yuvada dik durur, kolu yukarı-aşağı kayar; bükük ayakları arkaya bakar'),
 ('5 × 10 cm delikli pertinaks (bakır, tek yüzlü)', 'İki küçük kart: ön kart (regülatör, 7 × 5 delik) ve bölme kartı (ses süzgeci, 6 × 5 delik)', 1, 19.48, Z, 'Evet', 'Hayır', RB, S13, rb('5x10-cm-delikli-pertinaks-tek-yuzlu'), '10 × 10 cm tükendi (13 Kas)'),
 ('M2 × 8 mm yıldız silindirik baş vida', 'Kapak vidaları', 6, 0.69, Z, 'Evet', 'Hayır', RB, S13, rb('m2-8mm-yildiz-basli-civata'), '4 gerekli + 2 yedek. Doğrudan baskı direklerine vidalanır (kılavuz delik 1,7 mm)'),
 ('GY-NEO6MV2 GPS modülü (25 × 25 mm seramik anten, kısa kablolu)', 'Konum (acil durum)', 1, 247.43, Z, 'Evet', 'Hayır', RB, S13, rb('gy-neo6mv2-gps-modulu-ucus-kontrol-sistem-gpsi'), 'Ürün fotoğrafında anten modüle kısa bir kabloyla (u.FL) bağlı, yapışık değil. Modülün üstüne, araya kapton bant koyarak yapıştırılır'),
 ('3,7 V 400 mAh Li-Po pil, koruma devreli (35 × 25 × 5 mm)', 'Güç', 1, 202.65, Z, 'Evet', 'Hayır', DN, S13, dn('37v-400mah-li-polymer-pil'), 'Power-Xtra 16406'),
 ('ADS1115 16 bit I²C ADC modülü', 'Tuşları ve pil gerilimini okur', 1, 145.18, Z, 'Evet', 'Hayır', DN, S13, dn('ads1115-16-bit-i2c-4-kanal-modul'),
  'ESP32-CAM\'in boş pinleri WiFi açıkken analog okuyamıyor; bu yüzden gerekli'),
 ('TP4056 USB Tip-C Li-Po şarj modülü', 'Pili şarj eder', 1, 17.01, Z, 'Evet', 'Hayır', DN, S13, dn('tp4056-18650-lityum-pil-sarj-modulu-usb-tip-c'), ''),
 ('TPS7333QDR 3,3 V 500 mA LDO regülatör (SOIC-8)', '3,3 V besleme', 1, 60.79, Z, 'Evet', 'Hayır', DN, S13, dn('tps7333qdr-smd-lineer-voltaj-regulatoru'),
  '400 mA\'lık LR9102 yerine: WiFi + kamera + GPS tepe akımı 500 mA\'e yaklaşıyor. SOIC-8 elle lehimlenebilir'),
 ('SOP8 / SOIC8 → DIP8 dönüştürücü kartı', 'TPS7333\'ü pertinaksa takmak', 1, 16.05, Z, 'Evet', 'Hayır', RB, S14, rb('sop8-soic8-dip8-smd-donusturucu-karti'),
  'TPS7333\'ün bacak aralığı 1,27 mm; 2,54 mm\'lik pertinaksa doğrudan oturmaz'),
 ('1N5819 1 A 40 V Schottky diyot', 'MB 5 V → TP4056 girişi (iki USB beslemesini ayırır)', 1, 1.57, Z, 'Evet', 'Hayır', DN, S13, dn('1n5819-1a-40v-schottky-rectifier-mic'), ''),
 ('PETG kasa baskısı (≈53 g, 10 parça)', 'Kasa', 1, 70.00, Z, 'Evet', 'Hayır', YR, T, '',
  'Kendi yazıcınız varsa yalnız filament (≈45 g). Yoksa baskı hizmeti fiyatını buraya yazın. Dosyalar "Baskı" sayfasında'),
 ('22 mm kumaş saat kayışı (NATO tipi)', 'Bileklik kayışı', 1, 150.00, Z, 'Evet', 'Hayır', YR, T, '',
  'Kasanın iki kulağındaki yuvalar 22,5 × 2,5 mm. Saatçi ya da Trendyol. Kendinden yapışkanlı velkro sırt sırta yapıştırılınca ≈3 mm oluyor ve yuvaya girmiyor'),
 ('M2 ısıl dişli (heat-set insert)', 'Vida yuvası', 4, 12.50, IB, 'Hayır', 'Hayır', YR, T, '',
  'v73/v74 kasasında GEREKMİYOR (vidalar doğrudan direğe). Stokta da bulunamadı. Kullanmak isterseniz "Al?" = Evet ve poc74.scad\'da FASTEN="insert"'),
]

KUCUK = [
 ('BC337-40 NPN transistör (TO-92)', 'Titreşim motorunu sürer (GPIO12)', 2, 4.29, Z, 'Evet', 'Hayır', RB, S13, rb('bc337-to92'),
  '1 gerekli + 1 yedek. Planlanan AO3400 MOSFET bu mağazalarda bulunamadı; 2N7000 3,3 V\'ta tam açılmıyor. BC337 + 1 k baz direnci 3,3 V\'ta motoru rahat sürer'),
 ('1N4148 hızlı diyot', 'Motorun ters gerilimini söndürür (motora ters paralel)', 2, 0.80, Z, 'Evet', 'Hayır', RB, S13, rb('1n4148-100v-450ma-aksiyel-tipli-hizli-diyot'), '1 gerekli + 1 yedek'),
 ('1 kΩ direnç, 1/2 W', 'STOP tuşu (1), BC337 bazı (1), ses süzgeci (2), ses bölücünün alt direnci (1)', 7, 0.55, Z, 'Evet', 'Hayır', RB, S13, '', '5 gerekli + 2 yedek. 1/4 W paketi tükenmiş'),
 ('10 kΩ direnç, 1/4 W', 'Tuş merdiveni: üst direnç (1), READ tuşu (1); ses bölücünün üst direnci (1); gerekirse GPIO2 → GND (1)', 6, 0.24, Z, 'Evet', 'Hayır', RB, S13, '', '3 gerekli + 1 gerekirse + 2 yedek'),
 ('100 kΩ direnç, 1/4 W', 'Pil gerilim bölücü (2, anahtardan önce pil + ucuna), GPIO12 aşağı çekme (1)', 5, 0.24, Z, 'Evet', 'Hayır', RB, S13, '', '3 gerekli + 2 yedek. GPIO12 açılışta düşük olmazsa kart açılmaz'),
 ('4,7 kΩ direnç, 1/4 W', 'TP4056 şarj akımını ≈250 mA\'e düşürmek (R_PROG yerine)', 2, 0.24, Z, 'Evet', 'Hayır', RB, S13, rb('14w-4k7-direnc-paketi-10-adet'), '1 gerekli + 1 yedek'),
 ('10 nF seramik kondansatör', 'Ses için 2 kademeli RC süzgeç', 4, 0.55, Z, 'Evet', 'Hayır', RB, S13, '', '2 gerekli + 2 yedek'),
 ('100 nF seramik kondansatör', 'Modüllerin besleme ayağına (parazit süzme)', 6, 1.16, Z, 'Evet', 'Hayır', RB, S13, '', ''),
 ('10 µF 25 V elektrolitik kondansatör', 'Regülatörün giriş ve çıkışı', 3, 2.08, Z, 'Evet', 'Hayır', RB, S13, '', '2 gerekli + 1 yedek'),
 ('470 µF 16 V elektrolitik kondansatör', 'Regülatör çıkışı: kararlılık ve WiFi anlık akımı', 2, 4.10, Z, 'Evet', 'Hayır', RB, S13, '', '1 gerekli + 1 yedek. Ön kartta, regülatörün OUT–GND bacaklarının dibinde, yatık. Kasada Ø8 × 12 mm\'ye kadar yer var. TPS7333 veri sayfası: seramik kondansatörlü yükte çıkış kondansatörünün ESR\'si 1,2 Ω\'un altında olmalı'),
 ('6 × 6 mm tact buton', 'READ ve STOP tuşları', 4, 3.00, Z, 'Evet', 'Hayır', YR, T, '',
  '2 gerekli + 2 yedek. 4 bacaklı, 6 × 6 × 5 mm; bacakları basılan tuş plakasından geçer. Robotistan\'da yalnız 200\'lü set var (190,89 TL); tek tek elektronikçiden alınabilir'),
 ('1 × 40 dişi pin header', 'Modülleri sökülebilir takmak', 2, 11.45, Z, 'Evet', 'Hayır', RB, S13, '', 'Yan keskiyle istenen boya kesilir'),
 ('1 × 40 erkek pin header (180°, 15 mm)', 'Modül ayakları / bağlantı noktası', 1, 10.29, Z, 'Evet', 'Hayır', RB, S13, '', ''),
 ('Dişi-dişi jumper kablo, 40 adet, 20 cm', 'Kesilip montaj kablosu olarak kullanılır', 1, 49.61, Z, 'Evet', 'Hayır', RB, S13, '', 'Renkli: + için kırmızı, − için siyah ayırın'),
 ('Erkek-dişi jumper kablo, 40 adet, 20 cm', 'Lehimlemeden önce breadboard testi', 1, 52.67, OE, 'Evet', 'Hayır', RB, S13, '', ''),
 ('Orta boy breadboard', 'Lehimlemeden önce devreyi denemek', 1, 36.62, OE, 'Evet', 'Hayır', RB, S13, '', 'Önce masada kurup çalıştığını görmek hatayı ucuza yakalar'),
 ('Isıyla daralan makaron 1,5 mm, 1 m', 'Lehimli kablo eklerini yalıtmak', 1, 5.70, Z, 'Evet', 'Hayır', RB, S13, '', ''),
 ('Isıyla daralan makaron 2,5 mm, 1 m', 'Lehimli kablo eklerini yalıtmak', 1, 9.74, Z, 'Evet', 'Hayır', RB, S13, '', ''),
 ('JST konnektör, silikon kablolu, dişi-erkek', 'Pili sökülebilir bağlamak', 1, 23.89, OE, 'Evet', 'Hayır', RB, S13, rb('jst-konektor-silikon-kablolu-disi-erkek'), ''),
]

ALET = [
 ('Havya, 40 W (Marxlow ZD-30B)', 'Lehimleme', 1, 329.80, Z, 'Evet', 'Hayır', RB, S13, rb('marxlow-zd-30b-40w-havya'),
  'Sıcaklık ayarsız ama bu iş için yeterli. Sıcaklık ayarlı istasyon daha rahat ama 5.000 TL üstünde'),
 ('İnce havya ucu, 1 mm (ZD-30B için B2-1)', 'SMD regülatörü ve TP4056 direncini lehimlemek', 1, 74.41, Z, 'Evet', 'Hayır', RB, S13, rb('zd-30b-vida-sikistirmali-havyalar-icin-b2-1-tip-havya-ucu'),
  'Havyanın ürün sayfası yedek uç olarak bunu öneriyor'),
 ('Havya standı, süngerli (ZD-10A kalem havya standı)', 'Sıcak havyayı güvenle bırakmak', 1, 157.83, Z, 'Evet', 'Hayır', RB, S13, '', ''),
 ('Dijital multimetre (ANENG DT830D)', 'Pil kutbu, gerilim ve kısa devre kontrolü', 1, 199.62, Z, 'Evet', 'Hayır', DN, S13, dn('dt830d'),
  'Pili bağlamadan önce kısa devre ve kutup kontrolü için şart'),
 ('Yan keski (Marxlow elektronikçi)', 'Ayak ve kablo kesmek, servo kulaklarını kesmek', 1, 151.52, Z, 'Evet', 'Hayır', RB, S13, '', ''),
 ('Cımbız (TS-11)', 'Küçük parçaları tutmak (regülatör, SMD direnç)', 1, 56.35, Z, 'Evet', 'Hayır', RB, S13, rb('ts14cimbiz'), ''),
 ('Hassas tornavida seti (Proskit SD-9814, 9 parça)', 'M2 yıldız vidalar (PH0 / PH1), servo kolu vidası', 1, 474.65, Z, 'Evet', 'Hayır', RB, S13, '', 'Evde küçük bir yıldız tornavida varsa yeterli'),
 ('Sıcak silikon tabancası, 20 W (Winnboss)', 'Kamerayı tamburda, hoparlörü ve sensörleri sabitlemek', 1, 194.76, Z, 'Evet', 'Hayır', RB, S13, '', '7 mm çubuk kullanır'),
 ('Maket bıçağı', 'Baskı çapaklarını temizlemek, kablo soymak', 1, 30.00, Z, 'Evet', 'Hayır', YR, T, '', ''),
 ('Bilgisayar (Windows / Linux / macOS)', 'Yazılımı yüklemek', 1, 0.00, Z, 'Evet', 'Evet', '—', '—', '', ''),
 ('USB-A – USB-C veri kablosu', 'ESP32-CAM-MB programlayıcıyı bilgisayara bağlamak', 1, 100.00, Z, 'Evet', 'Hayır', YR, T, '',
  'Yalnız şarj eden kablolar veri taşımaz; kart görünmezse başka kablo deneyin'),
 ('3D yazıcı (PETG basabilen)', 'Kasa', 1, 0.00, Z, 'Evet', 'Hayır', '—', '—', '',
  'Yoksa okulun / bir baskı hizmetinin yazıcısı. Baskı bedeli "Elektronik" sayfasındaki kasa satırında'),
 ('Lehim pompası (ZD-809)', 'Yanlış lehimi sökmek', 1, 103.01, OE, 'Evet', 'Hayır', RB, S13, '', ''),
 ('Büyüteçli yardımcı el (Marxlow ZD-11P)', 'Lehimlerken parçayı tutmak', 1, 157.03, OE, 'Evet', 'Hayır', RB, S13, '', ''),
 ('Dijital kumpas', 'Parçaları ölçüp CAD\'e yazmak, servo kolunu Ø12 mm\'ye kesmek', 1, 300.00, Z, 'Evet', 'Hayır', YR, T, '',
  'Montajdan önce kart yığını, USB-C yüksekliği, modüller ve servo ölçülüp poc74.scad\'a yazılacak; cetvel 0,1 mm\'yi göstermez'),
 ('El matkabı (pin vise) + 1,5 mm ve 2 mm matkap ucu', 'Dar basılan vida ve ızgara deliklerini açmak', 1, 150.00, OE, 'Evet', 'Hayır', YR, T, '',
  'Delikler dar çıkarsa. Robotistan ve Direnc.net\'te el tipi pin vise bulunamadı; hırdavat'),
 ('İğne eğe seti', 'U yuvası, USB-C deliği ve tambur mili oturmazsa rahatlatmak', 1, 150.00, OE, 'Evet', 'Hayır', YR, T, '',
  'Hırdavat. Direnc.net\'te Proskit 8PK-605A 506,15 TL'),
 ('Koruyucu gözlük', 'Lehim sıçraması ve kesilen ayaklara karşı', 1, 75.00, OE, 'Evet', 'Hayır', YR, T, '', ''),
 ('Kablo soyucu (Proskit CP-108)', 'Kablo soymak', 1, 514.45, OE, 'Hayır', 'Hayır', RB, S13, '', 'Yan keski ya da maket bıçağıyla da olur; bu yüzden "Al?" = Hayır'),
]

SARF = [
 ('Lehim teli, 1 mm, tüp (Proskit 9S001)', 'Lehimleme', 1, 197.82, Z, 'Evet', 'Hayır', RB, S13, rb('proskit-9s001-10mm-tup-lehim-teli'), 'Prolink 17 g tüp tükendi (13 Kas)'),
 ('Lehim pastası / flux, 50 g (Proskit 8S005)', 'SMD regülatörü ve TP4056 direncini lehimlemek', 1, 197.82, Z, 'Evet', 'Hayır', RB, S13, rb('proskit-lehim-pastasi-8s005'),
  'Küçük parçada lehimin akmasını sağlar; sonra alkolle temizleyin. Sıvı flux (Kurtel KLF-26, 286,27 TL) da olur'),
 ('Sıcak silikon çubuğu, 7 mm × 30 cm', 'Silikon tabancası için', 5, 2.08, Z, 'Evet', 'Hayır', RB, S13, '', ''),
 ('Hızlı yapıştırıcı (Japon yapıştırıcısı)', 'Tamburu servo koluna, kubbeyi kapağa yapıştırmak', 1, 40.00, Z, 'Evet', 'Hayır', YR, T, '', ''),
 ('Zımpara kağıdı, 240 ve 400 kum', 'Baskı yüzeylerini düzeltmek', 1, 20.00, Z, 'Evet', 'Hayır', YR, T, '', ''),
 ('Çakmak', 'Makaronu daraltmak', 1, 15.00, Z, 'Evet', 'Hayır', YR, T, '', 'Havyanın gövdesi de olur'),
 ('Kapton bant, 6 mm × 33 m', 'Pili ve kart altlarını yalıtmak', 1, 71.04, OE, 'Evet', 'Hayır', RB, S13, '', ''),
 ('Çift taraflı bant, 8 mm × 3 m', 'Modülleri kasaya tutturmak', 1, 78.64, OE, 'Evet', 'Hayır', DN, S13, dn('8mm-cift-tarafli-bant-3mt'), ''),
 ('İzopropil alkol + eski diş fırçası', 'Flux kalıntısını temizlemek', 1, 80.00, OE, 'Evet', 'Hayır', YR, T, '', 'Eczane / elektronikçi'),
]

SOFT = [
 ('Arduino IDE 2', 'Yazılımı derleyip yüklemek', 'arduino.cc', 'Ücretsiz', 'Ya da VS Code + PlatformIO'),
 ('"esp32 by Espressif Systems" kart paketi', 'ESP32-CAM desteği ve kamera sürücüsü (kart: "AI Thinker ESP32-CAM")', 'Arduino IDE → Kart Yöneticisi', 'Ücretsiz', 'Kart seçimi: "AI Thinker ESP32-CAM"'),
 ('CH340 USB sürücüsü', 'ESP32-CAM-MB programlayıcının USB yongası', 'wch-ic.com', 'Ücretsiz', 'Linux ve yeni macOS\'ta gerekmez; Windows\'ta kart görünmezse kurun'),
 ('Proje yazılımı: firmware/poc/', 'Pin planı (EspCamBoard.h), tuş merdiveni (KeyLadder.h), servo tambur (ServoDrum.h)', 'Bu proje', '—',
  'Hazır ve testli: 248 senaryo, 2.394 kontrol. Yazılacak: ADS1115 ve MPU6050 sürücüleri, ses örnekleyici, kamera pin tablosu, ana program'),
 ('Dilimleyici: PrusaSlicer, OrcaSlicer ya da Cura', 'STL\'den yazıcı dosyası (G-code) üretmek', 'Üreticilerin siteleri', 'Ücretsiz', 'Basmadan önce önizlemeye bir kez bakın (bu makinede dilimleyiciyle denenmedi)'),
 ('OpenSCAD', 'Ölçüler değişirse kasayı yeniden üretmek (poc82.scad)', 'openscad.org', 'Ücretsiz', 'İsteğe bağlı'),
 ('Python 3', 'Kasa kontrollerini yeniden çalıştırmak (check_poc82.py, print_check_poc82.py)', 'python.org', 'Ücretsiz', 'İsteğe bağlı; ölçü değişince'),
 ('Telefon tarafı (OCR ve konuşma)', 'Cihaz yalnız fotoğraf çekip gönderir; yazıyı telefon / bulut okur', '—', '—', 'Yazılacak'),
]

PRINT = [
 ('poc82-base.stl', 'Taban', 1, '81,6 × 63 × 31,4', 34.7, 220.5),
 ('poc82-shelf.stl', 'Ara raf (sol bölme, 2. kat)', 1, '37,3 × 37,4 × 1,2', 1.9, 16.2),
 ('poc82-deck.stl', 'GPS rafı (3. kat, ayakları üstte basılır)', 1, '35,9 × 36,9 × 7', 2.0, 18.3),
 ('poc82-lid-dev.stl', 'Geliştirme kapağı (büyük pencereli)', 1, '70 × 63 × 4,2', 3.0, 23.7),
 ('poc82-lid-closed.stl', 'Kapalı gösterim kapağı', 1, '70 × 63 × 4,2', 7.3, 62.7),
 ('poc82-hood.stl', 'Servo kubbesi, arkasında kablo bacası (her kapağa bir tane)', 2, '32,6 × 18,6 × 4,5', 1.4, 10.0),
 ('poc82-drum.stl', 'Kamera tamburu (kablo yarığı arka duvarda; dik basılır, uçta 3 mm brim)', 1, '13 × 13 × 17,3', 0.8, 9.4),
 ('poc82-caps.stl', 'READ / STOP tuş başlıkları (flanşlı, Ø7,2)', 1, '16,3 × 9,6 × 5,1', 0.5, 5.3),
 ('poc82-keyplate.stl', 'Tuş plakası (tuşların bacakları deliklerinden geçer)', 1, '15,2 × 11 × 1,6', 0.3, 2.7),
]
PRINT_SET = [('Dilimleyici', 'PrusaSlicer 2.9.2 ile dilimlendi, uyarı yok (REHBER-PETG-0.4mm.ini). Süreler genel bir 220 × 220 Marlin yazıcısı için; kendi yazıcı profilinizle yeniden dilimleyin'),
 ('Önce deneme tablası', 'poc82-fit-test.stl, ≈4 g, ≈37 dk: kapak deliği, vida direği, mil yuvası ve mil, pim ve raf deliği, kayış kulağı, USB-C deliği, tuş başlıkları ve tuş plakası. Montaj sayfasındaki "Deneme baskısı" adımı'),
 ('Malzeme', 'PETG'), ('Meme', '0,4 mm, 235–245 °C'), ('Tabla', '75–85 °C'),
 ('Katman', '0,2 mm'), ('Duvar', '3 duvar'), ('Doluluk', '%25 gyroid'), ('Destek', 'Yok'),
 ('Brim', 'Yalnız tambura 3 mm'), ('Hepsi tek tablada', 'poc82-build-plate.stl, ≈53 g, 10 parça, 199 × 189 mm: en az 200 × 200 mm tabla. Daha küçük tablada parçaları ayrı basın (en büyüğü taban, 82 × 63 mm)'),
 ('Filament', 'Kuru olmalı: nemli PETG iplik bırakır, yüzeyi kabarır ve delikleri daraltır'),
 ('İlk katman', 'Dilimleyicide fil ayağı telafisi (elephant foot) varsa 0,1–0,15 mm. Tasarım ilk katmanın 0,2 mm yayılmasına göre denetlendi'),
 ('Dikiş (seam)', 'Arkada ya da köşede; tuş başlıklarında ve tambur milinde kabarık dikiş kaymayı zorlaştırır'),
 ('Dosyaların yeri', 'mechanical/v82-poc-dilimlenmis/stl/')]

PINS = [
 ('GPIO 14', 'I²C SDA', 'MPU6050 (0x68), MAX30102 (0x57), ADS1115 (0x48)', ''),
 ('GPIO 15', 'I²C SCL', 'Aynı üç modül', ''),
 ('GPIO 13', 'GPS (UART2 RX)', 'GY-NEO6MV2 TX; GPS\'in RX ucu bağlanmaz; 9600 baud', ''),
 ('GPIO 4', 'Servo sinyali', 'SG90 turuncu kablo (kırmızı → pil +, kahverengi → GND); kartın beyaz LED\'i de bu pinde, servo sürülürken kasanın içinde yanıp söner', ''),
 ('GPIO 12', 'Titreşim', '1 kΩ → BC337 bazı; GPIO12 ile GND arasına 100 kΩ. BC337\'nin düz yüzü size bakarken bacaklar soldan sağa: kolektör, baz, emiter', ''),
 ('GPIO 2', 'Ses (PWM)', '1 kΩ → 10 nF GND\'ye → 1 kΩ → 10 nF GND\'ye → 10 kΩ → PAM8403 sol giriş; sol giriş → 1 kΩ → GND (bölücü, ÷11)', ''),
 ('ADS1115 AIN0', 'READ / STOP', '3,3 V → 10 kΩ → AIN0; AIN0 → READ → 10 kΩ → GND; AIN0 → STOP → 1 kΩ → GND', ''),
 ('ADS1115 AIN1', 'Pil gerilimi', 'Pil + (anahtardan ÖNCE) → 100 kΩ → AIN1 → 100 kΩ → GND', ''),
 ('GPS besleme', '—', 'GY-NEO6MV2 VCC → 3,3 V, GND → GND', ''),
]
POWER = [
 ('Pil → anahtar → TPS7333 → 3,3 V', 'ESP32-CAM\'in 3V3 pini, sensörler ve GPS. TPS7333 (SOIC-8): 1 GND, 2 EN → GND (düşükken açık), 3-4 IN, 5-6 OUT, 7 SENSE → OUT, 8 RESET boşta. Bacak sırası veri sayfasıyla (TI SLVS124) aynı. Girişe 10 µF. Çıkışa 10 µF ve 470 µF ZORUNLU, ikisi de OUT–GND bacaklarının dibinde: veri sayfasına göre çıkışta seramik kondansatör varken çıkış kondansatörünün ESR\'si 1,2 Ω\'un altında olmalı, yoksa regülatör kararsızlaşabilir (ESP32-CAM kartında seramik kondansatörler var)'),
 ('Pil → anahtar → SG90 ve PAM8403', 'Doğrudan pilden (anahtardan sonra)'),
 ('Hoparlör', 'PAM8403\'ün L+ ve L− çıkışları arasına. Köprü çıkış: hoparlörün hiçbir ucu GND\'ye bağlanmaz'),
 ('Titreşim motoru', 'Pil + → motor + ; motor − → BC337 kolektör ; BC337 emiter → GND ; 1N4148 motora ters paralel (çizgili uç pil + tarafında)'),
 ('Şarj', 'MB 5 V (kart demetinde) → 1N5819 (çizgili uç TP4056 tarafında) → TP4056 IN+ ; TP4056 IN− → GND ; B+ / B− → pil. TP4056\'nın kendi USB-C\'si kullanılmaz'),
 ('TP4056 şarj akımı', 'Modüldeki R_PROG (1,2 kΩ, üstünde "122") sökülür, yerine 4,7 kΩ takılır → ≈250 mA. 1,2 kΩ ile 1 A: 400 mAh pil için 2,5 kat fazla, bilgisayar USB\'si için de fazla'),
 ('Kart bağlantıları', 'Kablolar ESP32-CAM-MB\'nin alt yüzündeki header lehimlerine (GPIO 2, 4, 12, 13, 14, 15, 3V3, GND, 5V); kartın altından geçip sol bölmedeki 2 × 6 konnektöre bağlanır'),
 ('Devrelerin yeri', 'ÖN KART (7 × 5 delik, 18 × 13 mm; nabız sensörünün üstünde, tamburun altında): TPS7333 dönüştürücü kartıyla, girişte 10 µF, çıkışta 10 µF + 470 µF. Kondansatörler yatık; kartın altı dahil toplam yükseklik 12 mm\'yi geçmemeli. BÖLME KARTI (6 × 5 delik, 16 × 13 mm; sol bölmenin zemininde, rafın altında): yalnız ses süzgeci ve bölücüsü (3 × 1 kΩ, 10 kΩ, 2 × 10 nF), parçalar yatık, en çok 4 mm. ADS1115\'İN LEHİM DELİKLERİNDE: VDD–A0 arası 10 kΩ; READ\'in 10 kΩ\'u ve STOP\'un 1 kΩ\'u (birer ucu GND deliğinde, öbür uçları tuşlardan gelen tellere); A1–GND arası 100 kΩ. KABLO ÜSTÜNDE, makaron içinde: pil ölçümünün üst 100 kΩ\'u (pil + teli ile A1 arasında), 1N5819 (5 V telinde), 1N4148 (motorun iki ucunda). TİTREŞİM MOTORUNUN YANINDA, makaron içinde: BC337 + 1 kΩ + 100 kΩ'),
 ('GND pini', 'Kart demetinin GND\'si ESP32-CAM\'in 5V pininin YANINDAKİ GND\'dir. U0T\'nin yanındaki "GND" (bazı kartlarda "GND/R") çoğu kartta reset hattıdır; oraya lehimlenirse kart açılmaz. Lehimden önce multimetreyle MB\'nin USB-C kılıfına süreklilik ölçün'),
 ('Pil ölçümü', 'Bölücü pil + ucuna, anahtardan ÖNCE bağlanır. Anahtardan sonra bağlanırsa USB takılı ve anahtar kapalıyken ≈2,7 V gibi yanlış okur. Anahtar kapalıyken bölücü ≈20 µA çeker (önemsiz)'),
 ('Ses seviyesi', 'GPIO2\'deki 3,3 V PWM süzgeçten sonra 10 kΩ seri + 1 kΩ GND\'ye bölücüden geçer (÷11). Bölücü olmazsa PAM8403 (≈16 kat kazanç) sesi kırpar'),
 ('GPIO2 ve yükleme', 'Yazılım yüklerken GPIO2 düşük olmalı. RC süzgeç bunu sağlamaz (kondansatör DC yol vermez); kartta GPIO2\'de yukarı çekme direnci var. Ses bölücüsü GPIO2\'ye ≈13 kΩ\'luk bir GND yolu verir. Yükleme yine "boot mode" hatası verirse GPIO2 ile GND arasına 10 kΩ takın'),
 ('Pil süresi (hesap, ölçüm değil)', 'GPS (≈45 mA) ve amfi (boşta ≈10 mA) kapatılamıyor: ikisine de boş pin yok. WiFi bağlıyken ESP32-CAM ≈100 mA ile toplam ≈150–180 mA; 400 mAh pille kabaca 2–2,5 saat. PoC için yeterli; bileklikte (nRF9151) bu sorun yok'),
 ('microSD yuvası', 'Boş kalır: kart takılmaz, pinleri (2, 4, 12, 13, 14, 15) bu devrede kullanılıyor'),
 ('I²C hatları', 'Boştayken SDA ve SCL ≈3,3 V olmalı. 1,8 V ölçülürse MAX30102 modülündeki çekme direnci seçim köprüsünü 3,3 V\'a alın'),
 ('USB takılıyken', 'ESP32-CAM\'in kendi regülatörü 5 V\'tan da 3,3 V üretir; anahtar kapalıyken servo ve amfi düşük gerilimle kısmen beslenebilir, bu normaldir'),
]

# (aşama, ne yapılacak, gereken alet ve malzeme). Each tool name must start an item name in the lists above:
# the script checks it, so every tool the assembly needs is on the shopping list.
STEPS = [
 ('Hazırlık', 'Sipariş gününde stoku yeniden kontrol edin', ['Bilgisayar']),
 ('Hazırlık', 'Parçalar gelince multimetreyle pil gerilimini ölçün (3,7–4,2 V) ve kabloların kutbunu not edin', ['Dijital multimetre']),
 ('Masa testi', 'ESP32-CAM\'i programlayıcıya takıp bilgisayara bağlayın, örnek kamera programını yükleyin, fotoğraf çekildiğini görün',
  ['Bilgisayar', 'USB-A – USB-C veri kablosu']),
 ('Masa testi', 'Modüllerin pin header\'ları takılı gelmediyse önce lehimleyin. Breadboard\'da I²C modüllerini (MPU6050, MAX30102, ADS1115) bağlayıp I²C taraması yapın: 0x68, 0x57, 0x48 görünmeli. SDA ve SCL boştayken ≈3,3 V olmalı; ESP32-CAM\'e microSD kart takmayın',
  ['Havya, 40 W', 'Havya standı', 'Lehim teli', 'Orta boy breadboard', 'Erkek-dişi jumper kablo', 'Bilgisayar']),
 ('Masa testi', 'Servo, titreşim (BC337 devresiyle) ve sesi (RC süzgeç + 10 kΩ / 1 kΩ bölücü + PAM8403) tek tek deneyin',
  ['Orta boy breadboard', 'Erkek-dişi jumper kablo', 'Bilgisayar', 'Dijital multimetre']),
 ('Ölçü', 'Kumpasla ölçüp poc82.scad başına yazın: kamera kablosunun uzunluğu (modül hariç; 64 mm varsayıldı) ve soketin kartın ön (microSD) kenarına uzaklığı (22 mm varsayıldı); SG90\'ın tabanından kolun üst yüzüne yükseklik (31 mm varsayıldı, ±0,9 mm pay var) ve milinin uca uzaklığı; SG90 kablosunun hangi uçtan çıktığı; IC206\'nın kolu (3,5 × 2,6 mm varsayıldı) ve ayaklarının yönü; 470 µF kondansatörün çapı ve boyu (en çok Ø8 × 12 mm); kart yığını yüksekliği, MB\'nin alt yüzündeki header lehimlerinin yüksekliği, USB-C yüksekliği, MAX30102, TP4056, ADS1115 ve GPS modülü + anten ölçüleri. Sonra iki kontrolü yeniden çalıştırın',
  ['Dijital kumpas', 'Bilgisayar']),
 ('Deneme baskısı', 'Önce deneme tablasını basın (poc82-fit-test.stl, ≈37 dk). Tuş başlığı kapak deliğinde kendi ağırlığıyla kaymalı; M2 vida kapak deliğinden elle geçmeli ve vida direğine diş açarak girmeli; tambur mili U yuvasına zorlanmadan girip dönmeli; raf deliği pime oturmalı; kayış kulaktan geçmeli; USB-C kablosu delikten üst kenara değmeden girmeli; tuş bacakları plakadaki deliklerden geçmeli. Biri sıkıysa yazıcının akış ya da fil ayağı ayarını düzeltip yeniden basın; ancak hepsi olunca tabanı basın',
  ['3D yazıcı', 'Dijital kumpas', 'Hassas tornavida seti', 'USB-A – USB-C veri kablosu', '22 mm kumaş saat kayışı']),
 ('Baskı', 'Önce yalnız tabanı basıp parçaları içine koyarak deneyin; sığıyorsa geri kalanını basın. Çapakları ve tamburun brimini temizleyin',
  ['3D yazıcı', 'Maket bıçağı', 'Zımpara kağıdı', 'İğne eğe seti', 'El matkabı']),
 ('Baskı kontrolü', 'Her parçayı montajdan önce deneyin: tuş başlıkları kapaktaki deliklerinde kendi ağırlığıyla kayıyor; tambur mili dikmedeki U yuvasına zorlanmadan girip dönüyor; ara raf iki pime ve duvar rafına oturuyor; M2 vida kapak deliğinden elle geçiyor; kayış iki kulaktan geçiyor; USB-C kablosu arka delikten girerken üst kenara değmiyor. Sıkı olanı iğne eğe ya da zımparayla açın, zorlamayın (PETG çatlar)',
  ['İğne eğe seti', 'Zımpara kağıdı', 'Dijital kumpas', 'Hassas tornavida seti']),
 ('Lehim', 'Pertinaksı yan keskiyle iki parçaya bölün: ön kart 7 × 5 delik, bölme kartı 6 × 5 delik. Ön kart: TPS7333\'ü önce dönüştürücü karta lehimleyin, sonra kartı pertinaksa takın; 10 µF giriş, 10 µF ve 470 µF çıkış kondansatörlerini regülatörün bacaklarının dibine, yatık lehimleyin (toplam yükseklik en çok 12 mm). Bölme kartı: ses süzgeci + bölücü, parçalar yatık (en çok 4 mm). Öbür parçaların yeri Bağlantılar sayfasındaki "Devrelerin yeri" satırında: ADS1115\'in deliklerine dört direnç, motorun yanına titreşim sürücüsü, kablo üstüne iki diyot ve bir direnç. Kablo eklerine makaron geçirin; flux kalıntısını alkolle silin',
  ['Havya, 40 W', 'İnce havya ucu', 'Havya standı', 'Lehim teli', 'Lehim pastası', 'Cımbız', 'Büyüteçli yardımcı el',
   'Yan keski', 'Isıyla daralan makaron', 'Çakmak', 'İzopropil alkol', 'Lehim pompası']),
 ('Lehim', 'Besleme testi: ESP32-CAM\'i yalnız pil → anahtar → TPS7333 devresinden besleyin (USB takılı değil). WiFi ile fotoğraf gönderin: kart kendini sıfırlamamalı, 3V3 ≈3,3 V olmalı, regülatör ısınmamalı. Bu test geçmeden devre kasaya girmez',
  ['Dijital multimetre', 'Bilgisayar', 'Erkek-dişi jumper kablo']),
 ('Lehim', 'Kart demeti: ESP32-CAM\'i MB\'den çıkarın. MB\'nin alt yüzündeki header lehimlerine GPIO 2, 4, 12, 13, 14, 15, 3V3, GND (5V\'un yanındaki; U0T\'nin yanındaki "GND/R" değil) ve 5V kablolarını lehimleyin; uçlarını 2 × 6 erkek header\'da toplayın. Bölmedeki modüllerin ve GPS\'in kablolarını 2 × 6 dişi header\'da toplayın',
  ['Havya, 40 W', 'İnce havya ucu', 'Lehim teli', 'Dişi-dişi jumper kablo', '1 × 40 erkek pin header', '1 × 40 dişi pin header', 'Yan keski', 'Isıyla daralan makaron', 'Çakmak']),
 ('Lehim', 'TP4056 şarj akımı: modüldeki 1,2 kΩ R_PROG direncini (üstünde "122") sökün, yerine 4,7 kΩ direnç lehimleyin (≈250 mA). Multimetreyle direnci ölçün',
  ['Havya, 40 W', 'İnce havya ucu', 'Lehim pastası', 'Cımbız', 'Lehim teli', 'Dijital multimetre']),
 ('Lehim', 'Tuş plakası: iki tact butonu bacakları plakadaki deliklerden geçecek şekilde takın, alttan hafifçe bükün. Kabloları doğrudan bacaklara lehimleyin (her tuşta çapraz iki bacak; READ ve STOP\'un birer ucu ortak, AIN0\'a)',
  ['Havya, 40 W', 'İnce havya ucu', 'Lehim teli', 'Isıyla daralan makaron', 'Çakmak', 'Cımbız']),
 ('Lehim', 'Her lehimden sonra multimetreyle 3,3 V ile GND, pil + ile GND arasında kısa devre olmadığını ölçün', ['Dijital multimetre']),
 ('Montaj 1', 'Vida delikleri: dört M2 × 8 vidayı kapaksız olarak direklere sonuna kadar vidalayıp çıkarın (diş açılır)', ['Hassas tornavida seti']),
 ('Montaj 2', 'Servo: kulaklarını yan keskiyle kesin; ESP32-CAM\'e küçük bir servo programı yükleyerek orta konuma (1.500 µs) getirin; kolu mile takıp vidalayın; kolu Ø12 mm\'ye kesip kenarını zımparalayın',
  ['Yan keski', 'Bilgisayar', 'USB-A – USB-C veri kablosu', 'Hassas tornavida seti', 'Dijital kumpas', 'Zımpara kağıdı']),
 ('Montaj 3', 'Tambur: kamerayı kablosu tamburun ARKA duvarındaki yarıktan çıkacak şekilde yerleştirin, mercek üst pencereden baksın, bir damla sıcak silikonla sabitleyin. Tamburun düz ucunu kola hızlı yapıştırıcıyla yapıştırın',
  ['Sıcak silikon tabancası', 'Sıcak silikon çubuğu', 'Hızlı yapıştırıcı', 'Cımbız']),
 ('Montaj 4', 'Taban zemini: titreşim motorunu tuş plakası rafının arkasına yapıştırın. Nabız sensörünü sensör yüzü aşağı, VIN-SDA-SCL-GND ayakları arkaya bakacak şekilde penceresinin üstüne yapıştırın. Ön kartın altını kapton bantla yalıtıp nabız sensörünün üstüne çift taraflı bantla yapıştırın (tamburun altında kalır). Anahtarı dik olarak, kolu sağ duvardaki dikey yarığa girecek, bükük ayakları arkaya bakacak şekilde yuvasına takıp bir damla sıcak silikonla sabitleyin (ön duvar ayaklara 2,5 mm uzakta; öne bakarlarsa kısaltın). Titreşim sürücüsünü motorun solundaki boşluğa koyun; pilin altını kapton bantla yalıtıp kartın yerine, tabana koyun',
  ['Hızlı yapıştırıcı', 'Çift taraflı bant', 'Kapton bant', 'Cımbız', 'Sıcak silikon tabancası']),
 ('Montaj 5', 'Alt kat (sol bölme, zemin): TP4056, MPU6050 ve bölme kartını çift taraflı bantla yapıştırın; kablolarını bağlayın',
  ['Çift taraflı bant', 'Kapton bant', 'Cımbız']),
 ('Montaj 6', 'Ara rafı duvar rafına ve dört direğe oturtun: ortadaki iki direğin pimleri raftaki deliklere girer, sağdaki iki direk yalnız taşır. Üstüne ADS1115, PAM8403 ve 2 × 6 dişi konnektörü yapıştırın. Konnektörü GPS rafının ortadaki ayağının yerinden ≈1,5 mm sağa koyun: hoparlör kablosu aradan geçer. Alt kattan gelen kabloları raf yarıklarından geçirin',
  ['Çift taraflı bant', 'Cımbız']),
 ('Montaj 7', 'Hoparlörü arka duvardaki ızgaranın arkasına yapıştırın. Kablosunu ADS1115\'in arkasından, sonra ADS1115 ile konnektörün arasından öne, amfiye götürün', ['Sıcak silikon tabancası', 'Sıcak silikon çubuğu']),
 ('Montaj 7b', 'GPS rafını üç ayağı ara rafa, kenarı sol duvardaki çıkıntılara gelecek şekilde oturtun. GPS modülünü rafa yapıştırın; anteni, altına kapton bant koyup seramik yüzü yukarı bakacak şekilde modülün üstüne yapıştırın; kablolarını raf yarığından konnektöre indirin',
  ['Çift taraflı bant', 'Cımbız']),
 ('Montaj 8', 'Servoyu yuvasına, tamburun milini dikmedeki U yuvasına aynı anda yukarıdan oturtun; servo yuvasının tabanına tam oturmalı. Servo kablosu SG90 çizimine göre mile yakın uçtan çıkar; kasada bu uç üstte kalır. Kabloyu servonun üst yüzünde arkaya yatırın, servonun arkasından aşağı indirin (kapak kapanınca kubbenin arkasındaki baca bu kablonun üstüne gelir), ara rafın ön kenarı boyunca, MPU6050\'nin üstünden sağa götürüp kartın önündeki dikey kanaldan aşağı indirin. Sizin servonuzda kablo öbür uçtan çıkıyorsa servoyu oturtmadan önce kabloyu yuvanın altındaki oluğa yatırıp arka duvardaki açık yarıktan çıkarın', ['İğne eğe seti', 'Cımbız']),
 ('Montaj 9', 'Tuş plakasını ön duvar rafına ve arkadaki iki direğe oturtun; anahtar, motor ve tuş kablolarını ön kanaldan bölmeye indirin',
  ['Cımbız', 'Hassas tornavida seti']),
 ('Montaj 10', 'Kart: demeti kartın altından bölmeye geçirin; ESP32-CAM\'i MB\'ye takın. Kamera kablosu: tamburdan çıkıp kartla tambur arasında bir kez sarksın, kartın üstünde iki 45° katlamayla 13 mm sağa kayıp ön taraftan sokete girsin. Önce 13 mm genişliğinde kağıt şeritle deneyin; katlamaları kapton bantla karta sabitleyin, sarkan kısım serbest kalsın; yığını ön ray ile arka rafa oturtun (USB-C arka duvardaki deliğe); 2 × 6 konnektörü birleştirin',
  ['Cımbız', 'Kapton bant']),
 ('Montaj 11', 'Servoyu ±45° döndürüp kamera kablosunun takılmadığını görün: önce kapaksız, sonra kapağı vidalamadan yerine koyup bir kez daha (kablo +45°\'de kapak açıklığının kenarına yaklaşır). Tamburun iki ucunda ≈1 mm boşluk olmalı', ['Bilgisayar', 'USB-A – USB-C veri kablosu']),
 ('Montaj 12', 'Kubbe karosunu kapağın servo açıklığına, arkasındaki baca kapaktaki çentiğin üstüne gelecek şekilde yapıştırın. Tuş başlıklarını kapağın ALTINDAN, flanşları içeride kalacak şekilde deliklerine takın; kapağı önce vidasız yerine koyun: her kenarda kasaya boşluksuz oturmalı (v79\'a kadar kapağın iç dudağı vida direklerine basıyordu). Sonra 4 vidayla kapatın. Yazılım geliştirirken geliştirme kapağı, gösterimde kapalı kapak',
  ['Hızlı yapıştırıcı', 'Hassas tornavida seti']),
 ('Kayış', 'Kayışı tabanın iki ucundaki kulak yuvalarından (22,5 × 2,5 mm) geçirin. Cihazı kayışından sallamayın, asmayın: kulak çubuğu ≈85 N\'a kadar hesaplandı (tahmin, denenmedi)', ['22 mm kumaş saat kayışı']),
 ('Son kontrol', 'İlk açılışı USB\'den yapın; sonra pil ile açın. Isınan parça var mı elle kontrol edin', ['USB-A – USB-C veri kablosu', 'Dijital multimetre']),
]
_ALL = [r_[0] for r_ in ELEK + KUCUK + ALET + SARF]
for _, _, tools in STEPS:
    for t_ in tools:
        hits = [n_ for n_ in _ALL if n_.startswith(t_)]
        assert hits, f'montaj aleti alışveriş listesinde yok: {t_}'

# product pages read on 2026-11-07 (search result links)
LINKS = {
 '1 kΩ direnç, 1/2 W': rb('12w-1k-10-adet'), '10 kΩ direnç, 1/4 W': rb('14w-10k-direnc-paketi-10-adet'),
 '100 kΩ direnç, 1/4 W': rb('14w-100k-direnc-paketi-10-adet'), '10 nF seramik kondansatör': rb('10nf-seramik-kondansator-paketi-10-adet'),
 '100 nF seramik kondansatör': rb('100nf-seramik-kondansator-paketi-10-adet'), '10 µF 25 V elektrolitik kondansatör': rb('25v-10-uf-kondansator-paketi-10-adet'),
 '470 µF 16 V elektrolitik kondansatör': rb('16v-470uf-kondansator-paketi-10-adet'), '1 × 40 dişi pin header': rb('1x40-180-disi'),
 '1 × 40 erkek pin header (180°, 15 mm)': rb('1x40-180-15mm'), 'Dişi-dişi jumper kablo, 40 adet, 20 cm': rb('40-pin-ayrilabilen-disi-disi-f-f-jumper-kablo-200-mm'),
 'Erkek-dişi jumper kablo, 40 adet, 20 cm': rb('40-pin-ayrilabilen-disi-erkek-m-f-jumper-kablo-200-mm'), 'Orta boy breadboard': rb('orta-boy-breadboard'),
 'Isıyla daralan makaron 1,5 mm, 1 m': rb('1-5-mm-makaron-1-metre'), 'Isıyla daralan makaron 2,5 mm, 1 m': rb('25-mm-makaron-1-metre'),
 
 'Havya standı, süngerli (ZD-10A kalem havya standı)': rb('havya-standi'), 'Yan keski (Marxlow elektronikçi)': rb('marxlow-elektronikci-yan-keski'),
 'Hassas tornavida seti (Proskit SD-9814, 9 parça)': rb('proskit-sd-9814-9-parca-tornavida-seti'),
 'Sıcak silikon tabancası, 20 W (Winnboss)': rb('winnboss-anahtarli-20-watt-kucuk-silikon-tabancasi'), 'Lehim pompası (ZD-809)': rb('zd-809-lehim-pompasi'),
 'Büyüteçli yardımcı el (Marxlow ZD-11P)': rb('marxlow-zd-11p-3x-buyutacli-yardimci-el-tabansiz'), 'Kablo soyucu (Proskit CP-108)': rb('proskit-kablo-soyucu-kesici-cp-108'),
 
 'Sıcak silikon çubuğu, 7 mm × 30 cm': rb('somafix-7mm-30-cm-silikon'), 'Kapton bant, 6 mm × 33 m': rb('kapton-bant-6-33mm'),
}

# ---------------- styling ----------------
import math
F = 'Arial'
f_base = Font(name=F, size=10); f_bold = Font(name=F, size=10, bold=True); f_head = Font(name=F, size=10, bold=True, color='FFFFFF')
f_title = Font(name=F, size=14, bold=True); f_input = Font(name=F, size=10, color='0000FF'); f_link = Font(name=F, size=10, color='0563C1', underline='single')
f_note = Font(name=F, size=9, italic=True, color='555555'); f_sec = Font(name=F, size=11, bold=True, color='1F3864')
fill_head = PatternFill('solid', fgColor='1F3864'); fill_total = PatternFill('solid', fgColor='D9E1F2'); fill_yel = PatternFill('solid', fgColor='FFFF00')
thin = Side(style='thin', color='BFBFBF'); box = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical='top'); center = Alignment(horizontal='center', vertical='top', wrap_text=True)
right = Alignment(horizontal='right', vertical='top')
TL = '#,##0.00;-#,##0.00;"-"'
COL = lambda c: chr(64 + c)

def fit_rows(ws, first, last, widths, merged=None, min_h=15.0):
    """Explicit row heights for wrapped text: Excel does not grow rows by itself on open.
    widths: {column: width in characters}; merged: {row: (first col, last col)} for rows whose text spans columns."""
    for r in range(first, last + 1):
        lines = 1
        span = (merged or {}).get(r)
        for c, w in widths.items():
            v = ws.cell(row=r, column=c).value
            if v is None or (isinstance(v, str) and v.startswith('=')): continue
            if span and c == span[0]: w = sum(widths.get(cc, 10) for cc in range(span[0], span[1] + 1))
            text = str(v); n = 0
            for part in text.split('\n'): n += max(1, math.ceil(len(part) / (w * 1.15)))   # Arial 10: ≈1.2 chars per width unit, kept a little short
            lines = max(lines, n)
        ws.row_dimensions[r].height = max(min_h, 13.0 * lines + 3)

def page(ws, title_rows=None):
    ws.page_setup.orientation = 'landscape'; ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    ws.page_margins.left = ws.page_margins.right = 0.4; ws.page_margins.top = ws.page_margins.bottom = 0.5
    if title_rows: ws.print_title_rows = title_rows
    ws.sheet_view.zoomScale = 100

def title(ws, text, intro, last_col):
    ws['A1'] = text; ws['A1'].font = f_title; ws.row_dimensions[1].height = 22
    if intro:
        ws['A2'] = intro; ws['A2'].font = f_note; ws['A2'].alignment = wrap
        ws.merge_cells(f'A2:{COL(last_col)}2')

def head_row(ws, r, labels, merge=None):
    for c, h in enumerate(labels, 1):
        x = ws.cell(row=r, column=c, value=h if h else None); x.font = f_head; x.fill = fill_head; x.alignment = center; x.border = box
    if merge: ws.merge_cells(start_row=r, start_column=merge[0], end_row=r, end_column=merge[1])
    ws.row_dimensions[r].height = 30

wb = Workbook()
ws0 = wb.active; ws0.title = 'Özet'

HEAD = ['No', 'Parça', 'Ne için', 'Adet', 'Birim fiyat (TL, KDV dahil)', 'Tutar (TL)', 'Gerekli', 'Al?', 'Elimde var', 'Mağaza', 'Fiyat kaynağı', 'Bağlantı', 'Alındı ✓']
WID = [5, 44, 40, 6, 12, 11, 11, 7, 9, 22, 12, 9, 9]
LIST_SHEETS = []

def list_sheet(name, rows, intro):
    ws = wb.create_sheet(name); LIST_SHEETS.append(name)
    title(ws, name, None, 13)
    for c, w in enumerate(WID, 1): ws.column_dimensions[COL(c)].width = w
    head_row(ws, 4, HEAD)
    r0 = 5
    for i, (p, why, n, u, g, al, var, shop, src, url, note) in enumerate(rows):
        r = r0 + i; url = url or LINKS.get(p, '')
        vals = [i + 1, p, why, n, u, f'=IF(OR(H{r}="Hayır",I{r}="Evet"),0,D{r}*E{r})', g, al, var, shop, src, 'aç' if url else None, None]
        for c, v in enumerate(vals, 1):
            x = ws.cell(row=r, column=c, value=v); x.font = f_base; x.border = box; x.alignment = wrap
        for c in (4, 5, 8, 9, 13): ws.cell(row=r, column=c).font = f_input
        for c in (1, 4, 7, 8, 9, 11, 12, 13): ws.cell(row=r, column=c).alignment = center
        for c in (5, 6): ws.cell(row=r, column=c).alignment = right; ws.cell(row=r, column=c).number_format = TL
        if src == T: ws.cell(row=r, column=5).fill = fill_yel
        if url: ws.cell(row=r, column=12).hyperlink = url; ws.cell(row=r, column=12).font = f_link
    rl = r0 + len(rows) - 1; rt = rl + 1
    fit_rows(ws, r0, rl, {2: WID[1], 3: WID[2], 10: WID[9]})
    ws.cell(row=rt, column=2, value='Toplam').font = f_bold
    ws.cell(row=rt, column=6, value=f'=SUM(F{r0}:F{rl})').font = f_bold
    for c in range(1, 14): ws.cell(row=rt, column=c).fill = fill_total; ws.cell(row=rt, column=c).border = box
    ws.cell(row=rt, column=6).number_format = TL; ws.cell(row=rt, column=6).alignment = right; ws.row_dimensions[rt].height = 18
    for col, lst in (('H', '"Evet,Hayır"'), ('I', '"Evet,Hayır"'), ('M', '"✓"')):
        dv = DataValidation(type='list', formula1=lst, allow_blank=True); ws.add_data_validation(dv); dv.add(f'{col}{r0}:{col}{rl}')
    dv = DataValidation(type='list', formula1=f'"{Z},{OE},{IB}"'); ws.add_data_validation(dv); dv.add(f'G{r0}:G{rl}')
    ws.conditional_formatting.add(f'A{r0}:M{rl}', FormulaRule(formula=[f'$M{r0}="✓"'], fill=PatternFill('solid', fgColor='C6EFCE')))
    ws.conditional_formatting.add(f'A{r0}:M{rl}', FormulaRule(formula=[f'$F{r0}=0'], font=Font(name=F, color='808080'), fill=PatternFill('solid', fgColor='EDEDED')))
    ws.freeze_panes = 'C5'; ws.auto_filter.ref = f'A4:M{rl}'
    page(ws, '4:4')
    return ws, r0, rl, rt

sheets = {}
for name, rows in (('Elektronik', ELEK), ('Küçük Parçalar', KUCUK), ('Aletler', ALET), ('Sarf Malzeme', SARF)):
    sheets[name] = list_sheet(name, rows, None)

# ---------------- Özet ----------------
ws = ws0
OW = {1: 30, 2: 15, 3: 15, 4: 15, 5: 15}
for c, w in OW.items(): ws.column_dimensions[COL(c)].width = w
title(ws, 'REHBER PoC (v82) malzeme listesi', None, 5)
ws['A2'] = '13 Kasım 2026 · fiyatlar TL, KDV dahil'; ws['A2'].font = f_note

def q(name): return f"'{name}'" if ' ' in name else name
def cellv(r, c, v, font=f_base, fmt=None, fill=None):
    x = ws.cell(row=r, column=c, value=v); x.font = font
    if fmt: x.number_format = fmt
    x.alignment = right if c > 1 else wrap
    if fill: x.fill = fill
    x.border = box
    return x
def section(r, text): ws.cell(row=r, column=1, value=text).font = f_sec; ws.row_dimensions[r].height = 20

r = 4; section(r, 'Kategoriye göre'); r += 1
head_row(ws, r, ['Kategori', 'Zorunlu', 'Önerilen', 'İsteğe bağlı', 'Toplam']); r += 1
cat_rows = {}
for name in LIST_SHEETS:
    _, r0, rl, rt = sheets[name]; s = q(name)
    cellv(r, 1, name)
    for c, g in zip((2, 3, 4), (Z, OE, IB)):
        cellv(r, c, f'=SUMIFS({s}!$F${r0}:$F${rl},{s}!$G${r0}:$G${rl},"{g}")', fmt=TL)
    cellv(r, 5, f'=SUM(B{r}:D{r})', font=f_bold, fmt=TL)
    cat_rows[name] = r; r += 1

r += 1; section(r, 'Kargo (mağaza başına)'); r += 1
head_row(ws, r, ['Mağaza', 'Ara toplam', 'Ücretsiz kargo sınırı', 'Kargo ücreti', 'Kargo']); r += 1
SHOPS = [(RB, 1500, 100), (DN, 1500, 100), (AK, 1500, 50), (TY, 0, 0), (YR, 0, 0)]
ship_first = r
for shop, lim, fee in SHOPS:
    cellv(r, 1, shop)
    cellv(r, 2, '=' + '+'.join(f'SUMIFS({q(n)}!$F${sheets[n][1]}:$F${sheets[n][2]},{q(n)}!$J${sheets[n][1]}:$J${sheets[n][2]},$A{r})' for n in LIST_SHEETS), fmt=TL)
    cellv(r, 3, lim, font=f_input, fmt='#,##0;-#,##0;"-"'); cellv(r, 4, fee, font=f_input, fmt=TL, fill=fill_yel if fee else None)
    cellv(r, 5, f'=IF(B{r}=0,0,IF(AND(C{r}>0,B{r}>=C{r}),0,D{r}))', fmt=TL)
    r += 1
ship_last = r - 1
for c in range(1, 6): cellv(r, c, None, fill=fill_total)
cellv(r, 1, 'Kargo toplamı', font=f_bold, fill=fill_total); cellv(r, 5, f'=SUM(E{ship_first}:E{ship_last})', font=f_bold, fmt=TL, fill=fill_total)
r_ship_tot = r; r += 1

r += 1; section(r, 'Toplamlar'); r += 1
head_row(ws, r, ['Kalem', None, None, None, 'TL'], merge=(1, 4)); r += 1
e, k, a, s_ = (cat_rows[n] for n in LIST_SHEETS)
TOT = [('Cihazın parçaları (Elektronik + Küçük Parçalar)', f'=E{e}+E{k}', False),
       ('Kargo', f'=E{r_ship_tot}', False),
       ('PoC CİHAZ MALİYETİ (parça + kargo)', 'DEV', True),
       ('Aletler', f'=E{a}', False),
       ('Sarf malzeme', f'=E{s_}', False),
       ('HER ŞEY DAHİL TOPLAM', 'ALL', True),
       ('PoC bütçe sınırı', 3000, False),
       ('Sınıra kalan (sınır − cihaz maliyeti)', 'MARGIN', True)]
first = r; rows_at = {}
for lbl, fml, strong in TOT:
    rows_at[lbl] = r
    if fml == 'DEV': fml = f'=E{first}+E{first+1}'
    elif fml == 'ALL': fml = f'=E{rows_at["PoC CİHAZ MALİYETİ (parça + kargo)"]}+E{rows_at["Aletler"]}+E{rows_at["Sarf malzeme"]}'
    elif fml == 'MARGIN': fml = f'=E{rows_at["PoC bütçe sınırı"]}-E{rows_at["PoC CİHAZ MALİYETİ (parça + kargo)"]}'
    fill = fill_total if strong else None; font = f_bold if strong else f_base
    for c in range(1, 6): cellv(r, c, None, fill=fill)
    cellv(r, 1, lbl, font=font, fill=fill); ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
    cellv(r, 5, fml, font=f_input if isinstance(fml, (int, float)) else font, fmt=TL, fill=fill)
    r += 1
r_m = r - 1
ws.conditional_formatting.add(f'E{r_m}', FormulaRule(formula=[f'E{r_m}<0'], font=Font(name=F, bold=True, color='C00000')))
ws.freeze_panes = 'A4'; page(ws); ws.page_setup.orientation = 'portrait'; ws.page_setup.fitToHeight = 1

# ---------------- simple text sheets ----------------
def table(name, head, rows, widths, intro=None, centered=()):
    w = wb.create_sheet(name); title(w, name, intro, len(head))
    for c, wd in enumerate(widths, 1): w.column_dimensions[COL(c)].width = wd
    if intro: fit_rows(w, 2, 2, dict(enumerate(widths, 1)), {2: (1, len(head))}, min_h=14)
    r = 3; head_row(w, r, head)
    for row in rows:
        r += 1
        for c, v in enumerate(row, 1):
            x = w.cell(row=r, column=c, value=v); x.font = f_base; x.border = box
            x.alignment = center if c in centered else wrap
    fit_rows(w, 4, r, dict(enumerate(widths, 1)))
    w.freeze_panes = 'A4'; page(w, '3:3')
    return w, r

table('Yazılım', ['Yazılım', 'Ne için', 'Nereden', 'Ücret'], [r_[:4] for r_ in SOFT], [40, 70, 30, 12], centered=(4,))

wp, r = table('Baskı', ['Dosya', 'Parça', 'Adet', 'Ölçü (mm)', 'PETG (g, tek parça)', 'PETG toplam (g)', 'Süre (dk, tek parça)'],
              [(f, p, n, d, g, None, t) for f, p, n, d, g, t in PRINT], [24, 38, 7, 18, 16, 16, 16],
              None, centered=(3, 4))
for rr in range(4, r + 1):
    x = wp.cell(row=rr, column=6, value=f'=C{rr}*E{rr}'); x.font = f_base; x.border = box; x.number_format = '0.0'; x.alignment = right
    wp.cell(row=rr, column=5).number_format = '0.0'; wp.cell(row=rr, column=5).alignment = right
    wp.cell(row=rr, column=7).number_format = '0'; wp.cell(row=rr, column=7).alignment = right
for c in range(1, 8): wp.cell(row=r + 1, column=c).fill = fill_total; wp.cell(row=r + 1, column=c).border = box
x = wp.cell(row=r + 1, column=7, value=f'=SUMPRODUCT(C4:C{r},G4:G{r})'); x.font = f_bold; x.number_format = '0'; x.alignment = right
wp.cell(row=r + 1, column=2, value='Toplam').font = f_bold
x = wp.cell(row=r + 1, column=6, value=f'=SUM(F4:F{r})'); x.font = f_bold; x.number_format = '0.0'; x.alignment = right
rr = r + 3; wp.cell(row=rr, column=1, value='Baskı ayarları').font = f_sec; rr += 1
head_row(wp, rr, ['Ayar', 'Değer', None, None, None, None, None], merge=(2, 7))
for k_, v in PRINT_SET:
    rr += 1
    for c in range(1, 8): wp.cell(row=rr, column=c).border = box
    wp.cell(row=rr, column=1, value=k_).font = f_bold; x = wp.cell(row=rr, column=2, value=v); x.font = f_base; x.alignment = wrap
    wp.merge_cells(start_row=rr, start_column=2, end_row=rr, end_column=7); wp.row_dimensions[rr].height = 16

wbg, r = table('Bağlantılar', ['Pin', 'Görev', 'Bağlantı', ''], [r_[:3] + ('',) for r_ in PINS], [16, 20, 70, 55])
for rr in range(4, r + 1): wbg.merge_cells(start_row=rr, start_column=3, end_row=rr, end_column=4)
wbg.merge_cells('C3:D3')
r += 2; wbg.cell(row=r, column=1, value='Besleme ve sürücüler').font = f_sec; r += 1
head_row(wbg, r, ['Konu', None, 'Bağlantı', None]); wbg.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
wbg.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4); pf = r + 1
for a_, b_ in POWER:
    r += 1
    for c in range(1, 5): wbg.cell(row=r, column=c).border = box
    x = wbg.cell(row=r, column=1, value=a_); x.font = f_bold; x.alignment = wrap
    x = wbg.cell(row=r, column=3, value=b_); x.font = f_base; x.alignment = wrap
    wbg.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2); wbg.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4)
for rr in range(pf, r + 1):   # label spans A:B (36), text spans C:D (125)
    n_lab = math.ceil(len(str(wbg.cell(row=rr, column=1).value)) / (36 * 1.15))
    n_txt = math.ceil(len(str(wbg.cell(row=rr, column=3).value)) / (125 * 1.15))
    wbg.row_dimensions[rr].height = 13.0 * max(n_lab, n_txt, 1) + 3

wm, r = table('Montaj', ['Adım', 'Aşama', 'Ne yapılacak', 'Gereken alet ve malzeme', 'Bitti ✓'],
              [(i + 1, a_, b_, ', '.join(t_), None) for i, (a_, b_, t_) in enumerate(STEPS)], [6, 13, 78, 44, 8],
              None, centered=(1, 5))
for rr in range(4, r + 1): wm.cell(row=rr, column=5).font = f_input
dv = DataValidation(type='list', formula1='"✓"', allow_blank=True); wm.add_data_validation(dv); dv.add(f'E4:E{r}')
wm.conditional_formatting.add(f'A4:E{r}', FormulaRule(formula=['$E4="✓"'], fill=PatternFill('solid', fgColor='C6EFCE')))

wb.save(OUT)
print(OUT)
