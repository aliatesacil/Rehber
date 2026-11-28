# Küçük ses yükselteci ve eşleşen firmware

**47 × 41 × 9,85 mm gövde, kordon dahil ≤60 g hedefi için inceleme adayıdır. Tam sığma, üretim ve fiziksel ses doğrulanmadı.** KiCad 9 ile `rehber-pico1.kicad_pro` açılır. Yeni üç parçalı ses grubu, tam yerleşim çözülene kadar kart dışında durur.

U401, aynı I2S ses ailesinin **MAX98357AEWL+T / WLP** paketine çevrildi. Merkez B2 kazanç bacağı doğrudan A2/SYS'e bağlanır; R402 kaldırılır. Donanım kazancı 3 dB yerine **6 dB** olur. Bu adayla yalnız **`release/firmware/pico1-wlp-audio6/`** derlemesi kullanılmalıdır; yazılım 3 dB sayısal azaltma uygular. Önceki `v10` ve `pico1-n8r2` derlemeleri 3 dB TQFN donanımı içindir.

241 parça / **779 bağlı pin-net** şema, PCB ve JSON arasında eşleşir; diğer **238 footprint'in konumu ve geometrisi** korunur. GND ve VDD'nin paket içindeki birden fazla TQFN bacağı WLP'de tek topa birleştiği, eski NC/EP bacakları bulunmadığı için bağlantı sayısı değişir. GAIN bağlantısı dışında I2S, kapanma/sol kanal ve diferansiyel hoparlör işlevi korunur. C401 **10 µF / 10 V X5R 0603** ve C402 **100 nF / 10 V 0402** korunur, yakın yerleşim için zorunlu gruba alınır. **ERC 0 hata / 0 uyarı.**

## Üretici kaynakları ve bağlantılar

