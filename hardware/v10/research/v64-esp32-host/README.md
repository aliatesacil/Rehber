# v64 — ESP32-S3 ana kart (KiCad)

Tarih: 3 Kasım 2026.
- Kart: [rehber-v64-esp32-host.kicad_pcb](rehber-v64-esp32-host.kicad_pcb)
- Üretici betik: [build_v64_host.py](../../../../scripts/hardware/build_v64_host.py)
- Mekanik CAD ve kontrol: [mechanical/v64-esp32-host](../../../../mechanical/v64-esp32-host/README.md) ([check_v64_host_mech.py](../../../../scripts/mechanical/check_v64_host_mech.py) → [mechanical-check.json](../../../../mechanical/v64-esp32-host/mechanical-check.json))
- DRC: [drc.json](drc.json)

![v64](preview/rehber-v64-esp32-host.png)

**Bu bir yerleşim aşamasıdır:** parçalar yerinde ve bağlantılar tanımlı, ama izler çekilmedi. Fiziksel üretim veya test yok.

## Kart

- **Biçim:** v57'nin L şekli. 43 × 37 mm çerçevenin 21 × 29 mm'lik köşesi pil için boş.
- **Katmanlar:** 4 katman, 0,6 mm; JLC standart kuralları (0,1 mm iz/boşluk, 0,3/0,15 mm via, kenara 0,2 mm). İç iki katman toprak (GND) alanı.
- **Koordinatlar:** KiCad mm − 100 = CAD mm. Pil boşluğuyla doğrulandı. KiCad ekseni aşağı baktığı için çizimlerde boşluk sol üstte görünüyor.
- **Parçalar:** 78 (17 üst, 61 alt), 73 hat. Pin eşlemeleri v63 pin haritasından.

| Ref | Parça | Yüz |
|---|---|---|
| AE1 | 2450AT18A100 BLE/WiFi | üst (F) |
| J1 | 5 V charging contacts | alt (B) |
| J2 | LTE antenna u.FL | üst (F) |
| J3 | GNSS antenna u.FL | üst (F) |
| J4 | Molex 503480-2400 camera FPC | üst (F) |
| J5 | power card link | üst (F) |
| J6 | health card link | alt (B) |
| J7 | ESP32 USB/boot fixture | alt (B) |
| J8 | nRF9151 SWD fixture | alt (B) |
| LS1 | LS401 AS01208MS-SC12-WP | üst (F) |
| Q1 | N-MOSFET 20 V (PMZ-class) | alt (B) |
| U1 | ESP32-S3FH4R2 / pin map REVIEW | alt (B) |
| U2 | nRF9151-LACA | üst (F) |
| U3 | ST4SIM-200M eSIM | alt (B) |
| U4 | TPS7A0228 2.8 V / pinout REVIEW | alt (B) |
| U5 | TPS7A0215 1.5 V / pinout REVIEW | alt (B) |
| U6 | TMC2300-LA / pads NOT ASSIGNED (pin table REVIEW) | alt (B) |
| U7 | TMAG5273A1 | üst (F) |
| U8 | LIS2DW12 | alt (B) |
| U9 | MAX98357AEWL | alt (B) |
| Y1 | 40 MHz 10 ppm | alt (B) |

Ayrıca 50 kondansatör ve direnç var. Otomatik yerleştirici bunları bağlı oldukları pad'in yanına, kurallara uyan ilk boş yere koydu.

## Kontroller

- **KiCad DRC:** **0 hata.** 8 uyarı:
  - 6 serigrafi kırpılması/örtüşmesi.
  - 2 iç katman GND alanının henüz bağlı olmaması (via yok).
  - 247 bağlantı çizilmemiş (iz çekme yapılmadı).
- **Yerleşim kuralları** (betik içinde, her parça için):
  - Parça kart içinde, courtyard'lar çakışmıyor.
  - Üst yüzde yasak alanlar: tambur kutusu, adım motoru gövdesi (0,25 mm boşluk), dört jel takoz, titreşim motoru gövdesi, eSIM/güç dikey kartı.
  - Üst yüzde yükseklik sınırları: çerçeve kolları ≤0,5 mm, somun/kol yolu ≤1,5 mm, kam ≤2,2 mm, güç kartı altı ≤2,8 mm.
  - Alt yüz kasa tabanına kadar ≤1,0 mm.
  - Sorun: **0**.
- **Mekanik sorgular** (her ayak izi courtyard × yükseklik kutusu olarak CAD'e eklendi):
  - 6/6 yeni sorgu temiz: kasa, gövdeler, güç kartı, tuş tabakası, hoparlör kanalı, vent; ±45°'de yüzen sürücü modülü; tambur dönüşü; alt yüz ile kasa tabanı, pil ve sağlık kartı.
  - v61'in 25 sorgusu yeni yerleşimle de **25/25** temiz.

## CAD'e yansıyan değişiklikler ([mechanical/v64-esp32-host](../../../../mechanical/v64-esp32-host/README.md); v61 CAD'i değişmedi)

- **Kullanıcı titreşim motoru:** nRF9151'in soluna taşındı. CAD X 23,4–30,5, Y 20,2–30,0; uzun ekseni Y yönünde.
- **v48 sabit esnek kablosu (flex52) kaldırıldı.** Ulaştığı her şey (hoparlör, şarj ve servis pad'leri, anten) artık ana kartın üst şeridinde. Sağlık kartına giden bağlantı, pilin yanındaki boşluktan geçen kısa bir 8 pinli FFC.

## Eksikler (dürüstçe)

1. **İz çekme yapılmadı:** 247 bağlantı açık. Özellikle nRF9151 LTE/GNSS RF hatları, kamera DVP ve 2,4 GHz anten hattı dikkat istiyor.
2. **TMC2300 pin tablosu doğrulanamadı.** Resmi tabloya ulaşamadım; bulduğum liste tutarsızdı. Bu yüzden pad'lerine bağlantı atanmadı. Gereken bağlantılar:
   - Lojik ve motor beslemesi: VS = VSYS, VIO = 3V0
   - Kontrol: STEP/DIR/EN/PDN_UART = TMC_STEP/TMC_DIR/TMC_EN/TMC_UART
   - Motor çıkışları: OA1/OA2/OB1/OB2 → TP61–64
   - Akım algılama: BRA/BRB → R601/R602
   - Şarj pompası: CPI/CPO → C604, VCP → C605
3. **Veri sayfasıyla kontrol edilmesi gerekenler:**
   - ESP32-S3 QFN56 pin tablosu: 5/36/37/49 numaralı pinler doğrulandı, kalanı bilinen tablodan.
   - TPS7A02 X2SON pin sırası.
   - 40 MHz kristal yük kondansatörleri, nRF9151 DEC0 kondansatörü ve VIO pini (bağlanmadı).
   - Kamera FPC pin sırası; özel modülle birlikte tanımlanacak.
4. **Antenler:** BLE/WiFi çip anteni sol üst köşede, ESP32'den ≈30 mm uzakta. Sürücü çerçevesinin alüminyumundan uzak tutmak için orası seçildi. Anten hattı 50 Ω eş düzlemli hat olarak çekilmeli.
5. **Şema dosyası yok:** bağlantılar betikteki ağ listesinde ve [build-report.json](build-report.json) içinde.
