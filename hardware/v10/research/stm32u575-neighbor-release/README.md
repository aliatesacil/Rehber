# 47 × 41 × 9,85 mm: tam yerleşim araması ve VDD11 düzeltmesi

Güncel hedef gövde **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon/toka dahil **≤60 g**. Numune üretilmedi. Bu aşama tam sığma veya üretim onayı değildir.

[248 parçalı KiCad projesi](full-candidate/rehber-v11-u575-3v3.kicad_pro), [tam kart](full-candidate/rehber-v11-u575-3v3.kicad_pcb), [geçersiz yerleşim araştırması](preview/full248-hint.png), [dondurulmuş denetim](validation.json).

193 girdi, 246 hareketli parça ve 2 sabit ürün parçası korunur. Önceki 18 MCU/besleme/reset parçasının bağımsız hareketi sürer. Yeni sezgisel arama, merkez taşınırken komşu kondansatörlerin mevcut seçenekler ve mesafe sınırları içinde yeniden yerleşmesini de dener. Sabit rezervler, native kenar bölgeleri, 66 pin yakınlık çifti, 7 elektriksel boşluk ve 3 zorunlu çakışmama çifti korunur.

| Arama | Süre | Bağımsız çakışma sayısı / puanı | Dahili maliyet denetimi |
|---|---:|---:|---:|
| Önceki ipucu | 120 s | 29 / 24,801512 | 270 |
| Yeni seed 109, sıcaklık çarpanı 1 | 120 s | **26 / 24,637675** | 198 |
| Yeni seed 127, sıcaklık çarpanı 8 | 120 s | 29 / 24,801512 | 232 |

Bu kontrollü bir algoritma karşılaştırması değildir. En düşük puanlı sonuçta **26 model çakışması vardır; geçersizdir ve KiCad'a uygulanmadı**. Bütün parçaları tutan ayrı CP-SAT dalı, önceki çakışmaların çevresindeki 500 µm komşuları da serbest bıraktı: 66 geometrik komşu eklendi, kapanış sonrası 109 girdi serbest/84 sabit. 119,98 saniyede `UNKNOWN`; genel sığmazlık kanıtı değildir. Görsel ön/arka yüzü ortak XY koordinatlarında gösterir, arka yüz aynalanmamıştır; yolları göstermez.

## KiCad besleme adı

`MCU_CORE_1V1` adı `MCU_VDD11` oldu. STM32U575 çekirdek gerilimi çalışma moduna bağlıdır: nominal 160 MHz/1,2 V; 110 MHz/1,1 V; 55 MHz/1,0 V; 25 MHz/0,9 V. Kaynak: [ST DS13737 Rev10, basılı sayfa 38](https://www.st.com/resource/en/datasheet/stm32u575oi.pdf). Saat/VOS ayarı ve STM32 firmware'i henüz uygulanmadı.

Bu yalnız bir ağ adı düzeltmesidir. 248 parçanın değerleri, bağlantıları, UUID yolları, yerleri ve bakır geometrisi önceki adayla aynıdır. U201 A17/K2 ve C1111–C1114 pin 1 adları değişti. XML karşılaştırması 799 bağlı pin–ağ ve 112 NC dahil 911 dışa aktarılmış pin–ağı; native KiCad 811 numaralı bakır pad–ağ kontrolünü doğruladı. 26 sayfa: **ERC 0 / DRC 262 / 499 açık bağlantı**; 60 yol/via ve 4 bölge korunur. Model bağlamı yeni adaya taşındı; geometrisi ve kuralları aynıdır. Eski sayısal arama sonuçları aynı geometri için geçerlidir, yeni PCB yerleşimi sayılmaz.

## Küçük kondansatör incelemesi

Üreticinin halka açık grafik CSV dosyaları `sources/` altında aynen korunur. Bunlar referans eğrilerdir; sıcaklık, yaşlanma, parti farkı veya azami ESR garantisi değildir.

- [TDK C0603X5R1C104K030BC](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1C104K030BC): nominal 100 nF/16 V/0201; CSV'de 3,15 V noktasında 49,3171 nF. Nominal değere dayanarak bütün bypass'ları küçültmek uygun değil.
- [TDK C1005X5R1C225K050BC](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X5R1C225K050BC): nominal 2,2 µF/16 V/±%10/0402. CSV'de 1,25 V noktasında 1,78283 µF; 1,2 V doğrusal tahmini 1,7995168 µF. 3 MHz ESR için log-frekans interpolasyonu yaklaşık 5,056 mΩ; garantili üst sınır değil.
- Kendi muhafazakâr duyarlılık taramamızda 1,76 µF bütçeye karşı 1,25 V referansının 0,90 ile ölçeklenmesi 1,604547 µF verir. **Bu ST'nin alıntılanmış birleşik DC-bias/tolerans şartı veya TDK ürün garantisi değildir.** Tam sıcaklık/yaşlanma/gerilim/parti değerlendirmesi eksik olduğu için MPN ya da footprint değişimi uygulanmadı.

Tam yerleşim/yollar, HDI üretici kabulü, montaj yüksekliği, kamera/FPC/anten uyumu, ölçülmüş toplam ağırlık/pil ömrü, Türkiye IMEI/eSIM/operatör kabulü ve STM32 uygulaması açık. Önceki ESP32/Nordic kaynakları, gerçek derlenmiş ikililer ve Android APK korunur; STM32 ikilisi olarak sunulmaz.
