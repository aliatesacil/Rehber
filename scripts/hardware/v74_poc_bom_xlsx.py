import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v74 list, updated for the v82 PoC case (2026-11-23 live stock & price check across 59 URLs: 59/59 InStock; 2026-11-25 v82 rev6–rev7: no 2x5 harness connector, MB wired straight to the modules, rev8 uses the 70 mm A-type FFC and a printed battery retainer; rev7 used 40 mm FFC from Özdisan verified in stock, camera socket opens to the front + v82 rev3 electrical hardening + v82 rev5 production audit fixes + PDF export; v77 fixes against the real parts and the circuit review; v78 wire routes; v79 servo cable end, servo height, where the small circuits go; v80 lid lip, shelf pin holes, pre-print checks; v81 after-print checks: thin walls, first layer, fits, strap lugs; v82 sliced with PrusaSlicer, drum chamfer, fit-test plate, adasup pedestal, keyed 2x5 harness): as an Excel workbook + print-ready PDF (parts, small parts, tools, consumables,
software, print files, wiring, assembly). Prices KDV dahil. 'stokta 23 Kas' = verified InStock on 2026-11-23,
'STOK YOK (23 Kas)' = OutOfStock on 2026-11-23 (none currently remain),
'tahmin' = estimate. Nothing was ordered."""
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.pagebreak import Break
from openpyxl.formatting.rule import FormulaRule
from openpyxl.comments import Comment

R = Path(__file__).resolve().parents[2]
O = R / 'hardware/v10/research/v74-poc-malzeme'; O.mkdir(parents=True, exist_ok=True)
OUT = O / 'REHBER-PoC-malzeme-listesi.xlsx'

RB, DN, TY, AK, EK, YR, OZ = 'Robotistan', 'Direnc.net', 'Trendyol', 'Trendyol (Alkatronik)', 'E-Komponent', 'Yerel / kırtasiye / hırdavat', 'Özdisan'
S6, S7, S13, S14, S23, S25, STOK_YOK, T = 'stokta 6 Kas', 'stokta 7 Kas', 'stokta 13 Kas', 'stokta 14 Kas', 'stokta 23 Kas', 'stokta 25 Kas', 'STOK YOK (23 Kas)', 'tahmin'
rb = lambda p: 'https://www.robotistan.com/' + p
dn = lambda p: 'https://www.direnc.net/' + p
Z, OE, IB = 'Zorunlu', 'Önerilen', 'İsteğe bağlı'

# (parça, ne için, adet, birim TL, gerekli, al?, elimde var?, mağaza, kaynak, bağlantı, not)
ELEK = [
 ('ESP32-CAM + 2 MP OV2640 kamera modülü (orijinal OV2640, kısa kablolu)', 'Ana kart ve kamera sensörü', 1, 861.54, Z, 'Evet', 'Hayır', TY, S23, 'https://www.trendyol.com/sanec/esp32-cam-wifi-bluetooth-gelistirme-karti-ov2640-kamera-modulu-p-754010152',
  'Fotoğraf doğrulandı: orijinal ESP32-S + TY-OV2640 (donanımsal JPEG, 8,5 × 8,5 × 5,5 mm başlık; Robotistan RHYX-M21-45 GC2145 sensörlü ve JPEG desteksiz olduğu için KULLANILMAZ). 350 TL üstü ücretsiz kargo.'),
 ('ESP32-CAM-MB USB programlama kartı (CH340C, çift butonlu, Micro-USB)', 'ESP32-CAM programlama ve 5 V USB girişi', 1, 282.37, Z, 'Evet', 'Hayır', TY, S23, 'https://www.trendyol.com/robomer/esp32-cam-mb-usb-modul-ch340c-esp21-cam-adaptor-usb-ttl-programlayici-set-p-958546058',
  'CH340C, IO0 + RST çift butonlu, 27 × 40,5 mm taban kartı. Micro-USB fişi poc82-base.stl\'nin 13,8 × 7,6 mm USB yuvasına ek değişiklik olmadan oturur (ürün fotoğrafında soket kart ortasından ≈0,2 mm kayık; delik ±0,40 mm alır). Daha ucuz tekil alternatif: Robocombo 73,50 TL + 150 TL kargo (223,50 TL).'),
 ('24-pin 0,5 mm FFC/FPC uzatma soketi (Adafruit 4524, düz paralel iletkenli)', 'Kısa OV2640 kablosunu 70 mm FFC şeritle uzatır', 1, 72.11, Z, 'Evet', 'Hayır', EK, S23, 'https://www.e-komponent.com/4524-adafruit-24-pin-05mm-ffc-fpc-extender',
  'E-Komponent (Digi-Key TR yetkili partneri): 72,11 TL fiyata KDV, gümrük ve yurtdışı kargo DAHİL; 7–10 iş günü TR içi Yurtiçi Kargo (min. sipariş yok). Gerçek ölçü 18,3 × 10,3 × 2,0 mm (kulaklar açıkken 13,0 mm). ESP32-CAM kenarından taşan sol 8,9 mm\'lik bölüm için basılı taşıyıcı ayak (poc82-adasup.stl, GPS rafında Z=26,4 mm hizasında) eklendi. Soket karşılıklı kabloları pin 1 ↔ pin 24 bağlar (aynı fiziksel hat); kamera kuyruğu ile FFC\'nin pin 1 kenarları aynı tarafa gelir (Masa testindeki işaretlerle). Kilitler kasanın dışında, parmaklar arasında kapatılır. Hızlı yerli alternatif: PttAVM p-508663494 (≈150–170 TL) veya Çakır Elektronik 75,89 TL (300 TL + KDV alt limitli).'),
 ('24-pin 0,5 mm 70 mm DÜZ (A-Tipi) FFC şerit kablo (Connfly DS1057-03-5J24W4L8701A)', 'Kamera uzatması, rev8 montajı', 1, 11.78, Z, 'Evet', 'Hayır', OZ, S25, 'https://www.ozdisan.com/p/ffc-ve-fpc-kablolar-648/connfly-ds1057-03-5j24w4l8701a-460029',
  'İki uçta kontaklar aynı yüzde (A tipi). Takviyeli uçları düz bırakın. Esnek bölümün iki dönüşü boy farkını alır. Özdisan kaydı 25 Kasım 2026, kargo alıcı ödemeli.'),
 ('MAX30102 nabız / SpO₂ modülü', 'Nabız ölçümü', 1, 276.50, Z, 'Evet', 'Hayır', AK, S23, 'https://www.trendyol.com/alkatronik/max30102-nabiz-kalp-atis-hizi-sensoru-biyosensor-i2c-kandaki-oksijen-konsantrasyonu-olcumu-oksimetr-p-140753279', '20,6 × 15,5 mm (ürün fotoğrafı); v77 kasası buna göre. Sensör yüzü aşağı takılır'),
 ('Hoparlör 14 × 20 mm, 1 W 8 Ω', 'Sesli okuma', 1, 89.90, Z, 'Evet', 'Hayır', AK, S23, 'https://www.trendyol.com/alkatronik/hoparlor-1w-8ohm-14x20mm-8cm-kablolu-mini-speaker-ses-muzik-amfi-urun-muze-otomobil-telefon-sesli-yo-p-898848236', ''),
 ('SG90 servo motor, 180°', 'Kamera tamburunu döndürür', 1, 90.50, Z, 'Evet', 'Hayır', DN, S23, dn('sg90-9g-servo-motor-1'), 'Robotistan\'da tükendi (23 Kas); Direnc.net stokta (23,1 × 12,2 × 29 mm, 0–180°, 4,8–6,0 V).'),
 ('5 V mini Step-Up voltaj yükseltici (0,9–5 V → sabit 5 V, 480 mA)', 'SG90 servoyu 5 V ile besler (çıkışta 470 µF tamponla)', 1, 31.43, Z, 'Evet', 'Hayır', RB, S23, rb('dc-yuksetlme-guc-donusturme-karti'), 'ZORUNLU KUMPAS KAPISI: Alttaki 3 düz pin header lehim pompasıyla söküldükten sonra kart ≤ 10,5 × 11,8 × 6,2 mm olmalıdır. Ürün görselindeki "20×20 mm" yazısı 2,54 mm pin aralığıyla çelişse de satıcının başka revizyon/ölçü kart göndermesi durumunda (20×20 mm veya 26×18 mm yedek) mevcut 70 × 63 × 33 mm kasaya SIĞMAZ (ESP32 yığınıyla 263,8 mm³, regülatörle 316,9 mm³ çakışır) — gelen kart ≤ 10,5 × 11,8 × 6,2 mm çıkmazsa tabanı basmadan önce kasayı büyütün veya Pololu U1V10F5 (9×11,5 mm) seçin. Çıkıştaki 2. 470 µF tamponu (BST_CAP) GPSM ön şeridindedir.'),
 ('5 V 1200 mA USB Çıkışlı DC-DC Boost Dönüştürücü (yüksek akım yedeği)', 'Masa testinde 480 mA kart çökerse yüksek akımlı harici/büyütülmüş kasa yedeği', 1, 84.69, OE, 'Evet', 'Hayır', DN, S23, dn('5-v-1200ma-usb-cikisli-dc-dc-boost-donusturucu'), 'Direnc.net siparişiyle ek kargo 0 TL. 2–5 V girişte 1200 mA çıkış verir. DİKKAT: Kart PCB\'si 26 × 18 mm (USB hariç) olduğundan mevcut 70 × 63 × 33 mm PoC kasasına CAD büyütmeden SIĞMAZ; yalnız masa testi ve gerekirse büyütülmüş kasa revizyonu içindir.'),
 ('PAM8403 mini amfi (2 × 3 W, HW-104)', 'Hoparlör yükselteci', 1, 16.56, Z, 'Evet', 'Hayır', DN, S23, dn('pam8403-2x3w-ses-amfisi-d-sinifi'), 'Robotistan\'da tükendi (23 Kas); Direnc.net HW-104 potansiyometresiz mini kart (18,5 × 21,1 mm) stokta.'),
 ('MPU6050 ivme + jiroskop (GY-521)', 'Düşme / hareket algılama', 1, 123.27, Z, 'Evet', 'Hayır', RB, S23, rb('mpu6050-6-eksen-ivme-ve-gyro-sensoru-6-dof-3-axis-accelerometer-and-gyros'), ''),
 ('Şaftsız titreşim motoru 10 × 3 mm', 'Titreşimli uyarı', 1, 72.11, Z, 'Evet', 'Hayır', RB, S23, rb('saftsiz-titresim-motoru-10x3mm-50mm-kablo-boyu'), '3 V\'ta 13.500 dev/dk'),
 ('IC206 90° sürgülü anahtar', 'Açma / kapama', 1, 6.35, Z, 'Evet', 'Hayır', RB, S23, rb('ic206-90-derece-surgulu-switch'), '10,5 × 5,7 × 10 mm (Robotistan). Sağ duvardaki yuvada dik durur, kolu yukarı-aşağı kayar; bükük ayakları arkaya bakar'),
 ('5 × 10 cm delikli pertinaks (bakır, tek yüzlü)', 'İki küçük kart: ön kart (regülatör, 7 × 5 delik) ve bölme kartı (ses süzgeci, 6 × 5 delik)', 1, 19.60, Z, 'Evet', 'Hayır', RB, S23, rb('5x10-cm-delikli-pertinaks-tek-yuzlu'), '10 × 10 cm tükendi (13 Kas)'),
 ('M2 × 8 mm yıldız silindirik baş vida', 'Kapak vidaları', 6, 0.69, Z, 'Evet', 'Hayır', RB, S23, rb('m2-8mm-yildiz-basli-civata'), '4 gerekli + 2 yedek. Doğrudan baskı direklerine vidalanır (kılavuz delik Ø1,7 × 8,5 mm; 1,6 mm kapakla nominal 6,4 mm diş tutuşu, 2,1 mm alt boşluk)'),
 ('GY-NEO6MV2 GPS modülü (25 × 25 mm seramik anten, kısa kablolu)', 'Konum (acil durum)', 1, 249.00, Z, 'Evet', 'Hayır', RB, S23, rb('gy-neo6mv2-gps-modulu-ucus-kontrol-sistem-gpsi'), 'Ürün fotoğrafında anten modüle kısa bir kabloyla (u.FL) bağlı, yapışık değil. Modülün üstüne, araya kapton bant koyarak yapıştırılır'),
 ('3,7 V 400 mAh Li-Po pil, koruma devreli (35 × 25 × 5 mm)', 'Güç', 1, 202.65, Z, 'Evet', 'Hayır', DN, S23, dn('37v-400mah-li-polymer-pil'), 'Power-Xtra 16406'),
 ('ADS1115 16 bit I²C ADC modülü', 'Tuşları ve pil gerilimini okur', 1, 152.85, Z, 'Evet', 'Hayır', RB, S23, rb('ads1115-16-bit-4-kanal-adc'),
  'Direnc.net\'te tükendi (23 Kas); Robotistan mavi 10 pinli kart stokta. ESP32-CAM\'in boş pinleri WiFi açıkken analog okuyamıyor; bu yüzden gerekli.'),
 ('TP4056 USB Tip-C Li-Po şarj modülü', 'Pili şarj eder', 1, 17.01, Z, 'Evet', 'Hayır', DN, S23, dn('tp4056-18650-lityum-pil-sarj-modulu-usb-tip-c'), ''),
 ('TPS7333QDR 3,3 V 500 mA LDO regülatör (SOIC-8)', '3,3 V besleme', 1, 60.79, Z, 'Evet', 'Hayır', DN, S23, dn('tps7333qdr-smd-lineer-voltaj-regulatoru'),
  '400 mA\'lık LR9102 yerine: WiFi + kamera + GPS tepe akımı 500 mA\'e yaklaşıyor. SOIC-8 elle lehimlenebilir'),
 ('SOP8 / SOIC8 → DIP8 dönüştürücü kartı', 'TPS7333\'ü pertinaksa takmak', 1, 16.15, Z, 'Evet', 'Hayır', RB, S23, rb('sop8-soic8-dip8-smd-donusturucu-karti'),
  'TPS7333\'ün bacak aralığı 1,27 mm; 2,54 mm\'lik pertinaksa doğrudan oturmaz'),
 ('1N5819 1 A 40 V Schottky diyot', 'İsteğe bağlı ayırma diyotu (v82 rev3\'te gerekmiyor: MB 5V doğrudan TP4056 IN+\'ya bağlanır)', 1, 1.57, IB, 'Hayır', 'Hayır', DN, S23, dn('1n5819-1a-40v-schottky-rectifier-mic'), '0,35–0,45 V ileri gerilim düşümü USB 4,8–4,9 V iken TP4056\'da tam şarjı düşürüyordu; kasa kapalıyken TP4056 USB-C ulaşılmaz olduğundan kaldırıldı (iki USB kablosu asla aynı anda takılmaz).'),
 ('PETG kasa baskısı (rev8 kasa takımı ve deneme tablası)', 'Kasa', 1, 70.00, Z, 'Evet', 'Hayır', YR, T, '',
  'Deneme tablası 4,12 g. İki kapak ve pil tutucusu dahil tam tabla 52,55 g. Fiyat baskı tahminidir; yerel baskıcıdan ikisi için teklif alın.'),
 ('22 mm kumaş saat kayışı (NATO tipi)', 'Bileklik kayışı', 1, 150.00, Z, 'Evet', 'Hayır', YR, T, '',
  'Kasanın iki kulağındaki yuvalar 22,5 × 2,5 mm. Saatçi ya da Trendyol. Kendinden yapışkanlı velkro sırt sırta yapıştırılınca ≈3 mm oluyor ve yuvaya girmiyor'),
 ('M2 ısıl dişli (heat-set insert)', 'Vida yuvası', 4, 12.50, IB, 'Hayır', 'Hayır', YR, T, '',
  'v82 kasasında GEREKMİYOR (vidalar doğrudan direğe). Stokta da bulunamadı. Kullanmak isterseniz "Al?" = Evet ve poc82.scad\'da FASTEN="insert"'),
]

KUCUK = [
 ('BC337-40 NPN transistör (TO-92)', 'Titreşim motorunu (GPIO12) ve güç ayırma devresini (Q_BAT, Q_USB) sürer', 4, 4.31, Z, 'Evet', 'Hayır', RB, S23, rb('bc337-to92'),
  '3 gerekli (1 motor + Q_BAT + Q_USB) + 1 yedek. Q_BAT ve Q_USB bölme kartında yatık lehimlenir (≤4,5 mm). Planlanan AO3400 MOSFET bu mağazalarda bulunamadı; 2N7000 3,3 V\'ta tam açılmıyor. BC337 + 1 k baz direnci 3,3 V\'ta motoru rahat sürer'),
 ('IRLML6401TRPBF P-kanal MOSFET (SOT-23, −12 V, 4,3 A, 50 mΩ)', 'USB takılıyken TPS7333 çıkışını ve ESP32 3V3 hattını ters akım/çakışmadan ayırır', 2, 6.05, Z, 'Evet', 'Hayır', DN, S23, dn('irlml6401trpbf-43a-12v-005ohm-p-ch-mosfet-smd'),
  '1 gerekli + 1 yedek. Üstten bakış (2 bacak altta): 1 Gate (sol alt), 2 Source (sağ alt → 3V3), 3 Drain (üst → TPS7333 OUT). Pilde R_DS(on) ≈40 mΩ (≈20 mV düşüm); USB takılıyken gövde diyodu ters yönde kalır ve 0 µA geri akım akar'),
 ('3,3 V 500 mW Zener diyot (SOD-123, ±%5)', 'USB 5 V algılama eşiği (yalnız MB 5V ≥ ~4,0 V iken Q_USB\'yi açar)', 2, 1.34, Z, 'Evet', 'Hayır', DN, S23, dn('33v-500mw-5-sod123-zener-diyot'),
  '1 gerekli + 1 yedek. Katot (çizgili uç) MB 5V hattına, Anot 1 kΩ üzerinden Q_USB bazına bağlanır. Pilden gelen sızıntılarda MOSFET\'in yanlış kesilmesini önler'),
 ('1N4148 hızlı diyot', 'Motorun ters gerilimini söndürür (motora ters paralel)', 2, 0.80, Z, 'Evet', 'Hayır', RB, S23, rb('1n4148-100v-450ma-aksiyel-tipli-hizli-diyot'), '1 gerekli + 1 yedek'),
 ('1 kΩ direnç, 1/2 W', 'STOP tuşu (1), BC337 bazı (1), ses süzgeci (2), ses bölücü alt direnci (1), Q_USB Zener seri (1)', 8, 0.55, Z, 'Evet', 'Hayır', RB, S23, '', '6 gerekli + 2 yedek. 1/4 W paketi tükenmiş'),
 ('10 kΩ direnç, 1/4 W', 'Tuş merdiveni (2), ses bölücü (1), GPIO12 pull-down (1), IRLML6401 G–S (1), Q_USB B–E (1), TP4056 R_PROG ≈125 mA (1), gerekirse GPIO2 (1)', 9, 0.25, Z, 'Evet', 'Hayır', RB, S23, '', '7 gerekli + 1 gerekirse + 1 yedek. TP4056 için 10 kΩ ≈0,3 C (400 mAh pilde güvenli varsayılan); GPIO12\'deki dahili R8 = 47 kΩ pull-up\'ı yenmek için 100 kΩ yerine 10 kΩ takılır'),
 ('100 kΩ direnç, 1/4 W', 'Pil gerilim bölücü (2, anahtardan SONRA Pil_SW ucunda) ve Q_BAT baz direnci (1)', 5, 0.25, Z, 'Evet', 'Hayır', RB, S23, '', '3 gerekli + 2 yedek. Anahtardan sonra ve IRLML6401 yalıtımıyla kapalıyken 0 µA kaçak çeker'),
 ('4,7 kΩ direnç, 1/4 W', 'Hücre veri sayfası ≥0,7 C izin veriyorsa TP4056 R_PROG ≈255 mA (1) veya ses kısık kalırsa ses bölücü üst direnci yedeği (1)', 3, 0.25, Z, 'Evet', 'Hayır', RB, S23, rb('14w-4k7-direnc-paketi-10-adet'), 'Güvenli varsayılan R_PROG 10 kΩ\'dur (≈125 mA); 4,7 kΩ yalnızca gelen pil hücresinin ≥0,7 C–1 C şarjı doğrulandığında veya ses bölücü yedeği olarak kullanılır'),
 ('10 nF seramik kondansatör', 'Ses için 2 kademeli RC süzgeç', 4, 0.55, Z, 'Evet', 'Hayır', RB, S23, '', '2 gerekli + 2 yedek'),
 ('100 nF seramik kondansatör', 'Modüllerin besleme ayağına (parazit süzme)', 6, 1.17, Z, 'Evet', 'Hayır', RB, S23, '', ''),
 ('10 µF 25 V elektrolitik kondansatör', 'Regülatörlerin giriş ve çıkışı (TPS7333 + 5 V step-up)', 4, 2.10, Z, 'Evet', 'Hayır', RB, S23, '', '3 gerekli + 1 yedek'),
 ('470 µF 16 V elektrolitik kondansatör', 'Regülatör ve 5 V step-up çıkışı: kararlılık, WiFi ve servo anlık akımı', 3, 4.13, Z, 'Evet', 'Hayır', RB, S23, '', '1 TPS7333 çıkışı (ÖN KART sağ yarı, yatık ≤Ø8 × 12 mm) + 1 adet 5 V step-up çıkışı tamponu (BST_CAP: GPSM ön şeridi [15,0, 20,5, 22,4] üstünde Kapton bantla yatık, uçları WT3\'te servo kırmızı–kahverengi tellerine paralel; 100 nF ise doğrudan step-up pedlerinde) + 1 yedek. TPS7333 veri sayfası: seramik kondansatörlü yükte çıkış kondansatörünün ESR\'si 1,2 Ω\'un altında olmalı'),
 ('6 × 6 mm tact buton', 'READ ve STOP tuşları', 4, 3.00, Z, 'Evet', 'Hayır', YR, T, '',
  '2 gerekli + 2 yedek. 4 bacaklı, 6 × 6 × 5 mm; bacakları basılan tuş plakasından geçer. Robotistan\'da yalnız 200\'lü set var (190,89 TL); tek tek elektronikçiden alınabilir'),
 ('1 × 40 dişi pin header', 'Modülleri sökülebilir takmak (breadboard ve modül soketleri)', 2, 11.53, Z, 'Evet', 'Hayır', RB, S23, '', 'v82 rev6: kart demeti konnektörü kaldırıldı (kasada takılıp sökülemiyordu); kablolar MB\'den modüllere doğrudan lehimlenir'),
 ('1 × 40 erkek pin header (180°, 15 mm)', 'Modül ayakları', 1, 10.35, Z, 'Evet', 'Hayır', RB, S23, '', ''),
 ('Dişi-dişi jumper kablo, 40 adet, 20 cm', 'Kesilip montaj kablosu olarak kullanılır', 1, 49.92, Z, 'Evet', 'Hayır', RB, S23, '', 'Renkli: + için kırmızı, − için siyah ayırın'),
 ('Erkek-dişi jumper kablo, 40 adet, 20 cm', 'Lehimlemeden önce breadboard testi', 1, 56.09, OE, 'Evet', 'Hayır', RB, S23, '', ''),
 ('Büyük boy breadboard (830 pin)', 'Lehimlemeden önce devreyi denemek', 1, 63.36, OE, 'Evet', 'Hayır', RB, S23, rb('breadboard-2'), 'Orta boy breadboard tükendi (23 Kas); Robotistan 830 pin stokta. Önce masada kurup çalıştığını görmek hatayı ucuza yakalar'),
 ('Isıyla daralan makaron 1,5 mm, 1 m', 'Lehimli kablo eklerini yalıtmak', 1, 5.73, Z, 'Evet', 'Hayır', RB, S23, '', ''),
 ('Isıyla daralan makaron 2,5 mm, 1 m', 'Lehimli kablo eklerini yalıtmak', 1, 9.80, Z, 'Evet', 'Hayır', RB, S23, '', ''),
 ('JST konnektör, silikon kablolu, dişi-erkek', 'Pili sökülebilir bağlamak', 1, 24.04, OE, 'Evet', 'Hayır', RB, S23, rb('jst-konektor-silikon-kablolu-disi-erkek'), ''),
]

ALET = [
 ('Havya, 40 W (Marxlow ZD-30B)', 'Lehimleme', 1, 331.90, Z, 'Evet', 'Hayır', RB, S23, rb('marxlow-zd-30b-40w-havya'),
  'Sıcaklık ayarsız ama bu iş için yeterli. Sıcaklık ayarlı istasyon daha rahat ama 5.000 TL üstünde'),
 ('İnce havya ucu, 1 mm (ZD-30B için B2-1)', 'SMD regülatörü ve TP4056 direncini lehimlemek', 1, 74.89, Z, 'Evet', 'Hayır', RB, S23, rb('zd-30b-vida-sikistirmali-havyalar-icin-b2-1-tip-havya-ucu'),
  'Havyanın ürün sayfası yedek uç olarak bunu öneriyor'),
 ('Havya standı, süngerli (ZD-10A kalem havya standı)', 'Sıcak havyayı güvenle bırakmak', 1, 158.83, Z, 'Evet', 'Hayır', RB, S23, '', ''),
 ('Dijital multimetre (ANENG DT830D)', 'Pil kutbu, gerilim ve kısa devre kontrolü', 1, 199.62, Z, 'Evet', 'Hayır', DN, S23, dn('dt830d'),
  'Pili bağlamadan önce kısa devre ve kutup kontrolü için şart'),
 ('Yan keski (Marxlow elektronikçi)', 'Ayak ve kablo kesmek, servo kulaklarını kesmek', 1, 152.48, Z, 'Evet', 'Hayır', RB, S23, '', ''),
 ('Cımbız (TS-11)', 'Küçük parçaları tutmak (regülatör, SMD direnç)', 1, 56.70, Z, 'Evet', 'Hayır', RB, S23, rb('ts14cimbiz'), ''),
 ('Hassas tornavida seti (Proskit SD-9814, 9 parça)', 'M2 yıldız vidalar (PH0 / PH1), servo kolu vidası', 1, 477.66, Z, 'Evet', 'Hayır', RB, S23, '', 'Evde küçük bir yıldız tornavida varsa yeterli'),
 ('Sıcak silikon tabancası, 20 W (Winnboss)', 'Kamerayı tamburda, hoparlörü ve sensörleri sabitlemek', 1, 196.00, Z, 'Evet', 'Hayır', RB, S23, '', '7 mm çubuk kullanır'),
 ('Maket bıçağı', 'Baskı çapaklarını temizlemek, kablo soymak', 1, 30.00, Z, 'Evet', 'Hayır', YR, T, '', ''),
 ('Bilgisayar (Windows / Linux / macOS)', 'Yazılımı yüklemek', 1, 0.00, Z, 'Evet', 'Evet', '—', '—', '', ''),
 ('USB-A – Micro-USB veri/şarj kablosu (1 m)', 'ESP32-CAM-MB programlayıcıyı bilgisayara bağlamak', 1, 135.00, Z, 'Evet', 'Hayır', TY, S23, 'https://www.trendyol.com/genel-markalar/mikro-usb-hizli-sarj-data-kablosu-1-mt-p-7014025',
  'ESP32-CAM-MB Micro-USB soketli olduğu için veri destekli Micro-USB kablo gerekir (TP4056\'nın kendi USB-C\'si kullanılmaz). Direnc.net 30,20 TL kablo yalnız şarj amaçlı olduğu için KULLANILMAZ.'),
 ('3D yazıcı (PETG basabilen)', 'Kasa', 1, 0.00, Z, 'Hayır', 'Hayır', '—', '—', '',
  'Yoksa okulun / bir baskı hizmetinin yazıcısı. Baskı bedeli "Elektronik" sayfasındaki kasa satırında'),
 ('Lehim pompası (ZD-809)', 'Yanlış lehimi sökmek', 1, 103.67, OE, 'Evet', 'Hayır', RB, S23, '', ''),
 ('Büyüteçli yardımcı el (Marxlow ZD-11P)', 'Lehimlerken parçayı tutmak', 1, 158.03, OE, 'Evet', 'Hayır', RB, S23, '', ''),
 ('Dijital kumpas', 'Parçaları ölçüp CAD\'e yazmak, servo kolunu Ø12 mm\'ye kesmek', 1, 300.00, Z, 'Evet', 'Hayır', YR, T, '',
  'Montajdan önce kart yığını, USB portu yüksekliği, modüller ve servo ölçülüp poc82.scad\'a yazılacak; cetvel 0,1 mm\'yi göstermez'),
 ('El matkabı (pin vise) + 1,5 mm ve 2 mm matkap ucu', 'Dar basılan vida ve ızgara deliklerini açmak', 1, 150.00, OE, 'Evet', 'Hayır', YR, T, '',
  'Delikler dar çıkarsa. Robotistan ve Direnc.net\'te el tipi pin vise bulunamadı; hırdavat'),
 ('İğne eğe seti', 'U yuvası, USB deliği ve tambur mili oturmazsa rahatlatmak', 1, 150.00, OE, 'Evet', 'Hayır', YR, T, '',
  'Hırdavat. Direnc.net\'te Proskit 8PK-605A 506,15 TL'),
 ('Koruyucu gözlük', 'Lehim sıçraması ve kesilen ayaklara karşı', 1, 75.00, OE, 'Evet', 'Hayır', YR, T, '', ''),
 ('Kablo soyucu (Proskit CP-108)', 'Kablo soymak', 1, 517.72, OE, 'Hayır', 'Hayır', RB, S23, '', 'Yan keski ya da maket bıçağıyla da olur; bu yüzden "Al?" = Hayır'),
]

SARF = [
 ('Lehim teli, 1 mm, tüp (Proskit 9S001)', 'Lehimleme', 1, 199.08, Z, 'Evet', 'Hayır', RB, S23, rb('proskit-9s001-10mm-tup-lehim-teli'), 'Prolink 17 g tüp tükendi (13 Kas)'),
 ('Lehim pastası / flux, 50 g (Proskit 8S005)', 'SMD regülatörü ve TP4056 direncini lehimlemek', 1, 199.08, Z, 'Evet', 'Hayır', RB, S23, rb('proskit-lehim-pastasi-8s005'),
  'Küçük parçada lehimin akmasını sağlar; sonra alkolle temizleyin. Sıvı flux (Kurtel KLF-26, 286,27 TL) da olur'),
 ('Sıcak silikon çubuğu, 7 mm × 30 cm', 'Silikon tabancası için', 5, 2.08, Z, 'Evet', 'Hayır', RB, S23, '', ''),
 ('Hızlı yapıştırıcı (Japon yapıştırıcısı)', 'Tamburu servo koluna, kubbeyi kapağa yapıştırmak', 1, 40.00, Z, 'Evet', 'Hayır', YR, T, '', ''),
 ('Zımpara kağıdı, 240 ve 400 kum', 'Baskı yüzeylerini düzeltmek', 1, 20.00, Z, 'Evet', 'Hayır', YR, T, '', ''),
 ('Çakmak', 'Makaronu daraltmak', 1, 15.00, Z, 'Evet', 'Hayır', YR, T, '', 'Havyanın gövdesi de olur'),
 ('Kapton bant, 6 mm × 33 m', 'Pili ve kart altlarını yalıtmak', 1, 71.50, OE, 'Evet', 'Hayır', RB, S23, '', ''),
 ('Çift taraflı bant, 8 mm × 3 m', 'Modülleri kasaya tutturmak', 1, 78.64, OE, 'Evet', 'Hayır', DN, S23, dn('8mm-cift-tarafli-bant-3mt'), ''),
 ('İzopropil alkol + eski diş fırçası', 'Flux kalıntısını temizlemek', 1, 80.00, OE, 'Evet', 'Hayır', YR, T, '', 'Eczane / elektronikçi'),
]

SOFT = [
 ('Arduino IDE 2', 'Yazılımı derleyip yüklemek', 'arduino.cc', 'Ücretsiz', 'Ya da VS Code + PlatformIO'),
 ('"esp32 by Espressif Systems" kart paketi', 'ESP32-CAM desteği ve kamera sürücüsü (kart: "AI Thinker ESP32-CAM")', 'Arduino IDE → Kart Yöneticisi', 'Ücretsiz', 'Kart seçimi: "AI Thinker ESP32-CAM"'),
 ('CH340 USB sürücüsü', 'ESP32-CAM-MB programlayıcının USB yongası', 'wch-ic.com', 'Ücretsiz', 'Linux ve yeni macOS\'ta gerekmez; Windows\'ta kart görünmezse kurun'),
 ('Proje yazılımı: firmware/poc/', 'Pin planı (EspCamBoard.h), tuş merdiveni (KeyLadder.h), servo tambur (ServoDrum.h)', 'Bu proje', '—',
  'Hazır ve testli: 248 senaryo, 2.394 kontrol. Yazılacak: ADS1115 ve MPU6050 sürücüleri, ses örnekleyici, kamera pin tablosu, ana program'),
 ('Dilimleyici: PrusaSlicer, OrcaSlicer ya da Cura', 'STL\'den yazıcı dosyası (G-code) üretmek', 'Üreticilerin siteleri', 'Ücretsiz', 'PrusaSlicer 2.9.2 ile doğrulandı; kendi yazıcınızda önizlemeye bakın'),
 ('OpenSCAD', 'Ölçüler değişirse kasayı yeniden üretmek (poc82.scad)', 'openscad.org', 'Ücretsiz', 'İsteğe bağlı'),
 ('Python 3', 'Kasa kontrollerini yeniden çalıştırmak (check_poc82.py, print_check_poc82.py)', 'python.org', 'Ücretsiz', 'İsteğe bağlı; ölçü değişince'),
 ('Telefon tarafı (OCR ve konuşma)', 'Cihaz yalnız fotoğraf çekip gönderir; yazıyı telefon / bulut okur', '—', '—', 'Yazılacak'),
]

PRINT = [
 ('poc82-base.stl', 'Taban', 1, '81,6 × 63 × 31,4', 34.4, 220.5),
 ('poc82-shelf.stl', 'Ara raf (sol bölme, 2. kat)', 1, '37,3 × 37,4 × 1,2', 1.9, 16.5),
 ('poc82-deck.stl', 'GPS rafı (3. kat, ayakları üstte, doğru döndürülmüş)', 1, '37,1 × 36,9 × 7', 2.1, 18.9),
 ('poc82-adasup.stl', 'Adafruit 4524 taşıyıcı ayağı (ters basılır, GPS rafına oturur)', 1, '8,4 × 10 × 9,2', 0.8, 8.2),
 ('poc82-batret.stl', 'Pil tutucusu (ön ve arka raylara geçer)', 1, '40 × 12 × 1,2', 0.7, 6.0),
 ('poc82-lid-dev.stl', 'Geliştirme kapağı (büyük pencereli)', 1, '70 × 63 × 3,8', 3.0, 23.6),
 ('poc82-lid-closed.stl', 'Kapalı gösterim kapağı', 1, '70 × 63 × 3,8', 7.3, 62.5),
 ('poc82-hood.stl', 'Servo kubbesi, arkasında kablo bacası (her kapağa bir tane)', 2, '32,6 × 18,6 × 4,5', 1.4, 10.0),
 ('poc82-drum.stl', 'Kamera tamburu (simetrik ±0,40 mm kablo yarığı; dik basılır, 3 mm brimi STL\'de)', 1, '19 × 19 × 17,3', 0.8, 8.9),
 ('poc82-caps.stl', 'READ / STOP tuş başlıkları (flanşlı, Ø7,2)', 1, '16,3 × 9,6 × 5,1', 0.5, 5.3),
 ('poc82-keyplate.stl', 'Tuş plakası (tuşların bacakları deliklerinden geçer)', 1, '15,2 × 11 × 1,6', 0.3, 2.7),
]
PRINT_SET = [('Dilimleyici', 'PrusaSlicer 2.9.2 ile dilimlendi (REHBER-PETG-0.4mm.ini, 0,1 mm fil ayağı telafisi), uyarı yok; 200 × 200 tablada tek tabla G-code etek dahil 6 sa 29 dk / 52,55 g. Süreler genel Marlin yazıcısı için; kendi yazıcı profilinizle yeniden dilimleyin'),
 ('Önce deneme tablası', 'poc82-fit-test.stl, ≈4,1 g, ≈37 dk: kapak deliği, vida direği (Ø1,7 × 8,5 mm kılavuz), ±0,75 mm dikey mil yuvası ve mil, pim ve raf deliği, kayış kulağı, USB deliği (13,8 × 7,6 mm; hem USB-C hem Micro-USB fişine uyumlu), tuş başlıkları ve tuş plakası. Montaj sayfasındaki "Deneme baskısı" adımı'),
 ('Malzeme', 'PETG'), ('Meme', '0,4 mm, 235–245 °C'), ('Tabla', '75–85 °C'),
 ('Katman', '0,2 mm'), ('Duvar', '3 duvar'), ('Doluluk', '%25 gyroid'), ('Destek', 'Yok'),
 ('Brim', 'Tamburun 3 mm brimi STL\'nin içinde (tek tabla dosyasında da var); dilimleyicide ayrıca brim vermeyin'), ('Hepsi tek tablada', 'poc82-build-plate.stl, ≈54,6 g STL (dilimleyicide ≈52,55 g), 12 baskı kalemi (kubbe iki adet), 158,1 × 159,0 mm (tamburun brimi dahil): 200 × 200 mm tablaya 6 mm etekle (X: 14,77–185,22 mm, Y: 14,32–185,67 mm) sığar. Daha küçük tablada parçaları ayrı basın (en büyüğü taban, 81,6 × 63,0 mm)'),
 ('Filament', 'Kuru olmalı: nemli PETG iplik bırakır, yüzeyi kabarır ve delikleri daraltır'),
 ('İlk katman', 'Dilimleyicide fil ayağı telafisi (elephant foot) varsa 0,1–0,15 mm. Tasarım ilk katmanın 0,2 mm yayılmasına göre denetlendi'),
 ('Dikiş (seam)', 'Arkada ya da köşede; tuş başlıklarında ve tambur milinde kabarık dikiş kaymayı zorlaştırır'),
 ('Dosyaların yeri', 'mechanical/v82-poc-dilimlenmis/stl/')]

PINS = [
 ('GPIO 14', 'I²C SDA', 'MPU6050 (0x68), MAX30102 (0x57), ADS1115 (0x48) — MAX30102 önce tek başına 3,3 V için denenir', ''),
 ('GPIO 15', 'I²C SCL', 'Aynı üç modül', ''),
 ('GPIO 13', 'GPS (UART2 RX)', 'GY-NEO6MV2 TX; GPS\'in RX ucu bağlanmaz; 9600 baud (modül beslemesi Pil_SW\'den)', ''),
 ('GPIO 4', 'Servo sinyali', 'SG90 turuncu kablo (kırmızı → 5 V step-up, kahverengi → GND). ESP32-CAM üstündeki R13 (1 kΩ SMD, flaş LED bazı) havya ile sökülür; flaş LED\'i TPS7333\'ten 150–300 mA çekmez', ''),
 ('GPIO 12', 'Titreşim', '1 kΩ → BC337 bazı; GPIO12–GND arasına 10 kΩ (dahili R8 = 47 kΩ pull-up\'ı yener; 100 kΩ değil). BC337 düz yüz size bakarken: kolektör, baz, emiter. PWM ≤ %70–75', ''),
 ('GPIO 2', 'Ses (PWM)', '1 kΩ → 10 nF GND\'ye → 1 kΩ → 10 nF GND\'ye → 10 kΩ (kısık kalırsa 4,7 kΩ) → PAM8403 INL; INL → 1 kΩ → GND; boş sağ giriş INR → GND', ''),
 ('ADS1115 AIN0', 'READ / STOP', '3,3 V → 10 kΩ → AIN0; AIN0 → READ → 10 kΩ → GND; AIN0 → STOP → 1 kΩ → GND', ''),
 ('ADS1115 AIN1', 'Pil gerilimi', 'Pil_SW (anahtardan SONRA) → 100 kΩ → AIN1 → 100 kΩ → GND (kapalıyken 0 µA kaçak)', ''),
 ('GPS besleme', '—', 'GY-NEO6MV2 VCC → Pil_SW (anahtardan SONRA, 3,5–4,2 V; 3,3 V DEĞİL), GND → GND. Dahili LDO temiz 3,3 V üretir, TX 3,3 V kalır, TPS7333\'ten 45–67 mA yük kalkar', ''),
]
POWER = [
 ('Pil → anahtar → TPS7333 → 3,3 V', 'TPS7333 (SOIC-8, TI SLVS124): 1 GND, 2 EN → GND, 3-4 IN ← Pil_SW, 5-6 OUT, 7 SENSE → OUT, 8 RESET boşta. Girişe 10 µF; çıkışa 10 µF + 470 µF (ESR < 1,2 Ω, OUT–GND dibinde). TPS7333 OUT ile ESP32 3V3 arasına IRLML6401TRPBF P-MOSFET (1 Gate, 2 Source → 3V3, 3 Drain → TPS OUT; G–S 10 kΩ) + Q_BAT/Q_USB/3,3 V Zener ayırma anahtarı konur: pilde ≈20 mV kayıp (40 mΩ), USB takılıyken MOSFET kesilir ve gövde diyodu ters kalarak TPS7333\'e 0 µA geri akım geçirir'),
 ('USB güç ayırma (Q_BAT, Q_USB, Zener)', 'Q_BAT (BC337): E → GND, C → IRLML6401 Gate, B ← 100 kΩ ← Pil_SW. Q_USB (BC337): E → GND, C → Q_BAT B, B → 10 kΩ → GND ve B ← 1 kΩ ← 3,3 V Zener Anot, Zener Katot (çizgili uç) ← MB 5V. Yalnız pilde Q_BAT iletir (MOSFET AÇIK). MB USB takılıyken (anahtar açık/kapalı fark etmez) MB 5V Zener üzerinden Q_USB\'yi açar → Q_BAT kesilir → IRLML6401 tam KESİMDE kalır, AMS1117 ve TPS7333 hiç çarpışmaz'),
 ('Pil → anahtar → 5 V step-up → SG90', 'Pil_SW → 5 V mini step-up (ZORUNLU KUMPAS KAPISI: alttaki 3 düz pin söküldükten sonra ≤ 10,5 × 11,8 × 6,2 mm olmalı; 20×20 mm veya 26×18 mm yedek kart mevcut kasaya CAD büyütmeden SIĞMAZ) + step-up pedlerinde 100 nF + GPSM ön şeridindeki Kapton yalıtımlı 470 µF (BST_CAP; uçları WCAP kanalından WT3\'e iner ve servonun kırmızı–kahverengi tellerine paralel lehimlenir) → SG90 kırmızı; PWM durunca akım düşer'),
 ('Pil → anahtar → PAM8403 ve GPS', 'Pil_SW doğrudan PAM8403 5V/VCC\'ye (2,5–5,5 V) ve GY-NEO6MV2 VCC\'ye (3,5–4,2 V, dahili 3,3 V LDO çift dropout olmadan çalışır) bağlanır'),
 ('Hoparlör', 'PAM8403 L+ ve L− arasına (köprü çıkış, hiçbir uç GND\'ye bağlanmaz). Kullanılmayan sağ giriş (INR / R) mutlaka GND\'ye bağlanır'),
 ('Titreşim motoru', 'Pil_SW → motor + ; motor − → BC337 kolektör ; BC337 emiter → GND ; 1N4148 motora ters paralel (çizgili uç + tarafında). GPIO12 → 1 kΩ → baz ve GPIO12 → 10 kΩ → GND. Tam dolu pilde (4,2 V) 3 V motoru korumak için yazılımda PWM en fazla %70–75 sürülür'),
 ('Şarj', 'MB 5 V doğrudan TP4056 IN+\'ya bağlanır (1N5819 kaldırıldı → 0,35–0,45 V düşüm yok, tam 4,20 V şarj); TP4056 IN− → GND ; B+ / B− → pil. DİKKAT: Cihaz anahtarı şarj yolunu kesmez; bu yüzden R_PROG değişikliği ve şarj akımı ölçümü İLK pilli USB testinden ÖNCE tamamlanır. Şarj sırasında pil anahtarı KAPALI olmalı. TP4056 USB-C\'si ve MB Micro-USB\'si asla aynı anda takılmaz'),
 ('TP4056 şarj akımı', 'İLK PİLLİ USB TESTİNDEN ÖNCE: modüldeki 1,2 kΩ ("122", ≈1 A = 2,5 C) sökülür. Güvenli varsayılan olarak 10 kΩ (≈120–130 mA ≈ 0,3 C) takılır; gelen 400 mAh hücrenin veri sayfası ≥ 0,7 C–1 C şarjı açıkça doğruluyorsa 4,7 kΩ (≈255 mA ≈ 0,64 C) seçilebilir. Bağlı pille ilk USB testinden önce V_PROG veya seri ampermetreyle gerçek şarj akımı doğrulanır'),
 ('Kart bağlantıları', 'v82 rev6: KONNEKTÖR YOK. Dokuz kablo ESP32-CAM-MB alt yüz header lehimlerine (5V, GND, 3V3, GPIO 14, 15, 13, 4, 12, 2) lehimlenir ve doğrudan modüllere gider: kartın altından (WU_L, WU_D ve WU_T), bölme ile pil arasındaki kanaldan (WL) alt kata, sağ raf yarığından (WA) rafa. ESP32-CAM MB\'den lehimsiz çıkar; MB kasada kalır (çıkarmak için kablolar sökülür). ESP32-CAM üstündeki R13 (1 kΩ SMD) flaşı kapatmak için sökülür'),
 ('Kart kabloları: nereye, ne boyda', '5V → TP4056 IN+ ve 3,3 V Zener katodu | GND (ESP32-CAM 5V pininin yanındaki) → ortak GND | 3V3 ↔ ön karttaki IRLML6401 Source ve MPU6050, MAX30102, ADS1115 VDD | GPIO14 SDA, GPIO15 SCL → MPU6050, MAX30102, ADS1115 | GPIO13 → GPS TX | GPIO4 → servo turuncu | GPIO12 → titreşim sürücüsü (1 kΩ baz, 10 kΩ GND) | GPIO2 → bölme kartındaki ses süzgeci. Her kablonun MB ucunu etiketleyin. Boy = kanal yolu + 40 mm servis payı (modül kasanın üstüne kaldırılıp lehimlenebilsin); fazlası WL kanalında ve raftaki WH cebinde (eski konnektör yeri, PAM8403 arkası, 13 × 15 mm) toplanır. Her ekten sonra MB ucundan modül ucuna süreklilik ölçülür'),
 ('Kamera FFC uzatması (A-Tipi)', 'Orijinal OV2640 kuyruğu tamburun arkasından Adafruit 4524 soketine girer. 4524 sağda ESP32-CAM, solda basılı adasup ayağı üzerinde taşınır. 70 mm A tipi şeridin 4524 tarafında 5 mm ve kart soketi tarafında 4 mm açık takviyesi düz kalır. Esnek şerit iki geri dönüşle 4524 üzerinden geçer, iki 45° katla 13,25 mm sağa kayar ve kart soketine önden girer. Enerji vermeden önce masa testindeki pin sırasını doğrulayın.'),
 ('Devrelerin yeri', 'ÖN KART (7 × 5 delik, 18 × 13,6 mm; nabız sensörünün üstünde, tamburun altında): TPS7333 dönüştürücü (sol ≤ 6,2 mm), 10 µF giriş, çıkışa 10 µF + 470 µF (sağda yatık ≤ 9,8 mm) ve OUT pedi üstünde IRLML6401 (SOT-23) + 10 kΩ (G–S). Üstüne sol yarıda Kapton bantla 5 V mini step-up (tamburdan 1,6 mm açık; pedlerinde 100 nF). 2. 470 µF TAMPONU (BST_CAP, Ø8 × 12 mm): GY-NEO6MV2 modülü ön şeridinde ([15,0, 20,5, 22,4] konumunda Kapton bantla yatık, GPSA önünden +2,0 mm, kapaktan +1,0 mm açık; WCAP kanalından WT3\'teki servo kırmızı–kahverengi tellerine paralel). BÖLME KARTI (6 × 5 delik, 16 × 13 mm; raf altında, tavan boşluğu 6,9 mm): ses süzgeci/bölücü + Q_BAT ve Q_USB (yatık TO-92 ≤ 4,5 mm), 3,3 V SOD-123 Zener, 1 kΩ, 10 kΩ, 100 kΩ (tek Gate kablosu ön kanalla ön karta gider). ADS1115 DELİKLERİNDE: VDD–A0 10 kΩ; READ 10 kΩ ve STOP 1 kΩ; A1–GND 100 kΩ (üst 100 kΩ Pil_SW\'ye). KABLO ÜSTÜNDE: 1N4148 motora ters paralel. MOTOR YANI: BC337 + 1 kΩ + 10 kΩ (GPIO12→GND)'),
 ('GND pini', 'Kart kablolarının GND\'si ESP32-CAM\'in 5V pininin YANINDAKİ GND\'dir. U0T\'nin yanındaki "GND" (bazı kartlarda "GND/R") çoğu kartta reset hattıdır; oraya lehimlenirse kart açılmaz. Lehimden önce multimetreyle MB\'nin Micro-USB metal kılıfına süreklilik ölçün'),
 ('Pil ölçümü', 'Bölücü anahtardan SONRA Pil_SW ucuna bağlanır. Anahtar kapalıyken 0 µA ESD diyot kaçağı çeker. USB takılı ve anahtar kapalıyken IRLML6401 tam kesimde olduğu için Pil_SW = 0,00 V kalır; yazılım USB modunda sahte pil okumaz'),
 ('Ses seviyesi', 'HW-104 (PAM8403) girişinde zaten 10 kΩ (103) seri direnç vardır (gerçek kazanç ≈10×). GPIO2 süzgeci + 10 kΩ/1 kΩ ile toplam ÷13,4 zayıflatma verir (≈0,10 W); masa testinde ses kısık kalırsa yedek 4,7 kΩ takılıp ≈0,3 W alınabilir. INR (boş R girişi) mutlaka GND\'ye bağlanır'),
 ('GPIO2 ve yükleme', 'Yazılım yüklerken GPIO2 düşük olmalı. RC süzgeç DC yol vermez; ses bölücüsü (10 kΩ veya 4,7 kΩ) GPIO2\'ye ≈13 kΩ (veya ≈7,7 kΩ) GND yolu verir. Yükleme yine "boot mode" hatası verirse GPIO2–GND arasına 10 kΩ takın'),
 ('Pil süresi (hesap, ölçüm değil)', 'GPS ve amfi kapatılamıyor; toplam ≈150–180 mA (GY-NEO6MV2 TPS7333 yerine Pil_SW\'den beslendiği için regülatör ısısı düşer). 400 mAh pille ≈2–2,5 saat; anahtar kapalıyken 0 µA'),
 ('microSD yuvası', 'Boş kalır: kart takılmaz, pinleri (2, 4, 12, 13, 14, 15) bu devrede kullanılıyor'),
 ('I²C hatları', 'Alkatronik MAX30102 ortak hatta bağlanmadan ÖNCE tek başına 3,3 V ile denenip SDA/SCL ≈ 3,3 V doğrulanmalı (1,8 V ise köprü 3,3 V\'a alınır). Ortak hatta paralel pull-up ≈1,27 kΩ olur (I_OL ≈ 2,28 mA < 3 mA, I²C standardına uygun)'),
 ('USB takılıyken', 'MB Micro-USB takıldığında MB 5V, 3,3 V Zener ve Q_USB üzerinden IRLML6401\'i tam kesime sokar; Pil_SW = 0,00 V kalır, AMS1117-3.3 ile TPS7333 çarpışmaz ve TPS7333 gövde diyoduna ters akım akmaz. Anahtar kapalıyken pil kaçağı TP4056 BAT ucu nedeniyle < 2 µA (toplam < 5 µA, multimetrede 0,00 mA); şarj için pil anahtarı KAPALI tutulur'),
]

# (aşama, ne yapılacak, gereken alet ve malzeme). Each tool name must start an item name in the lists above:
# the script checks it, so every tool the assembly needs is on the shopping list.
STEPS = [
 ('Hazırlık', 'Sipariş gününde stoku yeniden kontrol edin; önce E-Komponent\'ten Adafruit 4524\'ü sipariş edin (7–10 iş günü Yurtiçi Kargo). Özdisan\'dan 70 mm DÜZ (A-Tipi, "Top On Both Side") 24 pin 0,5 mm FFC\'yi aynı siparişte alın;  ESP32-CAM setinin orijinal OV2640 (RHYX-M21-45 değil) olduğunu doğrulayın', ['Bilgisayar']),
 ('Hazırlık', 'Parçalar gelince multimetreyle pil gerilimini ölçün (3,7–4,2 V) ve kabloların kutbunu not edin', ['Dijital multimetre']),
 ('Masa testi', 'Kamera uzatması (ENERJİ VERMEDEN ÖNCE ölçülür): (1) ESP32-CAM\'i programlayıcıya takıp orijinal kısa kabloyla örnek kamera programını çalıştırın. Kabloyu sökmeden soket ağzının öne (microSD ucuna) baktığını görün ve kuyruğun soketin pin 1 tarafındaki kenarını kalemle işaretleyin. (2) Kamera takılı DEĞİLKEN 70 mm DÜZ FFC\'yi sokete kuyruğun girdiği yüzle takın; enerji vermeden FFC\'nin serbest ucunda pin 1 tarafından sayarak 2. ve 15. kontaklar ESP32-CAM GND pinine bip etmeli, 10. ve 23. kontaklar ETMEMELİ (standart 24 pin OV2640\'ta 2 = AGND, 15 = DGND; tersi 1↔24 ters bağlantıdır ve kamerayı yakar). FFC\'nin pin 1 kenarını işaretleyin. (3) Kamera kuyruğunu ve FFC\'yi Adafruit 4524\'e iki işaret AYNI tarafta olacak şekilde takıp kilitleri kapatın. Ancak bundan sonra enerji verip temiz JPEG çekildiğini doğrulayın (tambur içine girmeden uzatma hattını sınayın)',
  ['Bilgisayar', 'USB-A – Micro-USB veri/şarj kablosu', 'Dijital multimetre']),
 ('Masa testi', 'Modüllerin pin header\'ları takılı gelmediyse önce lehimleyin. Breadboard\'da ÖNCE YALNIZ Alkatronik MAX30102 modülünü 3,3 V\'a bağlayıp SDA ve SCL gerilimini ölçün (≈3,3 V olmalı; 1,8 V ise arka köprüyü 3,3 V\'a alın). Ardından MPU6050 (0x68), MAX30102 (0x57) ve ADS1115\'i (0x48) aynı I²C hattına bağlayıp I²C taraması yapın; ESP32-CAM\'e microSD kart takmayın',
  ['Havya, 40 W', 'Havya standı', 'Lehim teli', 'Büyük boy breadboard', 'Erkek-dişi jumper kablo', 'Bilgisayar', 'Dijital multimetre']),
 ('Masa testi', 'ESP32-CAM üstündeki flaş LED baz direnci R13\'ü (1 kΩ SMD) ince uçla sökün (GPIO4 servo darbesi 150–300 mA LED yakmasın). Servoyu (SG90) 5 V mini step-up (470 µF tamponlu) üzerinden yükte deneyin (5 V çökerse 1200 mA yedek kartı kullanın); ardından titreşimi (BC337 + GPIO12\'de 10 kΩ pull-down, PWM ≤ %70–75) ve sesi (RC + 10 kΩ/1 kΩ, kısık kalırsa 4,7 kΩ + PAM8403 INR → GND) tek tek deneyin',
  ['Büyük boy breadboard', 'Erkek-dişi jumper kablo', 'Bilgisayar', 'Dijital multimetre', 'İnce havya ucu', 'Havya, 40 W', 'Cımbız', '5 V 1200 mA']),
 ('Ölçü', 'Kumpasla ölçüp poc82.scad başına yazın: ZORUNLU KUMPAS KAPISI — Robotistan 5 V mini step-up kartı (alttaki 3 düz pin sökülünce) ≤ 10,5 × 11,8 × 6,2 mm olmalıdır (satıcı fotoğrafı 2,54 mm pin aralığıyla ölçeklenince pin kenarı ≈10,2 mm; görseldeki "20 mm" yazısı yanlış); 20×20 mm veya 26×18 mm gelirse tabanı basmadan önce kasayı büyütün veya uyumlu kart seçin. Ayrıca ölçün: kısa OV2640 kablosu (≈21 × 12,5 mm) + Adafruit 4524 (18,3 × 10,3 × 2,0 mm, kulaklar açık 13,0 mm) + 70 mm A-Tipi FFC; ESP32-CAM kamera soketi ağzının öndeki microSD kenarına uzaklığı (nominal 23,5 mm; gerçek ağız yüksekliğini ve şeridin kapak altı boşluğunu doğrulayın); MB yığını (kart + dişi header ≈10,1 mm, tüm yığın ≈16 mm); Direnc.net SG90 (23,1 × 12,2 × 29 mm, 31 mm yığın) ve kablo çıkışı; IC206 kolu; 470 µF (≤Ø8 × 12 mm); kart yığını, MB alt lehimleri, Micro-USB soketinin kart ortasına göre yanal konumu (delik ±0,40 mm alır), MAX30102, TP4056, ADS1115 ve GPS modülü + anten. Sonra check_poc82.py\'yi yeniden çalıştırın',
  ['Dijital kumpas', 'Bilgisayar']),
 ('Deneme baskısı', 'Önce deneme tablasını basın (poc82-fit-test.stl, ≈37 dk). Tuş başlığı kapak deliğinde kendi ağırlığıyla kaymalı; M2 vida kapak deliğinden elle geçmeli ve vida direğine diş açarak girmeli; tambur mili U yuvasına zorlanmadan girip dönmeli; raf deliği pime oturmalı; kayış kulaktan geçmeli; Micro-USB kablosu delikten üst kenara değmeden girmeli; tuş bacakları plakadaki deliklerden geçmeli. Biri sıkıysa yazıcının akış ya da fil ayağı ayarını düzeltip yeniden basın; ancak hepsi olunca tabanı basın',
  ['3D yazıcı', 'Dijital kumpas', 'Hassas tornavida seti', 'USB-A – Micro-USB veri/şarj kablosu', '22 mm kumaş saat kayışı']),
 ('Baskı', 'Önce yalnız tabanı basıp parçaları içine koyarak deneyin; sığıyorsa geri kalanını basın. Çapakları ve tamburun brimini temizleyin',
  ['3D yazıcı', 'Maket bıçağı', 'Zımpara kağıdı', 'İğne eğe seti', 'El matkabı']),
 ('Baskı kontrolü', 'Her parçayı montajdan önce deneyin: tuş başlıkları kapaktaki deliklerinde kendi ağırlığıyla kayıyor; tambur mili dikmedeki U yuvasına zorlanmadan girip dönüyor; ara raf iki pime ve duvar rafına oturuyor; M2 vida kapak deliğinden elle geçiyor; kayış iki kulaktan geçiyor; Micro-USB kablosu arka delikten girerken üst kenara değmiyor. Sıkı olanı iğne eğe ya da zımparayla açın, zorlamayın (PETG çatlar)',
  ['İğne eğe seti', 'Zımpara kağıdı', 'Dijital kumpas', 'Hassas tornavida seti']),
 ('Lehim', 'TP4056 şarj akımı (PİL BAĞLANMADAN ÖNCE ZORUNLU ADIM): Teslim edilen 400 mAh Li-Po pilin izin verdiği şarj akımını kontrol edin (Power-Xtra PX502535: standart 0,2 C = 80 mA, üst sınır 0,5–1 C). TP4056 üzerindeki 1,2 kΩ R_PROG ("122" ≈ 1 A = 2,5 C) sökün; güvenli varsayılan olarak 10 kΩ (≈120–130 mA ≈ 0,3 C) lehimleyin (yalnız pil veri sayfası ≥ 0,7 C–1 C şarjı doğruluyorsa 4,7 kΩ ≈ 255 mA takın). Multimetreyle direnci ölçün ve pilsiz/ampermetreli veya V_PROG pini üzerinden gerçek şarj akımını doğrulayın',
  ['Havya, 40 W', 'İnce havya ucu', 'Lehim pastası', 'Cımbız', 'Lehim teli', 'Dijital multimetre', '10 kΩ direnç', '4,7 kΩ direnç']),
 ('Lehim', 'Pertinaksı yan keskiyle iki parçaya bölün: ön kart 7 × 5 delik, bölme kartı 6 × 5 delik. ÖN KART: TPS7333\'ü dönüştürücü karta lehimleyip pertinaksa takın; 10 µF giriş, OUT–GND dibine yatık 10 µF + 470 µF çıkış kondansatörü (sol ≤ 6,2 mm, sağ ≤ 9,8 mm) ve OUT pedi üstüne IRLML6401TRPBF P-MOSFET (Drain→TPS OUT, Source→3V3, G–S arası 10 kΩ) lehimleyin. 5 V mini step-up kartının (≤ 10,5 × 11,8 × 6,2 mm doğrulandıktan sonra) alttaki 3 düz pin header\'ını lehim pompasıyla söküp pedlerine 100 nF ve çıkış kabloları lehimleyin; 2. 470 µF kondansatörü (BST_CAP, GPSM önü) için kablo bırakın. BÖLME KARTI: ses süzgeci/bölücü + Q_BAT, Q_USB (yatık BC337 ≤ 4,5 mm), 3,3 V Zener, 1 kΩ, 10 kΩ, 100 kΩ kurun (tek Gate kablosu ön kanalla ön karta gider; PAM8403 boş INR → GND). ADS1115 ve kablolar: 4 direnç + AIN1 üst 100 kΩ → Pil_SW; GY-NEO6MV2 VCC → Pil_SW; MB 5V doğrudan TP4056 IN+\'ya; 1N4148 motora ters paralel; motor yanına BC337 + 1 kΩ + 10 kΩ (GPIO12→GND). Ekleri makaronlayıp alkolle silin',
  ['Havya, 40 W', 'İnce havya ucu', 'Havya standı', 'Lehim teli', 'Lehim pastası', 'Cımbız', 'Büyüteçli yardımcı el',
   'Yan keski', 'Isıyla daralan makaron', 'Çakmak', 'İzopropil alkol', 'Lehim pompası', 'IRLML6401TRPBF', '3,3 V 500 mW Zener diyot', 'BC337-40', '10 kΩ direnç', '1 kΩ direnç']),
 ('Lehim', 'Kart kabloları (konnektörsüz): ESP32-CAM\'i MB\'den çıkarın. MB alt yüzündeki header lehimlerine dokuz kablo lehimleyin (5V, GND (5V yanı), 3V3, GPIO14, GPIO15, GPIO13, GPIO4, GPIO12, GPIO2) ve her birinin MB ucunu makaron/etiketle işaretleyin. Boy: kanal yolu + 40 mm servis payı. Ön kart, motor, anahtar ve sensör uçlarını kasanın dışında lehimleyip yalıtın. Diğer modül uçlarını da modüller sabitlenmeden önce hazırlayın; her ekten sonra MB ucundan modül ucuna sürekliliği ölçün',
  ['Havya, 40 W', 'İnce havya ucu', 'Lehim teli', 'Dişi-dişi jumper kablo', 'Yan keski', 'Isıyla daralan makaron', 'Çakmak', 'Dijital multimetre']),
 ('Lehim', 'Kısa devre ve kutup kontrolü (enerji vermeden önce): multimetreyle 3,3 V–GND, 5 V–GND, Pil+–GND arasında kısa devre olmadığını, MB 5V ile TP4056 IN+ sürekliliğini ve TP4056 R_PROG değerini (10 kΩ / veya doğrulandıysa 4,7 kΩ) ölçün', ['Dijital multimetre']),
 ('Lehim', 'Besleme testi (4 kontrol — TP4056 R_PROG değiştirilip doğrulandıktan sonra): (1) USB takılı + anahtar KAPALI → Pil_SW = 0,00 V, TP4056 IN+ ≥ 4,6 V ve ölçülen şarj akımı hücre C-sınırı içinde (10 kΩ ile ≈125 mA); (2) USB takılı + anahtar AÇIK → IRLML6401 kesimde (AMS1117–TPS7333 çarpışması yok); (3) USB çıkık + YALNIZ PİL + MB kartı takılı → IRLML6401 düşümü < 50 mV (3V3 ≈ 3,27–3,30 V), GPS Pil_SW\'den besli, WiFi ile fotoğraf gönderirken reset/brownout yok; (4) USB çıkık + anahtar KAPALI → pil akımı < 5 µA (TP4056 BAT < 2 µA; multimetrede 0,00 mA). Kural: şarjda anahtar KAPALI, iki USB aynı anda asla takılmaz',
  ['Dijital multimetre', 'Bilgisayar', 'Erkek-dişi jumper kablo']),
 ('Lehim', 'Tuş plakası: iki tact butonu bacakları plakadaki deliklerden geçecek şekilde takın, alttan hafifçe bükün. Kabloları doğrudan bacaklara lehimleyin (her tuşta çapraz iki bacak; READ ve STOP\'un birer ucu ortak, AIN0\'a)',
  ['Havya, 40 W', 'İnce havya ucu', 'Lehim teli', 'Isıyla daralan makaron', 'Çakmak', 'Cımbız']),
 ('Montaj 1', 'Vida delikleri: dört M2 × 8 vidayı MUTLAKA 1,6 mm kapak (veya fit-test kapak parçası) üzerinden direklere vidalayıp çıkarın (6,4 mm nominal diş tutuşu, 8,5 mm kılavuz delikte 2,1 mm alt boşluk kalır; kapaksız sonuna kadar sıkmayın)', ['Hassas tornavida seti']),
 ('Montaj 2', 'Servo: kulaklarını yan keskiyle kesin; ESP32-CAM\'e küçük bir servo programı yükleyerek orta konuma (1.500 µs) getirin; kolu mile takıp vidalayın; kolu Ø12 mm\'ye kesip kenarını zımparalayın',
  ['Yan keski', 'Bilgisayar', 'USB-A – Micro-USB veri/şarj kablosu', 'Hassas tornavida seti', 'Dijital kumpas', 'Zımpara kağıdı']),
 ('Montaj 3', 'Tambur: kamerayı kablosu tamburun ARKA duvarındaki yarıktan çıkacak şekilde yerleştirin, mercek üst pencereden baksın, bir damla sıcak silikonla sabitleyin. Tamburun servo ucundaki eş merkezli Ø5,0 mm merkez deliğini PH0 tornavida ucuyla SG90 kolunun orta vidasına merkezleyip hızlı yapıştırıcıyla yapıştırın (U yuvası ±0,75 mm dikey hata payına sahiptir)',
  ['Sıcak silikon tabancası', 'Sıcak silikon çubuğu', 'Hızlı yapıştırıcı', 'Cımbız', 'Hassas tornavida seti']),
 ('Montaj 4', 'Enerji bağlantıları ayrılmışken pili tabana oturtun. Pil tutucusunun önünü yaklaşık 10° kaldırın, arka dili önce arka yuvaya geçirip tutucuyu düz yatırın. Ön dili ön raya geçirmek için 1,3 mm öne kaydırın. Her iki dilin oturduğunu ve tutucunun pile baskı yapmadığını kontrol edin. Tutucunun geriye kaymasını önlemek için omzunu ön rayın yan yüzüne ince Kapton bantla sabitleyin. Bant hücreye, kablolara veya MB oturma yüzeyine taşmamalı. Lehimleri yalıtılmış MB kartını kablolarıyla raylara indirin, Micro-USB ağzını hizalayın. Kablo demetini tutucunun yanından ve üstündeki kanallardan WL kanalına geçirin.',
  ['Kapton bant', 'Cımbız']),
 ('Montaj 4b', 'Önceden lehimlenmiş parçalarla taban zemini: titreşim motorunu tuş plakası rafının arkasına yapıştırın. Nabız sensörünü sensör yüzü aşağı, VIN-SDA-SCL-GND ayakları arkaya bakacak şekilde penceresinin üstüne yapıştırın. Ön kartın altını kapton bantla yalıtıp nabız sensörünün üstüne, ön kartın sol yarısına alttaki 3 düz pini sökülmüş ve Kapton ile yalıtılmış 5 V mini step-up modülünü çift taraflı bantla sabitleyin (tamburun altında kalır). Anahtarı dik olarak, kolu sağa ve bükük ayakları arkaya bakacak şekilde yuvanın ≈5 mm solundan yukarıdan indirin; taban yüksekliğine (5 mm) gelince sağa kaydırarak kolu sağ duvardaki yarıktan geçirin ve bir damla sıcak silikonla sabitleyin (ön duvar ayaklara 2,5 mm uzakta). Titreşim sürücüsünü motorun solundaki boşluğa koyun.',
  ['Hızlı yapıştırıcı', 'Çift taraflı bant', 'Kapton bant', 'Cımbız', 'Sıcak silikon tabancası']),
 ('Montaj 5', 'Alt kat (sol bölme, zemin): TP4056, MPU6050 ve bölme kartını çift taraflı bantla yapıştırın; TP4056 kablolarını (MB\'den gelen 5V dahil) modülün önünden WCHG kanalından (X=13,3–22,8, Y=19,0–22,7 mm; solundaki 5. direğin sağından) WSV3 → WL hattına götürün',
  ['Çift taraflı bant', 'Kapton bant', 'Cımbız']),
 ('Montaj 6', 'Ara rafı duvar rafına ve beş direğe oturtun: ortadaki iki direğin pimleri raftaki deliklere girer (direklerin tepesi genişletildi, raf 0,2 mm\'lik halkaya oturur); sağdaki iki direk ve öndeki 5. direk (GPS rafı ön ayağının altında) yalnız taşır. Üstüne ADS1115 (kablolarını önünden WADS kanalından WSV3 → WL hattına verin) ve PAM8403\'ü yapıştırın. Alt kattan ve MB\'den gelen kabloları sağ raf yarığından geçirip fazlasını PAM8403\'ün arkasındaki boş alana (WH, eski konnektör yeri) katlayın; GPS orta ayağı ile bu alan arasından hoparlör kablosu geçer',
  ['Çift taraflı bant', 'Cımbız']),
 ('Montaj 7', 'Hoparlörü arka duvardaki ızgaranın arkasına yapıştırın. Kablosunu ADS1115\'in arkasından, sonra ADS1115 ile WH cebinin arasından öne, amfiye götürün', ['Sıcak silikon tabancası', 'Sıcak silikon çubuğu']),
 ('Montaj 7b', 'GPS rafını üç ayağı ara rafa, kenarı sol duvardaki çıkıntılara gelecek şekilde oturtun. GPS modülünü rafa İNCE (köpüksüz, ≤ 0,15 mm) çift taraflı bantla yapıştırın: üstündeki kondansatörle kapak arasında yalnız 1,0 mm var. 25 × 25 mm seramik anteni Kapton bantla [5,0, 30,5] konumuna (+1,6 mm X boşluk) yapıştırın; GPS kablolarını sağ raf yarığından indirin. 2. 470 µF tampon kondansatörünü (BST_CAP) GPSM\'nin boş ön şeridine ([15,0, 20,5, 22,4], GPSA önü 2,0 mm) Kapton bantla yatırın; uçlarını WCAP kanalından WT3\'e bırakın (Montaj 8\'de servo kablosuna lehimlenir). Ardından basılı poc82-adasup.stl taşıyıcı ayağını GPS rafının ön-sağ boşluğuna ([31,6–40,0, 19,8–29,8]) ince bantla oturtun (tepesi Z=26,4 mm, ESP32-CAM üstüyle aynı; fark varsa Kapton katıyla eşitleyin). Altındaki GPS rafı köşesi bilerek desteksiz bırakıldı: altında PAM8403, onun altında MPU6050 olduğu için ayak ya da direk konacak yer yok. Kullanımda yük taşımıyor, ama üstüne bastırmayın (≈0,5 mm eğilip PAM8403\'e dayanır, 4524 eğilir)',
  ['Çift taraflı bant', 'Kapton bant', 'Cımbız']),
 ('Montaj 8', 'Servoyu oturtmadan önce kasanın üstünde BST_CAP uçlarını servo kablosunun kırmızı (5 V) ve kahverengi (GND) tellerine kutbuna dikkat ederek paralel lehimleyip makaronlayın. Servoyu yuvasına, tamburun milini dikmedeki U yuvasına aynı anda yukarıdan oturtun; servo yuvasının tabanına tam oturmalı. Servo kablosu SG90 çizimine göre mile yakın uçtan çıkar; kasada bu uç üstte kalır. Kabloyu servonun üst yüzünde arkaya yatırın, servonun arkasından aşağı indirin (kapak kapanınca kubbenin arkasındaki baca bu kablonun üstüne gelir), ara rafın ön kenarı boyunca, MPU6050\'nin üstünden sağa götürüp kartın önündeki dikey kanaldan aşağı indirin. Sizin servonuzda kablo öbür uçtan çıkıyorsa servoyu oturtmadan önce kabloyu yuvanın altındaki oluğa yatırıp arka duvardaki açık yarıktan çıkarın', ['İğne eğe seti', 'Cımbız']),
 ('Montaj 9', 'Tuş plakasını ön duvar rafına ve arkadaki iki direğe oturtun; anahtar, motor ve tuş kablolarını ön kanaldan bölmeye indirin',
  ['Cımbız', 'Hassas tornavida seti']),
 ('Montaj 10', 'ESP32-CAM ve kamera uzatması: ESP32-CAM\'i yerindeki MB\'ye takın (pinler hizalı, zorlamadan). Kısa OV2640 şeridini (≈21 mm, 12,5 mm en) tambur arka yarığından çıkarın. Adafruit 4524\'ü kasanın üstünde tutarak kuyruğu ve 70 mm DÜZ (A-Tipi) FFC\'yi masa testindeki pin 1 işaretleri aynı tarafta olacak şekilde takın ve kilitleri parmaklar arasında kapatın (rafta bastırmayın). Sonra 4524\'ü ESP32-CAM ön kenarından 0,8 mm taşacak şekilde ESP32-CAM ön üstüne (sağ) ve poc82-adasup.stl tepesine (sol) Kapton bantla yatırın. FFC\'yi 4524\'ün arkasından düz çıkarın. Takviyeleri düz tutup esnek bölümde iki geri dönüşle 4524 üzerinden geçin. İki 45° katla sağa kayıp sokete önden, masa testindeki yüzle girin. Fazla boyu ilk dönüşün konumuyla alın.',
  ['Cımbız', 'Kapton bant']),
 ('Montaj 11', 'Servoyu ±45° döndürüp hem kısa şerit hem Adafruit 4524 uzatma soketinin ve FFC katlamalarının kapak, tambur veya GPS antenine değmeden rahat hareket ettiğini görün: önce kapaksız, sonra KAPALI kapağı (poc82-lid-closed.stl) vidalamadan yerine koyup bir kez daha doğrulayın. Tamburun iki ucunda ≈1 mm boşluk olmalı', ['Bilgisayar', 'USB-A – Micro-USB veri/şarj kablosu']),
 ('Montaj 12', 'Kubbe karosunu kapağın servo açıklığına, arkasındaki baca kapaktaki çentiğin üstüne gelecek şekilde yapıştırın. Tuş başlıklarını kapağın ALTINDAN, flanşları içeride kalacak şekilde deliklerine takın; kapağı önce vidasız yerine koyun: her kenarda kasaya boşluksuz oturmalı (v79\'a kadar kapağın iç dudağı vida direklerine basıyordu). Sonra 4 vidayla kapatın. Yazılım geliştirirken geliştirme kapağı, gösterimde kapalı kapak',
  ['Hızlı yapıştırıcı', 'Hassas tornavida seti']),
 ('Kayış', 'Kayışı tabanın iki ucundaki kulak yuvalarından (22,5 × 2,5 mm) geçirin. Cihazı kayışından sallamayın, asmayın: kulak çubuğu ≈85 N\'a kadar hesaplandı (tahmin, denenmedi)', ['22 mm kumaş saat kayışı']),
 ('Son kontrol', 'İlk açılışı USB\'den yapın; sonra pil ile açın (şarj ederken pil anahtarını KAPALI tutun, iki USB kablosunu aynı anda takmayın). Isınan parça var mı elle kontrol edin', ['USB-A – Micro-USB veri/şarj kablosu', 'Dijital multimetre']),
]
_ALL = [r_[0] for r_ in ELEK + KUCUK + ALET + SARF]
for _, _, tools in STEPS:
    for t_ in tools:
        hits = [n_ for n_ in _ALL if n_.startswith(t_)]
        assert hits, f'montaj aleti alışveriş listesinde yok: {t_}'

# product pages verified on 2026-11-23
LINKS = {
 '1 kΩ direnç, 1/2 W': rb('12w-1k-10-adet'), '10 kΩ direnç, 1/4 W': rb('14w-10k-direnc-paketi-10-adet'),
 '100 kΩ direnç, 1/4 W': rb('14w-100k-direnc-paketi-10-adet'), '10 nF seramik kondansatör': rb('10nf-seramik-kondansator-paketi-10-adet'),
 '100 nF seramik kondansatör': rb('100nf-seramik-kondansator-paketi-10-adet'), '10 µF 25 V elektrolitik kondansatör': rb('25v-10-uf-kondansator-paketi-10-adet'),
 '470 µF 16 V elektrolitik kondansatör': rb('16v-470uf-kondansator-paketi-10-adet'), '1 × 40 dişi pin header': rb('1x40-180-disi'),
 '1 × 40 erkek pin header (180°, 15 mm)': rb('1x40-180-15mm'), 'Dişi-dişi jumper kablo, 40 adet, 20 cm': rb('40-pin-ayrilabilen-disi-disi-f-f-jumper-kablo-200-mm'),
 'Erkek-dişi jumper kablo, 40 adet, 20 cm': rb('40-pin-ayrilabilen-disi-erkek-m-f-jumper-kablo-200-mm'), 'Büyük boy breadboard (830 pin)': rb('breadboard-2'),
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
f_red = Font(name=F, size=10, bold=True, color='9C0006')
fill_head = PatternFill('solid', fgColor='1F3864'); fill_total = PatternFill('solid', fgColor='D9E1F2'); fill_yel = PatternFill('solid', fgColor='FFFF00')
fill_red = PatternFill('solid', fgColor='FFC7CE'); fill_row_alert = PatternFill('solid', fgColor='FCE4D6')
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
            for part in text.split('\n'): n += max(1, math.ceil(len(part) / (w * 1.04)))
            lines = max(lines, n)
        ws.row_dimensions[r].height = max(min_h, 13.8 * lines + 4)

def page(ws, title_rows=None):
    ws.page_setup.orientation = 'landscape'; ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    ws.page_margins.left = ws.page_margins.right = 0.35
    ws.page_margins.top = 0.45; ws.page_margins.bottom = 0.55; ws.page_margins.footer = 0.25
    if title_rows: ws.print_title_rows = title_rows
    ws.oddFooter.left.text = 'REHBER PoC (v82)'
    ws.oddFooter.center.text = '26 Kasım 2026'
    ws.oddFooter.right.text = 'Sayfa &P / &N'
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
WID = [5, 44, 38, 6, 12, 11, 11, 7, 9, 21, 15, 8, 8]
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
        elif src == STOK_YOK:
            for c in range(1, 14): ws.cell(row=r, column=c).fill = fill_row_alert
            ws.cell(row=r, column=11).fill = fill_red; ws.cell(row=r, column=11).font = f_red
        if url: ws.cell(row=r, column=12).hyperlink = url; ws.cell(row=r, column=12).font = f_link
    rl = r0 + len(rows) - 1; rt = rl + 1
    fit_rows(ws, r0, rl, {2: WID[1], 3: WID[2], 10: WID[9], 11: WID[10]})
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
OW = {1: 30, 2: 16, 3: 16, 4: 15, 5: 15}
for c, w in OW.items(): ws.column_dimensions[COL(c)].width = w
title(ws, 'REHBER PoC (v82) malzeme listesi', None, 5)
ws['A2'] = 'Kasa v82 rev8 · 26 Kasım 2026 · KDV dahil TL · Kayıtlı ürün fiyatları 23–25 Kasım 2026'; ws['A2'].font = f_note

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
SHOPS = [(RB, 1500, 100), (DN, 1500, 100), (AK, 1500, 50), (TY, 0, 100), (EK, 2500, 100), (OZ, 0, 100), (YR, 0, 0)]   # OZ: Özdisan alıcı ödemeli kargo, tutar tahmin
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

r += 1; section(r, 'Doğrulama ve tedarik kayıtları'); r += 1
head_row(ws, r, ['Başlık', 'Durum / Ayrıntı', None, None, None], merge=(2, 5)); r += 1
SUMMARY_NOTES = [
 ('Fiyat ve stok kayıtları', 'Mağaza kayıtları 23 Kasım 2026 tarihli, rev8 için seçilen Özdisan 70 mm FFC kaydı 25 Kasım tarihlidir. Yerel ürün ve kargo tutarları tahmindir.', False),
 ('Kamera + uzatma çözümü', 'Rev8 için orijinal OV2640, MB Micro-USB, Adafruit 4524 ve 70 mm A tipi Connfly DS1057-03-5J24W4L8701A kullanılır. Şerit yolunu ve pin sırasını Montaj sayfasındaki masa testiyle doğrulayın.', False),
 ('Elektriksel güvenlik (rev3+rev5)', 'IRLML6401 P-MOSFET + Q_BAT/Q_USB + 3,3 V Zener USB ters besleme ve AMS1117–TPS7333 çakışmasını keser; R13 flaş direnci sökülür; GPS ve AIN1 Pil_SW\'ye alınır; GPIO12 10 kΩ pull-down; PAM8403 INR → GND; TP4056 R_PROG (10 kΩ güvenli varsayılan ≈125 mA / hücre izniyle 4,7 kΩ) ve akım doğrulaması İLK pilli USB testinden ÖNCEYE alındı.', False),
 ('Kasa ve uyumluluk (v82 rev8)', 'Pil, basılı tutucu ve kablolu MB sırayla yerleştirilir. 70 mm şeridin takviyeleri düz kalır. Deneme tablası 4,12 g; iki kapaklı tam tabla 52,55 g / 6 sa 29 dk. Fiziksel baskı ve yük denemesi bekleniyor.', False),
]
sn_first = r
for lbl, txt, alert in SUMMARY_NOTES:
    fill = fill_row_alert if alert else None
    for c in range(1, 6): cellv(r, c, None, fill=fill)
    cellv(r, 1, lbl, font=f_red if alert else f_bold, fill=fill)
    cellv(r, 2, txt, font=f_base, fill=fill)
    ws.cell(row=r, column=2).alignment = wrap
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
    r += 1
fit_rows(ws, sn_first, r - 1, OW, {r_: (2, 5) for r_ in range(sn_first, r)}, min_h=18.0)

ws.freeze_panes = 'A4'; page(ws); ws.page_setup.orientation = 'portrait'; ws.page_setup.fitToHeight = 1

# ---------------- simple text sheets ----------------
def table(name, head, rows, widths, intro=None, centered=(), title_rows='3:3'):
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
    w.freeze_panes = 'A4'; page(w, title_rows)
    return w, r

table('Yazılım', ['Yazılım', 'Ne için', 'Nereden', 'Ücret'], [r_[:4] for r_ in SOFT], [40, 70, 30, 12], centered=(4,))

PRINT_WID = [24, 38, 7, 18, 16, 16, 16]
wp, r = table('Baskı', ['Dosya', 'Parça', 'Adet', 'Ölçü (mm)', 'PETG (g, tek parça)', 'PETG toplam (g)', 'Süre (dk, tek parça)'],
              [(f, p, n, d, g, None, t) for f, p, n, d, g, t in PRINT], PRINT_WID,
              None, centered=(3, 4), title_rows=None)
for rr in range(4, r + 1):
    x = wp.cell(row=rr, column=6, value=f'=C{rr}*E{rr}'); x.font = f_base; x.border = box; x.number_format = '0.0'; x.alignment = right
    wp.cell(row=rr, column=5).number_format = '0.0'; wp.cell(row=rr, column=5).alignment = right
    wp.cell(row=rr, column=7).number_format = '0'; wp.cell(row=rr, column=7).alignment = right
for c in range(1, 8): wp.cell(row=r + 1, column=c).fill = fill_total; wp.cell(row=r + 1, column=c).border = box
x = wp.cell(row=r + 1, column=7, value=f'=SUMPRODUCT(C4:C{r},G4:G{r})'); x.font = f_bold; x.number_format = '0'; x.alignment = right
wp.cell(row=r + 1, column=2, value='Toplam').font = f_bold
x = wp.cell(row=r + 1, column=6, value=f'=SUM(F4:F{r})'); x.font = f_bold; x.number_format = '0.0'; x.alignment = right
wp.row_breaks.append(Break(id=r + 1))
rr = r + 3; wp.cell(row=rr, column=1, value='Baskı ayarları').font = f_sec; wp.row_dimensions[rr].height = 20; rr += 1
head_row(wp, rr, ['Ayar', 'Değer', None, None, None, None, None], merge=(2, 7))
ps_first = rr + 1
for k_, v in PRINT_SET:
    rr += 1
    for c in range(1, 8): wp.cell(row=rr, column=c).border = box
    wp.cell(row=rr, column=1, value=k_).font = f_bold; wp.cell(row=rr, column=1).alignment = wrap
    x = wp.cell(row=rr, column=2, value=v); x.font = f_base; x.alignment = wrap
    wp.merge_cells(start_row=rr, start_column=2, end_row=rr, end_column=7)
fit_rows(wp, ps_first, rr, dict(enumerate(PRINT_WID, 1)), {r_: (2, 7) for r_ in range(ps_first, rr + 1)}, min_h=16.0)

wbg, r = table('Bağlantılar', ['Pin', 'Görev', 'Bağlantı', ''], [r_[:3] + ('',) for r_ in PINS], [16, 20, 70, 55], title_rows=None)
for rr in range(4, r + 1): wbg.merge_cells(start_row=rr, start_column=3, end_row=rr, end_column=4)
wbg.merge_cells('C3:D3')
break_row = r + 1
wbg.row_breaks.append(Break(id=break_row))
r += 2; wbg.cell(row=r, column=1, value='Besleme ve sürücüler').font = f_sec; wbg.row_dimensions[r].height = 20; r += 1
head_row(wbg, r, ['Konu', None, 'Bağlantı', None]); wbg.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
wbg.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4); pf = r + 1
for a_, b_ in POWER:
    r += 1
    for c in range(1, 5): wbg.cell(row=r, column=c).border = box
    x = wbg.cell(row=r, column=1, value=a_); x.font = f_bold; x.alignment = wrap
    x = wbg.cell(row=r, column=3, value=b_); x.font = f_base; x.alignment = wrap
    wbg.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2); wbg.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4)
for rr in range(pf, r + 1):   # label spans A:B (36), text spans C:D (125)
    n_lab = math.ceil(len(str(wbg.cell(row=rr, column=1).value)) / (36 * 1.04))
    n_txt = math.ceil(len(str(wbg.cell(row=rr, column=3).value)) / (125 * 1.04))
    wbg.row_dimensions[rr].height = 13.8 * max(n_lab, n_txt, 1) + 4

wm, r = table('Montaj', ['Adım', 'Aşama', 'Ne yapılacak', 'Gereken alet ve malzeme', 'Bitti ✓'],
              [(i + 1, a_, b_, ', '.join(t_), None) for i, (a_, b_, t_) in enumerate(STEPS)], [6, 13, 78, 44, 8],
              None, centered=(1, 5))
for rr in range(4, r + 1): wm.cell(row=rr, column=5).font = f_input
dv = DataValidation(type='list', formula1='"✓"', allow_blank=True); wm.add_data_validation(dv); dv.add(f'E4:E{r}')
wm.conditional_formatting.add(f'A4:E{r}', FormulaRule(formula=['$E4="✓"'], fill=PatternFill('solid', fgColor='C6EFCE')))

wb.save(OUT)
print(OUT)
