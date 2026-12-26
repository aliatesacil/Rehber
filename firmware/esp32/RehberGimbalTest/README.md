# RehberGimbalTest: çok eksenli kamera masa prototipi

Kameranın yazıya kilitlenip bilek oynarken orada kaldığını masada denemek için ayrı bir sketch. `RehberPoc`'a ve NVS ayarlarına dokunmaz; deneme bitince `RehberPoc` yeniden yüklenir.

- Tasarım ve benzetim sonuçları: [COK_EKSENLI_KAMERA.md](../../../docs/architecture/COK_EKSENLI_KAMERA.md).
- Denetim kodu: [`GimbalAim.h`](../../sensors/GimbalAim.h), host testi [gimbal_aim_test.cpp](../../../tests/media/gimbal_aim_test.cpp).

**Durum:** yalnız derlendi (`--warnings all`, uyarısız). 21 Aralık 2026, çekirdek 3.3.11: program 1.066.897 bayt (%33), global değişkenler 61.208 bayt (%18), IRAM'de 38.841 bayt boş. ESP32-CAM'de ve servolarla çalıştırılmadı.

## Parçalar

| Parça | Not |
|---|---|
| AI-Thinker ESP32-CAM + ESP32-CAM-MB | PoC'deki kart |
| MPU6050 (GY-521) | **Bileğe bağlı tabana** takılır, kameraya değil: IMU bileğin dönüşünü ölçmeli |
| 2 × SG90 + hazır SG90 pan-tilt braketi | Dış servo (taban) iç servoyu (kamera) taşır |
| 5 V, ≥ 2 A ayrı besleme (USB güç bankası) | Servolar buradan beslenir. GND'ler ortak. Yalnız ESP32-CAM'in 5 V'u iki SG90'a yetmez, kart resetlenir. |
| Kol bandı ya da cırt cırt | Braketin tabanını önkolun üstüne sabitler |

## Bağlantı

