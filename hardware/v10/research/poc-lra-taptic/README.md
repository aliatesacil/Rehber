# Taptic hissi için LRA (mikrofonlu PoC)

7 Aralık 2026. Durum: **parça seçildi, sığma hesabı yapıldı.** Satın alınmadı, ölçülmedi, bilekte denenmedi.

- Tasarım: [CAM_PARCASI_VE_SESSIZ_YON.md](../../../../docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md), "Taptic hissi" satırı.
- Yazılım: [PocHaptic](../../../../firmware/esp32/RehberPoc/PocHaptic.h) (`REHBER_POC_HAPTIC_LRA`).
- Yazmaç hesapları ve tıklar: [TapticEffects.h](../../../../firmware/haptics/TapticEffects.h); açıklama [haptik README](../../../../firmware/haptics/README.md).
- Mikrofonlu PoC farkı: [poc-ses-ajani](../poc-ses-ajani/README.md).

## Amaç

Kullanıcı titreşimin Apple Taptic Engine gibi olmasını istiyor: keskin, hassas ve konuşmadan bilgi taşıyan. Bileklik ayrıca yönü ve "parça yok" bilgisini yalnız titreşimle verecek ([haptik README](../../../../firmware/haptics/README.md), sessiz yön kodu).

## Keskin tık neden LRA + kapalı çevrim + fren ister