[ADI MAX98357A/B güncel veri sayfası](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf) Rev16, Şubat 2026 metni incelendi. Doğrudan PDF indirmesi HTTP/2 hatası ve HTTP/1.1 zaman aşımı verdi. Görsel incelemede [Adafruit'teki üretici PDF kopyası](https://cdn-shop.adafruit.com/product-files/3006/MAX98357A-MAX98357B.pdf), **Rev7, Şubat 2016**, sayfa 15/35 kullanıldı. Çizim **W91F1+1 / 21-0896 Rev B**; eski referansın güncel sipariş/montaj onayı yerine geçtiği iddia edilmez. Kopya ve erişim notları `sources/` içindedir.

[ADI AN6643](https://www.analog.com/en/resources/design-notes/optimize-cost-size-and-performance-with-max98357-wlp.html) 6 dB için iç topu VDD'ye bağlamayı destekler. 3 dB direnç bağlantısı iç topun dışarı çıkarılmasını gerektirecekti. [ADI AN1891](https://www.analog.com/en/resources/technical-articles/waferlevel-packaging-wlp-and-its-applications.html) lehim alanı ve montaj ilkeleri için kullanıldı.

| WLP topu | Net / işlev | Önceki TQFN bacağı |
|---|---|---|
| A1 | AUDIO_SD | 4 |
| A2 | SYS / VDD | 7, 8 |
| A3 | SPK_P | 9 |
| B1 | AUDIO_DIN | 1 |
| B2 | SYS / GAIN_SLOT, 6 dB | 2, eski AUDIO_GAIN yerine |
| B3 | SPK_N | 10 |
| C1 | AUDIO_BCLK | 16 |
| C2 | GND | 3, 11, 15; eski termal EP de GND idi |
| C3 | AUDIO_LRCLK | 14 |

Üstten görünümde A1 sol üsttedir. Ölçülü eski çizimde maksimum gövde **1,462 × 1,372 × 0,69 mm**; paket yüksekliği topları içerir. Modelin genel 0,15 mm ek lehim/montaj payı ayrıca muhafazakâr rezerv olarak düşünülebilir; gerçek lehim çökmesi ve yükseklik ölçülmedi.

## Yerel PCB ve alan

0,4 mm aralıkta dokuz **0,25 mm yuvarlak NSMD bakır/pasta pedi**, proje seçimi olarak radyal 0,035 mm maske açıklığı kullanılır. Maske çapı 0,32 mm, komşu açıklıklar arasında 0,08 mm kalır. Üretici referans stencil kalınlığı 4 mil / 0,1016 mm; montajcı uygunluğu henüz alınmadı. U401 yerel açıklığı 0,10 mm; varsayılan net açıklığı 0,20 mm kalır. Ped giriş yolları en fazla **0,10 mm**, dışarıda 0,20 mm'ye genişler; teardrop ve termal/akım incelemesi sonraki üretim kontrolünde ele alınmalıdır.

`audio-bypass-coupon.kicad_pcb`: üç parça, **11 bakır yol, üç 0,4/0,2 mm through-via ve alt yüz GND düzlemi**. İç B2–A2 bağı üst katmandadır; iç top için via kullanılmaz. DRC **0 ihlal / 0 açık**, istisna yoktur. Bakır geometrisi ve üst/alt dört dönüşte sekiz yerleşim seçeneği bağımsız kontrol edildi.

![KiCad yerel bakır ve montaj alanları](preview/audio-native.png)

Altı dış I2S/SD/hoparlör sinyal ucu tek uç olarak kalır; SYS girişinin ve GND'nin ana karta bağlantısı da bu yerel dosyada yoktur. Bu nedenle DRC sonucu bütün ses devresinin veya bilekliğin çizildiği anlamına gelmez. Kupon yolları tam devreye uygulanmadı.

| Rezerv hesabı | mm² |
|---|---:|
| Eski U401 + C401 + C402 + R402 | 22,511004 |
| Yeni üç parça ve tüm ön yüz yol kutusu, 4,644 × 3,014 mm | 13,997016 |
| Karşı yüzde üç 0,804 mm kare via rezervi | 1,939248 |
| Yeni toplam | 15,936264 |
| **Net kazanç** | **6,574740** |
| Tüm kartın yalnız alan toplamındaki payı | 25,087694 |

183 giriş / 55 zorunlu grup ve kalan **128 bağımsız R/C'nin tamamı** ile 60 saniyelik yeni arama **UNKNOWN** verdi. Bütün sabit alanlar ve sekiz işlevsel yakınlık kuralı korundu; geçerli tam konumlar bulunmadı ve karta uygulanmadı. Alan toplamındaki pozitif pay sığma kanıtı değildir.

## Ses yazılımı ve test

`AudioBoardProfile.h`, yalnız 3 veya 6 dB donanım seçimini kabul eder. WLP derlemesi `REHBER_PICO1_N8R2=1` ve **`REHBER_AUDIO_GAIN_DB=6`** ile oluşturulur. Kullanıcı ses düzeyi ve yumuşak artış/azalıştan sonra örnekler **23197 / 32768** ile çarpılır: 10^(-3/20) değerinin aşağı yuvarlanmış Q15 karşılığı. 3 dB eski derlemede katsayı 1'dir ve önceki PCM çıkışı değişmez.

Her profil için **9 ASan/UBSan senaryosu**: tüm 65.536 PCM16 değeri; yedi ses ayarı; negatif/pozitif sınırlar; nominal eski analog çıkış tavanını aşmama; iki kanal eşitliği; farklı kısmi kabul boyutlarında aynı ses artışı; STOP sonrası örnek üretmeme. Desteklenmeyen 9 dB derleme seçimi reddedilir. Bu doğrulama katalogdaki nominal kazançlara dayanır; analog tolerans, hoparlör hassasiyeti, gerçek dBA veya işitilebilirlik ölçümü değildir.

Genel regresyon ve mevcut 4 MB / PICO 8 MB hedef derlemeleri yenilendi. Ayrı WLP 8 MB derlemesi **751.227 bayt program / 43.604 bayt statik RAM** içerir; önceki 3 dB PICO derlemesi 751.203 bayttır. Kamuya açık derlemelerde özel APN/host/token/CA yoktur. WLP seçimi eski donanımda veya eski yazılımın WLP donanımda kullanılması doğru eşleşme değildir.

Tam kart yolları, küçük hoparlörün gerçek yükü ve akustiği, besleme kapasitesinin gerilim altındaki değeri, WLP ısısı/akımı, kamera/kablo/pil paketi, RF/eSIM/IMEI, gerçek 60 g ve çalışma süresi hâlâ açıktır.

## Yeniden üretim

Proje kökünde `source scripts/env.sh`, ardından:

```sh
python3 scripts/hardware/build_v11_audio_wlp_candidate.py
kicad-cli sch export netlist --format kicadxml -o hardware/v10/research/audio-wlp-candidate/candidate.net.xml hardware/v10/research/audio-wlp-candidate/rehber-pico1.kicad_sch
kicad-cli sch erc --format json -o hardware/v10/research/audio-wlp-candidate/reports/erc.json hardware/v10/research/audio-wlp-candidate/rehber-pico1.kicad_sch
python3 scripts/hardware/check_v11_audio_wlp_candidate.py
python3 scripts/hardware/build_v11_audio_coupon.py
kicad-cli pcb drc --format json -o hardware/v10/research/audio-wlp-candidate/reports/coupon-drc.json hardware/v10/research/audio-wlp-candidate/audio-bypass-coupon.kicad_pcb
python3 scripts/hardware/check_v11_audio_coupon.py
python3 scripts/tests/test_v11_audio_profile.py
python3 scripts/firmware/build_v11_pico1_firmware.py --audio-wlp
```

Kaynak PDF önceden `sources/max98357-reference.pdf` içinde olmalıdır. Native UUID'ler yeniden üretildiğinde eski arama hash'i geçerli sayılmaz. Tüm kart araması `solve_v11_power_groups.py` ile 60 saniye, 1 µm koordinat ve `--min-passives 128` kullanır. Doğrulama raporları `reports/` ve `firmware/reports/` altındadır.