| ESP32-CAM | Bağlantı |
|---|---|
| GPIO14 / GPIO15 | MPU6050 SDA / SCL (PoC'deki gibi) |
| GPIO4 | **İç servo** (eğme = PoC tamburunun ekseni), sinyal |
| GPIO13 | **Dış servo** (önkol ekseni etrafında yuvarlanma), sinyal. Bu sketch'te boş: GPS ve mikrofon yok. |
| GND | Servo beslemesinin GND'si, MPU6050 GND |
| 3V3 | MPU6050 VCC |

Mikrofonlu kartta GPIO13 mikrofon saatidir. Sketch `REHBER_POC_VOICE=1` ile derlenmeyi reddeder.

## Yerleşim

Eksenler PoC'nin `Config.h` değerleriyle aynıdır. Çipin +Y'si ele doğru, +Z'si kapaktan dışarı bakar.

- Kamera 0°/0°'de bileğin üstünden dışarı bakar (optik eksen çipin +Z'si).
- **İç eksen** (eğme): kasanın X'i, yani önkolun enine. Kamerayı ele ya da dirseğe doğru eğer.
- **Dış eksen** (yuvarlanma): önkolun kendisi (çipin +Y'si). Braketin taban servosu önkol boyunca yatırılır; kamera önkol dönünce (bilek çevrilince) ters yöne döner.
- Eksenler birbirine dik olmalı. Kamera 0°/0°'deyken iki eksen de optik eksene dik olmalı. Yoksa 0° çevresinde "gimbal kilidi" olur.

- **Kamera OV3660 ise:** sürücünün varsayılanı görüntüyü sağ-sol ters verir. `cameraBegin()` bunu `RehberPoc` ile aynı anahtarla (`REHBER_CAM_OV3660_HMIRROR`) düzeltir. Düzeltme olmasa kamera yazıya değil ters yöne dönerdi; her bakış hatayı büyütürdü (host testi: `testMirroredPictureTurnsAway`).

## Yön ayarı (bir kez)

0. **Görüntü yönü.** Lensin karşısına, alt kenarı **dirsek** tarafına gelecek biçimde bir yazı koy. Sayfadaki canlı görüntüde yazı düz okunmalı. Harfler tersse ayna düzeltmesi çalışmıyordur, devam etme. Yazı baş aşağıysa kamera modülü 180° dönüktür; `-DREHBER_CAM_IMAGE_RIGHT=1,0,0` ile derle, yoksa iki eksen de ters düzeltir.
1. Yükle, seri portu (115200) aç. Sketch erişim noktasının adını ve parolasını (`rehbergimbal`) yazar. Telefondan ya da bilgisayardan bağlanıp `http://192.168.4.1/` açılır.
2. İlk 2 s bileği kıpırdatma: jiroskop sapması öğrenilir ("sapma öğrenildi: evet").
3. **İç +20°** düğmesi kamerayı **ele doğru** eğmeli. Dirseğe doğru eğiyorsa `-DREHBER_POC_DRUM_SIGN=-1` ile derle.
4. **Kilitle**'ye bas, sonra bileği önkol ekseni etrafında yavaşça çevir (avuç yukarı/aşağı). Kamera aynı yere bakmaya devam etmeli: "hedef hatası" birkaç derece içinde kalmalı. Hata bileğin dönüşünden **daha hızlı** büyüyorsa dış servo ters dönüyordur: `-DGIMBAL_OUTER_SIGN=-1`.
5. Aynısını dirseği bükerek (eğme) dene. Ters giderse 3. adıma dön.

## Kullanım

- **Kilitle:** kamera şu an baktığı yere kilitlenir. Bilek dönerken servolar ters döner. Menzil ±45°'dir; dışına çıkınca "MENZİL DIŞI" yazar.
- **Resme dokun:** kamera dokunulan noktaya döner ve orada kalır. Sunucunun `X-Aim-Center` cevabıyla aynı yolu (`lockOnImagePoint`) ve o karenin duruş etiketini kullanır.
- **Sabit / Tambur / 2 eksen:** aynı hareketi üç kipte karşılaştırmak için.
- **Seri komutlar:** `l` kilitle, `u` bırak, `0`/`1`/`2` eksen sayısı, `i`/`o` servo yön testi, `s` durum, `r` 50 Hz CSV kaydını aç/kapa.

### OCR döngüsü (yazıyı kendisi bulsun)

Bilgisayar cihazın ağındayken:

```sh
.tools/placement-python/bin/python scripts/hardware/gimbal_bench_loop.py --device http://192.168.4.1
```

Her turda sabit bir kare alınır. Yazı bloğunun merkezi, sunucunun kendi kodu (`analyze_framing`) ile bulunur. Yerel Tesseract kullanılır, ağ gerekmez. Kamera o merkeze çevrilir. Gerçek REHBER sunucusuyla denemek için `GIMBAL_STA_SSID`/`GIMBAL_STA_PASS` ile cihazı ev ağına bağla:

```sh
... gimbal_bench_loop.py --device http://<cihaz-ip> --server https://<sunucu> --token-file <belirteç-dosyası>
```

Belirteç komut satırına yazılmaz.

## Ölçülecekler

Benzetimin varsayımlarını gerçek bilekle değiştirmek için:

1. **Gerçek bilek hareketi.** `r` ile CSV kaydı aç. Bir etiketi 20 s okumaya çalışır gibi tut. 3 kişi × 3 deneme, sakin ve "arıyor" hâlleriyle. Kayıt benzetime girdi olur; varsayılan genlikler yerine bunlar kullanılmalı.
2. **Kilit tutuşu.** Kilitliyken bileği ±20° çevir. Kameradaki yazının görüntüde ne kadar kaydığını ekrandan ölç; sabit kiple karşılaştır.
3. **Yeniden ortalama.** Yazı karenin kenarındayken OCR döngüsünü başlat. Kaç turda ortaya geldiğine bak; benzetimde 1–2 tur.
4. **Servo sesi ve titreşimi.** Kilitliyken bilekte hissediliyor mu? Mikrofonlu kartta ses tanımayı bozar mı?
5. **Güç.** İki servo aynı anda dönerken besleme düşüyor mu? ESP32-CAM resetleniyor mu?

## Sınırlar

- IMU yalnız dönmeyi görür. Bilek kayarsa (öteleme) yazı yine kayar; yalnız OCR döngüsü düzeltir, o da saniyede bir kez.
- SG90'ın ~1° ölü bandı yüzünden konum tutulur ama görüntü küçük sıçramalarla ilerler. Bu düzenek bulanıklığı azaltmaz; çekimde servolar durdurulur (`steady=1`).
- Canlı görüntüdeki karenin duruş etiketi yaklaşıktır (~100 ms). OCR döngüsünün karesi servolar dururken çekildiği için doğrudur.
- Isıyla jiroskop kayması ve pusula olmaması yüzünden kilit dakikalarca değil saniyelerce tutulmalı.