Keskin bir tık üç parçadan oluşur: aşırı sürüş, sürdürme ve fren. TI bunu şöyle yazar: *"(OUT+) − (OUT–) should have three distinct segments; overdrive, sustain, and braking. These three components create the click feel."* ([SLOA189](https://www.ti.com/lit/pdf/sloa189) §2.1).

Yayımlanmış zamanlar (üretici veri sayfaları; frensiz değerler):

| Aktüatör | Kalkış gecikmesi | Yükselme | Durma (frensiz) | Frenli durma |
|---|---|---|---|---|
| 10 mm para ERM, 3 V (Precision Microdrives 310-103: Ø10 × 2,7 mm; PoC'deki motorun sınıfı) | 40 ms | 87 ms | 115 ms | 45 ms (ters kutup, en yüksek gerilim) |
| 10 mm para LRA, 175 Hz (Precision Microdrives C10-100) | 11 ms | 37 ms | 177 ms | — |
| Seçilen LRA, 235 Hz (Vybronics VG0832012) | — | ≤ 50 ms (0 → %50) | ≤ 80 ms (%100 → %50) | — |

Bu tablodan çıkanlar:
- **ERM'in sorunu kalkış ve durmadır.** Para ERM önce dönmeye başlamalıdır (40 ms gecikme). Kendi hâline bırakılınca 115 ms döner. Bu yüzden 10 ms'lik döngüden çizilen 20–50 ms'lik darbe keskin bir tık değil, kısa bir "vız" olur. v82'nin BC337'si motoru ters süremez; fren yoktur.
- **LRA hızlı kalkar ama fren olmadan uzun çınlar.** LRA yay üstünde bir kütledir: dönme yoktur, kalkış 11 ms'dir. Ama yay kendi frekansında 80–177 ms çınlar. Keskinliği frenden alır.
- **DRV2605L'nin "akıllı döngüsü" tam bunu yapar** ([SLOS854D](https://www.ti.com/lit/ds/symlink/drv2605l.pdf) §8.3.2):
  - **Rezonans izleme:** geri-EMF'yi izler, LRA'nın rezonansına yarım çevrimde kilitlenir ve çevrimden çevrime izler (§8.3.2.1). LRA'nın bandı dardır (VG0832012: 235 ± 5 Hz). Rezonans parçadan parçaya, sıcaklıkla ve takılışla kayar. Sabit frekansla sürülen LRA'nın gücü hızla düşer.
  - **Otomatik aşırı sürüş ve fren:** kalkışta gerilim sınırlı süre için anma geriliminin üstüne çıkar; durdururken ters fazla sürer (§8.3.2.4). Fren kazancı `FB_BRAKE_FACTOR` ile, kararlılık `BRAKE_STABILIZER` ile, kalkış `STARTUP_BOOST` ile ayarlanır.
  - Veri sayfasının Şekil 8'i aynı LRA tıkını frenli ve frensiz gösterir.
- **Kısa tıklar ROM etkisidir.** Tıkın biçimini ve süresini yonga verir; 10 ms döngü yalnız başlatır (`playTap`, waveform sequencer + GO). LRA kütüphanesi (6) kapalı çevrimde çalışır.
- Apple Taptic Engine yanal (X ekseni) doğrusal bir rezonans aktüatörüdür ve kapalı çevrimle sürülür. İç yapısı ve sürüşü Apple tarafından yayımlanmadı (kaynak doğrulanmadı). Buradaki yaklaşım aynı ilkeyi hazır parçalarla kurar.
- 235 Hz, derideki Pacini cisimciklerinin en duyarlı olduğu ≈200–300 Hz bandındadır (kaynak doğrulanmadı; titreşim algısı yazınında yaygın bilgi).

## Seçilen parça: Vybronics VG0832012

[Ürün sayfası](https://www.vybronics.com/coin-vibration-motors/lra/v-g0832012), [veri sayfası](https://www.vybronics.com/wp-content/uploads/datasheet-files/Vybronics-VG0832012-datasheet.pdf) (sürüm A/1, 2020), [DigiKey 1670-VG0832012-ND](https://www.digikey.de/en/products/detail/vybronics-inc/VG0832012/7364317).

| Özellik | Değer |
|---|---|
| Tür | Para LRA, Z ekseni (yüzeye dik titreşir) |
| Boyut | Ø8,0 × 3,2 mm (ürün sayfası: 3,25 mm) |
| Anma gerilimi | 1,8 Vrms AC, sinüs |
| Çalışma aralığı | 0,1–1,85 Vrms |
| Rezonans | 235 ± 5 Hz |
| Akım | en çok 80 mArms (ürün sayfası: tipik 58 mA) |
| Direnç | 22,5 Ω ± %10 |
| İvme | 1,0–1,8 G (100 g deneme kalıbında) |
| Yükselme / düşme | ≤ 50 ms / ≤ 80 ms (frensiz) |
| Kütle | 1,0 ± 0,1 g |
| Uçlar | AWG32, kalaylı; kırmızı +, mavi − |
| Fiyat, stok (DigiKey, 7 Aralık 2026) | 1 adet 2,85 € (KDV hariç); 755 adet stokta |

Neden bu parça:
- Mevcut ERM yerine sığan en güçlü hazır LRA (aşağıya bakın).
- Z ekseni bileğe dik titreşir. Kasanın tabanı bileğe dayanır (PPG algılayıcısı tabandaki pencereden deriye bakar, `poc85.scad` `PPG_WIN`); motor da tabana yapışır, yani titreşim doğrudan deriye iner.
- Akımı ERM'inkine yakındır (tipik 58 mA). Güç bütçesi değişmez.
- Bilinen bir dağıtıcıdan, veri sayfasıyla alınır.

Değerlendirilip seçilmeyenler:

| Parça | Neden değil |
|---|---|
| Vybronics VG1040003D: Ø10 × 4,0 mm, 2,5 Vrms, 170 Hz, tipik 145 / en çok 170 mA, yükselme ≤ 10 ms, düşme ≤ 50 ms ([sayfa](https://www.vybronics.com/coin-vibration-motors/lra/v-g1040003d)) | Daha güçlü ve daha hızlı, ama 4,0 mm kalın: sığmıyor (aşağıda). Akımı 2–3 kat fazla. |
| Precision Microdrives C10-100: Ø10 × 3,7 mm, 175 Hz, en çok 2,05 V, 90 mA ([sayfa](https://www.precisionmicrodrives.com/products/fb7e332c-199f-4922-ac22-857688f22351/c10-100-10mm-coin-lra)) | 3,7 mm: sığmıyor. Frensiz 177 ms durma süresi en uzun olanı. |
| X ekseni (yanal) doğrusal aktüatörler (Taptic Engine'in türü) | Dikdörtgen gövdeleri Ø10 hacme girmez; kasada yeni yer ister. Ölçüsü doğrulanmış bir parça seçilmedi. |

## Kasaya sığma: v85-poc-ses (yalnız okundu, değiştirilmedi)

Kaynak: [poc85.scad](../../../../mechanical/v85-poc-ses/poc85.scad).
- ERM: `ERM_C = [57.5, 9.4]`, `ERM_D = 10`, `ERM_H = 3`, tabanda (`FLOOR` = Z 1,6).
- Motor hacmi Ø10 × 3 mm'dir (X 52,5–62,5, Y 4,4–14,4, Z 1,6–4,6).
- Basılı bir cep duvarı yok: motor tabana yapışır. "Cep", yoklamaların boş tuttuğu hacimdir.

Hacmin çevresindeki her şey:

| Komşu (scad modülü) | Yer | Not |
|---|---|---|
| Anahtar ayakları (`sw_pins`) | X 60,6–61,8, Y 4,35–10,05, **Z ≥ 5,0** | ERM izinin içinde, üstte |
| WS kablo kanalı | X 58,0–60,3, Y 4,6–14,6, **Z 5,0–12,0** | ERM izinin içinde, üstte (yalnız teller) |
| Anahtar ayağı kaidesi (`sw_holder`) | X ≥ 63,0, Z ≤ 5,0 | yanda 0,5 mm |
| Tambur yatağı (`boss`) | X 49,2–51,7, Y 6–12, tabandan | yanda 0,8 mm |
| Tuş direkleri (`key_post`, `key_post2`) | (52,9; 14,6) ve (62,6; 14,6), Ø2,2, tabandan | ≥ 0,8 mm |
| WE kanalı | Y ≥ 14,5 | arkada 0,1 mm |
| Ön duvar | Y 1,8 | 2,6 mm |

ERM izinin üstündeki ilk engel Z 5,0'dadır. Yani tabandan **3,4 mm** yükseklik vardır. Bu sınırı anahtar ayakları ve WS kanalı koyar.

**VG0832012 için sonuç: sığar, ama Z payı dardır.**
- Yükseklik: 3,2–3,25 mm, artı ≈0,1 mm çift taraflı bant = ≤ 3,35 mm. Z 5,0'a 0,05–0,15 mm kalır.
- Yer: Ø8 disk 1,0 mm −X yönüne kaydırılarak yapıştırılmalı (merkez X 56,5, Y 9,4). Kenarı X 60,5'te kalır ve anahtar ayaklarının izinden (X ≥ 60,6) çıkar. Üstünde yalnız WS kanalı (teller) kalır.
- Kaydırılmış disk (X 52,5–60,5, Y 5,4–13,4) eski Ø10 hacmin tamamen içindedir. Diğer komşulara uzaklıklar aynı kalır ya da büyür: tuş direğine 1,2 mm, tambur yatağına 0,8 mm, WE'ye 1,1 mm.
- Bu yüzden basılı parçaların değişmesi gerekmez.

Yapılması gerekenler (mekanik dosyalarının sahibi):
1. Kumpas: parçanın gerçek kalınlığı. Bantla birlikte 3,4 mm'yi geçerse bant inceltilir ya da WS'deki teller kenara alınır.
2. Modelde LRA seçeneği: `ERM_D = 8.0`, `ERM_H = 3.35`, `ERM_C = [56.5, 9.4]`. Sonra `check_poc85.py` yeniden çalıştırılır. Tolerans taramasında disk yana 0,3 mm büyür ve X 60,8'e uzanır. Üstü Z 4,95'te kaldığı için Z ≥ 5,0'daki ayaklarla kesişmez. Bu çıkarım hesaba dayanır, yoklamayla doğrulanmadı.
3. Montaj adımı 4 (titreşim motoru): diskin kaydırılmış yeri ve "anahtar ayaklarının altına girmesin" notu.

**VG1040003D ve C10-100 sığmaz.** Ø10 gövdeleri anahtar ayaklarının izine girer. Bu parçalar Z 5,6'ya (4,0 mm) ya da Z 5,3'e (3,7 mm) çıkar, yani ayaklara 0,6 / 0,3 mm girer. Kullanmak için:
- anahtar ve kaidesi en az 0,75 mm yükseltilmeli (`SW_P[2]` 5,0 → ≥ 5,75; `sw_holder` üstü, sağ duvardaki kol yarığı, WS'nin alt yüzü birlikte),
- ya da motor anahtarın altından çıkacak biçimde yeniden yerleştirilmeli,
- ve bütün denetimler (çakışma, montaj, servis, tolerans) yeniden çalıştırılmalı.

## Elektrik

- DRV2605L çıkışı OUT+ / OUT− doğrudan LRA'ya gider (ERM gibi). Kapalı çevrimde kutup önemsizdir; kırmızıyı OUT+'ya bağlamak düzen içindir.
- Sürüş değerleri (`drv2605l::setupFor(kPocLra)`, testte elle hesaplanan değerlerle karşılaştırılır):
  - `RATED_VOLTAGE` = 70. Denklem 5'e göre 1,8 Vrms'yi aşmaz: 1,8 × √(1 − (4 × 300 µs + 300 µs) × 235 Hz) / 20,58 mV = 70,4.
  - `OD_CLAMP` = 122 → 2,59 V tepe. Bu, parçanın 1,85 Vrms sınırının sinüs tepesidir (2,62 V). TI'nin kendi örneğinden temkinlidir: 2 Vrms LRA için 3 V tepe (SLOA189 Tablo 6).
  - `DRIVE_TIME` = 16 → 2,1 ms (yarım periyot 2,13 ms).
  - Kütüphane 6 (LRA).
  - Otomatik kalibrasyon girdileri SLOS854D §8.5.6'daki gibi: fren katsayısı 2 (3×), döngü kazancı 2, `AUTO_CAL_TIME` 3 (1,0–1,2 s), örnekleme 300 µs.
- Güvenlik: kararlı durumda sürüş anma değerindedir (1,8 Vrms). Aşırı sürüş yalnız kalkış ve fren anındadır ve 2,59 V tepeyle sınırlıdır. Besleme (3V3 ya da Pil_SW, 3,5–4,2 V) bu tepeyi rahat verir.
- Akım: en çok 80 mArms. ERM'den (310-103: tipik 58, en çok 90 mA) farklı değildir.

## Yazılım ve varsayılan

- `REHBER_POC_HAPTIC_LRA=1` ile derlenir: LRA, kapalı çevrim, otomatik kalibrasyon (`begin()` kayıtlı sonuç yoksa ≈1,2 s titreterek yapar; sonuç NVS'e yazılmalı).
- **Varsayılan 0'dır (ERM).** Nedenler:
  - v85 malzeme listesi ve kurulu kasalar para ERM'i kullanıyor.
  - LRA yurt dışından (DigiKey) sipariş edilmeli. Z payı kumpasla doğrulanmalı.
  - Yanlış bayrak–parça eşleşmesi hiç titreşim vermez:
    - LRA derlemesi ERM'i 235 Hz'lik AC ile sürer. Ortalama sıfır olduğu için ERM dönmez; kalibrasyon da başarısız olur.
    - ERM derlemesi LRA'yı DC ile sürer. Kütle bir kez yana itilir ve orada kalır.
  - Bu yüzden varsayılan, LRA malzeme listesine ve montaja girdiği gün birlikte 1 yapılmalıdır.
- ERM yolunda da iyileşme var. DRV2605L'nin H köprüsü motoru ters sürebilir, BC337 süremez. ROM tıkları TS2200 C kütüphanesinin ters fren darbesini içerir ve 3 V tam ölçeği aşmaz. Yine de para ERM'in 40 ms gecikmesi ve 87 ms yükselmesi kalır; LRA kadar keskin olmaz.
- Derleme (7 Aralık 2026, `--warnings all`, bizim dosyalarda uyarısız): mikrofonlu ERM 2.017.955 bayt, mikrofonlu LRA 2.018.563 bayt. IRAM iki derlemede de aynı, 700 bayt boş. Sürücü kesme ve IRAM kodu eklemez.

## Doğrulanmayanlar

- Parça alınmadı. Kalınlık, rezonans ve ivme ölçülmedi.
- DRV2605L kalibrasyonu bu parçayla denenmedi. `DIAG_RESULT`, `A_CAL_COMP`, `A_CAL_BEMF` değerleri bilinmiyor.
- ROM tıklarının bu LRA'daki gerçek süreleri ve frenli durma süresi ölçülmedi. Bunun için tık başına titreşim zarfı ölçülmeli: kasaya ≥ 2 kHz örnekleyen ayrı bir ivmeölçer gerekir (PoC'deki MPU6050 50 Hz'de çalışıyor).
- Bilekte hissedilme, tık türlerinin birbirinden ayırt edilmesi ve yön kodunun tanınması kullanıcıyla denenmedi (hedef ≥ %95).
- SLOS854D'nin PDF metninde denklem 7 ve 8'in sabitleri okunamadı. Bunlar LRA açık çevrim ve ERM kapalı çevrim kıskacıdır ve kullanılmadı. Kullanılan denklemler 4, 5, 6 ve 9 okundu. ERM açık çevrim için DRV2605'in daha büyük adımı (SLOA189 denklem 3: 5,6 V / 255) alındı; böylece iki yonga da 3 V'u aşmaz.

## Kaynaklar (okunanlar)

- TI, DRV2605L veri sayfası, SLOS854D (Mart 2018): https://www.ti.com/lit/ds/symlink/drv2605l.pdf. Okunan bölümler:
  - §8.3.2 akıllı döngü, rezonans izleme, aşırı sürüş ve fren
  - Tablo 1, ERM kütüphaneleri
  - §8.5.2 denklemler
  - §8.5.6 kalibrasyon adımları
  - §8.6 yazmaçlar
  - §12.1.2 etki listesi
- TI, DRV2605L veri sayfası HTML, aşırı sürüş kıskacı bölümü: https://www.ti.com/document-viewer/DRV2605L/datasheet/overdrive-voltage-clamp-programming-slos8549923
- TI, SLOA189 "DRV2605 Setup Guide" (Temmuz 2014): https://www.ti.com/lit/pdf/sloa189. Okunan bölümler:
  - gerilim formülleri
  - Tablo 5–6 başlatma örnekleri
  - §2 otomatik kalibrasyon ve tık doğrulama
- Vybronics VG0832012: https://www.vybronics.com/coin-vibration-motors/lra/v-g0832012 ve https://www.vybronics.com/wp-content/uploads/datasheet-files/Vybronics-VG0832012-datasheet.pdf
- DigiKey VG0832012: https://www.digikey.de/en/products/detail/vybronics-inc/VG0832012/7364317
- Vybronics VG1040003D: https://www.vybronics.com/coin-vibration-motors/lra/v-g1040003d
- Precision Microdrives 310-103 veri sayfası: https://precisionmicrodrives.com/cdn/catalog_product/89437681-576e-46e1-97cf-5ae185adeb1c/310-103-datasheet.pdf
- Precision Microdrives C10-100: https://www.precisionmicrodrives.com/products/fb7e332c-199f-4922-ac22-857688f22351/c10-100-10mm-coin-lra
