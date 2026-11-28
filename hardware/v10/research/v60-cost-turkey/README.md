# v60 — Daha ucuz, daha hafif tasarım ve Türkiye'de üretim fiyatı

Tarih: 1 Kasım 2026. Hesap: [v60_cost_mass_turkey.py](../../../../scripts/hardware/v60_cost_mass_turkey.py) → [v60-cost-mass-turkey.json](v60-cost-mass-turkey.json). Kur: 1 $ = 49,94 TL (1 Kasım 2026).

**Bu bir tahmin modelidir.** Fiyatların bir kısmı tedarikçi listelerine dayanıyor, geri kalanı mühendislik tahmini. Satın alma için resmi teklifler alınmalı. Kararlar henüz KiCad, yazılım ve CAD'e işlenmedi.

## 1. Ucuzlatma ve hafifletme kararları

| Karar | Tasarruf ($/adet) | Gerekçe ve bedel |
|---|---|---|
| ESP32-S3 kamera köprüsü kaldırıldı; OV3660 doğrudan STM32U575'in DCMI'sine | 3,80 + 1,20 (seviye çeviriciler, LDO) + 0,45 (kart) + 1,00 (dinamik flex) | Köprü yalnız eski hareketli kapak için eklenmişti. Tamburda kamera zaten 24 telli FPC ile bağlı; DCMI sürücüsü projede var (`RehberU575CameraDma`). Bir işlemci, bir kart ve bir dinamik kablo azalıyor. |
| Doğrusal servo + helisel kam + kayan kavrama → sonsuz vidalı 6 mm mikro dişli motor + DRV8837 | 6,10 − 0,45 | Sonsuz vida tamburu enerjisiz de tutar (eski "pasif tutma" sorunu çözülür). Açı, mevcut TMAG5273 ve tamburdaki mıknatısla ölçülür. Motorun 1000 adet fiyatı teklif bekliyor. |
| MAX86141 + MAX32664 + SFH7016 + 2 × VEMD8080 → tek MAX30101; algoritma STM32'de | 5,46 | Daha az parça ve tek optik pencere. Bedeli: SpO₂ algoritması proje tarafından doğrulanmalı (tıbbi cihaz iddiası yok). |
| STM32U575 2 MB → 1 MB (OG) | 1,50 | Yazılım 137 KB; SRAM (786 KB) aynı. |
| İki vent → bir vent | 0,45 | Tambur hava pompalamıyor (v58). |
| Çelik kam/boyunduruk/kavrama yayı yok; plakalar 0,2 mm eloksallı 5052 alüminyum | 0,25 | Kütle −1,37 g. |
| Körük kalıbı → küçük tuş takımı/silecek kalıbı; SMT ~85 parça ve bir kart az | 0,30 + 0,80 | |
| **Toplam** | **103,0 → 82,1 $ (−20,3 %)** | |

**Kütle:** 34,9 g → **30,6 g** (%20 belirsizlik payı dahil).
- Gövde: köprü kartı −0,6 g, servo → motor −0,3 g, eski kapak parçaları → tambur −0,4 g, çelik → alüminyum −1,37 g.
- Kayış: 1,6 mm → 1,4 mm, 8,4 → 7,3 g. Genişlik (24 mm) ve kol boyları (55/130 mm) aynı.

## 2. Türkiye'de üretim: tam fiyat

**Varsayımlar:**
- Elektronik parçalar ithal ediliyor; navlun, sigorta ve gümrük müşavirliği için +%6.
- SMT dizgi Türkiye'de bir EMS firmasında; Çin fiyatının 1,6 katı.
- Kalıplar ve plastik/silikon parçalar Türkiye'de üretiliyor.
- Montaj, yapıştırma, sızıntı/RF/kamera testi ve ambalaj kişi başı 12 dk. Asgari ücretin işverene maliyeti 39.223 TL/ay (imalat teşvikiyle), tesis ve kalite giderleri için ×2 çarpan → saatlik ≈9,5 $.
- %3 garanti/iade payı.

### Tek seferlik giderler (≈102 bin $ ≈ 5,1 milyon TL)

| Kalem | $ |
|---|---|
| Kalıplar (PC kasa + tambur, LSR tuş/silecek, LSR kayış) | 26.000 |
| CE/RED (RF, EMC, güvenlik) + SAR | ≈19.900 |
| Operatör kabulü / GCF benzeri saha testleri (Turkcell, Vodafone, TT) | ≈16.800 |
| Test fikstürleri (şarj, RF/hücresel, kamera, IP sızıntı) | 15.000 |
| Pilot üretim (200 adet, maliyet olarak) | ≈16.800 |
| Batarya UN38.3 / IEC 62133 | 3.000 |
| SMT programlama, şablon, AOI/X-ray kurulumu | 2.500 |
| GSMA TAC + BTK/MCKS üretici kaydı | 2.500 |

### Birim maliyet ve satış fiyatı

| | 1.000 adet | 5.000 adet |
|---|---|---|
| Parçalar (ithal, +%6) | 72,8 $ | 72,8 $ |
| SMT (Türkiye) | 6,7 $ | 6,7 $ |
| Montaj + test (Türkiye) | 1,9 $ | 1,9 $ |
| Ambalaj + şarj yuvası | 2,5 $ | 2,5 $ |
| Değişken birim maliyet (+%3 garanti) | **86,5 $** | **86,5 $** |
| Tek seferlik gider payı | 102,4 $ | 20,5 $ |
| **Fabrika çıkış birim maliyeti** | **188,9 $ ≈ 9.430 TL** | **107,0 $ ≈ 5.340 TL** |
| Genel gider %10 + üretici kârı %25 → fabrika satış | 259,7 $ | 147,1 $ |
| + dağıtım/perakende %35 | 350,6 $ | 198,5 $ |
| **KDV (%20) dahil tüketici fiyatı** | **≈21.010 TL** | **≈11.900 TL** |

### Fiyata dahil olmayanlar

- **Aylık hizmet giderleri:** hücresel veri hattı, bulut tabanlı OCR ve konuşma servisi.
- **Ekip giderleri:** yazılım ve uygulama geliştirme.
- **Şirket giderleri:** kuruluş, danışmanlık, pazarlama.
- **Destekler:** TÜBİTAK veya KOSGEB destekleri tek seferlik giderleri düşürebilir.

### Vergi ve mevzuat riskleri

- **Gümrük sınıflandırması:** Cihaz "cep telefonu" (GTİP 8517.13) sayılırsa ÖTV ve TRT payı eklenebilir ve fiyat ciddi biçimde artar. Akıllı giyilebilir cihazlar normalde 8517.62'dir. Satıştan önce gümrükten bağlayıcı tarife bilgisi (BTB) alınmalı.
- **IMEI ücreti:** Üretici için IMEI kayıt ücreti doğrulanamadı. Bireysel ithalat ücreti olan 54.258 TL üreticiye uygulanmaz; BTK'dan teyit gerekir.

## Açık işler

- Mikro dişli motor ve MAX30101 için 1000/5000 adet fiyat teklifleri
- Sonsuz vidalı motorun tamburdaki yeri (v59'daki servo yerine; CAD henüz yapılmadı)
- DCMI pinleri ve OV3660 1,8 V IO için STM32 VDDIO2 bölgesinin seçimi
- MAX30101 ile HR/SpO₂ doğruluk testi
- Türk EMS firmalarından SMT teklifi, kalıpçılardan kalıp teklifi
